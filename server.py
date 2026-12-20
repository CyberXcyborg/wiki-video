"""The page: one box for the link, a small window that shows the work, a button to download.   Start it with: Start Wiki Video.command"""
import json, secrets, sys, threading, time, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote
HERE = Path(__file__).resolve().parent; PORT = 8765
J = dict(state="idle", step=0, note="", log=[], done=0, total=0, title="", file="", error="", started=0., took=0); PIC = [b""]; LOCK = threading.Lock(); KEY = secrets.token_urlsafe(16)

def work(link):
    import make_video
    def log(s):
        s = s.rstrip(); J["log"].append(s)
        if s[:2] in ("1/", "2/", "3/", "4/", "5/", "6/"): J["step"], J["note"] = int(s[0]), s[4:]
        elif s.startswith("   ") and not J["title"] and J["step"] == 1: J["title"] = s.strip().split(":")[0]
    def frame(i, n, jpg):
        J["done"], J["total"] = i, n
        if i % 10 == 1 or i == n: PIC[0] = jpg
    try:
        video = make_video.make(link, log=log, frame=frame); J.update(state="done", file=video.relative_to(HERE/"videos").as_posix())
    except SystemExit as e: J.update(state="error", error=str(e))
    except Exception as e:
        traceback.print_exc(); J.update(state="error", error="No internet connection. Check it and press the button again." if "urlopen" in str(e) or "timed out" in str(e) else f"Something broke: {str(e)[:300]}")
    J["took"] = time.time() - J["started"]

def wiki(link):
    u = urlparse(link if "://" in link else "https://" + link); h = (u.hostname or "").lower()
    return u.scheme in ("http", "https") and (h == "wikipedia.org" or h.endswith(".wikipedia.org")) and u.path.startswith("/wiki/") and len(u.path) > 6

class Page(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, kind="application/json", code=200, **head):
        body = body if isinstance(body, bytes) else json.dumps(body).encode(); self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        for k, v in head.items(): self.send_header(k.replace("_", "-"), v)
        self.end_headers(); self.wfile.write(body)
    def ours(self): return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")  # other web pages cannot reach this program
    def video(self, name):
        f = (HERE/"videos"/unquote(name)).resolve()
        return f if f.suffix == ".mp4" and f.is_relative_to(HERE/"videos") and f.is_file() else None
    def do_GET(self):
        if not self.ours(): return self.send(dict(error="no"), code=403)
        p = urlparse(self.path).path
        if p == "/": return self.send((HERE/"page.html").read_text().replace("__KEY__", KEY).encode(), "text/html; charset=utf-8")
        if p == "/status": return self.send(J | dict(now=time.time(), log=J["log"][-60:]))
        if p == "/frame.jpg": return self.send(PIC[0], "image/jpeg", 200 if PIC[0] else 404)
        if p == "/films": return self.send([dict(file=f.relative_to(HERE/"videos").as_posix(), name=f.parent.name.replace("-", " ")) for f in sorted((HERE/"videos").glob("*/*.mp4"), key=lambda f: -f.stat().st_mtime)])
        if p.startswith(("/video/", "/download/")):
            f = self.video(p.split("/", 2)[2])
            if not f: return self.send(dict(error="not found"), code=404)
            n = f.stat().st_size; a, z, code = 0, n-1, 200; r = self.headers.get("Range", "")
            if r.startswith("bytes="):  # Safari only plays a video that can be read in parts
                try: x, _, y = r[6:].partition("-"); a, z = (int(x), min(int(y) if y else n-1, n-1)) if x else (max(0, n-int(y)), n-1); code = 206
                except ValueError: a, z, code = 0, n-1, 200
            if a > z: return self.send(dict(error="range"), code=416)
            self.send_response(code); self.send_header("Content-Type", "video/mp4"); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(z-a+1))
            if code == 206: self.send_header("Content-Range", f"bytes {a}-{z}/{n}")
            if p.startswith("/download/"): self.send_header("Content-Disposition", f'attachment; filename="{f.name}"')
            self.end_headers()
            with f.open("rb") as h:
                h.seek(a); left = z-a+1
                try:
                    while left and (b := h.read(min(left, 1 << 20))): self.wfile.write(b); left -= len(b)
                except (BrokenPipeError, ConnectionResetError): pass
            return
        self.send(dict(error="not found"), code=404)
    def do_POST(self):
        if not self.ours() or self.headers.get("X-Key") != KEY: return self.send(dict(error="Please reload this page."), code=403)
        if self.path != "/make": return self.send(dict(error="not found"), code=404)
        try: q = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 5000))); link = str(q["link"]).strip()
        except (ValueError, KeyError, TypeError): return self.send(dict(error="Please paste a link."), code=400)
        if not wiki(link): return self.send(dict(error="This is not a Wikipedia article link. It should look like https://en.wikipedia.org/wiki/Honey_bee"), code=400)
        with LOCK:
            if J["state"] == "working": return self.send(dict(error="A video is being made right now. Please wait until it is finished."), code=409)
            J.update(state="working", step=0, note="Starting", log=[], done=0, total=0, title="", file="", error="", started=time.time(), took=0); PIC[0] = b""
        threading.Thread(target=work, args=(link,), daemon=True).start(); self.send(dict(ok=True))

if __name__ == "__main__":
    try: srv = ThreadingHTTPServer(("127.0.0.1", PORT), Page)
    except OSError: print("Wiki Video is already running."); webbrowser.open(f"http://127.0.0.1:{PORT}"); sys.exit()
    print(f"Wiki Video is running. Open http://127.0.0.1:{PORT} in your browser.\nKeep this window open while a video is being made. Close it to stop.", flush=True)
    if "--no-browser" not in sys.argv: webbrowser.open(f"http://127.0.0.1:{PORT}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
