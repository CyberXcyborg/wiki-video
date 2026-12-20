"""Script lines -> one planned scene each. The model directs; code checks that every scene can really be drawn."""
import json, re
from pathlib import Path
from writer import obj, arr, enum, STR, SPACE_SHOT, OBJECT, BIG, words, numbers, unsupported, support, big_words, tidy, share_of, cast_for, fits
from sound import spoken
D = json.loads((Path(__file__).parent/"engine/nouns.json").read_text()); NOUNS, SOLO, PAIR = D["nouns"], D["solo"], D["pair"]; KNOWN = set(NOUNS)
SKY, GROUND, CAM = "day dawn sunset night storm space".split(), "plain hills sea none".split(), "still closer away follow shake".split()
PLACE, SIZE = "far_left left center right far_right".split(), "tiny small normal big giant".split()
SPECIAL = dict(map_spread="a glowing front spreads over a map: a disease, an empire, an idea or people reach many countries", writing="a hand writes a document: a law, letter, book, report, contract",
    crowd_dies="figures in a big crowd dissolve into sparks one by one: many deaths, a share of people lost", endless_crowd="the camera rises over an endless crowd: thousands or millions of people",
    chosen_one="one figure in a dark crowd begins to glow: the first, the only one, someone special")
NEEDS = dict(map_spread=r"spread|across|countr|empire|reach|world|continent|everywhere", writing=r"wrote|writ|sign|law|letter|book|report|paper|treaty|rules|publish|contract|document", crowd_dies=r"die|dead|death|kill|lost their li|perish",
    endless_crowd=r"thousand|million|billion|crowd|everyone|everybody|people", chosen_one=r"\b(first|only|one|alone|chosen|nobody)\b")  # a special shot is allowed only when the line has such a word
ENGINE = dict(map_spread="spread", writing="paper", crowd_dies="perish", endless_crowd="multitude", chosen_one="one_of_many")
DOES = """falls (a person drops, a building collapses, a flying thing crashes), sinks, burns, explodes, appears, vanishes, lights_go_out, jumps, grows (rises out of the ground: something is built or becomes big), shakes, glows, travels (walks, drives, sails or flies on), spins
with a target: moves_to (goes to it), runs_from (flees), hits (crashes into or strikes), shoots, follows, circles (moves around it), talks_to, carries"""
SYSTEM = f"""You are a film director. The film is drawn with moving figures. For each line of the narration you plan one scene in which the same thing HAPPENS that the line says, so that someone watching without sound understands the story.

A scene has 1 to 4 things and 1 to 3 events.
THINGS you can use, only these words: {' '.join(NOUNS)}
EVENTS: {DOES}
SKY: {', '.join(SKY)}. GROUND: {', '.join(GROUND)} (sea = water, none only in space). CAMERA: {', '.join(CAM)}.
PLACES from left to right: {', '.join(PLACE)}. SIZES: {', '.join(SIZE)}. COUNT: 1 to 18.

Rules:
- Show the real actors of the line. If the exact word is missing, take the closest one: a physicist is a scientist, a bakery is a house, the Titanic is a liner.
- SKY and GROUND already draw the sky, stars, sea and land. Use things for who and what is in them.
- The right one does the action. If a ship hits an iceberg and sinks: ship hits iceberg, then ship sinks.
- An idea or feeling becomes something we can see: "nobody answered" is one person under the night sky; "they failed" is the thing they tried to do, going wrong.
- Keep the same main figures through the film. Change sky, place and distance so that no two scenes look the same.
- 'title' is the big text on screen: 1 to 3 strong words from the line, or its key number ("1,500 DEAD", "SHE DANCES", "APRIL 14, 1912"). 'label' is a small line under it with 2 to 6 words that explain it, or empty.

EXAMPLES
"In 1666, one small bakery burned down a whole city." -> sky night, ground plain, camera away; things: bakery 1 left normal, city 1 right giant; events: bakery burns, city burns; title ONE BAKERY, label London, 1666
"The Lord Mayor came to look. He said it was nothing, and went back to bed." -> night, hills, still; man 1 left normal, house 2 right normal; house burns, man moves_to house; title "IT IS NOTHING"
"People threw what they could into boats, and fled across the river." -> night, sea, follow; people 6 left normal, boat 2 right normal; people moves_to boat, boat travels; title INTO THE BOATS
"So how do you stop a fire like that? You blow up the houses in its way." -> night, plain, shake; soldier 3 left normal, house 2 center normal, fire 1 right big; soldier moves_to house, house explodes; title BLOW IT UP
"London was built again, this time in brick and stone." -> dawn, plain, away; worker 8 left small, city 1 right giant; city grows; title BUILT AGAIN, label in brick and stone
"The ship broke in two and went down." -> night, sea, shake; liner 1 center giant, boat 3 left small; liner shakes, liner sinks; title BROKEN IN TWO
"She dances." -> day, none, closer; bee 1 center giant; bee spins; title SHE DANCES
"He won a Nobel Prize." -> sunset, hills, closer; scientist 1 left normal, king 1 right normal; king moves_to scientist, scientist glows; title NOBEL PRIZE"""

def keyof(n):
    """The drawable word closest to what the model wrote, or None."""
    n = re.sub(r"[^a-z_]+", "_", n.lower().strip()).strip("_"); c = [n, n.rstrip("s"), n[:-3] + "y" if n.endswith("ies") else n, n.split("_")[-1], n.split("_")[-1].rstrip("s"), n.split("_")[0]]
    return next((x for x in c if x in KNOWN), None)

def compile_scene(s):
    """The model's answer -> the engine's one-line plan. Returns (plan or None, what was wrong)."""
    T, bad = {}, []
    for t in s.get("things", [])[:4]:
        k = keyof(str(t.get("name", "")))
        if not k: bad.append(f'"{t.get("name")}" is not in the list of things'); continue
        if k not in T: T[k] = [k, min(18, max(1, int(t.get("count") or 1))), t["place"] if t.get("place") in PLACE else "center", t["size"] if t.get("size") in SIZE else "normal"]
    E = []
    for e in s.get("events", [])[:3]:
        w, d, g = keyof(str(e.get("who", ""))), e.get("does"), keyof(str(e.get("target") or ""))
        if w not in T: bad.append(f'event uses "{e.get("who")}", which is not one of the things in the scene'); continue
        if d in SOLO: x = f"{w} {d}"
        elif d in PAIR and g in T and (g != w or d == "hits" and T[w][1] > 1): x = f"{w} {d} {g}"
        elif d in PAIR: bad.append(f'"{w} {d}" needs a target that is another thing in the scene'); continue
        else: bad.append(f'"{d}" is not an event'); continue
        if x not in E: E.append(x)
    if not T: return None, bad or ["the scene has no things"]
    if len({t[2] for t in T.values()}) < len(T):  # two things on one spot: spread them in the order given
        for t, p in zip(T.values(), {1: ["center"], 2: ["left", "right"], 3: ["left", "center", "right"], 4: ["far_left", "left", "right", "far_right"]}[len(T)]): t[2] = p
    sky, gr = s.get("sky") if s.get("sky") in SKY else "day", s.get("ground") if s.get("ground") in GROUND else "plain"
    if sky == "space": gr = "none"
    elif gr == "none": gr = "plain"
    return f"{sky} {gr} {s.get('camera') if s.get('camera') in CAM else 'still'} | " + " ; ".join(" ".join(map(str, t)) for t in T.values()) + " | " + " ; ".join(E), bad if not E else []

def plan(m, art, r, ph, log):
    L = [l["say"] for l in r["lines"]]; N = len(L); allnum = numbers(art["text"]); space = len(re.findall(r"\b(galaxy|galaxies|stars|universe|planets?|space|cosmic)\b", art["text"].lower())) > 25
    sp = dict(SPECIAL) | ({k: v.split("|")[0] for k, v in SPACE_SHOT.items()} if space else {})
    for s in OBJECT:
        if any(fits(s, x) for x in L): sp["object_" + s] = f"a 3D {s.replace('_', ' ')} turns slowly in the light"
    vat = re.search(r"\b(storage|water|fuel|oil|gas|molasses|steel) tanks?\b", art["text"], re.I) and not re.search(r"\b(armou?red|panzer|infantry|tank (battle|crew|division|regiment)s?)\b", art["text"], re.I)  # a container, not an army tank
    thing = obj(name=STR, count=dict(type="integer", minimum=1, maximum=18), place=enum(PLACE), size=enum(SIZE)); event = obj(who=STR, does=enum(SOLO + PAIR), target=STR)
    one = obj(we_see=STR, kind=enum(["drawn", *sp]), sky=enum(SKY), ground=enum(GROUND), camera=enum(CAM), things=arr(thing, 1, 4), events=arr(event, 1, 3), title=STR, label=STR)
    extra = "\n\nBesides drawn scenes there are ready-made special shots. Use one only when the line says exactly that, and at most 3 in the film:\n" + "\n".join(f"{k}: {v}" for k, v in sp.items())
    script = "\n".join(f"{i+1}. {x}" for i, x in enumerate(L)); out, used = [], []
    for i, say in enumerate(L):
        before = "\n".join(f"{j+1}: {o['desc']}" for j, o in enumerate(out)) or "none"; note = ""; sc = None
        for k in range(3):
            s = m.ask(SYSTEM + extra, f"FILM ABOUT: {art['title']}\nNARRATION:\n{script}\n\nSCENES SO FAR:\n{before}\n\nPlan the scene for line {i+1}: \"{say}\"\n'we_see' first says in one short sentence what the viewer sees happen.{note}", one, .25 + .2*k)
            kind = s["kind"]
            if kind in NEEDS and not re.search(NEEDS[kind], say, re.I) or kind.startswith("object_") and not fits(kind[7:], say): kind = "drawn"
            if kind != "drawn" and (kind in used or len(used) >= (6 if space else 3) or i and out[-1]["kind"] != "drawn" and not space): kind = "drawn"
            if kind != "drawn": sc = {}; break
            p, bad = compile_scene(s)
            if p and vat: p = re.sub(r"\btank\b", "storage_tank", p)
            if p: sc = dict(plan=p)
            if p and not bad:  # the same lone figure doing the same thing again and again is boring
                who = lambda o: {x.split()[0] for x in o["desc"].split(" | ")[1].split(" ; ")} if " | " in o["desc"] else set()
                T = who(dict(desc=p)); same = [o for o in out if who(o) == T]
                if k == 2 or len(same) < 2 and not (out and same and same[-1] is out[-1]): break
                bad = [f"a scene with only {' and '.join(sorted(T))} was already shown. Show the line with at least one other thing that it speaks about, or somebody who reacts"]
            note = "\n\nYour last plan could not be drawn: " + "; ".join(bad[:4]) + ". Plan it again."
        if sc is None: sc = dict(plan="night hills still | person 1 center normal | person appears"); kind = "drawn"
        if kind == "drawn" and sc["plan"].startswith("day ") and sum(o["desc"].startswith(("day ", "dawn ", "sunset ")) for o in out[-1:]):  # never the same blue sky twice in a row
            last = out[-1]["desc"].split()[0]; sc["plan"] = dict(day=("sunset ", "dawn ")[i // 2 % 2], dawn="day ", sunset="day ")[last] + sc["plan"][4:]
        if kind != "drawn": used.append(kind)
        c = dict(layout="scene", look=r["mood"], color=dict(wonder="blue", tense="red", sad="purple", hopeful="gold")[r["mood"]], title=re.sub(r"\s+", " ", s["title"]).strip(" .,:;\"'").upper(), label=re.sub(r"\s+", " ", s["label"]).strip(" .\"'"), kind=kind, desc=sc.get("plan") or kind, **sc)
        if kind.startswith("object_"): c |= dict(shot="object", subject=kind[7:], backdrop="studio", ground="none", count="one", action="still", effect="dust", camera="push_in"); tidy(c)
        elif kind != "drawn": c |= dict(shot=ENGINE.get(kind, kind), cast=cast_for(say, art))
        near = {w[:4] for w in words(say + " " + art["title"])}; far = near | {w[:4] for e in support(say, art) for w in words(e)}; t = words(c["title"])  # text on screen comes from the line or the article
        if not t or set(t) <= set(BIG) or len(c["title"]) > 26 or sum(w[:4] in far for w in t) < len(t) or c["title"] in [o["title"] for o in out] or unsupported(c["title"], allnum): c["title"] = big_words(say, [o["title"] for o in out])
        if not c["title"] or len(c["label"]) > 46 or not {w[:4] for w in words(c["label"]) if len(w) > 3} <= far or unsupported(c["label"], allnum) or set(words(c["label"])) <= set(t): c["label"] = ""
        out.append(c); log(f"   {i+1:2}. {c['desc']}" + (f"   [{c['title']}]" if c["title"] else ""))
    for i, p in ph.items():
        if i < N and not re.search(r" (hits|sinks|burns|explodes|shoots|falls|runs_from|grows)\b", out[i].get("plan", "")): out[i] |= dict(layout="photo", photo=p)
    if not out[0]["title"]: out[0]["title"] = art["title"].upper()[:26]
    return out
