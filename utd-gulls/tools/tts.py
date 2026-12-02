import sys, json, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
M, OUT, SPEED = sys.argv[1], sys.argv[2], float(sys.argv[3])
k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
S = {
 "s1": ["Can Manchester United beat their own most expensive signings?",
        "We simulated it.",
        "Eleven current United players.",
        "Eleven cardboard cutouts of their transfers.",
        "Seven hundred million pounds in fees, and none can run, pass, or move."],
 "s2": ["On paper, United should win ten-nil by half-time.",
        "But one cutout is about to put in a prime Maldini performance."],
 "s3": ["Kick-off.", "United go straight for goal.",
        "First shot: straight off the cutout.", "Second shot: off the post.", "A volley: over.", "A header: wide.",
        "A bicycle kick: into row Z.", "Thirty shots, and not a single one on target."],
 "s4": ["Honestly? Look at the shape.",
        "Those four cardboard cutouts hold a straighter defensive line than United's actual back four.",
        "United's defenders have zero communication, and sit seven meters out of position."],
 "s5": ["Eighty-ninth minute.", "Still nil-nil.",
        "United's goalkeeper steps up to clear a simple back-pass.",
        "He blasts it straight into Højlund's cutout.",
        "It rebounds over his head.",
        "And rolls into his own net."],
 "s6": ["Full time.", "Cutouts one, Manchester United nil.",
        "Sixty-four million for one touch. Follow to see who United lose to next."],
}
GAP = 0.04
def trim(a, sr, thr=0.006, keep=0.012):
    idx = np.where(np.abs(a) > thr)[0]
    return a[max(0, idx[0]-int(keep*sr)): min(len(a), idx[-1]+int(keep*sr))]
cues = {}
for sc, lines in S.items():
    parts=[]; t=0.0; cl=[]
    for i,txt in enumerate(lines):
        a, sr = k.create(txt, voice="am_michael", speed=SPEED, lang="en-us")
        a = trim(a, sr); d=len(a)/sr
        cl.append({"text": txt, "start": round(t,3), "end": round(t+d,3)})
        parts.append(a); t+=d
        if i < len(lines)-1:
            parts.append(np.zeros(int(GAP*sr),dtype=a.dtype)); t+=GAP
    full=np.concatenate(parts)
    sf.write(f"{OUT}/{sc}.wav", full, sr)
    cues[sc]={"dur":round(len(full)/sr,3),"lines":cl}
json.dump(cues, open(f"{OUT}/cues.json","w"), indent=1)
print({s:c["dur"] for s,c in cues.items()}, round(sum(c["dur"] for c in cues.values()),2))
