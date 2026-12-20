"""Narration (Kokoro) + synthesised music -> mix.wav and timeline."""
import math, re, wave
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro
SR, BEAT, HERE = 48000, .625, Path(__file__).parent
VOICES = dict(female="af_heart", male="am_michael", british_female="bf_emma", british_male="bm_george")
CHORDS = dict(wonder=[[38,57,60,65],[34,58,62,65],[41,57,60,67],[36,55,60,64]], tense=[[36,55,60,63],[36,56,60,63],[34,53,58,61],[35,53,59,62]],
              hopeful=[[36,55,60,64],[43,55,59,62],[33,57,60,64],[41,57,60,65]], sad=[[33,57,60,64],[41,57,60,65],[36,55,60,64],[40,56,59,64]])
O = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); T = ". . twenty thirty forty fifty sixty seventy eighty ninety".split()
two = lambda n: O[n] if n < 20 else T[n//10] + (" " + O[n%10] if n%10 else "")
def spoken(s):
    """Years and units the way a narrator says them."""
    def year(m):
        a, b = divmod(int(m[1]), 100); tail = "s" if m[2] else ""
        w = (two(a//10) + " thousand" + (" " + two(b) if b else "")) if a in (10, 20) and b < 10 else two(a) + " " + ("hundred" if b == 0 else "oh " + O[b] if b < 10 else two(b))
        return (w[:-1] + "ies" if tail and w.endswith("y") else w + tail)
    s = re.sub(r"\b(1[0-9]\d\d|20\d\d)(s?)\b(?! (?:years|people|kilomet|met|miles|tons|degrees|percent))", year, s)
    for a, b in (("%", " percent"), ("°C", " degrees Celsius"), ("km/h", "kilometers per hour"), (" km", " kilometers"), ("BCE", "B C E"), ("BC", "B C"), ("AD", "A D"), ("&", "and"), ("—", ", "), ("–", " to ")): s = re.sub(re.escape(a) + (r"\b" if a[-1].isalpha() else ""), b, s)
    return s

WEAK = set("a an the of to in on at by for from with and or but that than as is are was were be its their our his her it they we has have had about only over into".split())
def phrases(s, best=24):
    """Split a line into short captions at the most natural places (cheapest set of breaks)."""
    w = s.split(); cost = [0.] + [1e9]*len(w); back = [0]*(len(w)+1)
    for j in range(1, len(w)+1):
        for i in range(max(0, j-8), j):
            n = len(" ".join(w[i:j])); last = w[j-1]; c = cost[i] + 3 + (n-best)**2/30 + (40 if n > 40 else 0)
            if j < len(w):
                c += -7 if last[-1] in ".?!" else -4 if last[-1] in ",;:" else 9 if last.lower() in WEAK else 0
                if last[-1].isalnum() and (last[0].isupper() and w[j][0].isupper() or last[0].isdigit() or w[j].strip(".,").lower() in ("million", "billion", "years", "percent", "ad", "bc")): c += 8
            if c < cost[j]: cost[j], back[j] = c, i
    out, j = [], len(w)
    while j: out.append(" ".join(w[back[j]:j])); j = back[j]
    return out[::-1]

def make(plan, out, voice="female", target=60.):
    tts = Kokoro(str(HERE/"models/kokoro-v1.0.onnx"), str(HERE/"models/voices-v1.0.bin")); vid = VOICES[voice]; lang = "en-gb" if vid[0] == "b" else "en-us"
    def speak(s, speed):
        x, sr = tts.create(spoken(s), voice=vid, speed=speed, lang=lang); assert sr*2 == SR
        x = np.fft.irfft(np.fft.rfft(x), 2*len(x))*2; i = np.flatnonzero(np.abs(x) > .004); return x[i[0]:i[-1]+1]
    L = plan["lines"]; pre, post = .2, .3
    # the question nearest the middle gets a held, almost silent moment
    mid = [i for i, l in enumerate(L) if l["say"].rstrip().endswith("?") and 0 < i < len(L)-1]; hush = min(mid, key=lambda i: abs(i-len(L)/2)) if mid else None
    def lengths(secs, extra=0.): return [max(2, math.ceil((pre + d + post + extra + (1.9 if i == len(L)-1 else 1.1 if i == hush else 0))/BEAT - .25))*BEAT for i, d in enumerate(secs)]
    clips = [speak(l["say"], 1.) for l in L]; secs = [len(x)/SR for x in clips]  # then speak faster or slower, or pause longer, to hit the target length
    speed = min(np.arange(.9, 1.17, .02), key=lambda v: abs(sum(lengths([d/v for d in secs])) - target) + 4*abs(v-1)); clips = [speak(l["say"], float(speed)) for l in L]; secs = [len(x)/SR for x in clips]
    D = lengths(secs, min(np.arange(0, .9, .1), key=lambda x: abs(sum(lengths(secs, x)) - target)))
    scenes, put, t = [], [], 0.
    for i, (l, x) in enumerate(zip(L, clips)):
        d = len(x)/SR; a = t + pre; put.append((a, x)); P = phrases(l["say"]); n = sum(len(p)+2 for p in P); caps = []
        for p in P: b = a + d*(len(p)+2)/n; caps.append(dict(a=round(a, 3), b=round(b, 3), text=p)); a = b
        end = t + D[i]
        scenes.append(dict(start=t, dur=end-t, caps=caps, scene=l["scene"])); t = end
    N = int(t*SR); v = np.zeros(N+SR)
    for a, x in put: i = int(a*SR); v[i:i+len(x)] += x
    v = v[:N]*.8/np.abs(v).max(); mus = music(N, t, [s["start"] for s in scenes], scenes[hush] if hush is not None else None, plan["mood"], v)
    return dict(duration=t, scenes=scenes), v, mus

def mix(v, mus, sounds, cuts, path):
    """Voice on top, music and effects below it; both duck while somebody speaks."""
    import soundfx
    k = int(.12*SR); c = np.cumsum(np.concatenate([[0], np.abs(v)])); lev = np.zeros(len(v)); lev[k//2:k//2+len(v)-k+1] = (c[k:]-c[:-k])/k
    fx = soundfx.track(sounds, cuts, len(v))*.34*(1-.45*np.clip(lev/.06, 0, 1)); x = mus + v + fx; x *= .89/np.abs(x).max()
    with wave.open(str(path), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x.T*32767).astype("<i2").tobytes())

def music(N, T_, cuts, hush, mood, voice):
    rng, tt, hz = np.random.default_rng(len(cuts)), np.arange(N)/SR, lambda m: 440*2**((m-69)/12); mus = np.zeros((2, N)); ch = CHORDS.get(mood, CHORDS["wonder"]); L = 8*BEAT
    for j in range(math.ceil(T_/L)):
        env = np.interp(tt, [j*L-.9, j*L+.9, (j+1)*L-.9, (j+1)*L+.9], [0,1,1,0]) if j else np.interp(tt, [L-.9, L+.9], [1,0])
        for n in ch[j%4]:
            for c, det in ((0,.9985),(1,1.0015)):
                for h, g in ((1,1),(2,.28),(3,.1)): mus[c] += env*g*.05*np.sin(2*np.pi*hz(n)*det*h*tt + n*h)
    e = np.arange(int(1.2*SR))/SR; pulse = .5*np.sin(2*np.pi*(48*e+9*(1-np.exp(-e*30))/3))*np.exp(-e*6)*np.minimum(e*200,1)
    def hit(w, s, pan=.5):
        i = int(w*SR); m = min(len(s), N-i)
        if m > 0: mus[0,i:i+m] += s[:m]*(1-pan); mus[1,i:i+m] += s[:m]*pan
    third = cuts[len(cuts)//4]
    for k in range(int(T_/BEAT)):
        b = k*BEAT
        if cuts[1] <= b < cuts[-1] and k%2 == 0: hit(b, pulse)
        if third <= b < cuts[-1]:
            for q in range(2): n = ch[int(b/L)%4][1+(2*k+q)%3]+12; hit(b+q*BEAT/2, .1*np.sin(2*np.pi*hz(n)*e)*np.exp(-e*5)*np.minimum(e*300,1), .25+.5*((2*k+q)%2))
    for c in cuts[1:]: hit(c, pulse*1.1)
    g = np.interp(tt, [0, T_-1.6, T_-.05], [1, .9, 0])
    if hush: a, z = hush["start"], hush["start"]+hush["dur"]; g *= np.interp(tt, [a-.2, a+.9, z-.12, z+.05], [1, .1, .1, 1])
    mus *= g; n = int(2.6*SR); ir = rng.standard_normal((2, n))*np.exp(-np.arange(n)/SR*2.4); nf = 2**math.ceil(math.log2(N+n))
    wet = np.fft.irfft(np.fft.rfft(mus, nf)*np.fft.rfft(ir, nf), nf)[:, :N]; mus = mus/np.abs(mus).max() + .55*wet/np.abs(wet).max()
    k = int(.12*SR); c = np.cumsum(np.concatenate([[0], np.abs(voice)])); lev = np.zeros(N); lev[k//2:k//2+N-k+1] = (c[k:]-c[:-k])/k
    return mus*.42/np.abs(mus).max()*(1-.5*np.clip(lev/.06, 0, 1))
