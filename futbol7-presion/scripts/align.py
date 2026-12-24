"""Forced alignment of the recorded voice with the script -> src/lib/words.json
usage: python3 scripts/align.py voice.(mp3|wav)   (pip install pocketsphinx)"""
import json, re, subprocess, sys
from pocketsphinx import Decoder
src = open('src/lib/timeline.ts').read()
lines = [json.loads(m) for m in re.findall(r'text: (".*?"), key', src)]
SPOKEN = {'7-a-side': 'seven a side', '11-a-side': 'eleven a side', 'centre-back': 'center back', 'midfielder': 'mid fielder', 'touchline': 'touch line'}
words, tokens = [], []  # display words, and how many spoken tokens each one covers
for li, l in enumerate(lines):
    for w in l.split():
        bare = re.sub(r"[^a-z0-9\-']", '', w.lower())
        spoken = SPOKEN.get(bare, bare.replace('-', ' ')).split()
        words.append({'w': w, 'line': li, 'n': len(spoken)}); tokens += spoken
pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ar', '16000', '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True).stdout + bytes(32000)  # 1 s of silence so the last word closes
d = Decoder(samprate=16000, beam=1e-80, wbeam=1e-60, pbeam=1e-80)
missing = [t for t in tokens if d.lookup_word(t) is None]
assert not missing, missing
d.set_align_text(' '.join(tokens))
d.start_utt(); d.process_raw(pcm, full_utt=True); d.end_utt()
raw = [(re.sub(r"\(\d+\)$", "", s.word), s.start_frame / 100, (s.end_frame + 1) / 100) for s in d.seg()]
raw = [r for r in raw if not r[0].startswith(("<", "[", "("))]
import difflib
for op in difflib.SequenceMatcher(a=tokens, b=[r[0] for r in raw], autojunk=False).get_opcodes():
    if op[0] != "equal": print(op, tokens[op[1]:op[2]], raw[max(0, op[3] - 2):op[4] + 2])
seg = [r[1:] for r in raw]
if len(seg) == len(tokens) - 1:  # the aligner drops the very last word: it runs from the previous one to the end of speech
    seg.append((seg[-1][1], seg[-1][1] + 0.3))
assert len(seg) == len(tokens), (len(seg), len(tokens))
i = 0
for w in words:
    n = w.pop('n'); w['from'] = seg[i][0]; w['to'] = seg[i + n - 1][1]; i += n
json.dump(words, open('src/lib/words.json', 'w'), ensure_ascii=False)
for li in range(len(lines)):
    g = [w for w in words if w['line'] == li]
    print(f"{g[0]['from']:6.2f}-{g[-1]['to']:6.2f}  " + ' '.join(f"{w['w']}@{w['from']:.2f}" for w in g))
