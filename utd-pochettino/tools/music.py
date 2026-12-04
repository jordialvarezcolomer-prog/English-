"""Synthesised comedic football-pundit music bed (drums, bass, plucks, marimba) with breakdowns."""
import numpy as np
from scipy import signal

def make_music(total, SR, breakdowns, seed=5):
    rng = np.random.default_rng(seed)
    N = int(SR * (total + 1.0))
    L = np.zeros(N); R = np.zeros(N)
    bpm = 112.0; beat = 60.0 / bpm; step = beat / 2
    def mid(m): return 440.0 * 2 ** ((m - 69) / 12)
    def lp(x, fc):
        b, a = signal.butter(2, min(fc, SR / 2 - 200) / (SR / 2), 'low'); return signal.lfilter(b, a, x)
    def hp(x, fc):
        b, a = signal.butter(2, fc / (SR / 2), 'high'); return signal.lfilter(b, a, x)
    def bp(x, lo, hi):
        b, a = signal.butter(2, [lo / (SR / 2), min(hi, SR / 2 - 200) / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
    def put(sig, t0, pan=0.0, g=1.0):
        i0 = int(t0 * SR)
        if i0 < 0 or i0 >= N: return
        n = min(len(sig), N - i0)
        L[i0:i0 + n] += sig[:n] * g * np.sqrt(0.5 * (1 - pan)) * 1.414
        R[i0:i0 + n] += sig[:n] * g * np.sqrt(0.5 * (1 + pan)) * 1.414
    def tt(d): return np.arange(int(SR * d)) / SR
    def kick():
        t = tt(0.32); f = 48 + 120 * np.exp(-t / 0.028); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13)
    def snare():
        t = tt(0.24); return bp(rng.standard_normal(len(t)), 1400, 7000) * np.exp(-t / 0.075) * 0.8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
    def hat(open_=False):
        t = tt(0.16 if open_ else 0.06); return hp(rng.standard_normal(len(t)), 7500) * np.exp(-t / (0.07 if open_ else 0.02)) * 0.5
    def bass(f, d=0.4):
        t = tt(d); y = lp(signal.sawtooth(2 * np.pi * f * t), 520) * 0.8 + np.sin(2 * np.pi * f * t) * 0.9
        return y * np.exp(-t / (d * 0.55)) * np.minimum(1, t / 0.005)
    def stab(freqs, d=0.22):
        t = tt(d); y = sum(signal.square(2 * np.pi * f * t) * 0.5 + signal.sawtooth(2 * np.pi * f * 1.004 * t) * 0.5 for f in freqs)
        return lp(y, 2600) * np.exp(-t / 0.09) * np.minimum(1, t / 0.004) * 0.35
    def marimba(f, d=0.45):
        t = tt(d); y = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / 0.05) + 0.2 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.02)
        return y * np.exp(-t / 0.16) * np.minimum(1, t / 0.002)
    def pad(freqs, d):
        t = tt(d); y = sum(signal.sawtooth(2 * np.pi * f * (1 + 0.003 * k) * t) for k, f in enumerate(freqs))
        return lp(y, 900) * np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.4) * 0.25
    chords = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [60, 64, 67]), (43, [55, 59, 62])]  # Am F C G
    def in_break(t): return any(a <= t < b for a, b in breakdowns)
    k = 0; bar_len = 4 * beat
    bars = int(total / bar_len) + 2
    for bar in range(bars):
        root, tones = chords[(bar // 1) % 4]
        t_bar = bar * bar_len
        brk = in_break(t_bar + beat)
        # bass pattern (eighths)
        patt = [1, 0, 1, 0, 0, 1, 0, 1] if not brk else [1, 0, 0, 0, 0, 0, 0, 0]
        for e in range(8):
            if patt[e]:
                f = mid(root + (12 if e == 7 else 0) + (7 if e == 5 and not brk else 0))
                put(bass(f, 0.38 if not brk else 1.4), t_bar + e * step, 0.0, 0.9)
        if brk:
            put(pad([mid(m - 12) for m in tones], bar_len + 0.2), t_bar, 0.0, 0.5)
            continue
        for b in range(4):
            tb = t_bar + b * beat
            if b in (0, 2): put(kick(), tb, 0, 1.0)
            if b in (1, 3): put(snare(), tb, 0.05, 0.8)
            put(hat(), tb, -0.2, 0.6); put(hat(b == 3), tb + step + (0.02 if b % 2 else 0), 0.2, 0.5)
            put(stab([mid(m) for m in tones]), tb + step, 0.1 * (1 if b % 2 else -1), 0.7)
        pat = [0, 1, 2, 1, 2, 1, 0, 2]
        for e in range(8):
            put(marimba(mid(tones[pat[e]] + 12)), t_bar + e * step + step * 0.0, (-0.35 if e % 2 else 0.35), 0.45)
    return L, R
