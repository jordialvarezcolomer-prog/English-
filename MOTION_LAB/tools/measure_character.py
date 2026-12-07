#!/usr/bin/env python3
"""Mide la gramática del personaje 2D en una imagen: cabeza (ancho/alto), grosor de contorno, ojos, torso.
Uso: measure_character(img, seed_head=(x,y)) -> dict ; con overlay opcional para verificar a ojo."""
import cv2,numpy as np
def _fill(img,seed,tol):
    h,w=img.shape[:2]; m=np.zeros((h+2,w+2),np.uint8); b=cv2.GaussianBlur(img,(3,3),0)
    cv2.floodFill(b,m,seed,(0,0,0),(tol,)*3,(tol,)*3,cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE|(255<<8)|8); return m[1:-1,1:-1]>0
def _extent_dark(g,x,y,dx,dy,thr=70,maxn=80):
    n=0
    while n<maxn:
        xx,yy=x+dx*n,y+dy*n
        if not(0<=xx<g.shape[1] and 0<=yy<g.shape[0]) or g[yy,xx]>=thr: break
        n+=1
    return n
def measure_character(img,seed_head,tol=14,overlay=None):
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); fill=_fill(img,seed_head,tol)
    cnts,_=cv2.findContours(fill.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    if not cnts: return None
    c=max(cnts,key=cv2.contourArea); x,y,w,h=cv2.boundingRect(c); cx,cy=x+w//2,y+h//2
    # contorno: tinta oscura hacia fuera en 4 direcciones (en puntos sin pelo/gorro: laterales y abajo)
    ol=[_extent_dark(g,x-2,cy,-1,0),_extent_dark(g,x+w+2,cy,1,0),_extent_dark(g,cx,y+h+2,0,1)]
    outline=float(np.mean([o for o in ol if o>0])) if any(ol) else 0.0
    # ojos: componentes oscuros dentro de la cabeza (por encima del 62 % de la altura), a 6 px del borde
    inner=np.zeros_like(g); cv2.drawContours(inner,[c],-1,255,-1); inner=cv2.erode(inner,np.ones((13,13),np.uint8))
    dark=((g<60)&(inner>0)).astype(np.uint8); n,lab,st,cen=cv2.connectedComponentsWithStats(dark)
    comps=[(st[i,4],st[i,2],st[i,3],cen[i]) for i in range(1,n) if st[i,4]>=max(18,0.0004*w*h*50) and cen[i][1]<y+0.66*h]
    comps.sort(key=lambda t:-t[0]); eyes=comps[:2]
    r=dict(head_w=w,head_h=h,aspect=w/h,outline_px=outline,outline_over_head_w=outline/w,bbox=(x,y,w,h))
    if len(eyes)==2:
        e1,e2=sorted(eyes,key=lambda t:t[3][0]); r.update(eye_w_over_head_w=float(np.mean([e1[1],e2[1]]))/w,eye_h_over_head_w=float(np.mean([e1[2],e2[2]]))/w,
            eye_sep_over_head_w=float(e2[3][0]-e1[3][0])/w,eye_y_over_head_h=float((e1[3][1]+e2[3][1])/2-y)/h)
    if overlay:
        o=img.copy(); cv2.rectangle(o,(x,y),(x+w,y+h),(0,0,255),2)
        for e in eyes: cv2.circle(o,(int(e[3][0]),int(e[3][1])),6,(0,255,0),-1)
        cv2.imwrite(overlay,o)
    return r
