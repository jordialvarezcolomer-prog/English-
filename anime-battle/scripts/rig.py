"""Armature, skinning, garments and hair helpers shared by both fighters."""
import bpy,math,numpy as np
from mathutils import Vector,Quaternion,Matrix
from scipy.spatial import cKDTree
import body as B
BN=list(B.W['weights']);NB=len(BN);W0=np.zeros((len(B.V0),NB),np.float32)
for j,b in enumerate(BN):
    for i,x in B.W['weights'][b]: W0[i,j]=x
W0/=W0.sum(1,keepdims=True)
def smooth(x,a,b): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def link(o): bpy.context.scene.collection.objects.link(o);return o
class Fighter:
    def __init__(s,mix,name):
        s.v=B.to_bl(B.shape(mix));bd=B.GV['body'];s.v[:,2]-=s.v[bd,2].min();s.H=s.v[bd,2].max();s.name=name;s.objs=[]
        a=bpy.data.armatures.new(name);s.arm=link(bpy.data.objects.new(name,a));bpy.context.view_layer.objects.active=s.arm;bpy.ops.object.mode_set(mode='EDIT')
        for b,e in B.RIG.items(): x=a.edit_bones.new(b);x.head=B.joint(s.v,e['head']);x.tail=B.joint(s.v,e['tail'])
        for b,e in B.RIG.items():
            if e['parent']: a.edit_bones[b].parent=a.edit_bones[e['parent']]
        bpy.ops.object.mode_set(mode='OBJECT');s.R={b.name:b.matrix_local.to_quaternion() for b in a.bones};s.J={b.name:np.array(b.head_local) for b in a.bones}
        for p in s.arm.pose.bones: p.rotation_mode='QUATERNION'
        s.arm.hide_render=True;s.tree=cKDTree(s.v[bd]);s.bd=bd
    def rot(s,b,*axang):
        """rotate a bone by successive (axis,degrees) given in character axes (rest orientation)"""
        q=Quaternion()
        for ax,d in axang: q=Quaternion(Vector(ax),math.radians(d))@q
        R=s.R[b];s.arm.pose.bones[b].rotation_quaternion=R.inverted()@q@R
    def faces(s,g,f=None):
        ii=np.where(B.G==g)[0]
        if f is None: return [B.F[i] for i in ii]
        c=np.array([s.v[B.F[i]].mean(0) for i in ii]);w=np.array([W0[B.F[i]].mean(0) for i in ii]);k=f(c,w);return [B.F[i] for i,o in zip(ii,k) if o]
    def nrm(s,F,v=None):
        v=s.v if v is None else v;n=np.zeros_like(v)
        for f in F: p=v[f];k=np.cross(p[2]-p[0],p[-1]-p[1]);n[f]+=k
        return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    def add(s,name,v,F,mat,w=None,sub=1,smoothf=True,thick=0.,mats=None,midx=None,crease=False):
        """w: (n,NB) weights, a bone name, or None = nearest body vertices"""
        v=np.asarray(v,float);u=np.unique(np.concatenate([np.asarray(f) for f in F]));ix=-np.ones(len(v),int);ix[u]=np.arange(len(u));me=bpy.data.meshes.new(name);me.from_pydata(v[u].tolist(),[],[[int(ix[i]) for i in f] for f in F])
        me.polygons.foreach_set('use_smooth',[smoothf]*len(me.polygons));o=link(bpy.data.objects.new(s.name+'_'+name,me))
        for m in (mats or [mat]): me.materials.append(m)
        if midx is not None: me.polygons.foreach_set('material_index',list(map(int,midx)))
        if isinstance(w,str): g=o.vertex_groups.new(name=w);g.add(list(range(len(u))),1.,'REPLACE')
        else:
            if w is None: d,k=s.tree.query(v[u],k=6);q=1/(d+.004)**2;q/=q.sum(1,keepdims=True);w=(W0[s.bd][k]*q[...,None]).sum(1)
            else: w=w[u]
            for j in np.where(w.max(0)>.01)[0]:
                g=o.vertex_groups.new(name=BN[j])
                for i in np.where(w[:,j]>.01)[0]: g.add([int(i)],float(w[i,j]),'REPLACE')
        if thick: x=o.modifiers.new('t','SOLIDIFY');x.thickness=thick;x.offset=1.
        if sub: x=o.modifiers.new('s','SUBSURF');x.levels=x.render_levels=sub
        x=o.modifiers.new('a','ARMATURE');x.object=s.arm;x.use_deform_preserve_volume=True;o.parent=s.arm;s.objs.append(o);return o
    def dense(s,F,lv=2,off=0.):
        """subdivided copy of a base-mesh region -> verts, faces, weights"""
        u=np.unique(np.concatenate([np.array(f) for f in F]));ix=-np.ones(len(s.v),int);ix[u]=np.arange(len(u));me=bpy.data.meshes.new('d');me.from_pydata((s.v[u]+(off*s.nrm(F)[u] if off else 0)).tolist(),[],[[int(ix[i]) for i in f] for f in F]);o=link(bpy.data.objects.new('d',me));x=o.modifiers.new('s','SUBSURF');x.levels=lv
        dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();n=len(e.vertices);V=np.zeros(n*3);e.vertices.foreach_get('co',V);N=np.zeros(n*3);e.vertices.foreach_get('normal',N);V=V.reshape(-1,3);FF=[list(p.vertices) for p in e.polygons];bpy.data.objects.remove(o)
        d,k=cKDTree(s.v[u]).query(V,k=4);q=1/(d+.002)**2;q/=q.sum(1,keepdims=True);return V,FF,(W0[u][k]*q[...,None]).sum(1),N.reshape(-1,3)
def seg_dist(P,L):
    """distance of points to a polyline"""
    L=np.asarray(L,float);D=np.full(len(P),1e9)
    for a,b in zip(L[:-1],L[1:]): t=np.clip(((P-a)@(b-a))/max((b-a)@(b-a),1e-12),0,1);D=np.minimum(D,np.linalg.norm(P-a-t[:,None]*(b-a),axis=1))
    return D
def spline(P,n):
    from scipy.interpolate import CubicSpline
    P=np.asarray(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)+1e-5)];return CubicSpline(t/t[-1],P)(np.linspace(0,1,n))
def lock(P,up,w,t,n=14,m=8,tip=.02,root=.7,pw=1.):
    """flattened tapered strand along control points P; up = outward direction"""
    C=spline(P,n);T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);u=np.linspace(0,1,n);r=(root+(1-root)*np.sin(np.clip(u/.35,0,1)*np.pi/2))*np.clip(1-u**(2.6*pw),0,1)**.8+tip
    U=np.broadcast_to(np.asarray(up,float),C.shape) if np.ndim(up)==1 else np.asarray(up);S=np.cross(T,U);S/=np.maximum(np.linalg.norm(S,axis=1,keepdims=True),1e-9);U=np.cross(S,T)
    a=np.linspace(0,2*np.pi,m,endpoint=False);ca=np.cos(a);sa=np.sin(a);sa=np.sign(sa)*np.abs(sa)**.8
    V=(C[:,None]+S[:,None]*(ca[None,:,None]*w*r[:,None,None])+U[:,None]*(sa[None,:,None]*t*r[:,None,None])).reshape(-1,3);F=[[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m)]+[list(range(m))[::-1],[(n-1)*m+j for j in range(m)]];return V,F
def join(L):
    V=[];F=[];o=0
    for v,f in L: V.append(v);F+=[[i+o for i in x] for x in f];o+=len(v)
    return np.concatenate(V),F
def grid(fn,U,V,closed=False):
    """parametric sheet -> verts, faces"""
    P=np.array([[fn(u,v) for v in V] for u in U]);nu,nv=len(U),len(V);q=lambda i,j:(i%nu)*nv+j
    return P.reshape(-1,3),[[q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)] for i in range(nu if closed else nu-1) for j in range(nv-1)]
# ---- posing: every bone keeps a world rotation relative to rest (Qw); limbs are solved to targets
def between(a,b): return Vector(a).rotation_difference(Vector(b))
class Pose:
    def __init__(s,k): s.k=k;s.par={b:e['parent'] or None for b,e in B.RIG.items()};s.L={};s.rootpos=Vector((0,0,0))
    def Q(s,b):
        q=Quaternion()
        while b: q=s.L.get(b,Quaternion())@q;b=s.par[b]
        return q
    def world(s,b,q): s.L[b]=s.Q(s.par[b]).inverted()@q if s.par[b] else q
    def turn(s,b,*ax):
        q=s.L.get(b,Quaternion())
        for a,d in ax: q=Quaternion(Vector(a),math.radians(d))@q
        s.L[b]=q
    def pos(s,b):
        """world position of the head joint of bone b"""
        ch=[];c=b
        while c: ch.append(c);c=s.par[c]
        ch=ch[::-1];J=s.k.J;p=Vector(J[ch[0]])+s.rootpos;q=s.L.get(ch[0],Quaternion())
        for a,c in zip(ch,ch[1:]): p=p+q@(Vector(J[c])-Vector(J[a]));q=q@s.L.get(c,Quaternion())
        return p
    def limb(s,up,lo,end,target,pole,twist=0):
        J=s.k.J;S=s.pos(up);T=Vector(target);a=(Vector(J[lo])-Vector(J[up]));b=(Vector(J[end])-Vector(J[lo]));la,lb=a.length,b.length;d=T-S;D=min(max(d.length,abs(la-lb)+.01),(la+lb)*.998);d.normalize();pv=Vector(pole);pv=(pv-pv.dot(d)*d).normalized()
        c=(la*la+D*D-lb*lb)/(2*la*D);h=math.sqrt(max(0,1-c*c));u=d*c+pv*h;E=S+u*la;f=(S+d*D-E).normalized()
        # keep the hinge axis consistent with the rest bend
        def frame(x,n): x=x.normalized();z=x.cross(n).normalized();return Matrix((x,z.cross(x),z)).transposed()
        nr=a.cross(b).normalized();nw=u.cross(f);nw=nw.normalized() if nw.length>1e-4 else d.cross(pv).normalized()
        s.world(up,(frame(u,nw)@frame(a,nr).transposed()).to_quaternion());s.world(lo,(frame(f,nw)@frame(b,nr).transposed()).to_quaternion())
        if twist: s.L[lo]=s.L[lo]@Quaternion(b.normalized(),math.radians(twist))
    def fist(s,g,c=1.,spread=0.):
        J=s.k.J;sg=1 if g=='L' else -1;side=Vector(J[f'finger2-1.{g}']-J[f'finger5-1.{g}']).normalized()
        for f in range(2,6):
            for j in range(1,4): s.L[f'finger{f}-{j}.{g}']=Quaternion(side*sg,math.radians((c if np.ndim(c)==0 else c[j-1])*{1:62,2:88,3:62}[j]))
            if spread: s.L[f'finger{f}-1.{g}']=Quaternion(side.cross(Vector(J[f'finger{f}-2.{g}']-J[f'finger{f}-1.{g}'])),math.radians(-sg*spread*(3.4-f)))@s.L[f'finger{f}-1.{g}']
        d=Vector(J[f'finger1-3.{g}']-J[f'finger1-1.{g}']);pal=side.cross(Vector(J[f'finger3-1.{g}']-J[f'wrist.{g}']));ax=d.cross(pal*sg).normalized();c0=c if np.ndim(c)==0 else c[1]
        for j,a in ((2,30),(3,45)): s.L[f'finger1-{j}.{g}']=Quaternion(ax,math.radians(a*c0))
    def apply(s,frame=None):
        for p in s.k.arm.pose.bones:
            q=s.L.get(p.name,Quaternion());R=s.k.R[p.name];n=R.inverted()@q@R
            if n.dot(p.rotation_quaternion)<0: n.negate()
            p.rotation_quaternion=n
            if frame is not None and (p.name in s.L): p.keyframe_insert('rotation_quaternion',frame=frame)
        r=s.k.arm.pose.bones['root'];r.location=s.k.R['root'].inverted()@s.rootpos
        if frame is not None: r.keyframe_insert('location',frame=frame)
