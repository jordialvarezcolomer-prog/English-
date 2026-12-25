"""PASS B - Cycles render of the 3D environment (and the car in shot 3), lit and backed by the storm plates.
usage: render_scene.py frames(comma or a-b[:step]) [scale%] [spp] [--save file.blend] [--out dir]"""
import bpy,sys,os,math,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import shots,world
from world import NT
ROOT=world.ROOT
def storm_world(sc):
    import types
    src=open(HERE+'/render_volume.py').read(); ns={'bpy':bpy,'np':np,'math':math}; i=src.index('def N(nt');j=src.index('def vol_mat'); exec(src[i:j],ns); vv=ns['sky_world'](sc); w=sc.world; nt=w.node_tree; q=NT(nt)
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); fallback=bg.inputs[0].links[0].from_socket
    d=q.n('ShaderNodeTexCoord').outputs['Generated']; A=[]
    for k in 'RUF':
        n=q.n('ShaderNodeVectorMath',{0:d},operation='DOT_PRODUCT',name='Plate'+k); A.append(n.outputs['Value'])
    fo=q.n('ShaderNodeValue',name='PlateFocal').outputs[0]; c=q.m('MAXIMUM',A[2],.02)
    u=q.m('ADD',.5,q.m('MULTIPLY',q.m('DIVIDE',A[0],c),q.m('DIVIDE',fo,20.25))); v=q.m('ADD',.5,q.m('MULTIPLY',q.m('DIVIDE',A[1],c),q.m('DIVIDE',fo,36.)))
    vec=q.n('ShaderNodeCombineXYZ',{0:u,1:v}).outputs[0]; tex=q.n('ShaderNodeTexImage',{0:vec},name='PlateTex',extension='EXTEND',interpolation='Cubic')
    e=lambda x:q.m('MULTIPLY',q.n('ShaderNodeMapRange',{0:x,1:0.,2:.05}).outputs[0],q.n('ShaderNodeMapRange',{0:x,1:1.,2:.95}).outputs[0])
    m=q.m('MULTIPLY',q.m('MULTIPLY',e(u),e(v)),q.m('GREATER_THAN',A[2],.05))
    # light rays see a slightly lifted sky (multiple scattering inside the overcast)
    nt.links.new(q.mix(m,fallback,tex.outputs[0]),bg.inputs[0]); lp=q.n('ShaderNodeLightPath'); nt.links.new(q.m('ADD',1.,q.m('MULTIPLY',lp.outputs['Is Diffuse Ray'],.55)),bg.inputs[1]); return vv
def set_plate(sc,f,vv):
    M,pos,foc=shots.plate_camera(f);n=sc.world.node_tree.nodes
    for k,i,sg in(('R',0,1),('U',1,1),('F',2,-1)): n['Plate'+k].inputs[1].default_value=(sg*M[:,i]).tolist()
    n['PlateFocal'].outputs[0].default_value=foc; p=f'{ROOT}/cache/plates/{f:04d}.exr'; t=n['PlateTex']
    if t.image: bpy.data.images.remove(t.image)
    t.image=bpy.data.images.load(p);t.image.colorspace_settings.name='Linear Rec.709'
    vv.outputs[0].default_value=shots.TORNADO[shots.shot_of(f)]['seed']*3.1+f/30*.035
def key_cam(cam,s,step=1):
    from mathutils import Matrix
    a,b=shots.SHOTS[s];cam.rotation_mode='QUATERNION';pq=None
    for f in range(a-1,b+1):
        ff=min(max(f,a),b-1); M,pos,foc,_=shots.camera(ff); m=np.eye(4);m[:3,:3]=M;m[:3,3]=pos
        if f!=ff: m[:3,3]+=np.array([0,(f-ff)*shots.car(ff)['speed']/30,0])
        L,Q,_s=Matrix(m.tolist()).decompose()
        if pq and pq.dot(Q)<0: Q.negate()
        pq=Q;cam.location=L;cam.rotation_quaternion=Q;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
    cam.data.lens=foc
def setup(s,pct,spp):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles;sc.render.fps=30
    C.samples=spp;C.use_adaptive_sampling=False;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_input_passes='RGB_ALBEDO_NORMAL';C.denoising_prefilter='FAST'
    C.max_bounces=5;C.diffuse_bounces=2;C.glossy_bounces=3;C.transmission_bounces=5;C.transparent_max_bounces=7;C.caustics_reflective=False;C.caustics_refractive=False;C.sample_clamp_indirect=2
    r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='16';r.use_persistent_data=True
    r.use_motion_blur=True;r.motion_blur_shutter=.5
    sc.view_settings.view_transform='Raw';sc.frame_start,sc.frame_end=shots.SHOTS[s][0],shots.SHOTS[s][1]-1
    vv=storm_world(sc);sc.world.cycles.sampling_method='MANUAL';sc.world.cycles.sample_map_resolution=256
    cd=bpy.data.cameras.new('cam');cd.clip_end=20000;cd.clip_start=.05;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;cam=bpy.data.objects.new('ShotCamera',cd);sc.collection.objects.link(cam);sc.camera=cam;key_cam(cam,s)
    world.build(sc,s);world.key_animation(s)
    # foliage deformation is not motion-blurred (cheap, imperceptible)
    for n in('Grass','Trees','Terrain'):
        for o in bpy.data.collections[n].objects: o.cycles.use_motion_blur=False
    if s==3:
        import carmodel; carmodel.place_exterior(sc,s)
    return sc,vv
def main():
    a=sys.argv[1:];save=out=None
    if '--save' in a: i=a.index('--save');save=a[i+1];del a[i:i+2]
    if '--out' in a: i=a.index('--out');out=a[i+1];del a[i:i+2]
    fr=[]
    for p in a[0].split(','):
        if '-' in p: x,st=(p.split(':')+['1'])[:2];l,h=map(int,x.split('-'));fr+=range(l,h+1,int(st))
        else: fr.append(int(p))
    pct=int(a[1]) if len(a)>1 else 34;spp=int(a[2]) if len(a)>2 else 16;out=out or ROOT+'/renders/scene';os.makedirs(out,exist_ok=True);cur=None
    for f in fr:
        fn=f'{out}/{f:04d}.exr'
        if os.path.exists(fn) and not save and not os.environ.get('FORCE'): continue
        s=shots.shot_of(f);t0=time.time()
        if s!=cur: sc,vv=setup(s,pct,spp);cur=s
        sc.frame_set(f);world.update(f,s);set_plate(sc,f,vv);sc.cycles.seed=f
        if save: bpy.ops.file.make_paths_relative() if 0 else None; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save),compress=True);return
        sc.render.filepath=fn;t1=time.time();bpy.ops.render.render(write_still=True);print(f'SCENE {f} prep {t1-t0:.1f} render {time.time()-t1:.1f}',flush=True)
if __name__=='__main__': main()
