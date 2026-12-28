import sys,time;sys.path.insert(0,'scripts');import numpy as np,cv2;from vol import *
d,h=sys.argv[1],float(sys.argv[2]);S=np.array([-.75,-.35,.55]);S/=np.linalg.norm(S);I=[]
for f in sys.argv[4:]:
    t=time.time();D,T=np.load(f'{d}/{int(f):04d}.npy');n=D.shape;V=Vol(D,T,h,(n[0]/2,n[1]/2,0),(0,0,0),0,S);t1=time.time();Z=n[2]*h;c=cam((0,-Z*2.2,Z*.35),(0,0,Z*.5),62) if sys.argv[3]=='p' else cam((0,n[1]*h*.5+n[1]*h*.35,Z*.28),(0,0,Z*.4),24)
    W,H=432,768;o=V.render(*c,W,H,np.full((H,W),1e9),4./h,glow=9.);sky=np.linspace(0,1,H)[:,None,None]*np.array([.75,.85,.95])+(1-np.linspace(0,1,H))[:,None,None]*np.array([.12,.28,.62]);i=o[...,:3]*.42+(1-o[...,3:4])*sky;i=i*(1+i/9)/(1+i);I.append(np.clip(i*1.25,0,1)**(1/2.2));print(f,'light %.1f march %.1f'%(t1-t,time.time()-t1))
cv2.imwrite('cache/vp.jpg',(np.hstack(I)[...,::-1]*255).astype('u1'))
