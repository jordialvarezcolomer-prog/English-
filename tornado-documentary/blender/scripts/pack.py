"""pack every external image into a saved .blend and restore full-quality render settings: pack.py file.blend ..."""
import bpy,sys,os
for f in sys.argv[1:]:
    f=os.path.abspath(f); bpy.ops.wm.open_mainfile(filepath=f)
    r=bpy.context.scene.render; r.resolution_percentage=100; bpy.context.scene.cycles.samples=64
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f,compress=True)
    miss=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
    vol=[(v.name,v.filepath) for v in bpy.data.volumes]
    print('PACKED',os.path.basename(f),r.resolution_x,r.resolution_y,len(bpy.data.objects),'camera',bpy.context.scene.camera is not None,'unpacked',miss,'volumes',vol,os.path.getsize(f)//2**20,'MB')
