"""One-word captions: white, heavy black outline, small pop on every word, locked to words.json"""
import json,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
EP=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));W=json.load(open(EP+'/words.json'));END=83.52;CY=1330;_c={}
def at(f):
    """word on screen at frame f, frames since it appeared"""
    t=(f+.5)/30;k=None
    for i,w in enumerate(W):
        if round(w['t0']*30)<=f: k=i
    if k is None: return None,0
    w=W[k]
    if t>w['t1']+.45: return None,0
    return k,f-round(w['t0']*30)
def art(word,s):
    key=(word,s)
    if key in _c: return _c[key]
    size=128;tx=word.upper();F=lambda z:ImageFont.truetype(EP+'/assets/Montserrat-Black.ttf',z);b=F(size).getbbox(tx)
    if b[2]-b[0]>880:size=int(size*880/(b[2]-b[0]))
    f=F(int(size*s));st=max(8,int(size*s*.095));im=Image.new('L',(1080,340),0);d=ImageDraw.Draw(im);d.text((540,170),tx,font=f,fill=255,anchor='mm',stroke_width=st);tm=Image.new('L',(1080,340),0);ImageDraw.Draw(tm).text((540,170),tx,font=f,fill=255,anchor='mm')
    sh=im.filter(ImageFilter.GaussianBlur(14));o=np.asarray(im,'f')/255;t=np.asarray(tm,'f')/255;a=1-(1-o)*(1-np.roll(np.asarray(sh,'f')/255,8,0)*.55);_c[key]=(a[...,None],t[...,None]);return _c[key]
def draw(img,f):
    k,n=at(f)
    if k is None: return img
    a,t=art(W[k]['w'].strip(".,!?"),{0:.86,1:1.07,2:1.03}.get(n,1.));y=CY-170;R=img[y:y+340].astype('f');R=R*(1-a)+255*t;img[y:y+340]=np.clip(R,0,255).astype('uint8');return img
if __name__=='__main__':
    import cv2,sys
    L=[]
    for f in(75,310,1700,2090):
        p=f'{EP}/renders/final2/{f:04d}.png';i=cv2.imread(p) if os.path.exists(p) else np.full((1920,1080,3),90,'uint8');L.append(cv2.resize(draw(i,f),(405,720)))
    cv2.imwrite(EP+'/cache/sub.jpg',np.hstack(L))
