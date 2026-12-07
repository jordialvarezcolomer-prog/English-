#!/usr/bin/env python3
"""Valida el estimador de cámara con movimientos SINTÉTICOS de verdad conocida (zoom+paneo, easing de la referencia, desenfoque de obturador)
y con un personaje 2D estático superpuesto (para simular el sesgo del primer plano). Salida: data/estimator_validation.json."""
import cv2, numpy as np, json, sys
sys.path.insert(0,'.')
from estimator import estimate_pair, bez_ease
base=cv2.imread('../ref/full/C_vault_emerge.png'); H,W=base.shape[:2]
def sprite():
    im=np.zeros((H,W,3),np.uint8); al=np.zeros((H,W),np.uint8); cx,cy=W//2,int(H*.52); INK=(13,8,22)
    def both(f): f(im); 
    cv2.line(im,(cx-40,cy+120),(cx-70,cy+330),INK,14); cv2.line(im,(cx+40,cy+120),(cx+70,cy+330),INK,14)
    cv2.ellipse(im,(cx,cy+60),(95,110),0,0,360,INK,-1); cv2.ellipse(im,(cx,cy+60),(84,99),0,0,360,(58,122,45),-1)
    cv2.ellipse(im,(cx,cy-80),(120,100),0,0,360,INK,-1); cv2.ellipse(im,(cx,cy-80),(110,90),0,0,360,(231,243,248),-1)
    for sx in (-38,38): cv2.circle(im,(cx+sx,cy-90),11,INK,-1)
    cv2.ellipse(im,(cx,cy-40),(46,22),0,0,180,INK,-1)
    al[:]=(im.sum(2)>0)*255; return im,al
fgim,fgal=sprite()
def warp(img,z,dx,dy):
    cx,cy=W/2,H/2; M=np.array([[z,0,cx-z*cx+dx*W],[0,z,cy-z*cy+dy*H]],np.float32); return cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def make(dur,logz,pan,shutter=.5,fps=30,sub=12,with_fg=False):
    # with_fg: False | 'anclado' (el sprite se mueve con la escena, como un billboard 3D) | 'fijo' (fijo en pantalla = peor caso)
    n=int(round(dur*fps))+8; ease=bez_ease([.40,.17,.63,.89]); frames=[]; truth=[]
    def pos(t): u=np.clip((t-4/fps)/dur,0,1); e=ease(u); return np.exp(logz*e), pan[0]*e, pan[1]*e
    for f in range(n):
        acc=np.zeros(base.shape,np.float32)
        for k in range(sub):
            t=(f+(k/(sub-1)-.5)*shutter)/fps; z,dx,dy=pos(t); sc=base
            if with_fg=='anclado': sc=np.where(fgal[...,None]>0,fgim,base)
            acc+=warp(sc,z,dx,dy)
        im=(acc/sub).astype(np.uint8)
        if with_fg=='fijo': im=np.where(fgal[...,None]>0,fgim,im)
        frames.append(im); z,dx,dy=pos(f/fps); truth.append((np.log(z),dx,dy))
    return frames,np.array(truth)
VARIANTS={'LK':dict(use_ecc=False,use_ink=False),'LK+tinta':dict(use_ecc=False,use_ink=True),'LK+tinta+ECC':dict(use_ecc=True,use_ink=True)}
res=[]
for with_fg in (False,'anclado','fijo'):
  for dur in (0.25,0.5,1.0,2.0):
    for kind,(logz,pan) in {'push':(0.18,(0,0)),'pan':(0.0,(0.25,0.0)),'mixto':(0.10,(0.12,-0.08))}.items():
      fr,tr=make(dur,logz,pan,with_fg=with_fg); fps=30
      vt=np.diff(tr,axis=0,prepend=tr[:1])*fps; sp_t=np.sqrt(0.5*vt[:,0]**2+vt[:,1]**2+vt[:,2]**2)
      for vname,kw in VARIANTS.items():
        est=np.array([(0,0,0)]+[estimate_pair(fr[i-1],fr[i],**kw) for i in range(1,len(fr))]); ve=est*fps
        sp_e=np.sqrt(0.5*ve[:,0]**2+ve[:,1]**2+ve[:,2]**2)
        res.append(dict(variant=vname,fg=with_fg,dur=dur,kind=kind,peak_true=float(sp_t.max()),peak_est=float(sp_e.max()),ratio_peak=float(sp_e.max()/max(sp_t.max(),1e-9)),
                        disp_ratio=float(np.linalg.norm(ve.sum(0))/max(np.linalg.norm(vt.sum(0)),1e-9)),rmse=float(np.sqrt(np.mean((sp_e-sp_t)**2)))))
json.dump(res,open('../data/estimator_validation.json','w'),indent=1)
for fg in (False,'anclado','fijo'):
    for v in VARIANTS:
        x=[a['ratio_peak'] for a in res if a['fg']==fg and a['variant']==v]
        print(f'{str(fg) if fg else "fondo solo":10s}',f'{v:13s} razón pico est/real: media {np.mean(x):.2f}  min {min(x):.2f}  max {max(x):.2f} (n={len(x)})')
