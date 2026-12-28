"""3-D smoke solver (staggered grid, MacCormack advection, FFT pressure). Units: cells and video frames. One saved density/heat volume per frame.
usage: fluid.py plume|surge outdir frames [scale]"""
import numpy as np,numba as nb,scipy.fft as sf,sys,os,time
BU=float(os.environ.get('BU','.34'));EP=float(os.environ.get('EP','.16'));nb.set_num_threads(int(os.environ.get('NT','4')));J=nb.njit(parallel=True,fastmath=True,cache=True);j1=nb.njit(fastmath=True,inline='always')
@j1
def tri(a,x,y,z):
    X,Y,Z=a.shape;x=min(max(x,0.),X-1.001);y=min(max(y,0.),Y-1.001);z=min(max(z,0.),Z-1.001);i=int(x);j=int(y);k=int(z);x-=i;y-=j;z-=k
    return ((a[i,j,k]*(1-z)+a[i,j,k+1]*z)*(1-y)+(a[i,j+1,k]*(1-z)+a[i,j+1,k+1]*z)*y)*(1-x)+((a[i+1,j,k]*(1-z)+a[i+1,j,k+1]*z)*(1-y)+(a[i+1,j+1,k]*(1-z)+a[i+1,j+1,k+1]*z)*y)*x
@j1
def vel(u,v,w,x,y,z): return tri(u,x+.5,y,z),tri(v,x,y+.5,z),tri(w,x,y,z+.5)     # cell-centred coordinates; u lives on the low x face
@J
def adv(a,u,v,w,ox,oy,oz,s,o):
    X,Y,Z=a.shape
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                x=i-ox;y=j-oy;z=k-oz;p,q,r=vel(u,v,w,x,y,z);p,q,r=vel(u,v,w,x-.5*s*p,y-.5*s*q,z-.5*s*r);o[i,j,k]=tri(a,x-s*p+ox,y-s*q+oy,z-s*r+oz)
@J
def corr(a,f,b,u,v,w,ox,oy,oz,o):
    """MacCormack: add half the round-trip error, clamped to the values the sample came from"""
    X,Y,Z=a.shape
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                x=i-ox;y=j-oy;z=k-oz;p,q,r=vel(u,v,w,x,y,z);p,q,r=vel(u,v,w,x-.5*p,y-.5*q,z-.5*r);x=min(max(x-p+ox,0.),X-1.001);y=min(max(y-q+oy,0.),Y-1.001);z=min(max(z-r+oz,0.),Z-1.001);I=int(x);K=int(z);H=int(y);lo=1e9;hi=-1e9
                for c in range(8):
                    e=a[I+(c&1),H+((c>>1)&1),K+(c>>2)];lo=min(lo,e);hi=max(hi,e)
                o[i,j,k]=min(max(f[i,j,k]+.5*(a[i,j,k]-b[i,j,k]),lo),hi)
@J
def force(u,v,w,T,D,buoy,heavy,eps,amb):
    """buoyancy and vorticity confinement, on cells then to faces (approximate, good enough for looks)"""
    X,Y,Z=T.shape;W=np.zeros((X,Y,Z),np.float32)
    for i in nb.prange(1,X-1):
        for j in range(1,Y-1):
            for k in range(1,Z-1):
                a=.5*(w[i,j+1,k]-w[i,j-1,k]-v[i,j,k+1]+v[i,j,k-1]);b=.5*(u[i,j,k+1]-u[i,j,k-1]-w[i+1,j,k]+w[i-1,j,k]);c=.5*(v[i+1,j,k]-v[i-1,j,k]-u[i,j+1,k]+u[i,j-1,k]);W[i,j,k]=np.sqrt(a*a+b*b+c*c)
    U=u.copy();V=v.copy();Q=w.copy()
    for i in nb.prange(2,X-2):
        for j in range(2,Y-2):
            for k in range(2,Z-2):
                w[i,j,k]+=.5*(buoy*(T[i,j,k]+T[i,j,k-1])-heavy*(D[i,j,k]+D[i,j,k-1]))
                d=D[i,j,k]
                if d<.004: continue
                gx=.5*(W[i+1,j,k]-W[i-1,j,k]);gy=.5*(W[i,j+1,k]-W[i,j-1,k]);gz=.5*(W[i,j,k+1]-W[i,j,k-1]);l=1/(np.sqrt(gx*gx+gy*gy+gz*gz)+1e-4);gx*=l;gy*=l;gz*=l
                a=.5*(Q[i,j+1,k]-Q[i,j-1,k]-V[i,j,k+1]+V[i,j,k-1]);b=.5*(U[i,j,k+1]-U[i,j,k-1]-Q[i+1,j,k]+Q[i-1,j,k]);c=.5*(V[i+1,j,k]-V[i-1,j,k]-U[i,j+1,k]+U[i,j-1,k])
                u[i,j,k]+=eps*(gy*c-gz*b);v[i,j,k]+=eps*(gz*a-gx*c);w[i,j,k]+=eps*(gx*b-gy*a)
@J
def div_(u,v,w,S,o):
    X,Y,Z=u.shape
    for i in nb.prange(X):
        I=(i+1)%X
        for j in range(Y):
            H=(j+1)%Y
            for k in range(Z): o[i,j,k]=u[I,j,k]-u[i,j,k]+v[i,H,k]-v[i,j,k]+w[i,j,(k+1)%Z]-w[i,j,k]-S[i,j,k]
@J
def grad_(u,v,w,p,M):
    X,Y,Z=u.shape
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                u[i,j,k]=(u[i,j,k]-p[i,j,k]+p[i-1,j,k])*M[i,j,k]*M[i-1,j,k];v[i,j,k]=(v[i,j,k]-p[i,j,k]+p[i,j-1,k])*M[i,j,k]*M[i,j-1,k];w[i,j,k]=(w[i,j,k]-p[i,j,k]+p[i,j,k-1])*M[i,j,k]*M[i,j,k-1]
class Fluid:
    def __init__(s,n):
        s.n=n;z=lambda:np.zeros(n,np.float32);s.u,s.v,s.w,s.D,s.T,s.S=z(),z(),z(),z(),z(),z();s.M=np.ones(n,np.float32);s.t0,s.t1,s.t2=z(),z(),z()
        e=[2-2*np.cos(2*np.pi*np.arange(m)/m) for m in n];L=e[0][:,None,None]+e[1][None,:,None]+e[2][None,None,:n[2]//2+1];L[0,0,0]=1;s.iL=(-1/L).astype(np.float32);s.iL[0,0,0]=0
    def project(s,it=2):
        for _ in range(it):
            div_(s.u,s.v,s.w,s.S,s.t0);p=sf.rfftn(s.t0,workers=4);p*=s.iL;p=sf.irfftn(p,s=s.n,workers=4);grad_(s.u,s.v,s.w,p.astype(np.float32),s.M)
    def advect(s,sharp=True):
        U=(s.u,s.v,s.w);new=[]
        for a,o in((s.u,(.5,0,0)),(s.v,(0,.5,0)),(s.w,(0,0,.5)),(s.D,(0,0,0)),(s.T,(0,0,0))):
            r=np.empty(s.n,np.float32);adv(a,*U,*o,1.,s.t0);adv(s.t0,*U,*o,-1.,s.t1);corr(a,s.t0,s.t1,*U,*o,r);new.append(r)
        s.u,s.v,s.w,s.D,s.T=new
def noise(n,cell,seed):
    """smooth random field -1..1"""
    from scipy.ndimage import zoom
    d=[i for i in range(3) if n[i]>1];r=np.random.RandomState(seed).normal(size=tuple(int(np.ceil(n[i]/cell))+3 for i in d)).astype(np.float32);return (zoom(r,cell,order=2)[tuple(slice(0,n[i]) for i in d)]*.8).reshape(n)
def column(out,F,k=1.): plume(out,F,k,True)
def plume(out,F,k=1.,steady=False):
    n=tuple(int(round(a*k/16)*16) for a in(192,192,272));f=Fluid(n);X,Y,Z=[a.astype(np.float32) for a in np.ogrid[:n[0],:n[1],:n[2]]];c=n[0]/2;r=np.sqrt((X-c)**2+(Y-c)**2)
    base=20*k;cone=base-np.maximum(r-(19 if steady else 14)*k,0)*.62+2.*k*np.clip((r-4*k)/(5*k),0,1);f.M[:]=(Z>cone);bz=int(base)
    sp=np.clip(np.minimum(np.minimum(X,n[0]-1-X),np.minimum(Y,n[1]-1-Y))/(14*k),0,1)*np.clip((n[2]-1-Z)/(16*k),0,1);sp=(.90+.10*sp).astype(np.float32)
    for t in range(F):
        t1=time.time();a=n[:2];q=noise((*a,1),max(3,int(4*k)),900+t//5)[...,0]*(1-(t%5)/5)+noise((*a,1),max(3,int(4*k)),901+t//5)[...,0]*(t%5)/5;R=r[...,0]
        blast=np.exp(-t/9.);pulse=.80+.30*np.sin(t*.42)+.25*np.sin(t*.23+1);A=1.25+.25*pulse if steady else (1.5*blast+.75*pulse);src=np.clip(((15 if steady else 10+9*np.exp(-t/7.))*k-R)/(2.5*k),0,1)*(1+.45*q)
        zz=slice(bz-1,bz+int(5*k));m=src[...,None]>.05
        f.S[:]=0;f.S[...,zz]=(src*(.26+.05*pulse if steady else .55*blast+.07*pulse))[...,None]
        for g,val in((f.D,1.),(f.T,1.)): b=g[...,zz];b[:]=np.where(m,np.maximum(b,val*np.clip(src[...,None]*1.3,0,1)),b)
        w=f.w[...,zz];w[:]=np.where(m,w*.3+.7*(7.5*k*A*src)[...,None],w);an=noise((*a,1),int(7*k),77+t//7)[...,0][...,None]
        f.u[...,zz]+=1.1*k*m*an*A;f.v[...,zz]+=1.1*k*m*noise((*a,1),int(7*k),177+t//7)[...,0][...,None]*A
        force(f.u,f.v,f.w,f.T,f.D,BU*k,.012*k,EP,0);f.project();f.advect();f.T*=.990;f.D*=.9985
        for g in(f.u,f.v,f.w): np.clip(g,-11*k,11*k,out=g);g*=sp
        np.save(f'{out}/{t:04d}.npy',np.stack([(np.clip(f.D,0,1)*255).astype('u1'),(np.clip(f.T,0,1)*255).astype('u1')]))
        if t%10==0: print(t,'%.1fs'%(time.time()-t1),'vmax %.1f'%np.abs(f.w).max(),'mass %.0f'%f.D.sum(),flush=True)
def surge(out,F,k=1.):
    """ground-hugging avalanche of ash running along +y"""
    n=tuple(int(round(a*k/16)*16) for a in(192,256,112));f=Fluid(n);X,Y,Z=[a.astype(np.float32) for a in np.ogrid[:n[0],:n[1],:n[2]]]
    g=3*k+1.6*k*noise((n[0],n[1],1),int(18*k),5);f.M[:]=Z>g
    sp=np.clip((n[2]-1-Z)/(16*k),0,1)*np.clip((n[1]-1-Y)/(16*k),0,1);sp=(.88+.12*sp).astype(np.float32)
    for t in range(F):
        t1=time.time();q=lambda s,c:noise((n[0],1,n[2]),int(c*k),s+t//6)*(1-(t%6)/6)+noise((n[0],1,n[2]),int(c*k),s+1+t//6)*(t%6)/6
        H=(26+9*q(300,26)[:,:,:1])*k;src=np.clip((H-Z)/(6*k),0,1)*f.M[:,10:11];yy=slice(int(8*k),int(15*k));m=src>.05;sy=(1+.45*q(500,9))
        for h in(f.D,f.T): b=h[:,yy];b[:]=np.where(m,np.maximum(b,np.clip(src*sy,0,1)),b)
        V=f.v[:,yy];V[:]=np.where(m,(3.1*k*(1+.35*q(700,14))*(1.15-.45*Z/H)).astype(np.float32),V);W=f.w[:,yy];W[:]=np.where(m,.5*k*q(900,8),W)
        f.S[:]=0;f.S[:,yy]=.012*src
        force(f.u,f.v,f.w,f.T,f.D,.060*k,.034*k,.40,0);f.project();f.advect();f.T*=.985;f.D*=.999
        near=np.exp(-((Z-g)/(4*k))**2)*(f.D>.2);f.w+=(near*.22*k*noise((*n[:2],1),int(6*k),40+t//4)).astype(np.float32)       # rough ground kicks lobes up
        for h in(f.u,f.v,f.w): h*=sp
        np.save(f'{out}/{t:04d}.npy',np.stack([(np.clip(f.D,0,1)*255).astype('u1'),(np.clip(f.T,0,1)*255).astype('u1')]))
        if t%10==0: print(t,'%.1fs'%(time.time()-t1),'front %d'%np.where(f.D.max((0,2))>.3)[0].max(),flush=True)
if __name__=='__main__':
    os.makedirs(sys.argv[2],exist_ok=True);{'plume':plume,'column':column,'surge':surge}[sys.argv[1]](sys.argv[2],int(sys.argv[3]),float(sys.argv[4]) if len(sys.argv)>4 else 1.)
