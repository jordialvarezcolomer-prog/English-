"""Procedural sound effects for the demo (numpy synthesis, no samples) -> out_demo/demo.wav"""
import os, wave
import numpy as np
from demo import CUTS, OUT
SR = 44100; rng = np.random.default_rng(4)
total = sum(c[3] for c in CUTS) / 24; mixbus = np.zeros(int(total * SR) + SR, np.float32)
def t_(d): return np.arange(int(d * SR)) / SR
def lowpass(x, hz):
    f = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(f / (1 + (fr / hz) ** 4), len(x)).astype(np.float32)
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)
def add(at, x, g=1.0):
    i = max(0, int(at * SR)); n = min(len(x), len(mixbus) - i); mixbus[i:i + n] += x[:n] * g
def boom(d=1.3):
    t = t_(d); f = 85 * np.exp(-t * 2.4) + 28
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6) + lowpass(noise(d), 500) * np.exp(-t * 4) * 2.2).astype(np.float32)
def hit():
    t = t_(.22); return (np.sin(2 * np.pi * np.cumsum(190 * np.exp(-t * 14) + 45) / SR) * np.exp(-t * 16) + lowpass(noise(.22), 3500) * np.exp(-t * 45) * .9).astype(np.float32)
def whoosh(d=.5, hz=1800):
    t = t_(d); return (lowpass(noise(d), hz) * np.sin(np.pi * t / d) ** 2 * 2.5).astype(np.float32)
def charge(d):
    t = t_(d); f = 70 + 420 * (t / d) ** 2; ph = 2 * np.pi * np.cumsum(f) / SR
    return ((np.sin(ph) * .5 + np.sin(ph * 1.5) * .3 + lowpass(noise(d), 900) * .7) * (t / d) ** .7 * (1 + .3 * np.sin(2 * np.pi * 17 * t))).astype(np.float32)
def zap(d):
    t = t_(d); gate = (lowpass(noise(d), 60) > .05).astype(np.float32); return (noise(d) - lowpass(noise(d), 2500)) * gate * np.exp(-t * 1.2) * .35
def beam(d):
    t = t_(d); ph = 2 * np.pi * 110 * t
    x = np.tanh(2.5 * (np.sin(ph) + .6 * np.sin(ph * 2.01) + lowpass(noise(d), 1400) * 2.0)) * (1 + .25 * np.sin(2 * np.pi * 31 * t))
    return (x * np.minimum(1, t * 20) * np.minimum(1, (d - t) * 6)).astype(np.float32)
at = 0.0
for sid, name, a, n, kind in CUTS:
    d = n / 24
    if kind == 'charge': add(at, charge(d), .45)
    elif kind == 'roar': add(at, charge(.4), .5); add(at + .25, boom(1.5), 1.0); add(at + .3, zap(1.2), .8); add(at + .2, whoosh(1.0, 900), .6)
    elif kind == 'dash': add(at + .05, whoosh(.6, 3000), .9); add(at + .1, hit(), .4)
    elif kind == 'hits':
        for k in (.06, .30, .55, .76): add(at + k, hit(), .9); add(at + k - .08, whoosh(.14, 4000), .5)
    elif kind == 'electric': add(at, zap(d), .9); add(at, charge(.6), .4); add(at + .62, boom(1.0), .9); add(at + .62, hit(), .8)
    elif kind == 'barrier':
        for k in (.18, .4, .62): add(at + k, hit(), .7); add(at + k, zap(.3), .7)
    elif kind == 'flight': add(at, whoosh(d, 1500), .9)
    elif kind == 'boom': add(at + .08, boom(1.6), 1.0); add(at + .35, boom(.8), .5)
    elif kind == 'beam': add(at, boom(.7), .6); add(at, beam(d + .1), .55)
    at += d
drone = lowpass(noise(total + 1), 110) * 1.4; mixbus[:len(drone)] += drone * .35
mixbus = mixbus[:int(total * SR)]; mixbus = np.tanh(mixbus * .9); mixbus *= .95 / np.abs(mixbus).max()
fade = int(.15 * SR); mixbus[:fade] *= np.linspace(0, 1, fade); mixbus[-fade:] *= np.linspace(1, 0, fade)
os.makedirs(OUT, exist_ok=True)
with wave.open(os.path.join(OUT, 'demo.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mixbus * 32000).astype(np.int16).tobytes())
print('audio ok', round(total, 2), 's')
