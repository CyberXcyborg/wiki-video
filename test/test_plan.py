import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scenes import compile_scene, keyof
T = lambda n, p="left", c=1: dict(name=n, count=c, place=p, size="normal"); E = lambda w, d, t="": dict(who=w, does=d, target=t)
p, bad = compile_scene(dict(sky="night", ground="sea", camera="shake", things=[T("Liner"), T("icebergs", "right")], events=[E("liner", "hits", "iceberg"), E("liner", "sinks")]))
assert p == "night sea shake | liner 1 left normal ; iceberg 1 right normal | liner hits iceberg ; liner sinks" and not bad, p
assert compile_scene(dict(things=[T("xylophone")], events=[]))[0] is None and keyof("wolves") is None or keyof("wolf") == "wolf"
p, bad = compile_scene(dict(sky="space", ground="sea", camera="x", things=[T("comet"), T("earth")], events=[E("comet", "hits", "moon")])); assert p.startswith("space none still | comet 1 left normal ; earth 1 right normal | ") and bad
assert "taxi hits taxi" in compile_scene(dict(things=[T("taxi", "left", 2)], events=[E("taxi", "hits", "taxi")]))[0]
print("plan checks ok")
