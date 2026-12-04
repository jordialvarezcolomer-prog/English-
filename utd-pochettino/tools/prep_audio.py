"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','MAN',0),('b2','VERSES',0),('b3','POTATINA',0),('b3b','EVEN',0),('b4','POTSHITINO',0),('b5','WHAT',0),('b6','OTHER',0),('b7','KICK',0)],
 's2': [('b8','HA',0),('b8b','SECOND',0),('b9','POTCHETINO',0),('b9b','THEN',0),('b10','SIX',0),('b11','PETROTINO',0),('b12','STRAIGHT',0),('b12b','SAVED',0),('b13','FOURTEENTH',0),('b13b','ONE',1),('b14','BUT',0),('b15','POTATINO',0),('b15b','AND',2),('b16','GOLD',0)],
 's3': [('b17','THIRTY',0),('b18','POTTED',0),('b19','EMPTY',0),('b19b','EIGHT',0),('b19c','VERY',0),('b20','SIXTIETH',0),('b21','ALL',0),('b22','HE',1),('b22b','INTO',0),('b23','NIL',0)],
 's4': [('b24','SEVENTIETH',0),('b25','THEN',0),('b26','POTCHETINO',0),('b27','POTATINO',0),('b28','REFEREE',0),('b29','NINETIETH',0),('b30','ZUXEY',0),('b31',"HIT'S",0),('b32','BOUNCES',0),('b33','NOTHING',0)],
 's5': [('b34','FULL',0),('b35','MANCHESTER',0),('b36','POSSESSION',0),('b37','HUGS',0),('b38','TROPHIES',0),('b39','THEY',0),('b40',"IT'S",0),('b41','FOLLOW',0)],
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
