"""All the moves of the golden fighter: bakes one Action per move and renders them.
  python3 animate.py --preview        3 stills per move -> gold/moves/preview.png
  python3 animate.py --render         every frame -> gold/moves/*.mp4 + gold/todos_los_movimientos.mp4
  python3 animate.py --bake           gold/fighter_gold_animated.blend / .glb (all actions)
Needs gold/fighter_gold.blend (python3 build_gold.py) and ffmpeg."""
import bpy, bmesh, math, os, sys, random, subprocess, shutil
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); GOLD = os.path.join(HERE, 'gold'); OUT = os.path.join(GOLD, 'moves'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
from studio import setup_studio, aim
bpy.ops.wm.open_mainfile(filepath=os.environ.get('RIG') or os.path.join(GOLD, 'fighter_gold.blend'))
scene = bpy.context.scene; coll = bpy.data.collections['Fighter']; rig = bpy.data.objects['FighterRig']; FPS = 24; scene.render.fps = FPS
rig.animation_data_clear()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
parts = [o for o in coll.all_objects if o.type == 'MESH' and o.parent == rig]
BONES = {b.name: (b.head_local.copy(), b.tail_local.copy(), b.parent.name if b.parent else None, b.matrix_local.copy()) for b in rig.data.bones}
ORDER = []
while len(ORDER) < len(BONES):
    ORDER += [n for n, v in BONES.items() if n not in ORDER and (v[2] is None or v[2] in ORDER)]

# ---------------------------------------------------------------- forward kinematics
def Q(t=(0, 0, 0)): return Euler([math.radians(a) for a in t], 'XYZ').to_quaternion()
PTS, HAIRPTS = {}, []
for o in parts:
    co = np.array([v.co[:] for v in o.data.vertices])
    if o.name.startswith('Hair_'):
        names = [g.name for g in o.vertex_groups]
        for v in o.data.vertices: HAIRPTS.append((max(v.groups, key=lambda g: g.weight).group, names, v.co.copy()))
    elif not (o.name.startswith('Palm_') or o.name.endswith('_Yell')): PTS.setdefault(o.vertex_groups[0].name, []).append(co)
PTS = {k: np.vstack(v) for k, v in PTS.items()}
HP = {}
for gi, names, co in HAIRPTS: HP.setdefault(names[gi], []).append(co[:])
HP = {k: np.array(v) for k, v in HP.items()}

def solve(P):
    """P: {'bone': (rx,ry,rz) or Quaternion relative to parent (world axes), 'footyaw', 'flat', 'air', 'x','y', 'free', 'hg'}"""
    A = {}
    for n in ORDER:
        h, t, p, _ = BONES[n]; rel = P.get(n, (0, 0, 0)); rel = rel if isinstance(rel, Quaternion) else Q(rel)
        base = A['Torso'] if n == 'HairA' else (A[p] if p else Quaternion())
        A[n] = base @ rel
    for s, sg in (('L', -1), ('R', 1)):
        f = P.get('flat', 1.0)
        if f > 0: A[f'Foot.{s}'] = A[f'Foot.{s}'].slerp(Q((0, 0, -sg * 12)), f)
    H = {}
    for n in ORDER:
        h, t, p, _ = BONES[n]
        if p is None: H[n] = h.copy()
        else: H[n] = H[p] + A[p] @ (h - BONES[p][0])
    def low(pts):
        m = 1e9
        for n, co in pts.items():
            R = np.array(A[n].to_matrix()); h = np.array(BONES[n][0])
            m = min(m, float(((co - h) @ R.T + np.array(H[n]))[:, 2].min()))
        return m
    if P.get('free', 0) >= 1: dz = P.get('air', 0)
    else:
        body = low(PTS); hg = P.get('hg', 0)
        if hg: body = body + hg * (min(body, low(HP)) - body)
        dz = -body * (1 - P.get('free', 0)) + P.get('air', 0)
    off = Vector((P.get('x', 0), P.get('y', 0), dz))
    for n in ORDER:
        if n != 'Root': H[n] += off
    return A, H

def apply(A, H):
    Mx = {}
    for n in ORDER:
        h, t, p, rest = BONES[n]; M = (A[n].to_matrix() @ rest.to_3x3()).to_4x4(); M.translation = H[n]; Mx[n] = M
        pb = rig.pose.bones[n]; pb.rotation_mode = 'QUATERNION'
        basis = (rest.inverted() @ M) if p is None else ((BONES[p][3].inverted() @ rest).inverted() @ Mx[p].inverted() @ M)
        pb.matrix_basis = basis

# ---------------------------------------------------------------- pose vocabulary (angles in degrees; negative X = limb forward, positive torso X = lean forward)
def pose(*ds, **kw):
    out = {}
    for d in ds: out.update(d)
    out.update(kw); return out
def legs(tl=(-24, -26, 0), sl=(38, 17, 0), tr=(-24, 26, 0), sr=(38, -17, 0)): return {'Thigh.L': tl, 'Shin.L': sl, 'Thigh.R': tr, 'Shin.R': sr}
def armL(u, f=(0, 0, 0), h=(0, 0, 0)): return {'UpperArm.L': u, 'LowerArm.L': f, 'Hand.L': h}
def armR(u, f=(0, 0, 0), h=(0, 0, 0)): return {'UpperArm.R': u, 'LowerArm.R': f, 'Hand.R': h}
def hair(a=4, b=2, c=2, sway=0): return {'HairA': (a, sway, 0), 'HairB': (b, sway * .8, 0), 'HairC': (c, sway * .8, 0)}
G = pose(legs(), armL((8, -22, 0), (-128, 6, -14)), armR((8, 22, 0), (-128, -6, 14)), hair(), Torso=(-3, 0, 0), Head=(5, 0, 0), flat=1.0)
STAND = pose(legs((-3, -8, 0), (6, 3, 0), (-3, 8, 0), (6, -3, 0)), armL((0, -14, 0), (-18, 0, 0)), armR((0, 14, 0), (-18, 0, 0)), hair(), flat=1.0)

smooth = lambda u: u * u * (3 - 2 * u)
def mix(a, b, u):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if k in BONES:
            qa = va if isinstance(va, Quaternion) else Q(va or (0, 0, 0)); qb = vb if isinstance(vb, Quaternion) else Q(vb or (0, 0, 0)); out[k] = qa.slerp(qb, u)
        elif isinstance(va, str) or isinstance(vb, str): out[k] = va if u < .5 else vb
        else:
            d = 1.0 if k == 'flat' else 0.0; va = d if va is None else va; vb = d if vb is None else vb; out[k] = va + (vb - va) * u
    return out
def keys(*kf):
    """(time_s, pose[, ease]) list -> function of time. ease: 's' smooth, 'snap' fast-out (strikes), 'l' linear"""
    def f(t):
        if t <= kf[0][0]: return mix(kf[0][1], kf[0][1], 0)
        for a, b in zip(kf, kf[1:]):
            if t <= b[0]:
                u = (t - a[0]) / (b[0] - a[0]); e = b[2] if len(b) > 2 else 's'
                u = smooth(u) if e == 's' else (1 - (1 - u) ** 3 if e == 'snap' else u)
                return mix(a[1], b[1], u)
        return mix(kf[-1][1], kf[-1][1], 0)
    return f
S, C, PI = math.sin, math.cos, math.pi

# ---------------------------------------------------------------- the moves
def idle(t):
    b = S(2 * PI * t / 2.0)
    return pose(G, legs((-24 - 2 * b, -26, 0), (38 + 4 * b, 17, 0), (-24 - 2 * b, 26, 0), (38 + 4 * b, -17, 0)), hair(4 + 2 * b, 2 + 2 * S(2 * PI * t / 2 - 1), 3 + 3 * S(2 * PI * t / 2 - 2), 2 * S(PI * t)),
                armL((8 + 3 * b, -22, 0), (-128 - 4 * b, 6, -14)), armR((8 + 3 * b, 22, 0), (-128 - 4 * b, -6, 14)), Torso=(-3 + 2 * b, 0, 0), Head=(5 - 2 * b, 0, 0))
def gait(t, period, stride, knee, armsw, lean, run):
    p = 2 * PI * t / period; P = pose(STAND, flat=0.0)
    for s, ph in (('L', 0), ('R', PI)):
        q = p + ph; sg = -1 if s == 'L' else 1
        thigh = -stride * S(q) - (8 if run else 2); bend = 6 + knee * max(0, C(q)) ** 1.3
        P[f'Thigh.{s}'] = (thigh, sg * 5, 0); P[f'Shin.{s}'] = (bend, 0, 0); P[f'Foot.{s}'] = (-(thigh + bend + lean) * .75, 0, 0)
        P[f'UpperArm.{s}'] = (armsw * S(q) + (8 if run else 0), sg * (20 if run else 16), 0); P[f'LowerArm.{s}'] = ((-85 - 20 * -S(q)) if run else (-22 - 14 * -S(q)), 0, 0)
    P.update(Torso=(lean + (3 if run else 1.5) * C(2 * p), 0, 0), Hips=(0, 0, (7 if run else 4) * S(p)), Head=(-lean * .7, 0, (-7 if run else -4) * S(p)))
    P.update(hair(*((34 + 9 * S(2 * p), 16 + 10 * S(2 * p - 1), 12 + 12 * S(2 * p - 2)) if run else (9 + 4 * S(2 * p), 5 + 5 * S(2 * p - 1), 4 + 6 * S(2 * p - 2))), 3 * S(p)))
    if run: P['air'] = .16 * max(0, -C(2 * p))
    return P
walk = lambda t: gait(t, 1.0, 30, 55, 28, 4, False)
run = lambda t: gait(t, .6667, 52, 105, 58, 22, True)

CROUCH = pose(STAND, legs((-70, -14, 0), (112, 6, 0), (-70, 14, 0), (112, -6, 0)), armL((48, -20, 0), (-30, 0, 0)), armR((48, 20, 0), (-30, 0, 0)), hair(26, 8, 4), Torso=(34, 0, 0), Head=(-22, 0, 0))
AIRUP = pose(STAND, legs((-40, -12, 0), (65, 4, 0), (-8, 12, 0), (28, -4, 0)), armL((-160, -20, 0), (-15, 0, 0)), armR((-160, 20, 0), (-15, 0, 0)), hair(3, 0, -2), Torso=(-6, 0, 0), Head=(-6, 0, 0), air=1.5, flat=0.0)
FALL = pose(AIRUP, legs((-35, -18, 0), (50, 8, 0), (-30, 18, 0), (45, -8, 0)), armL((-20, -75, 0), (-30, 0, 0)), armR((-20, 75, 0), (-30, 0, 0)), hair(55, 30, 30), Torso=(8, 0, 0), air=1.1)
jump = keys((0, G), (.35, CROUCH), (.55, pose(AIRUP, air=.5), 'snap'), (.95, AIRUP, 'snap'), (1.3, FALL), (1.55, pose(CROUCH, hair(40, 20, 14)), 'l'), (1.8, pose(CROUCH, hair(8, 4, 2))), (2.3, G))

HOVER = pose(STAND, legs((-16, -9, 0), (30, 3, 0), (6, 9, 0), (38, -3, 0)), armL((6, -30, 0), (-42, 0, 0)), armR((6, 30, 0), (-42, 0, 0)), Torso=(-2, 0, 0), flat=0.0, free=1.0, air=1.0)
def hover_at(t, base=1.0): return pose(HOVER, hair(12 + 8 * S(5 * t), 8 + 9 * S(5 * t - 1), 8 + 11 * S(5 * t - 2), 5 * S(3 * t)), air=base + .09 * S(2.6 * t))
def takeoff(t):
    if t < .45: return mix(G, CROUCH, smooth(t / .45))
    if t < .9:
        u = smooth((t - .45) / .45); return mix(CROUCH, pose(AIRUP, free=1.0, air=1.7), u)
    if t < 1.5: return mix(pose(AIRUP, free=1.0, air=1.7), hover_at(t), smooth((t - .9) / .6))
    return hover_at(t)
def flyP(t, u):
    b = S(7 * t)
    FL = pose(STAND, legs((6, -4, 0), (10 + 4 * b, 0, 0), (-4, 4, 0), (20 - 4 * b, 0, 0)), armL((-172, -9, 0), (-4, 0, 0)), armR((14, 12, 0), (-18, 0, 0)), hair(16 + 5 * S(13 * t), 3 + 7 * S(13 * t - 1.2), -2 + 9 * S(13 * t - 2.4), 4 * S(8 * t)),
              Hips=(72, 4 * S(2.4 * t), 0), Torso=(6, 0, 0), Head=(-58, 0, 0), flat=0.0, free=1.0, air=.75 + .08 * S(3 * t))
    return mix(hover_at(t), FL, u)
fly = lambda t: flyP(t, smooth(min(1, max(0, (t - .2) / .7))))

def strike_stance(tw, **kw): return pose(G, legs((-34, -20, 0), (44, 12, 0), (8, 20, 0), (30, -12, 0)), Torso=(8, 0, tw), Head=(0, 0, -tw * .8), **kw)
JAB_R = pose(strike_stance(34), armR((-90, 4, 12), (-2, 0, 0)), armL((30, -26, 0), (-125, 0, -10)), hair(14, 8, 6, -5), y=-.16, mouth='yell', hit='R')
JAB_L = pose(strike_stance(-34), armL((-90, -4, -12), (-2, 0, 0)), armR((30, 26, 0), (-125, 0, 10)), hair(14, 8, 6, 5), y=-.16, mouth='yell', hit='L')
punches = keys((0, G), (.22, pose(G, Torso=(0, 0, -20), Head=(3, 0, 16))), (.36, JAB_R, 'snap'), (.62, JAB_R), (.88, pose(G, Torso=(0, 0, 18), Head=(3, 0, -14))), (1.02, JAB_L, 'snap'), (1.3, JAB_L), (1.6, G))
UP0 = pose(CROUCH, armR((35, 24, 0), (-70, 0, 0)), armL((-30, -20, 0), (-110, 0, -20)), Torso=(30, 0, -28), Head=(-18, 0, 22))
UP1 = pose(STAND, legs((-10, -16, 0), (14, 6, 0), (-46, 14, 0), (80, -6, 0)), armR((-168, 8, 0), (-22, 0, 0)), armL((30, -30, 0), (-105, 0, 0)), hair(2, -4, -4), Torso=(-12, 0, 34), Head=(-14, 0, -24), air=.75, flat=0.0, mouth='yell', hit='R')
uppercut = keys((0, G), (.38, UP0), (.56, UP1, 'snap'), (.95, pose(UP1, air=1.0)), (1.3, pose(CROUCH, hair(42, 22, 14)), 'l'), (1.8, G))
def flurry(t):
    if t < .25: return mix(G, pose(strike_stance(0), mouth='yell'), smooth(t / .25))
    if t > 1.75: return mix(pose(strike_stance(0), mouth='yell'), G, smooth((t - 1.75) / .35))
    i = int((t - .25) / .125); u = ((t - .25) / .125) % 1; a, b = (JAB_R, JAB_L) if i % 2 == 0 else (JAB_L, JAB_R)
    P = mix(b, a, min(1, u * 1.9)); P['hit'] = a['hit'] if u > .4 else ''; P['mouth'] = 'yell'; P['y'] = -.16 - .06 * (i % 3); return P

CHAMBER = pose(STAND, legs((-6, -10, 0), (12, 4, 0), (-78, 8, 0), (112, 0, 0)), armL((-40, -30, 0), (-100, 0, -20)), armR((-20, 36, 0), (-95, 0, 10)), Torso=(-4, 0, 10), flat=0.7)
KICK = pose(CHAMBER, legs((-4, -10, 0), (8, 4, 0), (-102, 6, 0), (4, 0, 0)), armL((-55, -34, 0), (-90, 0, -20)), armR((45, 34, 0), (-25, 0, 0)), hair(26, 14, 10), Torso=(-22, 0, 20), Head=(16, 0, -16), mouth='yell', hit='footR', flat=0.35)
HIGH_L = pose(STAND, legs((-20, -102, 0), (6, 0, 0), (-4, 6, 0), (12, -3, 0)), armL((35, -40, 0), (-40, 0, 0)), armR((-50, 30, 0), (-100, 0, 20)), hair(8, 6, 6, -14), Torso=(2, 30, -8), Head=(0, -24, 6), mouth='yell', hit='footL', flat=0.3)
kicks = keys((0, G), (.28, CHAMBER), (.42, KICK, 'snap'), (.75, KICK), (.95, CHAMBER), (1.2, G), (1.42, pose(HIGH_L, legs((-50, -30, 0), (100, 0, 0), (-4, 6, 0), (12, -3, 0)), hit='')), (1.56, HIGH_L, 'snap'), (1.85, HIGH_L), (2.2, G))
FLYKICK = pose(STAND, legs((-30, -10, 0), (115, 0, 0), (-92, 4, 0), (2, 0, 0)), armL((-45, -40, 0), (-85, 0, -15)), armR((55, 30, 0), (-20, 0, 0)), hair(30, 16, 14), Hips=(-18, 0, 0), Torso=(6, 0, 22), Head=(8, 0, -18), flat=0.0, free=1.0, air=1.15, y=-.45, mouth='yell', hit='footR')
flykick = keys((0, G), (.35, CROUCH), (.62, pose(AIRUP, free=1.0, air=1.3, y=.4), 'snap'), (.85, FLYKICK, 'snap'), (1.25, pose(FLYKICK, y=-.7, air=.95)), (1.55, pose(CROUCH, hair(40, 22, 14), y=-.3)), (2.0, G))

BLOCK = pose(strike_stance(0), legs((-46, -26, 0), (70, 16, 0), (-10, 30, 0), (44, -18, 0)), armL((-72, 26, 0), (-108, 0, 0)), armR((-66, -26, 0), (-112, 0, 0)), hair(16, 10, 8), Torso=(14, 0, 0), Head=(10, 0, 0), mouth='', hit='')
def block(t):
    f = keys((0, G), (.22, BLOCK, 'snap'), (.55, pose(BLOCK, y=.14)), (.75, BLOCK), (.95, pose(BLOCK, Torso=(10, -30, 8), Head=(4, 24, -6), x=.32, **hair(10, 8, 8, 18)), 'snap'), (1.25, BLOCK),
             (1.45, pose(BLOCK, Torso=(10, 30, -8), Head=(4, -24, 6), x=-.32, **hair(10, 8, 8, -18)), 'snap'), (1.7, BLOCK), (2.0, G))
    P = f(t)
    if .35 < t < .62: P['hit'] = 'guard'
    return P

CHG = pose(legs((-48, -30, 0), (68, 18, 0), (-16, 34, 0), (48, -20, 0)), armR((26, 14, 0), (-78, 0, 30), (-10, 0, 0)), armL((-34, 34, 0), (-52, 42, 0)), hair(8, 6, 6), Torso=(14, 0, -40), Head=(-6, 0, 36), flat=1.0, palms=1, y=.05)
FIRE = pose(legs((-52, -22, 0), (52, 12, 0), (22, 26, 0), (26, -15, 0)), armL((-92, 0, -24), (-3, 0, 0), (-28, 0, 0)), armR((-92, 0, 24), (-3, 0, 0), (-28, 0, 0)), hair(40, 24, 20), Torso=(10, 0, 0), Head=(-5, 0, 0), flat=1.0, palms=1, mouth='yell', y=-.05)
def blast(t):
    P = keys((0, G), (.4, CHG), (1.55, pose(CHG, Torso=(20, 0, -46), Head=(-10, 0, 42))), (1.72, FIRE, 'snap'), (2.65, pose(FIRE, y=.22)), (3.0, FIRE), (3.4, G))(t)
    if t > 1.66: P.update(hair(40 + 10 * S(28 * t), 24 + 14 * S(28 * t - 1), 20 + 16 * S(28 * t - 2), 6 * S(17 * t)))
    if t < 3.1 and t > .2: P['palms'] = 1
    P['charge'] = smooth(min(1, max(0, (t - .4) / 1.1))) if t < 1.7 else 0; P['beam'] = 0 if t < 1.68 or t > 2.85 else min(1, (t - 1.68) / .22); P['beamfade'] = max(0, min(1, (2.85 - t) / .25))
    return P

POWER = pose(legs((-28, -34, 0), (40, 20, 0), (-28, 34, 0), (40, -20, 0)), armL((14, -42, 0), (-86, 0, -20)), armR((14, 42, 0), (-86, 0, 20)), Torso=(10, 0, 0), Head=(6, 0, 0), flat=1.0)
ROAR = pose(POWER, armL((-6, -55, 0), (-72, 0, -10)), armR((-6, 55, 0), (-72, 0, 10)), Torso=(-12, 0, 0), Head=(-22, 0, 0), mouth='yell')
def power(t):
    P = keys((0, G), (.45, POWER), (1.1, pose(POWER, Torso=(20, 0, 0), Head=(14, 0, 0))), (1.35, ROAR, 'snap'), (2.5, ROAR), (3.0, G))(t)
    a = min(1, max(0, (t - .3) / .9)) * min(1, max(0, (2.95 - t) / .4)); P['aura'] = a
    if a > .05:
        j = a * (1.6 if t > 1.3 else .8); P['x'] = .018 * j * S(61 * t); P.update(hair(8 + 46 * a * (t > 1.3) + 9 * j * S(31 * t), 6 + 34 * a * (t > 1.3) + 11 * j * S(31 * t - 1), 4 + 34 * a * (t > 1.3) + 13 * j * S(31 * t - 2), 7 * j * S(19 * t)))
    return P

HITP = pose(STAND, legs((-36, -14, 0), (20, 4, 0), (10, 16, 0), (40, -5, 0)), armL((-50, -58, 0), (-40, 0, 0)), armR((-30, 66, 0), (-55, 0, 0)), hair(2, 14, 20), Torso=(-24, 0, 14), Head=(-28, 0, 16), mouth='yell', y=.3, hit='chest', flat=0.0)
FLYBACK = pose(STAND, legs((-62, -20, 0), (40, 0, 0), (-38, 18, 0), (65, 0, 0)), armL((-120, -45, 0), (-20, 0, 0)), armR((-100, 55, 0), (-30, 0, 0)), hair(-4, -8, -8), Hips=(-48, 0, 0), Torso=(-8, 0, 0), Head=(14, 0, 0), air=.55, y=.7, flat=0.0)
LYING = pose(STAND, legs((-8, -18, 0), (14, 0, 0), (-28, 18, 0), (52, 0, 0)), armL((0, -68, 0), (-10, 0, 0)), armR((0, 74, 0), (-15, 0, 0)), hair(0, 0, 0), Hips=(-86, 0, 0), Head=(16, 0, 0), air=0, y=.9, flat=0.0, hg=.7)
SIT = pose(STAND, legs((-102, -16, 0), (96, 0, 0), (-118, 14, 0), (132, 0, 0)), armL((42, -28, 0), (-16, 0, 0)), armR((-40, 26, 0), (-70, 0, 0)), hair(34, 24, 28), Hips=(-24, 0, 0), Torso=(24, 0, 0), Head=(10, 0, 0), y=.55, flat=0.0, hg=0)
knock = keys((0, G), (.3, G), (.42, HITP, 'snap'), (.7, FLYBACK, 'l'), (1.02, LYING, 'l'), (1.75, pose(LYING, Head=(8, 0, 12))), (2.3, SIT), (2.75, pose(CROUCH, hair(16, 10, 8), y=.25)), (3.3, G))
VICT = pose(legs((-4, -18, 0), (6, 9, 0), (-4, 18, 0), (6, -9, 0)), armR((-166, 16, 0), (-8, 0, 0)), armL((14, -34, 0), (-78, 0, -55)), hair(6, 4, 4), Torso=(-7, 0, -8), Head=(-6, 0, 10), flat=1.0, mouth='')
def victory(t):
    f = keys((0, G), (.3, pose(CROUCH, armR((-20, 30, 0), (-115, 0, 0)))), (.55, pose(VICT, air=.55, flat=0.0, mouth='yell'), 'snap'), (.85, pose(VICT, air=0), 'l'), (1.1, VICT))
    P = f(t)
    if t > 1.1:
        b = S(4 * (t - 1.1)); P.update(hair(6 + 5 * b, 4 + 6 * S(4 * t - 1), 4 + 7 * S(4 * t - 2), 3 * S(2 * t))); P['Torso'] = (-7 + 2 * b, 0, -8)
    return P

# name, label, seconds, fn, camera (loc, target, lens), mode
CAM34 = ((5.4, -9.4, 2.6), (0, 0, 1.55), 66)
MOVES = [('01_reposo', 'Reposo', 2.0, idle, CAM34, ''), ('02_caminar', 'Caminar', 2.0, walk, ((9.0, -6.6, 2.2), (0, 0, 1.5), 66), 'walk'),
         ('03_correr', 'Correr', 2.0, run, ((9.6, -5.6, 2.0), (0, 0, 1.55), 66), 'run'), ('04_salto', 'Salto', 2.4, jump, ((6.0, -11.0, 2.8), (0, 0, 2.0), 62), ''),
         ('05_despegue', 'Despegue y levitar', 2.5, takeoff, ((6.0, -11.0, 2.6), (0, 0, 2.2), 62), 'aura_light'), ('06_volar', 'Volar', 3.2, fly, ((10.2, -5.0, 3.0), (0, -.1, 2.1), 60), 'sky'),
         ('07_punos', 'Puño derecho e izquierdo', 1.75, punches, ((7.6, -7.4, 2.5), (0, -.35, 1.6), 66), ''), ('08_gancho', 'Gancho ascendente', 2.0, uppercut, ((7.0, -9.0, 2.5), (0, 0, 2.0), 62), ''),
         ('09_rafaga', 'Ráfaga de puños', 2.2, flurry, ((7.2, -7.8, 2.5), (0, -.35, 1.6), 66), ''), ('10_patadas', 'Patada frontal y alta', 2.3, kicks, ((7.4, -8.4, 2.4), (0, -.2, 1.6), 62), ''),
         ('11_patada_voladora', 'Patada voladora', 2.1, flykick, ((11.0, -4.6, 2.5), (0, -.2, 1.8), 62), ''), ('12_bloqueo', 'Bloqueo y esquiva', 2.1, block, CAM34, ''),
         ('13_onda', 'Onda de energía', 3.5, blast, ((-10.8, -8.2, 2.7), (0, -1.5, 1.6), 55), 'dark'), ('14_poder', 'Aumento de poder', 3.1, power, ((4.6, -10.2, 2.0), (0, 0, 1.85), 60), 'dark'),
         ('15_derribo', 'Golpe, caída y levantarse', 3.4, knock, ((10.4, -6.2, 3.4), (0, .45, 1.15), 60), ''), ('16_victoria', 'Victoria', 2.2, victory, ((3.6, -10.4, 2.4), (0, 0, 1.85), 62), '')]

# ---------------------------------------------------------------- bake every move to an Action
def bake():
    rig.animation_data_create()
    for name, label, dur, fn, cam, mode in MOVES:
        act = bpy.data.actions.new(name); act.use_fake_user = True; rig.animation_data.action = act
        for f in range(int(dur * FPS)):
            apply(*solve(fn(f / FPS)))
            for n in ORDER:
                pb = rig.pose.bones[n]; pb.keyframe_insert('rotation_quaternion', frame=f + 1); pb.keyframe_insert('location', frame=f + 1)
        rig.animation_data.action = None; tr = rig.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, act); tr.mute = True
        print('baked', name, flush=True)
    rig.animation_data.action = bpy.data.actions['01_reposo']; scene.frame_start, scene.frame_end = 1, int(MOVES[0][2] * FPS)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(GOLD, 'fighter_gold_animated.blend'))
    try:
        for tr in rig.animation_data.nla_tracks: tr.mute = False
        rig.animation_data.action = None
        bpy.ops.export_scene.gltf(filepath=os.path.join(GOLD, 'fighter_gold_animated.glb'), export_format='GLB', export_animation_mode='ACTIONS', use_visible=True); print('glb ok')
    except Exception as e: print('glb skipped', e)

# ---------------------------------------------------------------- effects
def emis(name, rgb, strength, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = strength
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    else: nt.links.new(e.outputs[0], out.inputs[0])
    return m
def mobj(name, build, m, shadow=False):
    me = bpy.data.meshes.new(name); b = bmesh.new(); build(b); b.to_mesh(me); b.free(); me.materials.append(m); o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.visible_shadow = shadow; o.hide_render = True; return o
ico = lambda r, sub=3: (lambda b: bmesh.ops.create_icosphere(b, subdivisions=sub, radius=r))
cube = lambda b: bmesh.ops.create_cube(b, size=1)
def make_fx():
    F = {}
    F['ball'] = mobj('ball', ico(1, 2), emis('ball', (.45, .8, 1), 1.6)); F['ballglow'] = mobj('ballglow', ico(1, 2), emis('bg', (.02, .25, 1), 1.0, .4))
    F['beam'] = mobj('beam', lambda b: bmesh.ops.create_cone(b, cap_ends=True, radius1=1, radius2=1, depth=1, segments=14), emis('beam', (.01, .22, 1), 1.0, .6))
    F['core'] = mobj('core', lambda b: bmesh.ops.create_cone(b, cap_ends=True, radius1=1, radius2=1, depth=1, segments=14), emis('core', (.65, .92, 1), 1.4))
    F['tip'] = mobj('tip', ico(1, 1), emis('tip', (.1, .5, 1), 1.3, .7))
    spike = lambda b: bmesh.ops.create_cone(b, cap_ends=False, radius1=1, radius2=0, depth=1, segments=4)
    F['aura'] = [mobj(f'aura{i}', spike, emis(f'au{i}', (1, .62, .05) if i % 3 else (1, .9, .35), 1.1, .34)) for i in range(34)]
    F['bolt'] = [mobj(f'bolt{i}', cube, emis(f'bo{i}', (.55, .8, 1), 8)) for i in range(14)]
    F['star'] = [mobj(f'star{i}', spike, emis(f'st{i}', (1, .93, .5), 4)) for i in range(9)]
    F['streak'] = [mobj(f'streak{i}', cube, emis(f'sk{i}', (.9, .95, 1), 1.0, .55)) for i in range(16)]
    cm = bpy.data.materials.new('cloud'); cm.use_nodes = True; bs = cm.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (.85, .88, .95, 1); bs.inputs['Roughness'].default_value = 1
    def cloud(b):
        rnd = random.Random(len(bpy.data.objects))
        for k in range(5):
            r = bmesh.ops.create_cube(b, size=1)['verts']; sx = rnd.uniform(.7, 1.3)
            bmesh.ops.scale(b, vec=(sx, sx * .8, sx * .5), verts=r); bmesh.ops.translate(b, vec=(rnd.uniform(-.9, .9), rnd.uniform(-.7, .7), rnd.uniform(-.15, .25)), verts=r)
    F['cloud'] = [mobj(f'cloud{i}', cloud, cm) for i in range(10)]
    F['dust'] = [mobj(f'dust{i}', cube, emis(f'du{i}', (.55, .6, .72), .8, .55)) for i in range(18)]
    return F
def hand_pos(A, H, s): return H[f'Hand.{s}'] + A[f'Hand.{s}'] @ Vector((0, 0, -.22))
def foot_pos(A, H, s): return H[f'Foot.{s}'] + A[f'Foot.{s}'] @ Vector((0, -.3, -.2))
def put(o, loc, scale, rot=(0, 0, 0)): o.hide_render = False; o.location = loc; o.scale = scale; o.rotation_euler = rot
def fx_frame(F, P, A, H, t, mode, prev):
    for v in F.values():
        for o in (v if isinstance(v, list) else [v]): o.hide_render = True
    rnd = random.Random(int(t * FPS) * 7 + 3)
    for o in parts:
        if o.name.startswith('Palm_'): o.hide_render = not P.get('palms', 0) > .5
        elif o.name.startswith(('Fist_', 'FingerLines_')): o.hide_render = P.get('palms', 0) > .5
        elif o.name.endswith('_Yell'): o.hide_render = P.get('mouth') != 'yell'
        elif o.name in ('Mouth', 'Teeth', 'Tongue'): o.hide_render = P.get('mouth') == 'yell'
    mid = (hand_pos(A, H, 'L') + hand_pos(A, H, 'R')) / 2
    c = P.get('charge', 0)
    if c > .03:
        r = .07 + .27 * c + .02 * S(50 * t); put(F['ball'], mid, (r,) * 3, (t * 7, t * 5, 0)); put(F['ballglow'], mid, (r * 1.55,) * 3, (-t * 6, t * 4, 0))
        for i, o in enumerate(F['streak'][:10]):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(); k = 1 - (t * 2.3 + i * .137) % 1
            o.hide_render = False; o.location = mid + d * (r + .9 * k); o.scale = (.018, .018, .22); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    b = P.get('beam', 0)
    if b > 0:
        fade = P.get('beamfade', 1); L = 9 * b; start = mid + Vector((0, -.15, 0)); r = (.34 + .03 * S(70 * t)) * fade
        for o, rr in ((F['beam'], r), (F['core'], r * .55)): put(o, start + Vector((0, -L / 2, 0)), (rr, rr, L), (math.pi / 2, 0, 0))
        put(F['ball'], start, (r * 1.25,) * 3, (t * 9, t * 7, 0)); put(F['ballglow'], start, (r * 2,) * 3, (-t * 8, 0, 0)); put(F['tip'], start + Vector((0, -L, 0)), (r * 1.9,) * 3, (t * 11, t * 13, 0))
    a = P.get('aura', 0)
    if mode == 'aura_light' and .45 < t: a = .5 * min(1, (t - .45) / .3)
    if a > .02:
        base = H['Hips'].z - 1.2
        for i, o in enumerate(F['aura']):
            ang = i / len(F['aura']) * 2 * math.pi + rnd.uniform(-.1, .1); k = (t * 1.7 + i * .618) % 1
            rad = .95 + .16 * (i % 3) - .5 * k; z = max(0, base) + k * 3.1; hgt = (1.1 + 1.3 * rnd.random()) * a * (1 - .45 * k)
            pos = Vector((math.cos(ang) * rad, abs(math.sin(ang)) * rad * .8 + .25, z + hgt / 2))
            put(o, pos, (.27 * a, .20 * a, hgt))
        if a > .6:
            for i, o in enumerate(F['bolt']):
                if i % 2 == 0:
                    p0 = Vector((rnd.uniform(-1.3, 1.3), rnd.uniform(-.7, .5), rnd.uniform(.3, 3.0)))
                    d = Vector((rnd.uniform(-1, 1), 0, rnd.uniform(-1, 1))).normalized(); put(o, p0, (.022, .022, .3), d.to_track_quat('Z', 'Y').to_euler())
                    put(F['bolt'][i + 1], p0 + d * .22 + Vector((.07, 0, -.04)), (.022, .022, .24), (d + Vector((.9, 0, .2))).to_track_quat('Z', 'Y').to_euler())
    hit = P.get('hit', '')
    if hit:
        pt = {'R': lambda: hand_pos(A, H, 'R'), 'L': lambda: hand_pos(A, H, 'L'), 'footR': lambda: foot_pos(A, H, 'R'), 'footL': lambda: foot_pos(A, H, 'L'),
              'guard': lambda: mid + Vector((0, -.25, 0)), 'chest': lambda: H['Torso'] + Vector((0, -.45, .5))}[hit]() + Vector((0, -.22, 0))
        for i, o in enumerate(F['star']):
            ang = i / 9 * 2 * math.pi + t * 3; d = Vector((math.cos(ang), 0, math.sin(ang))); ln = .28 + .2 * (i % 2)
            put(o, pt + d * (.16 + ln / 2), (.055, .02, ln), d.to_track_quat('Z', 'Y').to_euler())
    if mode in ('run', 'sky') or (mode == 'walk'):
        spd = {'walk': 1.6, 'run': 5.5, 'sky': 14}[mode]
        for i, o in enumerate(F['streak']):
            r2 = random.Random(i * 31 + 5); k = (r2.random() + t * spd / 9) % 1; y = -4.5 + 9 * k
            if mode == 'sky':
                x = r2.uniform(-2.8, 2.8); z = r2.uniform(.4, 4.2)
                if abs(x) < .9 and 1.2 < z < 3.2: z += 2.0
                put(o, (x, y, z), (.02, r2.uniform(.5, 1.3), .02))
            else: put(o, (r2.uniform(-2.6, 2.6), y, .012), (.04, .25 + (spd / 9), .012))
    if mode == 'sky':
        for i, o in enumerate(F['cloud']):
            r2 = random.Random(i * 17 + 2); k = (r2.random() + t * .42) % 1
            put(o, (r2.uniform(-7, 4), -16 + 32 * k, r2.uniform(-2.6, -1.0)), (1.25,) * 3)
    if t in prev: pass
    if mode == '' or mode == 'dark':
        land = prev.get('land')
        if land is not None and 0 <= t - land < .5:
            k = (t - land) / .5
            for i, o in enumerate(F['dust']):
                ang = i / 18 * 2 * math.pi; rad = .6 + 1.6 * (1 - (1 - k) ** 2); s = .17 * (1 - k) + .02
                put(o, (math.cos(ang) * rad, P.get('y', 0) + math.sin(ang) * rad * .8, .08 + .25 * k * (i % 3) / 2), (s, s, s), (i, i * 2, k * 3))
LAND = {'04_salto': 1.55, '08_gancho': 1.3, '11_patada_voladora': 1.53, '15_derribo': 1.02, '16_victoria': .85}

# ---------------------------------------------------------------- render
def labelled(src, dst, label, sky, dark):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(src).convert('RGBA'); W, Hh = im.size
    y, x = np.mgrid[0:Hh, 0:W].astype('float32'); y /= Hh; x /= W
    top, bot = ((40, 110, 215), (190, 225, 255)) if sky else (((8, 10, 26), (40, 46, 82)) if dark else ((28, 40, 82), (120, 152, 204)))
    bg = np.array(top, 'float32') + (np.array(bot, 'float32') - np.array(top, 'float32')) * np.clip(y * 1.15, 0, 1)[..., None]
    glow = np.exp(-(((x - .5) / .34) ** 2 + ((y - .46) / .30) ** 2))[..., None]
    if not dark: bg += (np.array((200, 222, 255), 'float32') - bg) * glow * .5
    out = Image.fromarray(np.clip(bg, 0, 255).astype('uint8'), 'RGB').convert('RGBA'); out.alpha_composite(im)
    d = ImageDraw.Draw(out); fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(Hh * .044))
    d.text((W / 2, Hh * .945), label.upper(), font=fnt, fill='white', anchor='mm', stroke_width=max(2, int(Hh * .006)), stroke_fill=(10, 12, 30))
    out.convert('RGB').save(dst)

def render(preview=False):
    cam = setup_studio(scene, coll); F = make_fx()
    scene.render.resolution_x, scene.render.resolution_y = (400, 500) if preview else (int(os.environ.get('W', 720)), int(os.environ.get('H', 900)))
    scene.cycles.samples = 8 if preview else int(os.environ.get('SAMPLES', 14)); scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 4; scene.cycles.transparent_max_bounces = 16; scene.render.image_settings.compression = 15
    floor = [bpy.data.objects[n] for n in ('Floor', 'Podium')]
    pod = bpy.data.objects['Podium']; pod.hide_render = True
    only = os.environ.get('ONLY', ''); sheet = []
    for name, label, dur, fn, (loc, tgt, lens), mode in MOVES:
        if only and name[:2] not in only.split(','): continue
        aim(cam, loc, tgt, lens); floor[0].hide_render = mode == 'sky'
        n = int(dur * FPS); fd = os.path.join(OUT, '_frames', name); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
        frames = [int(n * k) for k in (.2, .45, .72)] if preview else range(n)
        if preview and os.environ.get('AT'): frames = [min(n - 1, int(float(v) * FPS)) for v in os.environ['AT'].split(',')]
        for f in frames:
            t = f / FPS; P = fn(t); A, H = solve(P); apply(A, H); fx_frame(F, P, A, H, t, mode, {'land': LAND.get(name)})
            raw = os.path.join(fd, 'raw.png'); scene.render.filepath = raw; bpy.ops.render.render(write_still=True)
            dst = os.path.join(fd, f'f_{f:04d}.png'); labelled(raw, dst, label, mode == 'sky', mode == 'dark'); os.remove(raw)
            if preview: sheet.append(dst)
        if not preview:
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(fd, 'f_%04d.png'), '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', os.path.join(OUT, name + '.mp4')], check=True)
        print('done', name, flush=True)
    if preview:
        from PIL import Image
        ims = [Image.open(p) for p in sheet]; W, Hh = ims[0].size; cols = 6; rows = (len(ims) + cols - 1) // cols
        s = Image.new('RGB', (W * cols, Hh * rows))
        for i, im in enumerate(ims): s.paste(im, ((i % cols) * W, (i // cols) * Hh))
        s.save(os.path.join(OUT, 'preview.png'))
    else:
        lst = os.path.join(OUT, '_list.txt'); open(lst, 'w').write(''.join(f"file '{m[0]}.mp4'\n" for m in MOVES if os.path.exists(os.path.join(OUT, m[0] + '.mp4'))))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', os.path.join(GOLD, 'todos_los_movimientos.mp4')], check=True); os.remove(lst); print('ALL DONE')

if '--bake' in sys.argv: bake()
if '--preview' in sys.argv: render(True)
elif '--render' in sys.argv: render(False)
