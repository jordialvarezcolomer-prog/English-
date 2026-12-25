"""Single source of truth: shot timing, car motion, cameras, tornado placement.
World: Z up, road along +Y, metres. Car frame: origin on ground mid-axles, +Y forward, +X right."""
import numpy as np, math
FPS=30
SHOTS={1:(0,66),2:(66,129),3:(129,198),4:(198,252),5:(252,300)}
W,H=1080,1920
LANE_X=1.75
# tornado: azimuth (deg, right of road), distance (m) at shot start, lateral speed; ground radius scale
TORNADO={1:dict(az=5.0,dist=1500,seed=1.0,r=1.12,adv=(-6,-14)),
         2:dict(az=40.0,dist=1080,seed=2.2,r=1.15,adv=(-8,-14)),
         3:dict(az=7.0,dist=820,seed=3.4,r=1.2,adv=(-8,-18)),
         4:dict(az=3.0,dist=690,seed=4.6,r=1.25,adv=(-10,-22)),
         5:dict(az=0.5,dist=520,seed=5.8,r=1.38,adv=(-6,-26))}
CLOUD_BASE=560.0
def shot_of(f):
    for s,(a,b) in SHOTS.items():
        if a<=f<b: return s
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def _n(t,seed):
    """smooth band-limited pseudo-noise ~[-1,1]"""
    r=np.random.RandomState(int(seed*1000)%99991); v=0;a=1;tot=0
    for k in range(4):
        f=[.55,1.3,2.9,6.1][k]*(0.85+.3*r.rand()); v+=a*math.sin(2*math.pi*(f*t+r.rand())); tot+=a; a*=.55
    return v/tot*1.4
def car(f):
    """returns dict: pos y, lane offset x, yaw, pitch, roll, speed"""
    s=shot_of(int(min(max(f,0),299))); a,b=SHOTS[s]; t=(f-a)/FPS
    base={1:0.,2:400.,3:900.,4:1500.,5:1900.}[s]
    v={1:24.,2:23.,3:22.,4:20.,5:17.}[s]
    x=LANE_X; yaw=pitch=roll=0.
    if s==5:                       # emergency braking, stops ~1.25 s in
        T=1.25; tt=min(max(t,-.1),T); y=base+v*(tt-tt*tt/(2*T)); sp=max(0,v*(1-tt/T))
        d=smooth(t/.22)*(1-smooth((t-T)/.22)); pitch=-1.9*d+.55*math.sin(max(0,t-T)*13)*math.exp(-max(0,t-T)*5)*(t>T)
        yaw=.6*math.sin(t*5)*d
        x+=.05*t
    else: y=base+v*t; sp=v
    if s==4:                       # gust from the right shoves car left, driver corrects
        g=smooth((t-.45)/.28)*(1-smooth((t-.95)/.75)); x-=.62*g; yaw=1.7*(smooth((t-.45)/.2)-smooth((t-.75)/.35))-1.0*(smooth((t-1.0)/.2)-smooth((t-1.35)/.3))
        roll=2.0*g+.5*_n(t,41)
    if s in(1,2,4): 
        k={1:.10,2:.14,4:.28}[s]; pitch+=k*_n(t,s*3.1); roll+=k*1.2*_n(t,s*5.3)
    if s==3: roll=.45*_n(t,3.3); yaw=.35*_n(t*.5,3.9); x+=.06*_n(t*.5,7)
    return dict(x=x,y=y,yaw=yaw,pitch=pitch,roll=roll,speed=sp,shot=s,t=t)
def rot(yaw,pitch,roll):
    """deg; yaw + = left turn, pitch + = nose up, roll + = lean left(top to -x)"""
    y,p,r=map(math.radians,(yaw,pitch,roll))
    Rz=np.array([[math.cos(y),-math.sin(y),0],[math.sin(y),math.cos(y),0],[0,0,1]])
    Rx=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]])
    Ry=np.array([[math.cos(r),0,-math.sin(r)],[0,1,0],[math.sin(r),0,math.cos(r)]])
    return Rz@Rx@Ry
# camera in car space: pos, azimuth(right +), elevation, focal (35mm-eq along the long side)
CAMS={1:dict(p=(-.33,.02,1.265),az=3.5,el=5.2,f=25),
      2:dict(p=(.35,-.30,1.20),az=38.5,el=5.5,f=33),
      4:dict(p=(-.33,.03,1.265),az=2.0,el=6.8,f=25),
      5:dict(p=(-.33,.03,1.245),az=1.0,el=9.6,f=27)}
def camera(f):
    """world matrix rows (R columns = right, up, back) + pos + focal; also camera pose in car space"""
    c=car(f); s=c['shot']; t=c['t']
    if s!=3:
        k=CAMS[s]; R=rot(c['yaw'],c['pitch'],c['roll'])
        amp={1:.16,2:.24,4:.42,5:.34}[s]
        if s==4: amp*=1+1.6*math.exp(-((t-.6)/.18)**2)+1.0*math.exp(-((t-1.32)/.09)**2)
        az=k['az']+amp*_n(t,s+.11); el=k['el']+amp*1.2*_n(t*1.25,s+.37); ro=amp*.8*_n(t*.8,s+.71)
        p=np.array(k['p'],float)+amp*.012*np.array([_n(t,s+1.3),_n(t,s+1.7),1.5*_n(t*1.6,s+1.9)])
        if s==5: b=smooth(t/.3)*(1-.55*smooth((t-1.25)/.3)); p[1]+=.10*b; p[2]-=.03*b; el-=1.2*b
        if s==4: p[0]+=.05*smooth((t-.5)/.2)*(1-smooth((t-.9)/.5))
        Rl=rot(-az,el,ro); Rw=R@Rl
        pos=np.array([c['x'],c['y'],0])+R@p; foc=k['f']; loc=(Rl,p)
    else:                          # low rear three-quarter tracking from the left verge, handheld
        rel=np.array([-2.75+.25*t,-9.1+.75*t,.66+.05*t])
        rel+=.035*np.array([_n(t*.7,31),_n(t*.6,32),_n(t*.9,33)])
        pos=np.array([LANE_X,c['y'],0])+rel
        az=11.8-.6*t+.35*_n(t*.6,34); el=12.5+.30*_n(t*.7,35); ro=.5*_n(t*.5,36)-.4
        Rw=rot(-az,el,ro); foc=26; loc=None
    M=np.eye(3); M[:,0]=Rw[:,0]; M[:,1]=Rw[:,2]; M[:,2]=-Rw[:,1]
    return M,pos,foc,loc
def tornado(f):
    s=shot_of(int(min(max(f,0),299))); a,_=SHOTS[s]; t=(f-a)/FPS; T=TORNADO[s]
    y0=car(a)['y']; z=math.radians(T['az'])
    return np.array([LANE_X+math.sin(z)*T['dist']+T['adv'][0]*t, y0+math.cos(z)*T['dist']+T['adv'][1]*t,0.]),T,t
def project(P,f,w=W,h=H):
    M,pos,foc,_=camera(f); q=(np.asarray(P)-pos)@M; z=-q[...,2]; k=foc/36*h
    zz=np.where(z>1e-3,z,1e-3); return np.stack([w/2+k*q[...,0]/zz,h/2-k*q[...,1]/zz],-1),z
PLATE={1:(3.5,3.0,25),2:(41.0,5.0,35),3:(11.2,12.5,26),4:(2.0,5.0,25),5:(1.0,7.0,27)}  # az, el, focal - locked
PLATE_OVER=.86   # plate focal multiplier = overscan so shake/reframing never leaves the plate
def plate_camera(f):
    """stabilised camera used for the storm plate (no shake, constant orientation within a shot)"""
    s=shot_of(int(min(f,299))); c=car(f)
    az,el,foc=PLATE[s]
    if s==3: pos=camera(f)[1]
    else: pos=np.array([LANE_X-.33,c['y']-.1,1.2])
    R=rot(-az,el,0); M=np.eye(3); M[:,0]=R[:,0];M[:,1]=R[:,2];M[:,2]=-R[:,1]
    return M,pos,foc*PLATE_OVER

# windscreen + wipers, shared by the wiper render pass and the water simulation in comp
def ws_point(x,q):
    """glass coords (x across, q up along the glass, m) -> car space"""
    z=.985+np.asarray(q)*.581; return np.stack([np.asarray(x),.30+(1.585-z)*1.40-.16*(np.abs(x)/.72)**2.2,z],-1)
WIPERS=[(-.60,-.01,.62),(-.02,-.01,.56)]     # pivot x, pivot q, length
WCYC={1:(1.02,.10),4:(.74,.55),5:(.80,.42)}  # period s, phase
def wiper_angle(s,t):
    T,ph=WCYC[s]; return math.radians(3+100*(.5-.5*math.cos(2*math.pi*(t/T+ph))))
