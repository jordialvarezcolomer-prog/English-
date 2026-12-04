"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','MAJESTY',0),('b2','VERSES',0),('b3','TENHAG',0),('b4','TWO',0),('b5','THREE',0),('b6','OTHER',0),('b7','KICK',0)],
 's2': [('b8','THIRD',0),('b9','SINGLE',0),('b10','ELEVENTH',0),('b11','TEN',0),('b12','HA',0),('b13','NINETEENTH',0),('b14','ONE',0),('b15','BUT',0),('b16','TEN',1),('b17','GOLD',0)],
 's3': [('b18','THIRTY',0),('b19','TEN',0),('b20','PROCESS',0),('b21','NOBODY',0),('b22','SIXTIETH',0),('b22b','ALL',0),('b23','WALK',0),('b24','EMPTY',0),('b25','MISSUS',0),('b26',"IT'S",0)],
 's4': [('b27','EIGHTIETH',0),('b28','NEW',0),('b29',"IT'S",0),('b30','UNITED',1),('b31','NINETIETH',0),('b32','CORNER',0),('b33','HAWK',1),('b34','LONG',0),('b35','NO',0)],
 's5': [('b36','FULL',0),('b37','MANCHESTER',0),('b38','POSSESSION',0),('b39','CONTEXT',0),('b40','MAN',0),('b41','FOLLOW',0)],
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
