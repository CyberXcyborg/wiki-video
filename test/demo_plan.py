"""Writes a ready plan (no model needed) to test voice, sound and drawing:  python test/demo_plan.py && ./make-video --plan test/out/demo/plan.json"""
import json, sys; from pathlib import Path; R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
from scenes import compile_scene
X = [("In 1666, one small bakery burned down a whole city.", "ONE BAKERY", "night plain away", "bakery 1 left normal,city 1 right giant", "bakery burns,city burns"),
 ("It started after midnight on Pudding Lane, in the house of a baker named Thomas Farriner.", "PUDDING LANE", "night plain still", "man 1 left normal,house 3 right normal", "man runs_from house,house burns"),
 ("London was built of wood, and the summer had been long and dry.", "BUILT OF WOOD", "day hills follow", "house 8 center small", "house appears"),
 ("The Lord Mayor came to look. He said it was nothing, and went back to bed.", "IT IS NOTHING", "night hills still", "king 1 left normal,house 2 right normal", "house burns,king moves_to house"),
 ("A strong wind pushed the flames from street to street.", "STRONG WIND", "storm plain follow", "fire 2 left big,house 4 right normal", "fire moves_to house,house burns"),
 ("People threw what they could into boats, and fled across the river.", "INTO THE BOATS", "night sea follow", "people 6 left normal,boat 2 right normal", "people moves_to boat,boat travels"),
 ("So how do you stop a fire like that? You blow up the houses in its way.", "BLOW IT UP", "night plain shake", "soldier 3 left normal,house 2 right normal", "house explodes"),
 ("After four days, more than thirteen thousand houses had burned.", "13,000 HOUSES", "dusk plain away", "house 12 center small", "house burns,house falls"),
 ("London was built again, this time in brick and stone.", "BUILT AGAIN", "dawn plain away", "worker 8 left small,city 1 right giant", "city grows"),
 ("And it all began with one oven, in one sleeping house.", "ONE OVEN", "night hills closer", "house 1 center big", "house glows")]
L = []
for say, title, look, things, events in X:
    s, g, c = look.split(); T = [dict(zip(("name", "count", "place", "size"), t.split())) for t in things.split(",")]; E = [dict(zip(("who", "does", "target"), e.split())) for e in events.split(",")]
    p, bad = compile_scene(dict(sky=s, ground=g, camera=c, things=T, events=E)); assert p and not bad, (say, bad)
    L.append(dict(say=say, scene=dict(layout="scene", look="tense", color="red", title=title, label="", kind="drawn", plan=p), evidence=[]))
(R/"test/out/demo").mkdir(parents=True, exist_ok=True)
(R/"test/out/demo/plan.json").write_text(json.dumps(dict(topic="Great Fire of London", youtube_title="Test", mood="tense", credits=[], lines=L)))
