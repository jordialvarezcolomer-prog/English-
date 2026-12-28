"""ambient sound of the 10 s test (no music, no narration) -> cache/ambience.wav"""
import subprocess,numpy as np,math
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,uniform_filter1d
SR=48000;D=10.;N=int(SR*D);T=np.arange(N)/SR;R=np.random.RandomState(4);C=[0,1.5,2.9,4.2,5.4,6.8,8.1,10.]
def load(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout;return np.frombuffer(r,np.float32).reshape(-1,2).copy()
bp=lambda x,a,b:sosfilt(butter(2,(a,b),'band',fs=SR,output='sos'),x,axis=0)
norm=lambda x,db:x*10**(db/20)/max(np.sqrt((x**2).mean()),1e-6)
def put(x,at,src=0.,ln=None,g=1.,fi=.01,fo=.12,rise=(1.,1.)):
    o=np.zeros((N,2),np.float32);x=x[int(src*SR):];x=x[:int(ln*SR)] if ln else x;i=int(at*SR);x=x[:N-i].copy();n=len(x);a,b=max(int(fi*SR),1),max(int(fo*SR),1);x[:a]*=np.linspace(0,1,a)[:,None];x[-b:]*=np.linspace(1,0,b)[:,None];o[i:i+n]=x*np.linspace(*rise,n)[:,None]*g;return o
bl=load('audio/blast_elevenlabs.mp3');bl/=np.abs(bl).max();av=load('audio/avalanche_elevenlabs.mp3');av=norm(av,-18);car=load('audio/car_elevenlabs.mp3');car=norm(car,-20)
roar=norm(load('../ep01-tornado/audio/roar_elevenlabs.mp3'),-20);house=norm(load('../ep01-tornado/audio/roof_elevenlabs.mp3'),-17);field=norm(load('../ep01-tornado/audio/field_elevenlabs.mp3'),-33);w=R.normal(size=(N,2)).astype('f4')
A=put(field,0,2.,.35,fo=.2)
A+=put(bl,.17,0,3.4,.95,fi=.001,fo=1.2)+put(np.tanh(w*2)*np.exp(-T*30)[:,None],.17,0,.2,.5,fi=.0005)          # the crack, then the boom
A+=put(bp(roar,30,900),1.5,6.,1.42,1.1)+put(bl,1.5,.1,1.4,.5,fi=.001)
A+=put(av,2.9,8.6,1.32,1.15,rise=(.8,1.2))+put(roar,2.9,8.,1.32,.45)                                          # screams + ash avalanche
cr=np.zeros((N,2),np.float32)                                                                                # lava: crackle, hiss, low burn
for t in 4.2+1.2*R.rand(260): i=int(t*SR);n=int(SR*R.uniform(.002,.016));e=R.normal(size=n)*np.exp(-np.linspace(0,6,n))*R.pareto(2.2)*.10;p=R.rand();cr[i:i+n]+=np.clip(e,-.6,.6)[:len(cr[i:i+n]),None]*np.array([1-p*.7,.3+p*.7])
A+=bp(cr,500,9000)*1.3+put(norm(bp(w,2500,9000),-31),4.2,0,1.22)+put(norm(bp(w,35,220),-20),4.2,1,1.22)
for t,f in((4.35,310),(4.72,205),(5.05,256)): u=np.maximum(T-t,0);A+=(.07*(T>t)*np.exp(-u*7)*sum(np.sin(2*np.pi*f*k*(u+.02*np.sin(9*u)))/k for k in(1,2.41,3.87)))[:,None]     # car metal
A+=put(av,5.4,12.,1.42,.95,rise=(.9,1.2))+put(house,5.80,.5,1.0,1.1)+put(bl,5.80,0,1.,.45,fi=.001)
A+=put(car,6.8,2.2,1.32,1.)+sum(put(bl,6.8+t,0,.9,g,fi=.001) for t,g in((.22,.55),(.55,.8),(.98,.65)))+sum(put(np.sin(2*np.pi*np.cumsum(np.linspace(2300,900,int(.22*SR)))/SR)[:,None]*np.ones((1,2),'f4'),6.8+t-.22,0,.22,.05,fi=.15,fo=.01) for t in(.24,.55,.98))
A+=put(av,8.1,11.,1.5,.8,rise=(.6,1.7),fo=.05)+put(roar,8.1,14.,1.5,.6,rise=(.5,1.6),fo=.05)+put(bp(av,25,190),9.5,12.,.5,1.7,fi=.03,fo=.4)       # swallowed: muffled
sub=sum(g*(T>c)*np.sin(2*np.pi*(36*np.maximum(T-c,0)+1.6*(1-np.exp(-np.maximum(T-c,0)*9))))*np.exp(-np.maximum(T-c,0)*4) for c,g in((.17,1.6),(1.5,.7),(2.9,.8),(4.2,.7),(5.8,1.),(8.1,.7),(9.52,1.3)));A+=(sub*.2)[:,None]
A*=np.interp(T,(0,9.75,10),(1,1,0))[:,None]
p=maximum_filter1d(np.abs(A*1.25).max(1),601);A=A*1.25*uniform_filter1d(np.minimum(1,.84/np.maximum(p,1e-6)),301)[:,None]
wavfile.write('cache/ambience.wav',SR,(np.clip(A,-1,1)*32767).astype('i2'))
for a,b in zip(C,C[1:]): x=A[int(a*SR):int(b*SR)];print('%.1f-%.1f  %.1f dB peak %.2f'%(a,b,20*math.log10(np.sqrt((x**2).mean())),np.abs(x).max()))
