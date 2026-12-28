"""Puts simulated ash, bombs and lava spray into the ground renders, with cast shadows, air haze, bloom and a daylight grade. usage: comp.py shot frames|all [scale]"""
import sys,os,math;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np,cv2,OpenEXR;from vol import *
from scipy.ndimage import gaussian_filter
R0=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));AZ,EL=math.radians(292),math.radians(38);SUN=np.array([math.sin(AZ)*math.cos(EL),math.cos(AZ)*math.cos(EL),math.sin(EL)]);SUM=np.array([30.,60.,2650.])
def exr(p):
    with OpenEXR.File(p,separate_channels=True) as f:
        c={k:v for p in f.parts for k,v in p.channels.items()};g=lambda e:np.asarray(c[next(k for k in c if k.endswith(e))].pixels,np.float32);return np.stack([g('Combined.'+n) for n in 'RGB'],-1),g(next(e for e in('Depth.Z','Depth.V','.Z','.V') if any(k.endswith(e) for k in c)))
_c={}
def sim(name,t):
    """volume at fractional frame t (blend of neighbours)"""
    def L(i):
        k=(name,i)
        if k not in _c:
            while len(_c)>3:_c.pop(next(iter(_c)))
            _c[k]=np.load(f'{R0}/cache/{name}/{i:04d}.npy')
        return _c[k]
    n=max(int(f[:4]) for f in os.listdir(f'{R0}/cache/{name}') if f.endswith('.npy'));t=min(max(t,0),n-.001);i=int(t);w=t-i;A=L(i)
    if w<.02: return A
    B=L(i+1);return (A*np.float32(1-w)+B*np.float32(w)).astype('u1')
def rays(M,f,W,H):
    px=36/H/f;x=(np.arange(W)+.5-W/2)*px;y=-(np.arange(H)+.5-H/2)*px;X,Y=np.meshgrid(x,y);d=X[...,None]*M[:,0]+Y[...,None]*M[:,1]-M[:,2];l=np.linalg.norm(d,axis=-1);return d/l[...,None],l
def proj(M,p,f,W,H,P):
    q=(P-p)@M;z=-q[:,2];s=H*f/36;return np.stack([W/2+q[:,0]/np.maximum(z,1e-3)*s,H/2-q[:,1]/np.maximum(z,1e-3)*s],1),z,s
def ballistic(seed,n,o,v,spread,g,life,t,dt,rate,up=1.,size=(1,3)):
    """stones thrown from o (m): positions now and dt earlier, age, radius, heat"""
    r=np.random.RandomState(seed);b=r.uniform(-life,rate,n);a=t-b;d=r.normal(size=(n,3))*spread;d[:,2]=abs(d[:,2])*.4+up;d/=np.linalg.norm(d,axis=1)[:,None];V=d*(v*r.uniform(.35,1.,n)**.7)[:,None];R=size[0]+(size[1]-size[0])*r.rand(n)**3;ok=(a>0)&(a<life)
    f=lambda a:o+r2+V*a[:,None]+np.array([0,0,-g/2])*a[:,None]**2
    r2=r.normal(size=(n,3))*np.array([1,1,.1])*size[2] if len(size)>2 else 0*V;return f(a)[ok],f(np.maximum(a-dt,0))[ok],a[ok],R[ok]
def streaks(img,al,M,p,f,A,B,rad,col,op,dist,W,H):
    """tapered blurred capsules; img premultiplied"""
    a,za,s=proj(M,p,f,W,H,A);b,zb,_=proj(M,p,f,W,H,B)
    for i in np.argsort(-za):
        if za[i]<1 or zb[i]<1 or not(-60<a[i,0]<W+60 and -60<a[i,1]<H+60):continue
        r=rad[i]*s/za[i]
        if r<.12: continue
        x,y=int(np.clip(a[i,0],0,W-1)),int(np.clip(a[i,1],0,H-1))
        if dist[y,x]<za[i]*.98: continue
        L=np.hypot(*(a[i]-b[i]));w=max(r,.7);m=int(w*2+3);x0,x1=int(min(a[i,0],b[i,0]))-m,int(max(a[i,0],b[i,0]))+m;y0,y1=int(min(a[i,1],b[i,1]))-m,int(max(a[i,1],b[i,1]))+m;x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,W),min(y1,H)
        if x1<=x0 or y1<=y0 or (x1-x0)*(y1-y0)>4e6: continue
        X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1));d=b[i]-a[i];h=np.clip(((X-a[i,0])*d[0]+(Y-a[i,1])*d[1])/max(L*L,1e-6),0,1);D=np.hypot(X-a[i,0]-h*d[0],Y-a[i,1]-h*d[1]);k=np.clip(1.3-D/w,0,1)*min(1,(r/w)**1.2)*min(1.,2.2*w/(L+w)*1.6)*op;k=k[...,None].astype(np.float32);img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*(1-k)+k*col[i];al[y0:y1,x0:x1]=al[y0:y1,x0:x1]*(1-k)+k
HAZE=np.array([.42,.55,.74],np.float32)
def grade(a,ex=1.,con=1.12,sat=1.12,seed=0,grain=.003,warm=1.):
    b=np.maximum(a*ex,0);hi=np.maximum(b-1.1,0);bl=sum(w*cv2.GaussianBlur(hi,(0,0),s) for w,s in((.10,4),(.07,16),(.05,50)));b=b+np.minimum(bl,3.)
    x=b*.62;c=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);c=np.clip(c,0,1)**(1/2.2);l=c@np.array([.25,.66,.09],np.float32);c=l[...,None]+(c-l[...,None])*sat;c=.5+(c-.5)*con;c=c*np.array([1+.02*warm,1.,1-.02*warm],np.float32)
    H,W=c.shape[:2];Y,X=np.mgrid[0:H,0:W];v=1-.16*np.clip(((X/W-.5)**2*1.2+(Y/H-.5)**2)*2.2,0,1)[...,None];n=np.random.RandomState(seed).normal(size=(H,W,1)).astype(np.float32);n=cv2.GaussianBlur(n,(0,0),.6)[...,None];return np.clip(c*v+n*grain*1.8,0,1)
SK='surge' if os.path.exists(R0+'/cache/surge/0080.npy') else 's0'
import shots_v
def frame(k,i,sc=1.,src=None):
    src=src or f'{R0}/renders/g{k}';C,Z=exr(f'{src}/{i:04d}.exr');q=np.load(f'{src}/{i:04d}.npz');O=q['O'];cams=[(q['M'][j],q['p'][j]+O,float(q['f'][j])) for j in range(4)];M,p,f=cams[1]
    h=C.shape[0];H=int(h*sc);W=int(C.shape[1]*sc)
    C=np.maximum(cv2.resize(C,(W,H),interpolation=cv2.INTER_AREA) if H!=h else C,0)
    Z=cv2.resize(Z,(W,H),interpolation=cv2.INTER_NEAREST);d,l=rays(M,f,W,H);sky=Z>9e4;D=np.where(sky,1e9,Z*l).astype(np.float32);return shots_v.SHOT[k](sys.modules[__name__],i,dict(C=C,C0=C,D=D,sky=sky,cams=cams,d=d,W=W,H=H,O=O,sc=sc))
def guided(I,p,r,eps=4e-4):
    b=lambda q:cv2.blur(q,(2*r+1,2*r+1));mI=b(I);mp=b(p);v=b(I*I)-mI*mI+eps
    if p.ndim==2:c=(b(I*p)-mI*mp)/v;return b(c)*I+b(mp-c*mI)
    return np.stack([guided(I,p[...,j],r,eps) for j in range(p.shape[2])],-1)
def matte(x,o):
    """one depth per pixel gives blocky leaves and wires: around depth edges let the anti-aliased picture itself decide how much ash shows"""
    if 'G' not in x:
        k=np.ones((3,3));D=np.minimum(x['D'],3e4);e=(cv2.dilate(D,k)/np.maximum(cv2.erode(D,k),.1)>1.25).astype(np.float32);x['E']=np.clip(cv2.GaussianBlur(cv2.dilate(e,k),(0,0),1.),0,1)[...,None];C=x['C0'];x['G']=np.clip(C@np.array([.2,.5,.3],np.float32),0,1.2)**.5
    q=np.clip(guided(x['G'],o[...,:4].astype(np.float32),max(int(x['H']/280),2)),0,None);q[...,3]=np.minimum(q[...,3],1);r=o.copy();r[...,:4]=o[...,:4]*(1-x['E'])+q*x['E'];return r
def over(x,V,sig,shade=.8,hz=60000.,ns=4,**kw):
    """shadow the ground, then lay the ash over it"""
    C,D,W,H=x['C'],x['D'],x['W'],x['H'];M,p,f=x['cams'][1];s=4;P=p+x['d'][::s,::s]*np.minimum(D[::s,::s],2e5)[...,None]
    if shade: T=V.shadow(P,sig*.5);T=np.where(x['sky'][::s,::s],1,T).astype(np.float32);T=cv2.resize(cv2.GaussianBlur(T,(0,0),1.5),(W,H))[...,None];T=np.where(x['sky'][...,None],1,T);u=T+(1-T)*(1-shade)*np.array([.95,1.,1.10],np.float32);C=C*u;x['sh']=x.get('sh',1)*u
    Dm=cv2.dilate(D,np.ones((3,3)));o=np.mean([V.render(*x['cams'][j],W,H,Dm,sig,seed=j*7+x.get('seed',0),**kw) for j in range(ns)],0);o=matte(x,o);a=o[...,3:4];d=o[...,4:5]/1.;fz=np.exp(-d/hz);r=o[...,:3]*fz+HAZE*a*(1-fz);x['C']=(C*(1-a)+r).astype(np.float32);x['A']=1-(1-x.get('A',0))*(1-a[...,0]);x['VD']=np.where(a[...,0]>.4,np.minimum(D,d[...,0]),D);return x
def air(x,L,base=0.):
    D=np.minimum(x['D'],1.5e5) if L>30000 else cv2.medianBlur(np.where((x['D']>9000)&~x['sky'],2500,np.minimum(x['D'],7500)).astype(np.float32),5)   # road shots: distant plains seen through gaps in the grass must not sparkle
    f=np.exp(-np.maximum(D-base,0)/L)[...,None];x['C']=np.where(x['sky'][...,None],x['C'],x['C']*f+HAZE*(1-f)).astype(np.float32);return x
if __name__=='__main__':
    k=int(sys.argv[1]);src=os.environ.get('SRC');sc=float(sys.argv[3]) if len(sys.argv)>3 else 1.;out=os.environ.get('OUT',f'{R0}/renders/c{k}');os.makedirs(out,exist_ok=True)
    fr=sorted(int(f[:4]) for f in os.listdir(src or f'{R0}/renders/g{k}') if f.endswith('.exr') and 'tmp' not in f) if sys.argv[2]=='all' else [int(a) for a in sys.argv[2].split(',')]
    import time
    for i in fr:
        fn=f'{out}/{i:04d}.png'
        if os.path.exists(fn) and sys.argv[2]=='all': continue
        t=time.time();im=frame(k,i,sc,src)
        if sc==1:im=cv2.resize(im,(1080,1920),interpolation=cv2.INTER_CUBIC);im=np.clip(im+(im-cv2.GaussianBlur(im,(0,0),1.4))*.55+cv2.GaussianBlur(np.random.RandomState(i).normal(size=(1920,1080,1)).astype('f4'),(0,0),.55)[...,None]*.016,0,1)
        cv2.imwrite(fn,(im[...,::-1]*255+.5).astype('u1'));print('C',k,i,'%.1fs'%(time.time()-t),flush=True)
