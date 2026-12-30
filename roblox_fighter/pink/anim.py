"""The 22 moves of the pink brawler, at 24 fps.
  python3 anim.py --preview      4 stills per move -> preview.png (also runs the joint checks)
  python3 anim.py --bake         pink_animated.blend with one Action per move
Imported by film.py as a library. Needs pink.blend (python3 build_pink.py --no-render)."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
if os.environ.get('PINK_APPEND'):                 # bring the brawler into a scene that is already open
    scene = bpy.context.scene
    with bpy.data.libraries.load(os.path.join(HERE, 'pink.blend')) as (src, dst): dst.collections = ['Fighter']
    coll = dst.collections[0]; scene.collection.children.link(coll)
    rig = next(o for o in coll.all_objects if o.type == 'ARMATURE')
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'pink.blend'))
    scene = bpy.context.scene; rig = bpy.data.objects['FighterRig']; coll = bpy.data.collections['Fighter']
FPS = 24; scene.render.fps = FPS
parts = [o for o in coll.all_objects if o.type == 'MESH']
FACE_PROPS = ('yell', 'rage', 'closed', 'anger', 'lids', 'look_x', 'look_z')
SKIP = ('Eye.', 'Lid.', 'Brow.', 'IK_', 'Pole_')
BONES = {b.name: (b.head_local.copy(), b.tail_local.copy(), b.parent.name if b.parent else None, b.matrix_local.copy()) for b in rig.data.bones}
ORDER = []
while len(ORDER) < len(BONES):
    ORDER += [n for n, v in BONES.items() if n not in ORDER and (v[2] is None or v[2] in ORDER)]
FINGERS = ('Index', 'Middle', 'Ring')

def Q(t=(0, 0, 0)): return Euler([math.radians(a) for a in t], 'XYZ').to_quaternion()
PTS = {}
for o in parts:
    names = [g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        if v.groups: PTS.setdefault(names[max(v.groups, key=lambda g: g.weight).group], []).append(v.co[:])
PTS = {k: np.array(v) for k, v in PTS.items() if not k.startswith(('Crest', 'Sash'))}

# ---------------------------------------------------------------- forward kinematics with stretch
def bone_scale(n, P):
    """(sx, sy along the bone, sz)"""
    base, _, side = n.partition('.')
    g = P.get('g', 1.0); grow = P.get(f'grow{side}', 1.0) if side else 1.0
    arm = base in ('UpperArm', 'LowerArm', 'Hand', 'Thumb1', 'Thumb2') or base.startswith(FINGERS)
    if not arm: grow = 1.0
    lx = ly = lz = 1.0
    if base in ('UpperArm', 'LowerArm'):
        f = P.get(f'stretch{side}', 1.0); ly = f; lx = lz = f ** -.28
    if base == 'Hand' or base == 'Thumb1' or base == 'Thumb2' or base.startswith(FINGERS):
        big = P.get(f'fist_big{side}', 1.0); lx = ly = lz = big
    if base in ('Torso', 'Chest', 'Hips'):
        f = P.get('squash', 1.0); ly = f; lx = lz = f ** -.6
    w = max(.001, g * grow)
    return Vector((lx * w, ly * w, lz * w))

def solve(P, override=None):
    """P: {'bone': (rx,ry,rz) relative to the parent in world axes, 'fistL/R', 'air', 'x', 'y', 'turn', 'free', 'flat', ...}"""
    A = {}
    for n in ORDER:
        h, t, p, _ = BONES[n]; rel = P.get(n)
        if rel is None:
            base, _, side = n.partition('.'); sg = 1 if side == 'L' else -1
            c = P.get(f'fist{side}', .8) if side else 0
            if base.startswith(FINGERS): rel = (0, sg * {'1': 55, '2': 72, '3': 50}[base[-1]] * c, 0)
            elif base.startswith('Thumb'): rel = (0, sg * 26 * c, 0)
            else: rel = (0, 0, 0)
        rel = rel if isinstance(rel, Quaternion) else Q(rel)
        A[n] = (A[p] if p else Quaternion()) @ rel
    if 'turn' in P: A = {n: Q((0, 0, P['turn'])) @ q for n, q in A.items()}
    world = Q((0, 0, P.get('_yaw', 0.0)))                       # place and heading on a stage
    if '_yaw' in P: A = {n: world @ q for n, q in A.items()}
    for s, sg in (('L', 1), ('R', -1)):
        f = P.get('flat', 1.0)
        if f > 0: A[f'Foot.{s}'] = A[f'Foot.{s}'].slerp(Q((0, 0, P.get('turn', 0) + P.get('_yaw', 0) + sg * 10)), min(1.0, f))
    if override: A.update(override)
    S = {n: bone_scale(n, P) for n in ORDER}
    H = {}
    for n in ORDER:
        h, t, p, rest = BONES[n]
        if p is None: H[n] = h.copy(); continue
        d = h - BONES[p][0]
        R = BONES[p][3].to_3x3(); local = R.inverted() @ d
        local = Vector((local.x * S[p].x, local.y * S[p].y, local.z * S[p].z))
        H[n] = H[p] + A[p] @ (R @ local)
    def low():
        m = 1e9
        for n, co in PTS.items():
            R = BONES[n][3].to_3x3(); h = np.array(BONES[n][0])
            M3 = np.array((A[n].to_matrix() @ R @ Matrix.Diagonal(S[n]) @ R.inverted()))
            m = min(m, float(((co - h) @ M3.T + np.array(H[n]))[:, 2].min()))
        return m
    free = P.get('free', 0.0)
    dz = P.get('air', 0.0) - (0 if free >= 1 else low() * (1 - free))
    off = world @ Vector((P.get('x', 0), P.get('y', 0), dz))
    for n in ORDER:
        if n != 'Root': H[n] += off
        if '_pos' in P: H[n] += P['_pos']
    return A, H, S

def matrices(A, H, S):
    Mx = {}
    for n in ORDER:
        rest = BONES[n][3]; M = (A[n].to_matrix() @ rest.to_3x3() @ Matrix.Diagonal(S[n])).to_4x4(); M.translation = H[n]; Mx[n] = M
    return Mx

def apply(A, H, S, P, frame=None):
    Mx = matrices(A, H, S)
    for n in ORDER:
        if n.startswith(SKIP): continue
        _, _, p, rest = BONES[n]; pb = rig.pose.bones[n]; pb.rotation_mode = 'QUATERNION'
        if p is None: basis = rest.inverted() @ Mx[n]
        else: basis = pb.bone.convert_local_to_pose(Mx[n], rest, parent_matrix=Mx[p], parent_matrix_local=BONES[p][3], invert=True)
        loc, q, sc = basis.decompose()
        if frame is not None and pb.rotation_quaternion.dot(q) < 0: q.negate()
        pb.location, pb.rotation_quaternion, pb.scale = loc, q, sc
        if frame is not None:
            for path in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(path, frame=frame)
    for k in FACE_PROPS:
        rig[k] = float(P.get(k, 0.0))
        if frame is not None: rig.keyframe_insert(f'["{k}"]', frame=frame)
    rig.update_tag()

# ---------------------------------------------------------------- crest and sash: spring chains driven by the body
class Chain:
    def __init__(s, names, anchor, stiff, damp, grav):
        s.names, s.anchor, s.stiff, s.damp, s.grav = names, anchor, stiff, damp, grav
        s.rest = [BONES[n][0] for n in names] + [BONES[names[-1]][1]]
        s.p = None
    def targets(s, A, H):
        a = s.anchor; return [H[a] + A[a] @ (r - BONES[a][0]) for r in s.rest]
    def step(s, A, H, dt, sub=4):
        T = s.targets(A, H)
        if s.p is None: s.p = [v.copy() for v in T]; s.q = [v.copy() for v in T]; s.T = T
        h = dt / sub
        for k in range(sub):
            u = (k + 1) / sub; Tk = [a.lerp(b, u) for a, b in zip(s.T, T)]
            for i in range(1, len(s.p)):
                stiff = s.stiff * (1 - .72 * (i - 1) / (len(s.p) - 1))
                v = (s.p[i] - s.q[i]) * (1 - s.damp * h); s.q[i] = s.p[i].copy()
                s.p[i] += v + ((Tk[i] - s.p[i]) * stiff + Vector((0, 0, -s.grav))) * h * h
            s.p[0] = Tk[0]
            for i in range(1, len(s.p)):
                L = (s.rest[i] - s.rest[i - 1]).length; d = s.p[i] - s.p[i - 1]
                s.p[i] = s.p[i - 1] + d.normalized() * L
                if s.p[i].z < .06: s.p[i].z = .06
        s.T = T
    def rotations(s, A):
        out = {}
        for i, n in enumerate(s.names):
            base = A[s.anchor]; rd = base @ (s.rest[i + 1] - s.rest[i]); sim = s.p[i + 1] - s.p[i]
            out[n] = rd.rotation_difference(sim) @ base
        return out
def chains():
    return [Chain([f'Crest{i}' for i in range(1, sum(n.startswith('Crest') for n in BONES) + 1)], 'Head', 420.0, 7.0, 4.0), Chain(['Sash1', 'Sash2'], 'Hips', 160.0, 6.0, 9.0)]
class Sim:
    """call with the pose function and a time; advances the springs from the last time (restarts when time jumps)"""
    def __init__(s, fn): s.fn, s.c, s.t = fn, chains(), None
    def __call__(s, t):
        if s.t is None or t < s.t or t - s.t > 2.0:
            s.c = chains(); start = t - 1.0
            for i in range(24):
                A, H, _ = solve(s.fn(max(0, start + i / FPS)))
                for c in s.c: c.step(A, H, 1 / FPS)
            s.t = t
        while s.t < t - 1e-6:
            s.t = min(t, s.t + 1 / FPS); A, H, _ = solve(s.fn(s.t))
            for c in s.c: c.step(A, H, 1 / FPS)
        P = s.fn(t); A, H, S = solve(P); ov = {}
        for c in s.c: ov.update(c.rotations(A))
        A, H, S = solve(P, ov); return P, A, H, S

# ---------------------------------------------------------------- pose vocabulary
# negative X = limb forward, negative X on a lower arm bends the elbow, positive X on a shin bends the knee,
# positive X on torso/head leans forward, positive Z turns towards +X, arms open sideways with -Y (left) / +Y (right)
def pose(*ds, **kw):
    out = {}
    for d in ds: out.update(d)
    out.update(kw); return out
def legs(tl=(-22, -20, 8), sl=(36, 10, 0), tr=(-14, 20, -8), sr=(30, -10, 0)): return {'Thigh.L': tl, 'Shin.L': sl, 'Thigh.R': tr, 'Shin.R': sr}
def armL(u, f=(0, 0, 0), h=(0, 0, 0)): return {'UpperArm.L': u, 'LowerArm.L': f, 'Hand.L': h}
def armR(u, f=(0, 0, 0), h=(0, 0, 0)): return {'UpperArm.R': u, 'LowerArm.R': f, 'Hand.R': h}
FACE = dict(yell=0.0, rage=0.0, closed=0.0, anger=.5, lids=.15, look_x=0.0, look_z=0.0)
BASE = dict(flat=1.0, fistL=.85, fistR=.85)
G = pose(BASE, FACE, legs(), armL((-22, -30, 0), (-100, 8, 0)), armR((-8, 30, 0), (-92, -8, 0)), Torso=(8, 0, -8), Chest=(3, 0, -5), Head=(-4, 0, 13))
STAND = pose(BASE, FACE, legs((-2, -8, 4), (4, 0, 0), (-2, 8, -4), (4, 0, 0)), armL((-4, -20, 0), (-24, 0, 0)), armR((-4, 20, 0), (-24, 0, 0)), Torso=(0, 0, 0), Chest=(0, 0, 0), Head=(0, 0, 0))
KEYS_1 = ('g', 'squash', 'stretchL', 'stretchR', 'fist_bigL', 'fist_bigR', 'growL', 'growR', 'flat')

def blend(qa, qb, u):
    if 0 <= u <= 1: return qa.slerp(qb, u)
    d = qb @ qa.inverted()
    if d.w < 0: d.negate()
    axis, ang = d.to_axis_angle()
    return Quaternion(axis, ang * max(-.3, min(1.3, u))) @ qa
def mix(a, b, u):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if k in BONES:
            qa = va if isinstance(va, Quaternion) else Q(va or (0, 0, 0)); qb = vb if isinstance(vb, Quaternion) else Q(vb or (0, 0, 0))
            out[k] = blend(qa, qb, u)                                # slight over/under-shoot is allowed
        elif isinstance(va, str) or isinstance(vb, str): out[k] = va if u < .5 else vb
        else:
            d = 1.0 if k in KEYS_1 else 0.0; va = d if va is None else va; vb = d if vb is None else vb; out[k] = va + (vb - va) * u
    return out
EASE = {'s': lambda u: u * u * (3 - 2 * u), 'l': lambda u: u, 'in': lambda u: u ** 3,
        'snap': lambda u: 1 - (1 - u) ** 4, 'back': lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2}
def keys(*kf):
    def f(t):
        if t <= kf[0][0]: return mix(kf[0][1], kf[0][1], 0)
        for a, b in zip(kf, kf[1:]):
            if t <= b[0]: return mix(a[1], b[1], EASE[b[2] if len(b) > 2 else 's']((t - a[0]) / (b[0] - a[0])))
        return mix(kf[-1][1], kf[-1][1], 0)
    return f
S, C, PI = math.sin, math.cos, math.pi
clamp = lambda x: max(0.0, min(1.0, x))
def ramp(t, a, b): return EASE['s'](clamp((t - a) / (b - a)))
def with_fx(fn, fx):
    """add effect channels computed from time"""
    def g(t):
        P = fn(t); P.update(fx(t)); return P
    return g

# ---------------------------------------------------------------- the 22 moves
def breathe(P, t, k=1.0):
    b = S(2 * PI * t / 2.0); c = S(2 * PI * t / 2.0 - .8)
    q = dict(P)
    for n, d in (('Chest', (-2.5 * b, 0, 0)), ('Torso', (1.2 * c, 0, 0)), ('Head', (1.5 * c, 0, 0)), ('UpperArm.L', (2 * c, -2.5 * b, 0)), ('UpperArm.R', (2 * c, 2.5 * b, 0))):
        v = q.get(n, (0, 0, 0))
        if isinstance(v, tuple): q[n] = tuple(x + y * k for x, y in zip(v, d))
    q['squash'] = q.get('squash', 1.0) * (1 + .022 * b * k)
    return q
guard = lambda t: breathe(G, t)
breathing = lambda t: breathe(STAND, t, 2.2)
SMIRK = pose(STAND, legs((-4, -12, 6), (6, 0, 0), (-4, 12, -6), (6, 0, 0)), armL((8, -34, 0), (-30, 0, 0)), armR((8, 34, 0), (-30, 0, 0)), fistL=.25, fistR=.25, Head=(12, 0, 0), Chest=(4, 0, 0), closed=1.0, anger=.8, lids=.45)
def smirk(t):
    P = keys((0, STAND), (.5, SMIRK), (1.0, pose(SMIRK, Head=(14, 10, 8), look_x=.5)), (1.35, pose(SMIRK, closed=0.0, anger=1.0, lids=.25, Head=(16, 6, 2)), 'snap'), (2.0, pose(SMIRK, closed=0.0, Head=(18, -6, -4), anger=1.0)), (2.5, SMIRK))(t)
    return breathe(P, t)
def glare(t):
    a = pose(G, Head=(26, 0, 13), lids=.75, anger=1.0, closed=1.0, look_x=-.8)
    return breathe(keys((0, G), (.45, a), (.9, pose(a, look_x=-.8)), (1.05, pose(a, look_x=0.0, look_z=.6), 'snap'), (1.7, pose(a, look_x=0.0, look_z=.6, Head=(30, 0, 8), closed=0.0, rage=1.0)), (2.0, pose(G, Head=(8, 0, 6), closed=0.0, anger=1.0, lids=.1), 'snap'), (2.4, G))(t), t, .6)

CROUCH = pose(G, legs((-72, -16, 0), (108, 6, 0), (-60, 16, 0), (100, -6, 0)), armL((40, -28, 0), (-60, 0, 0)), armR((48, 28, 0), (-60, 0, 0)), Torso=(30, 0, 0), Chest=(10, 0, 0), Head=(-28, 0, 0), squash=.86)
LUNGE = pose(G, legs((-60, -6, 0), (30, 0, 0), (48, 6, 0), (42, 0, 0)), armL((55, -20, 0), (-20, 0, 0)), armR((62, 20, 0), (-20, 0, 0)), Torso=(46, 0, 0), Chest=(8, 0, 0), Head=(-42, 0, 0), squash=1.12, flat=0.0, anger=1.0)
dash = keys((0, G), (.34, CROUCH), (.5, pose(LUNGE, y=-.4, air=.12), 'snap'), (.95, pose(LUNGE, y=-2.6, air=.14), 'l'), (1.1, pose(CROUCH, y=-3.0, Torso=(-6, 0, 0), Head=(4, 0, 0)), 'snap'), (1.7, pose(G, y=-3.0), 'back'))
HOVER = pose(STAND, legs((-14, -8, 0), (26, 0, 0), (8, 8, 0), (36, 0, 0)), armL((4, -30, 0), (-40, 0, 0)), armR((4, 30, 0), (-40, 0, 0)), flat=0.0, free=1.0, air=1.1, anger=.8)
FLY = pose(HOVER, legs((4, -4, 0), (8, 0, 0), (-4, 4, 0), (22, 0, 0)), armL((-176, -8, 0), (-3, 0, 0)), armR((16, 14, 0), (-14, 0, 0)), Hips=(72, 0, 0), Torso=(5, 0, 0), Head=(-60, 0, 0), air=1.1, fistL=1.0, anger=1.0)
def flight(t):
    P = keys((0, G), (.4, CROUCH), (.75, pose(HOVER, air=1.5, squash=1.12), 'snap'), (1.1, HOVER), (1.45, pose(HOVER, Hips=(-14, 0, 0), air=1.05)), (1.75, FLY, 'back'), (2.9, FLY), (3.3, HOVER), (3.7, pose(CROUCH, air=0.0), 'in'), (4.1, G))(t)
    if 1.7 < t < 2.95:
        P = pose(P, air=1.1 + .1 * S(7 * t), x=.12 * S(3.1 * t), Hips=(72, 7 * S(4 * t), 0))
    P['speed'] = ramp(t, 1.5, 1.9) * (1 - ramp(t, 2.9, 3.2))
    return P

def strike(windup, hit, t_wind=.30, t_hit=.42, hold=.30, rec=.45, over=None):
    """anticipation - snap - overshoot/hold - recovery"""
    over = over or hit
    return keys((0, G), (t_wind, windup), (t_hit, hit, 'snap'), (t_hit + .08, over, 'snap'), (t_hit + hold, hit), (t_hit + hold + rec, G, 'back'))
PW = pose(G, legs((-18, -22, 0), (34, 10, 0), (-26, 20, 0), (48, -8, 0)), armR((38, 34, 0), (-112, 0, 0)), armL((-72, -20, 0), (-60, 0, 0)), Torso=(2, 0, -34), Chest=(0, 0, -14), Head=(0, 0, 44), squash=.94, anger=1.0, closed=1.0)
PH = pose(G, legs((-52, -14, 0), (52, 6, 0), (28, 16, 0), (20, -6, 0)), armR((-94, 4, -8), (-3, 0, 0)), armL((34, -36, 0), (-118, 0, 0)), Torso=(16, 0, 34), Chest=(6, 0, 18), Head=(-12, 0, -46), y=-.5, rage=1.0, anger=1.0, fistR=1.0, hit='R', flat=.6)
punch = strike(PW, pose(PH, stretchR=1.25), over=pose(PH, stretchR=1.38, y=-.6))
HW_ = pose(G, legs((-20, -24, 0), (40, 10, 0), (-20, 24, 0), (40, -10, 0)), armL((14, -78, 0), (-96, 0, 0)), armR((-40, 26, 0), (-108, 0, 0)), Torso=(10, 0, 34), Chest=(4, 0, 16), Head=(0, 0, -44), squash=.92, anger=1.0)
HH = pose(G, legs((-30, -18, 0), (34, 8, 0), (-34, 30, 0), (56, -12, 0)), armL((-96, -52, -36), (-60, 0, -26)), armR((20, 36, 0), (-110, 0, 0)), Torso=(4, -10, -44), Chest=(0, -6, -22), Head=(0, 6, 56), y=-.35, rage=1.0, hit='L', flat=.6, fistL=1.0)
hook = strike(HW_, HH, .34, .47, .30, .5, over=pose(HH, Torso=(4, -14, -56), Chest=(0, -8, -28), Head=(0, 8, 68)))

def spin_kick(t):
    chamber = pose(G, legs((-8, -10, 0), (16, 0, 0), (-92, 18, 0), (116, 0, 0)), armL((-50, -42, 0), (-72, 0, 0)), armR((-20, 48, 0), (-70, 0, 0)), Torso=(2, 0, -20), Head=(0, 0, 16), flat=.7, anger=1.0)
    ext = pose(chamber, legs((-4, -10, 0), (8, 0, 0), (-12, 100, 0), (6, 0, 0)), armL((-20, -88, 0), (-24, 0, 0)), armR((30, 40, 0), (-30, 0, 0)), Torso=(0, -30, 0), Head=(0, 22, 0), yell=1.0, hit='footR', flat=.6)
    P = keys((0, G), (.30, pose(CROUCH, Torso=(18, 0, 26))), (.52, chamber), (.68, ext, 'snap'), (1.08, ext), (1.26, chamber), (1.6, G, 'back'))(t)
    u = clamp((t - .45) / .75)
    P['turn'] = -360 * EASE['s'](u); P['air'] = .42 * S(PI * clamp((t - .45) / .8)); P['spin'] = 1.0 if .55 < t < 1.1 else 0.0
    return P
KN_W = pose(G, legs((-30, -16, 0), (52, 6, 0), (24, 16, 0), (44, -6, 0)), armL((-108, -24, 0), (-40, 0, 0)), armR((-108, 24, 0), (-40, 0, 0)), Torso=(12, 0, 0), Head=(-8, 0, 0), squash=.9, fistL=.2, fistR=.2)
KN_H = pose(G, legs((2, -8, 0), (10, 0, 0), (-112, 6, 0), (136, 0, 0)), armL((14, -40, 0), (-74, 0, 0)), armR((20, 40, 0), (-74, 0, 0)), Torso=(-18, 0, 8), Chest=(-8, 0, 0), Head=(18, 0, -6), y=-.55, air=.38, flat=.2, yell=1.0, hit='footR', squash=1.1)
knee = strike(KN_W, KN_H, .34, .48, .32, .5)

def mirror(P):
    q = dict(P); swap = {}
    for k, v in P.items():
        if k.endswith(('.L', '.R')): k2 = k[:-1] + ('R' if k.endswith('L') else 'L')
        elif k.startswith(('stretch', 'fist_big', 'grow')) or k in ('fistL', 'fistR'): k2 = k[:-1] + ('R' if k.endswith('L') else 'L')
        else: k2 = k
        if k in BONES and isinstance(v, tuple): v = (v[0], -v[1], -v[2])
        if k in ('x', 'look_x'): v = -v
        if k == 'hit': v = {'L': 'R', 'R': 'L', 'footL': 'footR', 'footR': 'footL'}.get(v, v)
        swap[k2] = v
    return swap
def combo(t):
    j1 = pose(PH, y=-.25, stretchR=1.15); j2 = pose(mirror(PH), y=-.45, stretchL=1.15)
    body = pose(HH, y=-.6); up0 = pose(CROUCH, armR((40, 30, 0), (-80, 0, 0)), armL((-40, -30, 0), (-100, 0, 0)), Torso=(30, 0, -30), Head=(-18, 0, 24), y=-.6)
    up = pose(STAND, legs((-10, -16, 0), (14, 4, 0), (-52, 14, 0), (86, 0, 0)), armR((-170, 8, 0), (-18, 0, 0)), armL((34, -34, 0), (-108, 0, 0)), Torso=(-12, 0, 32), Head=(-20, 0, -22), air=.6, flat=0.0, y=-.75, yell=1.0, anger=1.0, hit='R', squash=1.14, stretchR=1.3)
    axe0 = pose(up, armL((-182, -10, 0), (-50, 0, 0)), armR((-182, 10, 0), (-50, 0, 0)), Torso=(-24, 0, 0), Head=(-4, 0, 0), air=1.1, hit='')
    axe = pose(CROUCH, armL((-62, 10, 0), (-8, 0, 0)), armR((-62, -10, 0), (-8, 0, 0)), Torso=(48, 0, 0), Head=(-30, 0, 0), y=-.95, yell=1.0, hit='both', squash=.8)
    return keys((0, G), (.24, pose(PW, y=0.0)), (.34, j1, 'snap'), (.50, pose(j1, hit='')), (.62, j2, 'snap'), (.80, pose(HW_, y=-.45)), (.94, body, 'snap'), (1.14, up0), (1.28, up, 'snap'), (1.52, axe0), (1.68, axe, 'snap'), (2.05, pose(axe, hit='')), (2.6, pose(G, y=-.9), 'back'))(t)
BLK = pose(G, legs((-44, -24, 0), (66, 12, 0), (-8, 28, 0), (42, -14, 0)), armL((-80, 24, 0), (-112, 0, 18)), armR((-72, -24, 0), (-112, 0, -18)), Torso=(16, 0, 0), Chest=(8, 0, 0), Head=(12, 0, 0), squash=.93, anger=1.0, lids=.55, closed=1.0)
def block(t):
    P = keys((0, G), (.2, BLK, 'snap'), (.5, pose(BLK, y=.22, Torso=(8, 0, 0), squash=.86), 'snap'), (.8, BLK), (.95, pose(BLK, y=.34, Torso=(6, 8, 6), squash=.86), 'snap'), (1.35, BLK), (1.6, pose(G, armL((-30, -80, 0), (-30, 0, 0)), armR((-30, 80, 0), (-30, 0, 0)), yell=1.0, anger=1.0, closed=0.0), 'snap'), (2.2, G))(t)
    if .42 < t < .56 or .9 < t < 1.04: P['hit'] = 'guard'
    return P
def dodge(t):
    lean = pose(G, legs((-20, -46, 0), (30, 8, 0), (-44, 8, 0), (80, -6, 0)), armL((-10, -70, 0), (-60, 0, 0)), armR((-40, 20, 0), (-100, 0, 0)), Torso=(4, 34, -10), Chest=(0, 14, 0), Head=(0, -36, 12), x=.8, squash=.92, closed=1.0, look_x=-1.0)
    other = pose(mirror(lean), x=-.6, closed=0.0)
    return keys((0, G), (.16, pose(G, Torso=(8, -10, -8))), (.30, lean, 'snap'), (.70, pose(lean, x=.9)), (.86, pose(CROUCH, x=.2)), (1.02, other, 'snap'), (1.45, other), (2.0, G, 'back'))(t)
def teleport(t):
    P = keys((0, G), (.35, pose(CROUCH, closed=1.0, lids=.6)), (.9, G), (1.4, G))(t)
    if .35 <= t < .46: u = (t - .35) / .11; P.update(g=max(.02, 1 - u), squash=1 + 1.6 * u)
    elif .46 <= t < .78: P.update(g=.001, x=1.9, y=-.4)
    elif t >= .78:
        u = clamp((t - .78) / .14); P.update(g=.05 + .95 * EASE['back'](u), squash=1 + 1.4 * (1 - u), x=1.9, y=-.4, turn=-28)
    P['warp'] = 1.0 if .33 < t < .95 else 0.0
    return P
CUP = pose(G, legs((-40, -32, 0), (58, 16, 0), (-18, 34, 0), (46, -18, 0)), armL((-46, 14, 0), (-66, 0, -34), (0, 0, 0)), armR((-46, -14, 0), (-66, 0, 34), (0, 0, 0)), Torso=(14, 0, 0), Chest=(8, 0, 0), Head=(8, 0, 0), fistL=.05, fistR=.05, anger=1.0, lids=.3)
THRUST = pose(G, legs((-58, -22, 0), (62, 10, 0), (30, 26, 0), (20, -10, 0)), armL((-92, 4, -16), (-4, 0, 0)), armR((-92, -4, 16), (-4, 0, 0)), Torso=(14, 0, 0), Chest=(6, 0, 0), Head=(-16, 0, 0), fistL=.0, fistR=.0, yell=1.0, anger=1.0, y=-.1)
energy_attack = with_fx(keys((0, G), (.45, CUP), (1.5, pose(CUP, Torso=(20, 0, 0), squash=.93)), (1.66, THRUST, 'snap'), (2.3, pose(THRUST, y=.16)), (2.9, G, 'back')),
                        lambda t: {'ball': ramp(t, .5, 1.5) * (1 - ramp(t, 1.62, 1.7)), 'shot': clamp((t - 1.66) / .6) if 1.66 < t < 2.3 else 0.0})
SIDE = pose(CUP, armL((-30, 52, 0), (-58, 26, 0)), armR((22, 18, 0), (-72, 0, 34)), Torso=(14, 0, -42), Chest=(6, 0, -16), Head=(-4, 0, 50))
charge = with_fx(keys((0, G), (.5, SIDE), (1.8, pose(SIDE, Torso=(22, 0, -50), Head=(-8, 0, 60), squash=.9)), (2.4, pose(SIDE, Torso=(24, 0, -52), squash=.9, yell=1.0))),
                 lambda t: {'ball': ramp(t, .35, 2.2), 'aura': .6 * ramp(t, .8, 2.0), 'x': .014 * S(61 * t) * ramp(t, 1.0, 2.0)})
POWER = pose(G, legs((-30, -36, 0), (42, 18, 0), (-30, 36, 0), (42, -18, 0)), armL((6, -48, 0), (-92, 0, 0)), armR((6, 48, 0), (-92, 0, 0)), Torso=(20, 0, 0), Chest=(10, 0, 0), Head=(10, 0, 0), squash=.86, fistL=1.0, fistR=1.0, anger=1.0, closed=1.0)
ROAR = pose(POWER, armL((-8, -66, 0), (-58, 0, 0)), armR((-8, 66, 0), (-58, 0, 0)), Torso=(-12, 0, 0), Chest=(-14, 0, 0), Head=(-26, 0, 0), squash=1.14, yell=1.0, closed=0.0)
burst = with_fx(keys((0, G), (.45, POWER), (1.15, pose(POWER, squash=.8, Head=(18, 0, 0))), (1.32, ROAR, 'back'), (2.4, ROAR), (3.0, G)),
                lambda t: {'aura': ramp(t, .2, 1.3) * (1 - ramp(t, 2.6, 3.0)), 'shock': clamp((t - 1.28) / 1.0) if t > 1.28 else 0.0,
                           'x': .02 * S(61 * t) * ramp(t, .3, 1.2) * (1 - ramp(t, 2.3, 2.8))})
SKY = pose(HOVER, armL((-172, -18, 0), (-12, 0, 0)), armR((-172, 18, 0), (-12, 0, 0)), Torso=(-8, 0, 0), Chest=(-8, 0, 0), Head=(-14, 0, 0), air=1.6, fistL=0.0, fistR=0.0, anger=1.0)
DOWN = pose(HOVER, armL((-62, 2, -6), (-6, 0, 0)), armR((-62, -2, 6), (-6, 0, 0)), Torso=(30, 0, 0), Chest=(12, 0, 0), Head=(-10, 0, 0), air=1.6, yell=1.0, fistL=0.0, fistR=0.0, squash=.86, anger=1.0)
ultimate = with_fx(keys((0, G), (.4, CROUCH), (.8, pose(HOVER, air=1.6), 'snap'), (1.3, SKY), (2.6, pose(SKY, squash=1.1, Chest=(-14, 0, 0), yell=1.0)), (2.85, DOWN, 'snap'), (3.6, pose(DOWN, y=.2)), (4.2, HOVER), (4.6, G, 'in')),
                   lambda t: {'ball': 1.9 * ramp(t, 1.0, 2.6) * (1 - ramp(t, 2.82, 2.95)), 'aura': ramp(t, .9, 2.0) * (1 - ramp(t, 3.6, 4.2)),
                              'shot': clamp((t - 2.85) / .55) if 2.85 < t < 3.4 else 0.0, 'boom': clamp((t - 3.4) / .9) if t > 3.4 else 0.0})
HIT = pose(G, legs((-30, -14, 0), (18, 4, 0), (14, 16, 0), (40, -5, 0)), armL((-46, -66, 0), (-36, 0, 0)), armR((-28, 70, 0), (-50, 0, 0)), Torso=(-24, 0, 16), Chest=(-12, 0, 8), Head=(-32, 0, 18), y=.35, yell=1.0, lids=.9, anger=-.6, squash=.84, hit='chest', flat=0.0, fistL=.1, fistR=.1)
impact = keys((0, G), (.3, pose(G, closed=1.0)), (.38, HIT, 'snap'), (.6, pose(HIT, hit='', squash=1.1, y=.7)), (1.0, pose(CROUCH, y=1.0, Torso=(16, 0, 10), closed=1.0, lids=.6)), (1.7, pose(G, y=1.0), 'back'))
FLYBACK = pose(STAND, legs((-64, -20, 0), (44, 0, 0), (-36, 18, 0), (66, 0, 0)), armL((-122, -46, 0), (-20, 0, 0)), armR((-98, 56, 0), (-30, 0, 0)), Hips=(-50, 0, 0), Torso=(-8, 0, 0), Head=(16, 0, 0), air=.8, flat=0.0, yell=1.0, lids=.9, anger=-.8, fistL=0.0, fistR=0.0)
LYING = pose(STAND, legs((-8, -20, 0), (14, 0, 0), (-26, 20, 0), (48, 0, 0)), armL((0, -72, 0), (-10, 0, 0)), armR((0, 76, 0), (-14, 0, 0)), Hips=(-88, 0, 0), Head=(20, 0, 0), air=0.0, y=1.8, flat=0.0, lids=1.0, closed=0.0, yell=.3, anger=-.5, fistL=.1, fistR=.1)
fall = keys((0, G), (.2, pose(HIT, hit='')), (.42, FLYBACK, 'snap'), (.78, pose(FLYBACK, y=1.4, air=.7, Hips=(-76, 0, 0)), 'l'), (.98, pose(LYING, squash=.7), 'in'), (1.12, pose(LYING, air=.22, squash=1.14), 'snap'), (1.3, LYING, 'in'), (2.2, pose(LYING, Head=(10, 0, 14))))
SIT = pose(STAND, legs((-100, -18, 0), (92, 0, 0), (-116, 16, 0), (130, 0, 0)), armL((44, -28, 0), (-16, 0, 0)), armR((-40, 28, 0), (-70, 0, 0)), Hips=(-24, 0, 0), Torso=(24, 0, 0), Head=(12, 0, 0), y=1.2, flat=0.0, closed=1.0, lids=.5, anger=.3)
def recover(t):
    return keys((0, LYING), (.4, pose(LYING, Head=(-6, 0, 0), lids=.2, anger=1.0)), (1.0, SIT), (1.3, pose(CROUCH, y=1.0)), (1.55, pose(STAND, legs((-20, -14, 0), (20, 4, 0), (-20, 14, 0), (20, -4, 0)), y=.9, air=.3, squash=1.14, closed=1.0, anger=1.0), 'snap'),
                (1.8, pose(CROUCH, y=.9, squash=.85), 'in'), (2.2, pose(G, y=.9, Head=(14, 24, 13), closed=1.0)), (2.45, pose(G, y=.9, Head=(14, -18, 13), closed=1.0)), (2.8, pose(G, y=.9, anger=1.0), 'back'))(t)
CROSS = pose(STAND, legs((-6, -18, 8), (10, 0, 0), (-6, 18, -8), (10, 0, 0)), armL((-46, 24, 0), (-84, 0, -62)), armR((-58, -24, 0), (-84, 0, 62)), Chest=(-6, 0, 0), Head=(14, 0, 0), anger=1.0, lids=.4, closed=1.0, fistL=.7, fistR=.7)
final = with_fx(keys((0, G), (.4, pose(CROUCH, Head=(14, 0, 0))), (.8, pose(CROSS, squash=1.08), 'back'), (1.6, CROSS), (1.9, pose(CROSS, Head=(6, 8, -12), closed=0.0, anger=1.0, look_x=.4)), (3.0, pose(CROSS, Head=(4, 8, -14), closed=0.0))),
                lambda t: {'aura': .75 * ramp(t, 1.2, 2.2)})
# powers asked for on top of the list
STW = pose(PW, armR((46, 44, 0), (-120, 0, 0)))
stretch_punch = keys((0, G), (.4, STW), (.56, pose(PH, stretchR=3.6, fist_bigR=1.7), 'snap'), (.66, pose(PH, stretchR=4.1, fist_bigR=1.9), 'snap'), (.95, pose(PH, stretchR=3.8, fist_bigR=1.8)), (1.15, pose(PH, stretchR=.82, fist_bigR=1.0, hit=''), 'in'), (1.35, pose(PW, stretchR=1.1), 'snap'), (1.9, G, 'back'))
def regen(t):
    lost = pose(HIT, hit='', y=.2, growR=.001, anger=1.0, yell=1.0)
    look = pose(G, armR((-20, 60, 0), (-30, 0, 0)), Head=(16, 0, -34), Torso=(8, 0, 8), growR=.001, closed=1.0, anger=.6, look_x=-1.0, y=.2)
    P = keys((0, G), (.14, pose(HIT, growR=1.0)), (.2, lost, 'l'), (.9, look), (1.25, pose(look, Head=(20, 0, -34))), (1.45, pose(look, growR=.45, stretchR=2.2, yell=1.0), 'snap'), (1.75, pose(look, growR=1.25, stretchR=.8, closed=0.0, yell=1.0), 'snap'), (2.0, pose(look, growR=1.0, closed=1.0)), (2.6, G, 'back'))(t)
    P['regen'] = ramp(t, .1, .2) * (1 - ramp(t, 1.9, 2.2))
    return P

LIBRARY = [('01_posicion_de_combate', 2.0, guard), ('02_respiracion', 2.0, breathing), ('03_sonrisa_amenazante', 2.5, smirk), ('04_mirada_desafiante', 2.4, glare),
           ('05_embestida', 1.8, dash), ('06_vuelo', 4.2, flight), ('07_punetazo_frontal', 1.3, punch), ('08_gancho_lateral', 1.45, hook), ('09_patada_giratoria', 1.7, spin_kick),
           ('10_rodillazo', 1.45, knee), ('11_combo_cinco_golpes', 2.7, combo), ('12_bloqueo', 2.2, block), ('13_esquiva_lateral', 2.0, dodge), ('14_teletransporte', 1.4, teleport),
           ('15_ataque_energetico', 2.9, energy_attack), ('16_carga_de_energia', 2.6, charge), ('17_explosion_de_energia', 3.0, burst), ('18_ataque_definitivo', 4.6, ultimate),
           ('19_recepcion_de_impacto', 1.7, impact), ('20_caida_violenta', 2.2, fall), ('21_recuperacion', 2.8, recover), ('22_pose_final', 3.0, final),
           ('23_punetazo_elastico', 1.9, stretch_punch), ('24_regeneracion', 2.6, regen)]
FN = {n[3:]: f for n, _, f in LIBRARY}

def bake():
    rig.animation_data_create()
    for name, dur, fn in LIBRARY:
        act = bpy.data.actions.new(name); act.use_fake_user = True; rig.animation_data.action = act
        for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0)
        sim = Sim(fn)
        for i in range(int(round(dur * FPS)) + 1):
            P, A, H, Sc = sim(i / FPS); apply(A, H, Sc, P, frame=i + 1)
        print('baked', name, flush=True)
    rig.animation_data.action = bpy.data.actions['01_posicion_de_combate']; scene.frame_start = 1; scene.frame_end = 49
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'pink_animated.blend'))

def checks():
    """numeric QC: hands inside the torso/head, feet under the floor, jumps between consecutive frames"""
    bad = []
    for name, dur, fn in LIBRARY:
        prev = None; inside = 0; jump = 0.0; low = 9.0
        for i in range(int(round(dur * FPS)) + 1):
            t = i / FPS; P = fn(t); A, H, Sc = solve(P)
            if P.get('g', 1) < .9: prev = None; continue
            hands = {s: H[f'Hand.{s}'] + A[f'Hand.{s}'] @ Vector((0, 0, -.14)) for s in 'LR'}
            for s, h in hands.items():
                if P.get(f'grow{s}', 1) < .9: continue
                for bone, c, rx, ry, rz in (('Torso', Vector((0, 0, 1.45)), .40, .30, .38), ('Head', Vector((0, 0, 2.4)), .44, .38, .40)):
                    local = A[bone].inverted() @ (h - (H[bone] + A[bone] @ (c - BONES[bone][0])))
                    if (local.x / rx) ** 2 + (local.y / ry) ** 2 + (local.z / rz) ** 2 < 1: inside += 1
            feet = min((H[f'Foot.{s}'] + A[f'Foot.{s}'] @ Vector((0, 0, -.30))).z for s in 'LR'); low = min(low, feet)
            chest = H['Chest']
            if prev is not None: jump = max(jump, (chest - prev).length)
            prev = chest.copy()
        print(f'QC {name:28s} hand_in_body={inside:3d} frames  lowest_foot={low:+.2f}  max_chest_step={jump:.2f}')

def preview():
    sys.path.insert(0, os.path.dirname(HERE))
    from studio import setup_studio, aim
    import cv2
    cam = setup_studio(scene, coll)
    r = scene.render; r.resolution_x, r.resolution_y = 300, 300; scene.cycles.samples = 6; r.film_transparent = False
    only = os.environ.get('MOVES'); rows = []
    for name, dur, fn in LIBRARY:
        if only and name[:2] not in only.split(','): continue
        sim = Sim(fn); row = []
        for k, u in enumerate((.16, .38, .6, .84)):
            P, A, H, Sc = sim(u * dur); apply(A, H, Sc, P)
            c = H['Chest']; aim(cam, (c.x + 6.2, c.y - 9.0, 2.6), (c.x, c.y, max(1.1, c.z - .2)), 62)
            p = os.path.join(HERE, '_p.png'); r.filepath = p; bpy.ops.render.render(write_still=True)
            im = cv2.imread(p)
            if k == 0: cv2.putText(im, name, (5, 14), 0, .42, (255, 255, 255), 1)
            row.append(im)
        rows.append(np.hstack(row)); os.remove(p)
    half = (len(rows) + 1) // 2
    for i, chunk in enumerate((rows[:half], rows[half:])):
        if chunk: cv2.imwrite(os.path.join(HERE, f'preview{i + 1}.png'), np.vstack(chunk))

if __name__ == '__main__':
    if '--preview' in sys.argv: checks(); preview()
    if '--checks' in sys.argv: checks()
    if '--bake' in sys.argv: bake()
