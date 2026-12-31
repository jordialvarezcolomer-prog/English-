"""Character upgrades applied on top of the rigs: the knee-length golden mane, fierce brows and a talking mouth
for the hero; a heavy pot-bellied build for the villain; and the voice envelope that drives both faces."""
import os, json, math, random, subprocess
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from cues import CUES
V = Vector; HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- voice
class Voice:
    def __init__(s, fps=24):
        sr = 16000
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'narration.mp3'), '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], check=True, capture_output=True).stdout
        x = np.frombuffer(raw, np.float32); s.words = json.load(open(os.path.join(HERE, 'words.json')))
        rms = lambda t: float(np.sqrt(np.mean(x[max(0, int((t - .025) * sr)):int((t + .025) * sr) + 1] ** 2) + 1e-12))
        s.rms = rms; s.spans = {'g': [], 'p': []}
        for a, b, who, _ in CUES:
            if who in s.spans:
                t0, t1 = s.words[a][1] - .05, s.words[b][2] + .08
                peak = np.percentile([rms(t) for t in np.arange(t0, t1, .02)], 92)
                s.spans[who].append((t0, t1, peak))
    def open(s, who, t):
        """how far the mouth is open, 0..1"""
        for t0, t1, peak in s.spans[who]:
            if t0 <= t <= t1:
                k = min(1.0, s.rms(t) / max(peak, 1e-4)); return max(0.0, k - .10) ** .75

# ---------------------------------------------------------------- helpers
def _mat(name, col, rough=.55, emit=0.0, rim=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if rim:                                                    # glowing golden edge light
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .25
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = rim[1]
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
        nt.links.new(lw.outputs['Facing'], pw.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[0])
        add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = emit; nt.links.new(mul.outputs[0], add.inputs[0])
        nt.links.new(add.outputs[0], b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (*rim[0], 1)
    return m

def _skinned(name, verts, faces, mats, rig, coll, groups, fmat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for m in mats: me.materials.append(m)
    if fmat: me.polygons.foreach_set('material_index', np.array(fmat, np.int32))
    me.update(); o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.parent = rig; mod = o.modifiers.new('Armature', 'ARMATURE'); mod.object = rig
    for bone, pairs in groups.items():
        g = o.vertex_groups.new(name=bone)
        for i, w in pairs: g.add([i], w, 'REPLACE')
    return o

# ---------------------------------------------------------------- the mane
def mane(rig, coll):
    """tapered, curved spikes: a short crown, a great cascade down the back to below the knees, side locks and bangs"""
    mats = [_mat('ManeGold', (1.0, .56, .012), .42, .10, ((1.0, .72, .12), 2.2)),
            _mat('ManeDeep', (.80, .30, .004), .48, .05, ((1.0, .55, .06), 1.6)),
            _mat('ManeLight', (1.0, .76, .10), .4, .16, ((1.0, .85, .3), 2.4))]
    rnd = random.Random(12); spikes = []
    def add(root, mid, tip, w, m, sides=4, lift=.15): r = V(root) + V((0, 0, lift)); spikes.append((r, V(mid) + V((0, 0, lift * .7)), V(tip) + V((0, 0, lift * .3)), w, m, sides))
    # crown: swept up and back
    for x, up, back, w in ((0, .78, .30, .20), (-.20, .66, .24, .18), (.21, .70, .22, .18), (-.34, .44, .30, .16), (.35, .46, .28, .16), (-.08, .52, .58, .19), (.12, .58, .52, .18)):
        add((x * .8, .02, 2.22), (x * 1.3, .08 + back * .4, 2.22 + up * .75), (x * 1.9, .10 + back, 2.22 + up), w, 0)
    # the cascade: three layers, each longer than the one above
    for layer, (z0, y0, zt, spread, n, w, m) in enumerate(((2.26, .24, 1.15, .72, 7, .25, 2), (2.14, .30, .62, .92, 9, .28, 0), (1.98, .30, .16, .86, 8, .27, 1))):
        for i in range(n):
            u = i / (n - 1) * 2 - 1; jx = rnd.uniform(-.05, .05)
            tip = (u * spread + jx, .58 + .22 * layer * .6 + rnd.uniform(-.08, .2) - .12 * abs(u), zt + rnd.uniform(-.12, .22) + .30 * u * u)
            mid = (u * spread * .72, .60 + .10 * layer + rnd.uniform(-.05, .09), (z0 + tip[2]) * .52)
            add((u * .30, y0, z0 - .10 * abs(u)), mid, tip, w * rnd.uniform(.85, 1.12), m)
    # side locks, visible from the front past the shoulders
    for sx in (-1, 1):
        add((sx * .31, .06, 2.20), (sx * .78, .22, 1.95), (sx * 1.02, .30, 1.22), .19, 0)
        add((sx * .30, .14, 2.10), (sx * .68, .40, 1.45), (sx * .84, .46, .62), .21, 1)
        add((sx * .31, .00, 2.26), (sx * .72, .06, 2.42), (sx * 1.06, .14, 2.18), .15, 2)
        add((sx * .30, -.10, 2.24), (sx * .52, -.24, 2.12), (sx * .60, -.22, 1.62), .09, 0)        # face-framing lock
    for x, dz, w in ((-.20, .16, .085), (-.02, .20, .075), (.17, .13, .09)):                        # short bangs that leave the face clear
        add((x * .6, -.18, 2.30), (x, -.38, 2.40), (x * 1.7, -.34, 2.22 + dz), w, 2)
    verts, faces, fmat = [], [], []; weights = {b: [] for b in ('Head', 'HairA', 'HairB', 'HairC')}
    stops = ((2.12, 'Head'), (1.72, 'HairA'), (1.15, 'HairB'), (.62, 'HairC'))
    def weigh(i, z, y):
        if z >= stops[0][0] or y < .18: weights['Head'].append((i, 1.0)); return
        for (za, a), (zb, b) in zip(stops, stops[1:]):
            if z >= zb:
                k = (za - z) / (za - zb); weights[a].append((i, 1 - k)); weights[b].append((i, k)); return
        weights['HairC'].append((i, 1.0))
    SEG = 7
    for root, mid, tip, w, m, sides in spikes:
        ctrl = mid * 2 - (root + tip) * .5; n0 = len(verts)
        for j in range(SEG):
            u = j / SEG; p = root * (1 - u) ** 2 + ctrl * 2 * u * (1 - u) + tip * u * u
            t = ((ctrl - root) * (1 - u) + (tip - ctrl) * u).normalized()
            a = t.orthogonal().normalized(); b = t.cross(a); side = V((1, 0, 0)) - t * t.x
            if side.length > .2: a = side.normalized(); b = t.cross(a)
            r = w * (1 - u ** 1.6) * (.75 + .5 * math.sin(math.pi * min(1, u * 1.3)))
            for q in (a * r, b * r * .5, -a * r, -b * r * .5):
                verts.append(tuple(p + q)); weigh(len(verts) - 1, p.z, p.y)
        verts.append(tuple(tip)); weigh(len(verts) - 1, tip.z, tip.y); apex = len(verts) - 1
        for j in range(SEG - 1):
            for i in range(4):
                a0 = n0 + j * 4 + i; a1 = n0 + j * 4 + (i + 1) % 4
                faces.append((a0, a1, a1 + 4, a0 + 4)); fmat.append(m if i < 2 or m != 0 else 1)
        for i in range(4): faces.append((n0 + (SEG - 1) * 4 + i, n0 + (SEG - 1) * 4 + (i + 1) % 4, apex)); fmat.append(m)
        faces.append((n0 + 3, n0 + 2, n0 + 1, n0)); fmat.append(1)
    return _skinned('Hair_Mane', verts, faces, mats, rig, coll, weights, fmat)

# ---------------------------------------------------------------- the face
class Face:
    """heavy golden brows and a mouth rebuilt every frame: talking, gritted teeth, roar"""
    def __init__(s, rig, coll, objs):
        head = bpy.data.objects['Head']; co = [head.matrix_world @ v.co for v in head.data.vertices]
        s.y = min(c.y for c in co) - .012
        gold = _mat('BrowGold', (.95, .50, .008), .45, .12); edge = _mat('BrowEdge', (.20, .075, .004), .6)
        for o in [o for o in objs if o.name.startswith(('Mouth', 'Teeth', 'Tongue', 'Brow_'))]:
            objs.remove(o); bpy.data.objects.remove(o)
        def box(name, mat, bone):
            o = _skinned(name, [(0, 0, 0)] * 8, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], [mat], rig, coll, {bone: [(i, 1.0) for i in range(8)]})
            objs.append(o); return o
        # brows: thick wedges plunging towards the nose
        for side, sx in (('L', 1), ('R', -1)):
            for name, mat, dz, th, dy in ((f'Brow_{side}', gold, .0, .085, 0.0), (f'BrowLine_{side}', edge, -.050, .022, -.006)):
                o = box(name, mat, f'Brow.{side}')
                inner, outer = V((sx * .028, s.y - .030 + dy, 2.232 + dz)), V((sx * .262, s.y - .006 + dy, 2.300 + dz))
                pts = [inner + V((0, 0, -th * .62)), outer + V((0, 0, -th * .25)), outer + V((0, 0, th * .35)), inner + V((0, 0, th * .62))]
                for i, p in enumerate(pts): o.data.vertices[i].co = p; o.data.vertices[i + 4].co = p + V((0, .06, 0))
        lip = _mat('MouthDark', (.09, .006, .008), .7); teeth = _mat('MouthTeeth', (.92, .9, .84), .3); tongue = _mat('MouthTongue', (.55, .07, .09), .45)
        s.cav = box('Mouth_Cavity', lip, 'Head'); s.up = box('Teeth_Up', teeth, 'Head'); s.lo = box('Teeth_Low', teeth, 'Head'); s.tongue = box('Tongue_Talk', tongue, 'Head')
        s.clench = box('Teeth_Gap', lip, 'Head')
        s.set(0.0, False)
    def _shape(s, o, x0, x1, z0a, z0b, z1a, z1b, y):
        """quad in the face plane: bottom edge (x0,z0a)-(x1,z0b), top edge (x0,z1a)-(x1,z1b)"""
        for i, (x, z) in enumerate(((x0, z0a), (x1, z0b), (x1, z1b), (x0, z1a))):
            o.data.vertices[i].co = (x, y, z); o.data.vertices[i + 4].co = (x, y + .02, z)
        o.data.update()
    def set(s, opening, clench, roar=0.0):
        z, y = 1.955, s.y - .004
        if clench:
            w, h = .150, .062
            s._shape(s.cav, -w - .012, w + .012, z - h - .012, z - h - .012, z + h * .7, z + h * .7, y)
            s._shape(s.up, -w, w, z - .006, z - .006, z + h * .55, z + h * .55, y - .004)
            s._shape(s.lo, -w * .94, w * .94, z - h * .95, z - h * .95, z - .020, z - .020, y - .004)
            s._shape(s.clench, -w, w, z - .019, z - .019, z - .007, z - .007, y - .005)
            s._shape(s.tongue, 0, 0, z, z, z, z, y + .03)
            return
        o = max(0.0, min(1.0, opening)); w = .095 + .035 * o + .045 * roar; h = .007 + .070 * o + .045 * roar
        top, bot = z + .022 + .012 * o, z + .022 - 2 * h
        s._shape(s.cav, -w, w, bot, bot, top + .006, top + .006, y)
        k = min(1.0, o * 3)
        s._shape(s.up, -w * .82, w * .82, top - .026 * k, top - .026 * k, top, top, y - .004)
        s._shape(s.lo, -w * .60, w * .60, bot, bot, bot + .018 * k, bot + .018 * k, y - .004)
        s._shape(s.tongue, -w * .55, w * .55, bot + .014 * k, bot + .014 * k, bot + max(.014, h * .75) * k, bot + max(.014, h * .75) * k, y - .003)
        s._shape(s.clench, 0, 0, z, z, z, z, y + .03)

# ---------------------------------------------------------------- the villain's build
ARMS = ('UpperArm', 'LowerArm', 'Hand', 'Head', 'Crest', 'Thumb', 'Finger', 'Shin', 'Foot', 'Brow', 'Eye')
def _smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def _fat(co, limb):
    """rest-pose point -> the same point on a heavy, round, pot-bellied body"""
    x, y, z = co
    if limb > .99: return co
    g = math.exp(-((z - 1.42) / .40) ** 2); side = 1.0 - _smooth((abs(x) - .50) / .28)
    k = (1 - limb) * side
    nx = x * (1 + .42 * g * k); ny = y * (1 + .38 * g * k)
    # the belly: one smooth dome in front, swallowing the six-pack
    u = (z - 1.40) / .40; v = x / .60
    if y < .02 and u * u + v * v < 1:
        front = -(.30 + .34 * math.sqrt(1 - u * u - v * v))
        w = k * _smooth((1 - (u * u + v * v)) * 2.2)
        ny = ny + (min(ny, front) - ny) * w
    return Vector((nx, ny, z))
def fatten(objs):
    for o in objs:
        if o.type != 'MESH': continue
        names = [g.name for g in o.vertex_groups]
        def limb(v):
            tot = sum(g.weight for g in v.groups) or 1.0
            return sum(g.weight for g in v.groups if names[g.group].startswith(ARMS)) / tot
        L = [limb(v) for v in o.data.vertices]; M = o.matrix_world; Mi = M.inverted()
        def move(data):
            for i, d in enumerate(data):
                p = M @ d.co; d.co = Mi @ _fat(p, L[i])
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks: move(kb.data)
        move(o.data.vertices); o.data.update()
