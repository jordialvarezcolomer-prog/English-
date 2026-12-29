"""Renders one frame and adds ink lines. Output PNG (RGBA or over a flat colour)."""
import numpy as np,cv2,os
def shot(out,bg=(.80,.83,.88),scale=.5):
    import bpy;s=bpy.context.scene;s.render.filepath=os.path.abspath(out)+'.exr';s.render.use_file_extension=False;bpy.ops.render.render(write_still=True);P=passes(out+'.exr');im=compose(P,bg,scale);cv2.imwrite(out+'.png',im);return im
def passes(p):
    import OpenEXR
    with OpenEXR.File(p,separate_channels=True) as f: return {k:np.asarray(v.pixels,np.float32) for q in f.parts for k,v in q.channels.items()}
def g(D,*keys):
    for k in D:
        if all(x in k for x in keys): return D[k]
    raise KeyError((keys,list(D)))
def compose(D,bg,scale):
    A=g(D,'Combined.A');rgb=np.stack([g(D,'Combined.'+c) for c in 'RGB'],-1);pid=g(D,'pid');N=np.stack([g(D,'nrm.'+c) for c in ('R','G','B')],-1);Z=np.minimum(g(D,'Depth'),1e3)
    e=np.zeros_like(A);H=A.shape[0]/2560
    def pair(f):
        o=np.zeros_like(A)
        for dy,dx in ((0,1),(1,0),(1,1),(1,-1)): d=f(np.roll(pid,(dy,dx),(0,1)),np.roll(N,(dy,dx),(0,1)),np.roll(Z,(dy,dx),(0,1)),np.roll(A,(dy,dx),(0,1)));o=np.maximum(o,d)
        return o
    solid=pair(lambda p,n,z,a:np.maximum(np.abs(a-A)>.3,np.maximum((np.abs(p-pid)>.4)*.9,(np.abs(z-Z)>.012*np.minimum(z,Z)+.012)*1.)))
    crease=pair(lambda p,n,z,a:np.clip((.72-(n*N).sum(-1))/.35,0,1)*(np.minimum(A,a)>.5))
    r=max(1,int(round(3.2*H*2)));solid=cv2.GaussianBlur(cv2.dilate(solid.astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r))),(0,0),.8);e=np.clip(np.maximum(solid,cv2.GaussianBlur(crease.astype(np.float32),(0,0),.8)*.8),0,1)[...,None]
    b=np.array(bg)[None,None]**2.2;c=rgb+b*(1-A[...,None]);c=c*(1-e)+np.array([.018,.012,.022])*e;c=np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-6,1)**(1/2.4)-.055)
    if scale!=1: c=cv2.resize(c,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    return (np.clip(c[...,::-1],0,1)*255+.5).astype(np.uint8)
