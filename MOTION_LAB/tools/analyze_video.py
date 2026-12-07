#!/usr/bin/env python3
"""Análisis de un short: cortes, movimiento de cámara (dx,dy,zoom por fotograma), energía de movimiento, paleta.
Uso: python3 analyze_video.py <carpeta_con_source.mp4> -> escribe data/<nombre>_analysis.json"""
import sys, json, os, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estimator import ink_mask
d = sys.argv[1]; name = os.path.basename(d.rstrip('/'))
cap = cv2.VideoCapture(os.path.join(d, 'source.mp4'))
fps = cap.get(cv2.CAP_PROP_FPS); W,H = 288,512
prev=None; rows=[]; palette_px=[]
fi=0
while True:
    ok,fr = cap.read()
    if not ok: break
    small = cv2.resize(fr,(W,H),interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small,cv2.COLOR_BGR2GRAY)
    # ignorar zona de subtítulo/marca de agua al medir cámara: usar toda la imagen menos banda 0.60-0.72 y bordes inferior-dcha
    mask = ink_mask(fr,W,H); mask[int(H*.60):int(H*.72),:]=0; mask[int(H*.78):,int(W*.7):]=0; mask[:int(H*.12),:int(W*.3)]=0
    rec = dict(f=fi,t=round(fi/fps,4),mad=0.0,dx=0.0,dy=0.0,zoom=1.0,rot=0.0,inl=0,cut=False)
    if prev is not None:
        rec['mad'] = float(np.mean(cv2.absdiff(g,prev)))
        pts = cv2.goodFeaturesToTrack(prev,maxCorners=400,qualityLevel=0.01,minDistance=6,mask=mask)
        if pts is not None and len(pts)>=12:
            nxt,st,err = cv2.calcOpticalFlowPyrLK(prev,g,pts,None,winSize=(31,31),maxLevel=5)
            st=st.ravel()==1
            if st.sum()>=12:
                M,inl = cv2.estimateAffinePartial2D(pts[st],nxt[st],method=cv2.RANSAC,ransacReprojThreshold=2.0)
                if M is not None:
                    s=float(np.hypot(M[0,0],M[1,0])); a=float(np.arctan2(M[1,0],M[0,0]))
                    # traslación del centro de la imagen
                    c=np.array([W/2,H/2,1.0]); c2=M@c
                    rec.update(dx=float((c2[0]-W/2)/W),dy=float((c2[1]-H/2)/H),zoom=s,rot=a,inl=int(inl.sum()))
    prev=g; rows.append(rec)
    if fi%15==0: palette_px.append(cv2.resize(small,(48,85)).reshape(-1,3))
    fi+=1
mad=np.array([r['mad'] for r in rows])
# cortes: salto de MAD respecto a vecinos + pérdida de inliers
for i in range(2,len(rows)-2):
    nb=np.median(mad[max(0,i-6):i+6])
    if mad[i]>max(14, 4*nb) and rows[i]['inl']<60: rows[i]['cut']=True
cuts=[r['t'] for r in rows if r['cut']]
px=np.concatenate(palette_px).astype(np.float32)
crit=(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,1.0)
_,lab,cen=cv2.kmeans(px,12,None,crit,3,cv2.KMEANS_PP_CENTERS)
cnt=np.bincount(lab.ravel(),minlength=12)/len(lab)
pal=[dict(hex='#%02x%02x%02x'%tuple(int(v) for v in c[::-1]),share=round(float(p),4)) for c,p in sorted(zip(cen,cnt),key=lambda x:-x[1])]
out=dict(name=name,fps=fps,frames=len(rows),duration=len(rows)/fps,cuts=cuts,palette=pal,per_frame=rows)
os.makedirs('../data',exist_ok=True)
json.dump(out,open(f'../data/{name}_analysis.json','w'))
print(name,'frames',len(rows),'cuts',len(cuts),'->',[round(c,2) for c in cuts])
print('palette',[(p['hex'],p['share']) for p in pal])
