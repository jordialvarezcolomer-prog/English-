"""Beat map from the user's narration: ASR word times (lag ~0.3s) snapped to the silence boundaries."""
import sys, json, re, subprocess, numpy as np, soundfile as sf
WAV, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(WORDS))
# (beat id, anchor word, occurrence index of that word in the ASR output of the scene)
B = {
 's1': [('b1','MANCHES',0),('b2','UNITED',0),('b3','ELEVEN',0),('b4','SAINT',0),('b5','SAME',0),('b6','NOT',0),('b7','UNITED',1),('b8','SEVENTY',0),('b9','WHAT',0)],
 's2': [('b10','FIRST',0),('b11','WANGER',0),('b12','ROLLING',0),('b13','WANGATOO',0),('b14','WHEN',0),('b15','WEANGAFOR',0),('b16','FIFTH',0),('b17','POGO',1),('b18','FOURTEENTH',0),('b19','WHEEL',1),('b20','FREE',0)],
 's3': [('b21','TWENTY',0),('b22','HITS',0),('b23','INTO',0),('b24','NO',0),('b25','SAY',0),('b26','HALF',0)],
 's4': [('b27','SIXTY',0),('b28','WHEEL',0),('b29','HE',0),('b30','KNELL',0),('b31','SEVENTY',0),('b32','FINALLY',0),('b33','SLEEPING',0),('b34','NINETIETH',0),('b35','POKAWANKER',0),('b36','WHOLE',0)],
 's5': [('b37','FULL',0),('b37b','WIN',0),('b38','PASSES',0),('b39','VENGER',0),('b40','SAYS',0),('b41','FOLLOWED',0)],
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
