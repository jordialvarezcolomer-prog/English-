"""Join the rendered segments, build the soundtrack and write the two deliverables (clean and subtitled).
  python3 finish.py [--audio-only]"""
import ast, json, os, subprocess, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.join(HERE, 'out_final'); os.makedirs(OUT, exist_ok=True)
p = lambda *a: os.path.join(HERE, *a)
SR = 44100; FPS = 24; N = 3167; DUR = N / FPS; rng = np.random.default_rng(4)

# synthesis helpers shared with the first demo
src = open(p('..', 'cinematic', 'audio.py')).read()
ns = {'np': np, 'SR': SR, 'rng': rng}; exec(src[src.index('def t_('):src.index('def add(')] + src[src.index('def boom('):src.index('at = 0.0')], ns)
t_, lowpass, noise, boom, hit, whoosh, charge, zap, beam = (ns[k] for k in 't_ lowpass noise boom hit whoosh charge zap beam'.split())
def chime():
    t = t_(1.6); return (sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((880, 2.5), (1320, 3.5), (1760, 5))) * .25).astype(np.float32)
def erase(d=1.0):                                            # grainy digital fizz: something ceasing to exist
    t = t_(d); step = int(SR / 900); x = np.repeat(rng.standard_normal(len(t) // step + 1), step)[:len(t)]
    f = 1400 * np.exp(-t * 1.6) + 90; gate = (np.sin(2 * np.pi * 23 * t) > -.2)
    return ((x * .45 + np.sin(2 * np.pi * np.cumsum(f) / SR) * .5) * gate * np.sin(np.pi * np.minimum(1, t / d * .9 + .05)) ** .6).astype(np.float32)

bus = np.zeros(int((DUR + 4) * SR), np.float32)
def add(at, x, g=1.0):
    i = max(0, int(at * SR)); n = min(len(x), len(bus) - i)
    if n > 0: bus[i:i + n] += x[:n] * g

# ---- effects, read straight from the shot list so they stay in sync with the picture
def num(node, default=0.0):
    try: return float(ast.literal_eval(node))
    except Exception: return default
shots = []
for n in ast.parse(open(p('film.py')).read()).body:
    if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == 'shot': shots.append(n.value)
# the memory shots are made by a helper, memory(t0, ...): give them a shot entry each
for n in ast.parse(open(p('film.py')).read()).body:
    if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == 'memory':
        shots.append(ast.Call(ast.Name('shot'), [n.value.args[0]], [ast.keyword('memory', ast.Constant(1))]))
# the villain's combo bursts are made by beat(t0, name, cam, gp, pp, hits)
for n in ast.parse(open(p('film.py')).read()).body:
    if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == 'beat':
        a = n.value.args; hits = [ast.Call(ast.Name('E_' + fx_), [ast.Constant(num(h))], []) for h in a[5].elts for fx_ in ('impact', 'memory')]
        shots.append(ast.Call(ast.Name('shot'), [a[0], ast.List(hits)], []))
shots.sort(key=lambda a: num(a.args[0]))
starts = [num(a.args[0]) for a in shots] + [DUR]
level = np.ones(len(bus), np.float32); wind = np.ones(len(bus), np.float32)
def region(arr, a, b, v): arr[int(a * SR):int(b * SR)] = v
for k, call in enumerate(shots):
    t0, t1 = starts[k], starts[k + 1]; d = t1 - t0; kw = {w.arg: w.value for w in call.keywords}
    fx = [c for c in ast.walk(call) if isinstance(c, ast.Call) and getattr(c.func, 'id', '').startswith('E_')]
    if k: add(t0 - .09, whoosh(.22, 2600), .22)              # a light sweep on every cut
    for c in fx:
        name = c.func.id[2:]; at = t0 + num(c.args[0]) if c.args else t0
        if name == 'impact': add(at, hit(), .8); add(at - .09, whoosh(.14, 4000), .35)
        elif name == 'memory': add(at + .04, chime(), .3); add(at + .5, erase(.6), .25)
        elif name == 'ring': add(at, boom(.8), .45)
        elif name == 'boom': add(at, boom(1.6), .9); add(at + .1, lowpass(noise(1.2), 900) * np.exp(-t_(1.2) * 3).astype(np.float32), .9)
        elif name == 'punches':
            for j in range(int(d / .13)): add(t0 + .05 + j * .13, hit(), .5)
        elif name == 'trail': add(t0, whoosh(min(d + .2, 1.2), 3000), .6)
        elif name == 'wind': add(t0, whoosh(d + .3, 1400), .7)
        elif name == 'aura': add(t0, charge(d), .16)
        elif name == 'gather': add(t0, charge(d), .34)
        elif name == 'beams': add(t0, beam(d + .1), .36); add(t0, zap(d), .5)
        elif name == 'levitate': add(t0, lowpass(noise(d), 180) * np.minimum(1, t_(d) * 2).astype(np.float32), 1.3)
        elif name == 'cracks': add(t0, zap(d), .35)
        elif name == 'cubes': add(t0 + num(kw.get('t0', ast.Constant(0))), erase(min(.9, d + .2)), .28)
    if 'dissolve' in kw: add(t0, erase(min(1.8, d + .3)), .55)
    if 'smash' in kw: add(t0 + num(kw['smash']), boom(1.4), .8)
    if 'memory' in kw: add(t0, chime(), .35); region(wind, t0, t1, .0)
    if 'flash_at' in kw: add(t0 + num(kw['flash_at'].elts[0]), boom(1.0), .5)
    if 'hush' in kw: region(level, t0, t1, .22); region(wind, t0, t1, .0)

def smooth(x, ms):
    k = int(SR * ms / 1000); c = np.concatenate(([0.0], np.cumsum(x, dtype=np.float64)))
    i = np.arange(len(x)); return ((c[np.minimum(len(x), i + k // 2)] - c[np.maximum(0, i - k // 2)]) / k).astype(np.float32)
level = smooth(level, 120); wind = smooth(wind, 250)
n = len(bus)
breeze = lowpass(noise(n / SR), 420)[:n] * (1 + .5 * np.sin(2 * np.pi * .13 * np.arange(n) / SR)).astype(np.float32)
bus = (bus * level + breeze * wind[:n] * .09)[:int(DUR * SR)]
bus = np.tanh(bus * .8).astype(np.float32)

# ---- narration on top; effects duck under the voice
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p('narration.mp3'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], check=True, capture_output=True).stdout
voice = np.zeros_like(bus); x = np.frombuffer(raw, np.float32); voice[:min(len(x), len(voice))] = x[:len(voice)]
voice *= .89 / np.abs(voice).max()
env = np.sqrt(np.maximum(smooth(voice ** 2, 90), 0)); duck = 1 - .6 * np.clip(env / .06, 0, 1)
duck = smooth(duck.astype(np.float32), 200)
vr = np.sqrt(np.mean(voice[env > .03] ** 2)); br = np.sqrt(np.mean(bus ** 2))
mix = voice + bus * duck * min(1.0, .6 * vr / br)            # effects well under the voice
mix *= min(1.0, .97 / np.abs(mix).max()); fade = int(.25 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
wav = os.path.join(OUT, 'soundtrack.wav')
with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
print('audio ok', round(len(mix) / SR, 2), 's; shots', len(shots))

# ---- subtitles: (first word, last word, speaker, text) with times from words.json
W = json.load(open(p('words.json')))
from cues import CUES
assert CUES[-1][1] == len(W) - 1 and all(CUES[i + 1][0] == CUES[i][1] + 1 for i in range(len(CUES) - 1))
COL = {'n': '&H00FFFFFF', 'g': '&H0028D2FF', 'p': '&H00B46BFF'}          # ASS colours are BGR
def ts(t): return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'
ass = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', 'WrapStyle: 0', '', '[V4+ Styles]',
       'Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV',
       'Style: s,DejaVu Sans,72,&H00FFFFFF,&H00000000,&H80000000,-1,1,6,2,2,80,80,420', '', '[Events]', 'Format: Layer, Start, End, Style, Text']
for i, (a, b, who, text) in enumerate(CUES):
    t0 = W[a][1]; end = W[b][2] + .25
    if i + 1 < len(CUES): end = min(end, W[CUES[i + 1][0]][1])
    ass.append(f'Dialogue: 0,{ts(t0)},{ts(max(end, t0 + .3))},s,{{\\c{COL[who]}\\fscx86\\fscy86\\t(0,110,\\fscx100\\fscy100)}}{text}')
open(os.path.join(OUT, 'subs.ass'), 'w').write('\n'.join(ass) + '\n')
if '--audio-only' in sys.argv: sys.exit()

# ---- picture
segs = [p('segments', f'c_{c:03d}.mp4') for c in range((N + 11) // 12)]
missing = [s for s in segs if not os.path.exists(s)]
assert not missing, f'{len(missing)} segments missing'
lst = os.path.join(OUT, 'list.txt'); open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
ff = lambda *a: subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)
clean = os.path.join(OUT, 'in_this_fight.mp4'); subbed = os.path.join(OUT, 'in_this_fight_subtitulos.mp4')
ff('-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', clean)
ff('-i', clean, '-vf', f"ass={os.path.join(OUT, 'subs.ass')}", '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', subbed)
print('video ok', clean, subbed)
