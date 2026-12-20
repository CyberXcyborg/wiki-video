"""Small sound effects made from noise and tones, no files needed. Each returns a mono array at SR."""
import numpy as np
SR = 48000
rng = np.random.default_rng(3)
t_ = lambda s: np.arange(int(s*SR))/SR
def band(x, lo, hi):
    f = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1/SR); f *= 1/(1+(lo/np.maximum(q, 1))**4)/(1+(q/hi)**4); y = np.fft.irfft(f, len(x)); return y/(np.abs(y).max()+1e-9)
noise = lambda s, lo, hi: band(rng.standard_normal(int(s*SR)), lo, hi)
fade = lambda x, a=.02, b=.2: x*np.minimum(1, np.minimum(np.arange(len(x))/(a*SR), np.arange(len(x))[::-1]/(b*SR)))
def thump(f0, f1, s, d):  # a drum-like drop in pitch
    t = t_(s); return np.sin(2*np.pi*(f1*t + (f0-f1)*(1-np.exp(-t*18))/18))*np.exp(-t*d)
def steps(every, s, lo, hi, g=1.):
    x = np.zeros(int(s*SR))
    for k, a in enumerate(np.arange(0, s-.15, every)):
        n = noise(.1, lo, hi)*np.exp(-t_(.1)*45)*(.7+.3*(k % 2)); i = int(a*SR); x[i:i+len(n)] += n*g
    return fade(x, .05, .5)
def make(k, left):
    """k = kind of sound, left = seconds until the shot ends"""
    L = max(.6, min(left, 12))
    if k == "hit": t = t_(.9); return thump(140, 42, .9, 6) + .6*noise(.9, 80, 2500)*np.exp(-t*11)
    if k == "thud": return thump(110, 45, .5, 10)*.8
    if k == "boom": t = t_(2.6); return 1.1*thump(95, 28, 2.6, 2.2) + .8*noise(2.6, 30, 900)*np.exp(-t*2.1)
    if k == "thunder": t = t_(2.8); return noise(2.8, 40, 700)*np.exp(-t*1.5)*(.6+.4*np.sin(t*23)) + .8*noise(2.8, 400, 6000)*np.exp(-t*16)
    if k == "crash": t = t_(2.0); return noise(2., 60, 2600)*np.exp(-t*2.2)*(.55+.45*np.abs(np.sin(t*31))) + .7*thump(90, 35, 2., 3)
    if k == "rumble": t = t_(min(L, 3)); return fade(band(rng.standard_normal(len(t)), 25, 130), .3, .8)*.9
    if k == "shot": t = t_(.45); return noise(.45, 200, 7000)*np.exp(-t*26) + .6*thump(150, 60, .45, 14)
    if k == "arrow": t = t_(.4); return noise(.4, 1500, 6000)*np.exp(-((t-.12)/.07)**2)*.5
    if k == "splash": t = t_(1.0); return noise(1., 500, 5500)*np.exp(-t*5)*np.minimum(t*40, 1)*.6
    if k == "sink": t = t_(min(L, 3.5)); n = len(t); return fade(band(rng.standard_normal(n), 60, 420)*(.6+.4*np.sin(t*7.3)*np.sin(t*2.1)), .4, .9)*.8
    if k == "fire": n = int(L*SR); x = band(rng.standard_normal(n), 120, 900)*.4; c = (rng.random(n) < 14/SR)*rng.random(n); return fade(x + 2.2*band(np.convolve(c, np.exp(-np.arange(500)/70), "same"), 700, 7000)*.35, .5, .5)*.7
    if k == "steps": return steps(.3, min(L, 2.6), 150, 1400)*.45
    if k == "gallop": return steps(.135, min(L, 3.2), 70, 700)*.6
    if k == "engine": t = t_(min(L, 3)); return fade((np.sign(np.sin(2*np.pi*46*t))*.3 + np.sin(2*np.pi*92*t)*.4)*(.8+.2*np.sin(t*40)), .4, .7)*.3
    if k == "rise": t = t_(1.5); return sum(np.sin(2*np.pi*f*t)*np.exp(-np.maximum(t-a, 0)*3)*(t > a) for f, a in ((523, 0), (659, .12), (784, .24), (1047, .36)))*np.minimum(t*8, 1)*.13
    if k == "fall": t = t_(1.5); return sum(np.sin(2*np.pi*f*t)*np.exp(-np.maximum(t-a, 0)*3)*(t > a) for f, a in ((784, 0), (622, .16), (523, .32)))*np.minimum(t*8, 1)*.13
    if k == "off": t = t_(.6); return np.sin(2*np.pi*(220*t-120*t**2))*np.exp(-t*7)*.5
    if k == "whoosh": t = t_(.55); return noise(.55, 300, 3500)*np.exp(-((t-.25)/.11)**2)*.32
    if k == "rain": n = int(L*SR); return fade(band(rng.standard_normal(n), 900, 7000), .3, .4)*.16
    if k == "sea": n = int(L*SR); t = np.arange(n)/SR; return fade(band(rng.standard_normal(n), 120, 1100)*(.6+.4*np.sin(t*1.5)), .4, .5)*.2
    if k == "wind": n = int(L*SR); t = np.arange(n)/SR; return fade(band(rng.standard_normal(n), 150, 650)*(.6+.4*np.sin(t*.9+1)), .5, .5)*.12
    if k == "night": t = t_(L); return fade(np.sin(2*np.pi*4100*t)*(np.sin(2*np.pi*21*t) > .2)*((t % 1.1) < .4), .4, .5)*.02
    raise KeyError(k)
def track(sounds, cuts, n):
    """All effects of the film on one stereo track; places spread a little left and right."""
    x = np.zeros((2, n + SR*4)); last = {}
    for s in [dict(t=c-.25, k="whoosh", end=c+1) for c in cuts[1:]] + sounds:
        if s["t"]-last.get(s["k"], -9) < .2 or s["t"] < 0: continue
        last[s["k"]] = s["t"]; y = make(s["k"], s["end"]-s["t"]); i = int(s["t"]*SR); p = .5+.16*np.sin(s["t"]*5); x[0, i:i+len(y)] += y*(1-p)*1.4; x[1, i:i+len(y)] += y*p*1.4
    return x[:, :n]
if __name__ == "__main__":
    for k in "hit thud boom thunder crash rumble shot arrow splash sink fire steps gallop engine rise fall off whoosh rain sea wind night".split():
        y = make(k, 4.); assert np.isfinite(y).all() and .005 < np.abs(y).max() < 3, (k, np.abs(y).max())
    assert track([dict(t=1., k="boom", end=4)], [0, 2.], SR*5).shape == (2, SR*5); print("sounds ok")
