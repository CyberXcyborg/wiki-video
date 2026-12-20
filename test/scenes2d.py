"""python test/scenes2d.py out.jpg "plan" ... -> 3 frames of each plan, as they look in the finished video"""
import base64,json,sys; from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(ROOT),str(ROOT/"engine")]
import shoot
out,*plans=sys.argv[1:]; tl=ROOT/"test/out/t.json"; tl.parent.mkdir(exist_ok=True); D=5
tl.write_text(json.dumps(dict(duration=D*len(plans),scenes=[dict(start=i*D,dur=D,caps=[dict(a=i*D,b=i*D+D,text="This is where the caption sits,")],scene=dict(plan=p,title="TITLE HERE",label="and a label",color="blue",layout="scene")) for i,p in enumerate(plans)])))
with shoot.Stage(tl) as st:
    im=[]
    for i in range(len(plans)):
        for f in (.35,2.4,4.7): st.page.evaluate(f"draw({i*D+f})"); im.append(base64.b64encode(st.page.screenshot(type="jpeg",quality=80)).decode())
    print("errors:",st.errs, "sounds:",st.page.evaluate("sounds")[:6])
    q=st.b.new_page(viewport=dict(width=1640,height=100)); q.set_content('<body style="margin:0;display:grid;grid-template-columns:repeat(6,1fr);gap:4px">'+"".join(f'<img src="data:image/jpeg;base64,{i}" style="width:100%">' for i in im)); q.screenshot(path=out,full_page=True,type="jpeg",quality=88)
