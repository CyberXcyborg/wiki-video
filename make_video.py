"""Link in, finished vertical video out.   ./make-video https://en.wikipedia.org/wiki/Fermi_paradox"""
import argparse, json, re, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE/"engine")]
import article, writer, sound, shoot
MODEL = "gemma4:12b"

def make(link="", plan_file=None, voice="female", seconds=60, model=MODEL, log=print, frame=lambda i, n, jpg: None):
    """The whole job. log gets every step as text, frame gets every finished picture. Returns the video's path."""
    t0 = time.time()
    if plan_file:
        out = Path(plan_file).resolve().parent; plan = json.loads(Path(plan_file).read_text()); log(f"Using {plan_file}")
    else:
        log("1/6 Reading the article"); art = article.load(link); log(f"   {art['title']}: {len(art['text'].split())} words, {len(art['photos'])} free photos")
        plan = writer.plan(art, model, log); slug = re.sub(r"[^a-z0-9]+", "-", art["title"].lower()).strip("-")[:50] or "video"
        out = HERE/"videos"/slug; n = 2
        while out.exists(): out = HERE/"videos"/f"{slug}-{n}"; n += 1
        out.mkdir(parents=True); credits = [art["credit"] + " " + art["url"]]
        for i, l in enumerate(plan["lines"]):
            s = l["scene"]
            if "photo" not in s: continue
            ph = art["photos"][s.pop("photo")]; f = out/f"photo{i+1}{'.png' if '.png' in ph['url'].lower()[-5:] else '.jpg'}"
            try: f.write_bytes(article.get(ph["url"])[0]); s["photo"] = f.name; credits.append(f"Photo: {ph['artist']}, {ph['license']}, {ph['page']}")
            except OSError: s["layout"] = "scene"  # photo not reachable: the drawn scene is used instead
        plan["credits"] = credits; (out/"plan.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    log("5/6 Recording voice and music"); tl, voice_, music = sound.make(plan, out, voice, seconds); tl["seed"] = len(plan["topic"])
    for s in tl["scenes"]:
        if s["scene"].get("photo"): s["scene"] = s["scene"] | {"photo": "/" + (out/s["scene"]["photo"]).relative_to(HERE).as_posix()}
    (out/"timeline.json").write_text(json.dumps(tl)); log(f"   {tl['duration']:.0f} seconds")
    log("6/6 Drawing the video"); video = out/f"{out.name}.mp4"
    with shoot.Stage(out/"timeline.json") as st:
        dark = [i+1 for i, r in enumerate(st.page.evaluate("report")) if r["hi"] < .12]
        sound.mix(voice_, music, st.page.evaluate("sounds"), [s["start"] for s in tl["scenes"]], out/"mix.wav")
        shoot.video(st, out/"mix.wav", video, frame)
        if st.errs: log("   Engine messages: " + "; ".join(dict.fromkeys(st.errs))[:400])
    (out/"mix.wav").unlink()
    flags = [f'Line {i+1}: {l["flag"]}' for i, l in enumerate(plan["lines"]) if l.get("flag")] + [f"Scene {i} is very dark" for i in dark]
    (out/"check-before-upload.md").write_text(f"# {plan['youtube_title']}\n\n" + ("**Please check:**\n" + "".join(f"- {f}\n" for f in flags) + "\n" if flags else "") + "Every spoken line, with the closest sentences in the article. Read them side by side:\n\n" +
        "".join(f"{i+1}. **{l['say']}**\n" + ("".join(f"   - Article: \"{e}\"\n" for e in l["evidence"]) or "   - Question only, nothing to check\n") for i, l in enumerate(plan["lines"])))
    (out/"youtube-description.txt").write_text(plan["youtube_title"] + "\n\n" + " ".join(l["say"] for l in plan["lines"][:2]) + "\n\nSources and credits:\n" + "\n".join(plan["credits"]) + "\n\nNarration: AI voice (Kokoro). Animation: computer generated.\n")
    log(f"Done in {(time.time()-t0)/60:.1f} minutes: {video.relative_to(HERE)}")
    if flags: log("Please check: " + "; ".join(flags))
    return video

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Turn a Wikipedia or article link into a finished 60-second video.")
    p.add_argument("link", nargs="?"); p.add_argument("--voice", choices=sound.VOICES, default="female"); p.add_argument("--seconds", type=int, default=60, choices=range(45, 76), metavar="45-75")
    p.add_argument("--model", default=MODEL, help="any model installed in Ollama"); p.add_argument("--plan", help="re-make a video from its (edited) plan.json")
    a = p.parse_args(); link = a.link or "" if a.plan else a.link or input("Paste a Wikipedia or article link and press Enter: ").strip()
    if not link and not a.plan: raise SystemExit("No link given.")
    make(link, a.plan, a.voice, a.seconds, a.model, lambda s: print(s, flush=True), lambda i, n, jpg: print(f"\r   {100*i//n}%", end="\n" if i == n else "", flush=True) if i % 30 == 0 or i == n else None)
