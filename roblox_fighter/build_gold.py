"""GOLD version: long golden hair, more muscle and detail. Run: python3 build_gold.py  [--no-render]
Outputs in ./gold/. Based on build_character.py.
Run:  python3 build_character.py            (needs `pip install bpy`)
Outputs (next to this file): fighter.blend, fighter.glb, render_*.png
Facing -Y, +Z up. Character's LEFT = +X. 1 unit = 1 m.
Every garment/feature is its own mesh object, rigid-skinned (vertex group + Armature modifier) to a bone, so it can be re-posed and animated."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gold'); os.makedirs(HERE, exist_ok=True)
import random; random.seed(7)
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
M = {k: mat(k, v) for k, v in dict(skin='#F8CFAE', hair='#0B0B10', orange='#FF6B00', blue='#1B2C74', white='#FFFFFF', red='#D81E1E', yellow='#FFD21A', black='#050505', mouth='#5A0E10', tongue='#E0525F', nose='#EDB794', gold='#FFCC14', gold2='#DB8300', gold3='#FFE75C', orange2='#D94F00', blue2='#111D52', skin2='#EDB996').items()}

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

# ---------------------------------------------------------------- HAIR: long golden mane, layered angular spikes (3 shades)
HB = {k: new_bm() for k in ('gold', 'gold2', 'gold3')}
def sp(c, P, D, L, w, t, bend=(0, 0, 0), up=(0, 0, 1)): add_spike(HB[c], P, D, L, w, t, bend, up)
top = HEAD_Z1 + .03; fy = -HD / 2 - .02
add_box2(HB['gold'], (HW + .06, HD + .05, .14), (0, 0, top - .065), bevel=.03)
add_box2(HB['gold'], (HW + .08, .22, .54), (0, HD / 2 - .06, top - .27), bevel=.04)
for sx in (1, -1): add_box2(HB['gold'], (.08, .32, .42), (sx * (HW / 2 + .025), .11, top - .21), bevel=.02)
# upper layer: big spikes sweeping UP and BACK
for c, P, D, L, w, t in [('gold', (0, -.08, top - .02), (.05, .35, 1), .82, .34, .24), ('gold3', (-.14, -.14, top - .04), (-.35, .15, 1), .66, .24, .18),
    ('gold3', (.15, -.14, top - .04), (.45, .2, 1), .70, .24, .18), ('gold2', (-.22, .06, top - .04), (-.75, .45, .9), .86, .32, .22),
    ('gold2', (.22, .06, top - .04), (.8, .5, .85), .90, .32, .22), ('gold', (-.10, .10, top - .03), (-.25, .85, .85), .98, .34, .24),
    ('gold', (.12, .12, top - .03), (.3, .9, .7), 1.02, .34, .24), ('gold3', (0, .18, top - .05), (0, 1, .55), .92, .30, .22)]:
    sp(c, P, D, L, w, t, (0, .04, .02))
# side locks: out and down past the shoulders
for sx in (1, -1):
    for c, P, D, L, w, t in [('gold', (.27, .0, top - .12), (1, .25, .30), .62, .26, .18), ('gold2', (.28, .08, top - .24), (1, .45, -.20), .74, .28, .20),
                             ('gold', (.27, .14, top - .40), (.75, .5, -.75), .80, .28, .20), ('gold3', (.29, -.08, top - .14), (.35, -.02, -1), .52, .13, .10)]:
        sp(c, (sx * P[0], P[1], P[2]), (sx * D[0], D[1], D[2]), L * (1.06 if sx < 0 else 1), w, t, (sx * .03, 0, -.01))
# bangs swept off the forehead + one long strand
for c, x, D, L, w in [('gold', -.20, (-.55, -.35, -.35), .26, .15), ('gold3', -.09, (-.28, -.35, -.55), .22, .13), ('gold', .13, (.35, -.35, -.45), .26, .14), ('gold2', .22, (.65, -.3, -.3), .24, .13)]:
    sp(c, (x, fy + .04, top - .07), D, L, w, .09, (0, -.02, .02))
sp('gold3', (.015, fy + .02, top - .07), (.10, -.20, -1), .34, .11, .08, (.035, -.01, 0))
# inner mass down the back (keeps the silhouette solid behind the spikes)
add_box2(HB['gold2'], (.66, .17, .50), (0, .40, 1.90), (0, 0, 0), (1.06, 1.0), bevel=.05)
add_box2(HB['gold2'], (.76, .17, .50), (0, .43, 1.45), (0, 0, 0), (.90, 1.0), bevel=.05)
add_box2(HB['gold2'], (.56, .15, .46), (0, .45, 1.02), (0, 0, 0), (1.30, 1.0), bevel=.05)
# cascade: overlapping rows of long pointed spikes; row = (z, y, count, half-width, length, spike width)
for r, (z, y, n, hw, L, w) in enumerate([(2.14, .34, 5, .32, .72, .30), (1.90, .42, 4, .33, .80, .32), (1.66, .46, 5, .38, .84, .30),
                                         (1.42, .50, 4, .34, .82, .30), (1.18, .50, 3, .27, .78, .30), (.98, .48, 2, .14, .56, .26)]):
    for k in range(n):
        u = (k / (n - 1)) * 2 - 1 if n > 1 else 0
        c = (('gold3', 'gold'), ('gold', 'gold3'), ('gold', 'gold'), ('gold', 'gold2'), ('gold2', 'gold'), ('gold2', 'gold2'))[r][k % 2]
        sp(c, (u * hw, y + random.uniform(-.02, .03) + (.03 if c == 'gold3' else 0), z + random.uniform(-.05, .05)),
           (u * .42 + random.uniform(-.08, .08), .20 + random.uniform(0, .14), -1), L * random.uniform(.9, 1.14), w, .17, (u * .05, .06, 0), up=(0, 1, 0))
# flaring side tips of the mane
for sx in (1, -1):
    for c, z, L in (('gold2', 1.95, .70), ('gold', 1.58, .66), ('gold3', 1.24, .52)):
        sp(c, (sx * .32, .42, z), (sx * .9, .35, -.55), L, .26, .16, (sx * .05, 0, -.05), up=(0, 1, 0))
for k, nm in (('gold', 'Hair_Gold'), ('gold2', 'Hair_Deep'), ('gold3', 'Hair_Light')): finish(nm, HB[k], M[k], 'Head')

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

# ---------------------------------------------------------------- DETAIL PASS: muscle relief, lapels, folds, hands, boots
def det_arms(sx, s):
    cx = sx * SH_X
    part(f'Deltoid_{s}', M['blue'], f'UpperArm.{s}', lambda bm: add_box2(bm, (.40, .40, .12), (cx + sx * .02, 0, TZ1 + .045), taper=(.72, .72), bevel=.05))
    part(f'SleeveHem_{s}', M['blue2'], f'UpperArm.{s}', lambda bm: add_box2(bm, (.485, .485, .04), (cx, 0, TZ1 - .27), bevel=.012))
    part(f'Bicep_{s}', M['skin'], f'UpperArm.{s}', lambda bm: add_box2(bm, (.30, .12, .14), (cx, -.18, EL_Z + .07), bevel=.05))
    part(f'ForearmRidge_{s}', M['skin'], f'LowerArm.{s}', lambda bm: add_box2(bm, (.10, .09, .22), (cx + sx * .15, -.11, EL_Z - .13), taper=(1.2, 1.2), bevel=.035))
    part(f'BandStripe_{s}', M['blue2'], f'LowerArm.{s}', lambda bm: (add_box2(bm, (.40, .40, .018), (cx, 0, WR_Z + .12), bevel=.005), add_box2(bm, (.40, .40, .018), (cx, 0, WR_Z + .03), bevel=.005)))
    def knuckle_lines(bm):
        for k in range(3): add_box2(bm, (.012, .325, .085), (cx - .07 + k * .07, 0, WR_Z - .19), bevel=.002)
        add_box2(bm, (.012, .225, .012), (cx - sx * .178, 0, WR_Z - .06), bevel=.002)
    part(f'FingerLines_{s}', M['skin2'], f'Hand.{s}', knuckle_lines)
    def palm(bm):                                          # open hand (alternate, used for energy attacks)
        add_box2(bm, (.28, .15, .18), (cx, 0, WR_Z - .08), bevel=.04)
        for k in range(4): add_box2(bm, (.058, .12, .17 - abs(k - 1.5) * .018), (cx - .105 + k * .07, 0, WR_Z - .25), bevel=.018)
        add_box2(bm, (.07, .11, .15), (cx - sx * .17, 0, WR_Z - .10), (0, sx * .55, 0), bevel=.02)
    part(f'Palm_{s}', M['skin'], f'Hand.{s}', palm)
both(det_arms)
def lapel(sx, s):                                           # darker trim following the V neckline
    x0, z0, x1, z1 = 0.0, 1.19, sx * .325, 1.668
    ang = math.atan2(x1 - x0, z1 - z0); L = math.hypot(x1 - x0, z1 - z0); zm = (z0 + z1) / 2
    hd = (.52 + (.583 - .52) * (zm - TZ0) / (TZ1 - TZ0)) / 2
    part(f'Lapel_{s}', M['orange2'], 'Torso', lambda bm: add_box2(bm, (.05, .03, L + .02), ((x0 + x1) / 2 + sx * .02, -hd - .004, zm), (-.064, ang, 0), bevel=.008))
    part(f'Pec_{s}', M['blue'], 'Torso', lambda bm: add_box2(bm, (.17, .05, .15), (sx * .09, -.262, 1.545), (-.06, 0, 0), bevel=.022))
    part(f'Trap_{s}', M['blue'], 'Torso', lambda bm: add_box2(bm, (.24, .34, .10), (sx * .28, 0, TZ1 + .045), (0, sx * .20, 0), (.6, .8), bevel=.035))
    part(f'SideSeam_{s}', M['orange2'], 'Torso', lambda bm: add_box2(bm, (.02, .11, .64), (sx * .535, 0, 1.31), (0, sx * .19, 0), bevel=.004))
both(lapel)
part('Collar', M['blue2'], 'Torso', lambda bm: add_box2(bm, (.34, .34, .05), (0, 0, TZ1 + .03), bevel=.015))
def det_legs(sx, s):
    cx = sx * HIP_X
    part(f'Fold_Thigh_{s}', M['orange2'], f'Thigh.{s}', lambda bm: (add_box2(bm, (.26, .014, .016), (cx + sx * .03, -.268, KNEE_Z + .19), (0, sx * .45, 0), bevel=.003), add_box2(bm, (.18, .014, .016), (cx - sx * .06, -.268, KNEE_Z + .11), (0, -sx * .25, 0), bevel=.003)))
    part(f'Knee_{s}', M['orange'], f'Shin.{s}', lambda bm: add_box2(bm, (.34, .09, .13), (cx, -.215, KNEE_Z - .09), bevel=.04))
    part(f'Fold_Shin_{s}', M['orange2'], f'Shin.{s}', lambda bm: (add_box2(bm, (.20, .014, .016), (cx - sx * .04, -.238, ANK_Z + .15), (0, -sx * .35, 0), bevel=.003),))
    part(f'ToeCap_{s}', M['blue2'], f'Foot.{s}', lambda bm: add_box2(bm, (.355, .13, .10), (cx, -.352, .085), bevel=.035))
    part(f'ToeStripe_{s}', M['red'], f'Foot.{s}', lambda bm: add_box2(bm, (.05, .26, .02), (cx, -.27, .186), bevel=.006))
    part(f'Heel_{s}', M['blue2'], f'Foot.{s}', lambda bm: add_box2(bm, (.33, .10, .17), (cx, .13, .125), bevel=.03))
both(det_legs)
part('BeltStripe', M['blue2'], 'Hips', lambda bm: add_box2(bm, (.978, .568, .022), (0, 0, 1.0), bevel=.005))
def yell(bm):
    add_prism(bm, [(-.11, 1.82), (.11, 1.82), (.085, 1.715), (-.085, 1.715)], -HD / 2 - .014, -HD / 2 + .004)
part('Mouth_Yell', M['mouth'], 'Head', yell)
part('Teeth_Yell', M['white'], 'Head', lambda bm: add_box2(bm, (.19, .01, .024), (0, -HD / 2 - .018, 1.806), bevel=.003))
part('Tongue_Yell', M['tongue'], 'Head', lambda bm: add_box2(bm, (.11, .01, .03), (0, -HD / 2 - .018, 1.733), bevel=.004))

# ------------------------------------------------------------------ ARMATURE
arm_data = bpy.data.armatures.new('FighterRig'); rig = bpy.data.objects.new('FighterRig', arm_data); coll.objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
BONES = {}  # name -> (head, tail, parent)
def B(name, h, t, parent=None):
    h, t = Vector(h), Vector(t)
    if not name.startswith(LEG) and name != 'Root': h.z += E; t.z += E
    BONES[name] = (h, t, parent)
B('Root', (0, 0, 0), (0, 0, .25)); B('Hips', (0, 0, .98), (0, 0, 1.12), 'Root'); B('Torso', (0, 0, 1.12), (0, 0, TZ1), 'Hips'); B('Head', (0, 0, TZ1), (0, 0, 2.32), 'Torso')
B('HairA', (0, .34, 2.0), (0, .44, 1.45), 'Head'); B('HairB', (0, .44, 1.45), (0, .46, .95), 'HairA'); B('HairC', (0, .46, .95), (0, .46, .45), 'HairB')
for sx, s in ((1, 'L'), (-1, 'R')):
    x = sx * SH_X; B(f'UpperArm.{s}', (x, 0, TZ1), (x, 0, EL_Z), 'Torso'); B(f'LowerArm.{s}', (x, 0, EL_Z), (x, 0, WR_Z), f'UpperArm.{s}'); B(f'Hand.{s}', (x, 0, WR_Z), (x, 0, HAND_Z), f'LowerArm.{s}')
    x = sx * HIP_X; B(f'Thigh.{s}', (x, 0, HIP_Z), (x, 0, KNEE_Z), 'Hips'); B(f'Shin.{s}', (x, 0, KNEE_Z), (x, 0, ANK_Z), f'Thigh.{s}'); B(f'Foot.{s}', (x, 0, ANK_Z), (x, -.30, .05), f'Shin.{s}')
for n, (h, t, p) in BONES.items():
    eb = arm_data.edit_bones.new(n); eb.head, eb.tail = h, t; eb.roll = 0
    if p: eb.parent = arm_data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front = True; arm_data.display_type = 'OCTAHEDRAL'
for ob in list(objs.values()):                                      # rigid skin every part to its bone
    ob.parent = rig
    if ob.name.startswith('Hair_'):                                  # blend the mane across Head -> HairA -> HairB -> HairC by height
        stops = [(2.30, 'Head'), (2.00, 'HairA'), (1.50, 'HairB'), (1.00, 'HairC')]
        groups = {n: ob.vertex_groups.new(name=n) for _, n in stops}
        for v in ob.data.vertices:
            z = v.co.z
            if z >= stops[0][0] or v.co.y < .22: groups['Head'].add([v.index], 1.0, 'REPLACE'); continue
            if z <= stops[-1][0]: groups['HairC'].add([v.index], 1.0, 'REPLACE'); continue
            for (z0, n0), (z1, n1) in zip(stops, stops[1:]):
                if z0 >= z >= z1:
                    k = (z0 - z) / (z0 - z1); groups[n0].add([v.index], 1 - k, 'REPLACE'); groups[n1].add([v.index], k, 'REPLACE'); break
    else:
        vg = ob.vertex_groups.new(name=ob['bone']); vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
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

for ob in objs.values():
    if ob.name.startswith('Palm_') or ob.name.endswith('_Yell'): ob.hide_render = True; ob.hide_viewport = True
# ------------------------------------------------------------------ outputs
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'fighter_gold.blend'))
if '--no-render' in sys.argv: sys.exit()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import setup_studio, shoot, backdrop
if '--blend-only' not in sys.argv:
    cam = setup_studio(scene, coll)
    scene.cycles.samples = int(os.environ.get('SAMPLES', 160)); S = float(os.environ.get('SCALE', 1))
    scene.render.resolution_x, scene.render.resolution_y = int(2000 * S), int(2500 * S)
    VIEWS = dict(front=((0, -10.2, 1.75), (0, 0, 1.45), 80), three_quarter=((5.6, -8.4, 2.3), (0, 0, 1.45), 80), side=((10.2, 0, 1.75), (0, 0, 1.45), 80),
                 back=((0, 10.2, 2.0), (0, 0, 1.45), 80), back_quarter=((-5.8, 8.2, 2.4), (0, 0, 1.45), 80), face=((1.1, -4.0, 2.45), (0, 0, 2.2), 85))
    only = os.environ.get('VIEWS', '')
    for name, (loc, tgt, lens) in VIEWS.items():
        if only and name not in only.split(','): continue
        shoot(scene, cam, loc, tgt, lens, os.path.join(HERE, f'render_{name}.png')); backdrop(os.path.join(HERE, f'render_{name}.png')); print('rendered', name, flush=True)
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'fighter_gold.glb'), export_format='GLB', export_animations=True, use_visible=True); print('glb ok')
except Exception as e: print('glb export skipped:', e)
