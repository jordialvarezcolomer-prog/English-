"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','MAN',0),('b2','VERSES',0),('b3','STEWARD',0),('b4','STEWARD',1),('b5','STEWARD',2),('b5b','EVEN',0),('b6','KICK',0)],
 's2': [('b7','HOW',0),('b7b','SECOND',0),('b8','STEWARD',0),('b8b','TICKET',0),('b8c','FRIEND',0),('b8d','BALL',0),('b9','FIFTH',0),('b9b','STEWARD',1),('b9c','WIDE',0),('b10','NINTH',0),('b10b','SCORES',0),('b10c','ONE',2),('b11','BUT',0),('b11b','STEWARD',2),('b12','GOLD',0),('b12b','REASON',0)],
 's3': [('b13','TWENTY',0),('b13b','TWO',0),('b13c','PITCH',0),('b13d','HE',0),('b14','THIRTY',0),('b14b','INTERCEPTED',0),('b14c','THEY',0),('b15','FORTIETH',0),('b15b','TWO',1),('b15c','MATCH',0)],
 's4': [('b16','SEVENTIETH',0),('b16b','A',0),('b17','EIGHTIETH',0),('b17b','ZERXY',0),('b17c','SHOOTS',0),('b17d','STEWARD',1),('b17e','PROHIBITED',0),('b18','NINETEENTH',0),('b18c','CROSSES',0),('b18d','HEADS',0),('b18e','IN',0),('b19','NO',0)],
 's5': [('b20','FULL',0),('b20b',"STEWARD'S",0),('b21','POSSESSION',0),('b21b','TICKETS',0),('b21c','PLAYERS',0),('b22','UNITED',1),('b22b','EX',0),('b23','FOLLOWED',0)],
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
