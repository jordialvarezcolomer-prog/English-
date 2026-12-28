"""Daylight stage for the volcano: real relief and satellite colour of Osorno, sun and sky, lava streams traced down the slopes, trees, grass; people and car come from episode 1."""
import sys,os,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));R0=os.path.dirname(HERE);EP=os.path.dirname(R0)+'/ep01-tornado';sys.path[:0]=[HERE,EP+'/scripts',os.path.dirname(os.path.dirname(R0))+'/tornado-documentary/blender/scripts']
import bpy,cv2,kit,world,shots
from world import mat,pbr,bump
from kit import hh,shake,look
AZ,EL=math.radians(292),math.radians(38)        # afternoon sun, west-north-west (southern hemisphere)
SUN=np.array([math.sin(AZ)*math.cos(EL),math.cos(AZ)*math.cos(EL),math.sin(EL)])
_z=np.load(R0+'/cache/dem.npz');_s=np.load(R0+'/cache/sat_20211206.npz')
NEAR,FAR=_z['near'],_z['far']
def height(x,y):
    """metres above sea at east/north offsets from the summit area (bilinear)"""
    x,y=np.asarray(x,np.float32),np.asarray(y,np.float32);s=x.shape;x=np.atleast_2d(x) if x.ndim<2 else x;y=np.atleast_2d(y) if y.ndim<2 else y;a=cv2.remap(NEAR,(x+9000)/15,(y+9000)/15,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);b=cv2.remap(FAR,(x+45000)/75,(y+45000)/75,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);return np.where((abs(x)<8900)&(abs(y)<8900),a,b).reshape(s)
SUM=np.array([30.,60.,2650.])
def lava_map(n=2048,half=4500.):
    """incandescent streams: paths of steepest descent from the crater rim over the real relief, painted into a map (r=heat, g=melted snow/ash)"""
    fn=R0+'/cache/lava.png'
    if os.path.exists(fn): return
    r=np.random.RandomState(12);H=np.zeros((n,n),np.float32);W=np.zeros((n,n),np.float32);gs=cv2.GaussianBlur(NEAR,(0,0),1.2);px=2*half/n
    for a,L,w in((252,2300,20),(268,3100,30),(296,1500,16),(222,2500,24),(180,1800,20),(335,2300,20),(60,2200,24),(120,2600,24)):
        for br in range(2):
            p=np.array([SUM[0]+150*math.sin(math.radians(a)),SUM[1]+150*math.cos(math.radians(a))]);v=np.zeros(2);l=0.;LL=L*(1 if br==0 else r.uniform(.4,.8));sd=r.rand(2)*50
            while l<LL:
                i,j=(p[1]+9000)/15,(p[0]+9000)/15;I,Jj=int(i),int(j);g=np.array([gs[I,Jj+1]-gs[I,Jj-1],gs[I+1,Jj]-gs[I-1,Jj]]);g=-g/(np.linalg.norm(g)+1e-6);t=np.array([-g[1],g[0]]);m=math.sin(l*.011+sd[0])*.35+math.sin(l*.037+sd[1])*.35+br*(.18 if br==1 else -.18)
                v=v*.6+.4*(g+t*m);v/=np.linalg.norm(v)+1e-9;p=p+v*4;l+=4;q=(int((p[0]+half)/px),int((p[1]+half)/px));k=max(0.,1-l/LL)**.45;cv2.circle(H,q,max(1,int(w*(.35+.65*k)*(1 if br==0 else .55)/px/2)),float(.35+.65*k),-1);cv2.circle(W,q,int(w*2.6/px),1.,-1)
    H=cv2.GaussianBlur(H,(0,0),.8);W=cv2.GaussianBlur(W,(0,0),7);cv2.imwrite(fn,(np.dstack([0*H,W,H])[::-1]*255).astype('u1'))
def colour_maps():
    for k in('near','far'):
        fn=f'{R0}/cache/col_{k}.exr'
        if not os.path.exists(fn):
            a=_s[k].copy();b=cv2.GaussianBlur(a,(0,0),1.);a=np.clip(a+(a-b)*.6,.004,.92);m=a.mean(-1,keepdims=True);a=np.where(m<.25,m+(a-m)*1.12,a);os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
            im=bpy.data.images.new(k,a.shape[1],a.shape[0],float_buffer=True);im.pixels.foreach_set(np.dstack([a,np.ones(a.shape[:2],np.float32)]).astype(np.float32).ravel());im.filepath_raw=fn;im.file_format='OPEN_EXR';im.save();bpy.data.images.remove(im)
def m_terrain(k,half,O,lava):
    def f(q):
        P=q.n('ShaderNodeVectorMath',{0:q.n('ShaderNodeNewGeometry').outputs['Position'],1:tuple(O)}).outputs[0];s=q.n('ShaderNodeSeparateXYZ',{0:P});x,y,z=s.outputs
        uv=lambda h:q.n('ShaderNodeCombineXYZ',{0:q.m('ADD',q.m('DIVIDE',x,2*h),.5),1:q.m('ADD',q.m('DIVIDE',y,2*h),.5)}).outputs[0]
        im=q.n('ShaderNodeTexImage',{0:uv(half)},interpolation='Cubic',extension='EXTEND');im.image=bpy.data.images.load(f'{R0}/cache/col_{k}.exr',check_existing=True);im.image.colorspace_settings.name='Linear Rec.709';c=im.outputs[0];n1=q.noise(P,.045,6,.62);n2=q.noise(P,.3,4,.65)
        lum=q.n('ShaderNodeRGBToBW',{0:c}).outputs[0];snow=q.ramp(lum,(.22,0.),(.42,1.));c=q.n('ShaderNodeMix',{0:q.m('SUBTRACT',1.,q.m('MULTIPLY',snow,.75)),6:c,7:q.ramp(q.m('ADD',q.m('MULTIPLY',n1,.6),q.m('MULTIPLY',n2,.4)),(.3,(.62,.62,.62)),(.7,(1.36,1.36,1.36)))},data_type='RGBA',blend_type='MULTIPLY').outputs[2]
        b=q.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.9,'Specular IOR Level':.2,'Normal':bump(q,q.m('ADD',q.m('MULTIPLY',n1,9.),q.m('MULTIPLY',n2,2.)),.55,1.)})
        if k=='far' or lava is None:
            wt=q.m('MULTIPLY',q.m('LESS_THAN',z,58. if k=='near' else 60.),q.m('LESS_THAN',lum,.06));w=q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.004,.012,.020,1),'Roughness':.12,'Normal':bump(q,q.noise(P,.05,4),.25,3.)}).outputs[0];return q.n('ShaderNodeMixShader',{0:wt,1:b.outputs[0],2:w}).outputs[0]
        wt=q.m('MULTIPLY',q.m('LESS_THAN',z,58.),q.m('LESS_THAN',lum,.06));w=q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.004,.012,.020,1),'Roughness':.12,'Normal':bump(q,q.noise(P,.05,4),.25,3.)}).outputs[0]
        L=q.n('ShaderNodeTexImage',{0:uv(4500.)},extension='CLIP');L.image=bpy.data.images.load(R0+'/cache/lava.png',check_existing=True);L.image.colorspace_settings.name='Non-Color';t=q.n('ShaderNodeSeparateColor',{0:L.outputs[0]});h=t.outputs[0];me=q.m('MULTIPLY',t.outputs[1],q.ramp(q.noise(P,.02,5,.6),(.35,.35),(.6,1.)))
        c2=q.mix(q.m('MULTIPLY',me,.88),c,(.045,.038,.034,1));q.t.links.new(c2,b.inputs['Base Color']);cr=q.noise(P,.09,5,.7);hot=q.m('MULTIPLY',h,q.ramp(cr,(.36,.10),(.56,1.)));hot=q.m('MULTIPLY',hot,lava)
        q.t.links.new(q.ramp(hot,(.0,(1.,.03,.0)),(.55,(1.,.10,.008)),(1.,(1.,.30,.045))),b.inputs['Emission Color']);q.t.links.new(q.m('MULTIPLY',q.m('POWER',hot,1.9),17.),b.inputs['Emission Strength']);return q.n('ShaderNodeMixShader',{0:wt,1:b.outputs[0],2:w}).outputs[0]
    return f
class Day(kit.Stage):
    def __init__(S,n,O=(0,0,0),pct=60,spp=16,id=1,lava=None,terrain=True,shutter=.4,wind=.4,hole=None):
        S.d=dict(id=id,calm=True,rain=.3);S.s=2;S.n=n;S.f0=10;S.y=0.;S.up=[];S.W=[];S.T=n/30;S.O=np.array(O,float);S.exit=[];S.late=[];S.plate=False;S.road_=False;S.hairwind=(-.6,-.3,.1);S.wind=wind
        bpy.ops.wm.read_factory_settings(use_empty=True);S.sc=sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles;sc.render.fps=30;C.samples=spp;C.use_adaptive_sampling=False;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_input_passes='RGB_ALBEDO_NORMAL';C.denoising_prefilter='FAST'
        C.max_bounces=5;C.diffuse_bounces=2;C.glossy_bounces=3;C.transmission_bounces=4;C.transparent_max_bounces=12;C.caustics_reflective=False;C.caustics_refractive=False;C.sample_clamp_indirect=4
        r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16';r.use_persistent_data=True;r.use_motion_blur=True;r.motion_blur_shutter=shutter;r.film_transparent=False;sc.view_settings.view_transform='Raw';sc.view_layers[0].use_pass_z=True
        w=bpy.data.worlds.new('Sky');sc.world=w;w.use_nodes=True;nt=w.node_tree;nt.nodes.clear();q=world.NT(nt);sk=q.n('ShaderNodeTexSky');sk.sky_type='MULTIPLE_SCATTERING';sk.sun_disc=False;sk.sun_elevation=EL;sk.sun_rotation=AZ;sk.altitude=400;sk.air_density=1.;sk.aerosol_density=.7;S.sky=sk;bg=q.n('ShaderNodeBackground',{0:sk.outputs[0],1:.115});ou=q.n('ShaderNodeOutputWorld');nt.links.new(bg.outputs[0],ou.inputs[0]);w.cycles.sampling_method='MANUAL';w.cycles.sample_map_resolution=256
        l=bpy.data.lights.new('Sun','SUN');l.energy=3.6;l.color=(1.,.90,.76);l.angle=.009;S.sunl=l;o=bpy.data.objects.new('Sun',l);sc.collection.objects.link(o);from mathutils import Vector;o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector(SUN).to_track_quat('Z','Y')
        S.X=S.coll('Extra');S.PC=bpy.data.collections.new('People');S.calm=1.;world.haze_group().nodes['HazeL'].outputs[0].default_value=1e12
        if terrain: S.terrain(lava,hole)
    def terrain(S,lava,hole):
        colour_maps();lava_map()
        def grid(n,half,k,cut=None):
            a=np.linspace(-half,half,n);X,Y=np.meshgrid(a,a);Z=height(X,Y);i=np.arange(n*(n-1)).reshape(n-1,n)[:,:-1].ravel();V=np.stack([X,Y,Z],-1).reshape(-1,3)
            if k=='near':
                r=cv2.GaussianBlur(np.random.RandomState(5).normal(size=(n,n)).astype(np.float32),(0,0),1.3)*1.6+cv2.GaussianBlur(np.random.RandomState(6).normal(size=(n,n)).astype(np.float32),(0,0),4)*6.;sl=cv2.GaussianBlur(np.hypot(*np.gradient(Z,a[1]-a[0])).astype(np.float32),(0,0),2);V[:,2]+=(r*np.clip(sl*2.2,0,1)).ravel()
            F=np.stack([i,i+1,i+n+1,i+n],1);c=V[F].mean(1)
            if cut is not None:F=F[~((abs(c[:,0])<cut)&(abs(c[:,1])<cut))]
            if hole is not None and k=='near':F=F[np.hypot(c[:,0]-S.O[0],c[:,1]-S.O[1])>hole]
            m=mat('Terr_'+k,m_terrain(k,half if k=='far' else 9000.,S.O,lava),False);o=world.obj('Terr_'+k,world.new_mesh('Terr_'+k,V,F,mats=[m]),S.X,tuple(-S.O));o.cycles.use_motion_blur=False;return o
        k=1 if not S.road_ else 2;grid(2000//k+1,8900.,'near');grid(900//k+1,44900.,'far',8850.)
    def roadset(S,s=2,off=4,ox=0.,oy=-5600.,lava=.9,clear=(),cut=470.,sign=False):
        """episode 1's country road, dried out and in sunlight, laid on the southern slope with the volcano at its end"""
        S.s=s;S.f0=shots.SHOTS[s][0]+off;S.y=shots.car(shots.SHOTS[s][0])['y'];kit.Stage.road(S,clear);S.O=np.array([ox,oy-S.y,float(height(ox,oy+cut))-7.]);world.haze_group().nodes['HazeL'].outputs[0].default_value=1e12
        import bmesh
        for nm in('Road','Fields'):
            o=bpy.data.objects[nm];b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[f for f in b.faces if math.hypot(f.calc_center_median().x,f.calc_center_median().y-S.y)>cut+(6 if nm=='Fields' else 0)],context='FACES');b.to_mesh(o.data);b.free()
        for o in list(bpy.data.collections['Trees'].objects):
            if not o.name.startswith('src_') and o.location.y-S.y>cut:bpy.data.objects.remove(o)
        if not sign:
            for e in world.SIGN: 
                for c in e.children_recursive:c.hide_render=True
        for m in bpy.data.materials:                                  # storm-dark leaves and grass back to midday green, asphalt dry
            for n in m.node_tree.nodes if m.node_tree else ():
                if m.name.startswith('leaf_') and n.type=='MIX' and n.blend_type=='MIX' and n.data_type=='RGBA':
                    for k in(6,7):c=n.inputs[k].default_value;n.inputs[k].default_value=(min(c[0]*1.9,1),min(c[1]*1.9,1),min(c[2]*1.5,1),1)
        S.dry();S.terrain(lava,cut)
        r=np.random.RandomState(77);T=bpy.data.collections['Trees'];src=[o.data for o in T.objects if o.name.startswith('src_') and 'bush' not in o.name]
        for i in range(520):                                          # forest edge where the fields meet the real slope
            a=r.uniform(-.75,.75);d=r.uniform(330,900);x,y=math.sin(a)*d,math.cos(a)*d
            if abs(x)<9 and d<420: continue
            h=r.uniform(11,21);z=float(height(ox+x,oy+y))-S.O[2] if d>cut else float(world.ground_z(x,y));o=world.obj('t',src[r.randint(len(src))],T,(x,S.y+y,z-.3),(0,0,r.uniform(0,6.28)),(h,h,h*r.uniform(.9,1.15)));o.cycles.use_motion_blur=False
        return S
    def dry(S):
        def road(q):
            P=q.n('ShaderNodeTexCoord').outputs['Object'];x=q.n('ShaderNodeSeparateXYZ',{0:P}).outputs[0];ax=q.m('ABSOLUTE',x);f=q.noise(P,60,3,.7);b=q.noise(P,.5,5,.6);st=q.noise(q.n('ShaderNodeMapping',{0:P,3:(1.,.05,1.)}).outputs[0],2.2,4,.6)
            c=q.ramp(q.m('ADD',q.m('MULTIPLY',f,.45),q.m('ADD',q.m('MULTIPLY',b,.3),q.m('MULTIPLY',st,.25))),(.3,(.050,.050,.052)),(.72,(.155,.150,.145)));ck=q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeMix',{0:.12,4:P,5:q.n('ShaderNodeTexNoise',{'Vector':P,'Scale':1.3,'Detail':4}).outputs[1]},data_type='VECTOR').outputs[1],'Scale':.33},feature='DISTANCE_TO_EDGE').outputs[0]
            c=q.mix(q.m('MULTIPLY',q.m('LESS_THAN',ck,.009),.75),c,(.014,.014,.014,1));w=q.ramp(q.noise(P,7,6,.75),(.34,.15),(.52,1.));y=q.m('MULTIPLY',q.m('GREATER_THAN',ax,.07),q.m('LESS_THAN',ax,.18));e=q.m('MULTIPLY',q.m('GREATER_THAN',ax,3.32),q.m('LESS_THAN',ax,3.45))
            c=q.mix(q.m('MULTIPLY',y,w),c,(.62,.40,.045,1));c=q.mix(q.m('MULTIPLY',e,w),c,(.62,.61,.57,1));return pbr(q,c,.82,Specular_IOR_Level=.35,Normal=bump(q,f,.5,.006))
        def field(q):
            P=q.n('ShaderNodeTexCoord').outputs['Object'];a=q.noise(P,.05,5,.6);b=q.noise(P,1.7,5,.7);c=q.noise(P,24,3,.7);k=q.m('ADD',q.m('MULTIPLY',a,.45),q.m('ADD',q.m('MULTIPLY',b,.3),q.m('MULTIPLY',c,.25)));return pbr(q,q.ramp(k,(.30,(.040,.062,.014)),(.5,(.085,.115,.028)),(.70,(.165,.165,.060))),.95,Specular_IOR_Level=.15,Normal=bump(q,c,.8,.05))
        def blade(q):
            t=q.n('ShaderNodeTexCoord').outputs['UV'];s=q.n('ShaderNodeSeparateXYZ',{0:t}).outputs;c=q.mix(q.m('MULTIPLY',s[1],.9),q.mix(s[0],(.022,.045,.008,1),(.045,.060,.014,1)),q.mix(s[0],(.10,.17,.030,1),(.23,.23,.075,1)));b=q.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.6,'Specular IOR Level':.3}).outputs[0];return q.n('ShaderNodeMixShader',{0:.35,1:b,2:q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]}).outputs[0]
        for old,nm,fn in(('WetAsphalt','Dry',road),('Field','FieldSun',field),('Grass','GrassSun',blade)):
            n=mat(nm,fn,False);o=bpy.data.materials.get(old)
            if o:o.user_remap(n)
    def look(S,p,q,f,roll=0.):
        az,el=look(p,q);return p,az,el,roll,f
    def render(S,frames,out):
        import time;from mathutils import Matrix
        for fn in S.late:fn()
        sc=S.sc;cd=bpy.data.cameras.new('cam');cd.clip_end=120000;cd.clip_start=.04;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;co=bpy.data.objects.new('ShotCamera',cd);sc.collection.objects.link(co);sc.camera=co;co.rotation_mode='QUATERNION';pq=None
        for i in S.fr():
            M,p,foc=kit.mat_of(S.cam(i/30));m=np.eye(4);m[:3,:3]=M;m[:3,3]=p;L,Q,_=Matrix(m.tolist()).decompose()
            if pq and pq.dot(Q)<0:Q.negate()
            pq=Q;co.location=L;co.rotation_quaternion=Q;cd.lens=foc
            for ob,pt in((co,'location'),(co,'rotation_quaternion'),(cd,'lens')):ob.keyframe_insert(pt,frame=S.F(i))
        os.makedirs(out,exist_ok=True);T0=time.time()
        for i in frames:
            fn=f'{out}/{i:04d}.exr'
            if os.path.exists(fn) and not os.environ.get('FORCE'): continue
            t=i/30;sc.frame_set(S.F(i))
            if S.road_ and not getattr(S,'wset',False):          # plants hold one wind pose: re-posing them each frame cost most of the render time
                S.wset=True;world.update(S.F(i),S.s)
                for sk,seed,gain in world.SK:
                    for b in sk.key_blocks[1:]:b.value*=S.calm
            for u in S.up:u(t)
            for w in S.W:w.set(t)
            sc.cycles.seed=i+S.d['id']*1000;tmp=fn[:-4]+f'.tmp{os.getpid()}.exr';sc.render.filepath=tmp;t1=time.time();bpy.ops.render.render(write_still=True);C=[kit.mat_of(S.cam(t+k*.4/30/3-.2/30)) for k in range(4)]
            np.savez(fn[:-4]+'.npz',O=S.O,M=np.stack([c[0] for c in C]),p=np.stack([c[1] for c in C]),f=np.array([c[2] for c in C]));os.replace(tmp,fn);print(f'SHOT {S.d["id"]} {i} {time.time()-t1:.1f}s (since {time.time()-T0:.0f})',flush=True)
