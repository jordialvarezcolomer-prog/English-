"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, approx ASR time)
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','MANCHESTER',0),('b2','A',1),('b3','UNITED',1),('b4','WHAT',0)],
 's2': [('b5','FIRST',0),('b6','IT',0),('b7','FIFTH',0),('b8','THE',3),('b9','FOURTEENTH',0),('b10','THE',6)],
 's3': [('b11','TWENTY',0),('b12','THE',0),('b13','NO',0),('b13b','THE',2),('b14','HALF',0)],
 's4': [('b15','SIXTY',0),('b16','THE',1),('b17','THE',2),('b18','NIL',0),('b19','SEVENTY',0),('b20','ONE',0),
        ('b21','THE',3),('b22','NINETIETH',0),('b23','THE',5),('b24','THE',6)],
 's5': [('b25','FULL',0),('b26','PASSES',0),('b27','THE',1),('b28','IT',0),('b29','FOLLOWED',0)],
}
def silences(path):
    r = subprocess.run(['ffmpeg','-hide_banner','-i',path,'-af','silencedetect=noise=-36dB:d=0.07','-f','null','-'],capture_output=True,text=True).stderr
    return [float(x) for x in re.findall(r'silence_end: ([0-9.]+)',r)]
out={}
for sc, beats in B.items():
    path=f'{WAV}/{sc}.wav'; a,sr=sf.read(path); dur=len(a)/sr
    en=silences(path); ws=words[sc]; res=[]
    for bid,w,occ in beats:
        cand=[t for (x,t) in ws if x==w]
        ta=cand[occ]
        c=[e for e in en if ta-0.55<=e<=ta+0.02]
        s=max(c) if c else max(0.0,ta-0.28)
        res.append({'id':bid,'start':round(s,3)})
    res[0]['start']=0.0
    out[sc]={'dur':round(dur,3),'beats':res}
    print(sc,round(dur,2),[(b['id'],b['start']) for b in res])
json.dump(out,open(f'{OUT}/cues.json','w'),indent=1)
print('total',round(sum(v['dur'] for v in out.values()),2))
