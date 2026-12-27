"""Full episode sound: narration + ambience/effects ducked under the voice (no music). The first 9.6 s keep the approved hook mix.
Writes cache/mix.wav and cache/ambience.wav (same thing without the voice)."""
import subprocess,numpy as np,math
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import maximum_filter1d,uniform_filter1d
SR=48000;C={int(l.split()[0]):(int(l.split()[2])/30,int(l.split()[3])/30) for l in open('cache/list.txt') if l[:1].isdigit()}
D=max(b for _,b in C.values());N=int(round(SR*D));T=np.arange(N)/SR;R=np.random.RandomState(4);HK=9.6
def load(n):
    r=subprocess.run(['ffmpeg','-v','error','-i',f'audio/{n}.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout;return np.frombuffer(r,np.float32).reshape(-1,2).copy()
norm=lambda x,db:x*10**(db/20)/max(np.sqrt((x**2).mean()),1e-6)
def bp(x,lo=None,hi=None,o=2):
    s=butter(o,[lo,hi],'band',fs=SR,output='sos') if lo and hi else butter(o,lo or hi,'high' if lo else 'low',fs=SR,output='sos');return sosfilt(s,x,axis=0)
def onset(x): return int(uniform_filter1d((x**2).mean(1),int(.03*SR)).argmax())
A=np.zeros((N,2),np.float32)
def put(x,at,ln=None,g=1.,src=0.,fi=.012,fo=.10,loop=False):
    i0=int(src*SR);x=x[max(i0,0):];n=int((ln or len(x)/SR)*SR)
    if loop and len(x)<n:                      # crossfaded loop
        k=int(.6*SR);w=np.linspace(0,1,k)[:,None];y=x
        while len(y)<n: y=np.concatenate([y[:-k],y[-k:]*np.sqrt(1-w)+x[:k]*np.sqrt(w),x[k:]])
        x=y
    x=x[:n].copy();i=int(at*SR);x=x[max(-i,0):];i=max(i,0);x=x[:max(N-i,0)];n=len(x)
    if n<64: return
    a,b=min(int(fi*SR),n//2),min(int(fo*SR),n//2);x[:a]*=np.linspace(0,1,a)[:,None];x[-b:]*=np.linspace(1,0,b)[:,None];A[i:i+n]+=x*g
S={k:load(k+'_elevenlabs') for k in('roof','car','roar','field','window','eye','thunder','power')}
S={k:norm(x,{'roar':-19,'field':-27,'eye':-23}.get(k,-17)) for k,x in S.items()};H={k:onset(S[k])/SR for k in('roof','car','window','thunder','power')};print('peaks',{k:round(v,2) for k,v in H.items()})
st=lambda x,p=0.:np.stack([x*math.cos((p+1)*math.pi/4),x*math.sin((p+1)*math.pi/4)],1).astype('f')*1.2
def hall(x,d=1.6,wet=.5,seed=1): n=int(d*SR);h=bp(np.random.RandomState(seed).randn(n,2)*np.exp(-np.arange(n)/SR*5/d)[:,None],200,4000);h/=np.sqrt((h**2).sum(0));return x+wet*np.stack([fftconvolve(x[:,i],h[:,i])[:len(x)] for i in(0,1)],1)
# --- synthesised pieces
def siren(d):       # motor siren winding up: square-ish chopper tone + a second row of ports
    t=np.arange(int(d*SR))/SR;f=140+330*(1-np.exp(-t/1.0));ph=2*np.pi*np.cumsum(f)/SR;x=sum(np.sin(ph*k*q)*a/k for q,a in((1,1.),(1.2,.8)) for k in(1,2,3,5));return hall(st(bp(np.tanh(x*.8),250,2600)*(1-np.exp(-t/.5)),-.3),2.4,.9)
def birds(d):
    o=np.zeros((int(d*SR),2),'f')
    for i in range(46):
        a=R.rand()**1.5*d*.7;p=R.uniform(-.9,.9);rate=R.uniform(8,12);g=R.uniform(.3,1)
        for k in range(int(R.uniform(4,10))):
            n=int(.05*SR);j=int((a+k/rate)*SR)
            if j+n<len(o): o[j:j+n]+=st(bp(R.randn(n),300,3200)*np.hanning(n)*g*math.exp(-k*.18),p)
    for a,p in((.18,-.4),(.55,.5),(.8,-.1)):
        n=int(.26*SR);t=np.arange(n)/SR;f=720-500*t;x=np.sign(np.sin(2*np.pi*np.cumsum(f*(1+.06*np.sin(2*np.pi*70*t)))/SR));x=bp(x*.6+.5*R.randn(n),650,2600)*np.sin(np.pi*t/.26)**.6;j=int(a*SR);m=min(n,len(o)-j);o[j:j+m]+=st(x[:m],p)*.8
    return hall(o,1.4,.3)
def creak(d,seed):  # stick-slip pulses through wooden resonances
    r=np.random.RandomState(seed);n=int(d*SR);x=np.zeros(n);a=.02*SR
    while a<n: u=a/n;x[int(a)]=r.uniform(.4,1.);a+=SR/(28+60*np.sin(np.pi*u)*(1+.3*r.randn()*.4))*r.uniform(.85,1.2)
    y=sum(g*bp(x,f*.93,f*1.07) for f,g in((210,1.),(390,.8),(720,.6),(1350,.35)));return st(y*np.sin(np.pi*np.arange(n)/n)**.5,r.uniform(-.5,.5))
def smash(d=.9):
    n=int(d*SR);t=np.arange(n)/SR;x=np.sin(2*np.pi*(52*t+3*(1-np.exp(-t*30))))*np.exp(-t*9)*1.3+bp(R.randn(n),180,3800)*np.exp(-t*16)*1.4
    for i in range(26): m=int(.03*SR);j=int(R.rand()**2*min(.5,d-.05)*SR);x[j:j+m]+=bp(R.randn(m),900,6000)*np.exp(-np.arange(m)/SR*150)*R.uniform(.3,1.)
    return hall(st(x),.7,.35)
def whoosh(d=.7): n=int(d*SR);t=np.arange(n)/n;x=bp(R.randn(n),250,2600)*np.exp(-((t-.75)/.17)**2);return np.stack([x*(1-.6*t),x*(.4+.6*t)],1).astype('f')
def tick(): n=int(.06*SR);t=np.arange(n)/SR;return hall(st((np.sin(2*np.pi*2300*t)*.5+np.sin(2*np.pi*3900*t)*.3+R.randn(n)*.4)*np.exp(-t*190)),.4,.4)
def hit(c,g=1.):
    u=np.maximum(T-c,0);x=(T>c)*np.sin(2*np.pi*(38*u+6.2*(1-np.exp(-u*9))))*np.exp(-u*5.)*np.minimum(1,u*400);A[:]+=(x*.20*g)[:,None].astype('f')
s=lambda k:C[k][0];e=lambda k:C[k][1]
# --- beds: calm, approach, outside, inside the house, eye, 1928, outside again, city, end
put(S['field'],s(10)-.02,s(15)-s(10)+.1,.95,fi=.4,fo=.5,loop=True)
B=[(s(14),0),(s(15),.12),(s(17),.35),(s(19),.45),(s(21),.62),(s(21)+.05,1.1),(s(25),1.),(s(28),1.05),(e(31)-.01,1.2),(s(32),.42),(s(34),.50),(s(37),.62),(s(38)-.01,.70),(s(38)+.02,1.25),(s(39),1.2),(s(41),.95),(s(43)-.01,1.),(s(43)+.02,.6),(s(44),1.05),(s(47),1.1),(s(48)-.01,1.2),(s(48),.55),(s(49),.75),(s(50),1.25),(e(51)-.03,1.35),(s(52),.0),(s(65)-.4,.0),(s(65),1.0),(s(67)-.01,1.2),(s(67),.55),(s(68),.75),(s(71),1.),(s(72),1.15),(s(73),1.3),(s(74)-.01,1.25),(s(74),.30),(s(75)-.01,.35),(s(75),1.3),(s(76),1.4),(D-.06,1.5),(D,.0)];g=np.interp(T,[a for a,_ in B],[b for _,b in B])[:,None]
O=A.copy();A[:]=0;put(S['roar'],s(14),D-s(14),1.,src=2.,loop=True);bed=A.copy();inside=((T>=s(32))&(T<s(38)))|((T>=s(48))&(T<s(50)));iw=uniform_filter1d(inside.astype('f'),int(.02*SR))[:,None];bed=bed*(1-iw)+bp(bed,None,520)*1.35*iw;A[:]=O+bed*g
put(S['eye'],s(52)-.02,s(60)-s(52)+.1,1.25,src=1.,fi=.5,fo=.2);put(S['eye'],s(64),s(65)-s(64),1.2,src=14,fi=.05,fo=.05)
# --- events
put(norm(birds(1.5),-22),s(10));put(norm(siren(6.),-22),s(14)-.05,s(18)-s(14),.9,fo=1.2)
for k in(16,74):
    for q in(.12,.62): 
        if k==16 or q<.2: put(norm(tick(),-20),s(k)+q)
put(S['thunder'],s(18),2.4,.55,src=max(H['thunder']-.05,0),fo=1.);hit(s(17),.7);hit(s(21),1.2);put(S['roof'],s(22),1.25,1.05,src=H['roof']-.12);hit(s(22));put(S['power'],s(23),1.35,.95,src=max(H['power']-.15,0))
for k,g_ in((25,.6),(26,.8),(28,.5)): hit(s(k),g_)
put(S['car'],s(29)-.05,1.2,.5,src=max(H['car']-1.3,0));put(S['car'],s(30),1.2,.9,src=H['car']-.35);put(S['car'],s(31),1.4,.7,src=H['car']-.1);hit(s(31),.7)
for i,(k,o,d,g_) in enumerate(((32,.1,.9,.9),(33,.2,.8,.9),(34,.0,.6,1.),(35,.0,.95,1.3),(36,.1,.7,1.3),(37,.0,.6,1.4),(48,.0,.4,.9),(49,.1,.7,1.2))): put(norm(creak(d,i),-21),s(k)+o,None,g_)
hit(s(32),.8);put(S['window'],s(38),2.1,1.25,src=H['window']-.02,fi=.004,fo=.6);hit(s(38),1.4);put(S['roof'],s(39),1.2,1.,src=H['roof']-.2);put(S['window'],s(42),.7,.8,src=H['window']-.05)
for i in range(5): put(norm(smash(.35),-22),s(43)+.08+i*.12,None,.8)
put(S['car'],s(44),1.,.75,src=H['car']-.2);put(S['roof'],s(45),1.3,.95,src=H['roof']-.3);put(whoosh()*.9,s(46)+.1);put(whoosh(1.1)*1.2,s(47)+.1);put(norm(smash(),-15),s(48)+.42);hit(s(48)+.42,1.4)
put(S['roof'],s(50),1.75,1.3,src=max(H['roof']-.35,0));hit(s(50),1.3)
put(S['thunder'],s(59),1.0,1.0,src=max(H['thunder']-.03,0),fo=.35)
n=int((s(64)-s(60))*SR);cr=np.zeros(n);cr[R.randint(0,n,240)]=R.uniform(-1,1,240)**3;put(st(bp(cr,600,6000)*2.2+bp(R.randn(n),300,3000)*.02+bp(np.sin(2*np.pi*24*np.arange(n)/SR)>.97,400,3500)*.10),s(60),None,.8);O=A.copy();A[:]=0;put(S['roar'],s(60),s(63)-s(60),.45,src=5.);A[:]=O+bp(A,350,2400)
hit(s(65),1.4);put(S['roof'],s(65),1.1,.9,src=H['roof']-.1);put(S['car'],s(66),1.3,.6,src=H['car']-.4);hit(s(67),.6)
for k,g_ in((69,.8),(70,1.),(71,1.3)): hit(s(k),g_)
put(S['power'],s(72),1.4,1.1,src=max(H['power']-.1,0));put(S['window'],s(73),1.,1.15,src=H['window']-.05);put(S['roof'],s(73)+.1,1.,.8,src=H['roof']-.1);hit(s(73),1.);hit(s(75),1.5);put(S['thunder'],s(75),2.3,.6,src=H['thunder']-.03)
# --- voice, ducking, limiter; approved hook in front
v=load('narration')[:N];v=np.pad(v,((0,N-len(v)),(0,0)));v=norm(sosfilt(butter(2,75,'high',fs=SR,output='sos'),v,axis=0),-17)
vv=uniform_filter1d(maximum_filter1d(np.abs(v).max(1),int(.12*SR)),int(.10*SR));duck=1-.60*np.clip(vv/.16,0,1)
def lim(x): p=maximum_filter1d(np.abs(x).max(1),601);g=np.minimum(1,.84/np.maximum(p,1e-6));return x*uniform_filter1d(g,301)[:,None]
def forward(x,gain=1.05*10**(7/20),thr=.52):   # narrator louder, peaks held 2:1 so the limiter does not pump the storm
    x=x*gain;p=uniform_filter1d(maximum_filter1d(np.abs(x).max(1),961),481);return x*np.minimum(1,np.sqrt(thr/np.maximum(p,1e-6)))[:,None]
M=lim(forward(v)+A*duck[:,None]*.62);W=lim(A);h=int(HK*SR);x=np.clip((T-HK+.02)/.02,0,1)[:,None]
for y,n in((M,'hook_mix'),(W,'hook_ambience')): q=wavfile.read(f'cache/{n}.wav')[1][:h]/32767.;q=np.pad(q,((0,N-len(q)),(0,0)));y[:]=q*(1-x)+y*x
for n,y in(('mix',M),('ambience',W)): wavfile.write(f'cache/{n}.wav',SR,(np.clip(y,-1,1)*32767).astype('i2'))
rms=lambda x:20*math.log10(np.sqrt((x**2).mean())+1e-9);am=A*duck[:,None]*.62
print('dur %.3f peak %.2f'%(len(M)/SR,np.abs(M).max()))
for a in range(8,84,4): i=slice(int(a*SR),int((a+4)*SR));print('%2d voice %.1f amb %.1f'%(a,rms(v[i]),rms(am[i])),end=' | ')
