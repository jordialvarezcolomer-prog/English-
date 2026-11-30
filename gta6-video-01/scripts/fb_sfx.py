"""Football satire: SFX + comedic pizzicato music (with abrupt cuts on punchlines). Synthetic, no downloads."""
import json, sys, numpy as np, wave
from scipy.signal import butter, sosfilt
OUT = sys.argv[1]; sr = 24000; rng = np.random.default_rng(11)
D = json.load(open(f'{OUT}/src/football/fbsegments.json')); N = int((D['dur'] + 2.0) * sr)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'bandpass', fs=sr, output='sos'), x)
lp = lambda x, f: sosfilt(butter(2, f, 'low', fs=sr, output='sos'), x)
hp = lambda x, f: sosfilt(butter(2, f, 'high', fs=sr, output='sos'), x)
T = lambda d: np.arange(int(d * sr)) / sr
noise = lambda d: rng.normal(0, 1, int(d * sr))
def add(buf, t, sig, g=1.0):
    i = int(max(0, t) * sr); sig = sig[:max(0, len(buf) - i)]; buf[i:i + len(sig)] += sig * g
def env(n, a=0.005, r=0.05):
    e = np.ones(n); na, nr = max(1, int(a * sr)), max(1, int(r * sr)); e[:na] = np.linspace(0, 1, na); e[-nr:] = np.minimum(e[-nr:], np.linspace(1, 0, nr)); return e
def whoosh(d=0.35, lo=300, hi=3500, up=True):
    n = int(d * sr); x = noise(d); out = np.zeros(n)
    for i in range(0, n, 480):
        k = i / n; c = lo + (hi - lo) * (k if up else 1 - k); seg = x[max(0, i - 480):i + 480]
        out[i:i + 480] = bp(seg, max(60, c * 0.6), min(sr / 2 - 200, c * 1.5))[min(i, 480):min(i, 480) + len(out[i:i + 480])]
    return out * np.sin(np.linspace(0, np.pi, n)) ** 1.4 * 0.7
def thump(f0=95, d=0.18): x = T(d); return np.sin(2 * np.pi * (f0 * np.exp(-x * 9) + 38) * x) * np.exp(-x * 20)
def ding(f=880, d=0.5): x = T(d); return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2 * f * x)) * np.exp(-x * 7) * 0.6
def scratch(): d = 0.5; x = T(d); f = 900 + 500 * np.sin(2 * np.pi * 9 * x); s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / sr)) * 0.4 + hp(noise(d), 1500) * 0.5; return s * np.concatenate([np.linspace(0, 1, 200), np.ones(len(x) - 200)]) * np.exp(-x * 3)
def groan(d=1.8): n = int(d * sr); x = T(d); f = 180 - 60 * x / d; s = sum(np.sin(2 * np.pi * np.cumsum(f * m) / sr) for m in (1, 2, 3.1, 4.2)) + 0.4 * noise(d); s = bp(s, 200, 1400); return s * np.sin(np.linspace(0, np.pi, n)) ** 1.2 * 0.5
def boo(d=1.5): return groan(d) * 0.8
def gasp(d=0.6): return bp(noise(d), 400, 3500) * np.sin(np.linspace(0, np.pi, int(d * sr))) ** 1.6 * 0.6
def buzz(d, f=150): x = T(d); return (np.sign(np.sin(2 * np.pi * f * x)) * 0.35 + hp(noise(d), 3000) * 0.18) * env(len(x), 0.02, 0.03)
def powerdown(d=0.7): x = T(d); f = 230 * np.exp(-x * 5.5); return np.sign(np.sin(2 * np.pi * np.cumsum(f) / sr)) * 0.35 * np.exp(-x * 4)
def beep(f=1000, d=0.16): x = T(d); return np.sin(2 * np.pi * f * x) * 0.5 * env(len(x), 0.004, 0.02)
def crack(): d = 0.25; x = T(d); return (hp(noise(d), 1800) * np.exp(-x * 40) + 0.8 * np.sin(2 * np.pi * 140 * x) * np.exp(-x * 25)) * 0.9
def whistle(d=0.6, f=2900): x = T(d); f0 = f + 60 * np.sin(2 * np.pi * 28 * x); return (np.sin(2 * np.pi * np.cumsum(f0) / sr) * 0.4 + 0.1 * hp(noise(d), 3000)) * env(len(x), 0.02, 0.05)
def shutter(): d = 0.12; x = T(d); return (hp(noise(d), 2500) * np.exp(-x * 60) * 0.7 + np.sin(2 * np.pi * 900 * x) * np.exp(-x * 90) * 0.3)
def rocket(d=1.5): x = T(d); f = 300 * np.exp(x * 1.8); return (np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.25 + hp(noise(d), 2000) * 0.25) * np.exp(-x * 1.2)
def flyby(d=1.6): n = int(d * sr); return lp(noise(d), 900) * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.5
def stamp(): return np.concatenate([thump(70, 0.25) * 1.2]) + hp(noise(0.12), 800)[:int(0.12 * sr)].mean() * 0
def coin(): return ding(1568, 0.35) * 0.7 + np.pad(ding(2093, 0.3) * 0.5, (0, int(0.05 * sr)))
def sadtrombone():
    out = []
    for f, d in ((392, 0.5), (370, 0.5), (349, 0.5), (330, 1.1)):
        x = T(d); w = np.sin(2 * np.pi * np.cumsum(f * (1 + (0.02 * np.sin(2 * np.pi * 6 * x) if f == 330 else 0) * np.ones_like(x)) * np.ones_like(x)) / sr); w = (w + 0.5 * np.sign(w)) * 0.3
        out.append(lp(w, 1200) * env(len(x), 0.04, 0.12))
    return np.concatenate(out)
def tweet(): x = T(0.3); f = 3200 + 1200 * np.sin(2 * np.pi * 14 * x); return np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.25 * env(len(x), 0.01, 0.1)
def boing(): x = T(0.5); f = 220 + 160 * np.sin(2 * np.pi * 5 * x) * np.exp(-x * 4); return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-x * 5) * 0.6
def static(d=0.7): return hp(noise(d), 800) * 0.35 * (rng.random(int(d * sr)) > 0.3)
S = np.zeros(N)
SC = D['scenes']
for sc in SC[1:]: add(S, sc['start'] - 0.12, whoosh(0.3), 0.55)
add(S, 0.0, whoosh(1.5, 150, 900), 0.3)
# hook
add(S, 2.1, static(0.7), 0.7); add(S, 2.45, scratch(), 1.0); add(S, 2.7, groan(1.9), 0.9); add(S, 4.2, thump(60, 0.3), 1.1); add(S, 4.55, thump(80, 0.2), 0.7)
for t in np.arange(0.2, 3.0, 0.04): pass
def roar(d, lo=250, hi=1900, am=3.0):
    n = int(d * sr); x = T(d); base = bp(noise(d), lo, hi) * (0.6 + 0.4 * np.sin(2 * np.pi * am * x + 1)); voc = sum(np.sin(2 * np.pi * np.cumsum(190 * (1 + 0.04 * np.sin(2 * np.pi * (2 + k) * x)) * (1 + 0.31 * k)) / sr) for k in range(4)); voc = bp(voc, 300, 1500) * 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * 1.7 * x))
    return (base + voc) * np.minimum(1, x / 0.3) * np.minimum(1, (d - x) / 0.5)
add(S, 3.0, roar(5.2) , 0.9); add(S, 3.2, boo(2.4), 0.55); add(S, 5.2, gasp(0.8), 0.5)
for k in range(9): add(S, 3.2 + k * 0.55 + (k % 3) * 0.07, whoosh(0.35, 400, 1600, True), 0.35); add(S, 3.8 + k * 0.5, ding(2300 + 200 * (k % 3), 0.18), 0.25)
# loss counter ticks
for i in range(5): add(S, 10.1 + i * 0.5, ding(330 if i in (1, 4) else 247, 0.25), 0.6); add(S, 10.1 + i * 0.5, thump(110, 0.12), 0.5)
add(S, 14.2, sadtrombone(), 0.65)
# fan + clippers
add(S, 18.35, buzz(1.2, 150), 0.8); add(S, 19.55, powerdown(0.8), 0.9); add(S, 19.9, thump(90, 0.2), 0.6); add(S, 20.1, gasp(0.5), 0.5)
add(S, 22.4, boing(), 0.7); add(S, 22.9, tweet(), 0.8); add(S, 23.2, tweet(), 0.6)
# tunnel / shaw
for k in range(7): add(S, 26.3 + k * 0.27, thump(70, 0.12), 0.45)
add(S, 29.1, whoosh(0.9, 500, 1800, False), 0.35)
add(S, 30.55, crack(), 1.0); add(S, 30.7, groan(0.8), 0.45)
for k in range(5): add(S, 30.9 + k * 0.5, beep(1000, 0.16), 0.55)
add(S, 31.1, whoosh(0.5), 0.5)
add(S, 33.4, beep(1000, 1.0), 0.45)
# match
add(S, 33.9, whistle(0.55), 0.8)
for k in range(9): add(S, 34.4 + k * 0.75, thump(130, 0.1), 0.5)
add(S, 41.0, thump(60, 0.25), 1.0); add(S, 41.1, boo(1.4), 0.6)
for k, t in enumerate((44.2, 44.9, 45.5)): add(S, t, whistle(0.25, 2800), 0.6)
add(S, 46.6, whistle(0.25, 3000), 0.5)
# miss + vip
add(S, 49.0, gasp(0.7), 0.7); add(S, 52.62, thump(55, 0.3), 1.2); add(S, 52.62, hp(noise(0.08), 900) * np.exp(-T(0.08) * 30), 0.8); add(S, 52.8, rocket(1.6), 0.8); add(S, 53.2, flyby(1.6), 0.7); add(S, 54.0, groan(1.2), 0.5)
add(S, 57.25, stamp(), 1.3); add(S, 57.3, crack() * 0.5, 0.6); add(S, 58.2, gasp(0.4), 0.5); add(S, 59.0, coin(), 0.8)
# press
add(S, 60.1, whistle(0.3), 0.8); add(S, 60.5, whistle(0.3), 0.8); add(S, 60.9, whistle(0.7), 0.8); add(S, 61.2, groan(1.4), 0.5)
t = 62.0
while t < 71.0: add(S, t, shutter(), 0.7 + 0.3 * rng.random()); t += 0.12 + rng.random() * 0.45
add(S, 67.05, ding(784, 0.6), 0.7); add(S, 68.2, whoosh(0.3), 0.5); add(S, 70.9, boing(), 0.5); add(S, 71.3, ding(523, 0.5), 0.6)
add(S, 0.0, lp(noise(D['dur'] + 2), 600) * 0.012, 1.0)   # distant stadium rumble
# ---- music: mocking oom-pah + nasal kazoo taunt, gated on punchlines
Mu = np.zeros(N); BPM = 126; beat = 60 / BPM
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def tuba(f, d=0.26):
    x = T(d); w = np.sign(np.sin(2 * np.pi * f * x)) * 0.5 + np.sin(2 * np.pi * f * x); return lp(w, 700) * np.exp(-x * 9) * 0.8
def brass(f, d=0.14):
    x = T(d); w = sum(np.sin(2 * np.pi * f * m * x) / m for m in (1, 2, 3, 4)); return bp(w, 400, 2200) * np.exp(-x * 18) * 0.5
def kazoo(f, d=0.22, vib=1.0):
    x = T(d); fr = f * (1 + 0.012 * vib * np.sin(2 * np.pi * 6.5 * x)); w = ((np.cumsum(fr) / sr) % 1.0 - 0.5) * 2; w = bp(w, 500, 1700) * 1.6 + bp(w, 1700, 3200) * 0.5; return w * env(len(x), 0.012, 0.06) * 0.6
def slidewhistle(up=False, d=0.6):
    x = T(d); f = (700 + 1500 * x / d) if up else (2200 - 1500 * x / d); return np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.32 * env(len(x), 0.02, 0.08)
CH = [(48, 55), (55, 50), (53, 48), (55, 43)]   # bass root / fifth per bar: C G F G (low)
RIFF = [79, 76, None, 79, 79, 76, None, None]   # nyah-nyah taunt
bars = int(D['dur'] / (4 * beat)) + 2
for bar in range(bars):
    r, fth = CH[bar % 4]; t0 = bar * 4 * beat
    for bt in range(4):
        t = t0 + bt * beat
        if bt in (0, 2): add(Mu, t, tuba(hz(r if bt == 0 else fth), 0.28), 1.0)
        else: add(Mu, t, brass(hz(r + 24), 0.15) + brass(hz(r + 28), 0.15) + brass(hz(r + 31), 0.15), 0.55)
    for j, nn in enumerate(RIFF):
        if nn is None: continue
        shift = {0: 0, 1: -2, 2: -4, 3: -2}[bar % 4]
        add(Mu, t0 + j * beat * 0.5, kazoo(hz(nn + shift), 0.22), 0.9)
    if bar % 4 == 3: add(Mu, t0 + 3.5 * beat, kazoo(hz(67), 0.4), 0.8)
for sc in D['scenes'][1:]: add(Mu, sc['start'] - 0.1, slidewhistle(False, 0.45), 0.55)
CUTS = [(2.4, 2.9), (19.5, 20.6), (30.4, 33.9), (41.0, 42.4), (52.6, 55.2), (57.2, 59.4), (67.0, 68.5), (71.3, 99)]
g = np.ones(N)
for a, b in CUTS: g[int(a * sr):int(b * sr)] = 0
g = lp(g, 40); Mu *= g
def save(a, name, peak, rms=None):
    a = a / max(1e-6, abs(a).max()) * peak; w = wave.open(f'{OUT}/public/audio/{name}', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a * 32767).astype('<i2').tobytes()); w.close()
save(S, 'fb_sfx.wav', 0.9); save(Mu, 'fb_music.wav', 0.7); print('ok')
