#!/usr/bin/env python3
"""Segmentación automática de la cabeza 2D en primeros planos y medida de su gramática (aspecto, contorno, ojos).
Cabeza = mayor blob 'piel' (claro, poco saturado o rosado) con huecos rellenos; contorno = tinta oscura contigua hacia fuera."""
import cv2,numpy as np,json,sys
def head_mask(img):
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV); H,S,V=[hsv[...,i].astype(int) for i in range(3)]
    skin=((V>170)&(S<95))|((V>170)&((H<14)|(H>165))&(S<130))      # crema/blanco o rosado
    skin=skin.astype(np.uint8); skin=cv2.morphologyEx(skin,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); skin=cv2.morphologyEx(skin,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(skin); h,w=skin.shape; best=None
    for i in range(1,n):
        x,y,bw,bh,a=st[i]
        if a<0.025*w*h or a>0.7*w*h: continue
        if x<=1 or x+bw>=w-1 or y<=1: continue                     # cabezas completas (sin tocar borde izq/dcha/superior)
        cnt,_=cv2.findContours((lab==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); c=max(cnt,key=cv2.contourArea)
        sol=cv2.contourArea(c)/max(cv2.contourArea(cv2.convexHull(c)),1)
        sc=a*sol*(1 if 0.8<bw/bh<1.7 else .3)
        if best is None or sc>best[0]: best=(sc,c)
    return None if best is None else best[1]
def measure(img,overlay=None):
    c=head_mask(img)
    if c is None: return None
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); fill=np.zeros(g.shape,np.uint8); cv2.drawContours(fill,[c],-1,255,-1)
    x,y,w,h=cv2.boundingRect(c); cx,cy=x+w//2,y+h//2
    def run(px,py,dx,dy):
        n=0
        while n<60:
            xx,yy=px+dx*n,py+dy*n
            if not(0<=xx<g.shape[1] and 0<=yy<g.shape[0]) or g[yy,xx]>=75: break
            n+=1
        return n
    ol=[run(x-2,cy,-1,0),run(x+w+2,cy,1,0),run(cx,y+h+2,0,1)]; ol=[o for o in ol if o>1]
    outline=float(np.median(ol)) if ol else 0.0
    inner=cv2.erode(fill,np.ones((11,11),np.uint8)); dark=((g<60)&(inner>0)).astype(np.uint8)
    n,lab,st,cen=cv2.connectedComponentsWithStats(dark); eyes=[(st[i,4],st[i,2],st[i,3],cen[i]) for i in range(1,n) if st[i,4]>=25 and cen[i][1]<y+0.62*h and st[i,2]<0.3*w]
    eyes=sorted(eyes,key=lambda t:-t[0])[:2]; r=dict(head_w=int(w),head_h=int(h),aspect=round(w/h,3),outline_over_head_w=round(outline/w,3))
    if len(eyes)==2:
        e1,e2=sorted(eyes,key=lambda t:t[3][0]); r.update(eye_w=round(float(np.mean([e1[1],e2[1]]))/w,3),eye_h=round(float(np.mean([e1[2],e2[2]]))/w,3),eye_sep=round(float(e2[3][0]-e1[3][0])/w,3),eye_y=round(float((e1[3][1]+e2[3][1])/2-y)/h,3))
    if overlay is not None:
        o=img.copy(); cv2.drawContours(o,[c],-1,(0,0,255),2)
        for e in eyes: cv2.circle(o,(int(e[3][0]),int(e[3][1])),5,(0,255,0),-1)
        overlay.append(o)
    return r
if __name__=='__main__':
    shots=[('A_tree',t) for t in (10.5,11.0,19.3,33.0,44.5,49.0,55.5)]+[('C_full',t) for t in (5.0,16.5,22.5,25.0,38.5,39.5,43.5)]
    ovl=[]; res=[]
    for v,t in shots:
        cap=cv2.VideoCapture(f'../ref/{v}/source.mp4'); cap.set(cv2.CAP_PROP_POS_MSEC,t*1000); ok,f=cap.read(); r=measure(f,ovl)
        res.append(dict(video=v,t=t,**(r or {})))
        print(v,t,r)
    json.dump(res,open('../data/head_measures.json','w'),indent=1)
    if ovl: cv2.imwrite('../ref/full/_heads_overlay.png',cv2.hconcat([cv2.resize(o,(216,384)) for o in ovl[:14]]))
