"""Rigged adults (Microsoft Rocketbox, MIT) for the storm: wet cloth and skin, run cycle, crouch, thrown-through-the-air poses, screaming faces.
Character axes inside the armature: +x forward, +y left, +z up. Angles in degrees."""
import bpy,os,glob,math,numpy as np
from mathutils import Matrix,Euler,Quaternion,Vector
import world
from world import mat,pbr
RB=os.environ.get('ROCKETBOX','/home/user/microsoft/microsoft-rocketbox/Assets/Avatars');AN=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/cache/people'
WHO={'ann':'Adults/Female_Adult_01','eva':'Adults/Female_Adult_05','mia':'Adults/Female_Adult_08','tom':'Adults/Male_Adult_01','leo':'Adults/Male_Adult_04','dan':'Adults/Male_Adult_08','old':'Professions/Gardener_Male_01','farmer':'Professions/Wood_Male_01'}
def _imgs(d,part):
    g=lambda k:next(iter(glob.glob(f'{d}/Textures/*_{part}_{k}.tga')),None);return g('color'),g('normal'),g('specular')
def _mat(who,part,d,grey):
    c,n,s=_imgs(d,part)
    def f(q):
        i=q.img(c);head=part=='head';col=q.n('ShaderNodeHueSaturation',{'Saturation':0. if grey else (.86 if head else .74),'Value':.62 if part=='body' else .80,'Color':i.outputs[0]}).outputs[0]
        uv=q.n('ShaderNodeUVMap').outputs[0];wet=q.ramp(q.noise(uv,9.,4,.6),(.42,0.),(.62,1.))
        fine=q.noise(uv,520. if head else 900.,2,.5);H=q.m('MULTIPLY',fine,.35 if head else .5)
        if head: H=q.m('ADD',H,q.m('MULTIPLY',q.ramp(q.noise(uv,150.,2,.4),(.60,0.),(.68,1.)),.8))      # beads of water
        nn=q.n('ShaderNodeNormalMap',{'Strength':1.0,'Color':q.img(n,data=True).outputs[0]}).outputs[0] if n else None
        bk={'Strength':.22 if head else .16,'Distance':.0012,'Height':H}
        if nn is not None: bk['Normal']=nn
        k=dict(Specular_IOR_Level=.45,Normal=q.n('ShaderNodeBump',bk).outputs[0]);ro=.56 if part=='body' else .47
        if s: ro=q.m('SUBTRACT',.70 if part=='body' else .56,q.m('MULTIPLY',q.img(s,data=True).outputs[0],.36))
        if part=='body': col=q.mix(q.m('MULTIPLY',wet,.30),col,(.012,.013,.014,1))                       # rain-soaked patches
        b=pbr(q,col,ro,**k);p=b.node if hasattr(b,'node') else None
        if p:
            I=p.inputs
            if head and not grey: dk=q.ramp(q.n('ShaderNodeRGBToBW',{0:i.outputs[0]}).outputs[0],(.05,0.),(.16,1.));q.t.links.new(q.m('MULTIPLY',dk,.45),I['Specular IOR Level']);q.t.links.new(q.m('MULTIPLY',dk,.14),I['Coat Weight']);q.t.links.new(q.m('ADD',.40,q.m('MULTIPLY',q.m('SUBTRACT',1.,dk),.5)),I['Roughness'])
            if head: I['Subsurface Weight'].default_value=.22;I['Subsurface Radius'].default_value=(1.,.36,.18);I['Subsurface Scale'].default_value=.006;I['Coat Roughness'].default_value=.30
            elif part=='body': I['Sheen Weight'].default_value=.12;q.t.links.new(q.m('MULTIPLY',wet,.22),I['Coat Weight']);I['Coat Roughness'].default_value=.3
        if part=='opacity':
            h=q.n('ShaderNodeGroup',{},node_tree=world.haze_group());q.t.links.new(b,h.inputs[0]);return q.n('ShaderNodeMixShader',{0:i.outputs[1],1:q.n('ShaderNodeBsdfTransparent').outputs[0],2:h.outputs[0]}).outputs[0]
        return b
    return mat(f'p_{who}_{part}{"_g" if grey else ""}',f,part!='opacity')
CLIP={};SKIP={'MJaw','MBottomLip','MTongue'}
class Person:
    def __init__(s,who,col,grey=False,h=1.):
        d=f'{RB}/{WHO[who]}';before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=f'{d}/Export/{os.path.basename(d)}.fbx',use_anim=False);new=[o for o in bpy.data.objects if o not in before]
        s.arm=next(o for o in new if o.type=='ARMATURE');s.me=[o for o in new if o.type=='MESH'];s.who=who;bpy.context.view_layer.update();s.bind=np.array(s.arm.matrix_world.inverted()@s.me[0].matrix_world)
        for o in new:
            if o.type=='EMPTY': bpy.data.objects.remove(o);continue
            for c in list(o.users_collection):c.objects.unlink(o)
            col.objects.link(o)
        for o in s.me:
            for sl in o.material_slots: sl.material=_mat(who,sl.material.name.split('.')[0].rsplit('_',1)[-1],d,grey)
        s.root=bpy.data.objects.new('Person_'+who,None);col.objects.link(s.root);s.root.rotation_mode='QUATERNION';s.root.scale=(h,)*3
        s.arm.parent=s.root
        if s.arm.animation_data: s.arm.animation_data_clear()
        s.R={b.name.replace('Bip01 ',''):b.matrix_local.to_quaternion() for b in s.arm.data.bones};s.pb={p.name.replace('Bip01 ',''):p for p in s.arm.pose.bones}
        for p in s.pb.values(): p.rotation_mode='QUATERNION'
        s.scr=0.;s.prev={};s.RI={b.name.replace('Bip01 ',''):((b.parent.matrix_local.to_quaternion().inverted()@b.matrix_local.to_quaternion()) if b.parent else b.matrix_local.to_quaternion()).inverted() for b in s.arm.data.bones};s.arm0=s.arm.location.copy();s.armq=s.arm.rotation_euler.to_quaternion();s.rest={b.name.replace('Bip01 ',''):np.array(b.head_local)/100*h for b in s.arm.data.bones}
        s.faceb={k for k in s.pb if k[0] in 'LRM' and k[1]!=' '}|{'LEye','REye'};s.clipk={};s.arm.rotation_mode='QUATERNION';s.arm.rotation_quaternion=s.armq
    def setq(s,k,q,f=None):
        if k in s.prev and s.prev[k].dot(q)<0:q.negate()
        s.prev[k]=q;s.pb[k].rotation_quaternion=q
        if f is not None: s.pb[k].keyframe_insert('rotation_quaternion',frame=f)
    def shift(s,k,v,f=None):
        if k not in s.pb: return
        s.pb[k].location=s.R[k].inverted()@Vector(v)
        if f is not None: s.pb[k].keyframe_insert('location',frame=f)
    def at(s,f):
        sc=bpy.context.scene
        if sc.frame_current!=f: sc.frame_set(f)
        A=s.arm.evaluated_get(bpy.context.evaluated_depsgraph_get());return (A.matrix_world@A.pose.bones[s.pb['Head'].name].matrix).translation[:]
    def hip(s,p,q,f):
        q=Quaternion(q)
        if 'arm' in s.prev and s.prev['arm'].dot(q)<0:q.negate()
        s.prev['arm']=q;s.arm.location=p;s.arm.rotation_quaternion=q;s.arm.keyframe_insert('location',frame=f);s.arm.keyframe_insert('rotation_quaternion',frame=f)
    def pose(s,P,f=None):
        """P: bone -> (about forward, about left, about up)"""
        for k,a in P.items():
            D=Euler([math.radians(x) for x in a],'XYZ').to_quaternion();q=s.R[k].inverted()@D@s.R[k]
            if k in s.prev and s.prev[k].dot(q)<0:q.negate()
            s.prev[k]=q;s.pb[k].rotation_quaternion=q
            if f is not None: s.pb[k].keyframe_insert('rotation_quaternion',frame=f)
    def place(s,p,R=None,f=None):
        """R: 3x3 with columns forward, left, up in world"""
        s.root.location=p
        if R is not None:
            q=Matrix(np.asarray(R).tolist()).to_quaternion()@Quaternion((0,0,1),math.pi/2)   # the armature sits at -90 deg on import
            if 'root' in s.prev and s.prev['root'].dot(q)<0:q.negate()
            s.prev['root']=q;s.root.rotation_quaternion=q
        if f is not None: s.root.keyframe_insert('location',frame=f);s.root.keyframe_insert('rotation_quaternion',frame=f)
    def act(s,name,f0,f1,speed=1.,phase=0.):
        """loop a motion clip on the body between two frames (sampled bone by bone, so clips from other bodies fit)"""
        if name not in CLIP:
            before=set(bpy.data.objects);sc=bpy.context.scene;keep=sc.frame_current;bpy.ops.import_scene.fbx(filepath=f'{AN}/{name}.fbx');new=[o for o in bpy.data.objects if o not in before];arm=next(o for o in new if o.type=='ARMATURE')
            n=int(max(a.frame_range[1] for o in new if o.animation_data and (a:=o.animation_data.action)));F=[]
            for i in range(1,n+1):
                sc.frame_set(i);m=arm.matrix_world.copy();F.append((m.to_translation(),m.to_quaternion(),{p.name.replace('Bip01 ',''):p.matrix_basis.to_quaternion() for p in arm.pose.bones}))
            for o in new: bpy.data.objects.remove(o)
            sc.frame_set(keep);CLIP[name]=F
        F=CLIP[name];n=len(F)-1
        for f in range(int(f0),int(f1)+1):
            u=((f-f0)*speed+phase*n)%n;i=int(u);w=u-i;A,B=F[i],F[i+1]
            L=A[0].lerp(B[0],w);s.arm.location=(0,0,L.z);s.arm.keyframe_insert('location',frame=f)
            for k,p in s.pb.items():
                if k not in A[2] or k in SKIP: continue
                qa,qb=A[2][k].copy(),B[2][k].copy()
                if qa.dot(qb)<0:qb.negate()
                q=qa.slerp(qb,w)
                if k in s.prev and s.prev[k].dot(q)<0:q.negate()
                s.prev[k]=q;p.rotation_quaternion=q;p.keyframe_insert('rotation_quaternion',frame=f)
    def face(s,k=1.,f=None,gaze=(0,0)):
        s.want=(k,gaze)
def n_(t,seed):
    import shots;return shots._n(t,seed)
def fly_pose(t,seed,amp=1.,rate=1.):
    """limbs dragged and whipped by the wind; never symmetrical, never still"""
    n=lambda k,a,b,f=1.: a+b*amp*n_(t*rate*f,seed+k)
    return {'Spine':(n(1,0,8),n(2,-8,16),n(3,0,14)),'Spine1':(n(4,0,6),n(5,-6,12),n(6,0,10)),'Neck':(n(7,0,12),n(8,-8,18),n(9,0,22)),'Head':(n(10,0,10),n(11,-6,14),n(12,0,18)),
      'L UpperArm':(n(13,75,48),n(14,10,35),n(15,18,45)),'R UpperArm':(n(16,-68,48),n(17,-5,35),n(18,-18,45)),'L Forearm':(n(19,20,16),n(20,-12,20),n(21,-32,30)),'R Forearm':(n(22,-20,16),n(23,-14,20),n(24,32,30)),
      'L Hand':(n(25,0,22),n(26,0,16),0),'R Hand':(n(27,0,22),n(28,0,16),0),'L Thigh':(n(29,14,12),n(30,-16,38),n(31,8,12)),'R Thigh':(n(32,-14,12),n(33,8,38),n(34,-8,12)),'L Calf':(0,max(4,n(35,42,42)),0),'R Calf':(0,max(4,n(36,50,42)),0),'L Foot':(0,n(37,24,14),0),'R Foot':(0,n(38,20,14),0)}
STAND={'L UpperArm':(-37,0,0),'R UpperArm':(37,0,0),'L Forearm':(-6,-8,0),'R Forearm':(6,-8,0)}
def basis(yaw,lean=0.,roll=0.):
    """yaw: degrees from +Y towards +X that the person faces; lean forward; roll"""
    a=math.radians(yaw);f=np.array([math.sin(a),math.cos(a),0]);l=np.array([-math.cos(a),math.sin(a),0]);R=np.stack([f,l,[0,0,1]],1);return R@np.array(Euler((math.radians(roll),math.radians(lean),0)).to_matrix())

# ---------------------------------------------------------------- hair strands and moving cloth
_TX={}
def _pix(path):
    if path not in _TX:
        from PIL import Image
        _TX[path]=np.asarray(Image.open(path).convert('RGB').resize((512,512)),'f')/255
    return _TX[path]
HAIR={'mia':(15000,.17,1.),'ann':(12000,.075,.35),'eva':(13000,.12,1.),'tom':(11000,.045,.5),'leo':(16000,.045,.7),'dan':(8000,.020,.22),'old':(3000,.03,.4),'farmer':(0,0,0)}
def _m_hair(who,col):
    cr=who=='leo'
    def f(q):
        i=q.n('ShaderNodeHairInfo');r=i.outputs['Random'];c=q.mix(r,tuple(x*.55 for x in col)+(1,),tuple(min(1,x*1.5) for x in col)+(1,))
        return q.n('ShaderNodeBsdfHairPrincipled',{'Color':c,'Roughness':.55 if cr else .42,'Radial Roughness':.8 if cr else .5,'Coat':0.,'Random Roughness':.3},model='CHIANG').outputs[0]
    return mat('hair_'+who,f)
def dress(S,p,seed):
    """strands combed over the modelled hair and torn loose by the wind; cloth that ripples; only as fine as the distance needs"""
    from mathutils.bvhtree import BVHTree
    import math as M
    o=p.me[0];me=o.data;cam=[np.array(S.cam(i/30)[0]) for i in (0,S.n//2,S.n)] if S.cam else [np.array([0,S.y,1.])];lens=S.cam(0)[4] if S.cam else 60
    fc=[]
    for i in(0,S.n//2,S.n): fc.append(np.array(p.at(S.F(i))))
    dist=max(.4,min(np.linalg.norm(a-b) for a,b in zip(cam,fc)));px=lens/36*1920/dist        # pixels per metre at the head
    n=len(me.vertices);V=np.zeros(n*3,'f');me.vertices.foreach_get('co',V);V=V.reshape(-1,3)@p.bind[:3,:3].T.astype('f')+p.bind[:3,3].astype('f');nl=len(me.loops);lv=np.zeros(nl,int);me.loops.foreach_get('vertex_index',lv);uv=np.zeros(nl*2,'f');me.uv_layers.active.data.foreach_get('uv',uv);uv=uv.reshape(-1,2)
    np_=len(me.polygons);ls=np.zeros(np_,int);mi=np.zeros(np_,int);me.polygons.foreach_get('loop_start',ls);me.polygons.foreach_get('material_index',mi);part=[m.name.split('_')[2] for m in me.materials];d=f'{RB}/{WHO[p.who]}'
    T=np.stack([lv[ls],lv[ls+1],lv[ls+2]],1);U=np.stack([uv[ls],uv[ls+1],uv[ls+2]],1);cu=U.mean(1)%1.
    def tex(k,sel):
        im=_pix(_imgs(d,k)[0]);return im[((1-cu[sel,1])*511).astype(int),(cu[sel,0]*511).astype(int)]
    if px>60:                                                          # ripple in the clothes, not in the skin
        b=np.where(mi==part.index('body'))[0];c=tex('body',b);skin=(c[:,0]>c[:,2]*1.28)&(c[:,0]>.34)&(c[:,0]>c[:,1]*1.12);w=np.zeros(n);w[T[b[~skin]].ravel()]=1.;w[T[b[skin]].ravel()]*=.15
        z=(V[:,2]);  w*=np.clip((z+86)/30,.0,1)
        g=o.vertex_groups.new(name='cloth')
        for lvl in np.unique(np.round(w,1)):
            if lvl>0: g.add(np.where(np.round(w,1)==lvl)[0].tolist(),float(lvl),'REPLACE')
        for j,(sc,am,sp) in enumerate(((.16,.020,5.),(.07,.009,8.))):
            t=bpy.data.textures.get(f'flutter{j}') or bpy.data.textures.new(f'flutter{j}','CLOUDS');t.noise_scale=sc;t.noise_depth=1
            e=bpy.data.objects.new('wind',None);S.X.objects.link(e)
            for f in(S.F(-1),S.F(S.n+1)): e.location=np.array([1.,.35,-.6])*sp*(f-S.f0)/30+seed;e.keyframe_insert('location',frame=f)
            for fcu in _fc(e):
                for k in fcu.keyframe_points:k.interpolation='LINEAR'
            m=o.modifiers.new('flutter','DISPLACE');m.texture=t;m.texture_coords='OBJECT';m.texture_coords_object=e;m.vertex_group='cloth';m.direction='NORMAL';m.mid_level=.44;m.strength=am*(.25+1.0*S.wind)/max(o.matrix_world.to_scale()[0],1e-6)
    N,Ln,lift=HAIR[p.who]
    if not N or px<110: return
    N=int(N*min(1.,(px/900)**.6+.15));h=np.where(mi==part.index('head'))[0];c=tex('head',h);lum=c.mean(1);X=V[T[h]].mean(1);hd=p.rest['Head']*100
    f_=(X[:,0]>hd[0]+7)&(abs(X[:,1])<4)&(X[:,2]>hd[2]+3)&(X[:,2]<hd[2]+9);sk=np.median(lum[f_]) if f_.any() else .5
    eye=p.rest['LEye']*100;skn=(c[:,0]>c[:,2]*1.42)&(lum>sk*.62);top=(X[:,2]>eye[2]+6.3)|((X[:,0]<eye[0]-10.)&(X[:,2]>hd[2]+7))|(X[:,0]<hd[0]-7.5);ishair=(top if p.who=='ann' else ~skn)&~((X[:,0]>eye[0]-2.2)&(X[:,2]<eye[2]+3.)&(abs(X[:,1])<6.6))&(X[:,2]>hd[2]-14)
    H=h[ishair]
    if len(H)<40: return
    col=np.clip(np.median(c[ishair],0),.02,1)**2.2*(1.0 if p.who=='ann' else .42);col=np.maximum(col,(.010,.008,.007));r=np.random.RandomState(int(seed*3)%9999)
    P=V[T[H]];ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1);nr=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);nr/=np.linalg.norm(nr,axis=1,keepdims=True)+1e-9
    cen=np.array([hd[0]+2,0,hd[2]+9.]);nr*=np.sign(((P.mean(1)-cen)*nr).sum(1))[:,None];k=r.choice(len(H),N,p=ar/ar.sum());a,b=r.rand(2,N);fl=a+b>1;a[fl],b[fl]=1-a[fl],1-b[fl];x=P[k,0]+(P[k,1]-P[k,0])*a[:,None]+(P[k,2]-P[k,0])*b[:,None];nn=nr[k];K=9
    from scipy.spatial import cKDTree
    kk=r.choice(len(H),60000,p=ar/ar.sum());a,b=r.rand(2,60000);fl=a+b>1;a[fl],b[fl]=1-a[fl],1-b[fl];SP=P[kk,0]+(P[kk,1]-P[kk,0])*a[:,None]+(P[kk,2]-P[kk,0])*b[:,None];SN=nr[kk];tree=cKDTree(SP)
    L=Ln*100*r.uniform(.45,1.25,N);st=L/(K-1);crown=np.array([hd[0]-1.,0,hd[2]+20]);clump=r.randint(0,max(8,N//26),N);clump=np.unique((x/1.1).round(),axis=0,return_inverse=True)[1].ravel();cr=r.randn(clump.max()+1,3);C=np.zeros((N,K,3));C[:,0]=x-nn*.15;hgt=(.12+r.rand(N)**2.2)*lift;curl=p.who=='leo'
    for j in range(1,K):
        g=(x-crown);g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9;fr=np.clip((x[:,:1]-hd[0]-2.)/5,0,1);g=(g*.15+np.array([-1.,0,-.12])) if p.who=='ann' else g*.55+np.array([-.30,0,-1.])*(.55 if Ln>.09 else .15)+(fr*np.concatenate([0*fr-.35,np.sign(x[:,1:2])*1.1,0*fr],1) if Ln>.09 else 0)+cr[clump]*.13+r.randn(N,3)*(.9 if curl else .07);g-=nn*(g*nn).sum(1,keepdims=True)*.96;g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9;x=x+g*st[:,None]
        dd,ii=tree.query(x);m=SN[ii];e=((x-SP[ii])*m).sum(1);on=(dd<4.)&(e<.12);x[on]+=m[on]*(.12-e[on])[:,None];nn=nn*.5+m*.5;nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
        C[:,j]=x+nn*(hgt*(.3+1.1*(j/(K-1))**1.5))[:,None]
    if not curl:                                                       # rain sticks it together in locks
        ct=np.bincount(clump)[:,None,None];mn=np.stack([np.stack([np.bincount(clump,C[:,j,a]) for a in range(3)],1) for j in range(K)],1)/ct;w=(np.arange(K)/(K-1))[None,:,None]**.8*.62;C=C*(1-w)+mn[clump]*w
    cu_=bpy.data.hair_curves.new('Hair_'+p.who);cu_.add_curves([K]*N);cu_.attributes['position'].data.foreach_set('vector',C.astype('f').ravel());rad=np.repeat(np.linspace(1,.35,K)[None],N,0)*max(.0045,min(.02,.55/px*100*.5));at=cu_.attributes.get('radius') or cu_.attributes.new('radius','FLOAT','POINT');at.data.foreach_set('value',rad.astype('f').ravel());cu_.materials.append(_m_hair(p.who,tuple(col)))
    ho=bpy.data.objects.new('Hair_'+p.who,cu_);S.X.objects.link(ho);S.PC.objects.link(ho);S.sc.cycles_curves.shape='RIBBONS';head=p.pb['Head'];Mr=head.bone.matrix_local.copy();free=(r.rand(clump.max()+1)[clump]<.20)*1.;s_=(np.arange(K)/(K-1))[None,:]**1.6;ph=r.rand(N)*6.28;ln=L[:,None];gr=C[:,0]*.10
    def up(t):
        A=p.arm.evaluated_get(bpy.context.evaluated_depsgraph_get());W=A.matrix_world@A.pose.bones[head.name].matrix@Mr.inverted();ho.matrix_world=W;R=np.array(W.to_3x3().normalized()).T;wv=S.wind;wd=R@(np.array(S.hairwind)+.25*np.array([M.sin(t*5.1+seed),M.sin(t*4.3+seed*2),M.sin(t*6.7+seed*3)]));wd=wd*wv
        gst=.6+.4*M.sin(t*7.3+seed)+.3*M.sin(t*12.7+seed*1.7);wave=np.sin(t*17+gr.sum(1)*2.1+clump*1.7)[:,None]*s_;w2=np.sin(t*26+ph)[:,None]*s_**1.4;am=ln*s_*((.10+.75*free)[:,None]);D=(am*(gst+.55*wave+.3*w2))[...,None]*wd[None,None]+(am*.45*wave)[...,None]*np.cross(wd,R@np.array([0,0,1.]))[None,None]+(am*.3*w2)[...,None]*(R@np.array([0,0,1.]))*wv
        Q=C+D;sg=np.linalg.norm(np.diff(C,axis=1),axis=2,keepdims=True)
        for j in range(1,K): v=Q[:,j]-Q[:,j-1];Q[:,j]=Q[:,j-1]+v*(sg[:,j-1]/(np.linalg.norm(v,axis=1,keepdims=True)+1e-9))
        cu_.attributes['position'].data.foreach_set('vector',Q.astype('f').ravel());cu_.update_tag()
    S.up.append(up);print('HAIR',p.who,N,'px/m %.0f'%px,flush=True)
def _fc(o):
    return o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
