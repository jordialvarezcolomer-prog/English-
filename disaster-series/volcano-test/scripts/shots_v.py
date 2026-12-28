"""what happens in the air in every shot"""
import numpy as np,cv2,os
SHOT={}
def shot(k): return lambda f:SHOT.setdefault(k,f)
SKY=dict(sun=(1.75,1.52,1.22),sky=(.34,.44,.60),gnd=(.12,.11,.09));ASH=(.262,.245,.232);LAVA=np.array([[9.,2.1,.22]],np.float32)
FRONT=np.array([-.62,-.55,.56]);FRONT/=np.linalg.norm(FRONT)      # the avalanche faces the lens, so its light comes from over our left shoulder: midday look instead of a black wall
ss=lambda a,b,t:float(np.clip((t-a)/(b-a),0,1)**2*(3-2*np.clip((t-a)/(b-a),0,1)))
def column(m,x,t,h,yaw,sig=.03,glow=9.,rate=.8,hz=45000.,**k):
    """the steady column over the summit; h = metres per cell"""
    D,T=m.sim('column',t);n=D.shape;V=m.Vol(D,T,h,(n[0]/2,n[1]/2,22),m.SUM+np.array([0,0,-8.]),yaw,m.SUN);m.over(x,V,sig,**{**dict(alb=(.150,.138,.130),det=1.1,glow=glow,g=.3,hz=hz,scroll=(0,0,-rate*t),lo=.14),**SKY,**k});return V
_f={}
def front(m,t):
    """row of the avalanche's leading edge, straightened over time"""
    if not _f:
        n=len([f for f in os.listdir(m.R0+'/cache/'+m.SK) if f.endswith('.npy')]);I=np.arange(5,n,6);F=[]
        I=I[I<62];
        for i in I:D=m.sim(m.SK,int(i))[0];c=D.shape[0]//2;F.append(np.percentile([np.where((D[a]>90).any(1))[0].max() for a in range(c-30,c+30,4)],60))
        _f['c']=np.polyfit(I,F,2)
    return float(np.polyval(_f['c'],t))
def surge(m,x,t,y,z,h=.95,xo=0.,sig=.35,mirror=False,**k):
    """the avalanche with its leading edge at world y, rolling toward -y"""
    D,T=m.sim(m.SK,t);n=D.shape;q=1. if m.SK=='surge' else 1.94;V=m.Vol(D,T,h*q,(n[0]/2,front(m,t),4),(xo,y,z),np.pi,FRONT,mirror=mirror);m.over(x,V,sig,**{**dict(shade=.42,alb=ASH,det=1.15,glow=0.,g=.3,hz=9000.,scroll=(0,1.6*t,0)),**SKY,**k});return V
def shock(x,c,r,w,k):
    """condensation shell of the blast wave, seen edge-on"""
    M,p,f=x['cams'][1];v=np.asarray(c)-p;d=x['d'];a=d@v;b=np.linalg.norm(v-a[...,None]*d,axis=-1);s=np.where(b<r,np.sqrt(np.maximum(r*r-b*b,0)),0);e=np.exp(-((b-r)/w)**2)*(b<r)+np.exp(-((b-r)/(w*.35))**2)*(b>=r);e*=k*(x['D']>a-s);x['C']=x['C']*(1-e[...,None])+e[...,None]*np.array([.95,1.,1.06],np.float32)
def stones(m,x,seed,n,o,v,spread,g,life,t,rate,size,heat=1.,up=1.,dt=1/70):
    A,B,a,R=m.ballistic(seed,n,np.asarray(o,float),v,spread,g,life,t,dt,rate,up,size);M,p,f=x['cams'][1];k=np.exp(-a/life*1.6)*heat;c=LAVA*k[:,None]+np.array([.03,.027,.025]);x['C']=np.ascontiguousarray(x['C'],np.float32);al=np.zeros(x['C'].shape[:2]+(1,),np.float32);m.streaks(x['C'],al,M,p,f,A,B,R,c.astype(np.float32),.95,np.minimum(x['D'],x.get('VD',x['D'])),x['W'],x['H'])
def trail(m,x,path,t,t0,t1,n=80,r=.5,rock=.35,hot=1.):
    """a bomb with the smoke it leaves behind"""
    M,p,f=x['cams'][1];te=min(t,t1);u=t0+(te-t0)*np.linspace(0,1,n+1)**.8
    if te<=t0: return
    Q=np.array([path(a) for a in u]);age=t-u[1:];al=np.zeros(x['C'].shape[:2]+(1,),np.float32);x['C']=np.ascontiguousarray(x['C'],np.float32);k=np.clip(1-age/1.5,0,1)**.7;rr=r*(.7+2.6*age);w=np.random.RandomState(int(t0*1000)%9999).normal(size=(n,3))*rr[:,None]*.35
    for i in range(n): m.streaks(x['C'],al,M,p,f,Q[1+i:2+i]+w[i],Q[i:i+1]+w[i],rr[i:i+1],np.array([[.105,.092,.085]],np.float32)*(1+.45*(i%3-1)*.5)+LAVA*.10*np.exp(-age[i]*16),.50*k[i],np.minimum(x['D'],x.get('VD',x['D'])),x['W'],x['H'])
    if t<t1: m.streaks(x['C'],al,M,p,f,Q[-1:],np.array([path(max(te-1/70,t0))]),np.array([rock]),LAVA*.42*hot,.97,x['D'],x['W'],x['H']);m.streaks(x['C'],al,M,p,f,Q[-1:]+rock*np.array([.25,0,.45]),Q[-1:]+rock*np.array([-.35,0,.75]),np.array([rock*.62]),np.array([[.06,.045,.04]],np.float32),.8,x['D'],x['W'],x['H'])
def fog(m,x,t,L,col=(.34,.29,.245)):
    """ash reaching the lens: hides far things first; drifting clots keep it alive"""
    W,H=x['W'],x['H'];r=np.random.RandomState(7);n=sum(a*cv2.resize(r.normal(size=(b*4,b*3)).astype(np.float32),(W*2,H*2),interpolation=cv2.INTER_CUBIC)[int(H*.5+H*.45*np.sin(t*q)):][:H,int(W*.5+W*.45*np.cos(t*q*1.3)):][:,:W] for a,b,q in((.5,2,1.3),(.3,5,2.1),(.16,12,3.)));k=np.clip(1+.55*n,.15,2.2)
    D=np.minimum(x.get('VD',x['D']),400.);a=(1-np.exp(-D/L*k)).astype(np.float32)
    A=cv2.medianBlur(cv2.medianBlur(a,5),5);e=np.abs(a-A);w=np.clip(cv2.GaussianBlur(cv2.dilate((np.maximum(e,cv2.morphologyEx(A,cv2.MORPH_GRADIENT,np.ones((3,3))))>.06).astype(np.float32),np.ones((5,5))),(0,0),2.),0,1);a=(a*(1-w)+cv2.GaussianBlur(A,(0,0),2.2)*w)[...,None];x['A']=1-(1-x.get('A',0))*(1-a[...,0]);x['C']=x['C']*(1-a)+a*np.array(col,np.float32)*np.clip(1+.30*n,.4,1.7)[...,None]
@shot(1)
def s1(m,i,x):
    t0=5;m.air(x,42000.);t=(i-t0)/30
    if i>=t0:
        M,p,f=x['cams'][1];F=np.diag([1.,1.,-1.]);wl=53.05;P=p+x['d']*np.minimum(x['D'],1e5)[...,None];wm=((P[...,2]<54.)&~x['sky']&(x['D']>7)).astype(np.float32);D,T=m.sim('column',(i-t0)*2.1+2);n=D.shape;V=m.Vol(D,T,36.,(n[0]/2,n[1]/2,22),m.SUM+np.array([0,0,-10.]),2.4,m.SUN)
        r=V.render(F@M,np.array([p[0],p[1],2*wl-p[2]]),f,x['W'],x['H'],np.full_like(x['D'],1e9),.03,alb=(.17,.156,.146),det=1.,glow=9.,lo=.14,**SKY);r=cv2.GaussianBlur(r,(0,0),2.2*x['H']/1152*2,sigmaY=16*x['H']/1152);w=(cv2.GaussianBlur(wm,(0,0),.8)*.42)[...,None];x['C']=x['C']*(1-w*r[...,3:4])+w*r[...,:3]
        m.over(x,V,.03,alb=(.17,.156,.146),det=1.1,glow=16.,g=.3,lo=.14,scroll=(0,0,-1.7*(i-t0)),hz=52000.,**SKY)
        if t>.0: shock(x,m.SUM,500+2600*t,260+500*t,.34*np.exp(-t*1.7))
        stones(m,x,3,260,m.SUM,620.,.5,380.,1.6,t,.15,(7,30),1.2)
    return m.grade(x['C']*(1+.10*np.exp(-((t-.03)/.05)**2)),1.08,seed=i)
@shot(2)
def s2(m,i,x):
    m.air(x,60000.,2500.);t=i/30;column(m,x,40+i*1.3,13.,1.1,.05,glow=16.,rate=1.2,hz=60000.);shock(x,m.SUM,900+2300*t,150,.20*np.exp(-t*2.2));stones(m,x,5,1500,m.SUM+np.array([0,0,-20]),330.,.42,190.,2.6,t+1.2,3.,(1.2,9.),1.2);return m.grade(x['C'],1.02,seed=i)
@shot(3)
def s3(m,i,x):
    O=x['O'];m.air(x,30000.);column(m,x,72+i*.8,21.,2.2);yc=float(x['cams'][1][1][1]);surge(m,x,36+i*.9,yc+58-30*i/38,O[2]);return m.grade(x['C'],1.2,seed=i)
@shot(4)
def s4(m,i,x):
    O=x['O'];t=i/30;y=float(x['cams'][1][1][1])+.75*t-.2;m.air(x,30000.);column(m,x,80+i*.8,21.,3.4)
    for (a,b,z,h,s0,al,g,sg) in((-1.6,9.4-1.*t,.9,.050,52,.05,16.,2.2),(2.6,13.-2*t,1.0,.075,60,.10,7.,1.2),(-5.0,16.-2*t,1.,.11,44,.08,9.,1.)):
        D,T=m.sim('plume',s0+i*1.25);n=D.shape;V=m.Vol(D,T,h,(n[0]/2,n[1]/2,27),(O[0]+a,y+b,O[2]+z),s0,m.SUN);m.over(x,V,sg,shade=.55,alb=(al,al*.93,al*.88),det=1.1,glow=g,g=.3,scroll=(0,0,-1.2*i),**SKY)
    for k in range(5): stones(m,x,20+k,150,(O[0]+(-4,-2,0,2.2,4.5)[k],y+8.6-2.3*t,O[2]+.5),5.2,.8,9.8,1.1,t+.9,2.2,(.006,.022),1.6)
    return m.grade(x['C'],1.14,seed=i)
@shot(5)
def s5(m,i,x):
    O=x['O'];t=i/30;m.air(x,30000.);column(m,x,76+i*.8,21.,4.4);yc=O[1]+x['y0'] if 'y0' in x else float(x['cams'][1][1][1])-3.+1.6*t;surge(m,x,34+i*.95,yc+47-34*t-6*t*t,O[2],mirror=True,xo=20.)
    if t>.5: fog(m,x,t,15+500*(1-ss(.5,1.45,t))**3)
    return m.grade(x['C'],1.2,seed=i)
@shot(6)
def s6(m,i,x):
    O=x['O'];t=i/30;m.air(x,30000.);column(m,x,66+i*1.,18.,5.2);y=float(x['cams'][1][1][1])-(-2+19*t-.27);y0=y
    for k,(a,b,t1,h) in enumerate(((-3.4,64.,.22,.17),(1.0,47.,.55,.15),(-1.6,33.5,.98,.12),(6.5,58.,.8,.16))):
        X=np.array([O[0]+a,y0+b,O[2]+.05]);v=np.array([(-8.,6.,-9.,10.)[k],-46.,-62.]);trail(m,x,lambda s,X=X,v=v,t1=t1:X+v*(s-t1)+np.array([0,0,-9.])*(s-t1)**2,t,t1-1.1,t1,r=.36,rock=.36)
        if t>t1:
            D,T=m.sim('plume',2+(t-t1)*30*1.7);n=D.shape;V=m.Vol(D,T,h,(n[0]/2,n[1]/2,26),X,k*1.7,m.SUN);m.over(x,V,3.,alb=(.17,.15,.13),det=1.1,glow=14.*np.exp(-(t-t1)*5),g=.3,scroll=(0,0,-2.*(t-t1)*30),**SKY);stones(m,x,40+k,170,X,19.,.75,14.,1.4,t-t1,.03,(.03,.17),.8)
    return m.grade(x['C'],1.2,seed=i)
@shot(7)
def s7(m,i,x):
    O=x['O'];t=i/30;h=None;N=cv2.medianBlur(((x['D']<1.35)*255).astype(np.uint8),7)
    if N.any():         # our own arms are a layer of their own: the world behind them is completed, then they go back on top
        q=x['H']/1920;S=np.clip(cv2.GaussianBlur((N>0).astype(np.float32),(0,0),5*q)*1.7-.7,0,1)[...,None];h=x['C'].copy();d=x['D'];B=cv2.dilate(N,np.ones((3,3)),iterations=max(int(16*q),3))>0;w=(~B).astype(np.float32);sg=45*q;w1=cv2.GaussianBlur(w,(0,0),sg)+1e-4;f=(cv2.GaussianBlur(x['C']*w[...,None],(0,0),sg)/w1[...,None]).astype(np.float32);x['C']=np.where(B[...,None],f,x['C']);x['C0']=x['C'];rows=np.array([np.median(d[j][~B[j]]) if (~B[j]).any() else 3. for j in range(len(d))],np.float32);x['D']=np.where(B,rows[:,None],d).astype(np.float32);x['sky']=np.where(B,rows[:,None]>1e8,x['sky'])
    m.air(x,30000.);column(m,x,78+i*.55,21.,.6);yc=float(x['cams'][1][1][1]);surge(m,x,30+i*1.1,yc+66-37*t-4.5*t*t,O[2],mirror=False,xo=-9.)
    if t>.95: fog(m,x,t,1.1+320*(1-ss(.95,1.80,t))**4)
    if h is not None: a=.62*ss(1.25,1.80,t);sh=1-.35*ss(.6,1.3,t);K=np.where(B,1-x['A'],0)[...,None]**1.5;K=K*(1-a);x['C']=((x['C']*(1-S)+S*(h*sh*(1-a)+a*np.array([.33,.285,.24],np.float32)))*(1-K)+K*h*(S*sh+(1-S)*x['sh'])).astype(np.float32)
    x['C']=x['C']*(1-.93*ss(1.62,1.89,t));return m.grade(x['C'],1.2,seed=i)
