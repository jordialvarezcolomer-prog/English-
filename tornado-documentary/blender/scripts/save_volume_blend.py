"""save an openable tornado .blend with one baked OpenVDB frame beside it: save_volume_blend.py [frame] [grid quality]"""
import bpy,sys,os
import render_volume as R, shots
f=int(sys.argv[1]) if len(sys.argv)>1 else 160; q=float(sys.argv[2]) if len(sys.argv)>2 else .6
B=os.path.dirname(R.HERE); vdb=f'{B}/tornado_volume_f{f:04d}.vdb'; blend=f'{B}/tornado_volume.blend'
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; C=sc.cycles
C.samples=16;C.use_denoising=False;C.volume_biased=True;C.volume_step_rate=3;C.volume_max_steps=512;C.volume_bounces=0;C.max_bounces=0;C.pixel_filter_type='BLACKMAN_HARRIS'
r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=100;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=1.2
vv=R.sky_world(sc);cd=bpy.data.cameras.new('cam');cd.clip_end=20000;cam=bpy.data.objects.new('PlateCamera',cd);sc.collection.objects.link(cam);sc.camera=cam
p,loc,ra=R.bake(f,q,vdb); vd=bpy.data.volumes.new('Tornado');vo=bpy.data.objects.new('Tornado',vd);vd.materials.append(R.vol_mat());sc.collection.objects.link(vo);vo.location=R.set_cam(sc,f,cam,loc,-ra)
vv.outputs[0].default_value=shots.TORNADO[shots.shot_of(f)]['seed']*3.1+f/30*.035
vd.filepath=p; bpy.ops.wm.save_as_mainfile(filepath=blend,compress=True)
vd.filepath='//'+os.path.basename(p); bpy.ops.wm.save_as_mainfile(filepath=blend,compress=True)
bpy.ops.wm.open_mainfile(filepath=blend); v=bpy.data.volumes['Tornado']; v.grids.load(); print('VOLBLEND',v.filepath,[g.name for g in v.grids],os.path.getsize(p)//2**20,'MB')
bpy.context.scene.render.resolution_percentage=20;bpy.context.scene.cycles.samples=4;bpy.context.scene.render.filepath=R.ROOT+'/cache/volblend.png';bpy.ops.render.render(write_still=True)
