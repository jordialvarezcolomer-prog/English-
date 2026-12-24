"""Procedural, deterministic sound effects synced to the script -> public/audio/sfx.wav (61 s)."""
import numpy as np, wave, os
SR = 44100
import json
SYNC = json.load(open("src/lib/sync.json"))
def iw(c): return float(np.interp(c, [s for _, s in SYNC], [v for v, _ in SYNC]))  # story time -> video time
out = np.zeros(int(SR * 60.5))
rng = np.random.default_rng(7)
def t_(d): return np.linspace(0, d, int(SR * d), endpoint=False)
def add(at, s, g=1.0):
    i = max(0, int(iw(at) * SR)); n = min(len(s), len(out) - i)
    out[i:i + n] += s[:n] * g
def lp(x, a):
    y = np.empty_like(x); v = 0.0
    for i, s in enumerate(x): v += a * (s - v); y[i] = v
    return y
def whistle(d=0.5):
    t = t_(d); f = 2900 + 110 * np.sin(2 * np.pi * 38 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .02) * np.minimum(1, (d - t) / .08) * .45
def kick():
    t = t_(.22); return np.sin(2 * np.pi * np.cumsum(160 * np.exp(-t * 18) + 50) / SR) * np.exp(-t * 20) + lp(rng.standard_normal(len(t)), .25) * np.exp(-t * 60)
def whoosh(d=.45):
    t = t_(d); return lp(rng.standard_normal(len(t)), .08) * np.sin(np.pi * t / d) ** 2 * 1.6
def poof():
    t = t_(.7); return lp(rng.standard_normal(len(t)), .12) * np.exp(-t * 6) * 2 + np.sin(2 * np.pi * 70 * t) * np.exp(-t * 9)
def cluck(f=700):
    t = t_(.11); fr = f * (1 + .8 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    return (np.sin(ph) + .5 * np.sin(2 * ph) + .3 * np.sin(3 * ph)) * np.sin(np.pi * t / .11) * .35
def ding(f=1320):
    t = t_(.4); return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 9) * .4
def buzz():
    t = t_(.25); return np.sign(np.sin(2 * np.pi * 150 * t)) * np.exp(-t * 8) * .18
def roar(d=2.0):
    t = t_(d); return lp(rng.standard_normal(len(t)), .14) * np.minimum(1, t / .25) * np.minimum(1, (d - t) / 1.0) * 1.8

add(0.0, whistle(.45))
add(2.35, poof()); add(49.35, poof()); add(51.5, poof(), .8)
for s, e in ((2.45, 3.95), (49.45, 51.45)):
    x = s
    while x < e: add(x, cluck(rng.uniform(520, 900)), rng.uniform(.5, 1)); x += rng.uniform(.09, .2)
for k in (4.95, 5.75, 16.2, 41.05, 42.05, 45.45): add(k, kick())
add(39.95, kick(), .8)
for c in (4, 7, 10, 16, 19, 23, 27, 31, 35, 39, 44, 49, 54, 58): add(c - .2, whoosh(), .55)
add(5.15, ding(880)); add(6.0, ding(1175))
for x in (13.35, 14.15, 21.9, 28.3, 29.8, 39.2, 39.4): add(x, buzz())
add(14.4, ding()); add(17.0, whistle(.3)); add(17.0, whoosh(.8), 1.2)
add(8.75, ding(660)); add(24.6, ding(990)); add(37.6, ding(740))
t = t_(.9); add(44.0, np.sin(2 * np.pi * np.cumsum(300 + 900 * (t / .9) + 120 * np.sin(2 * np.pi * 14 * t)) / SR) * .22)
add(42.45, roar(2.2)); add(42.5, ding(523), 1)
for x in (55.9,): t = t_(1.2); add(x, np.sin(2 * np.pi * 55 * t) * np.exp(-t * 3), 1.1)
for i, x in enumerate((58.25, 58.55, 58.85, 59.15)): add(x, ding(660 * 1.12 ** i))
# stadium crowd: murmur bed with swells, "ooh" when the lone press fails, chant, goal eruption
tt = t_(60.5)
bed = lp(rng.standard_normal(len(tt)), .09) - lp(rng.standard_normal(len(tt)), .01) * .5
env = .34 + .08 * np.sin(2 * np.pi * .23 * tt) + .05 * np.sin(2 * np.pi * .71 * tt + 1)
for c, w, a in ((2.6, .8, .3), (6.3, .5, .45), (17.2, .9, .35), (40.0, .7, .45), (43.2, 1.6, .9), (55.0, 1.0, -.22), (60.0, 1.2, .3)):
    env += a * np.exp(-((tt - iw(c)) / w) ** 2)
beat = np.clip(np.sin(2 * np.pi * 1.9 * tt), 0, 1) ** 8
for a0, a1 in ((10.0, 15.8), (44.8, 49.0), (58.0, 61.0)):  # clapping chant
    env_c = ((tt > iw(a0)) & (tt < iw(a1))) * beat
    out += lp(rng.standard_normal(len(tt)), .5) * env_c * .12
out += bed * np.clip(env, .05, None) * np.minimum(1, tt / .15) * .85
out = np.tanh(out * .9) * .9
os.makedirs('public/audio', exist_ok=True)
with wave.open('public/audio/sfx.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
