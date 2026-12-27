"""Shared stage machinery for scenes 2-8: shot registry, camera, world sets, tornado billboards, people, loose debris, room, city, eye of the storm."""
import bpy,sys,os,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));EP=os.path.dirname(HERE);TD=os.path.dirname(os.path.dirname(EP))+'/tornado-documentary/blender/scripts';sys.path[:0]=[HERE,TD]
import shots
from shots import _n,smooth
SH={};ORDER=[]
def shot(id,t0,s=4,off=4,ev=2.8,mist=.4,rain=.9,tint=(1,1,1),fx=None,shutter=.36,calm=False,haze=1.):
    """register a shot: start time in the narration, storm plate and offset, look of the composite"""
    def d(fn): SH[id]=dict(id=id,t0=t0,s=s,off=off,ev=ev,mist=mist,rain=rain,tint=tint,fx=fx,fn=fn,shutter=shutter,calm=calm,haze=haze);ORDER.append(id);return fn
    return d
END=83.52
def times():
    o=sorted(ORDER,key=lambda k:SH[k]['t0']);a=[round(SH[k]['t0']*30) for k in o]+[round(END*30)]
    for i,k in enumerate(o): SH[k]['a'],SH[k]['b']=a[i],a[i+1]
    return o
def look(p,q):
    d=np.array(q,float)-np.array(p,float);return math.degrees(math.atan2(d[0],d[1])),math.degrees(math.atan2(d[2],math.hypot(d[0],d[1])))
def hh(t,a,s,f=1.): return a*_n(t*f,s)
def mat_of(c):
    p,a,e,r,f=c;R=shots.rot(-a,e,r);M=np.eye(3);M[:,0]=R[:,0];M[:,1]=R[:,2];M[:,2]=-R[:,1];return M,np.array(p,float),f
def shake(c,t,s,a=1.,f=1.3):
    p,az,el,ro,fo=c;return (np.array(p,float)+a*.02*np.array([_n(t*f,s),_n(t*f,s+1),_n(t*f,s+2)]),az+a*_n(t*f,s+3),el+a*_n(t*f,s+4),ro+a*1.2*_n(t*f*.8,s+5),fo)
def motion_():
    import motion;return motion
def people_():
    import people;return people
def soft_plate(sc):
    """where the lens sees past the side of the storm plate, let the plate go on (mirrored) and melt into the painted sky instead of ending in a line"""
    nt=sc.world.node_tree;tx=nt.nodes['PlateTex'];tx.extension='MIRROR';u=tx.inputs[0].links[0].from_node.inputs[0].links[0].from_socket;n=0
    for l in list(u.links):
        m=l.to_node
        if m.type=='MAP_RANGE':
            lo=m.inputs[1].default_value<.5;m.interpolation_type='SMOOTHSTEP';m.inputs[1].default_value=-.42 if lo else 1.42;m.inputs[2].default_value=0. if lo else 1.;n+=1
    assert n==2,n
class Stage:
    def __init__(S,d,pct,spp):
        import render_scene as RS
        S.d=d;S.s=s=d['s'];S.n=d['b']-d['a'];S.f0=shots.SHOTS[s][0]+d['off'];S.y=shots.car(shots.SHOTS[s][0])['y'];S.up=[];S.W=[];S.T=S.n/30
        bpy.ops.wm.read_factory_settings(use_empty=True);S.sc=sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles;sc.render.fps=30
        C.samples=spp;C.use_adaptive_sampling=False;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_input_passes='RGB_ALBEDO_NORMAL';C.denoising_prefilter='FAST'
        C.max_bounces=5;C.diffuse_bounces=2;C.glossy_bounces=3;C.transmission_bounces=4;C.transparent_max_bounces=10;C.caustics_reflective=False;C.caustics_refractive=False;C.sample_clamp_indirect=2
        r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='16';r.use_persistent_data=True;r.use_motion_blur=True;r.motion_blur_shutter=d['shutter'];sc.view_settings.view_transform='Raw'
        S.vv=RS.storm_world(sc);soft_plate(sc);sc.world.cycles.sampling_method='MANUAL';sc.world.cycles.sample_map_resolution=256;S.X=S.coll('Extra');S.road_=False;S.cam=None;S.plate=not d['calm'];S.exit=[];S.late=[];S.hairwind=(-.75,-.55,.12);S.PC=bpy.data.collections.new('People');S.wind=.95 if d['rain']>.55 else .45 if d['rain']>.2 else .12
    def coll(S,n):
        c=bpy.data.collections.new(n);S.sc.collection.children.link(c);return c
    def fr(S): return range(-1,S.n+2)
    def F(S,i): return S.f0+i
    # ---------------------------------------------------------------- sets
    def road(S,clear=()):
        import world
        world.build(S.sc,S.s);world.key_animation(S.s);S.road_=True
        for nm in('Grass','Trees','Terrain'):
            for o in bpy.data.collections[nm].objects:o.cycles.use_motion_blur=False
        for c in clear:S.clear(*c)
        if S.d['calm']:
            for o in bpy.data.collections['Debris'].objects:o.hide_render=True
        return S
    def clear(S,x,yy,rad,cols=('Trees',),half=None):
        for c in cols:
            for o in list(bpy.data.collections[c].objects):
                if o.name.startswith('src_') or o.location.z<-3: continue
                dx,dy=o.location.x-x,o.location.y-S.y-yy
                if (math.hypot(dx,dy)<rad if half is None else(abs(dx)<half[0] and abs(dy)<half[1])): bpy.data.objects.remove(o)
    def haze(S,L,c=None):
        import world
        g=world.haze_group().nodes;g['HazeL'].outputs[0].default_value=L
        if c is not None:g['HazeCol'].inputs[0].default_value=(*c,1)
    def bare(S,L=900,c=(.150,.166,.160)):
        S.haze(L,c);return S
    def ground(S,fn,size=3000,z=0.,name='Ground',div=1):
        import world
        g=np.linspace(-size,size,div+1);X,Y=np.meshgrid(g,g,indexing='ij');n=div+1;i=np.arange(div*n).reshape(div,n)[:,:-1].ravel();return world.obj(name,world.new_mesh(name,np.stack([X,Y,0*X+z],-1).reshape(-1,3),np.stack([i,i+n,i+n+1,i+1],1),mats=[world.mat(name,fn)]),S.X)
    def wheat(S,x0,az,n=13000,near=2.3,far=75,hole=None,spread=.85):
        import world,hook
        r=np.random.RandomState(4);gold=world.mat('Wheat',hook.m_wheat);wv=[world.new_mesh(f'wheat{i}',*(lambda V,F,U:(np.array(V),F,U))(*world.grass_patch(i+80,150,.92,.42)),[gold]) for i in range(5)];G=S.coll('WheatC')
        for i in range(n):
            q=r.rand();d=near+(q**1.7)*far;x=x0+math.tan(math.radians(az))*d+(r.rand()-.5)*(3+d*spread);y=S.y+d
            if hole and (x-hole[0])**2+(y-S.y-hole[1])**2<hole[2]**2: continue
            k=(1+d*.012)*r.uniform(.85,1.1);o=world.obj('w',wv[i%5],G,(x,y,-.05),(r.normal(0,.05),r.normal(0,.05),r.uniform(0,6.28)),(k,k,r.uniform(.88,1.06)));o.cycles.use_motion_blur=False
        return G
    def house(S,seed,x,yy,yaw,**k):
        import wreck
        w=wreck.farmhouse(seed,S.X,(x,S.y+yy,-.05),math.radians(yaw),**k);S.W.append(w);return w
    # ---------------------------------------------------------------- tornado billboard
    def tornado(S,loc,scale=1.,k=0,i0=0,tint=(1,1,1),grow=None,haze=.0,rate=1.,flip=False,gain=1.,face=None):
        """loc: foot of the vortex in world space; grow: fn(t)->0..1 how far the funnel hangs from the cloud"""
        import world
        from world import NT
        d=f'{EP}/cache/sprites/{k}';num=len([f for f in os.listdir(d) if f.endswith('.exr')]);m=bpy.data.materials.new('Tw');m.use_nodes=True;t=m.node_tree;t.nodes.clear();q=NT(t)
        uv=q.n('ShaderNodeUVMap').outputs[0];tx=q.n('ShaderNodeTexImage',{0:uv},interpolation='Cubic',extension='CLIP');sp=q.n('ShaderNodeSeparateXYZ',{0:uv});tf=q.n('ShaderNodeMapRange',{0:q.m('ADD',sp.outputs[1],q.m('MULTIPLY',q.m('ABSOLUTE',q.m('SUBTRACT',sp.outputs[0],.5)),.16)),1:.80,2:.985,3:1.,4:0.},interpolation_type='SMOOTHSTEP').outputs[0];tf=q.m('MULTIPLY',tf,q.n('ShaderNodeMapRange',{0:q.m('ABSOLUTE',q.m('SUBTRACT',sp.outputs[0],.5)),1:q.n('ShaderNodeMapRange',{0:sp.outputs[1],1:.15,2:.5,3:.16,4:.34}).outputs[0],2:.485,3:1.,4:0.},interpolation_type='SMOOTHSTEP').outputs[0]);a=q.m('MULTIPLY',tx.outputs[1],tf);txc=q.n('ShaderNodeVectorMath',{0:tx.outputs[0],'Scale':tf},operation='SCALE').outputs[0];c=q.n('ShaderNodeVectorMath',{0:txc,1:tuple(gain*x for x in tint)},operation='MULTIPLY').outputs[0];V=None
        if grow:
            V=q.n('ShaderNodeValue');P=q.n('ShaderNodeTexCoord').outputs['UV'];nz=q.noise(q.n('ShaderNodeMapping',{0:P,3:(14.,5.,1.)}).outputs[0],2.,4,.6);h=q.m('SUBTRACT',sp.outputs[1],q.m('SUBTRACT',1.,V.outputs[0]));h=q.m('ADD',h,q.m('MULTIPLY',q.m('SUBTRACT',nz,.5),.10))
            wd=q.m('MULTIPLY',q.m('ABSOLUTE',q.m('SUBTRACT',sp.outputs[0],q.m('ADD',.52,q.m('MULTIPLY',q.m('SINE',q.m('MULTIPLY',sp.outputs[1],7.)),.012)))),1.);tip=q.m('MULTIPLY',q.m('MAXIMUM',h,0.),q.m('ADD',.30,q.m('MULTIPLY',h,1.9)))
            g=q.n('ShaderNodeMapRange',{0:q.m('SUBTRACT',tip,wd),1:-.012,2:.02}).outputs[0];g=q.m('MAXIMUM',g,q.n('ShaderNodeMapRange',{0:sp.outputs[1],1:.78,2:.93}).outputs[0]);a=q.m('MULTIPLY',a,g);c=q.n('ShaderNodeVectorMath',{0:c,'Scale':g},operation='SCALE').outputs[0]
        if haze: c=q.n('ShaderNodeVectorMath',{0:q.n('ShaderNodeVectorMath',{0:c,'Scale':1-haze},operation='SCALE').outputs[0],1:q.n('ShaderNodeVectorMath',{0:(.150,.166,.160),'Scale':q.m('MULTIPLY',a,haze)},operation='SCALE').outputs[0]},operation='ADD').outputs[0]
        em=q.n('ShaderNodeEmission',{0:c,1:1.}).outputs[0];tr=q.n('ShaderNodeBsdfTransparent').outputs[0];tn=q.n('ShaderNodeMixShader',{0:a,1:tr,2:q.n('ShaderNodeEmission',{0:(0,0,0,1),1:0.}).outputs[0]}).outputs[0];q.n('ShaderNodeOutputMaterial',{0:q.n('ShaderNodeAddShader',{0:em,1:tn}).outputs[0]})
        w,h=1440*scale,640*scale;me=world.new_mesh('Tw',[(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],np.array([[0,1,2,3]]),[(0,0),(1,0),(1,1),(0,1)],[m]);o=world.obj('Tw',me,S.X,loc);o.scale.x=-1 if flip else 1;o.visible_shadow=False
        def up(t):
            f=i0+t*30*rate/1.25;i=int(f)%(2*num-2) if num>1 else 0;i=i if i<num else 2*num-2-i;p=f'{d}/{i:03d}.exr'
            if tx.image: bpy.data.images.remove(tx.image)
            tx.image=bpy.data.images.load(p);tx.image.colorspace_settings.name='Linear Rec.709';tx.image.alpha_mode='CHANNEL_PACKED'
            if V: V.outputs[0].default_value=grow(t)
            cp=np.array(S.cam(t)[0]) if face is None else np.array(face);o.rotation_euler=(0,0,math.atan2(cp[1]-loc[1],cp[0]-loc[0])+math.pi/2)
        S.up.append(up);return o
    # ---------------------------------------------------------------- people
    def person(S,who,**k):
        import people
        p=people.Person(who,S.X,**k);[S.PC.objects.link(o) for o in p.me];return p
    def key(S,o,fn,rot=True):
        for i in S.fr():
            v=fn(i/30);o.location=v[0];o.keyframe_insert('location',frame=S.F(i))
            if rot:o.rotation_euler=v[1];o.keyframe_insert('rotation_euler',frame=S.F(i))
    def ts(S): return [i/30 for i in S.fr()],[S.F(i) for i in S.fr()]
    def live(S,p,k,seed):
        """face, hair and cloth of a person; the look can still be changed by p.face(k) before rendering"""
        p.want=(k,(0,0));S.late.append(lambda:(motion_().face(p,*S.ts(),p.want[0],seed,p.want[1]),people_().dress(S,p,seed)))
    def flyer(S,who,path,seed=1.,amp=1.,rate=1.,spin=(1.2,.8,.5),R0=None,scream=1.,h=1.,hold=None,reach=0.):
        """a person carried by the wind along path(t)"""
        import people,motion
        from mathutils import Euler
        p=S.person(who,h=h);R0=people.basis(0) if R0 is None else R0;p.arm.location=(0,0,0)
        rot=lambda t:np.array(Euler([a*t+.30*_n(t*.8,seed+60+j) for j,a in enumerate(spin)]).to_matrix())@R0
        motion.fly(p,*S.ts(),path,rot,seed,amp,hold=hold,reach=reach);S.live(p,scream,seed);return p
    def runner(S,who,path,yaw=None,phase=0.,speed=1.,lean=5,clip=None,scream=.6,style=None,trip=None,wind=None):
        import motion
        p=S.person(who);seed=11.3+phase*31+sum(map(ord,who))%17;fem=who in('ann','eva','mia');r=np.random.RandomState(int(seed*13))
        c=clip or ('f_run_fast_01' if fem else ('m_run_fast_01','m_run_fast_02')[r.randint(2)]);st=style or ('flail','back','plain','cover')[r.randint(4)]
        motion.run(p,*S.ts(),path,c,seed,st,lean,S.wind if wind is None else wind,phase,yaw,trip);S.live(p,scream,seed);return p
    def stander(S,who,pos,yaw,fn=None,dz=0.,lean=0.,h=1.,grey=False,clip=None,wind=None,scream=0.,rate=1.):
        """fn(t)->gesture laid over a real, breathing, shifting stance"""
        import people,motion
        p=S.person(who,h=h,grey=grey);p.arm0.z+=dz;seed=3.7+sum(map(ord,who))%23+S.d['id']*1.3;w=S.wind if wind is None else wind;c=clip or (('f' if who in('ann','eva','mia') else 'm')+('_idle_nervous_03' if w>.4 else '_idle_breathe_02'));T,F=S.ts();motion.stand(p,T,F,fn,c,seed,w,rate)
        for t,f in zip(T,F): p.place(pos,people.basis(yaw+w*2*_n(t*.7,seed+30),lean+w*(1.6*_n(t*.9,seed+31)-1.),w*1.6*_n(t*.8,seed+32)),f)
        S.live(p,scream,seed);return p
    # ---------------------------------------------------------------- props
    def car(S,path):
        import carmodel
        before=set(bpy.data.objects);carmodel.place_exterior(S.sc,3);root=bpy.data.objects['CarRoot'];bd=bpy.data.objects['CarBodyRoot'];root.animation_data_clear();bd.animation_data_clear();bd.rotation_euler=(0,0,0);bd.location=(0,0,-.75)
        for wl in carmodel.WHEELS: wl.location.z-=.75
        root.rotation_mode='XYZ';S.key(root,path)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type=='LIGHT':o.data.energy*=.6
        S.carobs=[o for o in bpy.data.objects if o not in before];return root
    def cars(S,places):
        """instances of the same car standing at (x,y,z,euler)"""
        root=S.car(lambda t:((0,0,0),(0,0,0)));root.animation_data_clear();root.location=(0,0,0);C=bpy.data.collections.new('CarSrc');out=[]
        for o in S.carobs:
            for c in list(o.users_collection):c.objects.unlink(o)
            if o.type!='LIGHT':C.objects.link(o)
        for x,y,z,e in places:
            o=bpy.data.objects.new('CarI',None);o.instance_type='COLLECTION';o.instance_collection=C;S.X.objects.link(o);o.location=(x,y,z);o.rotation_euler=e;out.append(o)
        return out
    def loose(S,n,lo,hi,wind,k=(9,14),spin=11.,mats=None,t0=-.35,big=1.,seed=8,spread=.4,name='Loose'):
        """a cloud of splintered timber, shingles and trim already moving with the wind; lo/hi relative to (0,S.y,0)"""
        import wreck
        w=wreck.Wreck(seed);r=w.r;mats=mats or [wreck.CL,wreck.RW,wreck.SH,wreck.TR]
        for i in range(n): w.box((r.uniform(lo[0],hi[0]),S.y+r.uniform(lo[1],hi[1]),r.uniform(lo[2],hi[2])),(big*r.uniform(.2,1.9),big*r.uniform(.05,.25),big*r.uniform(.01,.05)),r.choice(mats))
        w.finish(name,S.X);w.dyn(wind,spread,k,spin,1.);w.tr[:]=t0;S.W.append(w);return w
    def light(S,kind,loc,e,col=(1,1,1),size=.1,rot=None):
        l=bpy.data.lights.new('L',kind);l.energy=e;l.color=col
        if kind=='AREA': l.size=size
        elif kind!='SUN': l.shadow_soft_size=size
        o=bpy.data.objects.new('L',l);S.X.objects.link(o);o.location=loc
        if rot:o.rotation_euler=rot
        return o
    def key_light(S,x,yy,z=5.,e=260,size=5.,tilt=50,yaw=0):
        """broad soft sky light so faces read against the storm"""
        a=[S.light('AREA',(x,S.y+yy,z),q,(.78,.90,.97),size,(math.radians(tilt),0,math.radians(yaw))) for q in(e*.30,e*.60)]
        a[1].light_linking.receiver_collection=S.PC;return a
    def box(S,name,dim,loc,m,rot=(0,0,0),parent=None,bev=0.):
        import world
        x,y,z=[q/2 for q in dim];V=[(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)];F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];o=world.obj(name,world.new_mesh(name,V,F,mats=[m],smooth=False),S.X,loc,rot)
        if parent:o.parent=parent
        if bev: b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
        return o
    def tube(S,name,pts,rad,m):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';sp=cu.splines.new('POLY');sp.points.add(len(pts)-1);sp.points.foreach_set('co',np.c_[np.array(pts,float),np.ones(len(pts))].ravel());cu.bevel_depth=rad;cu.bevel_resolution=3;cu.materials.append(m);o=bpy.data.objects.new(name,cu);S.X.objects.link(o);return o
    def lathe(S,name,prof,m,n=48,loc=(0,0,0),rot=(0,0,0)):
        """prof: (radius, height) pairs, axis z"""
        import world
        a=np.linspace(0,2*math.pi,n,endpoint=False);V=[(r*math.cos(q),r*math.sin(q),z) for r,z in prof for q in a];F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)];return world.obj(name,world.new_mesh(name,V,np.array(F),mats=[m]),S.X,loc,rot)
    def cloth(S,name,m,nx,nz,fn):
        """sheet whose vertices come from fn(u,v,t) (arrays, u 0..1 across, v 0..1 down)"""
        import world
        u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,nz),indexing='ij');i=np.arange((nx-1)*nz).reshape(nx-1,nz)[:,:-1].ravel();me=world.new_mesh(name,fn(u,v,0.).reshape(-1,3),np.stack([i,i+nz,i+nz+1,i+1],1),np.stack([u,v],-1).reshape(-1,2),[m]);me.attributes.new('velocity','FLOAT_VECTOR','POINT');o=world.obj(name,me,S.X)
        def up(t):
            P=fn(u,v,t);me.vertices.foreach_set('co',P.astype('f').ravel());me.attributes['velocity'].data.foreach_set('vector',((fn(u,v,t+.004)-fn(u,v,t-.004))/.008).astype('f').ravel());me.update();o.update_tag()
        S.up.append(up);return o
    # ---------------------------------------------------------------- living room of the farmhouse, window towards the storm
    def room(S,lamp=True,window=True,ceiling=True,furn=True,broken=False,curtain='still',cloth=True,skin='f'):
        import wreck,world
        from world import mat,pbr,flat,bump
        S.O=O=np.array([1.75,S.y+2.,.55]);w,d,h=5.0,5.6,2.75;x0=-w/2;A=wreck.Wreck(31);H=[(w/2-.95,w/2+.95,.75,2.15)];S.dim=(w,d,h)
        wreck.wall(A,(x0+w,d,0),(-1,0,0),w,h,H if window else [],base=0.,wid=1);wreck.wall(A,(x0,d,0),(0,-1,0),d,h,[],base=0.,wid=2);wreck.wall(A,(x0+w,0,0),(0,1,0),d,h,[(3.2,4.15,.02,2.1)],base=0.,wid=3);wreck.wall(A,(x0,0,0),(1,0,0),w,h,[],base=0.,wid=4)
        A.B=[b for b in A.B if not(b[3]==wreck.PN)]
        r=A.r
        for i in range(20): A.box((x0+(i+.5)*w/20,d/2,-.015),(w/20-.004,d,.03),wreck.RW)
        if ceiling:
            for i in range(4):
                for j in range(5): A.box((x0+(i+.5)*w/4,(j+.5)*d/5,h+.01),(w/4-.004,d/5-.004,.018),wreck.PL,None,7000+(i//2)*3+j//2)
            for j in range(10): A.box((0,(j+.5)*d/10,h+.12),(w,.045,.18),wreck.RW,None,7100+j//3)
        for x,y_,dx,dy in((0,d-.14,w,.02),(x0+.14,d/2,.02,d),(x0+w-.14,1.5,.02,3.)): A.box((x,y_,.07),(dx,dy,.14),wreck.TR)
        S.Rm=A.finish('Room',S.X,O);S.W.append(A)
        S.haze(420);S.ground(world.m_ground,2500,O[2]-1.0,'Outside',60);S.skins=[]
        if skin:
            wp=mat('Wallpaper',lambda q:(lambda P:pbr(q,q.mix(q.ramp(q.noise(P,.9,6,.7),(.46,0.),(.72,.75)),q.mix(q.m('MULTIPLY',q.m('GREATER_THAN',q.m('SINE',q.m('MULTIPLY',q.m('ADD',q.n('ShaderNodeSeparateXYZ',{0:P}).outputs[0],q.n('ShaderNodeSeparateXYZ',{0:P}).outputs[1]),48.)),.35),.5),(.30,.29,.205,1),(.235,.245,.17,1)),(.13,.105,.066,1)),.78,Normal=bump(q,q.noise(P,70,3),.12,.002)))(q.n('ShaderNodeTexCoord').outputs['Object']));cl=mat('CeilPaint',lambda q:(lambda P:pbr(q,q.mix(q.ramp(q.noise(P,.8,6,.7),(.5,0.),(.75,.8)),(.40,.38,.33,1),(.20,.165,.11,1)),.85))(q.n('ShaderNodeTexCoord').outputs['Object']))
            def sheet(nm,o,u,v,L,Hh,m,hole=None,nu=48,nv=30):
                a=np.linspace(0,L,nu);b=np.linspace(0,Hh,nv)
                if hole:a=np.unique(np.r_[a,hole[0],hole[1]]);b=np.unique(np.r_[b,hole[2],hole[3]])
                A_,B_=np.meshgrid(a,b,indexing='ij');V=np.array(o)+A_[...,None]*np.array(u,float)+B_[...,None]*np.array(v,float);nb=len(b);i=np.arange((len(a)-1)*nb).reshape(len(a)-1,nb)[:,:-1];ca=(a[:-1]+a[1:])/2;cb=(b[:-1]+b[1:])/2;ok=np.ones(i.shape,bool)
                if hole: ok=~((ca[:,None]>hole[0])&(ca[:,None]<hole[1])&(cb[None]>hole[2])&(cb[None]<hole[3]))
                i=i[ok];me=world.new_mesh(nm,V.reshape(-1,3)+O,np.stack([i,i+nb,i+nb+1,i+1],1),mats=[m]);ob=world.obj(nm,me,S.X);S.skins.append((nm,ob,V.reshape(-1,3)))
            e=.150
            if 'f' in skin:sheet('SkinF',(x0,d-e,0),(1,0,0),(0,0,1),w,h,wp,H[0] if window else None)
            sheet('SkinL',(x0+e,0,0),(0,1,0),(0,0,1),d,h,wp);sheet('SkinR',(x0+w-e,0,0),(0,1,0),(0,0,1),d,h,wp,(3.2,4.15,0.,2.1));sheet('SkinB',(x0,e,0),(1,0,0),(0,0,1),w,h,wp)
            if ceiling:sheet('SkinC',(x0,0,h-.02),(1,0,0),(0,1,0),w,d,cl)
        if furn:
            dark=mat('DarkWood',lambda q:(lambda P:pbr(q,q.ramp(q.noise(q.n('ShaderNodeMapping',{0:P,3:(2,22,22)}).outputs[0],2,5),(.3,(.045,.022,.012)),(.75,(.13,.068,.036))),.32))(q.n('ShaderNodeTexCoord').outputs['Object']));sofa=mat('SofaCloth',lambda q:(lambda P:pbr(q,q.mix(q.noise(P,3,5),(.055,.085,.080,1),(.095,.125,.115,1)),.9,Normal=bump(q,q.noise(P,240,2,.8),.5,.002)))(q.n('ShaderNodeTexCoord').outputs['Object']));S.dark=dark
            b=lambda n,di,lo,m,rot=(0,0,0),bv=.05:S.box(n,di,O+np.array(lo),m,rot,None,bv)
            S.furn=[b('seat',(.85,1.9,.42),(x0+.62,2.6,.24),sofa,bv=.09),b('back',(.26,1.9,.85),(x0+.30,2.6,.45),sofa,bv=.10),b('arm1',(.85,.24,.60),(x0+.62,1.62,.31),sofa,bv=.09),b('arm2',(.85,.24,.60),(x0+.62,3.58,.31),sofa,bv=.09),b('cus1',(.18,.50,.44),(x0+.55,2.1,.66),sofa,(0,.3,.1),.08),b('cus2',(.18,.50,.44),(x0+.55,3.05,.66),mat('Cushion',flat((.24,.09,.04),.9)),(0,.35,-.1),.08)]
            S.furn+=[b('table',(.55,1.0,.05),(-.55,2.7,.42),dark,bv=.01)]+[b('tleg',(.05,.05,.40),(-.55+a*.22,2.7+c*.44,.20),dark,bv=.005) for a in(-1,1) for c in(-1,1)]
            S.furn+=[b('shelf',(.34,.95,1.7),(w/2-.34,2.35,.86),dark,bv=.01)]
            for i in range(26): S.furn.append(b('book',(.20,.028+.02*r.rand(),.20+.08*r.rand()),(w/2-.55,1.95+(i%13)*.062,.60+.50*(i//13)),mat(f'Book{i%5}',flat([(.16,.03,.02),(.03,.06,.10),(.20,.16,.09),(.03,.07,.04),(.09,.04,.07)][i%5],.6)),(r.normal(0,.05),0,0),.003))
            gl=mat('Print',lambda q:(lambda P:pbr(q,q.ramp(q.noise(P,3.,6),(.35,(.05,.07,.06)),(.6,(.26,.23,.17))),.12))(q.n('ShaderNodeTexCoord').outputs['Object']));S.frames=[]
            for y_,z_,a,c in((1.6,1.62,.5,.38),(2.35,1.72,.40,.52),(3.05,1.60,.5,.36),(4.3,1.65,.42,.55)):
                e=bpy.data.objects.new('Frame',None);S.X.objects.link(e);e.location=O+np.array([x0+.16,y_,z_+c/2]);S.box('fr',(.03,a,c),(0,0,-c/2),dark,parent=e,bev=.006);S.box('pic',(.034,a-.07,c-.07),(.002,0,-c/2),gl,parent=e);S.frames.append(e)
        S.lamp=None
        if lamp:
            e=bpy.data.objects.new('LampPivot',None);S.X.objects.link(e);e.location=O+np.array([.1,2.7,h]);sh=mat('Shade',lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.40,.33,.22,1),'Roughness':.8,'Emission Color':(1,.55,.22,1),'Emission Strength':.45}).outputs[0],False);c=S.tube('cord',[(0,0,0),(0,0,-.62)],.006,mat('Cord',flat((.02,.02,.02),.5)));c.parent=e;a=S.lathe('shade',[(.07,-.60),(.10,-.62),(.21,-.80),(.205,-.80),(.10,-.63)],sh);a.parent=e;l=S.light('POINT',(0,0,-.86),46,(1,.66,.36),.05);l.parent=e;S.lamp,S.bulb=e,l
        S.fill=S.light('AREA',O+np.array([0,.5,2.5]),7,(.65,.8,.9),1.6,(.9,0,0))
        if cloth:
            cm=mat('Curtain',lambda q:(lambda c:q.n('ShaderNodeMixShader',{0:.45,1:pbr(q,c,.85),2:q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]}).outputs[0])((.42,.39,.32,1)));k={'still':0.,'suck':1.,'blow':-1.}[curtain]
            for sd in(-1,1):
                def f(u,v,t,sd=sd):
                    a=k*(min(1.,max(0.,t*2.2+.25)));fold=.045*np.sin(u*34+sd)*(1-.3*v);x=sd*(1.22-.62*u*(1-.15*np.sin(v*3)));y=d-.24+fold+a*v**1.6*(1.05+.22*np.sin(t*23+u*7+sd)+.10*np.sin(t*41+v*9))*(1 if k>0 else 1.25)+.008*np.sin(t*2+u*5);z=2.32-1.75*v+abs(a)*v**1.6*(.95+.12*np.sin(t*31+u*11));x=x*(1-.52*max(a,0)*v)
                    return np.stack([O[0]+x,O[1]+y,O[2]+z],-1)
                S.cloth('curtain',cm,60,40,f)
            S.tube('rod',[O+np.array([-1.35,d-.24,2.34]),O+np.array([1.35,d-.24,2.34])],.014,mat('Rod',flat((.10,.07,.03),.35,Metallic=.8)))
        if window and not broken:
            g=mat('Glass',lambda q:q.n('ShaderNodeMixShader',{0:.10,1:q.n('ShaderNodeBsdfTransparent',{0:(.90,.94,.93,1)}).outputs[0],2:q.n('ShaderNodeBsdfGlossy',{0:(1,1,1,1),1:.02}).outputs[0]}).outputs[0],False);S.pane=S.box('pane',(1.9,.004,1.4),O+np.array([0,d+.02,1.45]),g)
        return O
    def swing(S,a=.35,f=5.,seed=1.):
        def up(t): S.lamp.rotation_euler=(a*math.sin(t*f+seed),a*.7*math.sin(t*f*.83+seed*2),0)
        S.up.append(up)
        for i in S.fr(): up(i/30);S.lamp.keyframe_insert('rotation_euler',frame=S.F(i))
        S.up.pop()
    def flicker(S,seq):
        for t,e in seq:S.bulb.data.energy=e;S.bulb.data.keyframe_insert('energy',frame=S.F(t*30))
    def shards(S,n,x,y,z,w,h,vel,t0=.0,spread=.5,seed=3,size=(.02,.16),k=(1.,2.5),front=.0):
        """window glass thrown towards the lens"""
        import wreck
        g=wreck.Wreck(seed);r=g.r
        for i in range(n):
            a=r.uniform(*size)*r.uniform(.5,1.);R=wreck.rotm(np.array([[0,1.,0]]),np.array([r.uniform(0,3)]))[0];g.box((x+r.uniform(-w/2,w/2),y,z+r.uniform(-h/2,h/2)),(a,.004,a*r.uniform(.25,1.)),wreck.GL,R)
        g.finish('Shards',S.X);g.dyn(vel,spread,k,16.,1.);c0=np.array([x,y,z]);g.release(lambda c:t0+np.hypot(c[:,0]-x,c[:,2]-z)*front,.03);g.floor=-9;g.nodust=True;S.W.append(g);return g
    # ---------------------------------------------------------------- inside the vortex
    def eye(S,R=70.,top=1100.,floor=True,spin=.22,bright=1.,flare=.35):
        import world
        from world import NT,mat,pbr
        S.haze(700,(.10,.115,.115));S.tubes=[]
        for j,(k,al) in enumerate(((1.,1.),(.93,.55),(.84,.34))):
            m=bpy.data.materials.new(f'EyeWall{j}');m.use_nodes=True;t=m.node_tree;t.nodes.clear();q=NT(t);uv=q.n('ShaderNodeSeparateXYZ',{0:q.n('ShaderNodeUVMap').outputs[0]});T=q.n('ShaderNodeValue',name='T').outputs[0];z=uv.outputs[1]
            th=q.m('MULTIPLY',q.m('ADD',uv.outputs[0],q.m('ADD',q.m('MULTIPLY',T,spin*(1+.25*j)),q.m('MULTIPLY',z,1.15+.3*j))),2*math.pi)
            def lay(sc,zs,o,det=6): return q.noise(q.n('ShaderNodeCombineXYZ',{0:q.m('MULTIPLY',q.m('COSINE',th),sc),1:q.m('MULTIPLY',q.m('SINE',th),sc),2:q.m('ADD',q.m('MULTIPLY',z,zs),o)}).outputs[0],1.,det,.62,.5)
            a=lay(2.2,26.,j*7.);b=lay(5.5,95.,j*7.+3.);n=q.m('ADD',q.m('MULTIPLY',a,.62),q.m('MULTIPLY',b,.38));sh=q.ramp(n,(.34,(.020,.024,.026)),(.52,(.085,.095,.097)),(.70,(.235,.255,.250)))
            lit=q.m('ADD',.42,q.m('MULTIPLY',q.m('POWER',z,1.1),2.6*bright));side=q.m('ADD',1.,q.m('MULTIPLY',q.m('COSINE',q.m('MULTIPLY',q.m('SUBTRACT',uv.outputs[0],.30),2*math.pi)),.42));fl=q.n('ShaderNodeValue',name='Flash');fl.outputs[0].default_value=0.;fp=q.n('ShaderNodeValue',name='FlashPos')
            dd=q.m('ADD',q.m('POWER',q.m('MULTIPLY',q.m('SUBTRACT',uv.outputs[0],fp.outputs[0]),9.),2.),q.m('POWER',q.m('MULTIPLY',q.m('SUBTRACT',z,.34),4.2),2.));g=q.m('MULTIPLY',fl.outputs[0],q.m('EXPONENT',q.m('MULTIPLY',dd,-1.)))
            st=q.m('ADD',q.m('MULTIPLY',lit,side),q.m('MULTIPLY',g,14.));em=q.n('ShaderNodeEmission',{0:q.mix(q.m('MINIMUM',g,1.),sh,q.mix(n,(.10,.13,.20,1),(.50,.58,.75,1))),1:st}).outputs[0]
            if j==0: o_=em
            else: o_=q.n('ShaderNodeMixShader',{0:q.m('MULTIPLY',q.ramp(n,(.50,0.),(.68,1.)),al),1:q.n('ShaderNodeBsdfTransparent').outputs[0],2:em}).outputs[0]
            q.n('ShaderNodeOutputMaterial',{0:o_});nz,nt=70,128;zz=(np.linspace(0,1,nz)**1.5);tt=np.linspace(0,2*math.pi,nt+1)
            wob=lambda z,a:1+.05*np.sin(3*a+z*9+j)+.035*np.sin(5*a-z*21)+flare*z+.16*np.exp(-z*30)
            V=np.array([(R*k*wob(z,a)*math.cos(a)+26*math.sin(z*3.2),R*k*wob(z,a)*math.sin(a)+18*math.sin(z*2.3),z*top-1) for z in zz for a in tt]);U=[(a/2/math.pi,z) for z in zz for a in tt];n_=nt+1;i=(np.arange(nz-1)[:,None]*n_+np.arange(nt)[None]).ravel();o=world.obj('EyeWall',world.new_mesh('EyeWall',V,np.stack([i,i+1,i+n_+1,i+n_],1),U,[m]),S.X,(0,S.y,0));o.visible_shadow=False;S.tubes.append((o,m))
        def up(t):
            for o,m in S.tubes:m.node_tree.nodes['T'].outputs[0].default_value=t+3
        S.up.append(up)
        if floor:
            def f(q):
                P=q.n('ShaderNodeTexCoord').outputs['Object'];n=q.noise(P,.35,8,.7);g=q.noise(P,6,5,.7);return pbr(q,q.ramp(n,(.35,(.028,.022,.016)),(.62,(.085,.066,.045))),q.ramp(n,(.4,.25),(.6,.85)),Normal=world.bump(q,q.m('ADD',n,q.m('MULTIPLY',g,.25)),.9,.35))
            S.ground(f,200,0.,'TornSoil')
        # the disc of light at the top of the tunnel
        m=bpy.data.materials.new('EyeTop');m.use_nodes=True;t=m.node_tree;t.nodes.clear();q=NT(t);P=q.n('ShaderNodeTexCoord').outputs['Object'];q.n('ShaderNodeOutputMaterial',{0:q.n('ShaderNodeEmission',{0:q.ramp(q.noise(P,.006,6),(.35,(.30,.36,.40)),(.65,(.75,.82,.86))),1:1.5*bright}).outputs[0]});a=np.linspace(0,2*math.pi,48,endpoint=False);world.obj('EyeTop',world.new_mesh('EyeTop',[(R*1.9*math.cos(x),R*1.9*math.sin(x),0) for x in a],[tuple(range(48))],mats=[m]),S.X,(18*0,S.y,top-6))
        S.light('SUN',(0,0,900),1.1*bright,(.80,.92,1.),.2,(.10,.05,0))
    def orbit(S,n,R,z0,z1,w=.9,big=1.,seed=5,rs=(.72,.96)):
        """wreckage circling inside the wall"""
        import wreck
        g=wreck.Wreck(seed);r=g.r
        for i in range(n):g.box((0,0,0),(big*r.uniform(.4,3.4),big*r.uniform(.1,.7),big*r.uniform(.02,.12)),r.choice([wreck.CL,wreck.RW,wreck.SH,wreck.TR]))
        g.finish('Orbit',S.X);ph=r.uniform(0,6.28,n);rr=R*r.uniform(*rs,n);z=z0+(z1-z0)*r.rand(n)**1.4;ww=w*r.uniform(.8,1.2,n);wreckpose=g.local.copy();ax=r.randn(n,3);sp=r.uniform(2,8,n);S.orb=g
        def pose(t):
            a=ph+ww*t;c=np.stack([rr*np.cos(a),S.y+rr*np.sin(a),z+1.6*np.sin(t*2+ph)],1);return np.einsum('nij,nkj->nki',wreck.rotm(ax,sp*t),wreckpose)+c[:,None]
        def up(t):
            me=g.ob.data;me.vertices.foreach_set('co',pose(t).astype('f').ravel());me.attributes['velocity'].data.foreach_set('vector',((pose(t+.004)-pose(t-.004))/.008).astype('f').ravel());me.update();g.ob.update_tag()
        S.up.append(up)
    def flash(S,seq,pos=.3):
        def up(t):
            v=float(np.interp(t,[a for a,_ in seq],[b for _,b in seq]))
            for o,m in S.tubes:m.node_tree.nodes['Flash'].outputs[0].default_value=v;m.node_tree.nodes['FlashPos'].outputs[0].default_value=pos
            L.data.energy=v*9e5
        L=S.light('POINT',(50*math.cos(pos*6.28),S.y+50*math.sin(pos*6.28),250),0,(.7,.82,1.),12);S.up.append(up)
    # ---------------------------------------------------------------- city
    def city(S,rows=9,layers=3,seed=2,width=13.,power=None,tall=1.,y0=0.):
        import world
        from world import mat,pbr,flat
        S.haze(1500,(.150,.166,.160))
        def tower(q):
            G=q.n('ShaderNodeNewGeometry');P=q.n('ShaderNodeSeparateXYZ',{0:G.outputs['Position']});N=q.n('ShaderNodeSeparateXYZ',{0:G.outputs['Normal']});rnd=q.n('ShaderNodeObjectInfo').outputs['Random']
            u=q.n('ShaderNodeMix',{0:q.m('GREATER_THAN',q.m('ABSOLUTE',N.outputs[0]),.5),2:P.outputs[0],3:P.outputs[1]}).outputs[0];cu=q.m('DIVIDE',u,q.m('ADD',1.5,q.m('MULTIPLY',rnd,1.6)));cv=q.m('DIVIDE',P.outputs[2],3.7);fu=q.m('FRACT',cu);fv=q.m('FRACT',cv);gl=q.m('MULTIPLY',q.m('MULTIPLY',q.m('GREATER_THAN',fu,.12),q.m('GREATER_THAN',fv,.26)),q.m('LESS_THAN',N.outputs[2],.5))
            W=q.n('ShaderNodeTexWhiteNoise',{0:q.n('ShaderNodeCombineXYZ',{0:q.m('FLOOR',cu),1:q.m('FLOOR',cv),2:q.m('MULTIPLY',rnd,91.)}).outputs[0]},noise_dimensions='3D');on=q.m('GREATER_THAN',W.outputs[0],.77);pw=q.n('ShaderNodeValue',name='Power');pw.outputs[0].default_value=1e6
            alive=q.m('LESS_THAN',q.m('ADD',P.outputs[1],q.m('MULTIPLY',q.m('SUBTRACT',rnd,.5),160.)),pw.outputs[0]);wall=q.mix(rnd,(.10,.098,.092,1),(.26,.24,.21,1));wall=q.mix(q.noise(G.outputs['Position'],.12,5),wall,(.07,.068,.064,1))
            b=pbr(q,q.mix(gl,wall,(.020,.026,.030,1)),q.mix(gl,(.7,)*3+(1,),(.10,)*3+(1,)),Specular_IOR_Level=.7);e=q.n('ShaderNodeEmission',{0:q.mix(q.n('ShaderNodeSeparateXYZ',{0:W.outputs[1]}).outputs[0],(1.,.55,.22,1),(.95,.86,.70,1)),1:q.m('MULTIPLY',q.m('MULTIPLY',gl,on),q.m('MULTIPLY',alive,q.m('ADD',.012,q.m('MULTIPLY',q.m('POWER',q.n('ShaderNodeSeparateXYZ',{0:W.outputs[1]}).outputs[1],2.2),.17))))}).outputs[0];return q.n('ShaderNodeAddShader',{0:b,1:e}).outputs[0]
        M=mat('Tower',tower);S.tower=M;r=np.random.RandomState(seed)
        S.ground(lambda q:(lambda P:pbr(q,q.mix(q.noise(P,.8,6),(.018,.019,.020,1),(.040,.040,.040,1)),q.ramp(q.noise(P,.22,5),(.42,.05),(.60,.42)),Normal=world.bump(q,q.noise(P,30,4),.25,.006),Specular_IOR_Level=.6))(q.n('ShaderNodeTexCoord').outputs['Object']),27000,0.,'WetStreet')
        S.bl=[]
        for i in range(rows):
            for j in range(layers):
                for sd in(-1,1):
                    w,d=r.uniform(20,30),r.uniform(24,34);h=tall*r.choice([22,34,48,70,105,150],p=[.18,.24,.22,.18,.12,.06])*r.uniform(.8,1.2);x=sd*(width+w/2+j*46+r.uniform(0,3));y=S.y+y0+i*48+r.uniform(-3,3)
                    o=S.box('Tower',(w,d,h),(x,y,h/2),M);S.bl.append((x,y,w,d,h))
                    if h>40: S.box('Tower',(w*.62,d*.6,h*.16),(x,y,h*1.08),M)
                    S.box('Kerb',(w+4,d+5,.16),(x-sd*1.5,y,.06),mat('Kerb',flat((.13,.128,.12),.45)))
                    if j==0: S.box('Shop',(.5,d*.92,3.2),(x-sd*(w/2+.12),y,1.7),mat('Shop',lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.02,.02,.02,1),'Roughness':.1,'Emission Color':(1,.72,.42,1),'Emission Strength':.09}).outputs[0]))
        wl=mat('LaneW',flat((.42,.42,.40),.35))
        for i in range(70):
            for x in(-3.6,0.,3.6): S.box('ln',(.14,2.6,.006),(x,S.y+y0-20+i*7.,.004),wl if x else mat('LaneY',flat((.36,.24,.05),.35)))
        st=mat('LampSteel',flat((.05,.05,.052),.4,Metallic=.6))
        for i in range(rows*2):
            for sd in(-1,1): X=sd*(width-3.2);Y=S.y+y0-14+i*24+(12 if sd>0 else 0);S.tube('lamp',[(X,Y,0),(X,Y,8.2),(X-sd*.5,Y,8.8),(X-sd*2.2,Y,9.)],.08,st);S.box('lh',(.8,.28,.12),(X-sd*2.4,Y,8.95),mat('LampHead',lambda q:q.n('ShaderNodeEmission',{0:(1,.70,.38,1),1:2.2}).outputs[0]))
        return S
def render_shot(k,frames,pct,spp,out):
    """frames: indices inside the shot"""
    import world,render_scene as RS,time
    d=SH[k];S=Stage(d,pct,spp);d['fn'](S);sc=S.sc;t0=time.time()
    for fn in S.late: fn()
    from mathutils import Matrix
    cd=bpy.data.cameras.new('cam');cd.clip_end=30000;cd.clip_start=.03;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;co=bpy.data.objects.new('ShotCamera',cd);sc.collection.objects.link(co);sc.camera=co;co.rotation_mode='QUATERNION';pq=None
    for i in S.fr():
        M,p,foc=mat_of(S.cam(i/30));m=np.eye(4);m[:3,:3]=M;m[:3,3]=p;L,Q,_=Matrix(m.tolist()).decompose()
        if pq and pq.dot(Q)<0:Q.negate()
        pq=Q;co.location=L;co.rotation_quaternion=Q;cd.lens=foc
        for ob,pt in((co,'location'),(co,'rotation_quaternion'),(cd,'lens')):ob.keyframe_insert(pt,frame=S.F(i))
    os.makedirs(out,exist_ok=True)
    for i in frames:
        f=d['a']+i;fn=f'{out}/{f:04d}.exr'
        if os.path.exists(fn) and not os.environ.get('FORCE'): continue
        t=i/30;bf=S.F(i);sc.frame_set(bf)
        if S.road_:
            world.update(bf,S.s)
            if d['calm']:
                for sk,seed,gain in world.SK:
                    for b in sk.key_blocks[1:]:b.value*=.05
        if S.plate:RS.set_plate(sc,min(bf,shots.SHOTS[S.s][1]-1),S.vv)
        else:
            sc.world.node_tree.nodes['PlateF'].inputs[1].default_value=(0,0,-1);S.vv.outputs[0].default_value=d['id']*.7+t*.04
        for u in S.up:u(t)
        for w in S.W:w.set(t)
        sc.cycles.seed=f;P=np.concatenate([p for p in(dustof(w,wi,t,d) for wi,w in enumerate(S.W)) if len(p)] or [np.zeros((0,6))])
        A=mat_of(S.cam(t));B=mat_of(S.cam(t+1/75));tmp=fn[:-4]+f'.tmp{os.getpid()}.exr';sc.render.filepath=tmp;t1=time.time();bpy.ops.render.render(write_still=True)
        np.savez(fn[:-4]+'.npz',P=P,M0=A[0],p0=A[1],f0=A[2],M1=B[0],p1=B[1],f1=B[2]);os.replace(tmp,fn);print(f'SHOT {k} {i} f{f} {time.time()-t1:.1f}s (since start {time.time()-t0:.0f})',flush=True)
def dustof(w,wi,t,d):
    if getattr(w,'nodust',False) or not (w.tr<50).any() or (w.tr<0).all(): return np.zeros((0,6))
    r=np.random.RandomState(wi+7);g=np.where(w.tr<50)[0];g=g[r.rand(len(g))<min(1,420/len(g))];age=t-w.tr[g];ok=(age>0)&(age<1.1);g=g[ok];age=age[ok]
    if not len(g): return np.zeros((0,6))
    K=3.;e=(1-np.exp(-K*age))/K;return np.c_[w.c[g]+(w.U[g]*.55)*(age-e)[:,None],age,g%10,np.full(len(g),getattr(w,'puff',1.5))]
