"""Interpolates the storm plates to every frame (optical flow), adds rain-curtain haze + local contrast. -> cache/plates/%04d.exr"""
import os,sys,numpy as np,cv2,OpenEXR,exr,shots,vortex
from numba import njit
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT=ROOT+'/cache/plates/'; os.makedirs(OUT,exist_ok=True)
HZ=np.array([.150,.166,.160],np.float32)
VEIL={1:.40,2:.27,3:.17,4:.16,5:.06}      # how rain-wrapped the vortex is
def raw(f):
    im=exr.read(f'{ROOT}/renders/volume/{f:04d}.exr')[...,:3]; h=im.sum((1,2))>0; last=np.where(h)[0].max()-2; im[last:]=0; return im,last
def load(f,s):
    a,b=shots.SHOTS[s]
    p=f'{ROOT}/renders/volume/{f:04d}.exr'
    if os.path.exists(p): return raw(f)
    A,l=raw(f-1);B,_=raw(f+1); g=lambda x:(np.clip(x.mean(-1)*1.9,0,1)**.45*255).astype('u1'); ga,gb=g(A),g(B)
    D=cv2.DISOpticalFlow_create(1); D.setFinestScale(1); ab=cv2.GaussianBlur(D.calc(ga,gb,None),(0,0),4);ba=cv2.GaussianBlur(D.calc(gb,ga,None),(0,0),4)
    H,W=ga.shape;X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(H,dtype='f'))
    w=lambda I,F:cv2.remap(I,X-F[...,0]*.5,Y-F[...,1]*.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    M=.5*(w(A,ab)+w(B,ba)); M[l-2:]=A[l-2:]; return np.maximum(M,0),l
@njit(fastmath=True)
def curtain(H,W,t,seed):
    """broad slanted rain shafts, no lattice alignment"""
    o=np.zeros((H,W),np.float32)
    for j in range(H):
        for i in range(W):
            X=i/W;Y=j/H; u=X*1.9-Y*.85+t*.10; v=Y*.9+X*.35-t*.22; a=u*.866-v*.12; b=v*.30+u*.10
            w=vortex.fbm(a*1.7+seed*7,b*2.+3,seed+t*.05,3); o[j,i]=.78*vortex.fbm(a*2.6+seed*7+w,b*1.6+w*.6,seed+t*.08,3)+.22*vortex.fbm(a*7+seed*3+w*2,b*2.2-t*.5,seed*2.,2)
    return cv_blur(o)
@njit
def cv_blur(o): return o
def process(f):
    s=shots.shot_of(f); im,l=load(f,s); H,W=im.shape[:2]; t=(f-shots.SHOTS[s][0])/30
    im[l:]=im[l-1]  # extend below horizon
    im=cv2.bilateralFilter(im.astype('f'),5,.012,1.6)
    lum=im.mean(-1); bl=cv2.GaussianBlur(lum,(0,0),16); k=(1+{1:.35,2:.5,3:.6,4:.75,5:1.35}[s]*np.clip((lum-bl)/(bl+.02),-.5,.5)); im*=k[...,None]
    c=cv2.GaussianBlur(curtain(H,W,t,float(s)),(0,0),3); y=np.arange(H)/l
    v=VEIL[s]*np.clip((c-.36)/.26,0,1.15)*(.16+.95*np.clip(y,0,1)**1.6)[:,None]
    hz=np.clip((y-.90)/.10,0,1)**1.5*(.55 if s<3 else .35); v=1-(1-np.clip(v,0,.8))*(1-hz[:,None])
    im=im*(1-v[...,None])+HZ*(.62+.5*c[...,None])*v[...,None]
    OpenEXR.File({'type':OpenEXR.scanlineimage,'compression':OpenEXR.ZIP_COMPRESSION},{'RGB':im.astype(np.float16)}).write(f'{OUT}{f:04d}.exr')
if __name__=='__main__':
    cv2.setNumThreads(2)
    for f in range(*map(int,sys.argv[1:4])): process(f)
