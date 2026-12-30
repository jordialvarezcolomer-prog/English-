"""Original pink rubber brawler, Roblox-style: rounded-block volumes, full rig, face controls.
  python3 build_pink.py                      build pink/pink.blend and render the model sheet
  VIEWS=front SCALE=.4 SAMPLES=24 python3 build_pink.py
Facing -Y, +Z up, character's left = +X."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
root_coll = bpy.data.collections.new('Fighter'); scene.collection.children.link(root_coll)
def sub(name):
    c = bpy.data.collections.new(name); root_coll.children.link(c); return c
C = {k: sub(k) for k in ('Body', 'Face', 'Outfit', 'Rig')}

# ------------------------------------------------------------------ PBR materials
def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
def mat(name, col, rough=.6, metal=0.0, coat=0.0, bump=0.0, scale=40.0, var=0.0, sss=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .35, .35); b.inputs['Subsurface Scale'].default_value = .08
    if emit: b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emit
    if bump or var:
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
            nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        if var:
            big = nt.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 3.0; nt.links.new(tc.outputs['Object'], big.inputs['Vector'])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; base = lin(col)
            mx.inputs['A'].default_value = (*[x * (1 - var) for x in base], 1); mx.inputs['B'].default_value = (*[min(1, x * (1 + var)) for x in base], 1)
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .65
            nt.links.new(big.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    m.diffuse_color = (*lin(col), 1); return m
M = dict(skin=mat('Skin_Rubber', '#EE4F9B', .34, coat=.35, bump=.12, scale=55, var=.08, sss=.18),
         skin2=mat('Skin_Shade', '#C9307A', .38, coat=.3),
         white=mat('Pants_Cloth', '#E9E4DE', .85, bump=.35, scale=120, var=.05),
         vest=mat('Vest_Leather', '#2A1244', .42, coat=.15, bump=.3, scale=70, var=.18),
         trim=mat('Vest_Trim', '#6B2FA6', .5, bump=.2, scale=90),
         glove=mat('Glove_Leather', '#0D0B12', .36, coat=.2, bump=.25, scale=90),
         boot=mat('Boot_Leather', '#171026', .4, coat=.25, bump=.25, scale=60),
         gold=mat('Gold', '#F2B52A', .26, metal=1.0, bump=.06, scale=30),
         gem=mat('Gem', '#FF2FA8', .08, coat=1.0, emit=1.6),
         mouth=mat('Mouth_Inside', '#3A0620', .7), tongue=mat('Tongue', '#B8145E', .4),
         tooth=mat('Teeth', '#FFF6EC', .25, coat=.3), sclera=mat('Eye_White', '#FFF2C9', .2, coat=.6),
         iris=mat('Iris', '#FFB000', .1, coat=1.0, emit=.5), pupil=mat('Pupil', '#12020B', .08, coat=1.0),
         line=mat('Face_Line', '#4A0B30', .5))

# ------------------------------------------------------------------ geometry: superellipse lofts (rounded blocks)
objs = []
def make(name, verts, faces, m, coll, weights, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    me.materials.append(m); o = bpy.data.objects.new(name, me); C[coll].objects.link(o)
    groups = {}
    for i, v in enumerate(verts):
        w = weights(Vector(v)) if callable(weights) else {weights: 1.0}
        for b, k in w.items():
            if k <= 0: continue
            if b not in groups: groups[b] = o.vertex_groups.new(name=b)
            groups[b].add([i], k, 'REPLACE')
    objs.append(o); return o

def superpt(a, rx, ry, n):
    c, s = math.cos(a), math.sin(a)
    return (rx * math.copysign(abs(c) ** (2 / n), c), ry * math.copysign(abs(s) ** (2 / n), s))

def loft(name, rings, m, coll, weights, seg=40, n=3.2, caps=True, keep=None, thick=0.0):
    """rings: [(centre, rx, ry)] ; cross-section is a superellipse lying perpendicular to the path.
    keep(angle, ring_index) -> False removes that face (openings in clothes)."""
    cs = [Vector(r[0]) for r in rings]; V, F = [], []
    prev_x = Vector((1, 0, 0))
    for i, (c, rx, ry) in enumerate(rings):
        t = cs[min(i + 1, len(cs) - 1)] - cs[max(i - 1, 0)]; t.normalize()
        x = prev_x - t * prev_x.dot(t)
        if x.length < 1e-4: x = Vector((0, 1, 0)) - t * t.y
        x.normalize(); y = t.cross(x); prev_x = x
        if y.y < 0 and abs(t.z) > .9: y = -y
        for k in range(seg):
            a = 2 * math.pi * k / seg; u, v = superpt(a, rx, ry, n); V.append(Vector(c) + x * u + y * v)
    for i in range(len(rings) - 1):
        for k in range(seg):
            if keep and not keep(2 * math.pi * (k + .5) / seg, i): continue
            a = i * seg + k; b = i * seg + (k + 1) % seg; F.append((a, b, b + seg, a + seg))
    if caps: F.append(tuple(range(seg))[::-1]); F.append(tuple(range((len(rings) - 1) * seg, len(rings) * seg)))
    o = make(name, V, F, m, coll, weights)
    if thick:
        md = o.modifiers.new('Thickness', 'SOLIDIFY'); md.thickness = thick; md.offset = 0
    return o

def box(name, size, centre, m, coll, bone, rot=(0, 0, 0), bevel=.04, seg=3, taper=1.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if v.co.z > 0: v.co.x *= taper; v.co.y *= taper
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * .45), segments=seg, affect='EDGES', profile=.5)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(centre)) @ Euler(rot, 'XYZ').to_matrix().to_4x4(), verts=bm.verts)
    bm.verts.ensure_lookup_table(); V = [v.co.copy() for v in bm.verts]; F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    return make(name, V, F, m, coll, bone)

def prism(name, pts, y0, y1, m, coll, bone, bevel=.008):
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    o = make(name, V, F, m, coll, bone, smooth=False)
    if bevel: md = o.modifiers.new('Bevel', 'BEVEL'); md.width = bevel; md.segments = 2
    return o

def smooth01(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def chain(levels):
    """weights by height: levels = [(z_boundary, bone_above, bone_below, softness)] from top to bottom"""
    def w(v):
        out = {levels[0][1]: 1.0}
        for z, up, dn, soft in levels:
            k = smooth01((z + soft - v.z) / (2 * soft))
            if k > 0:
                have = out.pop(up, 0.0)
                out[up] = have * (1 - k); out[dn] = out.get(dn, 0) + have * k
        return out
    return w

def interp(table, z):
    """piecewise linear over [(z, a, b, ...)] sorted by z"""
    if z <= table[0][0]: return table[0][1:]
    for p, q in zip(table, table[1:]):
        if z <= q[0]:
            u = (z - p[0]) / (q[0] - p[0]); return tuple(a + (b - a) * u for a, b in zip(p[1:], q[1:]))
    return table[-1][1:]

# ------------------------------------------------------------------ dimensions
HIP_Z, KNEE_Z, ANK_Z = 1.08, .68, .30
SH_Z, EL_Z, WR_Z = 1.83, 1.40, 1.00
SH_X, HIP_X = .74, .30
HZ0, HZ1, HW, HD, HN = 1.98, 2.80, .47, .40, 3.4          # head: half width / depth, superellipse power

# ------------------------------------------------------------------ TORSO
TOR = [(1.02, .36, .27), (1.12, .41, .31), (1.24, .43, .345), (1.38, .42, .33), (1.55, .50, .34), (1.70, .60, .37), (1.83, .62, .34), (1.93, .50, .28), (2.00, .26, .22), (2.04, .20, .19)]
torso_w = chain([(1.62, 'Chest', 'Torso', .10), (1.25, 'Torso', 'Hips', .09)])
def dense(z0, z1, step=.035):
    n = max(2, int((z1 - z0) / step)); return [z0 + (z1 - z0) * i / n for i in range(n + 1)]
loft('Torso', [((0, 0, z), *interp(TOR, z)) for z in dense(1.02, 2.04)], M['skin'], 'Body', torso_w, seg=48, n=3.0)
for sx, s in ((1, 'L'), (-1, 'R')):
    box(f'Pec_{s}', (.40, .16, .27), (sx * .205, -.285, 1.70), M['skin'], 'Body', 'Chest', rot=(-.10, 0, sx * .12), bevel=.075, seg=4)
    for k, z in enumerate((1.485, 1.365)):
        box(f'Ab{k}_{s}', (.15, .08, .10), (sx * .09, -.322 + .004 * k, z), M['skin'], 'Body', 'Torso', bevel=.04)
    box(f'Trap_{s}', (.34, .30, .14), (sx * .25, .03, 1.96), M['skin'], 'Body', 'Chest', rot=(0, sx * .38, 0), bevel=.065, seg=4)
box('Navel', (.035, .02, .035), (0, -.362, 1.262), M['skin2'], 'Body', 'Torso', bevel=.012)

# vest: open at the front, sleeveless, with trim along the opening
vz = dense(1.34, 1.975, .03)
def opening(a, i):
    z = vz[i]; half = .24 + .42 * smooth01((z - 1.34) / .6)          # radians either side of the front (-90 deg)
    d = abs(((a - 1.5 * math.pi) + math.pi) % (2 * math.pi) - math.pi)
    side = min(abs(a), abs(a - 2 * math.pi), abs(a - math.pi))
    return d > half and not (z > 1.62 and z < 1.90 and side < .42)   # arm holes
loft('Vest', [((0, 0, z), interp(TOR, z)[0] + .045, interp(TOR, z)[1] + (.085 if z < 1.86 else .05)) for z in vz], M['vest'], 'Outfit', torso_w, seg=72, n=3.0, caps=False, keep=opening, thick=.028)
for sx, s in ((1, 'L'), (-1, 'R')):
    path = []
    for z in dense(1.34, 1.95, .04):
        half = .24 + .42 * smooth01((z - 1.34) / .6); a = 1.5 * math.pi + sx * half
        rx, ry = interp(TOR, z); u, v = superpt(a, rx + .06, ry + (.10 if z < 1.86 else .065), 3.0); path.append(((u, v, z), .022, .022))
    loft(f'Vest_Trim_{s}', path, M['gold'], 'Outfit', torso_w, seg=10, n=2.0)
    loft(f'Vest_Collar_{s}', [((sx * .20, -.19, 1.95), .06, .02), ((sx * .34, -.10, 2.05), .085, .025), ((sx * .33, .10, 2.07), .075, .022), ((sx * .16, .24, 2.06), .06, .02)], M['trim'], 'Outfit', 'Chest', seg=14, n=2.6)
    box(f'Shoulder_Guard_{s}', (.30, .42, .09), (sx * .52, 0, 1.975), M['vest'], 'Outfit', 'Chest', rot=(0, sx * .34, 0), bevel=.035)
    box(f'Shoulder_Edge_{s}', (.06, .44, .10), (sx * .66, 0, 1.935), M['gold'], 'Outfit', 'Chest', rot=(0, sx * .34, 0), bevel=.022)
hexpts = lambda r, cx, cz: [(cx + r * math.cos(math.pi / 3 * i), cz + r * math.sin(math.pi / 3 * i)) for i in range(6)]
prism('Vest_Back_Crest', hexpts(.17, 0, 1.68), .405, .43, M['gold'], 'Outfit', 'Chest')
prism('Vest_Back_Gem', hexpts(.085, 0, 1.68), .425, .448, M['gem'], 'Outfit', 'Chest')

# belt, buckle and hip sash
loft('Belt', [((0, 0, z), .455 + e, .375 + e) for z, e in ((1.05, -.01), (1.07, .012), (1.17, .012), (1.19, -.01))], M['gold'], 'Outfit', 'Hips', seg=64, n=3.0)
loft('Belt_Inlay', [((0, 0, z), .475, .395) for z in (1.10, 1.14)], M['vest'], 'Outfit', 'Hips', seg=64, n=3.0)
prism('Buckle', hexpts(.155, 0, 1.12), -.45, -.385, M['gold'], 'Outfit', 'Hips', .014)
prism('Buckle_Plate', hexpts(.108, 0, 1.12), -.467, -.445, M['vest'], 'Outfit', 'Hips')
prism('Buckle_Gem', hexpts(.066, 0, 1.12), -.488, -.462, M['gem'], 'Outfit', 'Hips', .016)
sash_w = chain([(.86, 'Sash1', 'Sash2', .10)])
loft('Sash', [((.30 + .10 * k, -.36 - .06 * math.sin(k * 2.2), 1.08 - .52 * k), .085 + .045 * k, .016) for k in [i / 14 for i in range(15)]], M['trim'], 'Outfit', sash_w, seg=20, n=3.0)
box('Sash_Knot', (.16, .12, .13), (.31, -.385, 1.10), M['trim'], 'Outfit', 'Hips', bevel=.045)
box('Sash_Tip', (.25, .03, .045), (.395, -.34, .575), M['gold'], 'Outfit', 'Sash2', bevel=.012)

# ------------------------------------------------------------------ LEGS: baggy white trousers, dark boots with gold
loft('Pelvis', [((0, 0, z), rx, ry) for z, rx, ry in ((.86, .28, .24), (.93, .42, .32), (1.05, .44, .355), (1.11, .42, .34))], M['white'], 'Outfit', 'Hips', seg=48)
for sx, s in ((1, 'L'), (-1, 'R')):
    cx = sx * HIP_X
    leg_w = chain([(1.0, 'Hips', f'Thigh.{s}', .09), (KNEE_Z, f'Thigh.{s}', f'Shin.{s}', .09)])
    TAB = [(.36, .165, .165), (.40, .20, .21), (.46, .30, .31), (.56, .335, .34), (.68, .29, .30), (.80, .345, .35), (.92, .33, .34), (1.02, .27, .29), (1.08, .20, .24)]
    rings = []
    for z in dense(.36, 1.08, .02):
        rx, ry = interp(TAB, z); fold = 1 + .035 * math.sin(z * 46 + sx) * smooth01((.62 - z) * 6) + .022 * math.sin(z * 31)
        rings.append(((cx + sx * .06 * math.sin(math.pi * (z - .36) / .72), 0, z), rx * fold, ry * fold))
    loft(f'Trouser_{s}', rings, M['white'], 'Outfit', leg_w, seg=48, n=2.6)
    loft(f'Ankle_Wrap_{s}', [((cx, 0, z), .19 + e, .20 + e) for z, e in ((.33, 0), (.35, .02), (.41, .02), (.43, 0))], M['trim'], 'Outfit', f'Shin.{s}', seg=36)
    loft(f'Boot_Shaft_{s}', [((cx, 0, z), rx, ry) for z, rx, ry in ((.13, .185, .20), (.22, .19, .21), (.34, .175, .185))], M['boot'], 'Outfit', f'Foot.{s}', seg=36, n=3.4)
    box(f'Boot_Foot_{s}', (.40, .66, .18), (cx, -.13, .135), M['boot'], 'Outfit', f'Foot.{s}', bevel=.08, seg=4)
    box(f'Boot_Sole_{s}', (.43, .70, .055), (cx, -.13, .03), M['gold'], 'Outfit', f'Foot.{s}', bevel=.02)
    box(f'Boot_Toe_{s}', (.41, .17, .15), (cx, -.40, .14), M['gold'], 'Outfit', f'Foot.{s}', bevel=.065, seg=4)
    box(f'Boot_Strap_{s}', (.42, .10, .05), (cx, -.21, .225), M['gold'], 'Outfit', f'Foot.{s}', rot=(.06, 0, 0), bevel=.018)
    prism(f'Boot_Badge_{s}', hexpts(.052, cx, .285), -.225, -.19, M['gem'], 'Outfit', f'Foot.{s}')

# ------------------------------------------------------------------ ARMS: one continuous elastic tube per arm; gloves with jointed fingers
FINGERS = (('Index', -.095), ('Middle', 0.0), ('Ring', .095))
for sx, s in ((1, 'L'), (-1, 'R')):
    cx = sx * SH_X
    arm_w = chain([(EL_Z, f'UpperArm.{s}', f'LowerArm.{s}', .075)])
    TAB = [(.99, .125, .13), (1.10, .165, .17), (1.24, .205, .21), (1.33, .175, .18), (1.40, .155, .16), (1.48, .19, .20), (1.62, .235, .245), (1.74, .215, .23), (1.86, .235, .25), (1.95, .16, .18), (1.99, .07, .08)]
    loft(f'Arm_{s}', [((cx - sx * .17 * smooth01((z - 1.6) / .4), 0, z), *interp(TAB, z)) for z in dense(.99, 1.99, .028)], M['skin'], 'Body', arm_w, seg=36, n=2.7)
    loft(f'Glove_Cuff_{s}', [((cx, 0, z), r, r) for z, r in ((.97, .15), (1.0, .175), (1.09, .195), (1.17, .222), (1.19, .20))], M['glove'], 'Outfit', f'Hand.{s}', seg=36, n=3.0)
    loft(f'Glove_Ring_{s}', [((cx, 0, z), r, r) for z, r in ((1.165, .222), (1.18, .24), (1.20, .222))], M['gold'], 'Outfit', f'Hand.{s}', seg=36, n=3.0)
    box(f'Glove_Palm_{s}', (.31, .24, .26), (cx, 0, .865), M['glove'], 'Outfit', f'Hand.{s}', bevel=.085, seg=4)
    box(f'Glove_Plate_{s}', (.05, .17, .15), (cx + sx * .155, 0, .875), M['gold'], 'Outfit', f'Hand.{s}', bevel=.022)
    for fname, fx in FINGERS:
        # fingers lie side by side across the palm (front-to-back), curl towards the body
        y = fx
        box(f'{fname}1_{s}', (.13, .085, .14), (cx, y, .69), M['glove'], 'Outfit', f'{fname}1.{s}', bevel=.038)
        box(f'{fname}2_{s}', (.12, .08, .12), (cx, y, .575), M['glove'], 'Outfit', f'{fname}2.{s}', bevel=.038)
    box(f'Thumb1_{s}', (.10, .10, .13), (cx - sx * .12, -.135, .86), M['glove'], 'Outfit', f'Thumb1.{s}', rot=(.35, 0, 0), bevel=.04)
    box(f'Thumb2_{s}', (.09, .09, .11), (cx - sx * .12, -.165, .755), M['glove'], 'Outfit', f'Thumb2.{s}', rot=(.20, 0, 0), bevel=.038)

# ------------------------------------------------------------------ HEAD
def head_r(z):
    u = (z - (HZ0 + HZ1) / 2) / ((HZ1 - HZ0) / 2); u = max(-1, min(1, u))
    s = max(0.0, 1 - abs(u) ** 3.6) ** (1 / 3.0); cheek = 1 + .05 * math.exp(-((z - 2.20) / .14) ** 2)
    return HW * s * cheek + .004, HD * s * cheek + .004
loft('Head', [((0, 0, z), *head_r(z)) for z in [HZ0 + (HZ1 - HZ0) * (.5 - .5 * math.cos(math.pi * i / 34)) for i in range(35)]], M['skin'], 'Body', 'Head', seg=72, n=HN)
loft('Neck', [((0, 0, z), .19, .18) for z in (1.95, 2.05)], M['skin'], 'Body', 'Head', seg=28)

def front(x, z, off=0.0):
    """point on the face surface"""
    rx, ry = head_r(z); k = min(.995, abs(x) / rx)
    return Vector((x, -ry * (1 - k ** HN) ** (1 / HN) - off, z))
def strip(name, x0, x1, top, bot, m, bone, off=.006, nx=36, nz=5, coll='Face', shapes=None):
    """patch glued to the face between two curves z=top(x), z=bot(x). shapes: {name: (top, bot, x0, x1)} become shape keys"""
    def verts(a, b, tf, bf):
        V = []
        for i in range(nx + 1):
            x = a + (b - a) * i / nx; zt, zb = tf(x), bf(x)
            for j in range(nz + 1): V.append(front(x, zb + (zt - zb) * j / nz, off))
        return V
    F = [(i * (nz + 1) + j, (i + 1) * (nz + 1) + j, (i + 1) * (nz + 1) + j + 1, i * (nz + 1) + j + 1) for i in range(nx) for j in range(nz)]
    o = make(name, verts(x0, x1, top, bot), F, m, coll, bone)
    if shapes:
        o.shape_key_add(name='Basis', from_mix=False)
        for k, (tf, bf, a, b) in shapes.items():
            sk = o.shape_key_add(name=k, from_mix=False)
            for i, v in enumerate(verts(a, b, tf, bf)): sk.data[i].co = v
    return o

# mouth: wide crooked grin; shape keys Yell and Closed
MW = .30
def m_top(x, lift=2.245, curve=.07, skew=.018): u = x / MW; return lift + curve * u * u + skew * u
def m_bot(x, low=2.115, skew=.018): u = max(-1, min(1, x / MW)); return m_top(x) - (m_top(x) - low - skew * u) * max(0, 1 - u * u) ** .65 - .004
YW = .225
y_top = lambda x: 2.27 + .02 * (x / YW) ** 2
y_bot = lambda x: y_top(x) - .215 * max(0, 1 - (x / YW) ** 2) ** .5 - .004
c_top = lambda x: m_top(x, 2.19, .09, .025) + .007
c_bot = lambda x: m_top(x, 2.19, .09, .025) - .009
strip('Mouth', -MW, MW, m_top, m_bot, M['mouth'], 'Head', .006, shapes={'Yell': (y_top, y_bot, -YW, YW), 'Closed': (c_top, c_bot, -MW, MW)})
strip('Tongue', -.15, .15, lambda x: m_bot(x) + .045 * max(0, 1 - (x / .15) ** 2) ** .5, lambda x: m_bot(x) + .006, M['tongue'], 'Head', .009,
      shapes={'Yell': (lambda x: y_bot(x) + .07 * max(0, 1 - (x / .14) ** 2) ** .5, lambda x: y_bot(x) + .008, -.14, .14), 'Closed': (c_bot, c_bot, -.1, .1)})
def teeth(name, upper):
    n = 7
    def zig(x, a, b, tf, bf):
        u = (x - a) / (b - a) * n; tri = 1 - abs((u % 1) * 2 - 1); h = (.050 if int(u) in (1, 5) else .030) * tri
        gap = max(0.0, tf(x) - bf(x))
        return (tf(x), tf(x) - min(gap * .48, .014 + h)) if upper else (bf(x) + min(gap * .45, .008 + h * .6), bf(x))
    def pair(a, b, tf, bf): return (lambda x: zig(x, a, b, tf, bf)[0], lambda x: zig(x, a, b, tf, bf)[1], a, b)
    a, b = -MW * .93, MW * .93; t0, b0, _, _ = pair(a, b, m_top, m_bot)
    return strip(name, a, b, t0, b0, M['tooth'], 'Head', .012, nx=n * 12, nz=2,
                 shapes={'Yell': pair(-YW * .9, YW * .9, y_top, y_bot), 'Closed': (lambda x: c_top(x) - .008, lambda x: c_top(x) - .008, a, b)})
teeth('Teeth_Upper', True); teeth('Teeth_Lower', False)
def lip(x, a, b, tf, bf, up, w=.012):
    z = tf(x) if up else bf(x); return z + w / 2, z - w / 2
for nm, up in (('Lip_Upper', True), ('Lip_Lower', False)):
    f0 = lambda tf, bf, a, b, up=up: (lambda x: lip(x, a, b, tf, bf, up)[0], lambda x: lip(x, a, b, tf, bf, up)[1], a, b)
    t0, b0, _, _ = f0(m_top, m_bot, -MW, MW)
    strip(nm, -MW, MW, t0, b0, M['line'], 'Head', .014, nz=1, shapes={'Yell': f0(y_top, y_bot, -YW, YW), 'Closed': f0(c_top, c_bot, -MW, MW)})
for sx, s in ((1, 'L'), (-1, 'R')):
    strip(f'Dimple_{s}', *sorted((sx * .29, sx * .34)), lambda x: m_top(x) + .05, lambda x: m_top(x) + .032, M['line'], 'Head', .008, nx=8, nz=1)
    # nostrils
    strip(f'Nostril_{s}', *sorted((sx * .028, sx * .068)), lambda x, sx=sx: 2.345 + .018 * max(0, 1 - ((x - sx * .048) / .02) ** 2) ** .5, lambda x, sx=sx: 2.345 - .014 * max(0, 1 - ((x - sx * .048) / .02) ** 2) ** .5, M['line'], 'Head', .007, nx=12, nz=3)
    # eyes: small, slanted
    ex, ez = sx * .165, 2.475
    ell = lambda x, sg, rx, rz, x0, z0, tilt: z0 + tilt * (x - x0) + sg * rz * max(0, 1 - ((x - x0) / rx) ** 2) ** .5
    def eye(name, rx, rz, x0, z0, m, off, bone=f'Head', tilt=.20 * sx):
        strip(name, x0 - rx, x0 + rx, lambda x: ell(x, 1, rx, rz, x0, z0, tilt), lambda x: ell(x, -1, rx, rz, x0, z0, tilt), m, bone, off, nx=24, nz=6)
    eye(f'EyeRim_{s}', .108, .074, ex, ez, M['line'], .005)
    eye(f'EyeWhite_{s}', .092, .060, ex, ez, M['sclera'], .010)
    eye(f'Iris_{s}', .042, .050, ex - sx * .016, ez - .004, M['iris'], .015, f'Eye.{s}', 0)
    eye(f'Pupil_{s}', .014, .038, ex - sx * .018, ez - .004, M['pupil'], .019, f'Eye.{s}', 0)
    eye(f'Glint_{s}', .010, .011, ex - sx * .034, ez + .018, M['tooth'], .024, f'Eye.{s}', 0)
    # heavy upper lid (moves down with the Lid bone) and brow ridge
    strip(f'Lid_{s}', ex - .115, ex + .115, lambda x: ez + .20 * sx * (x - ex) + .092, lambda x: ez + .20 * sx * (x - ex) + .046, M['skin'], f'Lid.{s}', .028, nx=20, nz=3)
    strip(f'LidLine_{s}', ex - .115, ex + .115, lambda x: ez + .20 * sx * (x - ex) + .050, lambda x: ez + .20 * sx * (x - ex) + .037, M['line'], f'Lid.{s}', .031, nx=20, nz=1)
    loft(f'Brow_{s}', [(front(sx * x, z, .02), r, r) for x, z, r in ((.045, 2.548, .030), (.12, 2.585, .048), (.21, 2.628, .045), (.30, 2.655, .022))], M['skin2'], 'Face', f'Brow.{s}', seg=16, n=2.0)
    # side fins (the small lateral appendages): swept-back blades with a gold ring
    fin = [((sx * .43, .04, 2.44), .075, .13), ((sx * .55, .09, 2.49), .062, .115), ((sx * .66, .18, 2.57), .040, .085), ((sx * .72, .29, 2.68), .020, .048), ((sx * .735, .37, 2.79), .005, .008)]
    loft(f'Fin_{s}', fin, M['skin'], 'Body', f'Fin.{s}', seg=28, n=2.2)
    loft(f'Fin_Ring_{s}', [((sx * x, y, z), r, rr) for x, y, z, r, rr in ((.535, .083, 2.482, .070, .124), (.56, .097, 2.497, .074, .128), (.585, .115, 2.515, .064, .115))], M['gold'], 'Outfit', f'Fin.{s}', seg=28, n=2.2)

# head crest: a long whip from the crown that falls down the back, ending in a two-pronged tail with a gem
def bez(p, t):
    q = [Vector(x) for x in p]
    while len(q) > 1: q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
    return q[0]
CREST = [(0, -.04, 2.74), (0, -.16, 3.45), (0, .45, 3.62), (0, .96, 3.18), (0, .80, 2.55), (0, 1.02, 2.12)]
CPTS = [bez(CREST, i / 6) for i in range(7)]
def seg_weights(v):
    best = min(range(6), key=lambda i: ((CPTS[i] + CPTS[i + 1]) / 2 - v).length)
    a, b = CPTS[best], CPTS[best + 1]; u = max(0, min(1, (v - a).dot(b - a) / (b - a).length_squared))
    w = {f'Crest{best + 1}': 1.0}
    if u > .65 and best < 5: k = (u - .65) / .7; w = {f'Crest{best + 1}': 1 - k, f'Crest{best + 2}': k}
    if u < .35: k = (.35 - u) / .7; prev = f'Crest{best}' if best else 'Head'; w = {f'Crest{best + 1}': 1 - k, prev: k}
    return w
def crad(t): return .175 * (1 - t) ** .9 + .052
loft('Crest', [(bez(CREST, i / 60), crad(i / 60), crad(i / 60)) for i in range(61)], M['skin'], 'Body', seg_weights, seg=28, n=2.3)
loft('Crest_Base', [((0, -.04 - .006 * k, 2.76 + .03 * k), r, r) for k, r in enumerate((.225, .235, .19))], M['gold'], 'Outfit', 'Head', seg=36, n=2.4)
for t in (.34, .72):
    loft(f'Crest_Ring_{int(t * 100)}', [(bez(CREST, t + d), crad(t) + e, crad(t) + e) for d, e in ((-.022, .002), (-.012, .024), (.012, .024), (.022, .002))], M['gold'], 'Outfit', seg_weights, seg=28, n=2.3)
tip = bez(CREST, 1.0); tdir = (tip - bez(CREST, .97)).normalized()
for sx in (1, -1):
    loft(f'Crest_Prong_{"L" if sx > 0 else "R"}', [(tip + tdir * d + Vector((sx * o, 0, 0)), r, r * .6) for d, o, r in ((0, .0, .055), (.10, .07, .058), (.20, .13, .040), (.31, .14, .004))], M['skin'], 'Body', 'Crest6', seg=16, n=2.0)
def octa(name, c, r, h, m, bone):
    c = Vector(c); V = [c + Vector(v) for v in ((r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, h), (0, 0, -h))]
    F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    return make(name, V, F, m, 'Outfit', bone, smooth=False)
octa('Crest_Gem', tip + tdir * .14, .055, .09, M['gem'], 'Crest6')

# ------------------------------------------------------------------ ARMATURE
arm = bpy.data.armatures.new('PinkRig'); rig = bpy.data.objects.new('FighterRig', arm); C['Rig'].objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
def B(name, h, t, parent=None):
    eb = arm.edit_bones.new(name); eb.head, eb.tail = Vector(h), Vector(t); eb.roll = 0
    if parent: eb.parent = arm.edit_bones[parent]
    return eb
B('Root', (0, 0, 0), (0, 0, .3)); B('Hips', (0, 0, 1.08), (0, 0, 1.25), 'Root'); B('Torso', (0, 0, 1.25), (0, 0, 1.62), 'Hips'); B('Chest', (0, 0, 1.62), (0, 0, 2.0), 'Torso')
B('Head', (0, 0, 2.0), (0, 0, 2.8), 'Chest')
for i in range(6): B(f'Crest{i + 1}', CPTS[i], CPTS[i + 1], 'Head' if i == 0 else f'Crest{i}')
B('Sash1', (.31, -.38, 1.08), (.36, -.40, .84), 'Hips'); B('Sash2', (.36, -.40, .84), (.40, -.36, .56), 'Sash1')
for sx, s in ((1, 'L'), (-1, 'R')):
    x = sx * SH_X
    B(f'UpperArm.{s}', (x - sx * .10, 0, SH_Z), (x, 0, EL_Z), 'Chest'); B(f'LowerArm.{s}', (x, 0, EL_Z), (x, 0, WR_Z), f'UpperArm.{s}'); B(f'Hand.{s}', (x, 0, WR_Z), (x, 0, .76), f'LowerArm.{s}')
    for fname, fy in FINGERS:
        B(f'{fname}1.{s}', (x, fy, .755), (x, fy, .635), f'Hand.{s}'); B(f'{fname}2.{s}', (x, fy, .635), (x, fy, .52), f'{fname}1.{s}')
    B(f'Thumb1.{s}', (x - sx * .12, -.11, .93), (x - sx * .12, -.15, .80), f'Hand.{s}'); B(f'Thumb2.{s}', (x - sx * .12, -.15, .80), (x - sx * .12, -.175, .70), f'Thumb1.{s}')
    hx = sx * HIP_X
    B(f'Thigh.{s}', (hx, 0, HIP_Z), (hx, 0, KNEE_Z), 'Hips'); B(f'Shin.{s}', (hx, 0, KNEE_Z), (hx, 0, ANK_Z), f'Thigh.{s}'); B(f'Foot.{s}', (hx, 0, ANK_Z), (hx, -.36, .10), f'Shin.{s}')
    B(f'Eye.{s}', (sx * .15, -HD, 2.475), (sx * .15, -HD - .1, 2.475), 'Head'); B(f'Lid.{s}', (sx * .165, -HD, 2.55), (sx * .165, -HD - .1, 2.55), 'Head')
    B(f'Brow.{s}', (sx * .16, -HD, 2.60), (sx * .16, -HD - .1, 2.60), 'Head'); B(f'Fin.{s}', (sx * .43, .04, 2.44), (sx * .66, .18, 2.57), 'Head')
for s, sx in (('L', 1), ('R', -1)):                      # IK targets and poles (off until the slider is raised)
    B(f'IK_Hand.{s}', (sx * SH_X, 0, WR_Z), (sx * SH_X, -.2, WR_Z), 'Root'); B(f'IK_Foot.{s}', (sx * HIP_X, 0, ANK_Z), (sx * HIP_X, -.2, ANK_Z), 'Root')
    B(f'Pole_Elbow.{s}', (sx * SH_X, .8, EL_Z), (sx * SH_X, 1.0, EL_Z), 'Root'); B(f'Pole_Knee.{s}', (sx * HIP_X, -.9, KNEE_Z), (sx * HIP_X, -1.1, KNEE_Z), 'Root')
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front = True

def drive(owner, path, prop, expr='v', index=-1):
    fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    d = fc.driver; d.type = 'SCRIPTED'; var = d.variables.new(); var.name = 'v'; var.type = 'SINGLE_PROP'
    var.targets[0].id = rig; var.targets[0].data_path = f'["{prop}"]'; d.expression = expr
def prop(name, default, lo, hi, tip):
    rig[name] = float(default); rig.id_properties_ui(name).update(min=lo, max=hi, description=tip)
for n, d, lo, hi, tip in (('yell', 0, 0, 1, 'open shouting mouth'), ('closed', 0, 0, 1, 'closed smirk'), ('anger', 0, -1, 1, 'brows'), ('lids', 0, 0, 1, 'squint / blink'),
                          ('look_x', 0, -1, 1, 'eyes left-right'), ('look_z', 0, -1, 1, 'eyes up-down'), ('ik_hand_L', 0, 0, 1, 'IK'), ('ik_hand_R', 0, 0, 1, 'IK'), ('ik_foot_L', 0, 0, 1, 'IK'), ('ik_foot_R', 0, 0, 1, 'IK')):
    prop(n, d, lo, hi, tip)
for o in objs:
    o.parent = rig
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig; md.use_deform_preserve_volume = True
    o.modifiers.move(len(o.modifiers) - 1, 0)
    if o.data.shape_keys:
        for key, pr in (('Yell', 'yell'), ('Closed', 'closed')): drive(o.data.shape_keys.key_blocks[key], 'value', pr)
for s, sg in (('L', 1), ('R', -1)):
    for bone, pr, chain_len, pole in ((f'LowerArm.{s}', f'ik_hand_{s}', 2, f'Pole_Elbow.{s}'), (f'Shin.{s}', f'ik_foot_{s}', 2, f'Pole_Knee.{s}')):
        c = rig.pose.bones[bone].constraints.new('IK'); c.target = rig; c.subtarget = f'IK_{"Hand" if "Arm" in bone else "Foot"}.{s}'; c.chain_count = chain_len
        c.pole_target = rig; c.pole_subtarget = pole; c.pole_angle = math.radians(-90 if 'Shin' in bone else 90); drive(c, 'influence', pr)
    pb = rig.pose.bones[f'Brow.{s}']; pb.rotation_mode = 'XYZ'
    lid = rig.pose.bones[f'Lid.{s}']; eye = rig.pose.bones[f'Eye.{s}']
    # face bones point towards -Y, so local X is left-right and local Z is up-down
    drive(pb, 'rotation_euler', 'anger', f'{-sg * .30}*v', 1); drive(pb, 'location', 'anger', '-.03*v', 2)
    drive(lid, 'location', 'lids', '-.085*v', 2); drive(eye, 'location', 'look_x', '.022*v', 0); drive(eye, 'location', 'look_z', '.018*v', 2)
# organised bone collections
for cname, pred in (('Body', lambda n: n.split('.')[0] in ('Root', 'Hips', 'Torso', 'Chest', 'Head', 'UpperArm', 'LowerArm', 'Hand', 'Thigh', 'Shin', 'Foot')),
                    ('Fingers', lambda n: n.startswith(('Index', 'Middle', 'Ring', 'Thumb'))), ('Face', lambda n: n.startswith(('Eye', 'Lid', 'Brow'))),
                    ('Appendages', lambda n: n.startswith(('Crest', 'Fin', 'Sash'))), ('IK', lambda n: n.startswith(('IK_', 'Pole_')))):
    bc = arm.collections.new(cname)
    for b in arm.bones:
        if pred(b.name): bc.assign(b)
for b in arm.bones:                                       # stretching a limb must not shear the pieces after it
    if b.parent: b.inherit_scale = 'NONE'

# ------------------------------------------------------------------ save + model sheet
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'pink.blend'))
print('built', len(objs), 'meshes', len(arm.bones), 'bones')
if '--no-render' in sys.argv: sys.exit()
# relaxed combat pose for the sheet (FK, set on the live rig only, not saved)
sys.path.insert(0, os.path.dirname(HERE))
from studio import setup_studio, shoot, backdrop
def rot(bone, x=0, y=0, z=0):
    """rotation about world axes (rest orientation), applied to a pose bone"""
    pb = rig.pose.bones[bone]; R = Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix(); r = arm.bones[bone].matrix_local.to_3x3()
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (r.inverted() @ R @ r).to_quaternion()
if os.environ.get('POSE', '1') == '1':
    for sx, s in ((1, 'L'), (-1, 'R')):
        rot(f'UpperArm.{s}', -8, -sx * 24, 0); rot(f'LowerArm.{s}', -42, sx * 8, 0); rot(f'Thigh.{s}', 0, -sx * 9, sx * 8); rot(f'Foot.{s}', 0, sx * 9, 0)
        for f, _ in FINGERS: rot(f'{f}1.{s}', 0, sx * 55, 0); rot(f'{f}2.{s}', 0, sx * 70, 0)
        rot(f'Thumb1.{s}', 0, sx * 25, 0)
cam = setup_studio(scene, C['Rig'])
scene.cycles.samples = int(os.environ.get('SAMPLES', 96)); S = float(os.environ.get('SCALE', 1))
scene.render.resolution_x, scene.render.resolution_y = int(1600 * S), int(2000 * S)
VIEWS = dict(front=((0, -10.6, 2.0), (0, 0, 1.72), 80), three_quarter=((5.8, -8.8, 2.6), (0, .1, 1.72), 80), side=((10.8, .2, 2.0), (0, .25, 1.72), 80),
             back=((-3.6, 10.0, 2.6), (0, 0, 1.72), 80), face=((1.0, -4.4, 2.6), (0, 0, 2.45), 85))
only = os.environ.get('VIEWS', '')
for name, (loc, tgt, lens) in VIEWS.items():
    if only and name not in only.split(','): continue
    p = os.path.join(HERE, f'render_{name}.png'); shoot(scene, cam, loc, tgt, lens, p); backdrop(p); print('rendered', name, flush=True)
