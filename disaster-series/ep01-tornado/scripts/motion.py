"""Body motion: real motion capture as the base, fear / wind / stumble layers on top, spring-smoothed gestures, live faces, and limb physics for people in the air.
Everything is baked to one key per frame. Body axes: x forward, y left, z up, degrees."""
import os,math,numpy as np
from mathutils import Euler,Quaternion,Matrix
import shots
AN=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/cache/people';_C={}
def n_(t,s): return shots._n(t,s)
def clip(name):
    if name not in _C:
        z=np.load(f'{AN}/{name}.npz');L,Q,B=z['L'].copy(),z['Q'],z['B'];n=len(L);u=np.arange(n)/(n-1);d=L[-1]-L[0];sp=math.hypot(d[0],d[1])/((n-1)/30)
        if sp>.5: L[:,:2]-=L[0,:2]+u[:,None]*d[:2]          # keep the sway, drop the travel
        else: L[:,:2]-=L[0,:2]
        _C[name]=dict(L=L,Q=Q,B=B,k={k:i for i,k in enumerate(z['names'])},n=n-1,speed=sp,loop=np.linalg.norm(L[-1]-L[0])<.02)
    return _C[name]
def _sl(a,b,w):
    d=(a*b).sum(-1,keepdims=True);b=np.where(d<0,-b,b);q=a*(1-w)+b*w;return q/np.linalg.norm(q,axis=-1,keepdims=True)
def sample(c,u):
    """u in clip frames; loops, or runs back and forth when the clip does not close"""
    n=c['n']
    if c['loop']: u=u%n
    else: u=u%(2*n);u=u if u<n else 2*n-u
    i=min(int(u),n-1);w=u-i;return c['L'][i]*(1-w)+c['L'][i+1]*w,_sl(c['Q'][i],c['Q'][i+1],w),_sl(c['B'][i],c['B'][i+1],w)
def spring(fn,ts,f=2.4,z=.55,warm=.5):
    """follow fn(t)->{bone:(x,y,z)} like a body does: late, with a little overshoot"""
    dt=1/120;w=2*math.pi*f;t=ts[0]-warm;P=fn(max(t,0.));x={k:np.array(v,float) for k,v in P.items()};v={k:np.zeros(3) for k in P};out=[]
    for T in ts:
        while t<T-1e-9:
            t+=dt;P=fn(max(t,0.))
            for k in P:
                if k not in x: x[k]=np.array(P[k],float);v[k]=np.zeros(3)
                a=w*w*(np.array(P[k],float)-x[k])-2*z*w*v[k];v[k]=v[k]+a*dt;x[k]=x[k]+v[k]*dt
        out.append({k:q.copy() for k,q in x.items()})
    return out
def eu(a): return Euler([math.radians(q) for q in a],'XYZ').to_quaternion()
# ---- faces: bone -> translation in cm (forward, left, up) for full fear
FEAR={'LInnerEyebrow':(.05,-.12,.42),'RInnerEyebrow':(.05,.12,.42),'MMiddleEyebrow':(.08,0,.26),'LOuterEyebrow':(0,0,.10),'ROuterEyebrow':(0,0,.10),'LEyeBlinkTop':(-.03,0,.17),'REyeBlinkTop':(-.03,0,.17),'LEyeBlinkBottom':(0,0,-.05),'REyeBlinkBottom':(0,0,-.05),
 'LMouthCorner':(-.22,.30,-.10),'RMouthCorner':(-.22,-.30,-.10),'LUpperlip':(0,.05,.16),'RUpperlip':(0,-.05,.16),'MUpperLip':(0,0,.12),'LCaninus':(.05,.10,.16),'RCaninus':(.05,-.10,.16),'LCheek':(.10,.05,.14),'RCheek':(.10,-.05,.14),'MNose':(0,0,.05)}
def face(p,ts,F,k=1.,seed=0.,gaze=(0,0)):
    """k: 0 calm .. 1 screaming. Brows, lids, lips, breath in the jaw, blinks and small eye jumps"""
    r=np.random.RandomState(int(seed*7)%999+3);bl=r.uniform(.1,1.6) if k<.95 else 9.;T=np.cumsum(r.uniform(.25,.7,12))-.3;G=r.normal(0,1,(13,2))*np.array([7,4]);fe=min(1.,.35+k) if k>.02 else .12
    for t,f in zip(ts,F):
        qu=.85+.15*n_(t*7,seed+3);jaw=(k*11.5*(.82+.18*n_(t*3.1,seed+1)+.07*n_(t*11,seed+2)) if k>.35 else 1.2+k*9*(.75+.5*max(0,n_(t*1.4,seed+1))));p.pose({'MJaw':(0,jaw,0),'MTongue':(0,-.25*jaw,0)},f)
        b=max(0.,1-abs(t-bl)/.075);g=G[int(np.searchsorted(T,t))]
        for e in('LEye','REye'): p.pose({e:(0,g[1]*(.5+.5*k)+gaze[1],g[0]*(.5+.5*k)+gaze[0])},f)
        for nm,v in FEAR.items():
            v=np.array(v)*fe*qu
            if 'BlinkTop' in nm: v=v*(1-b)+np.array([.05,0,-.62])*b
            p.shift(nm,v,f)
        if k>.35: p.shift('LMouthBottom',(-.05,.05,-.10*k),f);p.shift('RMouthBottom',(-.05,-.05,-.10*k),f)
def write(p,smp,delta,f):
    """clip sample + body-space rotation offsets -> keys"""
    L,Q,B=smp;c=p.clipk
    for k,i in c.items():
        if k not in p.pb or k in p.faceb: continue
        q=p.RI[k]@Quaternion(B[i]);d=delta.get(k)
        if d is not None:
            D=d if isinstance(d,Quaternion) else eu(d);q=(p.R[k].inverted()@D@p.R[k])@q
        p.setq(k,q,f)
# ---- people on their feet
STAND={'L UpperArm':(-37,0,0),'R UpperArm':(37,0,0),'L Forearm':(-6,-8,0),'R Forearm':(6,-8,0)};SI={k:eu(v).inverted() for k,v in STAND.items()}
def rel(P):
    """gesture given from the T-pose -> offset from hanging arms"""
    o={}
    for k,v in P.items():
        v=np.array(v,float)
        if 'UpperArm' in k and abs(v[1])<31 and abs(v[2])<13:                 # half-raised arms read as a mannequin: let them hang
            r=STAND[k][0];v[0]=r+.28*(v[0]-r);v[1]*=.8
        o[k]=eu(v)@SI[k] if k in SI else eu(v)
    return o
def gust(t,s,w):
    """wind pushing on a standing or running body"""
    g=.5+.5*n_(t*1.1,s);b=n_(t*3.7,s+5);return {'Spine':(w*3*n_(t*.9,s+1),w*(3+4*g+1.2*b),w*2.5*n_(t*.8,s+2)),'Spine1':(w*2*n_(t*1.3,s+3),w*(2+2*g),w*2*n_(t*1.1,s+4)),'Head':(w*2.5*n_(t*1.9,s+6),w*(2.5*b-2*g),w*3*n_(t*1.4,s+7)),'L Clavicle':(w*5,0,0),'R Clavicle':(-w*5,0,0),
     'L Forearm':(0,-w*(5+5*b),0),'R Forearm':(0,-w*(5-5*b),0),'L UpperArm':(w*4*n_(t*2.3,s+8),w*4*n_(t*2.0,s+9),0),'R UpperArm':(w*4*n_(t*2.2,s+10),w*4*n_(t*2.1,s+11),0)}
def merge(*Ds):
    o={}
    for D in Ds:
        for k,v in D.items():
            q=v if isinstance(v,Quaternion) else eu(v);o[k]=q@o[k] if k in o else q
    return o
def stand(p,ts,F,fn,name,seed,wind,rate=1.):
    c=clip(name);p.clipk=c['k'];G=spring(fn,ts) if fn else [{}]*len(ts);u0=(seed*37.7)%c['n'];z0=p.arm0.z
    for t,f,g in zip(ts,F,G):
        s=sample(c,u0+max(t+.2,0)*30*rate);write(p,s,merge(gust(t,seed,wind),rel(g)),f);p.hip((s[0][0],s[0][1],z0+s[0][2]-(.92 if name[0]=='f' else .90)),s[1],f)
# ---- runners: the stride rate follows the ground speed, so the feet stay put
STYLE={'flail':lambda t,s,ph:{'L UpperArm':(16+12*n_(t*2.3,s),-14+16*n_(t*2.1,s+1),0),'R UpperArm':(-14+12*n_(t*2.2,s+2),-10+16*n_(t*2.4,s+3),0),'L Forearm':(0,14+12*n_(t*2.6,s+4),0),'R Forearm':(0,10+12*n_(t*2.5,s+5),0)},
 'cover':lambda t,s,ph:{'R UpperArm':(-34,-88+7*n_(t*3,s),0),'R Forearm':(-20,-52,38),'Head':(0,9,0),'Neck':(0,6,0)},
 'back':lambda t,s,ph:{'Head':(0,0,46*w_(t,ph)),'Neck':(0,0,24*w_(t,ph)),'Spine1':(0,0,14*w_(t,ph))},'plain':lambda t,s,ph:{}}
def w_(t,t0): return float(np.clip(1-abs(t-t0)/.42,0,1))**.7
def run(p,ts,F,path,name,seed,style,lean,wind,phase=0.,yaw=None,trip=None,rate=1.):
    from people import basis
    c=clip(name);p.clipk=c['k'];h=p.arm0.z/(.92 if name[0]=='f' else .90);u=phase*c['n'];last=ts[0];z0=p.arm0.z;G=spring(lambda t:STYLE[style](t,seed,.45),ts,3.2,.6);yw=None
    for t,f,g in zip(ts,F,G):
        a=np.array(path(t-.04),float);b=np.array(path(t+.04),float);v=math.hypot(b[0]-a[0],b[1]-a[1])/.08;u+=(t-last)*30*np.clip(v/(c['speed']*h),.45,1.5)*rate;last=t;Y=math.degrees(math.atan2(b[0]-a[0],b[1]-a[1])) if yaw is None else yaw
        s=sample(c,u);D=merge(gust(t,seed,wind),g);le=lean+2.5*n_(t*1.3,seed+20);dz=0.
        if trip is not None:                                           # catches a toe, folds forward, saves it
            k=float(np.exp(-((t-trip)/.16)**2));k2=float(np.exp(-((t-trip-.17)/.2)**2));D=merge(D,{'Spine':(0,20*k+13*k2,0),'Spine1':(0,12*k,0),'L UpperArm':(20*k,-52*k-20*k2,0),'R UpperArm':(-26*k,-38*k-28*k2,0),'Head':(0,-18*k,0)});le+=9*k;dz=-.07*k-.03*k2
        write(p,s,D,f);p.hip((s[0][0],s[0][1],z0+(s[0][2]-(.92 if name[0]=='f' else .90))*h+dz),s[1],f);x=np.array(path(t),float);p.place(x,basis(Y+3*n_(t*1.1,seed+21),le,2.5*n_(t*1.2,seed+22)),f)
# ---- in the air: limbs are weights on joints, dragged by their own momentum and the turbulence
J=dict(LS='L UpperArm',LE='L Forearm',LW='L Hand',RS='R UpperArm',RE='R Forearm',RW='R Hand',LH='L Thigh',LK='L Calf',LA='L Foot',RH='R Thigh',RK='R Calf',RA='R Foot')
LIMB=(('LS','LE','LW','L UpperArm','L Forearm',1,0),('RS','RE','RW','R UpperArm','R Forearm',-1,0),('LH','LK','LA','L Thigh','L Calf',1,1),('RH','RK','RA','R Thigh','R Calf',-1,1))
def _fr(d,h):
    d=d/np.linalg.norm(d);h=h-d*(h@d);h=h/(np.linalg.norm(h)+1e-9);return np.stack([d,h,np.cross(d,h)],1)
def _q(M): return Matrix(M.tolist()).to_quaternion()
def fly(p,ts,F,path,rot,seed,amp=1.,hold=None,reach=0.):
    """path(t): hips; rot(t): 3x3 torso axes. hold: {'LW'|'RW': fn(t)->world point the hand is gripping}"""
    R0={k:np.array(p.rest[v]) for k,v in J.items()};c=clip('f_idle_nervous_03');p.clipk=c['k'];fin=sample(c,20.)[2];hs=1/240;t=ts[0]-.45;P,V={},{}
    TO=lambda t,x:np.asarray(path(t),float)+np.asarray(rot(t))@x
    def goal(t,a,b,w,sd,leg):      # what the muscles want: swimming, grabbing, curling up
        A=R0[a];l1=np.linalg.norm(R0[b]-A);l2=np.linalg.norm(R0[w]-R0[b]);n=lambda i:n_(t*1.25,seed+i+(0 if sd>0 else 40)+(17 if leg else 0))
        if leg and reach: th=math.radians(-4+20*n(1));sp=math.radians(6+7*n(2));kn=math.radians(20+20*n(3))
        elif leg: th=math.radians(-28+46*n(1));sp=math.radians(12+13*n(2));kn=math.radians(52+44*n(3))
        else: th=math.radians(-48+66*n(1));sp=math.radians(52+34*n(2));kn=math.radians(38+34*n(3))
        d=np.array([-math.sin(th)*math.cos(sp),sd*math.sin(sp),-math.cos(th)*math.cos(sp)])
        if reach and not leg: d=d*(1-reach)+reach*np.array([.35+.25*n(4),sd*(.28+.2*n(5)),.95]);d/=np.linalg.norm(d)
        hh=np.array([0,1.,0]) if leg else np.cross(d,[1.,0,.35]);hh/=np.linalg.norm(hh);kk=-1 if leg else 1
        side=np.cross(hh,d)*(1 if leg else 1);side=side if leg else np.array([1,0,.3])-d*(np.array([1,0,.3])@d);side/=np.linalg.norm(side);B=A+d*l1;return B,B+(d*math.cos(kn)+side*math.sin(kn))*l2
    for a,b,w,_,_,sd,leg in LIMB:
        B,W=goal(t,a,b,w,sd,leg);P[b],P[w]=TO(t,B),TO(t,W);V[b]=V[w]=(TO(t+.01,B)-TO(t,B))/.01
    for T,f in zip(ts,F):
        while t<T-1e-9:
            t+=hs;vp=(np.asarray(path(t+.01),float)-np.asarray(path(t-.01),float))/.02
            for a,b,w,_,_,sd,leg in LIMB:
                A=TO(t,R0[a]);B,W=goal(t,a,b,w,sd,leg);l1=np.linalg.norm(R0[b]-R0[a]);l2=np.linalg.norm(R0[w]-R0[b]);old={b:P[b].copy(),w:P[w].copy()}
                for j,g,ks,dr in((b,B,95.,3.2),(w,W,60.,3.6)):
                    tb=amp*np.array([n_(t*2.6,seed+91+hash_(j)*3),n_(t*2.4,seed+92+hash_(j)*3),n_(t*2.8,seed+93+hash_(j)*3)])*(26 if j==w else 14);V[j]=V[j]+hs*(ks*(TO(t,g)-P[j])+dr*(vp-V[j])+tb);P[j]=P[j]+hs*V[j]
                R=np.asarray(rot(t))
                if hold and w in hold: P[w]=np.asarray(hold[w](t),float)
                for _i in range(3):
                    d=P[b]-A;P[b]=A+d*l1/np.linalg.norm(d);d=P[w]-P[b];L=np.linalg.norm(d)
                    if hold and w in hold: P[b]=P[w]-d*l2/L
                    else: P[w]=P[b]+d*l2/L
                    if leg:                                            # hips open only so far, the legs stay together-ish; knees only fold backwards
                        q=R.T@(P[b]-A)/l1;o_=q[1]*sd;q[1]=sd*min(max(o_,-.12),.40);q[2]=min(q[2],.10);q[0]=min(max(q[0],-.50),.96);q/=np.linalg.norm(q);nb=A+R@q*l1;P[w]=P[w]+(nb-P[b]);P[b]=nb
                        u=(P[b]-A)/l1;fw=R[:,0]-u*(R[:,0]@u);nf=np.linalg.norm(fw)
                        if nf>.2:
                            fw/=nf;e=(P[w]-P[b])@fw
                            if e>-.03: P[w]=P[w]-fw*(e+.03)
                    m=np.linalg.norm(P[w]-A);lo=(.42 if leg else .38)*(l1+l2)
                    if m<lo and not(hold and w in hold): P[w]=A+(P[w]-A)*lo/(m+1e-9)
                V[b]=(P[b]-old[b])/hs;V[w]=(P[w]-old[w])/hs
                for j in(b,w):
                    q=np.linalg.norm(V[j]-vp);V[j]=vp+(V[j]-vp)*min(1,9./(q+1e-9))
        R=np.asarray(rot(T));Dq={};N=lambda k,a,s=1.:a*n_(T*s,seed+k)
        D={'Spine':(N(1,8),6+N(2,13),N(3,10)),'Spine1':(N(4,6),5+N(5,11),N(6,9)),'Neck':(N(7,10,1.4),N(8,15,1.4),N(9,15,1.4)),'Head':(N(10,9,1.7),-5+N(11,14,1.7),N(12,20,1.7)),**({'Neck':(N(7,6,1.4),-24+N(8,8,1.4),N(9,8,1.4)),'Head':(N(10,6,1.7),-28+N(11,8,1.7),N(12,9,1.7)),'Spine':(N(1,5),-4+N(2,7),N(3,6))} if reach else {}),'L Hand':(N(13,20,2),N(14,18,2),0),'R Hand':(N(15,20,2),N(16,18,2),0),'L Foot':(0,18+N(17,14,2),0),'R Foot':(0,18+N(18,14,2),0)}
        for a,b,w,ka,kb,sd,leg in LIMB:
            A=R0[a];x=lambda q:R.T@(P[q]-np.asarray(path(T),float));B,W=x(b),x(w);d1=B-A;d2=W-B;r1=R0[b]-A;r2=R0[w]-R0[b];h0=np.array([0,1.,0]) if leg else np.cross(r1,r2);h=np.cross(d1,d2) if leg else np.cross(d1,d2)
            if leg:h=np.cross(d1/np.linalg.norm(d1),d2/np.linalg.norm(d2));h=h if np.linalg.norm(h)>.08 else np.cross(d1,-np.array([1.,0,0]));
            if not leg and np.linalg.norm(h)<1e-5: h=h0
            G1=_fr(d1,h)@_fr(r1,h0).T;G2=_fr(d2,h)@_fr(r2,h0).T;D[ka]=_q(G1);D[kb]=_q(G1.T@G2)
        for k in p.pb:
            if 'Finger' in k and k in c['k']: p.setq(k,p.RI[k]@Quaternion(fin[c['k'][k]]),f)
        for k,v in D.items(): p.setq(k,p.R[k].inverted()@(v if isinstance(v,Quaternion) else eu(v))@p.R[k],f)
        p.place(np.asarray(path(T),float),R,f)
def hash_(j): return {'LE':0,'LW':1,'RE':2,'RW':3,'LK':4,'LA':5,'RK':6,'RA':7}[j]
