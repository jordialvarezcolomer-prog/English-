"""word timings of the narration by local forced alignment -> words.json; also a free recognition pass to check the text matches"""
import re,json,wave
from pocketsphinx import Decoder
T=open('VOICE_PROMPT.md').read(); P=re.split(r'ESCENA \d\n',T)[1:]
W=[];S=[]
for i,p in enumerate(P):
    p=re.sub(r'\[.*?\]','',p).replace('1928','nineteen twenty eight')
    for w in re.findall(r"[A-Za-z']+",p): W.append(w.lower());S.append(i+1)
a=wave.open('cache/n.wav').readframes(10**9)
d=Decoder(lm=None,loglevel='FATAL',beam=1e-80,wbeam=1e-60,pbeam=1e-80)
miss=[w for w in set(W) if d.lookup_word(w) is None];print('missing',miss)
PH={"metre":"M IY T ER","kilometre":"K AH L AA M AH T ER","kilometres":"K AH L AA M AH T ER Z"}
for w in miss: d.add_word(w,PH.get(w,"AH"),True)
d.set_align_text(' '.join(W));d.start_utt();d.process_raw(a,full_utt=True);d.end_utt()
seg=[(s.word,s.start_frame/100,s.end_frame/100+.01) for s in d.seg() if not s.word.startswith('<') and s.word not in('[NOISE]','[SPEECH]')]
seg=[(re.sub(r'\(\d+\)','',w),a_,b) for w,a_,b in seg];print(len(W),len(seg))
if len(seg)==len(W): json.dump([dict(w=w,s=s,t0=a_,t1=b) for (w,a_,b),s in zip(seg,S)],open('words.json','w'),indent=0)
for k in range(1,9): print(k,' '.join(f'{w}@{t0:.2f}' for (w,t0,t1),s in zip(seg,S) if s==k))
r=Decoder(loglevel='FATAL');r.start_utt();r.process_raw(a,full_utt=True);r.end_utt();print('FREE:',r.hyp().hypstr)
