"""Tornado density + baked lighting fields (numba). Written to OpenVDB and rendered by Cycles as a true volume."""
import numpy as np, math
from numba import njit, prange
@njit(inline='always',fastmath=True)
def h3(x,y,z):
    n=(x*374761393+y*668265263+z*2147483647+(x^(y*31))*1274126177)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    return ((n^(n>>16))&0xffff)/65535.0
@njit(inline='always',fastmath=True)
def vn(x,y,z,px=0,pz=0):
    xi=math.floor(x);yi=math.floor(y);zi=math.floor(z)
    fx=x-xi;fy=y-yi;fz=z-zi
    fx=fx*fx*fx*(fx*(fx*6-15)+10);fy=fy*fy*fy*(fy*(fy*6-15)+10);fz=fz*fz*fz*(fz*(fz*6-15)+10)
    x0=int(xi);y0=int(yi);z0=int(zi);x1=x0+1;y1=y0+1;z1=z0+1
    if px>0: x0%=px;x1%=px
    if pz>0: z0%=pz;z1%=pz
    a=h3(x0,y0,z0)*(1-fx)+h3(x1,y0,z0)*fx; b=h3(x0,y1,z0)*(1-fx)+h3(x1,y1,z0)*fx
    c=h3(x0,y0,z1)*(1-fx)+h3(x1,y0,z1)*fx; d=h3(x0,y1,z1)*(1-fx)+h3(x1,y1,z1)*fx
    return (a*(1-fy)+b*fy)*(1-fz)+(c*(1-fy)+d*fy)*fz
@njit(inline='always',fastmath=True)
def fbm(x,y,z,o):
    v=0.;a=.5;s=0.
    for i in range(o):
        v+=a*vn(x,y,z);s+=a;a*=.52;x=x*2.03+17.1;y=y*2.03+31.7;z=z*2.03+11.3
    return v/s
@njit(inline='always',fastmath=True)
def cyl(th,r,z,o,n0,pz0):
    """helical fbm: th in turns; one turn climbs pz0 cells, stays periodic"""
    v=0.;a=.5;s=0.;n=n0;pz=pz0;zz=z+th*pz0;rr=r
    for i in range(o):
        v+=a*vn(th*n,rr+i*7.3,zz,n,pz);s+=a;a*=.56;n*=2;pz*=2;zz*=2;rr*=2
    return v/s
@njit(inline='always',fastmath=True)
def ss(a,b,x):
    t=(x-a)/(b-a); t=0. if t<0 else (1. if t>1 else t); return t*t*(3-2*t)
@njit(parallel=True,fastmath=True,cache=True)
def field(nx,ny,nz,ox,oy,dx,dz,t,seed,rs,base):
    D=np.zeros((nx,ny,nz),np.float32); U=np.zeros((nx,ny,nz),np.float32)
    for k in prange(nz):
        z=(k+.5)*dz; zn=z/base
        cx=38*math.sin(zn*2.6+seed)*(1-zn*.3)+14*math.sin(zn*6+seed*2+t*.35)+(zn*70-20)
        cy=30*math.sin(zn*2.2+seed*1.7)
        R=rs*(92+48*zn+50*zn**2+620*max(0.,zn-.58)**1.8)
        R*=1+.10*math.sin(zn*9+seed*3+t*.5)
        for i in range(nx):
            x=ox+(i+.5)*dx-cx
            for j in range(ny):
                y=oy+(j+.5)*dx-cy
                r=math.sqrt(x*x+y*y)
                if r>720: continue
                th=math.atan2(y,x)/(2*math.pi)
                d=0.;dust=0.
                if r<R*2.1+60:
                    # layers of the vortex rotate at different speeds (counter-clockwise)
                    w1=t*.095*(1.15-.35*zn); w2=t*.062; w3=t*.150
                    a=cyl(th-w1+5,r/70+seed*9,z/44-t*.16,5,5,6)
                    b=cyl(th-w2+5,r/110+seed*5+40,z/75-t*.06,3,3,4)
                    e=cyl(th-w3+5,r/38+seed*3+80,z/20-t*.35,4,9,14)
                    q=r/(R*(.66+.42*b+.38*(a-.5)+.16*(e-.5)))
                    core=1-ss(.72,1.10,q)
                    sheath=(1-ss(.9,1.75,q))*ss(.50,.74,.6*a+.4*b)*.30
                    d=core*(.25+1.5*a*a+.7*e)+sheath
                # debris field at the ground
                Rd=rs*(225-.42*z)
                if z<230 and r<Rd*1.9:
                    wd=t*.075; ca=math.cos(wd*6.283);sa=math.sin(wd*6.283)
                    X=x*ca+y*sa;Y=-x*sa+y*ca
                    w=fbm(X/95+seed,Y/95,z/80-t*.12,3)
                    f=fbm(X/46+w*1.6+seed*3,Y/46+w*1.6,z/40-t*.32,5)
                    hgt=1.1*(30+120*w*w*1.6)*(1.12-.55*r/(Rd*1.3))
                    g=(1-ss(.55,1.35,r/(Rd*(.55+.9*w))))*(1-ss(.45,1.15,z/max(hgt,8.)))
                    g*=ss(.30,.62,f)*1.35+.10
                    d+=g; dust=min(1.,g*1.6)
                dust=max(dust,.85*(1-ss(.05,.50,zn+.25*(.5-vn(x/60+3,y/60+9,z/70)))))
                # wall cloud / ragged storm base, slow rotation
                if zn>.70:
                    wr=t*.020*(1.6-min(1.5,r/480)); ca=math.cos(wr*6.283);sa=math.sin(wr*6.283)
                    X=x*ca+y*sa;Y=-x*sa+y*ca
                    w=fbm(X/210+seed*2,Y/210,zn*2,3)
                    f=fbm(X/88+w*1.8,Y/88+w*1.8,z/66-t*.03+seed,5)
                    low=1.0-.17*math.exp(-(r/300)**2)-.34*(w-.45)-.34*(f-.5)
                    g=ss(low,low+.13,zn)*(1-ss(250,690,r+160*(f-.5)))**1.3
                    d=max(d,g*(.55+.7*f)); dust*=(1-g)
                d*=(1-ss(1.0,1.115,zn))*(1-ss(560,715,r)); D[i,j,k]=d; U[i,j,k]=dust
    return D,U
def shade(D,dx,dz,light=(-1,-.35)):
    """baked lighting: overcast ambient occlusion (2 radii) + soft key from the brighter horizon gap"""
    import cv2
    from scipy.ndimage import gaussian_filter
    def bl(A,s): return gaussian_filter(A,s,truncate=2.2)
    a1=bl(D,1.4); s=D[::2,::2,::2]; 
    a2=bl(np.ascontiguousarray(s),4.0); 
    def up(a): 
        a=a.repeat(2,0).repeat(2,1).repeat(2,2); p=[max(0,D.shape[i]-a.shape[i]) for i in range(3)]
        a=np.pad(a,[(0,q) for q in p],mode='edge')[:D.shape[0],:D.shape[1],:D.shape[2]]; return a
    # key light transmittance marching from -x (left) on half grid, blurred progressively = soft source
    T=np.zeros_like(s); acc=np.zeros(s.shape[1:],np.float32)
    for i in range(s.shape[0]):
        T[i]=np.exp(-acc*.055*2*dx/3); acc=cv2.GaussianBlur(acc+s[i],(5,5),1.1)
    # front light (toward camera, -y)
    F=np.zeros_like(s); acc=np.zeros((s.shape[0],s.shape[2]),np.float32)
    for j in range(s.shape[1]):
        F[:,j]=np.exp(-acc*.050*2*dx/3); acc=cv2.GaussianBlur(acc+s[:,j],(5,5),1.1)
    L=.30*np.exp(-1.5*a1)+.16*np.exp(-1.6*up(a2))
    kk=up(T); ff=up(F)
    return (L+.62*kk*np.exp(-.7*a1)+.26*ff*np.exp(-.7*a1)).astype(np.float32)
