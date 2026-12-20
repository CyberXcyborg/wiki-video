"""Writes engine/nouns.json: every word the drawing engine has a picture for, grouped by shape family."""
import json,sys; from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(ROOT),str(ROOT/"engine")]
import shoot
tl=ROOT/"test/out/n.json"; tl.parent.mkdir(exist_ok=True); tl.write_text(json.dumps(dict(duration=2,scenes=[dict(start=0,dur=2,caps=[],scene=dict(plan="day plain still | man 1 center normal",title="",label="",color="blue",layout="scene"))])))
with shoot.Stage(tl) as st: k=st.page.evaluate("keys"); print(st.errs)
(ROOT/"engine/nouns.json").write_text(json.dumps(dict(nouns=k["nouns"],solo=k["solo"],pair=k["pair"]))); print(len(k["nouns"]),k["solo"],k["pair"],k["shots"])
