"""Sound design, 48 kHz stereo, exactly 10.000 s, synced to shots.py. Everything synthesised here except the wiper recording
(ElevenLabs SFX). Writes separate stems used by the Remotion timeline."""
import numpy as np,os,subprocess,math,shots
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
from scipy.io import wavfile
SR=48000;N=SR*10;T=np.arange(N)/SR;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));OUT=ROOT+'/remotion/public/audio/';os.makedirs(OUT,exist_ok=True)
R=np.random.RandomState(5);C=[shots.SHOTS[i][0]/30 for i in(1,2,3,4,5)]+[10.]
def bp(x,lo,hi,o=2):
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x,axis=0)
wn=lambda n=N,c=2:R.randn(n,c)
def brown(n=N): x=np.cumsum(wn(n),0);x=bp(x,12,None,1);return x/np.std(x)
def curve(*p): t,v=zip(*p);return np.interp(T,t,v)[:,None]
def slow(f,seed,a=1.,n=N):
    r=np.random.RandomState(seed);k=int(10*f)+4;y=r.randn(k);return (a*np.interp(np.arange(n)/SR*f,np.arange(k),np.convolve(y,[.25,.5,.25],'same')))[:,None]
nz=lambda x:x/(np.std(x)+1e-9)
def pan(x,p): return np.stack([x*math.cos((p+1)*math.pi/4),x*math.sin((p+1)*math.pi/4)],1)*1.2
def ir(d,lo,hi,seed): r=np.random.RandomState(seed);n=int(d*SR);x=r.randn(n,2)*np.exp(-np.arange(n)/SR/(d/5))[:,None];return bp(x,lo,hi)
def conv(x,h): return np.stack([fftconvolve(x[:,i],h[:,i])[:len(x)] for i in(0,1)],1)
CAB=ir(.09,120,5200,3);CAB/=np.sqrt((CAB**2).sum(0))
def put(dst,src,t):
    i=int(t*SR);a=max(i,0);b=min(i+len(src),len(dst))
    if b>a: dst[a:b]+=src[a-i:b-i]
cabin=lambda x:conv(bp(x,None,4200,1),CAB)*.7+bp(x,None,2600,1)*.5
# interior/exterior perspective: shot 3 is outside
ext=np.zeros(N);ext[int(C[2]*SR):int(C[3]*SR)]=1;w=int(.012*SR);ext=np.convolve(ext,np.ones(w)/w,'same')[:,None]
S={}
# --- rain: bed + thousands of discrete taps on glass / roof
bed=nz(bp(wn(),900,7500))*(.6+.12*slow(3,1));dens=curve((0,1900),(2.2,2100),(4.3,2600),(6.6,4300),(7.4,6200),(8.4,5200),(10,6400))[:,0]
taps=np.zeros((N,2));k=np.where(R.rand(N)<dens/SR)[0]
kern=[]
for i in range(24): n=int(R.uniform(.004,.016)*SR);t=np.arange(n)/SR;f=R.uniform(260,2600);kern.append((np.sin(2*np.pi*f*t)*.7+R.randn(n)*.6)*np.exp(-t*R.uniform(320,900)))
for i in k: put(taps,pan(kern[R.randint(24)]*R.lognormal(-1.1,.75),R.uniform(-.8,.8)),i/SR)
inr=nz(cabin(taps))*.9+nz(cabin(bed))*.35;outr=nz(bp(wn(),1500,11000))*.75+nz(bp(taps,1200,None))*.35
S['rain']=(inr*(1-ext)+outr*ext)*curve((0,.075),(2.2,.080),(4.3,.085),(6.6,.105),(7.4,.150),(8.4,.125),(10,.155))
# --- wind: band-passed noise with moving resonances + door-seal whistle
g=curve((0,.35),(2.2,.48),(4.3,.70),(6.6,.95),(7.1,1.45),(7.7,1.25),(8.4,1.15),(10,1.6))*(1+.28*slow(1.6,11)+.14*slow(5,12))
low=nz(bp(brown(),35,240));mid=nz(bp(wn(),240,1100));wh=np.zeros((N,2))
for i,(f0,a) in enumerate(((410,.5),(655,.35),(930,.22))):
    f=f0*(1+.10*slow(1.3,20+i)[:,0])*(1+.10*(g[:,0]-.8));ph=2*np.pi*np.cumsum(f)/SR;am=nz(bp(wn(),None,14))*.5+.8;wh+=np.stack([np.sin(ph),np.sin(ph+.6)],1)*am*a*np.clip(g-.55,0,1.3)
wind=low*.62*g**1.2+mid*.24*g**1.5; S['wind']=((cabin(wind)*1.0+wh*.028)*(1-ext)+(wind*1.15+nz(bp(wn(),900,4200))*.13*g)*ext)*.105
# --- buffeting: pressure thumps on the bodywork
b=np.zeros((N,2));t=.6
while t<9.9:
    q=np.interp(t,[0,2.2,4.3,6.6,7.2,8.4,10],[.18,.3,.45,.8,1.5,1.1,1.5]);n=int(.42*SR);tt=np.arange(n)/SR;x=np.sin(2*np.pi*(R.uniform(38,62)*tt-10*tt*tt))*np.exp(-tt*R.uniform(8,15))*(1-np.exp(-tt*110))+bp(R.randn(n),50,260)*np.exp(-tt*13)*.9;put(b,pan(x*q*R.uniform(.5,1),R.uniform(-.5,.5)),t);t+=R.exponential(.30/q**.6)
S['buffet']=b*.17
# --- tornado: layered roar, rotating amplitude, opens up in level and bandwidth as it nears
sub=nz(bp(brown(),24,75));body=nz(bp(brown(),75,330));grit=nz(bp(wn(),330,1500));rotm=1+.22*np.sin(2*np.pi*np.cumsum(.8+.25*slow(.8,31)[:,0])/SR)[:,None]+.18*slow(7,32);flut=1+.35*nz(bp(wn(),None,22))*.6
near=curve((0,.05),(2.0,.10),(2.25,.17),(4.25,.30),(4.35,.66),(6.55,.80),(6.65,.74),(8.35,1.05),(8.45,1.15),(9.5,1.55),(10,1.85))
S['tornado']=np.tanh((sub*.42*near+body*.50*near**1.1*rotm+grit*.20*near**1.8*flut*(1+.6*ext))*.75)*.36
# --- engine + tyres, slowed by braking
v=np.array([shots.car(min(f,299.9))['speed'] for f in np.arange(0,301)]);v=np.interp(T*30,np.arange(301),v);rpm=np.where(T<C[4],1750+v*22,780+v*70);ph=2*np.pi*np.cumsum(rpm/60*2)/SR;eng=sum(np.sin(ph*h+h)*a for h,a in((.5,.35),(1,1.),(1.5,.3),(2,.5),(3,.2)));eng=np.stack([eng,np.roll(eng,90)],1)
hiss=nz(bp(wn(),700,5200))*(v/24)[:,None]**1.4;S['road']=(cabin(eng*.5+hiss*.55)*.055)*(1-ext)+(hiss*(.25+1.15*np.exp(-((T-5.0)/1.1)**2)[:,None])*.075+eng*.010)*ext
# --- wipers (recorded), retimed to the on-screen blade reversals
wp=ROOT+'/assets/audio/wipers_elevenlabs.mp3';raw=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',wp,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout,np.float32).reshape(-1,2);wip=np.zeros((N,2))
env=np.sqrt(np.convolve((raw**2).sum(1),np.ones(2400)/2400,'same'));pk=[];e2=env.copy()
for _ in range(8): i=int(e2.argmax());pk.append(i);e2[max(0,i-int(.35*SR)):i+int(.35*SR)]=0
pk=[p for p in sorted(pk) if .25*SR<p<len(raw)-.35*SR]
for s in(1,4,5):
    Tc,p0=shots.WCYC[s]
    for h in range(-1,10):
        t=(h*.5+.25-p0)*Tc            # mid-stroke = loudest sweep
        if -.1<t<(shots.SHOTS[s][1]-shots.SHOTS[s][0])/30: q=pk[R.randint(len(pk))];L=int(Tc*.27*SR);c=raw[q-L:q+L]*np.hanning(2*L)[:,None]**.5;put(wip,c/(np.abs(c).max()+1e-6),C[s-1]+t-L/SR)
m=1-ext;m[int(C[1]*SR):int(C[2]*SR)]*=.25;S['wipers']=wip*m*curve((0,.62),(6.6,.75),(8.4,.80),(10,.8))
# --- thunder
th=np.zeros((N,2))
for t,a,seed in((.9,.55,1),(5.1,.5,2),(7.9,.45,3)):
    n=int(4*SR);tt=np.arange(n)/SR;x=brown(n);e=(1-np.exp(-tt*9))*np.exp(-tt*1.1)*(1+.8*slow(4,40+seed,n=n)[:,0].clip(-.8,2));put(th,bp(x,28,240)*e[:,None]*a,t)
S['thunder']=th*.30
# --- events: debris fly-bys, branch cracks, impacts, braking
def whoosh(d,lo,hi,p0,p1,a):
    n=int(d*SR);t=np.linspace(-1,1,n);e=np.exp(-(t/.33)**2);x=R.randn(n);o=np.zeros(n);B=64;f=np.fft.rfftfreq(2048,1/SR);H=1024
    for i in range(0,n-2048,H//2): c=lo+(hi-lo)*math.exp(-(t[i+1024]/.25)**2)*(1 if t[i+1024]<0 else .8);o[i:i+2048]+=np.fft.irfft(np.fft.rfft(x[i:i+2048]*np.hanning(2048))*np.exp(-((f-c)/(c*.55))**2))
    o=o/np.std(o)*e;p=np.linspace(p0,p1,n);return np.stack([o*np.cos((p+1)*np.pi/4),o*np.sin((p+1)*np.pi/4)],1)*a
def crack(a,n_=9):
    n=int(.7*SR);x=np.zeros(n)
    for t in np.sort(R.exponential(.10,n_)): 
        m=int(.05*SR);q=np.arange(m)/SR;i=int(t*SR)
        if i+m<n: x[i:i+m]+=(R.randn(m)*np.exp(-q*R.uniform(90,260))+.5*np.sin(2*np.pi*R.uniform(300,900)*q)*np.exp(-q*110))*R.uniform(.3,1)
    return bp(x,220,6500)*a
def hit(f,a,d=.3): n=int(d*SR);q=np.arange(n)/SR;return (np.sin(2*np.pi*f*q)*np.exp(-q*26)+.6*np.sin(2*np.pi*f*2.76*q)*np.exp(-q*44)+bp(R.randn(n),500,5000)*np.exp(-q*95)*1.6)*a
def sheet(d,a):
    n=int(d*SR);q=np.arange(n)/SR;x=sum(np.sin(2*np.pi*(f*q+4*np.sin(2*np.pi*(5.5+i)*q+i)))*w for i,(f,w) in enumerate(((143,1.),(271,.7),(433,.55),(689,.4),(1130,.3),(1790,.16))));e=np.exp(-((q-d*.5)/(d*.2))**2)*(.45+.55*np.abs(np.sin(2*np.pi*6.5*q)));return (x*.5+bp(R.randn(n),1500,7000)*.35)*e*a
ev=np.zeros((N,2));E4,E5=C[3],C[4]
put(ev,pan(crack(.12),-.6),3.1);put(ev,pan(crack(.42),-.7),4.95);put(ev,pan(crack(.30),.4),5.8)
for t,a in((C[2]+.55,.09),(C[2]+1.2,.10),(E4+.17,.13),(E4+.38,.15),(E4+1.05,.14),(E4+1.4,.13),(E5+.02,.13),(E5+1.12,.17)): put(ev,whoosh(.55,260,1500,.8,-.8,a),t)
put(ev,whoosh(.42,500,3400,.7,-.7,.42),E4+.98-.21);put(ev,cabin(pan(hit(170,.55),-.1)),E4+1.00);put(ev,cabin(pan(crack(.5,5),.1)),E4+.99)
for _ in range(26): t=R.uniform(E4+.35,9.95);put(ev,cabin(pan(hit(R.uniform(180,520),R.lognormal(-2.5,.55),.16),R.uniform(-.9,.9))),t)
put(ev,pan(sheet(1.15,.34),.0),E5+.86-.575)
# braking: ABS pulse on wet skid, dive thump, settle
n=int(1.3*SR);q=np.arange(n)/SR;sk=bp(R.randn(n,2),650,3400)*(.55+.45*np.sign(np.sin(2*np.pi*14*q)))[:,None]*np.clip(q*9,0,1)[:,None]*np.clip((1.27-q)*5,0,1)[:,None]*(1-.35*q)[:,None];sq=np.sin(2*np.pi*np.cumsum(880-190*q+35*np.sin(2*np.pi*14*q))/SR)*np.clip(q*5,0,1)*np.clip(1.2-q,0,1)*(.6+.4*np.sin(2*np.pi*14*q))
put(ev,cabin(sk*.30+pan(sq*.045,0)),E5+.04);put(ev,cabin(pan(hit(58,.75,.5),0)),E5+.12);put(ev,cabin(pan(hit(47,.6,.5),0)),E5+1.27)
put(ev,whoosh(1.0,240,1900,.35,-.1,.50),9.98-.5);put(ev,pan(crack(.45,7),.3),E5+.95)
S['events']=ev*.85
mixd=sum(S.values())*1.05
# look-ahead limiter computed on the mix and applied identically to every stem (stems still sum to the limited master)
from scipy.ndimage import maximum_filter1d,uniform_filter1d
w=int(.006*SR);pk_=maximum_filter1d(np.abs(mixd).max(1),2*w+1);gr=np.minimum(1,.84/np.maximum(pk_,1e-6));gr=uniform_filter1d(-maximum_filter1d(-gr,int(.03*SR)),w);k=(1.05*gr*np.minimum(1,T/.012))[:,None];pkv=np.abs(sum(S.values())*k).max()
for n,x in S.items(): wavfile.write(OUT+n+'.wav',SR,(np.clip(x*k,-1,1)*32767).astype(np.int16))
m2=sum(S.values())*k;print('peak',pkv,'min gain',gr.min());[print(i,round(20*math.log10(np.std(m2[i*SR:(i+1)*SR])),1)) for i in range(10)];[print(n,round(20*math.log10(np.std(x*k)+1e-9),1)) for n,x in S.items()]
