"""Join the rendered segments, build the soundtrack and write the two deliverables (clean and subtitled).
  python3 finish.py [--audio-only]"""
import ast, json, os, subprocess, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out_final'); os.makedirs(OUT, exist_ok=True)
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
CUES = [(0,2,'n','In this fight,'),(3,5,'n','the loser disappears.'),(6,11,'n','And if the golden warrior loses,'),(12,17,'n','the whole world disappears with him.'),
 (18,22,'p',"I'm going to erase everything."),(23,28,'g',"You'll have to erase me first."),(29,34,'n','No one will remember your city,'),(35,36,'n','your family.'),
 (37,42,'n','Not even that the Earth existed.'),(43,48,'n','Only one fighter is strong enough'),(49,53,'n','to stand in the way.'),(54,56,'n','Eight billion lives.'),(57,58,'n','Two fists.'),
 (59,62,'n',"There's just one problem."),(63,67,'n','His enemy cannot be broken.'),(68,71,'p','Cut me, burn me,'),(72,75,'p','I always come back.'),
 (76,81,'n','And every hit the hero takes'),(82,86,'n','steals one of his memories.'),(87,90,'n','First, the small ones,'),(91,93,'n','his favorite song,'),(94,96,'n','his first bike,'),
 (97,100,'n','then the big ones,'),(101,102,'n','his home,'),(103,105,'n','his best friend.'),(106,111,'g',"Why can't I remember their faces?"),
 (112,117,'n','Outside, the world is already fading.'),(118,119,'n','Streets, oceans,'),(120,121,'n','people, gone,'),(122,124,'n','one by one.'),(125,126,'p','Give up.'),
 (127,133,'p','No one will ever know you failed.'),(134,138,'n',"And that's the cruelest part."),(139,140,'n',"He's right."),(141,145,'g','Who am I even fighting for?'),
 (146,149,'n','Then he hears it.'),(150,152,'n','One tiny voice.'),(153,158,'n','The last memory he has left.'),(159,162,'n','A little girl, asking:'),
 (163,166,'n','"You\'re coming back, right?"'),(167,168,'g','I promised.'),(169,170,'g','I PROMISED!'),(171,173,'n','The ground explodes!'),(174,177,'n','The sky turns gold!'),
 (178,183,'n','A man with one memory left'),(184,189,'n','is the most dangerous thing alive!'),(190,195,'p',"Then I'll take it from you!"),(196,199,'n','Every ounce of power,'),
 (200,205,'n','both of them, all at once.'),(206,210,'n','If those two lights touch,'),(211,214,'n',"there's no going back."),(215,218,'g','This is... for everyone.'),
 (219,221,'g',"I can't remember."),(222,222,'p','Impossible!'),(223,229,'p',"You don't even know who they are!"),(230,233,'g',"I don't need to."),
 (234,240,'n','He goes straight through the blast'),(241,246,'n',"and shatters the crystal on Pink's head!"),(247,249,'p','Please... remember me.'),(250,252,'n','No one will.'),
 (253,256,'n','The world comes back.'),(257,258,'n','Every street,'),(259,260,'n','every ocean,'),(261,262,'n','every name.'),(263,266,'n','He saved them all,'),
 (267,274,'n','and not one of them will ever know.'),(275,278,'g','Who... was I fighting?'),(279,279,'n','Careful.'),(280,284,'n','If nobody remembers the loser,'),
 (285,288,'n','he can come back.'),(289,290,'n','BEHIND YOU!')]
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
