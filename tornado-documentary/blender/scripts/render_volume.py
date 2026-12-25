"""PASS A - Cycles volumetric render of tornado + storm base + sky.  usage: render_volume.py f0 f1 step [scale%] [spp]"""
import bpy,sys,os,math,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import glob; sys.path.append(os.path.dirname(glob.glob(sys.prefix+'/lib/python3*/site-packages/bpy/*/python/lib/python3*/site-packages/openvdb*.so')[0]))
import openvdb, shots, vortex
ROOT=os.path.dirname(os.path.dirname(HERE)); CACHE=ROOT+'/cache/vdb'; os.makedirs(CACHE,exist_ok=True)
OUT=ROOT+'/renders/volume'; os.makedirs(OUT,exist_ok=True)
GRID={1:(4.6,1440,760),2:(3.8,1240,620),3:(3.2,1060,520),4:(2.9,940,480),5:(2.5,760,430)}
def bake(f,q=1.0,path=None):
    P,T,t=shots.tornado(f); s=shots.shot_of(int(f)); dx,wid,dep=GRID[s]; dx/=q
    M,pos,foc,_=shots.camera(f)
    a=math.atan2(P[0]-shots.LANE_X,P[1]-shots.car(shots.SHOTS[s][0])['y'])   # grid -y axis faces camera
    top=shots.CLOUD_BASE*1.12 if s!=5 else 500
    nx=int(wid/dx);ny=int(dep/dx);nz=int(top/dx)
    D,U=vortex.field(nx,ny,nz,-wid/2,-dep*.62,dx,dx,t+T['seed']*7,T['seed'],T['r'],shots.CLOUD_BASE)
    if ny>8:   # feather box borders
        r=np.clip(np.minimum(np.arange(nx),np.arange(nx)[::-1])/ (nx*.08),0,1).astype('f'); D*=r[:,None,None]
    L=vortex.shade(D,dx,dx)
    g=openvdb.FloatGrid();g.copyFromArray(D,tolerance=.004);g.name='density'
    l=openvdb.FloatGrid();l.copyFromArray(D*L,tolerance=.002);l.name='lum'
    u=openvdb.FloatGrid();u.copyFromArray(D*L*U,tolerance=.002);u.name='dustlum'
    tr=openvdb.createLinearTransform(dx); 
    for G in(g,l,u): G.transform=tr
    path=path or f'{CACHE}/v_{os.getpid()}_{int(f):04d}.vdb'; openvdb.write(path,grids=[g,l,u])
    c,sn=math.cos(-a),math.sin(-a); o=np.array([-wid/2,-dep*.62]); loc=(P[0]+c*o[0]-sn*o[1],P[1]+sn*o[0]+c*o[1],0)
    return path,loc,-a
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,b in k.items():
        if a[0]=='i' and a[1:].isdigit(): n.inputs[int(a[1:])].default_value=b
        else: setattr(n,a,b)
    return n
def sky_world(sc):
    """overcast storm deck: view ray hits plane at cloud base, layered noise, bright rain gap at the horizon"""
    w=bpy.data.worlds.get('StormSky') or bpy.data.worlds.new('StormSky'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); L=nt.links.new
    tc=N(nt,'ShaderNodeTexCoord'); sp=N(nt,'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],sp.inputs[0])
    mz=N(nt,'ShaderNodeMath',operation='MAXIMUM',i1=.045); L(sp.outputs[2],mz.inputs[0])
    dv=[N(nt,'ShaderNodeMath',operation='DIVIDE') for _ in'xy']
    for i,d in enumerate(dv): L(sp.outputs[i],d.inputs[0]); L(mz.outputs[0],d.inputs[1])
    cb=N(nt,'ShaderNodeCombineXYZ'); L(dv[0].outputs[0],cb.inputs[0]); L(dv[1].outputs[0],cb.inputs[1])
    vv=N(nt,'ShaderNodeValue',name='SkyTime',label='SkyTime'); L(vv.outputs[0],cb.inputs[2])
    n1=N(nt,'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=.55;n1.inputs['Detail'].default_value=7;n1.inputs['Roughness'].default_value=.55;n1.inputs['Distortion'].default_value=.6
    n2=N(nt,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=2.1;n2.inputs['Detail'].default_value=6;n2.inputs['Roughness'].default_value=.6;n2.inputs['Distortion'].default_value=1.1
    L(cb.outputs[0],n1.inputs['Vector']);L(cb.outputs[0],n2.inputs['Vector'])
    mx=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD',i1=.68); L(n1.outputs[0],mx.inputs[0])
    m2=N(nt,'ShaderNodeMath',operation='MULTIPLY',i1=.32); L(n2.outputs[0],m2.inputs[0]); L(m2.outputs[0],mx.inputs[2])
    cr=N(nt,'ShaderNodeValToRGB'); L(mx.outputs[0],cr.inputs[0]); e=cr.color_ramp.elements
    e[0].position=.33;e[0].color=(.013,.016,.018,1);e[1].position=.68;e[1].color=(.090,.099,.100,1)
    # horizon gradient by elevation
    hr=N(nt,'ShaderNodeValToRGB'); L(sp.outputs[2],hr.inputs[0]); h=hr.color_ramp; 
    h.elements[0].position=0;h.elements[0].color=(1,1,1,1);h.elements[1].position=.42;h.elements[1].color=(0,0,0,1)
    x=h.elements.new(.10);x.color=(.86,.86,.86,1);x=h.elements.new(.24);x.color=(.35,.35,.35,1)
    mc=N(nt,'ShaderNodeMix',data_type='RGBA'); L(hr.outputs[0],mc.inputs[0]); L(cr.outputs[0],mc.inputs[6]); mc.inputs[7].default_value=(.215,.236,.226,1)
    bg=N(nt,'ShaderNodeBackground'); L(mc.outputs[2],bg.inputs[0]); o=N(nt,'ShaderNodeOutputWorld'); L(bg.outputs[0],o.inputs[0]); return vv
def vol_mat():
    m=bpy.data.materials.new('TornadoVolume');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links.new
    a,b,c=[N(nt,'ShaderNodeAttribute',attribute_name=n) for n in('density','lum','dustlum')]
    # sub-voxel erosion so the volume keeps detail beyond grid resolution
    tc=N(nt,'ShaderNodeTexCoord'); nz=N(nt,'ShaderNodeTexNoise',name='Micro'); nz.inputs['Scale'].default_value=.075; nz.inputs['Detail'].default_value=4; nz.inputs['Roughness'].default_value=.62
    L(tc.outputs['Object'],nz.inputs['Vector'])
    mr=N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=.32;mr.inputs[2].default_value=.68;mr.inputs[3].default_value=.45;mr.inputs[4].default_value=1.5; L(nz.outputs[0],mr.inputs[0])
    SIG=N(nt,'ShaderNodeValue',name='Sigma'); SIG.outputs[0].default_value=.034
    def mul(x,y):
        q=N(nt,'ShaderNodeMath',operation='MULTIPLY');L(x,q.inputs[0]);L(y,q.inputs[1]);return q.outputs[0]
    k=mul(mr.outputs[0],SIG.outputs[0]) if os.environ.get('MICRO') else SIG.outputs[0]; dens=mul(a.outputs['Fac'],k)
    sub=N(nt,'ShaderNodeMath',operation='SUBTRACT');L(b.outputs['Fac'],sub.inputs[0]);L(c.outputs['Fac'],sub.inputs[1])
    ab=N(nt,'ShaderNodeVolumeAbsorption'); ab.inputs[0].default_value=(0,0,0,1); L(dens,ab.inputs[1])
    e1=N(nt,'ShaderNodeEmission'); e1.inputs[0].default_value=(.110,.124,.125,1); L(mul(sub.outputs[0],k),e1.inputs[1])
    e2=N(nt,'ShaderNodeEmission'); e2.inputs[0].default_value=(.094,.083,.068,1); L(mul(c.outputs['Fac'],k),e2.inputs[1])
    s1=N(nt,'ShaderNodeAddShader');s2=N(nt,'ShaderNodeAddShader');L(ab.outputs[0],s1.inputs[0]);L(e1.outputs[0],s1.inputs[1]);L(s1.outputs[0],s2.inputs[0]);L(e2.outputs[0],s2.inputs[1])
    o=N(nt,'ShaderNodeOutputMaterial');L(s2.outputs[0],o.inputs['Volume']);return m
def rz(a): return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
def set_cam(sc,f,cam,loc,a):
    """the whole set is rotated so the grid stays axis aligned (much faster traversal)"""
    from mathutils import Matrix
    M,pos,foc=shots.plate_camera(f); R=rz(a); m=np.eye(4);m[:3,:3]=R@M;m[:3,3]=R@pos; cam.matrix_world=Matrix(m.tolist())
    cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36;cam.data.sensor_width=36*9/16;cam.data.lens=foc
    return R@np.array(loc)
def hor(f):
    M,pos,foc=shots.plate_camera(f); e=math.asin(-M[2,2]); return 960+foc/36*1920*math.tan(e)
def main():
    a=sys.argv[1:]; f0,f1,st=map(int,a[:3]); pct=int(a[3]) if len(a)>3 else 50; spp=int(a[4]) if len(a)>4 else 12; q=float(a[5]) if len(a)>5 else 1.
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; C=sc.cycles
    C.samples=spp;C.use_denoising=False;C.volume_biased=True;C.volume_step_rate=float(os.environ.get('VSR','3'));C.volume_max_steps=512;C.volume_bounces=0;C.max_bounces=0;C.use_adaptive_sampling=False;C.pixel_filter_type='BLACKMAN_HARRIS'
    r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='16';r.use_persistent_data=False
    sc.view_settings.view_transform='Raw'
    vv=sky_world(sc);mat=vol_mat();cd=bpy.data.cameras.new('cam');cd.clip_end=20000;cam=bpy.data.objects.new('cam',cd);sc.collection.objects.link(cam);sc.camera=cam
    r.use_border=True;r.use_crop_to_border=False;r.border_min_x=0;r.border_max_x=1;r.border_max_y=1
    for f in range(f0,f1,st):
        fn=f'{OUT}/{f:04d}.exr'
        if os.path.exists(fn) and not os.environ.get('FORCE'): continue
        t0=time.time();p,loc,ra=bake(f,q);t1=time.time()
        vd=bpy.data.volumes.new('v');vd.filepath=p;vo=bpy.data.objects.new('v',vd);vd.materials.append(mat);sc.collection.objects.link(vo);vo.location=set_cam(sc,f,cam,loc,-ra)
        vv.outputs[0].default_value=shots.TORNADO[shots.shot_of(f)]['seed']*3.1+f/30*.035;C.seed=f
        hz=min(hor(f),1879); r.border_min_y=max(0,1-(hz+26)/1920)
        r.filepath=fn;bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(vo);bpy.data.volumes.remove(vd);os.remove(p);print(f'VOL {f} bake {t1-t0:.1f} render {time.time()-t1:.1f}',flush=True)
if __name__=='__main__': main()
