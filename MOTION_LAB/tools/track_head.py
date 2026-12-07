import cv2,numpy as np,json,sys; sys.path.insert(0,'.'); from measure_heads import head_mask
def track(video,t0,t1):
    cap=cv2.VideoCapture(f'../ref/{video}/source.mp4'); fps=cap.get(5); cap.set(cv2.CAP_PROP_POS_FRAMES,int(t0*fps)); out=[]
    for i in range(int((t1-t0)*fps)):
        ok,f=cap.read()
        if not ok: break
        c=head_mask(f)
        if c is None: out.append((t0+i/fps,None)); continue
        m=cv2.moments(c); x,y,w,h=cv2.boundingRect(c); out.append((t0+i/fps,(m['m10']/m['m00'],m['m01']/m['m00'],w,h)))
    return out
segs={'A_tree':[(10.0,11.2),(24.2,26.8),(32.4,33.6)],'C_full':[(4.3,5.6),(21.4,23.0)]}
res={}
for v,L in segs.items():
    for a,b in L:
        r=track(v,a,b); res[f'{v}_{a}']=[(round(t,3),None if p is None else [round(q,1) for q in p]) for t,p in r]
        print(f'--- {v} {a}-{b}s  (t, cx, cy, w, h)'); 
        for t,p in r[::2]: print(f'{t:.2f}',p if p is None else tuple(round(q,1) for q in p))
json.dump(res,open('../data/head_tracks.json','w'))
