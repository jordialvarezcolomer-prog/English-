"""Roblox-style muscular martial artist — built procedurally with bpy.
Run:  python3 build_character.py            (needs `pip install bpy`)
Outputs (next to this file): fighter.blend, fighter.glb, render_*.png
Facing -Y, +Z up. Character's LEFT = +X. 1 unit = 1 m.
Every garment/feature is its own mesh object, rigid-skinned (vertex group + Armature modifier) to a bone, so it can be re-posed and animated."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
coll = bpy.data.collections.new('Fighter'); scene.collection.children.link(coll)

# ------------------------------------------------------------------ materials (flat colours)
def srgb2lin(c): return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def mat(name, hexcol, rough=.75):
    h = hexcol.lstrip('#'); rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[srgb2lin(x) for x in rgb], 1); b.inputs['Roughness'].default_value = rough
    for k in ('Specular IOR Level', 'Specular'):
        if k in b.inputs: b.inputs[k].default_value = .15
    m.diffuse_color = (*[srgb2lin(x) for x in rgb], 1); return m
M = {k: mat(k, v) for k, v in dict(skin='#F8CFAE', hair='#0B0B10', orange='#FF6B00', blue='#1B2C74', white='#FFFFFF', red='#D81E1E', yellow='#FFD21A', black='#050505', mouth='#5A0E10', tongue='#E0525F', nose='#EDB794').items()}

# ------------------------------------------------------------------ geometry helpers
def new_bm(): return bmesh.new()
def add_box(bm, size, taper=(1, 1), bevel=.012):
    """box (sx,sy,sz) at center; taper=(tx,ty) scales the TOP face (frustum); rot = euler radians about the box centre."""
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r['verts']
    for v in vs:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if v.co.z > 0: v.co.x *= taper[0]; v.co.y *= taper[1]
    if bevel:
        es = {e for v in vs for e in v.link_edges}; bmesh.ops.bevel(bm, geom=list(es), offset=bevel, segments=1, affect='EDGES')
    return vs
def add_box2(bm, size, center=(0, 0, 0), rot=(0, 0, 0), taper=(1, 1), bevel=.012):
    before = set(bm.verts); add_box(bm, size, taper, bevel)
    new = [v for v in bm.verts if v not in before]; bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4(), verts=new)
def add_prism(bm, pts, y0, y1):
    """convex polygon in the XZ plane extruded from y=y0 to y=y1"""
    f = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]; n = len(pts)
    bm.faces.new(f[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
def add_cyl(bm, r, h, center, rot=(0, 0, 0), seg=28):
    before = set(bm.verts); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    new = [v for v in bm.verts if v not in before]; bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4(), verts=new)
def add_spike(bm, P, D, L, w, t, bend=(0, 0, 0), up=(0, 0, 1)):
    """thick pointed wedge: rectangular base (w x t) tapering through a mid ring to a point; `bend` curves it."""
    P = Vector(P); D = Vector(D).normalized(); a = D.cross(Vector(up))
    if a.length < 1e-3: a = D.cross(Vector((0, 1, 0)))
    a.normalize(); b = D.cross(a).normalized(); bend = Vector(bend)
    ring = lambda c, sw, st: [bm.verts.new(c + a * sx * sw / 2 + b * sy * st / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r0 = ring(P - D * .04, w, t); r1 = ring(P + D * L * .5 + bend, w * .62, t * .62); tip = bm.verts.new(P + D * L + bend * 2.4)
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((r0[i], r0[j], r1[j], r1[i])); bm.faces.new((r1[i], r1[j], tip))
    bm.faces.new(r0[::-1])

objs = {}
def finish(name, bm, material, bone, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    if not bone.startswith(LEG):
        for v in me.vertices: v.co.z += E
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(material); ob['bone'] = bone; objs[name] = ob; return ob
def part(name, material, bone, builder, smooth=False):
    bm = new_bm(); builder(bm); return finish(name, bm, material, bone, smooth)
def both(fn):                      # mirrored left/right builder: fn(sx, suffix) with sx=+1 (character's LEFT) / -1
    for sx, s in ((1, 'L'), (-1, 'R')): fn(sx, s)

# ------------------------------------------------------------------ key dimensions
HEAD_Z0, HEAD_Z1, HW, HD = 1.70, 2.26, .56, .54            # head box
HC = Vector((0, 0, (HEAD_Z0 + HEAD_Z1) / 2))
TZ0, TZ1 = .95, 1.66                                        # torso bottom/top
tw = lambda z, b, t: b + (t - b) * (z - TZ0) / (TZ1 - TZ0)  # frustum width at height z
E = .20                                                      # leg extension: upper body is lifted by E at build time
SH_X, EL_Z, WR_Z, HAND_Z = .81, 1.27, .91, .67
HIP_X, HIP_Z, KNEE_Z, ANK_Z = .25, .98 + E, .72, .335
LEG = ('Thigh', 'Shin', 'Foot')

# ---------------------------------------------------------------- HEAD
part('Head', M['skin'], 'Head', lambda bm: add_box2(bm, (HW, HD, HEAD_Z1 - HEAD_Z0), HC, bevel=.05))
part('Neck', M['skin'], 'Head', lambda bm: add_box2(bm, (.24, .24, .12), (0, 0, 1.66), bevel=.01))
def ears(sx, s): part(f'Ear_{s}', M['skin'], 'Head', lambda bm: add_box2(bm, (.04, .09, .14), (sx * (HW / 2 + .02), .01, 1.93), bevel=.008))
both(ears)
def eyes(sx, s):
    part(f'Eye_{s}', M['black'], 'Head', lambda bm: add_box2(bm, (.125, .02, .18), (sx * .135, -HD / 2 - .004, 1.92), bevel=.012))
    part(f'EyeShine_{s}', M['white'], 'Head', lambda bm: add_box2(bm, (.04, .01, .05), (sx * .135 + sx * .02, -HD / 2 - .016, 1.975), bevel=.004))
    part(f'Brow_{s}', M['black'], 'Head', lambda bm: add_box2(bm, (.22, .045, .065), (sx * .14, -HD / 2 - .006, 2.045), (0, -sx * math.radians(6), 0), bevel=.012))
both(eyes)
part('Nose', M['nose'], 'Head', lambda bm: add_box2(bm, (.075, .06, .085), (0, -HD / 2 - .02, 1.85), bevel=.012))
def mouth(bm):                       # D-shaped open grin (flat top, curved bottom)
    pts = [(math.cos(a) * .15, 1.80 - math.sin(a) * .08) for a in [i * math.pi / 12 for i in range(0, 13)]]
    add_prism(bm, pts, -HD / 2 - .012, -HD / 2 + .004)
part('Mouth', M['mouth'], 'Head', mouth)
part('Teeth', M['white'], 'Head', lambda bm: add_box2(bm, (.27, .01, .035), (0, -HD / 2 - .0145, 1.783), bevel=.004))
def tongue(bm):
    pts = [(math.cos(a) * .075, 1.738 - math.sin(a) * .0) for a in [0, math.pi]]  # placeholder replaced below
    pts = [(math.cos(a) * .09, 1.722 + math.sin(a) * .028) for a in [i * math.pi / 8 for i in range(0, 9)]]
    add_prism(bm, pts, -HD / 2 - .0135, -HD / 2 - .0125 + .003)
part('Tongue', M['tongue'], 'Head', tongue)

# ---------------------------------------------------------------- HAIR (one mesh: cap + thick pointed wedges, deliberately asymmetric)
def hair(bm):
    top = HEAD_Z1 + .03; fy = -HD / 2 - .02
    add_box2(bm, (HW + .05, HD + .05, .13), (0, 0, top - .065), bevel=.02)                       # crown
    add_box2(bm, (HW + .05, .20, .52), (0, HD / 2 - .07, top - .26), bevel=.02)                  # back
    for sx in (1, -1): add_box2(bm, (.07, .30, .40), (sx * (HW / 2 + .02), .12, top - .20), bevel=.015)   # sides above ears
    # crown spikes (up)
    for P, D, L, w, t, bend in [((0.02, .02, top - .02), (.10, .22, 1), .68, .30, .22, (0, .03, 0)),
                                ((-.16, -.02, top - .03), (-.42, .08, 1), .55, .26, .20, (-.03, 0, 0)),
                                ((.18, -.02, top - .03), (.55, .0, 1), .60, .26, .20, (.03, 0, .01)),
                                ((-.05, .14, top - .04), (-.15, .75, 1), .50, .26, .20, (0, .04, 0)),
                                ((.20, .10, top - .04), (.35, .6, 1), .42, .22, .18, (.02, .03, 0))]: add_spike(bm, P, D, L, w, t, bend)
    # long side sweeps — LEFT (+x): 3 spikes, up-and-out, lengths/angles differ from the right
    for P, D, L, w, t, bend in [((.26, .0, top - .08), (1, .12, .75), .78, .28, .20, (.0, .0, .05)),
                                ((.28, .05, top - .22), (1, .35, .30), .88, .28, .20, (0, .03, .04)),
                                ((.27, .12, top - .36), (.9, .55, -.05), .50, .22, .17, (0, .02, 0))]: add_spike(bm, P, D, L, w, t, bend)
    # RIGHT (-x)
    for P, D, L, w, t, bend in [((-.26, .02, top - .06), (-1, .30, .55), .84, .28, .20, (0, 0, .05)),
                                ((-.28, .02, top - .20), (-1, .10, .12), .64, .26, .19, (0, 0, .03)),
                                ((-.27, .14, top - .38), (-.7, .8, -.15), .46, .22, .17, (0, 0, 0))]: add_spike(bm, P, D, L, w, t, bend)
    # back sweeps
    for P, D, L, w, t, bend in [((0, .24, top - .10), (0, 1, .55), .62, .30, .22, (0, .04, .03)),
                                ((-.14, .24, top - .22), (-.45, 1, .85), .55, .26, .20, (0, .03, .03)),
                                ((.14, .24, top - .30), (.35, 1, .10), .58, .26, .20, (0, .03, -.02))]: add_spike(bm, P, D, L, w, t, bend)
    # pointed bangs over the forehead
    for x, L, w, tilt in [(-.19, .17, .11, -.18), (-.05, .12, .10, .05), (.07, .19, .11, .10), (.20, .13, .10, .22), (-.27, .10, .08, -.3)]:
        add_spike(bm, (x, fy + .03, top - .09), (tilt, -.22, -1), L, w, .07, (0, 0, 0), up=(0, 1, 0))
part('Hair', M['hair'], 'Head', hair)

# ---------------------------------------------------------------- TORSO + CLOTHES
part('Torso', M['skin'], 'Torso', lambda bm: add_box2(bm, (.82, .44, TZ1 - TZ0), (0, 0, (TZ0 + TZ1) / 2), (0, 0, 0), (1.30, 1.05), bevel=.03))
part('Undershirt', M['blue'], 'Torso', lambda bm: add_box2(bm, (.88, .48, TZ1 - TZ0 + .01), (0, 0, (TZ0 + TZ1) / 2 + .005), taper=(1.31, 1.12), bevel=.03))
def tunic():
    bm = new_bm(); add_box2(bm, (.92, .52, TZ1 - TZ0 + .015), (0, 0, (TZ0 + TZ1) / 2 + .0075), taper=(1.30, 1.12), bevel=.03)
    ob = finish('Tunic', bm, M['orange'], 'Torso')
    cut = bpy.data.objects.new('_vcut', bpy.data.meshes.new('_vcut')); coll.objects.link(cut)
    b2 = new_bm(); add_prism(b2, [(0, 1.18 + E), (-.40, 1.80 + E), (.40, 1.80 + E)], -.45, .02); b2.to_mesh(cut.data); b2.free()
    m = ob.modifiers.new('V', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); new = bpy.data.meshes.new_from_object(ev)
    old = ob.data; ob.modifiers.remove(m); ob.data = new; new.materials.clear(); new.materials.append(M['orange']); bpy.data.meshes.remove(old)
    for p in new.polygons: p.use_smooth = False
    bpy.data.objects.remove(cut); return ob
tunic()
def emblem(name, r, x, z, side):
    hw = tw(z, .92, 1.196) / 2; hd = (.52 + (.58 - .52) * (z - TZ0) / (TZ1 - TZ0)) / 2; y = side * (hd + .004)
    part(name, M['white'], 'Torso', lambda bm: add_cyl(bm, r, .012, (x, y, z), (math.pi / 2, 0, 0), 32))
emblem('Emblem_Chest_L', .075, .30, 1.42, -1)         # small, on the character's left chest
emblem('Emblem_Back', .20, 0, 1.30, +1)               # large, centred on the back

# ---------------------------------------------------------------- HIPS: belt, knot, hanging ends, pelvis
part('Pelvis', M['orange'], 'Hips', lambda bm: add_box2(bm, (.90, .50, .14), (0, 0, .91), bevel=.03))
part('Belt', M['blue'], 'Hips', lambda bm: add_box2(bm, (.97, .56, .13), (0, 0, 1.00), bevel=.025))
part('BeltKnot', M['blue'], 'Hips', lambda bm: add_box2(bm, (.15, .09, .14), (.10, -.305, 1.00), (0, .15, .1), bevel=.025))
part('BeltEnd_A', M['blue'], 'Hips', lambda bm: add_box2(bm, (.085, .025, .34), (.075, -.345, .80), (-.10, -.10, 0), taper=(1.1, 1), bevel=.008))
part('BeltEnd_B', M['blue'], 'Hips', lambda bm: add_box2(bm, (.085, .025, .27), (.185, -.345, .83), (-.12, .22, 0), taper=(1.1, 1), bevel=.008))

# ---------------------------------------------------------------- ARMS
def arms(sx, s):
    cx = sx * SH_X
    part(f'UpperArm_{s}', M['skin'], f'UpperArm.{s}', lambda bm: add_box2(bm, (.42, .42, TZ1 - EL_Z), (cx, 0, (TZ1 + EL_Z) / 2), taper=(1.12, 1.12), bevel=.04))
    part(f'Sleeve_{s}', M['blue'], f'UpperArm.{s}', lambda bm: add_box2(bm, (.47, .47, .29), (cx, 0, TZ1 - .125), bevel=.03))
    part(f'LowerArm_{s}', M['skin'], f'LowerArm.{s}', lambda bm: add_box2(bm, (.35, .35, EL_Z - WR_Z), (cx, 0, (EL_Z + WR_Z) / 2), taper=(1.22, 1.22), bevel=.03))
    part(f'Wristband_{s}', M['blue'], f'LowerArm.{s}', lambda bm: add_box2(bm, (.385, .385, .12), (cx, 0, WR_Z + .075), bevel=.02))
    def fist(bm):
        add_box2(bm, (.30, .32, .23), (cx, 0, WR_Z - .105), bevel=.04)                                  # fist
        add_box2(bm, (.10, .24, .14), (cx - sx * .125, -.0, WR_Z - .06), (0, 0, 0), bevel=.02)             # thumb (inner side)
        for k in range(4): add_box2(bm, (.062, .06, .05), (cx - .105 + k * .07, 0, WR_Z - .24), bevel=.012)  # knuckles on the punching face
    part(f'Fist_{s}', M['skin'], f'Hand.{s}', fist)
both(arms)

# ---------------------------------------------------------------- LEGS
def legs(sx, s):
    cx = sx * HIP_X
    part(f'Pants_Upper_{s}', M['orange'], f'Thigh.{s}', lambda bm: add_box2(bm, (.48, .52, HIP_Z - KNEE_Z + .02), (cx, 0, (HIP_Z + KNEE_Z) / 2 + .01), taper=(1.04, 1.0), bevel=.04))
    part(f'Pants_Lower_{s}', M['orange'], f'Shin.{s}', lambda bm: add_box2(bm, (.42, .46, KNEE_Z - ANK_Z - .04), (cx, 0, (KNEE_Z + ANK_Z) / 2 + .02), taper=(1.15, 1.12), bevel=.04))
    part(f'Pants_Cuff_{s}', M['orange'], f'Shin.{s}', lambda bm: add_box2(bm, (.35, .35, .09), (cx, 0, ANK_Z + .075), (0, 0, 0), taper=(.9, .9), bevel=.03))
    part(f'Boot_{s}', M['blue'], f'Foot.{s}', lambda bm: (add_box2(bm, (.34, .56, .15), (cx, -.13, .105), bevel=.04), add_box2(bm, (.31, .32, .20), (cx, 0, .245), bevel=.03)))
    part(f'BootTrim_{s}', M['red'], f'Foot.{s}', lambda bm: (add_box2(bm, (.335, .335, .055), (cx, 0, .275), bevel=.01), add_box2(bm, (.345, .565, .03), (cx, -.13, .015), bevel=.008)))
    def cord(bm):
        add_box2(bm, (.345, .345, .035), (cx, 0, .315), bevel=.008)                                          # cord wrapped round the boot top
        add_box2(bm, (.035, .035, .035), (cx, -.178, .312), bevel=.006)                                        # knot
        for k in (-1, 1): add_box2(bm, (.085, .03, .045), (cx + k * .052, -.185, .318), (0, -k * .35, 0), bevel=.008)   # bow loops
        for k in (-1, 1): add_box2(bm, (.03, .02, .085), (cx + k * .03, -.19, .262), (0, k * .15, 0), bevel=.005)      # dangling ends
    part(f'Cord_{s}', M['yellow'], f'Foot.{s}', cord)
both(legs)

# ------------------------------------------------------------------ ARMATURE
arm_data = bpy.data.armatures.new('FighterRig'); rig = bpy.data.objects.new('FighterRig', arm_data); coll.objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
BONES = {}  # name -> (head, tail, parent)
def B(name, h, t, parent=None):
    h, t = Vector(h), Vector(t)
    if not name.startswith(LEG) and name != 'Root': h.z += E; t.z += E
    BONES[name] = (h, t, parent)
B('Root', (0, 0, 0), (0, 0, .25)); B('Hips', (0, 0, .98), (0, 0, 1.12), 'Root'); B('Torso', (0, 0, 1.12), (0, 0, TZ1), 'Hips'); B('Head', (0, 0, TZ1), (0, 0, 2.32), 'Torso')
for sx, s in ((1, 'L'), (-1, 'R')):
    x = sx * SH_X; B(f'UpperArm.{s}', (x, 0, TZ1), (x, 0, EL_Z), 'Torso'); B(f'LowerArm.{s}', (x, 0, EL_Z), (x, 0, WR_Z), f'UpperArm.{s}'); B(f'Hand.{s}', (x, 0, WR_Z), (x, 0, HAND_Z), f'LowerArm.{s}')
    x = sx * HIP_X; B(f'Thigh.{s}', (x, 0, HIP_Z), (x, 0, KNEE_Z), 'Hips'); B(f'Shin.{s}', (x, 0, KNEE_Z), (x, 0, ANK_Z), f'Thigh.{s}'); B(f'Foot.{s}', (x, 0, ANK_Z), (x, -.30, .05), f'Shin.{s}')
for n, (h, t, p) in BONES.items():
    eb = arm_data.edit_bones.new(n); eb.head, eb.tail = h, t; eb.roll = 0
    if p: eb.parent = arm_data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front = True; arm_data.display_type = 'OCTAHEDRAL'
for ob in list(objs.values()):                                      # rigid skin every part to its bone
    ob.parent = rig; vg = ob.vertex_groups.new(name=ob['bone']); vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = rig

# ------------------------------------------------------------------ POSE: wide stance, knees bent, fists up in guard
def R(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z)), 'ZYX').to_matrix()      # world-axis rotations, applied X then Y then Z
ABS = {  # absolute (world-axis) rotation of each bone about its head; bones not listed inherit from the parent
    'UpperArm.L': R(8, -22, 0), 'UpperArm.R': R(8, 22, 0),
    'LowerArm.L': R(-122, 0, -18), 'LowerArm.R': R(-122, 0, 18),
    'Thigh.L': R(-24, -26, 0), 'Thigh.R': R(-24, 26, 0),
    'Shin.L': R(14, -9, 0), 'Shin.R': R(14, 9, 0),
    'Foot.L': R(0, 0, -12), 'Foot.R': R(0, 0, 12),
    'Torso': R(-3, 0, 0), 'Head': R(2, 0, 0),
}
def fk(dz):
    out = {}
    for n in BONES:
        h, t, p = BONES[n]; Rn = ABS.get(n) if n in ABS else (out[p][1] if p else Matrix.Identity(3))
        if p is None: head = h + Vector((0, 0, dz)) if n == 'Hips' else h
        else:
            ph, pt, _ = BONES[p]; head = out[p][0] + out[p][1] @ (h - ph)
        out[n] = (head, Rn)
    return out
def ank_z(dz): o = fk(dz); return (o['Foot.L'][0]).z
dz = ANK_Z - ank_z(0)                                             # drop the hips so both boots stand flat on z=0
dz_root = dz
def fk2(dz):
    o = fk(0)
    for n in BONES:                                                  # shift Hips and everything below it by dz
        if n != 'Root': o[n] = (o[n][0] + Vector((0, 0, dz)), o[n][1])
    return o
POSE = fk2(dz)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
for n in BONES:                                                      # parents first (dict order is parent-first)
    h, t, p = BONES[n]; head, Rn = POSE[n]
    eb = arm_data.bones[n]; rest3 = eb.matrix_local.to_3x3()
    M4 = (Rn @ rest3).to_4x4(); M4.translation = head; rig.pose.bones[n].matrix = M4; bpy.context.view_layer.update()
for n in BONES: rig.pose.bones[n].keyframe_insert('location', frame=1); rig.pose.bones[n].keyframe_insert('rotation_quaternion', frame=1)
bpy.ops.object.mode_set(mode='OBJECT')
rig.animation_data.action.name = 'Guard_Stance' if rig.animation_data else None
print('hips drop dz =', round(dz, 3))

# ------------------------------------------------------------------ outputs
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'fighter.blend'))
if '--no-render' in sys.argv: sys.exit()
# camera, light, world
scene.render.engine = 'CYCLES'; scene.cycles.samples = int(os.environ.get('SAMPLES', 48)); scene.cycles.device = 'CPU'
try: scene.cycles.use_denoising = True
except Exception: pass
scene.render.resolution_x, scene.render.resolution_y = 1000, 1400; scene.render.film_transparent = False
w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .72, .85, 1); bg.inputs[1].default_value = .8
floor = bpy.data.objects.new('Floor', bpy.data.meshes.new('Floor')); coll.objects.link(floor); b = new_bm(); add_box2(b, (6, 6, .1), (0, 0, -.05), bevel=0); b.to_mesh(floor.data); b.free(); floor.data.materials.append(mat('floor', '#C9CFD8', .9))
def light(name, kind, loc, energy, rot=None, size=3):
    l = bpy.data.lights.new(name, kind); l.energy = energy
    if kind == 'AREA': l.size = size
    ob = bpy.data.objects.new(name, l); coll.objects.link(ob); ob.location = loc
    if rot: ob.rotation_euler = [math.radians(a) for a in rot]
    return ob
light('Key', 'SUN', (3, -4, 6), 3.2, (50, 0, 35)); light('Fill', 'AREA', (-3.5, -3, 2.2), 280, (80, 0, -50), 4); light('Rim', 'AREA', (0, 3.5, 3), 220, (-70, 0, 0), 4)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); coll.objects.link(cam); scene.camera = cam; cam.data.lens = 70
def shoot(name, loc, target=(0, 0, 1.4)):
    cam.location = loc; d = Vector(target) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(HERE, f'render_{name}.png'); bpy.ops.render.render(write_still=True)
for name, loc in (('front', (0, -8.0, 1.6)), ('three_quarter', (4.8, -6.4, 1.9)), ('back', (-1.5, 8.0, 1.8))): shoot(name, loc)
# glTF (rigged, with the guard-stance action)
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'fighter.glb'), export_format='GLB', export_animations=True); print('glb ok')
except Exception as e: print('glb export skipped:', e)
