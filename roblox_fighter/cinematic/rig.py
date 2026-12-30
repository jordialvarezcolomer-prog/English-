"""Upgrade the gold character into the production rig: cinematic/fighter_rig.blend
Adds brow/eye/belt bones, IK targets with an IK/FK slider per limb, facial controls, bone collections."""
import bpy, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'gold', 'fighter_gold.blend'))
coll = bpy.data.collections['Fighter']; rig = bpy.data.objects['FighterRig']; O = bpy.data.objects
rig.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in rig.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()

def centre(name):
    vs = [O[name].matrix_world @ v.co for v in O[name].data.vertices]
    return sum(vs, Vector()) / len(vs), max(v.z for v in vs), min(v.z for v in vs)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); E = rig.data.edit_bones
def bone(name, head, tail, parent, deform=True):
    b = E.new(name); b.head = head; b.tail = tail; b.parent = E[parent] if parent else None; b.use_deform = deform; return b
FACE = {}
for s in ('L', 'R'):
    c, _, _ = centre(f'Brow_{s}'); bone(f'Brow.{s}', c, c + Vector((0, 0, .1)), 'Head'); FACE[f'Brow_{s}'] = f'Brow.{s}'
    c, _, _ = centre(f'Eye_{s}'); bone(f'Eye.{s}', c, c + Vector((0, 0, .1)), 'Head'); FACE[f'Eye_{s}'] = FACE[f'EyeShine_{s}'] = f'Eye.{s}'
for n in ('A', 'B'):
    c, hi, lo = centre(f'BeltEnd_{n}'); bone(f'Belt{n}', (c.x, c.y, hi), (c.x, c.y, lo), 'Hips'); FACE[f'BeltEnd_{n}'] = f'Belt{n}'
LIMBS = [('Hand', 'LowerArm', 'Hand', .9), ('Foot', 'Shin', 'Foot', -.9)]
for s in ('L', 'R'):
    for tgt, chain, end, pole_y in LIMBS:
        h = E[f'{end}.{s}'].head.copy(); bone(f'IK_{tgt}.{s}', h, h + Vector((0, .2, 0)), 'Root', False)
        mid = E[f'{chain}.{s}'].head.copy(); bone(f'Pole_{tgt}.{s}', mid + Vector((0, pole_y, 0)), mid + Vector((0, pole_y, .15)), 'Root', False)
bpy.ops.object.mode_set(mode='OBJECT')
for obj, b in FACE.items():
    o = O[obj]; o.vertex_groups.clear(); o.vertex_groups.new(name=b).add([v.index for v in o.data.vertices], 1.0, 'REPLACE')

# IK/FK: one slider per limb (0 = FK, the default the actions use; 1 = IK)
for s in ('L', 'R'):
    for tgt, chain, end, _ in LIMBS:
        prop = f'ik_{tgt.lower()}_{s}'; rig[prop] = 0.0; rig.id_properties_ui(prop).update(min=0.0, max=1.0, description=f'IK/FK for {tgt} {s}')
        c = rig.pose.bones[f'{chain}.{s}'].constraints.new('IK'); c.target = rig; c.subtarget = f'IK_{tgt}.{s}'; c.pole_target = rig; c.pole_subtarget = f'Pole_{tgt}.{s}'
        c.chain_count = 2; c.pole_angle = math.radians(-90); c.influence = 0
        d = c.driver_add('influence').driver; d.type = 'AVERAGE'; v = d.variables.new(); v.targets[0].id = rig; v.targets[0].data_path = f'["{prop}"]'
# facial controls: sliders drive brow tilt, eye squint, yelling mouth, open palms
for prop, desc in (('anger', 'brow tilt'), ('squint', 'eyes narrowing'), ('yell', 'open shouting mouth'), ('palms', 'open hands instead of fists')):
    rig[prop] = 0.0; rig.id_properties_ui(prop).update(min=0.0, max=1.0, description=desc)
def drive(target, path, idx, prop, expr):
    f = target.driver_add(path, idx) if idx >= 0 else target.driver_add(path); d = f.driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'v'; v.targets[0].id = rig; v.targets[0].data_path = f'["{prop}"]'; d.expression = expr
for s, sg in (('L', 1), ('R', -1)):
    pb = rig.pose.bones[f'Brow.{s}']; pb.rotation_mode = 'XYZ'; drive(pb, 'rotation_euler', 2, 'anger', f'{sg}*0.34*v'); drive(pb, 'location', 1, 'anger', '-0.035*v')
    drive(rig.pose.bones[f'Eye.{s}'], 'scale', 1, 'squint', '1-0.55*v')
for o in coll.objects:
    if o.name.endswith('_Yell'): drive(o, 'hide_render', -1, 'yell', 'v<0.5'); drive(o, 'hide_viewport', -1, 'yell', 'v<0.5')
    elif o.name in ('Mouth', 'Teeth', 'Tongue'): drive(o, 'hide_render', -1, 'yell', 'v>=0.5'); drive(o, 'hide_viewport', -1, 'yell', 'v>=0.5')
    elif o.name.startswith('Palm_'): drive(o, 'hide_render', -1, 'palms', 'v<0.5'); drive(o, 'hide_viewport', -1, 'palms', 'v<0.5')
    elif o.name.startswith(('Fist_', 'FingerLines_')): drive(o, 'hide_render', -1, 'palms', 'v>=0.5'); drive(o, 'hide_viewport', -1, 'palms', 'v>=0.5')
# organisation
groups = {'Body': ['Root', 'Hips', 'Torso', 'Head'], 'Arms': ['UpperArm', 'LowerArm', 'Hand'], 'Legs': ['Thigh', 'Shin', 'Foot'], 'Hair': ['Hair'], 'Face': ['Brow', 'Eye'], 'Cloth': ['Belt'], 'IK controls': ['IK_', 'Pole_']}
for g, pre in groups.items():
    bc = rig.data.collections.new(g)
    for b in rig.data.bones:
        if b.name.split('.')[0] in pre or (g == 'Hair' and b.name.startswith('Hair')) or (g == 'Cloth' and b.name.startswith('Belt')) or (g == 'IK controls' and b.name.startswith(('IK_', 'Pole_'))): bc.assign(b)
sub = {'Head & Face': ('Head', 'Neck', 'Ear', 'Eye', 'Brow', 'Nose', 'Mouth', 'Teeth', 'Tongue'), 'Hair': ('Hair_',), 'Arms & Hands': ('UpperArm', 'Sleeve', 'LowerArm', 'Wristband', 'Fist', 'Palm', 'Deltoid', 'Bicep', 'Forearm', 'Band', 'Finger'),
       'Legs & Boots': ('Pants', 'Boot', 'Cord', 'Fold_', 'Knee', 'Toe', 'Heel'), 'Torso & Clothing': ('',)}
made = {}
for n in sub: made[n] = bpy.data.collections.new(n); coll.children.link(made[n])
for o in list(coll.objects):
    if o.type != 'MESH': continue
    for n, pre in sub.items():
        if o.name.startswith(pre): made[n].objects.link(o); coll.objects.unlink(o); break
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'fighter_rig.blend')); print('rig ok', len(rig.data.bones), 'bones')
