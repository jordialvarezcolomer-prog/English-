"""PASS C - cabin plates (alpha through the glass) per interior shot, overscanned; the camera shake is applied in comp.
usage: render_interior.py shots(e.g. 1,2) [scale%] [spp] [--save x.blend]"""
import bpy,sys,os,math,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import shots,world,carmodel,render_scene
from mathutils import Matrix
OVER=.92
def pose(s):
    k=shots.CAMS[s];R=shots.rot(-k['az'],k['el'],0);p=np.array(k['p'],float);el=0
    if s==5: p=p+np.array([0,.07,-.02])
    M=np.eye(3);M[:,0]=R[:,0];M[:,1]=R[:,2];M[:,2]=-R[:,1];return M,p,k['f']*OVER
def build(s,pct,spp):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles
    C.samples=spp;C.use_adaptive_sampling=True;C.adaptive_threshold=.02;C.use_denoising=True;C.denoising_input_passes='RGB_ALBEDO_NORMAL';C.max_bounces=6;C.diffuse_bounces=4;C.glossy_bounces=3;C.sample_clamp_indirect=1.5;C.caustics_reflective=False
    r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.film_transparent=True;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16';sc.view_settings.view_transform='Raw'
    vv=render_scene.storm_world(sc);f={1:30,2:96,4:225,5:282}[s];render_scene.set_plate(sc,f,vv)
    sc.world.cycles.sampling_method='MANUAL';sc.world.cycles.sample_map_resolution=256
    carmodel.interior(sc,s);cd=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('CabinCam',cd);sc.collection.objects.link(cam);sc.camera=cam;M,p,foc=pose(s);m=np.eye(4);m[:3,:3]=M;m[:3,3]=p;cam.matrix_world=Matrix(m.tolist())
    cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;cd.lens=foc;cd.clip_start=.01;cd.dof.use_dof=True;cd.dof.focus_distance=25;cd.dof.aperture_fstop=5.6 if s!=2 else 8
    cd.dof.focus_distance=6; world.haze_group().nodes['HazeL'].outputs[0].default_value=1e5
    return sc
def wipers(shots_,pct,spp):
    """wiper blades only: alpha sequence with real motion blur, same pose as the cabin plate"""
    from world import new_mesh,obj,mat,flat
    for s in shots_:
        bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.render.fps=30;C=sc.cycles;C.samples=spp;C.max_bounces=1;C.use_denoising=False
        r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.film_transparent=True;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16';sc.view_settings.view_transform='Raw';r.use_motion_blur=True;r.motion_blur_shutter=.5
        w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.15,.16,.16,1)
        cd=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('cam',cd);sc.collection.objects.link(cam);sc.camera=cam;M,p,foc=pose(s);m=np.eye(4);m[:3,:3]=M;m[:3,3]=p;cam.matrix_world=Matrix(m.tolist());cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;cd.lens=foc;cd.clip_start=.01;cd.dof.use_dof=True;cd.dof.focus_distance=6;cd.dof.aperture_fstop=5.6
        blk=mat('Blade',flat((.010,.010,.011),.45),False);a,b=shots.SHOTS[s];parts=[]
        def geo(t):
            out=[]
            for px,pq,L in shots.WIPERS:
                th=shots.wiper_angle(s,t);d=np.array([math.cos(th),math.sin(th)]);n=np.array([-d[1],d[0]])
                for l0,l1,w0,w1,h,off in((.10,L,.0055,.0045,.006,0.),(.10,L,.0028,.0028,.016,.0),(-.01,L*.60,.009,.005,.020,-.018)):
                    k=np.linspace(0,1,24);l=l0+(l1-l0)*k;wd=w0+(w1-w0)*k;V=[]
                    for sgn,hh in((-1,0),(1,0),(1,1),(-1,1)):
                        c=np.array([px,pq])+l[:,None]*d+(sgn*wd+off*(1-k))[:,None]*n;P=shots.ws_point(c[:,0],c[:,1]);V.append(P+np.array([0,.581,.814])*(.004+hh*h))
                    out.append(np.stack(V,1).reshape(-1,3))
            return out
        G=[[(x+0) for x in geo((f-a)/30)] for f in range(a-1,b+1)]
        nseg=24;F=[(i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j) for i in range(nseg-1) for j in range(4)]
        for k in range(len(G[0])):
            o=obj('wiper',new_mesh('wiper',G[0][k],np.array(F),mats=[blk]),sc.collection);o.shape_key_add(name='Basis')
            for i,g in enumerate(G):
                sk=o.shape_key_add(name=f'f{i}');sk.data.foreach_set('co',g[k].astype('f').ravel())
                for ff,v in((a-2+i,0.),(a-1+i,1.),(a+i,0.)): sk.value=v;sk.keyframe_insert('value',frame=ff)
            for fc in o.data.shape_keys.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
        os.makedirs(world.ROOT+'/renders/wipers',exist_ok=True)
        for f in range(a,b): sc.frame_set(f);r.filepath=f'{world.ROOT}/renders/wipers/{f:04d}.png';bpy.ops.render.render(write_still=True)
        print('WIPERS',s,flush=True)
if __name__=='__main__' and sys.argv[1]=='wipers': wipers([int(x) for x in sys.argv[2].split(',')],int(sys.argv[3]),int(sys.argv[4]));sys.exit()
if __name__=='__main__':
    a=sys.argv[1:];save=None
    if '--save' in a: i=a.index('--save');save=a[i+1];del a[i:i+2]
    out=world.ROOT+'/renders/interior';os.makedirs(out,exist_ok=True)
    for s in map(int,a[0].split(',')):
        t=time.time();sc=build(s,int(a[1]),int(a[2]))
        if save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save),compress=True);break
        sc.render.filepath=f'{out}/shot{s}.exr';bpy.ops.render.render(write_still=True);print(f'INT {s} {time.time()-t:.1f}',flush=True)
