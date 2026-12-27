"""Sample the Rocketbox motion clips once into cache/people/<name>.npz: hip position (m, forward/left/up), hip rotation, bone rotations relative to the parent. clips.py [names]"""
import bpy,sys,os,glob,numpy as np
AN=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/cache/people'
for p in ([f'{AN}/{n}.fbx' for n in sys.argv[1:]] or sorted(glob.glob(AN+'/*.fbx'))):
    out=p[:-4]+'.npz'
    if os.path.exists(out): continue
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=p);arm=next(o for o in bpy.data.objects if o.type=='ARMATURE');n=int(max(a.frame_range[1] for o in bpy.data.objects if o.animation_data and (a:=o.animation_data.action)))
    n=min(n,240);sc=bpy.context.scene;L=[];Q=[];B=[];names=[b.name.replace('Bip01 ','') for b in arm.pose.bones]
    for i in range(1,n+1):
        sc.frame_set(i);m=arm.matrix_world;L.append(m.to_translation()[:]);Q.append(m.to_quaternion()[:]);G={b.name:b.matrix.to_quaternion() for b in arm.pose.bones};B.append([((G[b.parent.name].inverted()@G[b.name]) if b.parent else G[b.name])[:] for b in arm.pose.bones])
    L=np.array(L);np.savez(out,L=L,Q=np.array(Q),B=np.array(B),names=np.array(names));d=L[-1]-L[0];print('CLIP',os.path.basename(p)[:-4],n,'move',d.round(2),'speed %.2f'%(np.hypot(d[0],d[1])/((n-1)/30)),'fps',sc.render.fps,'z',L[:,2].min().round(2),L[:,2].max().round(2),flush=True)
