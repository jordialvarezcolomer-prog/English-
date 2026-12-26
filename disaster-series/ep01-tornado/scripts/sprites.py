"""Transparent tornado loops (true volume renders) used as far billboards. usage: sprites.py seed_index n [scale%]"""
import sys,os,math,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));EP=os.path.dirname(HERE);sys.path.insert(0,os.path.dirname(os.path.dirname(EP))+'/tornado-documentary/blender/scripts')
import bpy,render_volume as RV,vortex,openvdb
from mathutils import Matrix
k=int(sys.argv[1]);n=int(sys.argv[2]);pct=int(sys.argv[3]) if len(sys.argv)>3 else 100
SEED,RAD,T0=[(1.0,1.12,7.),(4.6,1.0,30.),(2.7,1.45,60.)][k];DX,WID,DEP,TOP=3.7,1440,760,627
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles;C.samples=10;C.use_denoising=False;C.volume_biased=True;C.volume_step_rate=3;C.volume_max_steps=512;C.volume_bounces=0;C.max_bounces=0;C.pixel_filter_type='BLACKMAN_HARRIS'
r=sc.render;r.resolution_x=1440;r.resolution_y=640;r.resolution_percentage=pct;r.film_transparent=True;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16';sc.view_settings.view_transform='Raw'
sc.world=bpy.data.worlds.new('b');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1);mat=RV.vol_mat()
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cd.ortho_scale=1440;cd.clip_end=9000;co=bpy.data.objects.new('c',cd);sc.collection.objects.link(co);sc.camera=co;co.location=(0,-3000,320);co.rotation_euler=(math.pi/2,0,0)
out=f'{EP}/cache/sprites/{k}';os.makedirs(out,exist_ok=True)
for i in range(n):
    fn=f'{out}/{i:03d}.exr'
    if os.path.exists(fn): continue
    t0=time.time();nx,ny,nz=int(WID/DX),int(DEP/DX),int(TOP/DX);D,U=vortex.field(nx,ny,nz,-WID/2,-DEP/2,DX,DX,T0+i/30*1.25,SEED,RAD,560.)
    e=np.clip(np.minimum(np.arange(nx),np.arange(nx)[::-1])/(nx*.10),0,1).astype('f');D*=e[:,None,None];zt=np.clip((nz-1-np.arange(nz))/(nz*.14),0,1).astype('f');D*=zt[None,None]
    L=vortex.shade(D,DX,DX);G=[]
    for nm,A,tol in(('density',D,.004),('lum',D*L,.002),('dustlum',D*L*U,.002)): g=openvdb.FloatGrid();g.copyFromArray(A,tolerance=tol);g.name=nm;g.transform=openvdb.createLinearTransform(DX);G.append(g)
    p=f'{out}/tmp{i}.vdb';openvdb.write(p,grids=G);vd=bpy.data.volumes.new('v');vd.filepath=p;vo=bpy.data.objects.new('v',vd);vd.materials.append(mat);sc.collection.objects.link(vo);vo.location=(-WID/2,-DEP/2,0);C.seed=i;r.filepath=fn;bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(vo);bpy.data.volumes.remove(vd);os.remove(p);print('SPR',k,i,round(time.time()-t0,1),flush=True)
