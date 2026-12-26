"""Rain, blown mist, breakup dust, lens and grade for the hook. usage: hookcomp.py frames out scale [scenedir]"""
import sys,os,math,numpy as np,cv2
import hook;from hook import CUT,which,cam_M,EP
import shots,comp,exr
from shots import _n
K=[None]
def cam_at(f,s):
    k=K[0];return cam_M(k,(f-shots.SHOTS[s][0]-CUT[k][3])/30)
comp.cam_at=cam_at
LOOK=dict(A=(4.6,.0,.8),B=(2.7,.5,1.),C=(2.75,.55,1.),D=(2.6,.55,1.),E=(2.7,.5,1.),F=(3.1,.07,.8),G=(3.3,.25,.45),H=(3.2,0,0),I=(3.7,0,0))   # exposure, mist, rain
def frame(f,W,H,sd):
    k=which(f);K[0]=k;a,b,s,off=CUT[k];bf=shots.SHOTS[s][0]+off+f-a;t=(f-a)/30;q=H/1920;ev,ms,rn=LOOK[k];comp.puffs();HZ=comp.HZ0*comp.HC[s]
    im=np.maximum(exr.read(f'{sd}/{f:04d}.exr')[...,:3],0);im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC);im=np.maximum(im+(im-cv2.GaussianBlur(im,(0,0),1.6*q))*.55,0);M,p,foc=cam_M(k,t);kk=foc/36*H
    if ms:
        A=comp.mist(W//4,H//4,M,p,kk/4,t+ord(k)*1.7,*comp.WIND[s],float(ord(k)%9),ms,-9,-9,0.);A=cv2.resize(A,(W,H),interpolation=cv2.INTER_CUBIC)[...,None];im=im*(1-A)+HZ*1.05*A
    D=np.load(f'{sd}/{f:04d}.npz')['P']
    if len(D):
        x,y,z=comp.proj(D[:,:3],M,p,foc,W//2,H//2);S=np.zeros((H//2,W//2),np.float32)
        for i in np.argsort(-z):
            if z[i]<1.: continue
            ag=D[i,3];R=int(min((.25+D[i,5]*ag**.7)*foc/36*H/2/z[i],420))
            if R<2: continue
            al={'A':.10,'F':.06}.get(k,.17)*math.exp(-ag*2.2)*min(1,ag*14)*min(1,(z[i]-1)/3);x0,y0=int(x[i])-R,int(y[i])-R;xa,ya,xb,yb=max(x0,0),max(y0,0),min(x0+2*R,W//2),min(y0+2*R,H//2)
            if xb<=xa or yb<=ya: continue
            sp=cv2.resize(np.rot90(comp.PUFF[int(D[i,4])],i%4),(2*R,2*R))[ya-y0:yb-y0,xa-x0:xb-x0]*al;S[ya:yb,xa:xb]=1-(1-S[ya:yb,xa:xb])*(1-sp)
        S=cv2.resize(cv2.GaussianBlur(S,(0,0),1.2),(W,H))[...,None];im=im*(1-S)+np.array([.150,.150,.132],'f')*comp.HC[s]*1.05*S
    if k=='A': rn*=float(hook.smooth((t-.45)/.35))
    if rn:
        for l,g in((1,.55),(0,.60)):
            R=comp.rain(bf,s,W,H,l)*rn
            if l==0:R=cv2.GaussianBlur(R,(0,0),1.1*q)
            R=1-np.exp(-R*g);im=im*(1-R[...,None])+HZ*1.38*R[...,None]
        r=np.random.RandomState(ord(k));n=20;xx=r.rand(n)*W;yy=r.rand(n)*H;R=r.lognormal(math.log(9),.55,n)*q
        NX,NY,Cc,E=comp.drop_maps(W,H,*[v.astype('f') for v in(xx,yy,R,R*1.12,r.rand(n))]);Cc=cv2.GaussianBlur(Cc,(0,0),4.5*q);X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'));rf=cv2.remap(im.astype('f'),X-cv2.GaussianBlur(NX,(0,0),4*q)*70*q,Y-cv2.GaussianBlur(NY,(0,0),4*q)*70*q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT);im=im*(1-Cc[...,None]*.55)+cv2.GaussianBlur(rf,(0,0),5*q)*Cc[...,None]*.55
    im=im*1.14*ev/{1:2.75,2:2.7,3:2.65,4:2.65,5:2.85}[s]
    if k in'HI': im=im*np.array([.90,1.09,.86],'f')          # the green sky before the storm
    if k=='A': im=im*(1.0-.42*hook.smooth((t-.35)/.5))
    return comp.grade(im.astype(np.float32),bf,s,t+9 if s==4 else t,W,H)
if __name__=='__main__':
    fr=[]
    for p in sys.argv[1].split(','):
        if '-' in p:l,h=map(int,p.split('-'));fr+=range(l,h+1)
        else:fr.append(int(p))
    out=sys.argv[2];q=float(sys.argv[3]);sd=sys.argv[4] if len(sys.argv)>4 else EP+'/renders/scene';os.makedirs(out,exist_ok=True);cv2.setNumThreads(2)
    for f in fr:cv2.imwrite(f'{out}/{f:04d}.png',frame(f,int(1080*q),int(1920*q),sd))
