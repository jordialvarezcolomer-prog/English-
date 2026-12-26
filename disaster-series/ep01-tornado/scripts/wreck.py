"""Timber buildings made of real boards, panels, rafters and shingles that a wind front takes apart.
Every piece is a rigid box: one merged mesh per building, vertex positions + velocity (motion blur) written each frame."""
import bpy,math,numpy as np
from world import NT,mat,pbr,bump,new_mesh
def _rest(q): return q.n('ShaderNodeAttribute',attribute_name='rest').outputs['Vector']
def _tone(q): return q.n('ShaderNodeAttribute',attribute_name='tone').outputs['Fac']
def grain(q,P,c0,c1,sc=(1.2,14.,14.)):
    n=q.noise(q.n('ShaderNodeMapping',{0:P,3:sc}).outputs[0],3.,6,.68); return n,q.ramp(n,(.30,c0),(.72,c1))
def m_clap(q):   # weathered white paint, flaking to grey wood
    P=_rest(q); n,w=grain(q,P,(.05,.043,.036),(.13,.115,.10)); fl=q.ramp(q.noise(P,2.6,7,.74),(.56,0.),(.63,1.)); dirt=q.noise(P,.9,4)
    c=q.mix(q.m('MULTIPLY',dirt,.55),(.52,.53,.50,1),(.22,.215,.19,1)); c=q.mix(fl,c,w); t=q.m('ADD',.72,q.m('MULTIPLY',_tone(q),.45))
    c=q.n('ShaderNodeHueSaturation',{'Value':t,'Color':c}).outputs[0]; return pbr(q,c,.46,Normal=bump(q,q.m('ADD',n,q.m('MULTIPLY',fl,-.6)),.55,.004))
def m_raw(q):
    P=_rest(q); n,c=grain(q,P,(.16,.105,.058),(.36,.255,.15)); c=q.n('ShaderNodeHueSaturation',{'Value':q.m('ADD',.55,q.m('MULTIPLY',_tone(q),.7)),'Color':c}).outputs[0]; return pbr(q,c,.62,Normal=bump(q,n,.5,.004))
def m_shingle(q):
    P=_rest(q); v=q.n('ShaderNodeTexVoronoi',{'Vector':P,'Scale':160}); n=q.noise(P,1.4,5); tb=q.noise(q.n('ShaderNodeMapping',{0:P,3:(3.3,.01,.01)}).outputs[0],1.,0)
    c=q.mix(n,(.030,.031,.033,1),(.085,.084,.080,1)); c=q.mix(.35,c,v.outputs[1]); c=q.n('ShaderNodeHueSaturation',{'Saturation':.12,'Value':q.m('ADD',.35,q.m('ADD',q.m('MULTIPLY',_tone(q),.5),q.m('MULTIPLY',tb,.4))),'Color':c}).outputs[0]
    return pbr(q,c,.55,Normal=bump(q,v.outputs[0],.6,.004))
def m_plaster(q):
    P=_rest(q); n=q.noise(P,1.1,6,.7); st=q.ramp(q.noise(q.n('ShaderNodeMapping',{0:P,3:(3.,3.,.5)}).outputs[0],1.2,5),(.5,0.),(.75,.6)); c=q.mix(n,(.42,.40,.34,1),(.30,.285,.235,1)); c=q.mix(st,c,(.17,.14,.095,1)); return pbr(q,c,.8,Normal=bump(q,q.noise(P,60,3),.15,.002))
def m_trim(q): P=_rest(q); return pbr(q,q.mix(q.noise(P,4,5),(.50,.50,.48,1),(.30,.29,.27,1)),.42)
def m_pane(q): return pbr(q,(.012,.014,.015),.05,Specular_IOR_Level=.8)
def m_brick(q):
    P=_rest(q); b=q.n('ShaderNodeTexBrick',{'Vector':q.n('ShaderNodeMapping',{0:P,2:(math.pi/2,0,0)}).outputs[0],'Color1':(.16,.050,.032,1),'Color2':(.10,.036,.026,1),'Mortar':(.20,.19,.17,1),'Scale':4.6}); return pbr(q,b.outputs[0],.8,Normal=bump(q,b.outputs[1],-.5,.01))
def m_fluff(q): P=_rest(q); return pbr(q,q.mix(q.noise(P,30,4),(.50,.28,.27,1),(.40,.20,.18,1)),.95,Normal=bump(q,q.noise(P,45,5,.8),1.,.03))
def m_conc(q):
    P=_rest(q); n=q.noise(P,1.3,8,.72); return pbr(q,q.ramp(n,(.35,(.085,.084,.080)),(.68,(.21,.205,.19))),q.ramp(q.noise(P,.8,3),(.42,.12),(.58,.6)),Normal=bump(q,q.noise(P,24,6,.7),.35,.01))
def m_shard(q): return q.n('ShaderNodeMixShader',{0:.28,1:q.n('ShaderNodeBsdfTransparent',{0:(.80,.90,.88,1)}).outputs[0],2:q.n('ShaderNodeBsdfGlossy',{0:(.9,1,1,1),1:.03}).outputs[0]}).outputs[0]
MATS=[('Clap',m_clap),('RawWood',m_raw),('Shingle',m_shingle),('Plaster',m_plaster),('Trim',m_trim),('Pane',m_pane),('Brick',m_brick),('Fluff',m_fluff),('Concrete',m_conc),('Shard',m_shard)]
CL,RW,SH,PL,TR,PN,BR,FL,CO,GL=range(10)
def rotm(ax,an):
    """axis-angle -> matrices, vectorised"""
    ax=ax/np.maximum(np.linalg.norm(ax,axis=1,keepdims=True),1e-9);c=np.cos(an);s=np.sin(an);x,y,z=ax.T;C=1-c
    return np.stack([np.stack([c+x*x*C,x*y*C-z*s,x*z*C+y*s],-1),np.stack([y*x*C+z*s,c+y*y*C,y*z*C-x*s],-1),np.stack([z*x*C-y*s,z*y*C+x*s,c+z*z*C],-1)],1)
class Wreck:
    def __init__(s,seed=0): s.r=np.random.RandomState(seed);s.B=[]          # center, dims, R, mat, chunk
    def box(s,c,d,m,R=None,ch=-1): s.B.append((np.asarray(c,float),np.asarray(d,float),np.eye(3) if R is None else R,m,ch))
    def finish(s,name,col,origin=(0,0,0),yaw=0.):
        B=s.B;n=len(B);s.c=np.array([b[0] for b in B]);d=np.array([b[1] for b in B]);R=np.array([b[2] for b in B]);s.m=np.array([b[3] for b in B]);s.ch=np.array([b[4] for b in B]);r=s.r
        q=np.array([(a,b,c) for a in(-.5,.5) for b in(-.5,.5) for c in(-.5,.5)]); L=q[None]*d[:,None]; s.local=np.einsum('nij,nkj->nki',R,L)
        # splintered ends: jitter the end vertices of long boards
        lg=d.max(1)/np.maximum(np.sort(d,1)[:,1],1e-3)>4; k=d.argmax(1)
        jit=r.uniform(-.10,.10,(n,8))*lg[:,None]*np.where(np.isin(s.m,(CL,RW)),1,0)[:,None]; e=np.zeros((n,3));e[np.arange(n),k]=1; s.jit=np.einsum('nij,nj->ni',R,e)[:,None]*jit[...,None]
        cy,sy=math.cos(yaw),math.sin(yaw);s.Rw=np.array([[cy,-sy,0],[sy,cy,0],[0,0,1.]]);s.o=np.array(origin,float); s.local=s.local@s.Rw.T; s.jit=s.jit@s.Rw.T; s.c=s.c@s.Rw.T+s.o
        F=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); FF=(F[None]+np.arange(n)[:,None,None]*8).reshape(-1,4)
        me=new_mesh(name,(s.c[:,None]+s.local).reshape(-1,3),FF,mats=[mat(a,f) for a,f in MATS],mi=np.repeat(s.m,6),smooth=False)
        # rest coordinates with the long side on X: grain follows the board
        od=np.argsort(-d,1); rs=np.take_along_axis(L,od[:,None].repeat(8,1),2)+r.uniform(0,60,(n,1,3))
        big=np.isin(s.m,(PL,BR,CO)); rs[big]=(L+np.array([b[0] for b in B])[:,None])[big]
        a=me.attributes.new('rest','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',rs.astype('f').ravel()); a=me.attributes.new('tone','FLOAT','POINT');a.data.foreach_set('value',np.repeat(r.rand(n),8).astype('f')); me.attributes.new('velocity','FLOAT_VECTOR','POINT')
        s.ob=bpy.data.objects.new(name,me);col.objects.link(s.ob);s.n=n;s.tr=np.full(n,1e9);s.dyn();return s
    def dyn(s,wind=(-30,-9,9),spread=.35,k=(1.6,4.2),spin=9.,loose=.42):
        """wind: carrying velocity m/s; k: how fast a piece picks it up; loose: share of pieces that leave their chunk"""
        r=s.r;n=s.n;W=np.array(wind,float);sp=np.linalg.norm(W)
        s.U=W+r.normal(0,1,(n,3))*sp*spread*np.array([.8,.8,.75]);s.k=r.uniform(*k,n)*np.where(np.isin(s.m,(FL,SH)),1.5,1.);s.ax=r.randn(n,3);s.w=r.uniform(.3,1.,n)*spin*np.sign(r.randn(n));s.p=s.c.copy();s.loose=(r.rand(n)<loose)|(s.ch<0)
        for c in np.unique(s.ch[~s.loose]):
            g=np.where((s.ch==c)&~s.loose)[0];j=g[0];s.U[g]=s.U[j];s.k[g]=s.k[j]*.8;s.ax[g]=s.ax[j];s.w[g]=s.w[j]*.55;s.p[g]=s.c[g].mean(0)
        return s
    def release(s,fn,jitter=.10,hold=None):
        """fn(centres)->time; pieces of a chunk leave together, loose ones a bit around it"""
        T=fn(s.c)+s.r.uniform(-1,1,s.n)*jitter
        for c in np.unique(s.ch[~s.loose]): g=np.where((s.ch==c)&~s.loose)[0];T[g]=T[g].min()
        if hold is not None: T[hold]=1e9
        s.tr=T;return s
    def pose(s,t):
        u=np.maximum(t-s.tr,0);k=s.k;e=(1-np.exp(-k*u))/k;D=s.U*(u-e)[:,None]; D[:,2]-=2.2*u*u*(1-np.exp(-u*2))
        an=s.w*(u-(1-np.exp(-3*u))/3);R=rotm(s.ax,an)
        pre=np.clip(1-(s.tr-t)/.45,0,1)*(u<=0); h=np.sin(t*np.array([71,83,97.])[None]+s.p*np.array([3.1,2.3,1.7]))*(.018*pre)[:,None]
        rel=(s.c-s.p)[:,None]+s.local+s.jit*(u>0)[:,None,None]; V=np.einsum('nij,nkj->nki',R,rel)+(s.p+D+h)[:,None]
        lo=V[...,2].min(1);V[...,2]+=np.maximum(s.floor-lo,0)[:,None]*(u>0)[:,None]; return V
    floor=.04
    def set(s,t):
        V=s.pose(t);v=(s.pose(t+.004)-s.pose(t-.004))/.008;me=s.ob.data
        me.vertices.foreach_set('co',V.astype('f').ravel());me.attributes['velocity'].data.foreach_set('vector',v.astype('f').ravel());me.update();s.ob.update_tag()
def wall(W,o,u,L,h,holes=(),out=None,base=.55,wid=0,inner=True):
    """clapboard wall: origin o, unit direction u along the wall, length L, height h (float or fn(x)); holes=(x0,x1,z0,z1)"""
    r=W.r;u=np.array(u,float);n=np.array([u[1],-u[0],0.]);z=np.array([0,0,1.]);hf=h if callable(h) else(lambda x:h); R=np.stack([u,n,z],1); o=np.array(o,float)
    chunk=lambda x,zz: wid*1000+int(x//1.9)*20+int(zz//1.7); top=max(hf(x) for x in np.linspace(0,L,21)); rows=int(top/.165)
    tl=math.radians(7);Rt=R@np.array([[1,0,0],[0,math.cos(tl),-math.sin(tl)],[0,math.sin(tl),math.cos(tl)]])
    for i in range(rows):
        zc=(i+.5)*.165; xs=[x for x in np.linspace(0,L,161) if hf(x)>=zc]
        if len(xs)<2: continue
        iv=[(xs[0],xs[-1])]
        for a,b,c,d in holes:
            if c<zc<d: iv=[p for x0,x1 in iv for p in((x0,min(x1,a)),(max(x0,b),x1)) if p[1]-p[0]>.05]
        for x0,x1 in iv:
            x=x0
            while x<x1-.02:
                l=min(r.uniform(1.4,3.4),x1-x); l=x1-x if x1-x-l<.4 else l; W.box(o+u*(x+l/2)+z*(base+zc)+n*.030,(l-.004,.016,.178),CL,Rt,chunk(x+l/2,zc)); x+=l
    nx=int(L/.95)+1;nz=int(top/1.15)+1       # sheathing, plaster and insulation panels behind the boards
    for i in range(nx):
        for j in range(nz):
            xa,xb=i*L/nx,(i+1)*L/nx;za,zb=j*top/nz,(j+1)*top/nz;xm,zm=(xa+xb)/2,(za+zb)/2
            if hf(xm)<zm or any(a<xm<b and c<zm<d for a,b,c,d in holes): continue
            zb=min(zb,hf(xm)); c=o+u*xm+z*(base+(za+zb)/2); W.box(c+n*.006,(xb-xa-.006,.014,zb-za-.006),RW,R,chunk(xm,zm))
            if inner: W.box(c-n*.125,(xb-xa-.002,.014,zb-za-.002),PL,R,chunk(xm,zm)); (r.rand()<.5) and W.box(c-n*.06,(.40,.09,(zb-za)*.9),FL,R)
    for x in np.arange(.03,L,.42): (hf(x)>.3) and W.box(o+u*x+z*(base+hf(x)/2)-n*.055,(.045,.095,hf(x)-.02),RW,R,-1 if r.rand()<.5 else chunk(x,1))
    for a,b,c,d in holes:
        w,hh=b-a,d-c;cc=o+u*(a+b)/2+z*(base+(c+d)/2);ch=chunk((a+b)/2,(c+d)/2)
        for dx,dz,dd in((-w/2,0,(.11,.05,hh+.2)),(w/2,0,(.11,.05,hh+.2)),(0,-hh/2,(w+.3,.09,.07)),(0,hh/2,(w+.2,.05,.13)),(0,0,(w,.035,.045)),(0,0,(.025,.03,hh))): W.box(cc+u*dx+z*dz+n*.055,dd,TR,R,ch)
        m=4
        for i in range(m):
            for j in range(m): W.box(cc+u*((i+.5)/m-.5)*w+z*((j+.5)/m-.5)*hh+n*.012,(w/m,.004,hh/m),PN,R)
def roof(W,x0,x1,y0,y1,z,rise,over=.45,wid=50,inner=False,axis='x'):
    """gable roof, ridge along x: rafters, sheathing boards, shingle courses"""
    r=W.r;ym=(y0+y1)/2;hw=(y1-y0)/2+over;sl=math.hypot(hw,rise*(hw/((y1-y0)/2)));an=math.atan2(rise,(y1-y0)/2);X0,X1=x0-over,x1+over;ch=lambda x,s,sd:(wid+sd)*1000+int((x-X0)//1.9)*20+int(s//1.6)
    for sd in(0,1):
        sg=-1 if sd==0 else 1; ca,sa=math.cos(an),math.sin(an); d=np.array([0,sg*ca,-sa]);n=np.array([0,sg*sa,ca]);R=np.stack([[1.,0,0],d,n],1); top=np.array([0,ym,z+rise])
        if np.linalg.det(R)<0: R=np.stack([[-1.,0,0],d,n],1)
        for x in np.arange(X0+.05,X1,.6): W.box(top+np.array([x,0,0])+d*sl/2-n*.08,(.045,sl,.14),RW,R,-1 if r.rand()<.4 else ch(x,sl/2,sd))
        m=int(sl/.24)
        for i in range(m):
            s=(i+.5)*sl/m;x=X0
            while x<X1-.02:
                l=min(r.uniform(1.6,3.6),X1-x);l=X1-x if X1-x-l<.5 else l; W.box(top+np.array([x+l/2,0,0])+d*s,(l-.006,sl/m-.008,.02),RW,R,ch(x+l/2,s,sd));x+=l
        m=int(sl/.20);tl=math.radians(3);Rt=R@np.array([[1,0,0],[0,math.cos(tl),-math.sin(tl)],[0,math.sin(tl),math.cos(tl)]])
        if not inner:
            for i in range(m):
                s=(i+.5)*sl/m;x=X0-r.uniform(0,.5)
                while x<X1-.02:
                    a=max(x,X0);b=min(x+r.uniform(.85,1.05),X1); b-a>.05 and W.box(top+np.array([(a+b)/2,0,0])+d*s+n*.022,(b-a-.006,sl/m*1.35,.008),SH,Rt,ch((a+b)/2,s,sd));x+=1.
    if not inner: W.box((( X0+X1)/2,ym,z+rise+.03),(X1-X0,.24,.03),SH,None,wid*1000+999)
def farmhouse(seed,col,origin,yaw=0.,w=9.,d=7.4,h=5.3,rise=2.9,porch=True):
    """two-storey American farmhouse, front faces -y"""
    W=Wreck(seed);b=.55
    win=lambda x,z,ww=.95,hh=1.45:(x-ww/2,x+ww/2,z,z+hh)
    f=[win(1.5,.75),win(w-1.5,.75),win(1.5,3.35),win(w/2,3.35),win(w-1.5,3.35),(w/2-.5,w/2+.5,.02,2.15)]; sd=[win(1.7,.75),win(d-1.7,.75),win(1.7,3.35),win(d-1.7,3.35)]
    g=lambda x:h+rise*(1-abs(x-d/2)/(d/2)); x0,y0=-w/2,-d/2
    wall(W,(x0,y0,0),(1,0,0),w,h,f,wid=1);wall(W,(x0+w,y0,0),(0,1,0),d,g,sd+[win(d/2,h+.75,.7,1.)],wid=2);wall(W,(x0+w,y0+d,0),(-1,0,0),w,h,f[:5],wid=3);wall(W,(x0,y0+d,0),(0,-1,0),d,g,sd+[win(d/2,h+.75,.7,1.)],wid=4)
    roof(W,x0,x0+w,y0,y0+d,b+h,rise)
    for xx in(x0,x0+w):
        for yy in(y0,y0+d): W.box((xx+.02*np.sign(xx),yy+.02*np.sign(yy),b+h/2),(.14,.14,h),TR)
    for zf in(b,b+2.75):       # floors: joists + boards
        for x in np.arange(x0+.2,x0+w,.6): W.box((x,0,zf-.12),(.045,d-.3,.2),RW)
        for i in range(8): W.box((x0+(i+.5)*w/8,0,zf),(w/8-.01,d-.3,.025),RW)
    for i in range(4): W.box((x0+w*.36,y0+(i+.5)*d/4,b+1.35),(.1,d/4-.02,2.6),PL);W.box((x0+w*.62,y0+(i+.5)*d/4,b+4.1),(.1,d/4-.02,2.5),PL)
    for i in range(10): W.box((x0+w*.78,.7,b+h-.6+i*.42),(.75,.75,.40),BR,None,9000+i//3)
    if porch:
        pd=2.1
        for i in range(24): W.box((x0+(i+.5)*w/24,y0-pd/2,b-.03),(w/24-.012,pd,.03),RW,None,8000+i//5)
        for x in np.linspace(x0+.15,x0+w-.15,5): W.box((x,y0-pd+.12,b+1.25),(.13,.13,2.45),TR)
        an=math.radians(17);R=np.array([[1,0,0],[0,math.cos(an),-math.sin(an)],[0,math.sin(an),math.cos(an)]])
        for i in range(9):
            for j in range(3): c=(x0+(i+.5)*w/9,y0-pd/2-.05+(j-1)*.72,b+2.83+(j-1)*.21);W.box(c,(w/9-.01,.74,.03),RW,R,8100+i//2);W.box(np.array(c)+(0,0,.03),(w/9-.01,.76,.012),SH,R,8100+i//2)
        for i in range(3): W.box((0,y0-pd-.16-.28*i,b-.2-.16*i),(1.7,.30,.05),RW)
    for x in np.arange(x0,x0+w,.8): W.box((x+.4,y0+.1,b/2-.1),(.79,.25,b+.15),CO);W.box((x+.4,y0+d-.1,b/2-.1),(.79,.25,b+.15),CO)
    for y in np.arange(y0,y0+d-.2,.8): W.box((x0+.1,y+.4,b/2-.1),(.25,.79,b+.15),CO);W.box((x0+w-.1,y+.4,b/2-.1),(.25,.79,b+.15),CO)
    return W.finish('House',col,origin,yaw)
def attic(seed,col,origin,w=5.2,d=7.5,h=2.35,rise=2.0):
    """upstairs room under the bare roof, seen from inside. ridge along y (towards the storm)"""
    W=Wreck(seed);x0=-w/2
    wall_=lambda *a,**k:wall(W,*a,**k)
    g=lambda x:h+rise*(1-abs(x-w/2)/(w/2))
    # inside faces: plaster panels + studs come from wall(); origin order makes n point outwards
    wall_((x0+w,d,0),(-1,0,0),w,g,[(w/2-.55,w/2+.55,.85,2.15)],base=0.,wid=1);wall_((x0,d,0),(0,-1,0),d,h,[(1.2,2.3,.85,2.1)],base=0.,wid=2);wall_((x0+w,0,0),(0,1,0),d,h,[],base=0.,wid=3)
    A=Wreck(seed+1);roof(A,0,d,-w/2,w/2,h,rise,over=.3,wid=50)
    for c,dd,R,m,ch in A.B:     # rotate the gable so its ridge runs along +y
        Q=np.array([[0,-1,0],[1,0,0],[0,0,1.]]);W.B.append((Q@c,dd,Q@R,m,ch))
    W.box((0,d*.72,h+.05),(w,.09,.16),RW)            # tie beam
    for i in range(18): W.box((x0+(i+.5)*w/18,d/2,-.02),(w/18-.006,d,.03),RW)
    return W.finish('Attic',col,origin)
