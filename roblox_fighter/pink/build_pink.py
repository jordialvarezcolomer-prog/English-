"""Original pink rubber brawler, Roblox-style: rounded-block volumes, full rig, face controls.
  python3 build_pink.py                      build pink/pink.blend and render the model sheet
  VIEWS=front SCALE=.4 SAMPLES=24 python3 build_pink.py
Facing -Y, +Z up, character's left = +X."""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler, noise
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
def mat(name, col, rough=.6, metal=0.0, coat=0.0, bump=0.0, scale=40.0, var=0.0, sss=0.0, emit=0.0, rvar=0.0, cells=0.0, cell_scale=60.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    N = nt.nodes.new; L = nt.links.new
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .1
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .32, .3); b.inputs['Subsurface Scale'].default_value = .11
    if emit: b.inputs['Emission Color'].default_value = (*lin(col), 1); b.inputs['Emission Strength'].default_value = emit
    tc = N('ShaderNodeTexCoord')
    def noise(sc, detail=4):
        nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = detail; L(tc.outputs['Object'], nz.inputs['Vector']); return nz
    def rng(src, a, bb, lo=.35, hi=.65):
        mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = lo; mr.inputs['From Max'].default_value = hi
        mr.inputs['To Min'].default_value = a; mr.inputs['To Max'].default_value = bb; L(src, mr.inputs['Value']); return mr.outputs['Result']
    normal = None
    if bump:
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .015
        L(noise(scale).outputs['Fac'], bp.inputs['Height']); normal = bp.outputs['Normal']
    if cells:                                                   # leather grain / skin pores
        vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = cell_scale; vo.feature = 'DISTANCE_TO_EDGE'; L(tc.outputs['Object'], vo.inputs['Vector'])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = cells; bp.inputs['Distance'].default_value = .008
        L(rng(vo.outputs['Distance'], 0, 1, 0, .12), bp.inputs['Height'])
        if normal: L(normal, bp.inputs['Normal'])
        normal = bp.outputs['Normal']
    if normal: L(normal, b.inputs['Normal']); L(normal, b.inputs['Coat Normal'])
    if rvar: L(rng(noise(9.0, 6).outputs['Fac'], rough - rvar, rough + rvar), b.inputs['Roughness'])
    if var:
        mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; base = lin(col)
        mx.inputs['A'].default_value = (base[0] * (1 - var), base[1] * (1 - var * 1.8), base[2] * (1 - var), 1)
        mx.inputs['B'].default_value = (*[min(1, x * (1 + var * .7)) for x in base], 1)
        L(rng(noise(3.2, 5).outputs['Fac'], 0, 1, .38, .62), mx.inputs['Factor']); L(mx.outputs['Result'], b.inputs['Base Color'])
    m.diffuse_color = (*lin(col), 1); return m
M = dict(skin=mat('Skin_Rubber', '#E8428F', .40, coat=.12, bump=.10, scale=26, var=.14, sss=.30, rvar=.09, cells=.10, cell_scale=55),
         skin2=mat('Skin_Shade', '#B92970', .42, coat=.1, sss=.2, var=.10, rvar=.07),
         scar=mat('Skin_Scar', '#FF9CC6', .30, coat=.3, sss=.3),
         white=mat('Pants_Cloth', '#E6E1DC', .82, bump=.45, scale=140, var=.07, cells=.06, cell_scale=130),
         vest=mat('Vest_Leather', '#24103C', .40, coat=.12, bump=.18, scale=40, var=.25, rvar=.10, cells=.20, cell_scale=70),
         trim=mat('Vest_Trim', '#64269C', .46, bump=.3, scale=110, var=.12, rvar=.08),
         glove=mat('Glove_Leather', '#0E0C13', .34, coat=.18, rvar=.12, cells=.45, cell_scale=42, bump=.15, scale=25),
         boot=mat('Boot_Leather', '#160F24', .36, coat=.2, rvar=.12, cells=.4, cell_scale=38, bump=.15, scale=20),
         gold=mat('Gold', '#EDAE2C', .24, metal=1.0, bump=.10, scale=14, var=.10, rvar=.11),
         gold_dark=mat('Gold_Aged', '#A96F14', .34, metal=1.0, bump=.15, scale=30, var=.2, rvar=.12),
         gem=mat('Gem', '#FF2FA8', .06, coat=1.0, emit=2.2),
         mouth=mat('Mouth_Inside', '#2C0418', .6), tongue=mat('Tongue', '#AD1056', .32, coat=.5, sss=.2),
         tooth=mat('Teeth', '#FFF3E0', .22, coat=.5, sss=.15, var=.05), sclera=mat('Eye_White', '#FFE9C0', .18, coat=.8),
         iris_out=mat('Iris_Outer', '#E87400', .08, coat=1.0, emit=.35), iris=mat('Iris', '#FFD400', .08, coat=1.0, emit=.9),
         pupil=mat('Pupil', '#08010A', .06, coat=1.0), line=mat('Face_Line', '#420828', .45))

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

def loft_verts(rings, seg=40, n=3.2, caps=True, keep=None):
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
    return V, F
def loft(name, rings, m, coll, weights, seg=40, n=3.2, caps=True, keep=None, thick=0.0):
    V, F = loft_verts(rings, seg, n, caps, keep)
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

def fuse(name, pieces, m, coll, weights, voxel=.015, smooth_it=4):
    """melt separate muscle volumes into one continuous skin with even topology, then weight it"""
    bm = bmesh.new()
    for o in pieces: bm.from_mesh(o.data)
    me = bpy.data.meshes.new(name + '_src'); bm.to_mesh(me); bm.free()
    tmp = bpy.data.objects.new(name + '_src', me); C[coll].objects.link(tmp)
    for o in pieces: objs.remove(o); bpy.data.objects.remove(o)
    md = tmp.modifiers.new('Remesh', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = voxel; md.use_smooth_shade = True
    sm = tmp.modifiers.new('Smooth', 'SMOOTH'); sm.iterations = smooth_it; sm.factor = .6
    out = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    V = [v.co.copy() for v in out.vertices]; F = [tuple(p.vertices) for p in out.polygons]
    bpy.data.objects.remove(tmp); bpy.data.meshes.remove(out)
    return make(name, V, F, m, coll, weights)

def blob(name, centre, radii, rot=(0, 0, 0), n=2.3, seg=28):
    """ellipsoid-ish muscle volume (used as input to fuse)"""
    c = Vector(centre); R = Euler(rot, 'XYZ').to_matrix(); rings = []
    for i in range(15):
        a = -math.pi / 2 + math.pi * i / 14; k = max(.04, math.cos(a))
        rings.append((c + R @ Vector((0, 0, radii[2] * math.sin(a))), radii[0] * k, radii[1] * k))
    return loft(name, rings, M['skin'], 'Body', 'Root', seg=seg, n=n)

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

# ------------------------------------------------------------------ TORSO: one sculpted skin
TOR = [(1.02, .35, .265), (1.12, .39, .29), (1.24, .385, .30), (1.38, .40, .30), (1.55, .50, .32), (1.70, .62, .345), (1.83, .65, .32), (1.93, .52, .27), (2.00, .27, .22), (2.04, .20, .19)]
def torso_w(v):
    w = chain([(1.62, 'Chest', 'Torso', .11), (1.25, 'Torso', 'Hips', .10)])(v)
    k = smooth01((abs(v.x) - .34) / .30) * smooth01((v.z - 1.62) / .22) * .55
    if k > 0:
        w = {b: x * (1 - k) for b, x in w.items()}; w['Shoulder.L' if v.x > 0 else 'Shoulder.R'] = k
    return w
def dense(z0, z1, step=.035):
    n = max(2, int((z1 - z0) / step)); return [z0 + (z1 - z0) * i / n for i in range(n + 1)]
pieces = [loft('_trunk', [((0, 0, z), *interp(TOR, z)) for z in dense(1.02, 2.04)], M['skin'], 'Body', 'Root', seg=48, n=2.7)]
for sx, s in ((1, 'L'), (-1, 'R')):
    big = 1.0 if sx > 0 else 1.06                                          # the right side is a touch heavier
    pieces.append(blob(f'_pec{s}', (sx * .235, -.275, 1.715), (.265 * big, .13, .155), rot=(0, sx * .16, sx * .14), n=2.9))
    for k, (z, w, y) in enumerate(((1.495, .098, -.292), (1.375, .090, -.285), (1.262, .082, -.282))):
        pieces.append(blob(f'_ab{k}{s}', (sx * .096, y, z - .006 * sx), (w, .058, .056), n=3.0))
    for k in range(3):
        pieces.append(blob(f'_serr{k}{s}', (sx * (.34 - .012 * k), -.20, 1.53 - .085 * k), (.095, .075, .034), rot=(0, -sx * .55, sx * .6)))
    pieces.append(blob(f'_obl{s}', (sx * .30, -.10, 1.27), (.12, .17, .17), rot=(0, sx * .18, 0)))
    pieces.append(blob(f'_lat{s}', (sx * .40, .10, 1.64), (.20, .21, .30), rot=(0, sx * .42, 0)))
    pieces.append(blob(f'_trap{s}', (sx * .24, .04, 1.945), (.27, .19, .12 * big), rot=(0, sx * .44, 0)))
    pieces.append(blob(f'_back{s}', (sx * .19, .22, 1.73), (.20, .13, .23)))
    pieces.append(blob(f'_low{s}', (sx * .12, .22, 1.36), (.11, .09, .24)))
    pieces.append(blob(f'_clav{s}', (sx * .17, -.215, 1.905), (.19, .045, .036), rot=(0, sx * .14, -sx * .12)))
torso = fuse('Torso', pieces, M['skin'], 'Body', torso_w, voxel=.0145, smooth_it=3)
from mathutils.bvhtree import BVHTree
TBVH = BVHTree.FromPolygons([v.co.copy() for v in torso.data.vertices], [tuple(p.vertices) for p in torso.data.polygons])
def on_torso(x, z, off=.004, back=False):
    d = 1 if not back else -1
    hit = TBVH.ray_cast(Vector((x, -2 * d, z)), Vector((0, d, 0)))[0]
    return Vector((x, (hit.y if hit else -.36 * d) - off * d, z))
# old wound across the left pectoral, with cross stitches of scar tissue
for k in range(1):
    pts = [on_torso(.10 + .30 * i / 16, 1.80 - .19 * i / 16, .001) for i in range(17)]
    loft('Scar_Chest', [(p, .011 * math.sin(math.pi * (.08 + .84 * i / 16)), .006) for i, p in enumerate(pts)], M['scar'], 'Body', torso_w, seg=8, n=2.0)
    for i in (4, 8, 12):
        c = pts[i]; loft(f'Scar_Stitch_{i}', [(on_torso(c.x + dx * .022, c.z + dx * .034, .004), .006, .004) for dx in (-1, -.5, 0, .5, 1)], M['scar'], 'Body', torso_w, seg=8, n=2.0)
box('Navel', (.032, .02, .038), tuple(on_torso(0, 1.20, -.004)), M['skin2'], 'Body', 'Torso', bevel=.012)

# vest: follows the sculpted body, open at the front, sleeveless, piped in gold
def surf_r(a, z, extra):
    d = Vector((math.cos(a), math.sin(a), 0)); c = Vector((0, 0, z))
    hit = TBVH.ray_cast(c + d * 1.6, -d)[0]
    r = (hit - c).length if hit else .3
    return c + d * (r + extra)
def half_open(z): return .40 + .30 * smooth01((z - 1.34) / .6)
SEG = 96
vz = dense(1.335, 1.985, .026)
rad = [[max(.2, (surf_r(2 * math.pi * k / SEG, z, 0) - Vector((0, 0, z))).length) for k in range(SEG)] for z in vz]
for _ in range(6):                                                    # leather does not cling into every groove
    rad = [[max(rad[i][k], (rad[i][k - 1] + rad[i][(k + 1) % SEG] + rad[max(0, i - 1)][k] + rad[min(len(vz) - 1, i + 1)][k]) / 4) for k in range(SEG)] for i in range(len(vz))]
def opening(a, i):
    z = vz[i]
    d = abs(((a - 1.5 * math.pi) + math.pi) % (2 * math.pi) - math.pi)
    side = min(abs(a), abs(a - 2 * math.pi), abs(a - math.pi))
    return d > half_open(z) and not (1.60 < z < 1.91 and side < .46)
def vpt(a, i, extra):
    k = (a / (2 * math.pi) * SEG) % SEG; k0 = int(k); u = k - k0; r = rad[i][k0] * (1 - u) + rad[i][(k0 + 1) % SEG] * u
    return Vector((math.cos(a) * (r + extra), math.sin(a) * (r + extra), vz[i]))
V = [vpt(2 * math.pi * k / SEG, i, .034) for i in range(len(vz)) for k in range(SEG)]
F = [(i * SEG + k, i * SEG + (k + 1) % SEG, (i + 1) * SEG + (k + 1) % SEG, (i + 1) * SEG + k) for i in range(len(vz) - 1) for k in range(SEG) if opening(2 * math.pi * (k + .5) / SEG, i)]
vest = make('Vest', V, F, M['vest'], 'Outfit', torso_w)
md = vest.modifiers.new('Thickness', 'SOLIDIFY'); md.thickness = .03; md.offset = 0
def sphere(name, c, r, m, coll, bone):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r); bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(c))
    bm.verts.ensure_lookup_table(); V = [v.co.copy() for v in bm.verts]; F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    return make(name, V, F, m, coll, bone)
for sx, s in ((1, 'L'), (-1, 'R')):
    edge = [vpt(1.5 * math.pi + sx * half_open(z), i, .052) for i, z in enumerate(vz)]
    loft(f'Vest_Trim_{s}', [(p, .021, .021) for p in edge], M['gold'], 'Outfit', torso_w, seg=10, n=2.0)
    loft(f'Vest_Lapel_{s}', [(vpt(1.5 * math.pi + sx * (half_open(z) + .13 * w), i, .056), .050 * w + .006, .012) for i, z in enumerate(vz) if z > 1.50 for w in [smooth01((z - 1.50) / .30)]], M['trim'], 'Outfit', torso_w, seg=12, n=3.0)
    for i in (3, 8, 13):
        sphere(f'Vest_Rivet{i}_{s}', vpt(1.5 * math.pi + sx * (half_open(vz[i]) + .15), i, .056), .021, M['gold_dark'], 'Outfit', 'Torso')
    loft(f'Vest_Collar_{s}', [((sx * .19, -.22, 1.95), .055, .022), ((sx * .36, -.13, 2.075), .10, .028), ((sx * .37, .10, 2.11), .095, .026), ((sx * .17, .26, 2.08), .065, .022)], M['trim'], 'Outfit', 'Chest', seg=16, n=2.8)
    loft(f'Vest_Collar_Edge_{s}', [((sx * x, y, z), .016, .016) for x, y, z in ((.19, -.235, 1.985), (.40, -.14, 2.17), (.41, .11, 2.20), (.17, .27, 2.14))], M['gold'], 'Outfit', 'Chest', seg=8, n=2.0)
    for k, (dx, dz, w) in enumerate(((0.0, 0.0, .34), (.11, -.035, .24))):
        box(f'Pauldron{k}_{s}', (w, .46 - .08 * k, .085), (sx * (.54 + dx), .01, 2.015 + dz), M['vest'], 'Outfit', f'Shoulder.{s}', rot=(0, sx * (.34 + .16 * k), 0), bevel=.038)
        box(f'Pauldron_Edge{k}_{s}', (.055, .48 - .08 * k, .10), (sx * (.54 + dx + w / 2 - .01), .01, 2.015 + dz - .06 - .02 * k), M['gold'], 'Outfit', f'Shoulder.{s}', rot=(0, sx * (.34 + .16 * k), 0), bevel=.024)
    for y in (-.15, .0, .15):
        sphere(f'Pauldron_Stud{int(y * 100)}_{s}', (sx * .52, y, 2.068), .024, M['gold'], 'Outfit', f'Shoulder.{s}')
loft('Vest_Hem', [(vpt(a, 0, .045), .018, .018) for a in [1.5 * math.pi + half_open(1.335) + (2 * math.pi - 2 * half_open(1.335)) * i / 90 for i in range(91)]], M['gold'], 'Outfit', torso_w, seg=8, n=2.0)
hexpts = lambda r, cx, cz: [(cx + r * math.cos(math.pi / 3 * i), cz + r * math.sin(math.pi / 3 * i)) for i in range(6)]
by = max(vpt(math.pi / 2, i, 0).y for i in range(8, 20)) + .045
prism('Vest_Back_Crest', hexpts(.185, 0, 1.69), by - .01, by + .022, M['gold'], 'Outfit', 'Chest')
prism('Vest_Back_Plate', hexpts(.128, 0, 1.69), by + .012, by + .036, M['vest'], 'Outfit', 'Chest')
prism('Vest_Back_Gem', hexpts(.075, 0, 1.69), by + .03, by + .056, M['gem'], 'Outfit', 'Chest')

# belt, buckle and hip sash
loft('Belt', [((0, 0, z), .455 + e, .375 + e) for z, e in ((1.05, -.01), (1.07, .012), (1.17, .012), (1.19, -.01))], M['gold'], 'Outfit', 'Hips', seg=64, n=3.0)
loft('Belt_Inlay', [((0, 0, z), .475, .395) for z in (1.10, 1.14)], M['vest'], 'Outfit', 'Hips', seg=64, n=3.0)
prism('Buckle', hexpts(.155, 0, 1.12), -.45, -.385, M['gold'], 'Outfit', 'Hips', .014)
prism('Buckle_Plate', hexpts(.108, 0, 1.12), -.467, -.445, M['vest'], 'Outfit', 'Hips')
prism('Buckle_Gem', hexpts(.066, 0, 1.12), -.488, -.462, M['gem'], 'Outfit', 'Hips', .016)
for i in range(20):
    a = 2 * math.pi * (i + .5) / 20; u, v = superpt(a, .486, .406, 3.0)
    if v < 0 and abs(u) < .20: continue
    sphere(f'Belt_Stud_{i}', (u, v, 1.12), .024, M['gold'], 'Outfit', 'Hips')
for sx, s in ((1, 'L'), (-1, 'R')):
    box(f'Belt_Plate_{s}', (.14, .06, .19), (sx * .27, -.385, 1.115), M['gold_dark'], 'Outfit', 'Hips', rot=(0, 0, sx * .2), bevel=.022)
    prism(f'Belt_Gem_{s}', hexpts(.035, sx * .27, 1.115), -.432, -.40, M['gem'], 'Outfit', 'Hips')
    box(f'Buckle_Wing_{s}', (.12, .035, .045), (sx * .175, -.44, 1.12), M['gold'], 'Outfit', 'Hips', bevel=.016)
    box(f'Belt_Tasset_{s}', (.20, .05, .26), (sx * .36, -.30, .95), M['vest'], 'Outfit', 'Hips', rot=(-.12, -sx * .16, sx * .62), bevel=.022, taper=1.12)
    box(f'Belt_Tasset_Edge_{s}', (.21, .058, .045), (sx * .378, -.313, .825), M['gold'], 'Outfit', 'Hips', rot=(-.12, -sx * .16, sx * .62), bevel=.016)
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
        rx, ry = interp(TAB, z); rings.append(((cx + sx * .06 * math.sin(math.pi * (z - .36) / .72), 0, z), rx, ry))
    V, F = loft_verts(rings, seg=96, n=2.5)
    for i, v in enumerate(V):                                          # gathered folds at ankle, knee creases, diagonal pulls
        c = rings[min(len(rings) - 1, i // 96)][0]; d = Vector((v.x - c[0], v.y, 0)); a = math.atan2(d.y, d.x)
        g = lambda z0, w: math.exp(-((v.z - z0) / w) ** 2)
        f = (.085 * g(.47, .09) * math.sin(a * 11 + v.z * 30) ** 3 + .060 * g(.72, .10) * math.sin(v.z * 58 + 2.2 * math.sin(a * 2 + sx))
             + .045 * g(.95, .14) * math.sin(a * 5 + v.z * 19 * sx) ** 3 + .018 * noise.noise(Vector((v.x * 9, v.y * 9, v.z * 9))))
        d *= 1 + f; V[i] = Vector((c[0] + d.x, d.y, v.z))
    make(f'Trouser_{s}', V, F, M['white'], 'Outfit', leg_w)
    loft(f'Waist_Fold_{s}', [((sx * (.06 + .09 * i), -.355 - .012 * math.sin(i), 1.04 - .075 * i), .026, .018) for i in range(4)], M['white'], 'Outfit', 'Hips', seg=12, n=2.0)
    box(f'Greave_{s}', (.21, .09, .24), (cx, -.205, .275), M['gold'], 'Outfit', f'Shin.{s}', rot=(.05, 0, 0), bevel=.035, taper=1.18)
    box(f'Greave_Inlay_{s}', (.11, .04, .17), (cx, -.252, .27), M['vest'], 'Outfit', f'Shin.{s}', rot=(.05, 0, 0), bevel=.016, taper=1.2)
    for k in (-1, 1): sphere(f'Greave_Rivet{k + 1}_{s}', (cx + k * .08, -.25, .365), .017, M['gold_dark'], 'Outfit', f'Shin.{s}')
    loft(f'Ankle_Wrap_{s}', [((cx, 0, z), .19 + e, .20 + e) for z, e in ((.33, 0), (.35, .02), (.41, .02), (.43, 0))], M['trim'], 'Outfit', f'Shin.{s}', seg=36)
    loft(f'Boot_Shaft_{s}', [((cx, 0, z), rx, ry) for z, rx, ry in ((.13, .185, .20), (.22, .19, .21), (.34, .175, .185))], M['boot'], 'Outfit', f'Foot.{s}', seg=36, n=3.4)
    box(f'Boot_Foot_{s}', (.40, .66, .18), (cx, -.13, .135), M['boot'], 'Outfit', f'Foot.{s}', bevel=.08, seg=4)
    box(f'Boot_Sole_{s}', (.43, .70, .055), (cx, -.13, .03), M['gold'], 'Outfit', f'Foot.{s}', bevel=.02)
    box(f'Boot_Toe_{s}', (.41, .17, .15), (cx, -.40, .14), M['gold'], 'Outfit', f'Foot.{s}', bevel=.065, seg=4)
    box(f'Boot_Strap_{s}', (.42, .10, .05), (cx, -.21, .225), M['gold'], 'Outfit', f'Foot.{s}', rot=(.06, 0, 0), bevel=.018)
    prism(f'Boot_Badge_{s}', hexpts(.052, cx, .285), -.225, -.19, M['gem'], 'Outfit', f'Foot.{s}')

# ------------------------------------------------------------------ ARMS: one continuous elastic tube per arm; gloves with jointed fingers
FINGERS = (('Index', -.112), ('Middle', 0.0), ('Ring', .112))
for sx, s in ((1, 'L'), (-1, 'R')):
    cx = sx * SH_X
    arm_w = chain([(EL_Z, f'UpperArm.{s}', f'LowerArm.{s}', .075)])
    TAB = [(.99, .12, .125), (1.10, .15, .155), (1.24, .185, .19), (1.33, .16, .165), (1.40, .135, .14), (1.48, .165, .17), (1.62, .20, .205), (1.74, .19, .20), (1.86, .21, .22), (1.95, .15, .17), (1.99, .07, .08)]
    off = lambda z: cx - sx * .17 * smooth01((z - 1.6) / .4)
    big = 1.0 if sx > 0 else 1.07
    pieces = [loft(f'_arm{s}', [((off(z), 0, z), *interp(TAB, z)) for z in dense(.99, 1.99, .028)], M['skin'], 'Body', 'Root', seg=36, n=2.5),
              blob(f'_delt{s}', (off(1.83) + sx * .055, 0, 1.835), (.235 * big, .25, .20), rot=(0, sx * .30, 0)),
              blob(f'_bic{s}', (off(1.62) - sx * .01, -.095, 1.605), (.145 * big, .155, .185), n=2.1),
              blob(f'_tri{s}', (off(1.62) + sx * .075, .085, 1.63), (.135, .145, .21), rot=(.1, sx * .2, 0)),
              blob(f'_brach{s}', (off(1.25) + sx * .08, -.055, 1.27), (.125 * big, .14, .17), rot=(0, sx * .12, 0)),
              blob(f'_flex{s}', (off(1.22) - sx * .065, .03, 1.23), (.115, .15, .16)),
              blob(f'_elbow{s}', (cx, .085, 1.40), (.085, .085, .085))]
    def arm_w(v, s=s):
        w = chain([(EL_Z, f'UpperArm.{s}', f'LowerArm.{s}', .085)])(v)
        k = smooth01((v.z - 1.80) / .17) * .65
        if k > 0: w = {b: x * (1 - k) for b, x in w.items()}; w[f'Shoulder.{s}'] = k
        return w
    fuse(f'Arm_{s}', pieces, M['skin'], 'Body', arm_w, voxel=.0135, smooth_it=3)
    loft(f'Armlet_{s}', [((off(1.52), 0, z), r, r * 1.04) for z, r in ((1.475, .178), (1.49, .20), (1.53, .205), (1.545, .183))], M['gold'], 'Outfit', f'UpperArm.{s}', seg=40, n=2.3)
    sphere(f'Armlet_Gem_{s}', (off(1.52) + sx * .205, -.02, 1.51), .032, M['gem'], 'Outfit', f'UpperArm.{s}')
    loft(f'Glove_Cuff_{s}', [((cx, 0, z), r, r) for z, r in ((.97, .15), (1.0, .175), (1.09, .195), (1.17, .222), (1.19, .20))], M['glove'], 'Outfit', f'Hand.{s}', seg=36, n=3.0)
    loft(f'Glove_Ring_{s}', [((cx, 0, z), r, r) for z, r in ((1.165, .222), (1.18, .24), (1.20, .222))], M['gold'], 'Outfit', f'Hand.{s}', seg=36, n=3.0)
    box(f'Glove_Palm_{s}', (.29, .345, .245), (cx, 0, .872), M['glove'], 'Outfit', f'Hand.{s}', bevel=.085, seg=4)
    box(f'Glove_Plate_{s}', (.05, .23, .15), (cx + sx * .15, 0, .885), M['gold'], 'Outfit', f'Hand.{s}', bevel=.022)
    prism(f'Glove_Gem_{s}', hexpts(.04, cx, .89), -.19, -.17, M['gem'], 'Outfit', f'Hand.{s}')
    loft(f'Glove_Strap_{s}', [((cx, 0, z), .178, .19) for z in (.955, .99)], M['gold_dark'], 'Outfit', f'Hand.{s}', seg=36, n=3.6)
    for fname, fy in FINGERS:
        box(f'{fname}1_{s}', (.135, .098, .112), (cx, fy, .712), M['glove'], 'Outfit', f'{fname}1.{s}', bevel=.038)
        box(f'{fname}2_{s}', (.122, .090, .092), (cx, fy, .622), M['glove'], 'Outfit', f'{fname}2.{s}', bevel=.034)
        box(f'{fname}3_{s}', (.108, .082, .082), (cx, fy, .545), M['glove'], 'Outfit', f'{fname}3.{s}', bevel=.034, taper=1.25)
        sphere(f'{fname}_Knuckle_{s}', (cx + sx * .055, fy, .755), .042, M['gold'], 'Outfit', f'{fname}1.{s}')
        sphere(f'{fname}_Joint_{s}', (cx, fy, .665), .048, M['glove'], 'Outfit', f'{fname}1.{s}')
    box(f'Thumb1_{s}', (.11, .11, .135), (cx - sx * .10, -.185, .86), M['glove'], 'Outfit', f'Thumb1.{s}', rot=(.35, 0, 0), bevel=.042)
    box(f'Thumb2_{s}', (.095, .095, .11), (cx - sx * .10, -.215, .755), M['glove'], 'Outfit', f'Thumb2.{s}', rot=(.20, 0, 0), bevel=.04)
    sphere(f'Thumb_Joint_{s}', (cx - sx * .10, -.20, .80), .05, M['glove'], 'Outfit', f'Thumb1.{s}')

# ------------------------------------------------------------------ HEAD: sculpted block with brow ridge, cheekbones and heavy jaw
def head_r(z):
    u = (z - (HZ0 + HZ1) / 2) / ((HZ1 - HZ0) / 2); u = max(-1, min(1, u))
    s = max(0.0, 1 - abs(u) ** 3.6) ** (1 / 3.0); jaw = 1 + .085 * math.exp(-((z - 2.14) / .11) ** 2) + .03 * math.exp(-((z - 2.56) / .12) ** 2)
    return HW * s * jaw + .004, HD * s * jaw + .004
def sculpt(x, z):
    g = lambda d, w: math.exp(-(d / w) ** 2)
    ax = abs(x)
    return (.052 * g(z - 2.592, .045) * g(ax - .17, .14) - .022 * g(z - 2.47, .05) * g(ax - .165, .08)        # brow ridge, eye sockets
            + .034 * g(z - 2.355, .06) * g(ax - .33, .085) - .016 * g(z - 2.25, .07) * g(ax - .37, .07)         # cheekbones over hollow cheeks
            + .052 * g(z - 2.045, .055) * g(x, .17) + .034 * g(z - 2.375, .05) * g(x, .055)                     # chin, nose
            + .012 * g(z - 2.70, .05) * g(x, .20) - .012 * g(z - 2.665, .022) * g(ax, .03))                     # forehead furrow
def front(x, z, off=0.0):
    """point on the face surface"""
    rx, ry = head_r(z); k = min(.995, abs(x) / rx)
    return Vector((x, -ry * (1 - k ** HN) ** (1 / HN) - sculpt(x, z) - off, z))
def jawdrop(v, amount):
    """the lower face follows the open mouth"""
    k = smooth01((2.17 - v.z) / .14) * smooth01((.06 - v.y) / .26)
    return Vector((v.x, v.y, v.z - amount * k))
V, F = loft_verts([((0, 0, z), *head_r(z)) for z in [HZ0 + (HZ1 - HZ0) * (.5 - .5 * math.cos(math.pi * i / 90)) for i in range(91)]], seg=144, n=HN)
for i, v in enumerate(V):
    ry = head_r(v.z)[1]; k = smooth01((-v.y / max(ry, .05) - .35) / .5); V[i] = Vector((v.x, v.y - sculpt(v.x, v.z) * k, v.z))
head = make('Head', V, F, M['skin'], 'Body', 'Head')
head.shape_key_add(name='Basis', from_mix=False)
for kname, amt in (('Yell', .085), ('Rage', .035)):
    sk = head.shape_key_add(name=kname, from_mix=False)
    for i, v in enumerate(V): sk.data[i].co = jawdrop(v, amt)
loft('Neck', [((0, 0, z), r, r * .94) for z, r in ((1.93, .25), (1.99, .205), (2.06, .21))], M['skin'], 'Body', chain([(2.0, 'Head', 'Chest', .05)]), seg=32)
for sx in (-1, 1):
    loft(f'Neck_Tendon_{"L" if sx > 0 else "R"}', [((sx * x, y, z), r, r) for x, y, z, r in ((.19, -.05, 2.05, .045), (.12, -.17, 1.98, .040), (.06, -.215, 1.91, .03))], M['skin'], 'Body', chain([(2.0, 'Head', 'Chest', .05)]), seg=12, n=2.0)

def shaped(name, base, variants, m, coll, bone):
    V, F = base
    o = make(name, V, F, m, coll, bone)
    o.shape_key_add(name='Basis', from_mix=False)
    for k, (V2, _) in variants.items():
        sk = o.shape_key_add(name=k, from_mix=False)
        for i, v in enumerate(V2): sk.data[i].co = v
    return o
def strip(name, x0, x1, top, bot, m, bone, off=.006, nx=36, nz=5, coll='Face', shapes=None):
    """patch glued to the face between two curves z=top(x), z=bot(x). shapes: {name: (top, bot, x0, x1)} become shape keys"""
    def verts(a, b, tf, bf):
        V = []
        for i in range(nx + 1):
            x = a + (b - a) * i / nx; zt, zb = tf(x), bf(x)
            for j in range(nz + 1): V.append(front(x, zb + (zt - zb) * j / nz, off))
        return V
    F = [(i * (nz + 1) + j, (i + 1) * (nz + 1) + j, (i + 1) * (nz + 1) + j + 1, i * (nz + 1) + j + 1) for i in range(nx) for j in range(nz)]
    return shaped(name, (verts(x0, x1, top, bot), F), {k: (verts(a, b, tf, bf), F) for k, (tf, bf, a, b) in (shapes or {}).items()}, m, coll, bone)

# mouth: wide crooked grin; shape keys Yell (roar), Closed (smirk) and Rage (bared snarl)
MW = .325
def m_top(x, lift=2.248, curve=.082, skew=.022): u = x / MW; return lift + curve * u * u + skew * u
def m_bot(x, low=2.095, skew=.022): u = max(-1, min(1, x / MW)); return m_top(x) - (m_top(x) - low - skew * u) * max(0, 1 - u * u) ** .65 - .006
YW = .235
y_top = lambda x: 2.285 + .012 * (x / YW) ** 2 - .014 * math.exp(-(x / .05) ** 2)
y_bot = lambda x: y_top(x) - .245 * max(0, 1 - (x / YW) ** 2) ** .45 - .006
RW = .31
r_top = lambda x: 2.285 - .075 * (x / RW) ** 2 + .018 * (x / RW) - .016 * math.exp(-(x / .06) ** 2)
r_bot = lambda x: r_top(x) - .135 * max(0, 1 - abs(x / RW) ** 4) ** .5 - .006
c_top = lambda x: m_top(x, 2.185, .105, .032) + .004
c_bot = lambda x: m_top(x, 2.185, .105, .032) - .006
STATES = dict(Basis=(m_top, m_bot, MW), Yell=(y_top, y_bot, YW), Closed=(c_top, c_bot, MW), Rage=(r_top, r_bot, RW))
SH = lambda fn: {k: fn(*STATES[k]) for k in ('Yell', 'Closed', 'Rage')}
strip('Mouth', -MW, MW, m_top, m_bot, M['mouth'], 'Head', .004, nz=8, shapes=SH(lambda tf, bf, w: (tf, bf, -w, w)))
def tongue_curves(tf, bf, w):
    a = w * .55
    return (lambda x: bf(x) + (tf(x) - bf(x)) * .42 * max(0, 1 - (x / a) ** 2) ** .5, lambda x: bf(x), -a, a)
t0 = tongue_curves(m_top, m_bot, MW)
strip('Tongue', t0[2], t0[3], t0[0], t0[1], M['tongue'], 'Head', .009, shapes=SH(tongue_curves))
def teeth(name, tf, bf, w, upper):
    """individual pointed teeth: 11 above, 10 below, with long canines"""
    n = 11 if upper else 10; V, F = [], []; span = w * 1.80
    for k in range(n):
        x = -span / 2 + span * (k + .5) / n; hw = span / n * .52
        fang = 1.75 if (upper and k in (2, 8)) else (1.5 if (not upper and k in (1, 8)) else 1.0)
        if upper and k == 8: fang = 2.1                                   # one oversized, crooked canine
        gap = max(0.0, tf(x) - bf(x)); h = min(gap * .56, (.046 if upper else .036) * fang)
        if upper: za, zb, tip = tf(x - hw), tf(x + hw), tf(x) - h
        else: za, zb, tip = bf(x - hw), bf(x + hw), bf(x) + h
        base = len(V)
        V += [front(x - hw, za, .022), front(x + hw, zb, .022), front(x + hw, zb, .004), front(x - hw, za, .004), front(x + (.006 if fang > 2 else 0), tip, .026)]
        F += [(base, base + 1, base + 4), (base + 1, base + 2, base + 4), (base + 2, base + 3, base + 4), (base + 3, base, base + 4), (base + 3, base + 2, base + 1, base)]
    return V, F
for nm, up in (('Teeth_Upper', True), ('Teeth_Lower', False)):
    o = shaped(nm, teeth(nm, m_top, m_bot, MW, up), {k: teeth(nm, *STATES[k], up) for k in ('Yell', 'Closed', 'Rage')}, M['tooth'], 'Face', 'Head')
    for p in o.data.polygons: p.use_smooth = False
def lip(tf, bf, w, up):
    rings = []
    for i in range(49):
        u = -1 + 2 * i / 48; x = u * w * 1.015
        z = tf(max(-w, min(w, x))) + .008 if up else bf(max(-w, min(w, x))) - .008
        r = .0085 + .0125 * max(0, 1 - u * u) ** .5
        rings.append((front(x, z, .010), r, r * .8))
    return loft_verts(rings, seg=12, n=2.0)
for nm, up in (('Lip_Upper', True), ('Lip_Lower', False)):
    shaped(nm, lip(m_top, m_bot, MW, up), {k: lip(*STATES[k], up) for k in ('Yell', 'Closed', 'Rage')}, M['skin2'], 'Face', 'Head')
for sx, s in ((1, 'L'), (-1, 'R')):
    loft(f'Dimple_{s}', [(front(sx * x, z, .006), r, r) for x, z, r in ((.335, m_top(sx * MW) + .045, .004), (.352, m_top(sx * MW) + .008, .012), (.345, m_top(sx * MW) - .035, .004))], M['line'], 'Face', 'Head', seg=10, n=2.0)
    strip(f'Nostril_{s}', *sorted((sx * .022, sx * .068)), lambda x, sx=sx: 2.348 + .017 * max(0, 1 - ((x - sx * .045) / .023) ** 2) ** .5 + .12 * sx * (x - sx * .045), lambda x, sx=sx: 2.348 - .012 * max(0, 1 - ((x - sx * .045) / .023) ** 2) ** .5 + .12 * sx * (x - sx * .045), M['line'], 'Head', .007, nx=12, nz=3)
    # eyes: narrow, slanted, ringed; yellow iris with black pupil
    ex, ez = sx * .168, 2.47
    ell = lambda x, sg, rx, rz, x0, z0, tilt: z0 + tilt * (x - x0) + sg * rz * max(0, 1 - ((x - x0) / rx) ** 2) ** .5
    def eye(name, rx, rz, x0, z0, m, off, bone='Head', tilt=.24 * sx):
        strip(name, x0 - rx, x0 + rx, lambda x: ell(x, 1, rx, rz, x0, z0, tilt), lambda x: ell(x, -1, rx, rz, x0, z0, tilt), m, bone, off, nx=28, nz=8)
    eye(f'EyeRim_{s}', .120, .078, ex, ez, M['line'], .005)
    eye(f'EyeWhite_{s}', .100, .060, ex, ez, M['sclera'], .010)
    eye(f'IrisOuter_{s}', .051, .056, ex - sx * .018, ez - .003, M['iris_out'], .015, f'Eye.{s}', 0)
    eye(f'Iris_{s}', .038, .043, ex - sx * .018, ez - .003, M['iris'], .019, f'Eye.{s}', 0)
    eye(f'Pupil_{s}', .018, .030, ex - sx * .020, ez - .003, M['pupil'], .023, f'Eye.{s}', 0)
    eye(f'Glint_{s}', .011, .011, ex - sx * .040, ez + .018, M['tooth'], .028, f'Eye.{s}', 0)
    lid_z = lambda x: ez + .24 * sx * (x - ex) + .070 * max(0, 1 - ((x - ex) / .135) ** 2) ** .5
    loft(f'Lid_{s}', [(front(ex - .125 + .25 * i / 24, lid_z(ex - .125 + .25 * i / 24) + .016, .016), .010 + .020 * math.sin(math.pi * i / 24), .010 + .016 * math.sin(math.pi * i / 24)) for i in range(25)], M['skin'], 'Face', f'Lid.{s}', seg=14, n=2.0)
    loft(f'LidLine_{s}', [(front(ex - .12 + .24 * i / 24, lid_z(ex - .12 + .24 * i / 24) - .006, .030), .004 + .008 * math.sin(math.pi * i / 24), .006) for i in range(25)], M['line'], 'Face', f'Lid.{s}', seg=8, n=2.0)
    loft(f'UnderEye_{s}', [(front(ex - .09 + .18 * i / 14, ez - .098 + .2 * sx * (.18 * i / 14 - .09), .002), .012 * math.sin(math.pi * (.05 + .9 * i / 14)), .006) for i in range(15)], M['skin2'], 'Face', 'Head', seg=8, n=2.0)
    # brows: angular bony bars with a darker top edge
    BR = ((.038, 2.536, .030), (.085, 2.575, .056), (.17, 2.625, .058), (.245, 2.668, .050), (.325, 2.668, .014))
    loft(f'Brow_{s}', [(front(sx * x, z, .022), r, r * .82) for x, z, r in BR], M['skin2'], 'Face', f'Brow.{s}', seg=18, n=3.2)
    loft(f'Brow_Crest_{s}', [(front(sx * x, z + r * .62, .030), r * .42, r * .5) for x, z, r in BR], M['line'], 'Face', f'Brow.{s}', seg=10, n=2.4)
# battle scar through the right cheek
loft('Scar_Cheek', [(front(x, z, .004), r, r * .6) for x, z, r in ((-.385, 2.43, .003), (-.35, 2.385, .012), (-.31, 2.32, .012), (-.285, 2.27, .003))], M['scar'], 'Face', 'Head', seg=8, n=2.0)
for k, (x, z) in enumerate(((-.352, 2.388), (-.315, 2.325))):
    loft(f'Scar_Cross_{k}', [(front(x + d * .028, z + d * .014, .008), .005, .004) for d in (-1, 0, 1)], M['scar'], 'Face', 'Head', seg=8, n=2.0)
for sx, s in ((1, 'L'), (-1, 'R')):
    # side fins (the small lateral appendages): swept-back blades with a gold ring
    fin = [((sx * .43, .04, 2.44), .075, .13), ((sx * .55, .09, 2.49), .062, .115), ((sx * .66, .18, 2.57), .040, .085), ((sx * .72, .29, 2.68), .020, .048), ((sx * .735, .37, 2.79), .005, .008)]
    loft(f'Fin_{s}', fin, M['skin'], 'Body', f'Fin.{s}', seg=28, n=2.2)
    if sx < 0: loft('Fin_Ring2_R', [((-x, y, z), r, rr) for x, y, z, r, rr in ((.628, .149, 2.548, .048, .092), (.648, .167, 2.562, .056, .098), (.668, .19, 2.582, .044, .086))], M['gold_dark'], 'Outfit', 'Fin.R', seg=28, n=2.2)
    loft(f'Fin_Ring_{s}', [((sx * x, y, z), r, rr) for x, y, z, r, rr in ((.535, .083, 2.482, .070, .124), (.56, .097, 2.497, .074, .128), (.585, .115, 2.515, .064, .115))], M['gold'], 'Outfit', f'Fin.{s}', seg=28, n=2.2)

# head crest: a long whip from the crown that falls down the back, ending in a two-pronged tail with a gem
def bez(p, t):
    q = [Vector(x) for x in p]
    while len(q) > 1: q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
    return q[0]
CREST = [(0, -.04, 2.74), (0, -.16, 3.45), (0, .45, 3.62), (0, .96, 3.18), (0, .80, 2.55), (0, 1.02, 2.12)]
NC = 9
CPTS = [bez(CREST, i / NC) for i in range(NC + 1)]
def seg_weights(v):
    best = min(range(NC), key=lambda i: ((CPTS[i] + CPTS[i + 1]) / 2 - v).length)
    a, b = CPTS[best], CPTS[best + 1]; u = max(0, min(1, (v - a).dot(b - a) / (b - a).length_squared))
    w = {f'Crest{best + 1}': 1.0}
    if u > .5 and best < NC - 1: k = (u - .5) * .9; w = {f'Crest{best + 1}': 1 - k, f'Crest{best + 2}': k}
    if u < .5: k = (.5 - u) * .9; prev = f'Crest{best}' if best else 'Head'; w = {f'Crest{best + 1}': 1 - k, prev: k}
    return w
def crad(t):
    base = .19 * (1 - t) ** .85 + .058
    return base * (1 - .11 * max(0, math.cos(t * NC * 2 * math.pi)) ** 8 * smooth01(t * 4))     # soft segment grooves
loft('Crest', [(bez(CREST, i / 150), crad(i / 150), crad(i / 150) * .94) for i in range(151)], M['skin'], 'Body', seg_weights, seg=36, n=2.4)
loft('Crest_Ridge', [(bez(CREST, t) + (bez(CREST, t) - Vector((0, .42, 2.85))).normalized() * (crad(t) * .80), .028 * (1 - t) + .006, .05 * (1 - t) + .014) for t in [.34 + .58 * i / 90 for i in range(91)]], M['skin2'], 'Body', seg_weights, seg=12, n=2.0)
loft('Crest_Base', [((0, -.04 - .006 * k, 2.755 + .03 * k), r, r) for k, r in enumerate((.245, .258, .207))], M['gold'], 'Outfit', 'Head', seg=40, n=2.4)
loft('Crest_Base_Lip', [((0, -.04, z), r, r) for z, r in ((2.735, .25), (2.75, .275), (2.775, .25))], M['gold_dark'], 'Outfit', 'Head', seg=40, n=2.4)
for k in range(8):
    a = 2 * math.pi * k / 8; sphere(f'Crest_Stud{k}', (math.cos(a) * .252, -.046 + math.sin(a) * .252, 2.79), .022, M['gem'] if k == 6 else M['gold_dark'], 'Outfit', 'Head')
def ring_at(name, t, e, wdt, m):
    loft(name, [(bez(CREST, t + d), crad(t) + g, (crad(t) + g) * .95) for d, g in ((-wdt, .002), (-wdt * .6, e), (wdt * .6, e), (wdt, .002))], m, 'Outfit', seg_weights, seg=36, n=2.4)
ring_at('Crest_Ring_A', .39, .030, .024, M['gold']); ring_at('Crest_Ring_B', .66, .026, .019, M['gold']); ring_at('Crest_Ring_C', .72, .018, .008, M['gold_dark']); ring_at('Crest_Ring_D', .94, .022, .016, M['gold'])
tip = bez(CREST, 1.0); tdir = (tip - bez(CREST, .97)).normalized()
for sx in (1, -1):
    loft(f'Crest_Prong_{"L" if sx > 0 else "R"}', [(tip + tdir * d + Vector((sx * o, 0, 0)), r, r * .5) for d, o, r in ((-.02, .0, .06), (.08, .075, .072), (.16, .135, .056), (.24, .165, .034), (.36, .150 if sx > 0 else .185, .003))], M['skin'], 'Body', f'Crest{NC}', seg=20, n=1.7)
    loft(f'Crest_Barb_{"L" if sx > 0 else "R"}', [(tip + tdir * d + Vector((sx * o, 0, 0)), r, r * .5) for d, o, r in ((.12, .12, .032), (.10, .215, .018), (.05, .28, .002))], M['skin2'], 'Body', f'Crest{NC}', seg=12, n=1.8)
loft('Crest_Spine', [(tip + tdir * d, r, r) for d, r in ((0, .045), (.16, .035), (.40, .003))], M['gold'], 'Outfit', f'Crest{NC}', seg=14, n=2.0)
def octa(name, c, r, h, m, bone):
    c = Vector(c); V = [c + Vector(v) for v in ((r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0), (0, 0, h), (0, 0, -h))]
    F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    return make(name, V, F, m, 'Outfit', bone, smooth=False)
octa('Crest_Gem', tip + tdir * .10, .075, .12, M['gem'], f'Crest{NC}')

# ------------------------------------------------------------------ ARMATURE
arm = bpy.data.armatures.new('PinkRig'); rig = bpy.data.objects.new('FighterRig', arm); C['Rig'].objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
def B(name, h, t, parent=None):
    eb = arm.edit_bones.new(name); eb.head, eb.tail = Vector(h), Vector(t); eb.roll = 0
    if parent: eb.parent = arm.edit_bones[parent]
    return eb
B('Root', (0, 0, 0), (0, 0, .3)); B('Hips', (0, 0, 1.08), (0, 0, 1.25), 'Root'); B('Torso', (0, 0, 1.25), (0, 0, 1.62), 'Hips'); B('Chest', (0, 0, 1.62), (0, 0, 2.0), 'Torso')
B('Head', (0, 0, 2.0), (0, 0, 2.8), 'Chest')
for i in range(NC): B(f'Crest{i + 1}', CPTS[i], CPTS[i + 1], 'Head' if i == 0 else f'Crest{i}')
B('Sash1', (.31, -.38, 1.08), (.36, -.40, .84), 'Hips'); B('Sash2', (.36, -.40, .84), (.40, -.36, .56), 'Sash1')
for sx, s in ((1, 'L'), (-1, 'R')):
    x = sx * SH_X
    B(f'Shoulder.{s}', (sx * .22, 0, 1.90), (sx * .60, 0, 1.87), 'Chest')
    B(f'UpperArm.{s}', (x - sx * .10, 0, SH_Z), (x, 0, EL_Z), f'Shoulder.{s}'); B(f'LowerArm.{s}', (x, 0, EL_Z), (x, 0, WR_Z), f'UpperArm.{s}'); B(f'Hand.{s}', (x, 0, WR_Z), (x, 0, .76), f'LowerArm.{s}')
    for fname, fy in FINGERS:
        B(f'{fname}1.{s}', (x, fy, .765), (x, fy, .665), f'Hand.{s}'); B(f'{fname}2.{s}', (x, fy, .665), (x, fy, .58), f'{fname}1.{s}'); B(f'{fname}3.{s}', (x, fy, .58), (x, fy, .50), f'{fname}2.{s}')
    B(f'Thumb1.{s}', (x - sx * .10, -.16, .93), (x - sx * .10, -.20, .80), f'Hand.{s}'); B(f'Thumb2.{s}', (x - sx * .10, -.20, .80), (x - sx * .10, -.225, .70), f'Thumb1.{s}')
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
for n, d, lo, hi, tip in (('yell', 0, 0, 1, 'open roaring mouth'), ('rage', 0, 0, 1, 'bared snarl'), ('closed', 0, 0, 1, 'closed smirk'), ('anger', 0, -1, 1, 'brows'), ('lids', 0, 0, 1, 'squint / blink'),
                          ('look_x', 0, -1, 1, 'eyes left-right'), ('look_z', 0, -1, 1, 'eyes up-down'), ('ik_hand_L', 0, 0, 1, 'IK'), ('ik_hand_R', 0, 0, 1, 'IK'), ('ik_foot_L', 0, 0, 1, 'IK'), ('ik_foot_R', 0, 0, 1, 'IK')):
    prop(n, d, lo, hi, tip)
for o in objs:
    o.parent = rig
    md = o.modifiers.new('Armature', 'ARMATURE'); md.object = rig; md.use_deform_preserve_volume = True
    o.modifiers.move(len(o.modifiers) - 1, 0)
    if o.data.shape_keys:
        for key, pr in (('Yell', 'yell'), ('Closed', 'closed'), ('Rage', 'rage')):
            if key in o.data.shape_keys.key_blocks: drive(o.data.shape_keys.key_blocks[key], 'value', pr)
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
for cname, pred in (('Body', lambda n: n.split('.')[0] in ('Root', 'Hips', 'Torso', 'Chest', 'Head', 'Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'Thigh', 'Shin', 'Foot')),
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
def rot(bone, x=0, y=0, z=0):
    """rotation about world axes (rest orientation), applied to a pose bone"""
    pb = rig.pose.bones[bone]; R = Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix(); r = arm.bones[bone].matrix_local.to_3x3()
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (r.inverted() @ R @ r).to_quaternion()
if os.environ.get('POSE', '1') == '1':
    for sx, s in ((1, 'L'), (-1, 'R')):
        rot(f'UpperArm.{s}', -8, -sx * 24, 0); rot(f'LowerArm.{s}', -42, sx * 8, 0); rot(f'Thigh.{s}', 0, -sx * 9, sx * 8); rot(f'Foot.{s}', 0, sx * 9, 0)
        for f, _ in FINGERS: rot(f'{f}1.{s}', 0, sx * 48, 0); rot(f'{f}2.{s}', 0, sx * 66, 0); rot(f'{f}3.{s}', 0, sx * 45, 0)
        rot(f'Thumb1.{s}', 0, sx * 25, 0)
from sheet import render_sheet
render_sheet(scene, C['Rig'])
