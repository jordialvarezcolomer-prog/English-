"""Ray-marches the simulated ash with sunlight, multiple scattering and lava glow. All in metres; camera = (M,p,focal) with M columns right, up, back."""
import numpy as np,numba as nb,os
from scipy.ndimage import gaussian_filter as G,maximum_filter
nb.set_num_threads(int(os.environ.get('NT','4')));J=nb.njit(parallel=True,fastmath=True,cache=True)
from fluid import tri,noise
@J
def half(a):
    X,Y,Z=a.shape[0]//2,a.shape[1]//2,a.shape[2]//2;o=np.empty((X,Y,Z),np.float32)
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                s=0.
                for c in range(8):s+=a[2*i+(c&1),2*j+((c>>1)&1),2*k+(c>>2)]
                o[i,j,k]=s*.125
    return o
@J
def sunt(d,l,st,n):
    """optical path to the sun through grid d (cells), step st cells"""
    X,Y,Z=d.shape;o=np.empty((X,Y,Z),np.float32)
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                s=0.;x=float(i);y=float(j);z=float(k);h=st*.5
                for q in range(n):
                    a=x+l[0]*h;b=y+l[1]*h;c=z+l[2]*h
                    if a<0 or b<0 or c<0 or a>X-1 or b>Y-1 or c>Z-1: break
                    e=st*(1+q*.05);s+=tri(d,a,b,c)*e;h+=e
                o[i,j,k]=s
    return o
@J
def path(d,P,l,st,n):
    """same, for loose points (ground shadows), in cells of d"""
    o=np.zeros(len(P),np.float32);X,Y,Z=d.shape
    for i in nb.prange(len(P)):
        s=0.
        for q in range(n):
            h=(q+.5)*st;a=P[i,0]+l[0]*h;b=P[i,1]+l[1]*h;c=P[i,2]+l[2]*h
            if c>Z-1: break
            if a<0 or b<0 or c<0 or a>X-1 or b>Y-1: continue
            s+=tri(d,a,b,c)*st
        o[i]=s
    return o
@J
def march(D,T,L,A,B,N,R,M,p,f,W,H,dep,h,sig,sun,sky,gnd,l,alb,det,glow,seed,g1,scr,fq,lo):
    """D density, T heat, L sun path, A occlusion, B occupied blocks, N tiling noise; R,p: world->cells. Returns premultiplied rgb, alpha, distance"""
    o=np.zeros((H,W,5),np.float32);X,Y,Z=D.shape;px=36./H/f;nn=N.shape[0]
    for y in nb.prange(H):
        for x in range(W):
            cx=(x+.5-W*.5)*px;cy=-(y+.5-H*.5)*px;dx=M[0,0]*cx+M[0,1]*cy-M[0,2];dy=M[1,0]*cx+M[1,1]*cy-M[1,2];dz=M[2,0]*cx+M[2,1]*cy-M[2,2];ln=np.sqrt(dx*dx+dy*dy+dz*dz);dx/=ln;dy/=ln;dz/=ln
            ax=(R[0,0]*dx+R[0,1]*dy+R[0,2]*dz)/h;ay=(R[1,0]*dx+R[1,1]*dy+R[1,2]*dz)/h;az=(R[2,0]*dx+R[2,1]*dy+R[2,2]*dz)/h;t0=0.;t1=dep[y,x]
            for q in range(3):
                e=(ax,ay,az)[q];s=(p[0],p[1],p[2])[q];m=(X,Y,Z)[q]-2.
                if abs(e)<1e-12:
                    if s<1 or s>m:t1=-1.
                else:
                    a=(1-s)/e;b=(m-s)/e;t0=max(t0,min(a,b));t1=min(t1,max(a,b))
            if t1<=t0: continue
            c=dx*l[0]+dy*l[1]+dz*l[2];v=np.sin(x*12.9898+y*78.233+seed*37.719)*43758.5453;v-=np.floor(v);t=t0+v*.7*h;tr=1.;r=0.;g=0.;bb=0.;td=0.
            while t<t1:
                i=p[0]+ax*t;j=p[1]+ay*t;k=p[2]+az*t
                if not B[int(i)>>3,int(j)>>3,int(k)>>3]: t+=3.*h;continue
                d=tri(D,i,j,k)
                if d>.02:
                    cav=1.
                    if det>0:
                        q=fq;w=1.;no=0.
                        for o_ in range(4):
                            a0=(i+scr[0])*q+o_*17.3;a1=(j+scr[1])*q+o_*5.1;a2=(k+scr[2])*q+o_*9.7;mm=nn-1;no+=w*tri(N,a0-mm*np.floor(a0/mm),a1-mm*np.floor(a1/mm),a2-mm*np.floor(a2/mm));q*=2.05;w*=.60
                        e=min(max((d-lo+.10)/.24,0.),1.);d=d+det*(no-.25)*e*e*(3-2*e)*(1-d)*1.5;cav=min(max(.62+.62*no,.22),1.25)
                    d=min(max((d-lo)/(.52-lo),0.),1.);d=d*d*(3-2*d)
                if d>.004:
                    st=.65*h;a=1-np.exp(-d*sig*st);s=tri(L,i*.5-.25,j*.5-.25,k*.5-.25);occ=tri(A,i*.5-.25,j*.5-.25,k*.5-.25);e=0.;w=1.;ex=sig*h*2.;ge=g1
                    for _ in range(4):
                        e+=w*np.exp(-s*ex)*((1-ge*ge)/(1+ge*ge-2*ge*c)**1.5*.5+.5);w*=.52;ex*=.30;ge*=.5
                    e*=cav;up=occ*cav;he=tri(T,i,j,k);he=max(0.,(he-.86)/.14);he=he*he*glow*(.35+.65*occ)
                    r+=tr*a*(alb[0]*(sun[0]*e+sky[0]*up+gnd[0]*(1-up)*.5*up)+he*1.);g+=tr*a*(alb[1]*(sun[1]*e+sky[1]*up+gnd[1]*(1-up)*.5*up)+he*.24);bb+=tr*a*(alb[2]*(sun[2]*e+sky[2]*up+gnd[2]*(1-up)*.5*up)+he*.035);td+=tr*a*t;tr*=1-a
                    if tr<.006: break
                    t+=st
                else: t+=.9*h
            o[y,x,0]=r;o[y,x,1]=g;o[y,x,2]=bb;o[y,x,3]=1-tr;o[y,x,4]=td/max(1-tr,1e-4)
    return o
_N=None
def tile(n=96):
    global _N
    if _N is None:
        f=np.fft.rfftn(np.random.RandomState(3).normal(size=(n,)*3));k=np.sqrt(sum(a*a for a in np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n,np.fft.rfftfreq(n)*n,indexing='ij')));a=np.fft.irfftn(f*np.exp(-((k-7)/3.5)**2),s=(n,)*3);a/=a.std();_N=(np.abs(a)-.62).astype(np.float32)   # billow noise: round bumps, sharp creases
    return _N
class Vol:
    """one frame of a simulation placed in the world: cell size h, position of cell (c0) at pos, yaw"""
    def __init__(s,D,T,h,c0,pos,yaw=0.,sun=(0,0,1),mirror=False,soft=1.7):
        if mirror:D=D[::-1];T=T[::-1]
        s.D=np.ascontiguousarray(D).astype(np.float32)/255;s.T=np.ascontiguousarray(T).astype(np.float32)/255;s.D=G(s.D,soft);s.h=h;c,n=np.cos(yaw),np.sin(yaw);s.R=np.array([[c,n,0],[-n,c,0],[0,0,1.]]);s.c0=np.array(c0,float);s.pos=np.array(pos,float);s.l=np.array(sun,float)
        q=np.clip((s.D-.30)/.22,0,1);s.d2=half(q);s.ls=s.R@s.l;s.L=sunt(s.d2,s.ls,1.3,60);s.A=np.exp(-(1.1*G(s.d2,1.5)+1.5*G(s.d2,5)+1.7*G(np.pad(s.d2,((0,0),(0,0),(0,10)))[...,10:],10))).astype(np.float32)
        X,Y,Z=[(m+7)//8 for m in s.D.shape];b=np.zeros((X*8,Y*8,Z*8),bool);b[:s.D.shape[0],:s.D.shape[1],:s.D.shape[2]]=s.D>.02;s.B=maximum_filter(b.reshape(X,8,Y,8,Z,8).any((1,3,5)),3)
    def cells(s,P): return (P-s.pos)@s.R.T/s.h+s.c0
    def shadow(s,P,sig):
        sh=P.shape[:-1];return np.exp(-path(s.d2,(s.cells(P.reshape(-1,3))*.5).astype(np.float32),s.ls,2.,90)*2*s.h*sig).reshape(sh)
    def render(s,M,p,f,W,H,dep,sig,sun=(3.2,2.85,2.35),sky=(.55,.72,1.),gnd=(.25,.22,.18),alb=(.62,.57,.52),det=.35,glow=0.,seed=0,g=.35,scroll=(0,0,0),fq=.9,lo=.30):
        a=lambda q:tuple(float(e) for e in q);return march(s.D,s.T,s.L,s.A,s.B,tile(),s.R,np.asarray(M,float),s.cells(np.asarray(p,float)),float(f),W,H,dep.astype(np.float32),float(s.h),float(sig),a(sun),a(sky),a(gnd),a(s.l),a(alb),float(det),float(glow),seed,float(g),a(scroll),float(fq),float(lo))
def cam(p,q,f,roll=0.):
    p=np.array(p,float);z=p-np.array(q,float);z/=np.linalg.norm(z);r=np.cross((0,0,1.),z);r/=np.linalg.norm(r);u=np.cross(z,r);c,s=np.cos(roll),np.sin(roll);return np.stack([r*c+u*s,u*c-r*s,z],1),p,f
