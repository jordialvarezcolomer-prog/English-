import sys, json, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
M, OUT = sys.argv[1], sys.argv[2]
k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
# (id, text, gap_after_seconds)  -- every line is spoken verbatim from the brief
S = {
 "s1": [("Can Manchester United beat eleven plastic wheelie bins?",.16),("We simulated it.",.14),("Eleven United players.",.12),("Eleven bins.",.14),("The bins can't run, can't pass, and can't even move.",.0)],
 "s2": [("On paper, it should be ten-nil by half-time.",.16),("But one of these bins is about to put in a prime Maldini performance.",.0)],
 "s3": [("Kick-off.",.12),("United go straight for goal.",.16),("First shot: straight off the bin.",.14),("Second shot: off the post.",.12),("A volley: over.",.1),("A header: wide.",.1),("A bicycle kick: into row Z.",.2),("Thirty shots... and not a single one on target.",.0)],
 "s4": [("Honestly? Look at the shape.",.16),("Those four wheelie bins hold a straighter defensive line than United's actual back four.",.16),("Zero communication, and they're still seven meters out of position.",.0)],
 "s5": [("Eighty-ninth minute.",.12),("Still nil-nil.",.16),("United's goalkeeper steps up to clear a simple back-pass...",.14),("blasts it straight into the striker bin...",.14),("it rebounds over his head...",.14),("and rolls into his own net.",.0)],
 "s6": [("Full time.",.2),("Wheelie bins one, Manchester United nil.",.2),("Follow to see who United lose to next.",.0)],
}
def trim(a, sr, thr=0.006, keep=0.03):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx)==0: return a
    s = max(0, idx[0]-int(keep*sr)); e = min(len(a), idx[-1]+int(keep*sr))
    return a[s:e]
cues = {}
for sc, lines in S.items():
    parts = []; t = 0.0; cl = []
    for i,(txt,gap) in enumerate(lines):
        a, sr = k.create(txt, voice="am_michael", speed=1.09, lang="en-us")
        a = trim(a, sr)
        d = len(a)/sr
        cl.append({"text": txt, "start": round(t,3), "end": round(t+d,3)})
        parts.append(a); t += d
        g = np.zeros(int(gap*sr), dtype=a.dtype); parts.append(g); t += gap
    full = np.concatenate(parts)
    sf.write(f"{OUT}/{sc}.wav", full, sr)
    cues[sc] = {"dur": round(len(full)/sr,3), "lines": cl}
json.dump(cues, open(f"{OUT}/cues.json","w"), indent=1)
print({s:c["dur"] for s,c in cues.items()}, round(sum(c["dur"] for c in cues.values()),2))
for s,c in cues.items():
    for l in c["lines"]: print(s, l["start"], l["end"], l["text"][:50])
