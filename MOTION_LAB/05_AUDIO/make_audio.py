#!/usr/bin/env python3
"""Música + efectos procedurales (originales, sin muestras ni derechos) y mezcla final con el vídeo.
Uso:  python3 05_AUDIO/make_audio.py [--video 04_RENDER/out/demo_farm.mp4] [--voice 05_AUDIO/voice_farm.mp3] [--out 04_RENDER/out/demo_farm_audio.mp4]
Regla del proyecto: música y efectos a la MITAD del nivel de la voz. Si no existe el MP3 de voz se genera una vista previa solo con música+SFX
(nivel de voz de referencia = -20 dBFS RMS) y se avisa; en cuanto se coloca 05_AUDIO/voice_farm.mp3 se vuelve a ejecutar y se mezcla de verdad."""
import numpy as np, wave, subprocess, sys, os, json, argparse
SR = 44100; DUR = 11.2
ap = argparse.ArgumentParser(); ap.add_argument('--video', default='04_RENDER/out/demo_farm.mp4'); ap.add_argument('--voice', default='05_AUDIO/voice_farm.mp3'); ap.add_argument('--out', default='04_RENDER/out/demo_farm_audio.mp4'); a = ap.parse_args()
rng = np.random.default_rng(7); N = int(SR * DUR); t = np.arange(N) / SR

def env(n, att=.005, dec=.2, sus=0., rel=.05, hold=0.):
    e = np.zeros(n); na, nd, nh = int(att*SR), int(dec*SR), int(hold*SR)
    e[:na] = np.linspace(0, 1, na, endpoint=False) if na else 0
    k = na; m = min(n-k, nh); e[k:k+m] = 1; k += m
    m = min(n-k, nd); e[k:k+m] = sus + (1-sus)*np.exp(-np.linspace(0, 6, m)) if m > 0 else 0; k += max(m, 0)
    if k < n: e[k:] = sus*np.exp(-np.linspace(0, 6, n-k)) * (1 if sus else 0)
    return e
def lp(x, fc):  # filtro paso bajo de un polo
    al = 1 - np.exp(-2*np.pi*fc/SR); y = np.empty_like(x); s = 0.
    for i, v in enumerate(x): s += al*(v - s); y[i] = s
    return y
def lpf(x, fc):  # versión rápida con FFT
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR); X *= 1/np.sqrt(1+(f/fc)**4); return np.fft.irfft(X, len(x))
def hpf(x, fc): return x - lpf(x, fc)
def place(buf, snd, at, gain=1.):
    i = int(at*SR); j = min(len(buf), i+len(snd)); 
    if i < len(buf): buf[i:j] += snd[:j-i]*gain

# ------------------------------------------------------------------ MÚSICA (C mayor, 112 bpm, ukelele + bajo + percusión suave)
bpm = 112; beat = 60/bpm; music = np.zeros(N)
chords = [(['C4','E4','G4'], 'C2'), (['A3','C4','E4'], 'A1'), (['F3','A3','C4'], 'F2'), (['G3','B3','D4'], 'G2')]
def hz(n): names = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}; return 440*2**((names[n[0]]+12*(int(n[1])+1)-69)/12)
def pluck(f, d=.45):
    n = int(d*SR); tt = np.arange(n)/SR; s = np.sin(2*np.pi*f*tt)+.5*np.sin(4*np.pi*f*tt)*np.exp(-6*tt)+.25*np.sin(6*np.pi*f*tt)*np.exp(-10*tt); return s*np.exp(-7*tt)*(1-np.exp(-tt*600))
def bass(f, d=.4):
    n = int(d*SR); tt = np.arange(n)/SR; return np.sin(2*np.pi*f*tt)*np.exp(-4.5*tt)*(1-np.exp(-tt*500))
def kick(): n = int(.22*SR); tt = np.arange(n)/SR; return np.sin(2*np.pi*(52*tt+90*(1-np.exp(-tt*28))/28))*np.exp(-14*tt)
def hat(): n = int(.05*SR); return hpf(rng.standard_normal(n), 7000)*np.exp(-np.linspace(0, 9, n))
def clap(): n = int(.14*SR); return hpf(rng.standard_normal(n), 1400)*np.exp(-np.linspace(0, 8, n))
bars = int(DUR/(4*beat))+1
for b in range(bars):
    ch, bs = chords[b % 4]
    for q in range(4):
        tb = (b*4+q)*beat
        place(music, bass(hz(bs), beat*.9), tb, .9); 
        for k in (0, 1): place(music, sum(pluck(hz(x)) for x in ch)*.18, tb + k*beat/2 + (beat/4 if q % 2 else 0)*0, .55 if k == 0 else .35)
        if q in (0, 2): place(music, kick(), tb, .8)
        if q in (1, 3): place(music, clap(), tb, .3)
        for k in (0, 1): place(music, hat(), tb + k*beat/2, .16)
music = lpf(music, 9000); music *= np.clip(np.minimum(t/.4, (DUR-t)/.9), 0, 1)           # entrada/salida suaves
# ducking leve bajo el golpe de intro (no hay voz: se aplica en la mezcla real)

# ------------------------------------------------------------------ EFECTOS (tiempos = marcas de palabra de la voz y cortes del vídeo)
sfx = np.zeros(N)
def whoosh(d=.28):
    n = int(d*SR); x = rng.standard_normal(n); tt = np.linspace(0, 1, n); y = np.zeros(n)
    for fc, w in ((600, 1), (1800, .8), (4200, .5)): y += lpf(x, fc)*w
    return hpf(y, 200)*np.sin(np.pi*tt**.8)**1.5
def thump(): n = int(.35*SR); tt = np.arange(n)/SR; return (np.sin(2*np.pi*(70*tt+60*(1-np.exp(-tt*20))/20))*np.exp(-9*tt)+.3*lpf(rng.standard_normal(n), 400)*np.exp(-20*tt))
def cough(d=.42):   # motor que no arranca: pulso grave con ruido y caída de tono
    n = int(d*SR); tt = np.arange(n)/SR; f = 48+26*np.exp(-6*tt); ph = 2*np.pi*np.cumsum(f)/SR; s = np.sign(np.sin(ph))*.5+np.sin(ph); return lpf(s+.4*rng.standard_normal(n), 700)*np.exp(-6*tt)*(1-np.exp(-tt*200))
def engine(d=1.9):  # arranque + rugido: onda diente de sierra grave con RPM creciente y chasquidos
    n = int(d*SR); tt = np.arange(n)/SR; rpm = 28+75*(1-np.exp(-tt*2.2)); ph = np.cumsum(rpm)/SR; saw = 2*(ph % 1)-1; pulses = (np.sin(2*np.pi*ph*2) > .2)*1.
    y = lpf(saw*.6+pulses*.4+.15*rng.standard_normal(n), 1400); return y*np.minimum(tt/.08, 1)*np.exp(-np.maximum(tt-d+.5, 0)*5)
def ding(f=1318, d=.9): n = int(d*SR); tt = np.arange(n)/SR; return (np.sin(2*np.pi*f*tt)+.4*np.sin(2*np.pi*f*2.01*tt))*np.exp(-4.5*tt)*(1-np.exp(-tt*800))
def boing(d=.5): n = int(d*SR); tt = np.arange(n)/SR; f = 260+180*np.sin(2*np.pi*7*tt)*np.exp(-5*tt)+60*tt; return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-5*tt)
def stinger(): return sum(pluck(hz(n), .6) for n in ('C4', 'E4', 'G4', 'C5'))*.3
EV = json.load(open('05_AUDIO/events_farm.json')) if os.path.exists('05_AUDIO/events_farm.json') else None
place(sfx, cough(.5), 1.60, .9); place(sfx, cough(.5), 2.05, .8)          # "wouldn't start"
place(sfx, boing(), 4.10, .5)                                             # "sunrise" (toque cómico del susto de Dave)
place(sfx, whoosh(.28), 5.07, 1.0)                                         # whip/corte 5.2 s: entrada + salida del desenfoque
place(sfx, whoosh(.2)[::-1]*.6, 5.20, .8)
place(sfx, thump(), 6.90, 1.0)                                             # "shove"
place(sfx, engine(2.2), 7.80, .5)                                         # "engine roared"
place(sfx, ding(1318), 9.13, .5); place(sfx, ding(1760), 9.28, .45)       # "harvest saved"
for i in range(5): place(sfx, boing(.25)*.6, 8.0 + i*(1/1.7), .35)       # saltitos de celebración (1.7 Hz como el vídeo)
place(sfx, stinger(), 9.9, .6)
sfx = np.tanh(sfx*1.2)

# ------------------------------------------------------------------ MEZCLA
def rms(x): return float(np.sqrt(np.mean(x**2))+1e-12)
vwav = None
if os.path.exists(a.voice):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.voice, '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64); vv = np.zeros(N); vv[:min(N, len(v))] = v[:N]; vwav = vv; vrms = rms(v[np.abs(v) > .02]); print(f'voz encontrada: RMS={vrms:.3f}')
else: vrms = 10**(-20/20); print('AVISO: no existe', a.voice, '→ vista previa SIN voz (música + efectos a la mitad de un nivel de voz de referencia de -20 dBFS).')
music *= .5*vrms/rms(music[music != 0]); act = sfx[np.abs(sfx) > .02]; sfx *= (.5*vrms*2.2/rms(act)) if len(act) else 1       # efectos: pico alto, RMS de actividad ≈ voz×0.5×2.2 (transitorios)
mix = music + sfx + (vwav if vwav is not None else 0)
if vwav is not None: mix[:] = vwav + (music + sfx)*np.where(np.convolve(np.abs(vwav), np.ones(2205)/2205, 'same') > .02, .8, 1.)   # ducking suave bajo la voz
pk = np.abs(mix).max(); mix *= .89/pk if pk > .89 else 1
wav = '05_AUDIO/mix_farm.wav'; w = wave.open(wav, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1)*32767).astype('<i2').tobytes()); w.close()
for nm, x in (('music_farm', music), ('sfx_farm', sfx)):
    w = wave.open(f'05_AUDIO/{nm}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x/max(1e-9, np.abs(x).max())*.9, -1, 1)*32767).astype('<i2').tobytes()); w.close()
if os.path.exists(a.video):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', a.video, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', a.out], check=True); print('vídeo con audio →', a.out)
print('mezcla →', wav, '· música RMS', round(rms(music[music != 0]), 4), '· voz ref', round(vrms, 4), '· ratio música/voz', round(rms(music[music != 0])/vrms, 2))
