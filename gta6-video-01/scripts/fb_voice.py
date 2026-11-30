"""Kokoro am_michael, scene by scene -> remotion/public/audio/fb_voice.wav + src/football/fbsegments.json (scene + sentence times)."""
import json, sys, numpy as np, wave, os
from kokoro_onnx import Kokoro
OUT = sys.argv[1]; MODEL = sys.argv[2]
k = Kokoro(f'{MODEL}/kokoro-v1.0.onnx', f'{MODEL}/voices-v1.0.bin')
SC = [  # (scene id, speed, [sentences])
 ('hook', 1.10, ["Can Manchester United win a damn game in this league?!", "At this point, watching them play football feels like a social experiment in human suffering."]),
 ('s1', 1.06, ["Winless streak piling up, dropping points to teams whose entire stadium costs less than one benchwarmer...", "Meanwhile, that one viral United fan who swore he wouldn't cut his hair until they win five games in a row now has an ecosystem living on his head."]),
 ('s2', 1.07, ["Even walking out of the tunnel is a hazard.", "Luke Shaw steps onto the grass, feels a gentle breeze... and immediately pulls a hamstring.", "Out for another six weeks."]),
 ('s3', 1.08, ["Kickoff!", "For eighty-five minutes, United play revolutionary tactics: pass sideways, pass backwards, lose the ball, and watch Bruno Fernandes wave his arms at the referee like he's directing airport traffic."]),
 ('s4', 1.06, ["Ninety-second minute, open goal from two yards out... Sheshko winds up... and launches it straight into orbit!", "Up in the stands, Sir Jim Ratcliffe immediately fires the ball boy to save forty pounds."]),
 ('s5', 1.06, ["Full time, another defeat.", "And in the press conference, the manager looks dead into the camera and says: Relax, it's a long-term process.", "Tell me in the comments... will that fan ever get his haircut?"]),
]
sr = 24000; GAP_S, GAP_SC = 0.15, 0.2
buf = []; pos = 0.0; segs = []; scenes = []
def add(a):
    global pos
    buf.append(a); pos += len(a) / sr
for sid, sp, sents in SC:
    s0 = pos
    for i, t in enumerate(sents):
        a, r = k.create(t, voice='am_michael', speed=round(sp * 1.03, 3), lang='en-us'); assert r == sr, r
        # trim leading/trailing near-silence
        m = np.abs(a) > 0.01; idx = np.where(m)[0]; a = a[idx[0]:idx[-1] + 1] if len(idx) else a
        st = pos; add(a); segs.append({'scene': sid, 'start': st, 'end': pos, 'text': t})
        if i < len(sents) - 1: add(np.zeros(int(GAP_S * sr)))
    scenes.append({'id': sid, 'start': s0, 'end': pos}); add(np.zeros(int(GAP_SC * sr)))
y = np.concatenate(buf); y = y / max(1e-6, abs(y).max()) * 0.92
w = wave.open(f'{OUT}/public/audio/fb_voice.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype('<i2').tobytes()); w.close()
os.makedirs(f'{OUT}/src/football', exist_ok=True)
json.dump({'dur': len(y) / sr, 'segs': segs, 'scenes': scenes}, open(f'{OUT}/src/football/fbsegments.json', 'w'), indent=1)
print('total', round(len(y) / sr, 1)); print([(s['id'], round(s['start'], 1), round(s['end'], 1)) for s in scenes])
