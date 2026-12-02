"""Builds cues.json + trimmed scene wavs from the user's narration files, using ASR word times
(zipformer, lags the true onset by a few hundred ms) snapped to the silence boundaries in the audio."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
LINES = {
 's1': [("Can Manchester United beat eleven seagulls?", 'CAN', 0), ("We simulated it.", 'WE', 0), ("Eleven United players.", 'ELEVEN', 0),
        ("Eleven seagulls.", 'ELEVEN', 1), ("No tactics. No manager. And absolutely no respect for the ball.", 'NO', 0)],
 's2': [("On paper, United should win ten-nil by half-time.", 'ON', 0),
        ("But one of these seagulls has just spotted a chip, and it is about to put in a prime Maldini performance.", 'BUT', 0)],
 's3': [("Kick-off.", 'KICK', 0), ("United go straight for goal.", 'YOU', 0), ("First shot: stolen mid-air.", 'FIRST', 0),
        ("Second shot: pecked off the line.", 'SECOND', 0), ("A volley: caught in the beak.", 'OF', 0), ("A header: a seagull was already there.", 'AHEAD', 0),
        ("A bicycle kick: carried away into row Z.", 'BICYCLE', 0), ("Thirty shots, and not a single one on target.", 'THIRTY', 0)],
 's4': [("Honestly? Look at the shape.", 'HONESTLY', 0), ("These seagulls hold a straighter defensive line than United's actual back four.", 'THESE', 0),
        ("Perfectly aligned. Zero communication. Meanwhile, United's defenders are seven meters out of position.", 'PERFECTLY', 0)],
 's5': [("Eighty-ninth minute.", 'EIGHTY', 0), ("Still nil-nil.", 'STILL', 0), ("United's goalkeeper steps up to clear a simple back-pass.", 'UNITED', 0),
        ("A seagull lands on the ball. He kicks it anyway.", 'A', 'after:PASS'), ("It rebounds off the bird, over his head.", 'IT', 'after:ANYWAY'), ("And rolls into his own net.", 'AND', 0)],
 's6': [("Full time.", 'FULL', 0), ("Seagulls one, Manchester United nil.", 'SEE', 0), ("Follow to see who United lose to next.", 'FOLLOW', 0)],
}
def silences(path):
    r = subprocess.run(['ffmpeg','-hide_banner','-i',path,'-af','silencedetect=noise=-34dB:d=0.05','-f','null','-'],capture_output=True,text=True).stderr
    st=[float(x) for x in re.findall(r'silence_start: ([0-9.]+)',r)]; en=[float(x) for x in re.findall(r'silence_end: ([0-9.]+)',r)]
    return st,en
cues={}
for sc, lines in LINES.items():
    path=f'{WAV}/{sc}.wav'; a,sr=sf.read(path); dur=len(a)/sr
    ws=words[sc]; st,en=silences(path)
    starts=[]; cursor=-1
    for txt,key,sel in lines:
        # find the word
        if isinstance(sel,str) and sel.startswith('after:'):
            anchor=sel.split(':')[1]; ai=max(i for i,(w,t) in enumerate(ws) if w==anchor and i>cursor) if False else next(i for i,(w,t) in enumerate(ws) if w==anchor and i>cursor)
            ki=next(i for i,(w,t) in enumerate(ws) if i>ai and w==key)
        else:
            cands=[i for i,(w,t) in enumerate(ws) if w==key and i>cursor]; ki=cands[sel] if sel<len(cands) else cands[-1]
        if key=='BICYCLE': ki-=1
        cursor=ki; ta=ws[ki][1]
        c=[e for e in en if ta-0.6<=e<=ta+0.05]
        starts.append(max(c) if c else max(0.0,ta-0.3))
    # speech extent
    t0=max(0.0,(en[0] if st and st[0]<0.01 else 0.0)); t1=st[-1] if st and st[-1]>dur-0.8 else dur
    t0=max(0.0,starts[0]-0.02); starts[0]=t0
    seg=a[int(t0*sr):int(min(dur,t1+0.06)*sr)]
    # fades
    n=int(0.004*sr); seg[:n]*=np.linspace(0,1,n); seg[-n:]*=np.linspace(1,0,n)
    sf.write(f'{OUT}/{sc}.wav',seg,sr)
    L=[]
    for i,(txt,_,_) in enumerate(lines):
        s0=starts[i]-t0; e0=(starts[i+1]-0.02-t0) if i+1<len(lines) else len(seg)/sr
        L.append({"text":txt,"start":round(s0,3),"end":round(e0,3)})
    cues[sc]={"dur":round(len(seg)/sr,3),"lines":L}
    print(sc,cues[sc]['dur'],[l['start'] for l in L])
json.dump(cues,open(f'{OUT}/cues.json','w'),indent=1)
print('total voice',round(sum(c['dur'] for c in cues.values()),2))
