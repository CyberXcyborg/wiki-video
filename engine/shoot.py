"""Opens player.html in headless Chromium. gallery(): stills of every part. video(): frames -> ffmpeg."""
import functools, http.server, json, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT, FPS = Path(__file__).resolve().parent.parent, 30

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Stage:
    def __init__(self, timeline):
        self.timeline = Path(timeline).resolve().relative_to(ROOT).as_posix()
    def __enter__(self):
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(args=["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"] if sys.platform == "darwin" else [])
        self.page = self.b.new_page(viewport={"width": 1080, "height": 1920}); self.errs = []
        self.page.on("console", lambda m: self.errs.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.errs.append(str(e)))
        try:
            self.page.goto(f"http://127.0.0.1:{self.srv.server_port}/engine/player.html?t=/{self.timeline}")
            self.page.wait_for_function("window.ready===true", timeout=60000)
        except Exception as e:
            self.__exit__(); raise RuntimeError("The scene engine did not start:\n" + "\n".join(self.errs)[:3000]) from e
        return self
    def __exit__(self, *a):
        self.b.close(); self.pw.stop(); self.srv.shutdown()
    def still(self, t, path): self.page.evaluate(f"draw({t})"); self.page.screenshot(path=str(path))

def video(stage, audio, out, tick=lambda i, n, jpg: None):
    n = round(stage.page.evaluate("duration") * FPS)
    ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg","-r",str(FPS),"-i","-","-i",str(audio),"-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000",
        "-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p","-c:v","libx264","-crf","20","-preset","medium","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
        "-c:a","aac","-b:a","256k","-movflags","+faststart","-t",str(n/FPS),str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        stage.page.evaluate(f"draw({i/FPS})"); jpg = stage.page.screenshot(type="jpeg", quality=96); ff.stdin.write(jpg); tick(i + 1, n, jpg)
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg could not write the video")
