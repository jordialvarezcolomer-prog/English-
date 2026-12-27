"""Scene 1 sound: narration + ambience/effects ducked under the voice. Writes cache/hook_mix.wav, cache/hook_ambience.wav (no voice)"""
import subprocess,numpy as np,math
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,uniform_filter1d
SR=48000;D=9.6;N=int(SR*D);T=np.arange(N)/SR
def load(n):
    r=subprocess.run(['ffmpeg','-v','error','-i',f'audio/{n}.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout;return np.frombuffer(r,np.float32).reshape(-1,2).copy()
norm=lambda x,db:x*10**(db/20)/max(np.sqrt((x**2).mean()),1e-6)
env=lambda *p:np.interp(T,[a for a,_ in p],[b for _,b in p])[:,None]
def onset(x):   # loudest 30 ms
    e=uniform_filter1d((x**2).mean(1),int(.03*SR));return int(e.argmax())
def put(x,at,src=0,ln=None,g=1.,fi=.01,fo=.12):
    o=np.zeros((N,2),np.float32);x=x[max(src,0):];x=x[:int(ln*SR)] if ln else x;i=int(at*SR);x=x[max(-i,0):];i=max(i,0);x=x[:N-i].copy();n=len(x);a,b=int(fi*SR),int(fo*SR);x[:a]*=np.linspace(0,1,a)[:,None];x[-b:]*=np.linspace(1,0,b)[:,None];o[i:i+n]=x*g;return o
v=load('narration')[:N];v=np.pad(v,((0,N-len(v)),(0,0)));v=sosfilt(butter(2,75,'high',fs=SR,output='sos'),v,axis=0);v=norm(v,-17)
roar=norm(load('roar_elevenlabs'),-19);roof=norm(load('roof_elevenlabs'),-17);car=norm(load('car_elevenlabs'),-17);field=norm(load('field_elevenlabs'),-31)
print('peaks at s: roof %.2f car %.2f'%(onset(roof)/SR,onset(car)/SR))
A=put(roar,0,int(6*SR),7.55,fo=.02)*env((0,.8),(1.1,.75),(2.35,.8),(2.45,1.35),(3.4,1.2),(3.6,.8),(5.8,.95),(5.95,.40),(7.3,.32),(9.6,.0))
A+=put(roof,0,onset(roof)-int(.42*SR),1.35)*1.15+put(roof,3.50,onset(roof)-int(.12*SR),1.0)*1.0+put(roof,5.13,int(2.2*SR),.95)*.9
A+=put(car,1.05,max(onset(car)-int(1.15*SR),0),1.5)*.55+put(car,4.22,onset(car)-int(.30*SR),.95)*1.1
sub=np.zeros(N)                     # low hits on the cuts
for c,g in((0,.8),(2.40,1.),(3.55,.7),(4.27,.7),(5.13,.7),(5.90,1.2)): u=T-c;sub+=g*(u>0)*np.sin(2*np.pi*(38*u+14*(1-np.exp(-u*9))/9*4))*np.exp(-np.maximum(u,0)*5.)*np.minimum(1,np.maximum(u,0)*400)
A+=(sub*.20)[:,None]
A*=env((0,1),(7.38,1),(7.42,.0),(9.6,0))      # hard cut to silence
A+=put(field,7.42,int(2*SR),2.18,fi=.12,fo=.02)
vv=uniform_filter1d(maximum_filter1d(np.abs(v).max(1),int(.12*SR)),int(.10*SR));duck=1-.60*np.clip(vv/.16,0,1)
def lim(x): p=maximum_filter1d(np.abs(x).max(1),601);g=np.minimum(1,.84/np.maximum(p,1e-6));return x*uniform_filter1d(g,301)[:,None]
def forward(x,gain=1.05*10**(7/20),thr=.52):   # narrator louder, peaks held 2:1 so the limiter does not pump the storm
    x=x*gain;p=uniform_filter1d(maximum_filter1d(np.abs(x).max(1),961),481);return x*np.minimum(1,np.sqrt(thr/np.maximum(p,1e-6)))[:,None]
M=lim(forward(v)+A*duck[:,None]*.62)
for n,x in(('hook_mix',M),('hook_ambience',lim(A))): wavfile.write(f'cache/{n}.wav',SR,(np.clip(x,-1,1)*32767).astype('i2'))
rms=lambda x:20*math.log10(np.sqrt((x**2).mean())+1e-9);print('voice %.1f  ambience under voice %.1f  silence part %.1f  peak %.2f'%(rms(v[:int(7.3*SR)]),rms((A*duck[:,None]*.62)[:int(7.3*SR)]),rms(A[int(7.6*SR):]),np.abs(M).max()))
