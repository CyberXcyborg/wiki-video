"""Article -> checked video plan, written by a small local model through Ollama."""
import json, math, re, sys, urllib.error, urllib.request
from pathlib import Path
CAT = json.loads((Path(__file__).parent/"engine/catalog.json").read_text())
MOODS = ["wonder", "tense", "hopeful", "sad"]
WORDS = 112, 145

class Model:
    def __init__(self, name): self.name = name
    def ask(self, system, user, schema, temp=.5, keep="5m", think=False):
        body = dict(model=self.name, stream=False, think=think, format=schema, keep_alive=keep, options=dict(temperature=temp, num_ctx=16384, num_predict=9000 if think else 2200),
                    messages=[dict(role="system", content=system), dict(role="user", content=user)])
        for k in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=900) as r:
                    text = json.load(r)["message"]["content"]
                return json.loads(text)
            except json.JSONDecodeError:  # the model got stuck repeating itself or was cut off: ask again in a less predictable way
                print(f"broken answer {k+1}, {len(text)} letters: {text[:200]} ... {text[-300:]}", file=sys.stderr, flush=True)
                body["options"] |= dict(temperature=min(1, temp + .25*(k+1)), repeat_penalty=1.15, seed=k+1)
            except urllib.error.HTTPError as e: raise SystemExit(f"Ollama error: {e.read().decode()[:300]}")
            except urllib.error.URLError: raise SystemExit("Ollama is not running. Open the Ollama app and try again.")
        raise RuntimeError("The model kept returning broken answers.")
    def unload(self):
        try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps(dict(model=self.name, keep_alive=0)).encode()), timeout=60).read()
        except OSError: pass

obj = lambda **p: dict(type="object", properties=p, required=list(p))
arr = lambda i, lo, hi: dict(type="array", items=i, minItems=lo, maxItems=hi)
STR = dict(type="string"); enum = lambda v: dict(type="string", enum=list(v))

# ---------- fact checking ----------
ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i+2)*10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
BIG = {"hundred": 1e2, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "quadrillion": 1e15, "quintillion": 1e18, "sextillion": 1e21, "septillion": 1e24}
def numbers(text):
    """Every quantity in the text as a plain value: '13.8 billion', 'three hundred million', '1950'."""
    out, total, cur, live = [], 0, 0, False
    def end():
        nonlocal total, cur, live
        if live: out.append(total + cur)
        total, cur, live = 0, 0, False
    for w in re.findall(r"\d[\d,]*(?:\.\d+)?|[a-z]+|[^\sa-z\d]", text.lower().replace("-", " ").replace("–", " . ")):
        if w[0].isdigit():
            end(); cur, live = float(w.replace(",", "")), True
        elif w in ONES or w in TENS:
            v = ONES.get(w, TENS.get(w))
            if live and not (v < 10 and cur % 100 >= 20 and cur % 10 == 0 or cur % 100 == 0 and cur): end()
            cur += v; live = True
        elif w in BIG:
            cur = cur or 1; live = True
            if w == "hundred": cur *= 100
            else: total += cur*BIG[w]; cur = 0
        elif w == "and" and live: continue
        else: end()
    end(); return out
def unsupported(say, article_nums):
    return [n for n in numbers(say) if n > 12 and not any(abs(n-a) <= .03*a if n > 2100 or n < 1000 else n == a for a in article_nums if a)]
def words(s): return re.findall(r"[a-z0-9]+", s.lower())
def quoted(q, grams):
    w = words(q); g = [tuple(w[i:i+3]) for i in range(len(w)-2)]
    return len(w) >= 5 and sum(x in grams for x in g) >= .8*len(g)

# ---------- the writing steps ----------
def facts(m, art, log):
    paras, size = [], 0
    for p in art["text"].split("\n"):  # the opening plus an even sample of the rest, to fit a small model
        if len(p) > 80: paras.append(p)
    lead, rest = paras[:5], paras[5:]; room = 34000 - sum(map(len, lead)); step = max(1, sum(map(len, rest))/max(room, 1)); pick, k = [], 0.
    for i, p in enumerate(rest):
        if i >= k: pick.append(p); k += step
    halves = ["\n".join(lead + pick[:len(pick)//2]), "\n".join(pick[len(pick)//2:]) or "\n".join(lead)]
    w = words(art["text"]); grams = set(zip(w, w[1:], w[2:])); got = []
    for part in halves:
        r = m.ask("You collect facts for a short documentary. Use only the article. Choose facts that are surprising, concrete and easy to picture: people, places, events, sizes, dates, causes, consequences. No trivia about sources.",
            f"ARTICLE about {art['title']}:\n{part}\n\nGive the 9 best facts. 'fact' is one short simple sentence that makes sense on its own. 'quote' is copied word for word from the article and proves it.",
            obj(facts=arr(obj(fact=STR, quote=STR), 7, 9)), .3)
        got += [f for f in r["facts"] if quoted(f["quote"], grams) and not unsupported(f["fact"], numbers(art["text"]))]
    seen, out = [], []
    for f in got:
        s = set(words(f["fact"]))
        if all(len(s & t) < .65*min(len(s), len(t)) for t in seen): seen.append(s); out.append(f)
    log(f"   {len(out)} facts proven by a quote from the article")
    if len(out) < 5: raise SystemExit("The article did not give enough clear facts for a video. Try a longer article.")
    return out

def support(line, art, k=3):
    """The article sentences closest to a line (rare shared words count most)."""
    if "sents" not in art:
        art["sents"] = [x.strip() for x in re.split(r"(?<=[.!?][\"”)])\s+|(?<=[.!?])\s+(?=[A-Z\"“])|\n+", art["text"]) if len(x.split()) > 5]
        df = {}
        for x in art["sents"]:
            for w in {w[:6] for w in words(x)}: df[w] = df.get(w, 0) + 1
        art["df"] = df
    want = {w[:6] for w in words(line) if len(w) > 3 or w.isdigit()}; N = len(art["sents"]); val = lambda w: math.log(1 + N/art["df"].get(w, N))
    big = [n for n in numbers(line) if n > 12]
    score = lambda x: 5*any(n == a for n in big for a in numbers(x)) + sum(val(w) for w in want & {w[:6] for w in words(x)})/(12 + len(x.split()))**.3
    return sorted(art["sents"], key=score, reverse=True)[:k]

def invented(say, known):
    """Names in the line that the article never mentions."""
    T = [re.sub(r"^\W+|\W+$|['’]s\W*$", "", w) for w in say.split()]; start = [True] + [w.rstrip("\"'”’)")[-1:] in ".?!:" for w in say.split()]
    return [w for w, first in zip(T, start) if w[:1].isupper() and len(w) > 2 and not first and not set(words(w)) <= known]

ROLES = dict(
    hook="a surprising claim or puzzle that stops people scrolling",
    what_it_is="what the topic is, in the simplest words",
    beginning="who or what started it, where and when",
    big_detail="the most impressive number or detail",
    picture="one more strong detail that we can see in our mind",
    question="one short question the viewer now has, 6 to 9 words, ending with ?",
    answer_1="the first part of the answer",
    answer_2="the second part of the answer",
    twist="the part nobody expects",
    meaning="why it matters to us today",
    last_thought="a short, strong closing thought that connects back to the hook")
STYLE = """You write narration for 60-second vertical videos that people watch to the end.
- Spoken English, simple words, short sentences. A 12-year-old understands it.
- Never "In this video", "Did you know", "Imagine" or "Let's".
- It is one story. Every line continues the line before it. It is not a list of facts.
- Use only what the article says. Do not add numbers, names or events. Copy every number exactly.
- Say who a person is the first time you name them. No brackets, no abbreviations.
Example of the rhythm, about honey bees:
"One spoon of honey is the life's work of twelve bees." / "Each of them visited thousands of flowers, and carried the nectar home, drop by drop." / "But how do they find the flowers?" / "They dance." / ... / "So the next time you taste honey, remember: somebody danced for it." """

def script(m, art, fs, log):
    F = "\n".join(f"- {f['fact']}" for f in fs); lead = art["text"][:6000]; known = set(words(art["text"]))
    nums = numbers(lead + " . " + " . ".join(f["fact"] + " . " + f["quote"] for f in fs))
    schema = obj(**{k: STR for k in ROLES}, youtube_title=STR, mood=enum(MOODS)); note, done, good = "", [], 0
    ask = f"TOPIC: {art['title']}\n\nHOW THE ARTICLE BEGINS:\n{lead}\n\nMORE FACTS:\n{F}\n\nFirst understand the main idea of the topic. Then write the narration, one line for each part:\n" + "\n".join(f"- {k}: {v}" for k, v in ROLES.items()) + "\n\nEach line is one or two short sentences, 10 to 14 words. All lines together: 120 to 140 words."
    for k in range(6):
        try: r = m.ask(STYLE, ask + note, schema, .55 + .04*k)
        except RuntimeError: note = ""; log(f"   draft {k+1}: broken, trying again"); continue
        L = [dict(say=re.sub(r"\s+", " ", r[x]).strip(' "')) for x in ROLES]; L = [l for l in L if len(words(l["say"])) > 1]
        n = sum(len(l["say"].split()) for l in L); bad = [l["say"] for l in L if unsupported(l["say"], nums) or invented(l["say"], known)]
        starts = [l["say"].split()[0].lower() for l in L]; dup = len({l["say"].lower() for l in L}) < len(L) or max(map(starts.count, starts)) > 4
        banned = [l["say"] for l in L if re.search(r"\b(imagine|did you know|in this video|let's|the (text|article|paradox article))\b", l["say"], re.I)]
        long = [l["say"] for l in L if len(l["say"].split()) > 27]
        score = 60*len(bad) + max(0, WORDS[0]-n, 2*(n-WORDS[1])) + 15*dup + 10*len(banned) + 8*len(long); free = sum(loose(l["say"], art) for l in L[:-2]); done.append((score + 4*free, k, dict(youtube_title=r["youtube_title"], mood=r["mood"], lines=L)))
        log(f"   draft {k+1}: {n} words" + (f", {len(bad)} lines with a number or name the article does not support: " + str([x for b in bad for x in unsupported(b, nums) + invented(b, known)]) if bad else "") + (f", {free} lines drift from the article" if free else ""))
        if (good := good + (score == 0)) == 3: break
        note = "" if score == 0 else "\n\nYour last draft had problems. Fix them:\n" + (f"- It had {n} words. Make the lines {'longer: add a detail to each one' if n < WORDS[0] else 'shorter'}.\n" if not WORDS[0] <= n <= WORDS[1] else "") + "".join(f'- "{s}" has a number or name that is not in the article. Remove it.\n' for s in bad) + ("- Too many lines start the same way or repeat.\n" if dup else "") + "".join(f'- Forbidden phrase in: "{s}"\n' for s in banned) + "".join(f'- Too long: "{s}"\n' for s in long) + "Last draft:\n" + "\n".join(l["say"] for l in L)
    if not done: raise SystemExit("The small model could not write this script. Please run it again.")
    done.sort(key=lambda x: x[:2]); top = [x[2] for x in done if x[0] == done[0][0]]; pick = 0
    if len(top) > 1:
        pick = m.ask("You are the editor of a popular science channel. Choose the script that explains the main idea most clearly, flows best as one story and has the strongest first line.",
            "\n\n".join(f"SCRIPT {i+1}:\n" + "\n".join(l["say"] for l in x["lines"]) for i, x in enumerate(top)), obj(reason=STR, best=dict(type="integer", minimum=1, maximum=len(top))), .1)["best"] - 1
        log(f"   best of {len(top)}: draft {pick+1}")
    r = top[min(max(pick, 0), len(top)-1)]; r["lines"] = [l for l in r["lines"] if not unsupported(l["say"], nums) and not invented(l["say"], known)]  # a wrong number never reaches the video
    while sum(len(l["say"].split()) for l in r["lines"]) > WORDS[1]+4 and len(r["lines"]) > 8:  # too long for a minute: the longest line in the middle goes
        r["lines"].remove(max((l for l in r["lines"][3:-1] if not l["say"].endswith("?")), key=lambda l: len(l["say"].split())))
    if len(r["lines"]) < 7: raise SystemExit("The model could not write a script that matches the article. Run it again, or try another article.")
    return r

def loose(say, art):
    """True when a statement shares too little with the article sentences closest to it."""
    have = {w[:5] for e in support(say, art) for w in words(e)}; want = {w[:5] for w in words(say) if len(w) > 4}
    return not say.endswith("?") and len(want & have) < .34*len(want)

def verify(art, r, log):
    """Put the closest article sentences next to each line for the report, and flag lines the article hardly touches.
    A 4B model was tried as fact checker here: it called correct lines wrong, so the last check is a human reading the report."""
    for l in r["lines"]:
        l["evidence"] = [] if l["say"].endswith("?") else support(l["say"], art)
        if loose(l["say"], art): l["flag"] = "no close sentence in the article, check this one yourself"
    log(f"   {sum('flag' in l for l in r['lines'])} of {len(r['lines'])} lines to check by hand"); return r

def photos(m, art, r, log):
    P = art["photos"]
    if not P: return {}
    C = "\n".join(f"{i+1}. {p['caption']}" for i, p in enumerate(P)); L = "\n".join(f"{i+1}. {l['say']}" for i, l in enumerate(r["lines"]))
    got = m.ask("You are a picture editor. Match photos to narration lines only when the photo shows exactly the person, place or thing the line talks about.",
        f"PHOTOS:\n{C}\n\nNARRATION:\n{L}\n\nChoose up to 5 matches, each for a different line. If nothing fits well, return fewer or none.", obj(matches=arr(obj(photo=dict(type="integer", minimum=1, maximum=len(P)), line=dict(type="integer", minimum=1, maximum=len(r["lines"])), shows=STR), 0, 5)), .1)["matches"]
    out = {}
    for x in got:
        i, p = x["line"]-1, x["photo"]-1
        # line 1 stays 3D (it is the cover); never two photos in a row; a match must share a real word with the line
        cap = {w for w in words(P[p]["caption"]) if len(w) > 3}; say = {w for w in words(r["lines"][i]["say"]) if len(w) > 3}
        if i > 0 and i not in out and i-1 not in out and i+1 not in out and p not in out.values() and any(a[:5] == b[:5] for a in cap for b in say): out[i] = p
    if P[0]["lead"] and 1 not in out and 2 not in out and 0 not in out.values() and set(words(art["title"])) & set(words(P[0]["caption"])) - {"the", "of", "and", "in"}: out[1] = 0  # the article's main picture
    log(f"   {len(out)} real photos matched"); return out

ALSO = dict(army="army military soldier troops war battle", birds="bird emu pigeon", person="he she man woman farmer", crowd="people victims population villagers farmers workers", ship="ship vessel boat", house="village farm home", city="city cities town",
    earth="earth globe", tree="forest tree plant crop", book="book article newspaper report study", coins="money gold bounty paid price trade", bacteria="bacteria plague infection disease", virus="virus", signal="signal radio", scales="law court government parliament",
    flag="nation country", crown="king queen emperor empire", planet="planet exoplanet", gas_giant="saturn jupiter", sun="sun star", galaxy="galaxy stars", whale="whale", gears="gear engine", factory="factory industry", flask="chemist laboratory", lightbulb="inventor invention electricity",
    neuron="brain neuron", dna="dna gene genetic", black_hole="black hole", sword="sword knight", clock="clock", hourglass="years centuries", network="internet", chip="computer chip", robot="robot artificial intelligence", crystal="crystal mineral", rocket="rocket spacecraft", satellite="satellite probe", atom="atom nuclear atomic")
def fits(subject, text, times=1):
    """Does the text name this 3D object, or something it stands for, at least this often?"""
    w = words(text); want = set(ALSO.get(subject, subject.replace("_", " ")).split())
    if subject == "black_hole": return text.lower().count("black hole") >= times
    return sum(x in want or x[:-1] in want and x.endswith("s") for x in w) >= times

# ---------- acted shots (engine/shots.js): name = what happens on screen | words in a line that call for it ----------
SHOT = dict(
    alone="one small person under a giant night sky: a question, wonder, loneliness|why where wonder nobody alone question mystery silent",
    gather="more and more figures arrive over the hills: arrival, migration, people join|arrive arrived came join joined gather invade invaded moved migrated settled soldiers workers army sent thousands",
    clash="two sides run at each other and fight: war, battle, conflict|war battle fight fought against enemy conflict versus attack attacked military operation",
    barrage="one side fires guns, the others run away: shooting, weapons|gun guns fired shot shoot bullets rounds ammunition cannon",
    chase="runners escape from a vehicle: speed, pursuit, too fast to catch|chase chased faster ran run outrun truck trucks catch hunt hunted pursued",
    flee="a group panics and scatters in all directions: fear, escape, splitting up|flee fled escape escaped scatter scattered split panic fear dodge dodged",
    perish="figures in a crowd dissolve into sparks one by one: death, loss, a share of people gone|die died death deaths killed dead perished extinct bodies",
    lights_out="the lights of a town go out one by one: something disappears, silence, abandoned|empty abandoned vanish vanished disappeared silence ended stopped",
    burn="a town burns at night: fire, disaster, destruction|burn burned fire destroyed destroy destruction disaster eruption",
    spread="a glowing front spreads over a map: disease, empire, idea, invention spreads|spread swept across reached continent expanded infected countries everywhere carried world",
    one_of_many="one figure in a dark crowd begins to glow: rare, special, the first, chosen, survivor|only rare first unique special survived survivor immune chosen different",
    multitude="the camera rises over an endless crowd: a huge number|million billion thousand thousands millions many crowd population huge",
    voyage="a ship, train or plane travels past the moon: journey, trade, transport|ship ships liner sea sailed travel travelled traveled journey voyage trade train plane flew ocean port boat",
    launch="a rocket launches: space flight, a bold start|rocket rockets spacecraft astronauts",
    impact="a fireball falls from the sky, explodes, and the shock wave knocks trees down: explosion, bomb, asteroid|fireball explosion exploded explode blast atmosphere asteroid meteor meteorite comet bomb impact shock crater megatons erupted",
    sink="a ship tilts and sinks in the dark sea: shipwreck, going down|sink sank sinking sunk flooded flood berg vanished waves iceberg wreck drowned shipwreck",
    storm="rain and lightning over a lonely house: storm, flood, cold, bad weather, danger is coming|storm rain hurricane thunder lightning winter cold weather wind snow drought",
    build="blocks fly into place and a great building grows: construction, invention, creation|build built building construct constructed construction created invented designed founded stones engineers",
    time="the sun races across the sky over a tree: years pass, ages, waiting|years days centuries century decades ages later waited long time months",
    rise="bars grow into the sunrise: growth, money, prices, progress, power|grew growth rose rise soared increase increased money wages price prices rich economy higher built progress wealth profit",
    collapse="a tall tower breaks apart and falls: failure, end, defeat, crisis|collapse collapsed failed fail failure defeat defeated crisis broke ruin ruins bankrupt",
    giant="one huge figure stands before the moon over a tiny person: size, danger, something impressive|giant massive huge tall big powerful strong largest tough impossible dangerous monster feared stronger size",
    talk="people talk around a table under a lamp: meeting, question, decision, theory|asked said lunch meeting discussed decided agreed argued believe think scientists debate talk claimed suggested government",
    paper="a hand writes a document: report, law, book, study, name|wrote written report book law study published letter named called article theory records newspaper signed contract",
    dawn="the sun rises over two figures: hope, meaning, a new beginning, the end of the story|hope today remember reminds lesson future tomorrow new begin again still us",
    earth_far="Earth shrinks to a tiny dot: humanity, our place, the final thought|earth humanity planet universe world we our home")
SPACE_SHOT = dict(
    galaxy="a spiral galaxy fills the screen|galaxy universe cosmos milky",
    star_field="flying through endless stars|stars star billion planets habitable",
    galaxy_spread="a golden front crosses the galaxy: life or travellers spread|colonize spread travel travelers across expand million years cross",
    one_living_world="many dead planets and one living Earth: life is rare|rare planets life only unique alone worlds",
    world_burns="the lights of a planet burn out: a civilization destroys itself|destroy destroyed destruct war end climate extinct short die lifetimes collapse themselves",
    hidden_lights="lights in space switch off one by one: hiding, going silent|hide hiding hidden quiet silent silence secret fear dark forest avoid",
    tiny_signal="from the whole galaxy down to one tiny bubble: too far, too small|far distance signal signals radio message reach vast small tiny slow",
    listen="a radio telescope waits under the stars: searching, listening|listen listening search searched telescope radio signal signals detect seti evidence found heard")
WHO = dict(emu="emu emus ostrich", rat="rat rats mouse mice rodent rodents", horse="horse horses cavalry", cow="cow cows cattle buffalo bison", sheep="sheep goat goats", wolf="wolf wolves dog dogs fox coyote", lion="lion lions tiger tigers cat cats", elephant="elephant elephants mammoth mammoths",
    dinosaur="dinosaur dinosaurs", bird="bird birds pigeon pigeons", fish="fish shark sharks", whale="whale whales", king="king kings emperor queen pharaoh sultan pope", knight="knight knights roman romans legion viking vikings mongol mongols spartans samurai crusaders horde", soldier="soldier soldiers army troops military", farmer="farmer farmers peasant peasants",
    person="people person victims civilians workers humans population")
RIDE = dict(train="train trains railway railroad locomotive", airplane="plane planes airplane aircraft flight pilot", boat="steamship liner titanic ferry submarine", truck="truck trucks", car="car cars", rocket="rocket spacecraft", ship="sailboat sails caravel galleon fleet")
TOWN = dict(castle="castle medieval siege fortress kingdom knights plague", church="church medieval village monastery plague priest", temple="temple roman rome greek greece ancient", pyramid="pyramid pyramids egypt pharaoh", factory="factory industrial industry", city="city skyscraper modern downtown", house="village town farm houses")

def hits(text, table, sep="|"):
    """How often each entry's words occur in the text, best first."""
    w = words(text); n = {k: sum(w.count(x) for x in set(v.split(sep)[-1].split())) for k, v in table.items()}
    return sorted((k for k in n if n[k]), key=lambda k: -n[k]), n

def share_of(say):
    """'sixty percent', 'one third', 'half' -> the part of the crowd that dies."""
    t = say.lower(); part = {"half": .5, "a third": .33, "one third": .33, "two thirds": .67, "a quarter": .25, "three quarters": .75, "nine out of ten": .9}
    if "percent" in t or "%" in t: n = [x for x in numbers(t) if 0 < x <= 100]; return n[0]/100 if n else .7
    return next((v for k, v in part.items() if k in t.replace("-", " ")), .7)

def cast_for(say, art):
    """Who and what appears, read from the line first and the article second. No model needed."""
    count = art.setdefault("cast", {k: hits(art["text"], t)[0] for k, t in (("who", WHO), ("ride", RIDE), ("town", TOWN))})
    n = hits(art["text"], WHO)[1]; main = art.setdefault("star", next((k for k in count["who"] if k in hits(art["title"], WHO)[0]), None) or next((k for k in count["who"] if k not in ("person", "soldier", "king") and n[k] > max(15, n["person"])), "person"))
    here = hits(say, WHO)[0]; beasts = [k for k in here if k not in ("person", "soldier", "farmer", "king", "knight")]
    old = any(k in count["who"][:4] for k in ("knight",)) or hits(art["text"], TOWN)[1]["castle"] > 8; fighter = "knight" if old else "soldier"
    if beasts and main != "person" and beasts[0] == "bird": beasts = [main]  # "the birds" in an article about emus are emus
    who = beasts[0] if beasts else main if re.search(r"\b(they|them|their)\b", say.lower()) and main != "person" else here[0] if here else main
    if who == "soldier": who = fighter
    foe = fighter if who != fighter else main if main not in ("person", fighter) else fighter
    town = [k for k in count["town"] if hits(art["text"], TOWN)[1][k] >= 3][:2]; town = [k for k in town if not (old and k in ("city", "factory"))] or ["house"]
    ride = ([k for k in hits(say, RIDE)[0] if k != "boat"] or [k for k in count["ride"] if not old or k == "ship"] or ["ship"])[0]
    return dict(who=who, foe=foe, ride=ride, vehicle=ride if ride in ("truck", "car", "train") else fighter, town=town + ["house", "tree"], share=share_of(say), rings="planet" in say.lower())

def big_words(say, taken):
    """A title straight from the line when the model gives none: its number, else nothing."""
    k = re.search(r"\b(?:\d[\d,.]*|" + "|".join([*ONES, *TENS, "hundred"][11:]) + r")(?:[ -](?:" + "|".join([*ONES, *TENS, *BIG]) + r"))*(?: percent| years| days)?\b", say, re.I)
    t = k[0].strip(" .,").upper() if k else ""; return t if len(t) > 2 and t not in taken else ""

OBJECT = ["dna", "neuron", "atom", "molecule", "bacteria", "virus", "cell", "volcano", "chip", "robot", "crystal", "telescope", "black_hole", "gas_giant", "moon", "asteroid", "comet", "satellite", "lightbulb", "gears", "flask", "coins", "crown", "clock", "hourglass", "scales"]
SPACE = {"galaxy","earth","planet","gas_giant","moon","sun","black_hole","asteroid","comet"}
TINY = {"cell","bacteria","virus","dna","neuron","atom","molecule","chip"}
def tidy(s):
    if s["subject"] in SPACE | {"satellite"}: s["backdrop"] = "space"
    if s["subject"] in ("volcano", "telescope"): s["backdrop"], s["ground"] = "night", "plain"

def plan(art, model, log):
    import scenes as director, story
    m = Model(model)
    try:
        log("2/6 Finding facts"); fs = facts(m, art, log)
        log("3/6 Writing the script"); L = story.script(m, art, fs, log)
        for x in L: log("   " + x)
        t = m.ask("You write YouTube titles that are true and make people curious. Under 60 characters, no emojis, no clickbait lies.", "SCRIPT:\n" + "\n".join(L), obj(youtube_title=STR, mood=enum(MOODS)), .4)
        r = verify(art, dict(lines=[dict(say=x) for x in L], **t), log)
        log("4/6 Planning the scenes"); ph = photos(m, art, r, log); sc = director.plan(m, art, r, ph, log)
    finally: m.unload()  # free the memory before rendering
    return dict(topic=art["title"], url=art["url"], youtube_title=r["youtube_title"].strip(' "')[:95], mood=r["mood"],
        lines=[dict(say=l["say"], scene=s, evidence=l["evidence"][:2], flag=l.get("flag", "")) for l, s in zip(r["lines"], sc)])
