"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','CALLED',0),('b2','MANCHESTER',0),('b3','THE',0),('b4','OUTSIDE',0),('b4b','A',0),('b5','BUT',0),('b5b',"LET'S",0)],
 's2': [('b6','TWO',0),('b6b','PROTESTS',0),('b7','TWO',1),('b7b','LAST',0),('b8','SINCE',0),('b8a','MOYS',0),('b8b','VAN',0),('b8c','MARINIO',0),('b8d','SOLSHIRE',0),('b8e','RANIEK',0),('b8f','TEN',0),('b8g','HAMORUM',0),('b9','DIFFERENT',0)],
 's3': [('b10','TWO',0),('b10b','LIVERPOOL',0),('b10c','FIRST',0),('b11','TWO',1),('b11b','SEVEN',0),('b12','TWO',2),('b12b','FIFTEENTH',0),('b12c','LOWEST',0),('b13','ARAPA',0),('b13b','TOTTENHAM',0),('b13c','SEVENTEENTH',0)],
 's4': [('b14','MEANWHILE',0),('b14b','MANAGERS',0),('b14c','MANAGERS',1),('b14d','DIRECTORS',0),('b14e','THIS',0),('b15','SUPPORTERS',0),('b15b','THEY',0)],
 's5': [('b16','SO',0),('b16b','FOR',0),('b17','THE',0),('b18','FOLLOW',1)],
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
