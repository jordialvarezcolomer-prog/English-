"""Synthesises SFX + tense broadcast bed and mixes them under the Kokoro narration.
usage: mix.py events.json voice_dir out.wav
"""
import sys, json
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
EV = json.load(open(sys.argv[1]))
VDIR = sys.argv[2]
OUT = sys.argv[3]
TOTAL = EV["total"]
N = int(SR * (TOTAL + 0.6))
rng = np.random.default_rng(1234)


def t_(d):
    return np.arange(int(SR * d)) / SR


def lp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "low")
    return signal.lfilter(b, a, x)


def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "high")
    return signal.lfilter(b, a, x)


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], "band")
    return signal.lfilter(b, a, x)


def noise(d):
    return rng.standard_normal(int(SR * d))


def env_exp(d, tau, attack=0.002):
    t = t_(d)
    e = np.exp(-t / tau)
    a = np.minimum(1, t / max(attack, 1e-4))
    return e * a


def fade(x, a=0.004, b=0.01):
    x = x.copy()
    na, nb = int(SR * a), int(SR * b)
    if na > 0:
        x[:na] *= np.linspace(0, 1, na)
    if nb > 0:
        x[-nb:] *= np.linspace(1, 0, nb)
    return x


# ------------------------------------------------------------------ sfx generators (mono)
def s_kick(g=1.0):
    d = 0.35
    t = t_(d)
    f = 55 + 120 * np.exp(-t / 0.03)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)
    slap = lp(noise(d), 1800) * np.exp(-t / 0.018) * 0.9
    click = hp(noise(d), 2500) * np.exp(-t / 0.004) * 0.25
    return fade((body * 1.0 + slap + click) * g * 0.9)


def s_header(g=1.0):
    d = 0.3
    t = t_(d)
    f = 70 + 70 * np.exp(-t / 0.04)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.08)
    sl = lp(noise(d), 900) * np.exp(-t / 0.03) * 0.7
    return fade((body + sl) * g * 0.8)


def modal(freqs, amps, decays, d, base=1.0):
    t = t_(d)
    y = np.zeros_like(t)
    for f, a, dc in zip(freqs, amps, decays):
        y += a * np.sin(2 * np.pi * f * base * t + rng.uniform(0, 6.28)) * np.exp(-t / dc)
    return y


def s_clang(g=1.0):
    d = 1.3
    t = t_(d)
    base = 310
    ratios = [1, 1.52, 2.3, 2.76, 4.1, 5.43, 6.9, 8.93, 11.3]
    amps = [1, .8, .7, .75, .5, .45, .3, .25, .15]
    decs = [0.45, 0.38, 0.3, 0.33, 0.22, 0.18, 0.12, 0.1, 0.07]
    y = modal([base * r for r in ratios], amps, decs, d)
    tr = bp(noise(d), 800, 7000) * np.exp(-t / 0.012) * 1.6          # hard impact transient
    boom = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.12) * 0.8       # hollow bin body
    y = y * 0.55 + tr + boom
    return fade(y * g * 0.8, 0.001, 0.05)


def s_post(g=1.0):
    d = 1.6
    t = t_(d)
    base = 1180
    ratios = [1, 2.0, 2.74, 3.9, 5.2, 6.7]
    amps = [1, .7, .55, .35, .22, .12]
    decs = [0.9, 0.55, 0.4, 0.3, 0.2, 0.12]
    y = modal([base * r for r in ratios], amps, decs, d)
    tr = bp(noise(d), 2000, 9000) * np.exp(-t / 0.006) * 1.3
    th = np.sin(2 * np.pi * 140 * t) * np.exp(-t / 0.05) * 0.6
    return fade((y * 0.45 + tr + th) * g * 0.75, 0.001, 0.08)


def s_board(g=1.0):
    d = 0.3
    t = t_(d)
    y = bp(noise(d), 250, 1100) * np.exp(-t / 0.05) * 1.5 + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.05) * 0.5
    return fade(y * g * 0.7)


def s_net(g=1.0, soft=False):
    d = 0.9 if not soft else 0.5
    t = t_(d)
    y = lp(noise(d), 1400) * np.exp(-t / (0.22 if not soft else 0.12)) * 0.8
    y += hp(noise(d), 3000) * np.exp(-t / 0.1) * 0.12
    y += np.sin(2 * np.pi * 80 * t) * np.exp(-t / 0.09) * 0.6
    return fade(y * g * (0.9 if not soft else 0.6), 0.003, 0.05)


def formant_noise(d, f1, f2, q=0.9):
    n = noise(d)
    return bp(n, f1 * (1 - 0.25), f1 * (1 + 0.25), 2) * 1.0 + bp(n, f2 * 0.8, f2 * 1.2, 2) * 0.6


def s_groan(g=1.0):
    d = 1.9
    t = t_(d)
    n = noise(d)
    # vowel 'ooh' -> 'ahh' formants gliding down (crowd sigh)
    y = np.zeros_like(t)
    for k, (f1a, f1b, f2a, f2b) in enumerate([(380, 300, 900, 700), (420, 330, 1000, 800), (350, 280, 850, 650)]):
        seg = signal.lfilter(*signal.butter(2, [f1a * 0.8 / (SR / 2), f1a * 1.2 / (SR / 2)], "band"), noise(d))
        seg2 = signal.lfilter(*signal.butter(2, [f2a * 0.85 / (SR / 2), f2a * 1.15 / (SR / 2)], "band"), noise(d))
        y += seg * (1.2 - k * 0.2) + 0.5 * seg2
    # add voiced component (many detuned 'voices')
    voiced = np.zeros_like(t)
    for v in range(14):
        f0 = rng.uniform(95, 190) * (1 - 0.22 * t / d)
        voiced += np.sin(2 * np.pi * np.cumsum(f0) / SR + rng.uniform(0, 6.28)) * rng.uniform(0.4, 1)
    voiced = bp(voiced, 250, 1600) * 0.06
    e = np.minimum(1, t / 0.25) * np.exp(-np.maximum(0, t - 0.35) / 0.7)
    return fade((y * 0.5 + voiced) * e * g * 1.3, 0.01, 0.1)


def s_whoosh(g=1.0, dur=0.55, up=True):
    t = t_(dur)
    n = noise(dur)
    out = np.zeros_like(t)
    # swept bandpass via blocks
    nb = 24
    bl = len(t) // nb
    for i in range(nb):
        u = i / (nb - 1)
        fc = 300 * (14 ** (u if up else 1 - u))
        seg = bp(n[i * bl:(i + 1) * bl + 1], fc * 0.7, fc * 1.4, 2)
        out[i * bl:i * bl + len(seg)] += seg[:len(out[i * bl:i * bl + len(seg)])]
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return fade(out * e * 1.8 * g, 0.01, 0.03)


def s_pop(g=1.0):
    d = 0.3
    t = t_(d)
    f = 700 + 700 * np.exp(-t / 0.05)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
    y += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * np.exp(-t / 0.04)
    y += hp(noise(d), 4000) * np.exp(-t / 0.006) * 0.25
    return fade(y * g * 0.32, 0.001, 0.03)


def s_tick(g=1.0):
    d = 0.05
    t = t_(d)
    y = np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.005)
    return fade(y * g * 0.15, 0.0005, 0.005)


def s_stinger(g=1.0):
    d = 1.8
    t = t_(d)
    sub = np.sin(2 * np.pi * (38 + 40 * np.exp(-t / 0.1)) * t) * np.exp(-t / 0.5)
    hit = lp(noise(d), 900) * np.exp(-t / 0.06) * 0.8
    rev = hp(noise(d), 2500) * np.exp(-t / 0.5) * 0.08
    return fade((sub * 1.0 + hit + rev) * g * 0.8, 0.002, 0.1)


def s_ring(g=1.0):
    d = 1.4
    t = t_(d)
    f = 440 * (2 ** np.clip(t / 0.5, 0, 1))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5)
    y += 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * np.exp(-t / 0.4)
    y += 0.3 * np.sin(2 * np.pi * np.cumsum(f * 3.0) / SR) * np.exp(-t / 0.2)
    y *= 1 + 0.15 * np.sin(2 * np.pi * 7 * t)
    return fade(y * g * 0.25, 0.01, 0.1)


def s_linedraw(g=1.0):
    d = 0.8
    t = t_(d)
    f = 250 * (7 ** (t / d))
    y = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.35
    y = lp(y, 2600) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7
    y += hp(noise(d), 5000) * 0.05 * np.sin(np.pi * np.clip(t / d, 0, 1))
    return fade(y * g * 0.4, 0.01, 0.05)


def s_riser(g=1.0, d=6.2):
    t = t_(d)
    n = noise(d)
    out = np.zeros_like(t)
    nb = 60
    bl = len(t) // nb
    for i in range(nb):
        u = i / (nb - 1)
        fc = 220 * (24 ** u)
        seg = bp(n[i * bl:(i + 1) * bl + 1], fc * 0.8, fc * 1.25, 2)
        out[i * bl:i * bl + len(seg)] += seg[:len(out[i * bl:i * bl + len(seg)])]
    e = (t / d) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(110 * (4 ** (t / d))) / SR) * 0.35
    y = (out * 1.4 + tone) * e
    return fade(y * g * 0.55, 0.05, 0.02)


def s_slowmo(g=1.0):
    d = 1.6
    t = t_(d)
    f = 900 * np.exp(-t / 0.5) + 60
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7) * 0.5
    y += lp(noise(d), 600) * np.exp(-t / 0.4) * 0.5
    return fade(y * g * 0.7, 0.01, 0.2)


def s_whistle(g=1.0):
    # triple referee whistle: pea whistle = ~2.9kHz tone + fast trill + breath
    d = 1.2
    y = np.zeros(int(SR * d))
    for (a, b) in [(0.0, 0.15), (0.2, 0.35), (0.4, 0.6)]:
        n = int((b - a) * SR)
        t = np.arange(n) / SR
        f = 2900 + 60 * np.sin(2 * np.pi * 5 * t)
        ph = np.cumsum(f) / SR
        trill = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 31 * t)) * 0.7
        w = (np.sin(2 * np.pi * ph) + 0.35 * np.sin(2 * np.pi * 2 * ph)) * trill
        w += 0.25 * bp(noise(b - a), 2400, 4200)[:n]
        e = np.minimum(1, t / 0.01) * np.minimum(1, (b - a - t) / 0.02)
        i0 = int(a * SR)
        y[i0:i0 + n] += w * e
    return y * g * 0.38


def s_rewind(g=1.0):
    d = 1.1
    t = t_(d)
    sq = np.sin(2 * np.pi * np.cumsum(900 + 2600 * (t / d) ** 1.5 + 120 * np.sin(2 * np.pi * 14 * t)) / SR) * 0.3
    wh = bp(noise(d), 1500, 7000) * 0.5 * (1 + 0.6 * np.sin(2 * np.pi * 40 * t))
    e = np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.12)
    return fade((sq + wh) * e * g * 0.5)


def s_whack(g=1.0):
    # cardboard cutout slapped by a football: hollow papery thump + rattle
    d = 0.7
    t = t_(d)
    thump = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-t / 0.05) + 70) / SR) * np.exp(-t / 0.10)
    slap = bp(noise(d), 900, 5200) * np.exp(-t / 0.02) * 1.3
    rattle = bp(noise(d), 1800, 7000) * np.exp(-t / 0.16) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * t)) * 0.45
    return fade((thump * 0.9 + slap + rattle) * g, 0.001, 0.06)


def s_squawk(g=1.0):
    # herring-gull cry: two harsh falling-rising pulses
    d = 0.7
    t = t_(d)
    f = (1500 + 1100 * np.sin(np.pi * np.clip(t / 0.35, 0, 1))) * (1 + 0.05 * np.sin(2 * np.pi * 45 * t))
    f2 = (1350 + 900 * np.sin(np.pi * np.clip((t - 0.3) / 0.3, 0, 1))) * (1 + 0.05 * np.sin(2 * np.pi * 40 * t))
    f = np.where(t < 0.3, f, f2)
    ph = np.cumsum(f) / SR
    y = np.sin(2 * np.pi * ph) + 0.55 * np.sin(4 * np.pi * ph) + 0.3 * np.sin(6 * np.pi * ph) + 0.15 * np.sin(8 * np.pi * ph)
    env = np.where(t < 0.3, np.sin(np.pi * np.clip(t / 0.3, 0, 1)) ** 0.6, 0.8 * np.sin(np.pi * np.clip((t - 0.3) / 0.3, 0, 1)) ** 0.6)
    y = y * env + bp(noise(d), 1500, 6000) * 0.18 * env
    return fade(y * g, 0.005, 0.05)


def s_flap(g=1.0):
    d = 0.6
    t = t_(d)
    env = (np.sin(2 * np.pi * 11 * t) ** 2) * np.exp(-t / 0.35)
    y = lp(noise(d), 700) * env * 1.2 + bp(noise(d), 700, 2500) * env * 0.4
    return fade(y * g, 0.004, 0.08)


def s_creak(g=1.0):
    d = 1.6; t = t_(d)
    f = 520 - 230 * np.clip(t / d, 0, 1) + 14 * np.sin(2 * np.pi * 7 * t)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    y *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5
    return fade(y * g, 0.05, 0.1)


def s_thud(g=1.0):
    d = 0.45; t = t_(d)
    y = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t / 0.06) + 55) / SR) * np.exp(-t / 0.1) + lp(noise(d), 600) * np.exp(-t / 0.05) * 0.8
    return fade(y * g, 0.002, 0.05)


def s_cheer(g=1.0):
    d = 1.9; t = t_(d)
    n = bp(noise(d), 350, 3200)
    y = n * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.8 * (1 + 0.3 * np.sin(2 * np.pi * 7 * t))
    return fade(y * g, 0.1, 0.2)


def s_yawn(g=1.0):
    d = 1.4; t = t_(d)
    f0 = 160 - 60 * np.clip(t / d, 0, 1)
    v = signal.sawtooth(2 * np.pi * np.cumsum(f0) / SR)
    y = bp(v, 300, 1400) * 0.6 + bp(noise(d), 500, 2500) * 0.6
    y *= np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2
    return fade(y * g, 0.05, 0.1)


def s_chew(g=1.0):
    d = 1.6; y = np.zeros(int(SR * d))
    for k in range(5):
        i0 = int((0.05 + 0.31 * k) * SR); n = int(0.09 * SR); tt = np.arange(n) / SR
        y[i0:i0 + n] += (bp(noise(0.09), 900, 4500) * np.exp(-tt / 0.02) * 1.0)[:n]
    return fade(y * g, 0.002, 0.05)


def s_ding(g=1.0):
    d = 1.4; t = t_(d)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dc) for f, a, dc in [(1320, 1, 0.5), (1980, 0.5, 0.35), (2640, 0.3, 0.25), (3960, 0.15, 0.15)])
    return fade(y * g, 0.001, 0.1)


def s_stampede(g=1.0):
    d = 2.4; t = t_(d); y = np.zeros_like(t)
    for k in range(int(d * 5)):
        i0 = int(k * 0.2 * SR); n = int(0.12 * SR); tt = np.arange(n) / SR
        y[i0:i0 + n] += (lp(noise(0.12), 400) * np.exp(-tt / 0.04))[:n]
    return fade(y * np.clip(t / d, 0, 1) ** 0.8 * g, 0.01, 0.1)


def s_boing(g=1.0):
    d = 0.55; t = t_(d)
    f = 280 + 520 * np.exp(-t / 0.09) + 40 * np.sin(2 * np.pi * 24 * t) * np.exp(-t / 0.25)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.1)
    return fade(y * g, 0.002, 0.05)


def s_snore(g=1.0):
    d = 1.8; t = t_(d); n = bp(noise(d), 90, 650)
    env = (np.sin(np.pi * np.clip(t / 0.85, 0, 1)) ** 1.5) * (t < 0.85) + 0.7 * (np.sin(np.pi * np.clip((t - 0.9) / 0.85, 0, 1)) ** 1.5) * (t >= 0.9)
    y = (n * (1 + 0.6 * np.sin(2 * np.pi * 38 * t))) * env
    return fade(y * g, 0.05, 0.1)


def s_buzz(g=1.0):
    d = 0.9; t = t_(d)
    y = (signal.square(2 * np.pi * 110 * t) * 0.5 + signal.square(2 * np.pi * 165 * t) * 0.3) * (np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.4)
    return fade(lp(y, 1800) * g, 0.01, 0.1)


GEN = {
    "buzz": s_buzz, "boing": s_boing, "snore": s_snore, "creak": s_creak, "thud": s_thud, "cheer": s_cheer, "yawn": s_yawn, "chew": s_chew, "ding": s_ding, "stampede": s_stampede, "kick": s_kick, "header": s_header, "clang": s_whack, "squawk": s_squawk, "flap": s_flap, "post": s_post, "board": s_board,
    "net": lambda g=1: s_net(g, False), "netsoft": lambda g=1: s_net(g, True), "groan": s_groan,
    "whoosh": s_whoosh, "pop": s_pop, "tick": s_tick, "stinger": s_stinger, "ring": s_ring,
    "linedraw": s_linedraw, "riser": s_riser, "slowmo": s_slowmo, "whistle": s_whistle, "rewind": s_rewind,
}
PEAK = {"kick": 0.24, "header": 0.2, "clang": 0.3, "post": 0.3, "board": 0.14, "net": 0.22, "netsoft": 0.12,
        "groan": 0.1, "whoosh": 0.11, "pop": 0.09, "tick": 0.05, "stinger": 0.3, "ring": 0.1, "linedraw": 0.1,
        "riser": 0.16, "slowmo": 0.18, "whistle": 0.4, "rewind": 0.16, "squawk": 0.3, "flap": 0.2,
        "creak": 0.12, "thud": 0.3, "cheer": 0.14, "yawn": 0.14, "chew": 0.18, "ding": 0.14, "stampede": 0.14, "boing": 0.22, "snore": 0.14, "buzz": 0.22}

L = np.zeros(N)
R = np.zeros(N)


def place(sig, t0, pan=0.0, gain=1.0):
    i0 = int(t0 * SR)
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), N - i0)
    if n <= 0:
        return
    gl = np.sqrt(0.5 * (1 - pan))
    gr = np.sqrt(0.5 * (1 + pan))
    L[i0:i0 + n] += sig[:n] * gain * gl * 1.414
    R[i0:i0 + n] += sig[:n] * gain * gr * 1.414


sfxL = np.zeros(N)
# ---- SFX
Lsave, Rsave = L, R
L = np.zeros(N)
R = np.zeros(N)
for e in EV["events"]:
    k = e["k"]
    g = e.get("g", 1.0)
    if k not in GEN:
        continue
    sig = GEN[k](1.0) if k not in ("whoosh",) else s_whoosh(1.0, dur=0.5 if g >= 0.6 else 0.4, up=rng.random() < 0.6)
    sig = sig / (np.max(np.abs(sig)) + 1e-9) * PEAK[k] * g * 1.45
    pan = rng.uniform(-0.25, 0.25) if k in ("whoosh", "pop", "tick") else 0.0
    off = 0.0
    if k == "riser":
        off = 0.0
    if k == "whoosh":
        off = -0.28  # whoosh lead-in so the peak lands on the cut
    place(sig, e["t"] + off, pan)
SFX_L, SFX_R = L, R
L = np.zeros(N)
R = np.zeros(N)

# ---- Crowd ambience + tense bed
t_all = np.arange(N) / SR
crowd = lp(hp(rng.standard_normal(N), 180), 2200)
crowd = lp(crowd, 1600) * 0.035
swell = 1 + 0.25 * np.sin(2 * np.pi * 0.11 * t_all) + 0.15 * np.sin(2 * np.pi * 0.31 * t_all + 1)
crowd = crowd * swell

bpm = 100.0
beat = 60.0 / bpm
bed = np.zeros(N)
# sub pulse
for k in range(int(TOTAL / beat) + 2):
    t0 = k * beat
    d = 0.5
    t = t_(d)
    pulse = np.sin(2 * np.pi * 55 * t) * np.exp(-t / 0.28) + 0.4 * np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.1)
    i0 = int(t0 * SR)
    if i0 + len(pulse) < N:
        bed[i0:i0 + len(pulse)] += pulse * (0.9 if k % 4 == 0 else 0.55)
# pulsing plucks: minor arpeggio on 8ths, intensity follows the scene
scene_int = []
for sid, sc in EV["scenes"].items():
    scene_int.append((sc["start"], sc["end"], {"s1": 0.55, "s2": 0.8, "s3": 0.9, "s4": 1.0, "s5": 0.5}.get(sid, 0.7)))
def inten(t):
    for a, b, v in scene_int:
        if a <= t < b:
            return v
    return 0.5
notes = [110.0, 130.81, 164.81, 196.0, 164.81, 130.81, 123.47, 146.83]  # Am / G
step = beat / 2
arp = np.zeros(N)
for k in range(int(TOTAL / step) + 2):
    t0 = k * step
    f = notes[(k // 1) % len(notes)] * (2 if (k // 16) % 2 else 1)
    d = 0.35
    t = t_(d)
    saw = signal.sawtooth(2 * np.pi * f * t) + 0.6 * signal.sawtooth(2 * np.pi * f * 1.007 * t)
    cut = 500 + 2200 * inten(t0) * np.exp(-t / 0.08)
    # one-pole-ish decaying lowpass by blocks
    out = lp(saw, 1400)
    out *= np.exp(-t / 0.12)
    i0 = int(t0 * SR)
    if i0 + len(out) < N:
        arp[i0:i0 + len(out)] += out * 0.22 * inten(t0)
# high tension drone
drone = (np.sin(2 * np.pi * 220 * t_all) + np.sin(2 * np.pi * 220 * 1.0595 * t_all)) * 0.012 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t_all))
bed = bed * 0.0 + arp * 0.0 + drone * 0.0
# stereo widening of the arp via tiny delay
d_ = int(0.011 * SR)
bedL = bed + np.concatenate([np.zeros(d_), arp[:-d_]]) * 0.08
bedR = bed + np.concatenate([arp[d_:], np.zeros(d_)]) * 0.08
# fade bed in/out
fi = np.minimum(1, t_all / 0.8) * np.minimum(1, np.maximum(0, (TOTAL + 0.3 - t_all)) / 1.0)
bedL *= fi; bedR *= fi; crowd = crowd * fi

# real music bed (synthesised): drums + bass + marimba, with breakdowns for the slow sloth moments
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from music import make_music
BRK = [tuple(x) for x in EV.get('breakdowns', [])]
mL, mR = make_music(TOTAL, SR, BRK)
mL = mL[:N]; mR = mR[:N]
mrms = np.sqrt(np.mean(mL ** 2)) + 1e-9
mL = mL * 0.0; mR = mR * 0.0
mfi = np.minimum(1, t_all / 0.6) * np.minimum(1, np.maximum(0, (TOTAL + 0.1 - t_all)) / 1.6)
mL *= mfi; mR *= mfi

# crowd swells on groan events
cg = np.zeros(N)
for e in EV["events"]:
    if e["k"] in ("groan",):
        i0 = int(e["t"] * SR)
        d = int(2.0 * SR)
        env = np.sin(np.linspace(0, np.pi, d)) ** 2
        seg = crowd[i0:i0 + d]
        n = min(len(seg), d)
        cg[i0:i0 + n] += seg[:n] * env[:n] * 6.0
crowd = crowd + cg

# ---- Voice
voice = np.zeros(N)
for sid, t0 in EV["voice"].items():
    a, sr = sf.read(f"{VDIR}/{sid}.wav")
    a = signal.resample_poly(a, SR, sr)
    a = hp(a, 70)
    a = a + 0.38 * bp(a, 2200, 5800) + 0.18 * hp(a, 6500)   # presence + air so the narrator sounds clear
    i0 = int(t0 * SR)
    n = min(len(a), N - i0)
    voice[i0:i0 + n] += a[:n]
# gentle compression + presence
def compress(x, thr=0.25, ratio=3.0):
    y = x.copy()
    m = np.abs(y) > thr
    y[m] = np.sign(y[m]) * (thr + (np.abs(y[m]) - thr) / ratio)
    return y
voice = compress(voice)
voice = voice / np.max(np.abs(voice)) * 0.62

# ---- ducking of bed/crowd under voice
env = np.abs(voice)
win = int(0.12 * SR)
env = np.convolve(env, np.ones(win) / win, mode="same")
env = np.clip(env / 0.12, 0, 1)
env = np.convolve(env, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
duck = 1 - 0.7 * env
mduck = 1 - 0.35 * env   # the music only dips a little under the voice

def sfx_duck(x):
    low = lp(x, 220); high = hp(x, 6000); mid = x - low - high
    e = env  # 0..1 voice-activity envelope computed above
    return low * (1 - 0.55 * e) + high * (1 - 0.55 * e) + mid * (1 - 0.8 * e)
SFX_L = sfx_duck(SFX_L); SFX_R = sfx_duck(SFX_R)
mixL = voice + bedL * duck + crowd * duck * 0.7 + SFX_L + mL * mduck
mixR = voice + bedR * duck + crowd * duck * 0.7 + SFX_R + mR * mduck
# soft limiter
def limit(x):
    return np.tanh(x * 0.9) / np.tanh(0.9)
mixL, mixR = limit(mixL), limit(mixR)
pk = max(np.max(np.abs(mixL)), np.max(np.abs(mixR)))
g = 0.6 / pk
mixL *= g; mixR *= g
out = np.stack([mixL, mixR], axis=1)[: int(SR * TOTAL)]
sf.write(OUT, out.astype(np.float32), SR, subtype="PCM_16")
# report some levels
def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
print("duration", len(out) / SR, "peak", np.max(np.abs(out)))
print("rms music", db(mL * mduck * g))
print("rms voice", db(voice * g), "bed", db(bedL * duck * g), "sfx", db(SFX_L * g))
