"""Compositing: scene plate + physically placed rain / mist / splashes / spray + windscreen water (refraction) + cabin + lens + grade.
usage: comp.py f0 f1 step [outdir] [scale]   -> 8-bit PNG frames"""
import os,sys,math,numpy as np,cv2,exr,shots,vortex
from numba import njit,prange
from shots import _n
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HZ0=np.array([.150,.166,.160],np.float32);HZ=HZ0;HC={1:1.,2:.95,3:.85,4:.74,5:.62}; WIND={1:(-9.,1.5),2:(-13.,2.),3:(-15.,4.),4:(-20.,-4.),5:(-19.,-10.)}
IO=.92
def gust(s,t): return 1+.25*_n(t*.9,s+.77)+(.5*math.exp(-((t-.72)/.3)**2) if s==4 else 0)
# --------------------------------------------------------------- splats
@njit(fastmath=True,cache=True)
def streaks(A,x0,y0,x1,y1,w,a):
    H,W=A.shape
    for i in range(len(x0)):
        dx=x1[i]-x0[i];dy=y1[i]-y0[i];L=math.sqrt(dx*dx+dy*dy)+1e-6;n=int(L*1.0)+2;r=w[i];R=int(r*1.6)+1
        if n>1500: continue
        g=a[i]
        for k in range(n):
            f=(k+.5)/n;px=x0[i]+dx*f;py=y0[i]+dy*f
            if px<-4 or py<-4 or px>W+4 or py>H+4: continue
            e=g*min(1.,min(f,1-f)*6+.15)/max(1.,r*2.5)
            ix=int(px);iy=int(py)
            for yy in range(iy-R,iy+R+1):
                if yy<0 or yy>=H: continue
                for xx in range(ix-R,ix+R+1):
                    if xx<0 or xx>=W: continue
                    d2=((xx-px)**2+(yy-py)**2)/(r*r); 
                    if d2<4: A[yy,xx]+=e*math.exp(-d2*1.6)
def cam_at(f,s):
    a,b=shots.SHOTS[s]; ff=min(max(f,a),b-1e-3); M,p,foc,_=shots.camera(ff); p=p.copy()
    if ff!=f: p[1]+=(f-ff)/30*shots.car(ff)['speed']
    return M,p,foc
def proj(P,M,p,foc,W,H):
    q=(P-p)@M; z=-q[:,2]; k=foc/36*H; zz=np.maximum(z,.05); return W/2+k*q[:,0]/zz,H/2-k*q[:,1]/zz,z
def rain(f,s,W,H,layer):
    """drops live in a world-locked wrapped box that follows the camera; exposure 1/75 s"""
    N,near,far,wd={0:(5200,1.1,9.,1.),1:(15000,9.,30.,.8)}[layer]; N=int(N*{1:.85,2:.9,3:1.1,4:1.45,5:1.5}[s]); r=np.random.RandomState(100*s+layer); t=(f-shots.SHOTS[s][0])/30; wx,wy=WIND[s]; g=gust(s,t)
    B=np.array([far*1.5,far*1.25,far*1.5]); P0=r.rand(N,3)*B; v=np.stack([wx*(.85+.3*r.rand(N)),wy*(.85+.3*r.rand(N)),-7.5-2.*r.rand(N)],1)
    M,p,foc=cam_at(f,s); fw=-M[:,2]; c=p+fw*far*.55
    # integrate gust as displacement so motion stays continuous
    disp=t+.12*math.sin(t*2.1+s)
    P=P0+v*np.array([disp,disp,t])[None]; P=c-B/2+np.mod(P-(c-B/2),B)
    e=1/75; M2,p2,f2=cam_at(f+e*30,s); a=proj(P,M,p,foc,W,H); b=proj(P+v*np.array([g,g,1])*e,M2,p2,f2,W,H); ok=(a[2]>near)&(b[2]>near)&(a[2]<far*1.2)
    z=a[2][ok]; k=foc/36*H; dw=np.maximum(k*.0011*(.7+.9*r.rand(N)[ok])/z,.42); al=np.clip(k*.0011/z/.42,.16,1)*wd
    A=np.zeros((H,W),np.float32); streaks(A,a[0][ok].astype('f'),a[1][ok].astype('f'),b[0][ok].astype('f'),b[1][ok].astype('f'),dw.astype('f'),al.astype('f')); return A
@njit(parallel=True,fastmath=True,cache=True)
def mist(W,H,M,p,k,t,wx,wy,seed,amt,cx0,cx1,cd):
    """ground-hugging sheets of blown rain on world-anchored planes; cx0..cx1 = car silhouette columns, nothing beyond cd m is drawn there"""
    A=np.zeros((H,W),np.float32)
    for j in prange(H):
        for i in range(W):
            X=(i-W/2)/k;Y=(H/2-j)/k; dx=M[0,0]*X+M[0,1]*Y-M[0,2];dy=M[1,0]*X+M[1,1]*Y-M[1,2];dz=M[2,0]*X+M[2,1]*Y-M[2,2]; T=1.; n0=math.sqrt(dx*dx+dy*dy); el=dz/n0
            if el>.09: continue
            for q in range(3):
                hh=(.05,.45,1.0)[q]
                if p[2]<=hh: continue
                D=150.; d=(p[2]-hh)/max(-el,1e-4); near=1/(1+(d/70)**4); d=min(d,D)     # beyond ~70 m melt into a smooth veil
                side=min(1.,max(0.,max(cx0-i,i-cx1)/(.10*W))) if (cx1>0 and d>cd) else 1.
                if side<=0: continue
                x=p[0]+dx/n0*d;y=p[1]+dy/n0*d; zz=max(el,-.02)*9.
                n=vortex.fbm((x-wx*t*1.05)*.10+seed+q*9,(y-wy*t*1.05)*.055+q*3,t*.7+q+zz,4); m=vortex.fbm((x-wx*t*1.3)*.55+seed*2,(y-wy*t*1.3)*.16,t*1.5+q*5+zz*2,3)
                a=max(0.,n*.65+m*.35-.46)*4.2*min(1.,d/28)*(.6 if q else .75)*near+(1-near)*.16*(.6+.8*vortex.fbm(dx/n0*3+seed-t*.2,zz*1.5+q,t*.4,3))
                if el>-.01: a*=max(0.,1-(el+.01)/.10)**2
                T*=1-min(.75,a*amt*side)
            A[j,i]=1-T
    return A
def splashes(f,s,W,H):
    """rain hitting the road: world-anchored, 2-3 frame life"""
    A=np.zeros((H,W),np.float32);M,p,foc=cam_at(f,s);k=foc/36*H;P=[];AL=[]
    for age in range(3):
        r=np.random.RandomState(((int(f)-age)*7+s)%2**32);n=2600;y=p[1]+2.5+38*r.rand(n)**1.4;x=r.uniform(-3.6,3.6,n);h=.012+.05*r.rand(n)*(1,1.2,.5)[age];P.append(np.stack([x,y,h],1));AL.append((.75,.5,.22)[age]*(.4+.6*r.rand(n)))
    P=np.concatenate(P);AL=np.concatenate(AL);Q=P.copy();Q[:,2]=.03;a=proj(P,M,p,foc,W,H);b=proj(Q,M,p,foc,W,H);ok=a[2]>1.5; z=a[2][ok]
    streaks(A,a[0][ok].astype('f'),a[1][ok].astype('f'),b[0][ok].astype('f'),b[1][ok].astype('f'),np.maximum(k*.010/z,.5).astype('f'),(AL[ok]*np.clip(13/z,.15,1)*.55).astype('f'));return A
PUFF=[]
def puffs():
    if PUFF: return
    for i in range(10):
        n=128;a=np.zeros((n,n),np.float32);Y,X=np.mgrid[0:n,0:n]/n*2-1.
        for y in range(n):
            for x in range(n): a[y,x]=vortex.fbm(x/26.+i*13,y/26.,i*3.3,5)
        r=np.hypot(X,Y);PUFF.append((np.clip(1-r,0,1)**1.1*np.clip((a-.34)*3.2,0,1.2)).astype('f'))
def spray(f,s,W,H):
    """tyre spray + rolling mist behind the car (shot 3)"""
    puffs();A=np.zeros((H,W),np.float32);M,p,foc=cam_at(f,s);k=foc/36*H;a=shots.SHOTS[s][0];t=(f-a)/30;wx,wy=WIND[s]
    for wi,(ox,oy) in enumerate(((-.79,-1.34),(.79,-1.34),(-.79,1.34),(.79,1.34))):
        for i in range(int((t-.75)*46),int(t*46)+1):
            tb=i/46.;ag=t-tb
            if ag<0 or ag>.75: continue
            r=np.random.RandomState(i*4+wi+5000); fb=a+tb*30; c=shots.car(max(fb,a)); y=c['y']+(min(0,fb-a))/30*22
            v=np.array([r.normal(0,.7)+wx*.30*min(1,ag*3),13.5*math.exp(-ag*1.5)*r.uniform(.6,1),r.uniform(.5,2.5)]); P=np.array([c['x']+ox+r.normal(0,.05),y+oy-.32,.10])+v*ag-np.array([0,0,2.4*ag*ag]);P[2]=max(P[2],.05)
            q=proj(P[None],M,p,foc,W,H)
            if q[2][0]<1.2: continue
            R=(.13+1.35*ag**.8)*k/q[2][0]; al=(.50 if wi<2 else .30)*math.exp(-ag*3.4)*min(1,ag*22)*min(1,(q[2][0]-1.2)/2.5)
            R=int(min(R,520)); 
            if R<2: continue
            sp=cv2.resize(np.rot90(PUFF[i%10],i%4),(2*R,2*R)); x0=int(q[0][0])-R;y0=int(q[1][0])-R; xa,ya=max(x0,0),max(y0,0);xb,yb=min(x0+2*R,W),min(y0+2*R,H)
            if xb<=xa or yb<=ya: continue
            sub=sp[ya-y0:yb-y0,xa-x0:xb-x0]*al; A[ya:yb,xa:xb]=1-(1-A[ya:yb,xa:xb])*(1-np.clip(sub,0,.9))
    return A
# --------------------------------------------------------------- windscreen water
def glass_point(s,u,v):
    """glass coords -> car space.  windscreen (x, up-glass) or right side window (y, z)"""
    if s!=2: return shots.ws_point(u,v)
    return np.stack([.822-.23*np.clip((v-1.03)/.47,0,1.2),u,v],-1)
def int_pose(s):
    k=shots.CAMS[s];R=shots.rot(-k['az'],k['el'],0);p=np.array(k['p'],float)
    if s==5: p=p+np.array([0,.07,-.02])
    M=np.eye(3);M[:,0]=R[:,0];M[:,1]=R[:,2];M[:,2]=-R[:,1];return M,p,k['f']*IO
class Water:
    """drop life-cycle on the glass: impact, creep in the airflow, coalescing trails, wiped by the blades. deterministic pre-roll."""
    def __init__(w,s):
        w.s=s;w.r=np.random.RandomState(70+s);w.D=np.zeros((0,6));w.f=shots.SHOTS[s][0]-(34 if s!=2 else 75)   # u,v,r,vu,vv,age
        w.film=np.zeros((192,192),np.float32)
        while w.f<shots.SHOTS[s][0]: w.step()
    def step(w):
        s,r=w.s,w.r;dt=1/30;t=(w.f-shots.SHOTS[s][0])/30; g=gust(s,max(t,0)); n=r.poisson({1:60,2:24,4:105,5:80}[s]*(g if s==4 else 1))
        if s!=2: u=r.uniform(-.80,.62,n);v=r.uniform(-.0,1.0,n)
        else: u=r.uniform(-.70,.80,n);v=r.uniform(1.0,1.55,n)
        rad=np.clip(r.lognormal(math.log({1:.00155,2:.00165,4:.0019,5:.0019}[s]),.50,n),.0006,.0062);D=np.stack([u,v,rad,np.zeros(n),np.zeros(n),np.zeros(n)],1);w.D=np.concatenate([w.D,D]);D=w.D
        big=np.clip((D[:,2]-.0021)/.002,0,1.5)
        if s!=2: D[:,3]=big*(-.10*g+.05*r.randn(len(D)));D[:,4]=big*({1:.17,4:.22,5:.10}[s]+.10*r.randn(len(D)))
        else: D[:,3]=big*(-.55+.12*r.randn(len(D)));D[:,4]=big*(-.20+.10*r.randn(len(D)))
        # stick-slip
        go=r.rand(len(D))<.62; D[:,0]+=D[:,3]*dt*go;D[:,1]+=D[:,4]*dt*go;D[:,5]+=dt
        mv=np.where((big>.3)&go)[0]
        if len(mv):    # trail beads
            k=mv[r.rand(len(mv))<.55];T=D[k].copy();T[:,2]*=r.uniform(.22,.42,len(k));T[:,0]-=D[k,3]*dt;T[:,1]-=D[k,4]*dt;T[:,3:]=0;T[:,5]=.2;D[k,2]*=.988;D=np.concatenate([D,T])
        if s!=2:
            a0,a1=shots.wiper_angle(s,t-dt),shots.wiper_angle(s,t);lo,hi=min(a0,a1)-.03,max(a0,a1)+.03;kill=np.zeros(len(D),bool)
            for px,pq,L in shots.WIPERS: th=np.arctan2(D[:,1]-pq,D[:,0]-px);rr=np.hypot(D[:,1]-pq,D[:,0]-px);kill|=(rr<L)&(rr>.09)&(th>lo)&(th<hi)
            D=D[~kill]
        if len(D)>5200: D=D[-5200:]
        w.D=D;w.f+=1
@njit(fastmath=True,cache=True)
def drop_maps(W,H,x,y,rx,ry,sd):
    """returns refraction offsets (unit normals) + coverage + rim shading"""
    NX=np.zeros((H,W),np.float32);NY=np.zeros((H,W),np.float32);C=np.zeros((H,W),np.float32);E=np.zeros((H,W),np.float32)
    for i in range(len(x)):
        R=max(rx[i],ry[i])*1.35+1.5
        x0=max(0,int(x[i]-R));x1=min(W-1,int(x[i]+R)+1);y0=max(0,int(y[i]-R));y1=min(H-1,int(y[i]+R)+1);p1=sd[i]*6.28;p2=sd[i]*17.
        for yy in range(y0,y1+1):
            for xx in range(x0,x1+1):
                a=(xx-x[i])/rx[i];b=(yy-y[i])/ry[i];q=math.sqrt(a*a+b*b)
                if q>1.45: continue
                th=math.atan2(b,a); q/=1+.10*math.sin(2*th+p1)+.07*math.sin(3*th+p2)
                aa=1.2/max(1.2,min(rx[i],ry[i])); c=min(1.,max(0.,(1+aa*.5-q)/aa))
                if c<=0: continue
                m=min(q,1.)**1.6; ux=a/(q+1e-4)*m;uy=b/(q+1e-4)*m
                NX[yy,xx]=NX[yy,xx]*(1-c)+ux*c;NY[yy,xx]=NY[yy,xx]*(1-c)+uy*c;C[yy,xx]=max(C[yy,xx],c)
                E[yy,xx]=E[yy,xx]*(1-c)+c*(max(0.,q-.55)/.45)**2*(.75-.45*b)
    return NX,NY,C,E
@njit(parallel=True,fastmath=True,cache=True)
def film(W,H,t,seed,k):
    X=np.zeros((H,W),np.float32);Y=np.zeros((H,W),np.float32)
    for j in prange(H):
        for i in range(W):
            u=i/W*9.;v=j/W*9.; a=vortex.fbm(u*1.1+seed+t*1.2,v*.55+t*3.0,t*.8,3)-.5; b=vortex.fbm(u*3.2+seed+7+t*2.,v*1.0+t*5.5,t*1.4,3)-.5
            X[j,i]=(a*1.0+b*.7)*k;Y[j,i]=(a*.6-b*.4)*k
    return X,Y
def cabin_h(f,s,W,H):
    """homography: cabin plate (overscan pose) -> output frame, plus tiny translation parallax at ~0.75 m"""
    M,p,foc,(Rl,pl)=shots.camera(f);Mc=np.eye(3);Mc[:,0]=Rl[:,0];Mc[:,1]=Rl[:,2];Mc[:,2]=-Rl[:,1];Mi,pi,fi=int_pose(s)
    c=np.array([[-.2,-.15,-1],[.2,-.15,-1],[.2,.25,-1],[-.2,.25,-1.]])*.8;P=pi+c@Mi.T;a=proj(P,Mi,pi,fi,W,H);b=proj(P,Mc,pl,foc,W,H)
    return cv2.getPerspectiveTransform(np.float32(np.stack(a[:2],1)),np.float32(np.stack(b[:2],1)))
def lin(im,w,W,H): return cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
_c={}
def cached(k,fn):
    if k not in _c: _c[k]=fn()
    return _c[k]
def frame(f,water,W,H):
    global HZ
    s=shots.shot_of(f);HZ=HZ0*HC[s];t=(f-shots.SHOTS[s][0])/30;sc=H/1920
    im=np.maximum(exr.read(f'{ROOT}/'+os.environ.get('SCENE','renders/scene')+f'/{f:04d}.exr')[...,:3],0);im=lin(im,0,W,H);im=np.maximum(im+(im-cv2.GaussianBlur(im,(0,0),1.6*sc))*.55,0)
    M,p,foc=cam_at(f,s);k=foc/36*H
    sp=splashes(f,s,W,H) if s!=2 else 0; im=im+np.asarray(sp)[...,None]*HZ*.75 if s!=2 else im
    cw=(-9,-9,0.)
    if s==3:
        c=shots.car(f);q=np.array([[c['x']+a,c['y']+b,h] for a in(-1.0,1.0) for b in(-2.25,2.3) for h in(.3,1.5)]);x,_,_z=proj(q,M,p,foc,W//4,H//4);cw=(int(x.min())-1,int(x.max())+1,c['y']-2.3-p[1])
    A=mist(W//4,H//4,M,p,k/4,t+s*3,*WIND[s],float(s),{1:.45,2:.55,3:.55,4:.85,5:.85}[s],*cw);A=cv2.resize(A,(W,H),interpolation=cv2.INTER_CUBIC)[...,None];im=im*(1-A)+HZ*1.05*A
    if s==3: S=cv2.GaussianBlur(spray(f,s,W,H),(0,0),1.5*sc)[...,None];im=im*(1-S)+HZ*1.0*S
    for l,g in((1,.55),(0,.60)):
        R=rain(f,s,W,H,l)
        if l==0: R=cv2.GaussianBlur(R,(0,0),1.1*sc)
        R=1-np.exp(-R*g*{1:.75,2:.8,3:.85,4:1.,5:1.}[s]);im=im*(1-R[...,None])+HZ*1.38*R[...,None]
    if s!=3:
        HM=cabin_h(f,s,W,H);D=water.D;P=glass_point(s,D[:,0],D[:,1]);Mi,pi,fi=int_pose(s)
        def pr(Q): x,y,z=proj(Q,Mi,pi,fi,W,H);q=np.stack([x,y,np.ones_like(x)],1)@HM.T;return q[:,0]/q[:,2],q[:,1]/q[:,2],z
        x,y,z=pr(P);e=1e-3;du=glass_point(s,D[:,0]+e,D[:,1]);dv=glass_point(s,D[:,0],D[:,1]+e);xu,yu,_=pr(du);xv,yv,_=pr(dv);px=np.hypot(xu-x,yu-y)/e;py=np.hypot(xv-x,yv-y)/e
        rad=D[:,2]*(1+.7*np.exp(-D[:,5]*22));rx=np.maximum(rad*px,.7);ry=np.maximum(rad*py*(1+.35*np.clip(np.abs(D[:,4])*4,0,1)),.7);ok=(x>-60)&(x<W+60)&(y>-60)&(y<H+60)&(z>.1);o=np.argsort(D[ok,2])
        NX,NY,C,E=drop_maps(W,H,*[q[ok][o].astype('f') for q in(x,y,rx,ry)],np.mod(D[ok][o,2]*1e5+D[ok][o,0]*50,1).astype('f'))
        # film of running water, thicker the longer since the blade passed
        amt={1:3.5,2:5.5,4:15.,5:9.}[s]*sc; FX,FY=film(W//4,H//4,t+s,float(s*7),1.);FX=cv2.resize(FX,(W,H));FY=cv2.resize(FY,(W,H))
        if s!=2:
            gx,gy=np.meshgrid(np.linspace(-.85,.70,120),np.linspace(-.05,1.15,120));age=np.full(gx.shape,1.);T,ph=shots.WCYC[s]
            for tb in np.arange(0,1.0,1/60):
                th=shots.wiper_angle(s,t-tb)
                for wx,wq,L in shots.WIPERS: a=np.arctan2(gy-wq,gx-wx);rr=np.hypot(gy-wq,gx-wx);h=(np.abs(a-th)<.09)&(rr<L);age[h]=np.minimum(age[h],tb)
            Q=glass_point(s,gx.ravel(),gy.ravel());qx,qy,_=pr(Q);src=np.float32([[0,0],[119,0],[119,119],[0,119]]);idx=[0,119,120*120-1,119*120];HH=cv2.getPerspectiveTransform(src,np.float32([[qx[i],qy[i]] for i in idx]));am=cv2.warpPerspective(cv2.GaussianBlur(age.astype('f'),(0,0),1.2),HH,(W,H),borderValue=1.);amt=amt*np.clip(.22+am*{1:1.0,4:2.3,5:1.5}[s],0,1.5)
        C=cv2.GaussianBlur(C,(0,0),1.0*sc);X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'));fx=FX*amt;fy=FY*amt
        base=cv2.remap(im.astype('f'),X+fx,Y+fy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        sm=cv2.GaussianBlur(cv2.resize(im.astype('f'),(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),2.2);K=190*sc   # wide-angle inverted image inside each drop
        rf=cv2.remap(sm,(X-NX*K)/4,(Y-NY*K*1.25)/4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); rf=rf*(1.06-.62*np.clip(E,0,1.2))[...,None]
        rf=cv2.GaussianBlur(rf,(0,0),.9*sc);im=base*(1-C[...,None]*.93)+rf*C[...,None]*.93
        # faint cabin haze / reflection of the dash on the glass
        im=im*.965+HZ*.022
        wp=f'{ROOT}/renders/wipers/{f:04d}.png'
        if s!=2:
            w=cv2.imread(wp,-1).astype('f')/65535;w=cv2.GaussianBlur(cv2.warpPerspective(cv2.resize(w,(W,H),interpolation=cv2.INTER_LINEAR),HM,(W,H),flags=cv2.INTER_LINEAR),(0,0),1.6*sc);im=im*(1-w[...,3:])+w[...,2::-1]*.10*w[...,3:]+.012*w[...,3:]
        I=cached(('i',s),lambda:cv2.resize(exr.read(f'{ROOT}/renders/interior/shot{s}.exr'),(W,H),interpolation=cv2.INTER_AREA));I=cv2.warpPerspective(I,HM,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        ia=np.clip(I[...,3:],0,1);fl={1:1.45,2:1.5,4:1.6,5:1.6}[s]*(1+.03*_n(t*1.3,s));im=im*(1-ia)+np.maximum(I[...,:3],0)*fl
    else:   # a few drops on the documentary camera's own front element
        r=np.random.RandomState(12);n=26;x=r.rand(n)*W;y=r.rand(n)*H;R=r.lognormal(math.log(9),.55,n)*sc;born=r.uniform(-1.5,2.0,n);k_=born<t;y=y+np.clip(t-born,0,9)*r.uniform(0,16,n)*sc
        NX,NY,C,E=drop_maps(W,H,*[q[k_].astype('f') for q in(x,y,R,R*1.12,r.rand(n))]);C=cv2.GaussianBlur(C,(0,0),4.5*sc);NX=cv2.GaussianBlur(NX,(0,0),4*sc);NY=cv2.GaussianBlur(NY,(0,0),4*sc);X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'));rf=cv2.remap(im.astype('f'),X-NX*70*sc,Y-NY*70*sc,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT);im=im*(1-C[...,None]*.6)+cv2.GaussianBlur(rf,(0,0),5*sc)*C[...,None]*.6
    return grade(im.astype(np.float32),f,s,t,W,H)
def grade(im,f,s,t,W,H):
    sc=H/1920
    gl=cv2.resize(cv2.GaussianBlur(cv2.resize(im,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),7),(W,H));im=im*.93+gl*.07          # veiling glare
    hot=np.maximum(im-.35,0);im=im+cv2.GaussianBlur(hot,(0,0),12*sc)*.35
    Y,X=np.mgrid[0:H,0:W].astype('f');r2=((X/W-.5)**2*.55+(Y/H-.5)**2)*2;im=im*(1-.30*np.clip(r2,0,1.2))[...,None]
    ev={1:2.75,2:2.7,3:2.65,4:2.65,5:2.85}[s]*(1+.02*_n(t*.6,s+4)); 
    if s==4: ev*=1-.07*math.exp(-((t-.75)/.25)**2)
    x=im*ev; l=x@np.array([.2126,.7152,.0722],np.float32);x=l[...,None]+(x-l[...,None])*.92;x=np.maximum(x,0)
    x=x*(1+x/3.2)/(1+x*.85);x=np.clip(x,0,1)**(1/2.2);x=np.clip(x-.045,0,1)/.955;x=x+(x-.44)*.36*(1-np.abs(2*x-1)**2);x=x*np.array([1.0,.990,.990],np.float32)+np.array([.006,.008,.008],np.float32)
    g=np.random.RandomState(f).randn(H,W,1).astype('f');g=cv2.GaussianBlur(g,(0,0),.75*max(sc,.6))[...,None]*1.6;c=np.random.RandomState(f+999).randn(H//2,W//2,3).astype('f');c=cv2.resize(c,(W,H));yy=x.mean(-1,keepdims=True);x=x+(g*.0125+c*.005)*(1.15-.6*yy)
    return (np.clip(x,0,1)*255+.5).astype(np.uint8)[...,::-1]
if __name__=='__main__':
    f0,f1,st=map(int,sys.argv[1:4]);out=sys.argv[4] if len(sys.argv)>4 else ROOT+'/renders/final';q=float(sys.argv[5]) if len(sys.argv)>5 else 1.;os.makedirs(out,exist_ok=True);cv2.setNumThreads(2);W,H=int(1080*q),int(1920*q);cur=None
    for f in range(f0,f1):
        s=shots.shot_of(f)
        if s!=cur: water=Water(s) if s!=3 else None;cur=s;_c.clear()
        while water and water.f<=f: water.step()
        if (f-f0)%st: continue
        cv2.imwrite(f'{out}/{f:04d}.png',frame(f,water,W,H),[cv2.IMWRITE_PNG_COMPRESSION,2]);print('COMP',f,flush=True)
