"""Storm aura (turquoise lightning, hovering rain) and sky painted around a character render. aura.py in.exr out.png"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np,cv2,ink
def bolt(r,a,b,rough=.22,n=7):
    P=np.array([a,b],float)
    for _ in range(n):
        m=(P[:-1]+P[1:])/2;d=P[1:]-P[:-1];m+=np.stack([-d[:,1],d[:,0]],1)*r.normal(0,rough,(len(m),1));Q_=np.empty((len(P)+len(m),2));Q_[::2]=P;Q_[1::2]=m;P=Q_
    return P
def draw(im,P,w,taper=True):
    n=len(P)
    for i in range(n-1): cv2.line(im,tuple((P[i]*16).astype(int)),tuple((P[i+1]*16).astype(int)),1.,max(1,int(round(w*((1-i/n)**.7 if taper else 1)))),cv2.LINE_AA,4)
def glow(L,s,col,core=1.):
    o=np.zeros(L.shape+(3,),np.float32)
    for k,g in ((3,1.1),(12,.8),(40,.55)): o+=cv2.GaussianBlur(L,(0,0),k*s)[...,None]*g*np.array(col,np.float32)
    return o+L[...,None]*core
def noise(h,w,r,f0,oc=6):
    o=np.zeros((h,w),np.float32);a=1.
    for i in range(oc): f=f0*2**i;o+=a*cv2.resize(r.random((max(2,int(h*f/w)+2),f+2)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC);a*=.5
    return (o-o.min())/(o.max()-o.min())
def storm(exr,seed=3,scale=.5,ground=True):
    D=ink.passes(exr);A=ink.g(D,'Combined.A');h,w=A.shape;s=h/3840;r=np.random.default_rng(seed)
    y=np.linspace(0,1,h)[:,None];n=noise(h,w,r,3);m=noise(h,w,r,2);cl=np.clip((n*.6+m*.7-.42)*2.4,0,1);cl=np.floor(cl*5+.35*noise(h,w,r,12,3))/5;cl=cv2.GaussianBlur(cl,(0,0),2.2*s)[...,None]
    sky=np.array([.020,.045,.085])*(1-y[...,None])+np.array([.10,.21,.26])*y[...,None];bg=sky*(.55+1.25*cl)
    yy,xx=np.mgrid[0:h,0:w];ys,xs=np.where(A>.5);cx,cy=xs.mean(),ys.mean();bot=ys.max();q=np.exp(-(((xx-cx)/(.50*w))**2+((yy-cy)/(.36*h))**2))[...,None];bg=bg+q*np.array([.05,.34,.36])
    back=np.zeros((h,w),np.float32)
    for i in range(7): x0=w*r.uniform(.02,.98);draw(back,bolt(r,(x0,-20),(cx+(x0-cx)*r.uniform(.15,.6),h*r.uniform(.25,.6)),.16),13*s*r.uniform(.5,1.2))
    for i in range(16):
        a=r.uniform(0,2*np.pi);R=np.array([.22*w,.24*h]);p=np.array([cx,cy])+R*[np.cos(a),np.sin(a)]*r.uniform(.6,1.);e=p+np.array([np.cos(a)*.24*w,np.sin(a)*.10*h-.07*h])*r.uniform(.5,1.2);draw(back,bolt(r,p,e,.2),8*s)
    if ground:
        gz=h*.79;g=np.clip((yy-gz)/(h-gz),0,1)[...,None];rock=np.floor((noise(h,w,r,7)*.8+.2*noise(h,w,r,30,2))*5)/5;gm=(yy>gz+(noise(h,w,r,5)[int(gz)][None]-.5)*.05*h)[...,None];bg=np.where(gm,np.array([.030,.045,.060])*(.5+1.9*rock[...,None])*(1.4-g),bg)
        sh=np.exp(-((xx-cx-.03*w)/(.33*w))**2-((yy-bot+.012*h)/(.022*h))**2)[...,None];bg=np.where(gm,bg*(1-.75*sh),bg)
    bg=bg+glow(back,s,(.02,.62,.62))*.9
    B8=ink.compose(D,(0,0,0),1.)[...,::-1].astype(np.float32)/255;fg=np.where(B8<=.04045,B8/12.92,((B8+.055)/1.055)**2.4);ink_a=np.clip(cv2.GaussianBlur(cv2.dilate((A>.5).astype(np.float32),np.ones((max(1,int(5*s)),)*2)),(0,0),.8),0,1)[...,None]
    edge=np.clip(cv2.GaussianBlur(1-(A>.5).astype(np.float32),(0,0),16*s)-.18,0,1)[...,None]*2*(A>.5)[...,None];fg=fg*(1-.35*edge)+edge*np.array([.02,.42,.42])*.55
    halo=cv2.GaussianBlur((A>.5).astype(np.float32),(0,0),34*s)[...,None];bg=bg+halo*np.array([.03,.55,.55])*.7;c=bg*(1-ink_a)+fg*ink_a
    fr=np.zeros((h,w),np.float32);low=np.where(ys>ys.min()+.30*(ys.max()-ys.min()))[0];ii=r.choice(low,9)
    for i in ii: p=np.array([xs[i],ys[i]],float);a=r.uniform(0,2*np.pi);draw(fr,bolt(r,p,p+np.array([np.cos(a),np.sin(a)])*w*r.uniform(.07,.17),.24),5.5*s)
    dr=np.zeros((h,w),np.float32)
    for i in range(170): p=np.array([r.uniform(0,w),r.uniform(0,h)]);k=r.random()**3;L_=(10+46*k)*s;cv2.ellipse(dr,tuple(int(a) for a in p),(max(1,int(L_*.32)),max(2,int(L_))),float(r.normal(0,7)),0,360,.35+.5*r.random(),-1,cv2.LINE_AA)
    c=c+glow(fr,s,(.02,.62,.62))*.75+dr[...,None]*np.array([.22,.75,.78])*.55
    c=np.where(c>.75,.75+.25*(1-np.exp(-(c-.75)/.25)),c);c=np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055)
    if scale!=1: c=cv2.resize(c.astype(np.float32),None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    return (np.clip(c[...,::-1],0,1)*255+.5).astype(np.uint8)
if __name__=='__main__': cv2.imwrite(sys.argv[2],storm(sys.argv[1],int(sys.argv[3]) if len(sys.argv)>3 else 3))
