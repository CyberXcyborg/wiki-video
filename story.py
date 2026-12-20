"""Article -> script. A local model writes; code checks every number and name; the model corrects itself against the article."""
import re
from writer import Model, obj, arr, enum, STR, MOODS, BIG, numbers, unsupported, invented, words, support, loose, facts

EXAMPLES = """EXAMPLE 1, article "Great Fire of London":
1. In 1666, one small bakery burned down a whole city.
2. It started after midnight on Pudding Lane, in the house of a baker named Thomas Farriner.
3. London was built of wood, and the summer had been long and dry.
4. The Lord Mayor came to look. He said it was nothing, and went back to bed.
5. By morning, three hundred houses were gone.
6. A strong wind pushed the flames from street to street.
7. People threw what they could into boats, and fled across the river.
8. So how do you stop a fire like that? You blow up the houses in its way.
9. After four days, more than thirteen thousand houses had burned.
10. London was built again, this time in brick and stone.
11. And it all began with one oven, in one sleeping house.

EXAMPLE 2, article "Fermi paradox":
1. Our galaxy should be full of alien life. So why is it so quiet?
2. The Milky Way has at least a hundred billion stars.
3. Perhaps three hundred million of them have a planet where life could exist.
4. And life has had more than ten billion years to spread.
5. In 1950, the physicist Enrico Fermi asked the obvious question. Where is everybody?
6. Maybe life is incredibly rare.
7. Maybe civilizations destroy themselves.
8. Or maybe they are just too far away to notice us.
9. We have been listening for more than sixty years. So far, nothing.
10. So either someone is out there, or in this entire galaxy, this is it.

EXAMPLE 3, article "Honey bee":
1. One spoon of honey is the life's work of twelve bees.
2. Each of them flew to thousands of flowers, and carried the nectar home, drop by drop.
3. But a hive is dark. So how does a bee tell the others where the flowers are?
4. She dances.
5. She runs in a straight line, shaking her body, again and again.
6. The direction of the dance points to the flowers. The length tells how far to fly.
7. The other bees follow her in the dark, and feel every step.
8. Then they fly out, straight to a field they have never seen.
9. The man who understood this, Karl von Frisch, won a Nobel Prize.
10. So the next time you taste honey, remember. Somebody danced for it."""
RULES = """You write narration for 60-second vertical videos. Millions of people watch your videos to the end, because each one is a real story.
- Simple spoken English. Short sentences. A 12-year-old understands every word.
- Line 1 is the most surprising true thing in the article. No question words like "Did you know", no "Imagine", no "In this video".
- Then tell it in order, so that each line makes the viewer want the next one. It is a story, never a list.
- Each line shows one thing we can SEE: someone does something, or something happens. Use concrete nouns and strong verbs.
- Every fact, number and name comes from the article. Never mix up who did what. Never add anything.
- Say what it cost: if people died, were saved, or something huge was lost or won, one line gives that number.
- Every line matters to the main idea. Leave out side stories and people who change nothing.
- The whole family can watch: nothing about sex, body waste or gore.
- Introduce a person the first time: "the physicist Enrico Fermi". Use at most 3 names and 5 numbers in the whole script. Round numbers.
- The last line is short and gives people a feeling. It connects back to line 1. No moral lesson, no "this reminds us"."""
BAN = r"\b(imagine|did you know|in this video|let's|the (text|article)|reminds us|this story|teaches us)\b"
LO, HI = 112, 142

def problems(L, nums, known, name=""):
    """What is wrong with a draft, in words the model can act on."""
    out, n = [], sum(len(s.split()) for s in L)
    W = [w[:3] for w in words(name) if w not in ("the", "of", "and", "a", "in")]; top = {w[:3] for s in L[:2] for w in words(s)}
    if W and sum(w in top for w in W) * 2 < len(W): out.append(f'Nobody knows what this is about. Line 1 or line 2 must say the name: "{name}".')
    if not LO <= n <= HI: out.append(f"It has {n} words. It must have {LO+8} to {HI-6}. " + ("Add one concrete detail from the article to some lines." if n < LO else "Cut the weakest words or the weakest line."))
    for i, s in enumerate(L):
        bad = [f"{b:g}" for b in unsupported(s, nums)] + invented(s, known)
        if bad: out.append(f'Line {i+1}: "{", ".join(bad)}" is not in the article. Remove it or use the right one.')
        if re.search(BAN, s, re.I): out.append(f"Line {i+1} uses a forbidden phrase.")
        if re.search(r"\b(sperm|semen|sex|sexual|penis|f(a)?eces|f(a)?ecal|excrement|urine)\b", s, re.I): out.append(f"Line {i+1} is not for the whole family. Tell another fact there.")
        if len(s.split()) > 25: out.append(f"Line {i+1} is too long. Make it shorter.")
    st = [s.split()[0].lower() for s in L if s.split()]
    for w in set(st):
        if st.count(w) > 3: out.append(f'{st.count(w)} lines start with "{w}". Vary the beginnings.')
    if len({s.lower() for s in L}) < len(L): out.append("Some lines repeat.")
    return out

NOTES = obj(name=STR, main_idea=STR, who=arr(STR, 1, 5), timeline=arr(STR, 5, 9), most_surprising=STR, the_cost=STR, how_it_ends=STR)
def script(m, art, fs, log):
    text = art["text"]; known = set(words(text)) | set(words(art["title"])); nums = numbers(text); body = text[:15000]
    F = "\n".join(f"- {f['fact']}" for f in fs); src = f"ARTICLE \"{art['title']}\":\n{body}\n\nMORE FACTS FROM LATER IN THE ARTICLE:\n{F}\n\n"
    clean = lambda L: [s for s in (re.sub(r"^\d+[.)]\s*", "", re.sub(r"\s+", " ", x)).strip(' "') for x in L) if len(words(s)) > 1]
    N = m.ask("You read an article and take exact notes for a story teller. Every note says clearly who did what, or what causes what. Use only the article.",
        src + "Take notes. 'name': the one to three words everybody knows this topic by, for example Titanic, honey bee, Great Fire of London. 'main_idea': the topic in one simple sentence. 'who': the people, groups or things in the story and what each one is. 'timeline': what happens, step by step, in the right order (for a thing or an idea: how it works, step by step). 'most_surprising': the one true fact that makes people stop and listen. 'the_cost': how many died, were saved, or what was lost or won, with the number from the article. 'how_it_ends': how it ends or what it means now.", NOTES, .2)
    log("   main idea: " + N["main_idea"])
    notes = f"Main idea: {N['main_idea']}\nWho: " + "; ".join(N["who"]) + "\nWhat happens, in order:\n" + "\n".join(f"{i+1}. {x}" for i, x in enumerate(N["timeline"])) + f"\nMost surprising: {N['most_surprising']}\nWhat it cost: {N['the_cost']}\nHow it ends: {N['how_it_ends']}"
    sch = obj(lines=arr(STR, 9, 11)); tries = []
    ask = f"NOTES ABOUT \"{art['title']}\":\n{notes}\n\nMORE FACTS YOU MAY USE:\n{F}\n\nWrite the script: 10 or 11 lines, {LO+8} to {HI-6} words together. Line 1 is the most surprising fact, told with the name {N['name']} so that everybody knows at once what this is about. Line 2 says when and where it happens or what the thing is. Then follow the order of the notes to the end."
    for k in range(2):
        L = clean(m.ask(RULES + "\n\n" + EXAMPLES, ask, sch, .5 + .15*k)["lines"])
        for r in range(2):
            P = problems(L, nums, known, N['name'])
            if not P: break
            L = edit(m, art, L, P)
        P = problems(L, nums, known, N['name']); tries.append((len(P), k, L)); log(f"   draft {k+1}: {sum(len(s.split()) for s in L)} words" + (f", {len(P)} things left to fix" if P else ", clean"))
    tries.sort(key=lambda t: t[:2]); top = [t[2] for t in tries if t[0] == tries[0][0]]; pick = 0
    if len(top) > 1:
        pick = m.ask("You are the editor of a channel with millions of viewers. You choose the script that a viewer who knows nothing about the topic understands best, that is true to the notes, has the strongest first line and flows as one story.",
            f"NOTES:\n{notes}\n\n" + "\n\n".join(f"SCRIPT {i+1}:\n" + "\n".join(L) for i, L in enumerate(top)), obj(weak_points=arr(STR, len(top), len(top)), best=dict(type="integer", minimum=1, maximum=len(top))), .1)["best"] - 1
    keep = []
    L = top[min(max(pick, 0), len(top)-1)]
    for i, s in enumerate(L):  # every line alone against the article; a line that cannot be made true is left out
        new, bad = check(m, art, s, keep[-1] if keep else "", L[i+1] if i+1 < len(L) else "")
        if bad and i == len(L)-1:  # a corrected ending is true but flat: write a new one from the lines that are already checked
            new = next((e for e in m.ask(RULES, "SCRIPT SO FAR:\n" + "\n".join(keep) + f"\n\nThe last line is missing. Write 3 different last lines for this story about {N['name']}, 5 to 14 words each. They say no new facts, only what the script already told, and connect back to line 1: \"{keep[0]}\"", obj(endings=arr(STR, 3, 3)), .7)["endings"] if not check(m, art, e, keep[-1])[1]), new)
        if bad and i == 0:  # the same for the first line: it must stay exciting
            for e in m.ask(RULES, f"NOTES:\n{notes}\n\nThis first line was rejected: \"{s}\"\nReason: {'; '.join(bad)}\n\nWrite 4 other first lines for this story, 8 to 18 words each. Each one is the most surprising true thing in the notes, said in plain spoken words like a friend would tell it, and says the name {N['name']}.", obj(openings=arr(STR, 4, 4)), .7)["openings"]:
                if not check(m, art, e, "", L[1])[1] and not unsupported(e, nums) and not invented(e, known): new = e; break
        ok = len(new.split()) > 3 and not unsupported(new, nums) and not invented(new, known) and new.lower() not in [k.lower() for k in keep]
        if bad: log(f"   corrected: {s}" if ok else f"   left out: {s}")
        if ok: keep.append(new)
    if len(keep) < 7: raise SystemExit("The model could not write a script that matches the article. Please try again, or try another article.")
    return keep

CLAIM = obj(claim=STR, sentence=dict(type="integer", minimum=0, maximum=10), it_says=STR, article_and_line=enum(["agree", "disagree", "not_found"]))
def check(m, art, say, before="", after=""):
    """One line, alone, against the article sentences closest to it. Returns (line or its corrected version, what was wrong)."""
    if "lead" not in art: support(say, art); art["lead"] = art["sents"][:3]
    ev = list(dict.fromkeys(support(say, art, 7) + art["lead"]))[:10]
    r = m.ask("You are a strict fact checker. You compare one line of a script with numbered sentences from an article. The proof can be in any sentence, so read all of them. The line may use simpler words or round numbers. But who did what to whom, when it happened, in which order (before, during, after) and what caused what (because, so, making) must match. Feelings and pictures of speech are true unless they say something false.",
        f"TOPIC: {art['title']}\nTHE LINE BEFORE: {before or 'none'}\nLINE TO CHECK: \"{say}\"\nTHE LINE AFTER: {after or 'none'}\n\nARTICLE SENTENCES:\n" + "\n".join(f"{i+1}. {x[:500]}" for i, x in enumerate(ev)) +
        f"\n\nSplit the line \"{say}\" into its 1 to 5 claims. Time words and causes are claims of their own. For each claim: 'sentence' is the number of the sentence that speaks about it (0 if none does), 'it_says' what that sentence says about exactly this, 'article_and_line': do the two say the same thing? agree, disagree (the article says something else) or not_found. 'corrected': the line with as few words changed as possible so that every claim is true, in simple spoken English, at most 22 words. Leave out what cannot be proven. It must be clear to somebody who only hears the script, and not repeat the line before or the line after. Copy the line if everything is true.",
        obj(claims=arr(CLAIM, 1, 5), corrected=STR), .1)
    bad = [f"{c['claim']} -> {c['it_says']}" for c in r["claims"] if c["article_and_line"] != "agree"]
    return (re.sub(r"\s+", " ", r["corrected"]).strip(' "') if bad else say), bad

def edit(m, art, L, P):
    """Reads every line next to the article sentences closest to it and returns the corrected lines."""
    ev = "\n".join(f"LINE {i+1}: {s}\n  ARTICLE: " + " | ".join(x[:320] for x in support(s, art, 3)) for i, s in enumerate(L))
    r = m.ask(RULES + "\nNow you are the fact checker and editor of such a script.",
        f"SCRIPT ABOUT \"{art['title']}\". Under each line are the closest sentences of the article.\n{ev}\n\n" + ("PROBLEMS FOUND BY THE COMPUTER:\n" + "\n".join("- " + p for p in P) + "\n\n" if P else "") +
        "Give all the lines again in order. Change only what the problems ask for, and lines that do not follow from the line before. Every other line stays word for word.", obj(lines=arr(STR, len(L), len(L))), .2)
    return [re.sub(r"^(LINE )?\d+[.):]\s*", "", re.sub(r"\s+", " ", x)).strip(' "') for x in r["lines"] if len(words(x)) > 1]
