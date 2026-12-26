"""Weather, dust, lens and grade for scenes 2-8. usage: epcomp.py frames out scale [scenedir]"""
import sys,os,math,numpy as np,cv2
import kit,plans;from kit import SH,EP
import shots,comp,exr
from shots import _n,smooth
ORD=kit.times();CAMS={}
def which(f):
    for k in ORD:
        if SH[k]['a']<=f<SH[k]['b']: return k
def cam_at(f,s): return CAMS[0 if abs(f-round(f))<1e-6 else 1]
comp.cam_at=cam_at
def old_film(o,f):
    """1928: grey, soft, grainy, flickering, scratched"""
    H,W=o.shape[:2];q=H/1920;r=np.random.RandomState(f//2);g=cv2.GaussianBlur(o.astype('f').mean(-1)/255,(0,0),1.7*q);dx,dy=r.normal(0,2.2*q,2);g=cv2.warpAffine(g,np.float32([[1,0,dx],[0,1,dy]]),(W,H),borderMode=cv2.BORDER_REFLECT)
    g=np.clip((g-.07)*1.32,0,1);g=g*g*(3-2*g)*.55+g*.45;n=cv2.resize(r.randn(H//3,W//3).astype('f'),(W,H),interpolation=cv2.INTER_CUBIC);g=g*(1+.10*r.uniform(-1,1))+n*.038
    Y,X=np.mgrid[0:H,0:W].astype('f');g*=1-.62*np.clip(((X/W-.5)**2*1.6+(Y/H-.5)**2)*2.2-.12,0,1)
    for i in range(r.poisson(1.1)): x=int(r.rand()*W);cv2.line(g,(x,0),(x+int(r.normal(0,8*q)),H),float(r.choice([.85,.05])),1)
    for i in range(r.poisson(9)): cv2.circle(g,(int(r.rand()*W),int(r.rand()*H)),int(r.uniform(1,7)*q)+1,float(r.choice([.9,.04])),-1,cv2.LINE_AA)
    x=np.stack([g*.90,g*.985,g*1.04],-1);return (np.clip(x,0,1)*255+.5).astype(np.uint8)
def frame(f,W,H,sd):
    k=which(f);d=SH[k];s=d['s'];i=f-d['a'];t=i/30;bf=shots.SHOTS[s][0]+d['off']+i;q=H/1920;z=np.load(f'{sd}/{f:04d}.npz');CAMS[0]=(z['M0'],z['p0'],float(z['f0']));CAMS[1]=(z['M1'],z['p1'],float(z['f1']));M,p,foc=CAMS[0];kk=foc/36*H;comp.puffs();hc=comp.HC[s] if not d['calm'] else 1.;HZ=comp.HZ0*hc;comp.HZ=HZ
    im=np.maximum(exr.read(f'{sd}/{f:04d}.exr')[...,:3],0);im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC);im=np.maximum(im+(im-cv2.GaussianBlur(im,(0,0),1.6*q))*.55,0)
    if d['mist']: A=comp.mist(W//4,H//4,M,p,kk/4,t+k*1.7,*comp.WIND[s],float(k%9),d['mist'],-9,-9,0.);A=cv2.resize(A,(W,H),interpolation=cv2.INTER_CUBIC)[...,None];im=im*(1-A)+HZ*1.05*A
    D=z['P']
    if len(D):
        x,y,zz=comp.proj(D[:,:3],M,p,foc,W//2,H//2);S=np.zeros((H//2,W//2),np.float32)
        for j in np.argsort(-zz):
            if zz[j]<1.: continue
            ag=D[j,3];R=int(min((.25+D[j,5]*ag**.7)*foc/36*H/2/zz[j],420))
            if R<2: continue
            al=(.06 if d['fx']=='attic' else .15)*math.exp(-ag*2.2)*min(1,ag*14)*min(1,(zz[j]-1)/3);x0,y0=int(x[j])-R,int(y[j])-R;xa,ya,xb,yb=max(x0,0),max(y0,0),min(x0+2*R,W//2),min(y0+2*R,H//2)
            if xb<=xa or yb<=ya: continue
            sp=cv2.resize(np.rot90(comp.PUFF[int(D[j,4])],j%4),(2*R,2*R))[ya-y0:yb-y0,xa-x0:xb-x0]*al;S[ya:yb,xa:xb]=1-(1-S[ya:yb,xa:xb])*(1-sp)
        S=cv2.resize(cv2.GaussianBlur(S,(0,0),1.2),(W,H))[...,None];im=im*(1-S)+np.array([.105,.092,.074] if k==21 else [.150,.150,.132],'f')*hc*1.05*S
    rn=d['rain']
    if d['fx']=='attic': rn*=float(smooth((t-.25)/.3))
    if rn:
        for l,g in((1,.55),(0,.60)):
            R=comp.rain(bf,s,W,H,l)*rn
            if l==0:R=cv2.GaussianBlur(R,(0,0),1.1*q)
            R=1-np.exp(-R*g);im=im*(1-R[...,None])+HZ*1.38*R[...,None]
        if rn>.55:
            r=np.random.RandomState(k);n=18;xx=r.rand(n)*W;yy=r.rand(n)*H;R=r.lognormal(math.log(9),.55,n)*q;NX,NY,Cc,E=comp.drop_maps(W,H,*[v.astype('f') for v in(xx,yy,R,R*1.12,r.rand(n))]);Cc=cv2.GaussianBlur(Cc,(0,0),4.5*q);X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'));rf=cv2.remap(im.astype('f'),X-cv2.GaussianBlur(NX,(0,0),4*q)*70*q,Y-cv2.GaussianBlur(NY,(0,0),4*q)*70*q,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT);im=im*(1-Cc[...,None]*.55)+cv2.GaussianBlur(rf,(0,0),5*q)*Cc[...,None]*.55
    im=im*1.14*d['ev']/{1:2.75,2:2.7,3:2.65,4:2.65,5:2.85}[s]*np.array(d['tint'],'f')
    if d['fx']=='attic': im=im*(1-.35*smooth((t-.2)/.4))
    o=comp.grade(im.astype(np.float32),f,s,t+9 if s==4 else t,W,H);return old_film(o,f) if d['fx']=='1928' else o
if __name__=='__main__':
    fr=[]
    for p in sys.argv[1].split(','):
        if '-' in p:l,h=map(int,p.split('-'));fr+=range(l,h+1)
        else:fr.append(int(p))
    out=sys.argv[2];q=float(sys.argv[3]);sd=sys.argv[4] if len(sys.argv)>4 else EP+'/renders/scene';os.makedirs(out,exist_ok=True);cv2.setNumThreads(2)
    for f in fr:
        if os.path.exists(f'{sd}/{f:04d}.exr') and (os.environ.get('FORCE') or not os.path.exists(f'{out}/{f:04d}.png') or os.path.getmtime(f'{sd}/{f:04d}.exr')>os.path.getmtime(f'{out}/{f:04d}.png')): cv2.imwrite(f'{out}/{f:04d}.png',frame(f,int(1080*q),int(1920*q),sd))
