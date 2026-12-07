#!/usr/bin/env python3
"""Mide, alrededor de cada corte detectado, la nitidez (varianza del Laplaciano relativa a su entorno) y la direccionalidad del desenfoque
(energía de gradiente horizontal / vertical) por fotograma: perfil temporal de la transición."""
import cv2,numpy as np,json,sys
def prof(video,cuts,pad=5):
    cap=cv2.VideoCapture(f'../ref/{video}/source.mp4'); fps=cap.get(5); out=[]
    for c in cuts:
        f0=int(round(c*fps)); rows=[]
        for f in range(f0-pad,f0+pad+1):
            cap.set(cv2.CAP_PROP_POS_FRAMES,max(f,0)); ok,fr=cap.read()
            if not ok: rows.append(None); continue
            g=cv2.cvtColor(cv2.resize(fr,(288,512)),cv2.COLOR_BGR2GRAY).astype(np.float32); g[int(512*.6):int(512*.72)]=g.mean()  # sin subtítulo
            lap=cv2.Laplacian(g,cv2.CV_32F).var(); gx=np.abs(cv2.Sobel(g,cv2.CV_32F,1,0)).mean(); gy=np.abs(cv2.Sobel(g,cv2.CV_32F,0,1)).mean(); rows.append((lap,gx/(gy+1e-6)))
        ref=float(np.median([r[0] for r in rows if r])); out.append(dict(cut=c,rel_sharp=[round(float(r[0]/ref),2) if r else None for r in rows],gx_gy=[round(float(r[1]),2) if r else None for r in rows]))
    return out
res={}
res['A_tree']=prof('A_tree',[2.57,3.7,9.57,11.57,13.77,18.7,19.5,20.3,22.13,29.57,31.37,37.6,38.47,41.03,42.87,54.07,56.77,57.7,58.7])
res['C_full']=prof('C_full',[32.47,55.3])
json.dump(res,open('../data/transitions.json','w'),indent=1)
for v,L in res.items():
    for x in L: print(v,'corte %.2fs'%x['cut'],' nitidez rel:',x['rel_sharp'],' | Gx/Gy:',x['gx_gy'])
