"""IN THIS FIGHT - shot list cut to the narration, and the renderer. Any frame renders on its own.
  python3 film.py --res 1080x1920 --samples 32 --shots 0-9 --out out       (resumable; composites each frame)
  python3 film.py --list                                                   shot table"""
import os, sys, math, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); CINE = os.path.join(ROOT, 'cinematic'); PINKD = os.path.join(ROOT, 'pink')
ap = argparse.ArgumentParser(); ap.add_argument('--res', default='1080x1920'); ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--shots'); ap.add_argument('--frames'); ap.add_argument('--out', default='out'); ap.add_argument('--list', action='store_true'); ap.add_argument('--keep-exr', action='store_true')
args = ap.parse_args(); OUT = os.path.join(HERE, args.out); FPS = 24; DUR = 131.95; N = int(round(DUR * FPS))
sys.path.insert(0, CINE); sys.path.insert(0, PINKD); sys.path.insert(0, HERE)
_argv, sys.argv = sys.argv, sys.argv[:1]
import bpy
from mathutils import Vector, Quaternion, Matrix, noise
import moves as M, stage as X, director as D
os.environ['PINK_APPEND'] = '1'
import anim as K
import arena as AR
import chars as CH
import numpy as np
sys.argv = _argv
S, C, PI = math.sin, math.cos, math.pi
V = Vector; lin, ramp, clamp, mul = D.lin, M.ramp, M.clamp, X.mul
GOLD, GOLD_HI, BLUE, BLUE_HI, WHITE = X.GOLD, X.GOLD_HI, X.BLUE, X.BLUE_HI, X.WHITE
PINK, PINK_HI, PURPLE = (1.0, .05, .40), (1.0, .42, .80), (.38, .04, .95)
scene = bpy.context.scene; grig = M.rig; prig = K.rig; grig.animation_data_clear()

# ================================================================ characters and world
gold_objs = list(M.parts)
pink_objs = [o for o in scene.objects if o.type == 'MESH' and o not in gold_objs]
world = AR.World()
_hc = gold_objs[0].users_collection[0]
for o in [o for o in gold_objs if o.name.startswith(('Hair_', 'Mouth', 'Teeth', 'Tongue', 'Brow_'))]: gold_objs.remove(o); bpy.data.objects.remove(o)
gold_objs.append(CH.mane(grig, _hc))
face = CH.Face(grig, _hc, gold_objs)
M.parts[:] = list(gold_objs)
CH.fatten(pink_objs); voice = CH.Voice()
for objs, key in ((gold_objs, 'gold'), (pink_objs, 'pink')):
    for o in objs:
        for m in o.data.materials: AR.add_erase(m, key)
for o in gold_objs:
    if o.animation_data:
        for d in list(o.animation_data.drivers): o.animation_data.drivers.remove(d)
if grig.animation_data:
    for d in list(grig.animation_data.drivers):
        if d.data_path.startswith(('pose.bones["Brow', 'pose.bones["Eye')): grig.animation_data.drivers.remove(d)
X.FOG = AR.HAZE; fx = X.FX(None)
for pool, col in ((fx.debris, (.34, .13, .05)), (fx.dust, (.56, .36, .19))):      # sandstone rubble, never black blocks
    mat = CH._mat('Sand_' + pool.name, col, .9, .06)
    for me in pool.meshes: me.materials[0] = mat

# the crystal that keeps the pink one alive
crm = AR.surf('Crystal', AR.flat((.35, .02, .9), .2), rough=.08, key='pink', haze=False)
for n in crm.node_tree.nodes:
    if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Color'].default_value = (.55, .1, 1, 1); n.inputs['Emission Strength'].default_value = 2.2
def _octa(b):
    import bmesh
    bmesh.ops.create_icosphere(b, subdivisions=1, radius=1)
    for v in b.verts: v.co.z *= 1.6
crystal = AR.obj('Crystal', AR.bm_mesh('CrystalMesh', _octa, crm), AR.coll('CHARACTERS_EXTRA'), scale=(.085, .065, .085))

# ================================================================ choreography vocabulary
def const(P): return lambda u: dict(P)
def mv(fn, off=0.0, rate=1.0): return lambda u: dict(fn(max(0.0, off + u * rate)))
def at(v): return v if callable(v) else (lambda u: V(v))
def go(a, b, d, ease=True):
    a, b = V(a), V(b)
    def f(u):
        k = clamp(u / d)
        if ease: k = k * k * (3 - 2 * k)
        return a.lerp(b, k)
    return f
def arc(a, b, d, h):
    f = go(a, b, d, False); return lambda u: f(u) + V((0, 0, h * S(PI * clamp(u / d))))
def snap_seq(mix, poses, step, start=None):
    """hold each pose for `step` s, snapping fast into it"""
    def f(u):
        i = int(u / step); k = min(1.0, (u - i * step) / (step * .34)); a = poses[(i - 1) % len(poses)] if i or start is None else start; return mix(a, poses[i % len(poses)], k)
    return f
def air(P, z=None): return M.pose(P, free=1.0, air=0.0, flat=0.0)
GJR, GJL, GKICK, GBLOCK, GHIT, GG = M.JAB_R, M.JAB_L, M.KICK, M.BLOCK, M.HITP, M.G
PJR = K.pose(K.PH, y=0.0, stretchR=1.1); PJL = K.pose(K.mirror(K.PH), y=0.0, stretchL=1.1)
gX = lambda extra=None, base=None: const(M.pose(base or M.G, extra or {}))
g_exchange = lambda phase=0, aerial=False: snap_seq(M.mix, [air(p) if aerial else p for p in ([GJR, GBLOCK, GJL, GKICK, GJR, GJL] if not phase else [GJL, GJR, GKICK, GBLOCK, GJL, GJR])], .13)
p_exchange = lambda phase=0, aerial=False: snap_seq(K.mix, [air(p) if aerial else p for p in ([K.BLK, PJL, K.BLK, PJR, K.HH, PJL] if not phase else [PJR, K.BLK, PJL, K.HH, PJR, K.BLK])], .13)
def gch(P, pos, yaw): p = at(pos); y = yaw if callable(yaw) else (lambda u: yaw); return lambda u: (P(u), p(u), y(u))
pch = gch

def view(tgt, h, az, el=4.0, lens=50, roll=0.0):
    """camera that sees `h` world units from top to bottom of the vertical frame"""
    tgt = V(tgt); h = h * (1.0 + .28 * clamp((h - 2.6) / 2.0)); d = h / 2 / (18.0 / lens); a, e = math.radians(az), math.radians(el)
    p = tgt + V((S(a) * C(e), -C(a) * C(e), S(e))) * d
    floor = max(.22, AR.ground_z(p.x, p.y) + .35) if p.z < 100 else p.z
    p.z = max(p.z, floor)
    return p, tgt, lens, roll
def cam(tgt, h, az, el=4.0, lens=50, roll=0.0):
    """each argument may be a constant, a (from, to) pair eased over the shot, or a function of u"""
    def make(d):
        def arg(v):
            if callable(v): return v
            if isinstance(v, list):
                a, b = v; e = lambda u: (lambda k: k * k * (3 - 2 * k) * .7 + k * .3)(clamp(u / d))
                if isinstance(a, tuple): return lambda u: V(a).lerp(V(b), e(u))
                return lambda u: a + (b - a) * e(u)
            return lambda u: v
        fs = [arg(v) for v in (tgt, h, az, el, lens, roll)]
        return lambda u: view(*[f(u) for f in fs])
    make.factory = True; return make

# ================================================================ effects shortcuts
def E_impact(t0, where, col=GOLD_HI, size=1.0, seed=3):
    def f(c):
        a = c.u - t0
        if 0 <= a < .34: fx.impact(where(c) if callable(where) else V(where), a, size, col, seed)
    return f
def E_ring(t0, where, col, rmax=5.0, speed=1.0, ground=True, alpha=1.0):
    def f(c): fx.shockwave(where(c) if callable(where) else V(where), c.u - t0, rmax, col, speed, ground=ground, alpha=alpha)
    return f
def E_boom(t0, where, radius, col=PURPLE, hi=PINK_HI, seed=2):
    def f(c): fx.explosion(where(c) if callable(where) else V(where), c.u - t0, radius, col, hi, seed)
    return f
def E_aura(who, amt, col=None, h=3.4, wide=1.0, close=False):
    def f(c):
        x = c.g if who == 'g' else c.p
        k = amt(c.u) if callable(amt) else amt
        fx.aura(x.chest, c.t + (0 if who == 'g' else 3), k, col or (GOLD if who == 'g' else PINK), h, wide, close=close)
        fx.arcs(x.chest, c.t + (0 if who == 'g' else 1.7), 5 * k, 1.0, 1.4, GOLD_HI if who == 'g' else PINK_HI)
    return f
def E_trail(who, col, hi, r=.45, dirn=None, n=6, back=.5):
    def f(c):
        x = c.g if who == 'g' else c.p; d = V(dirn) if dirn is not None else x.fwd
        fx.trail([x.chest - d * (i * back) for i in range(n)], r, col, hi, .7)
    return f
def E_wind(who, vel):
    def f(c): fx.wind((c.g if who == 'g' else c.p).chest, V(vel), c.t, 40)
    return f
def E_punches(col=GOLD_HI, every=.13, size=.55, offset=.05):
    """sparks every time a blow lands between the two"""
    def f(c):
        i = int((c.u - offset) / every); a = c.u - offset - i * every
        if i < 0 or not c.g or not c.p: return
        rnd = random.Random(i * 31 + 5); who = c.g if i % 2 == 0 else c.p; other = c.p if i % 2 == 0 else c.g
        pt = who.hand('R' if (i // 2) % 2 == 0 else 'L').lerp(other.chest, .35) + V((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(-.2, .5)))
        fx.impact(pt, a, size * rnd.uniform(.8, 1.3), GOLD_HI if i % 2 == 0 else PINK_HI, i + 11)
        for k in range(3):                                   # afterimage streaks of the fists
            h = who.hand('L' if k % 2 else 'R'); fx.segment(fx.tube_soft, h - who.fwd * (.5 + .25 * k) + V((0, 0, rnd.uniform(-.3, .3))), h, .09, mul(GOLD_HI if who is c.g else PINK_HI, 2.0), .5)
    return f
def cubes(center, age, col, n=34, spread=1.6, up=2.0, size=.09, seed=4, alpha=1.0, life=1.6):
    """something 'disappearing': luminous ash and embers that drift up on the wind and fade"""
    if age < 0: return
    rnd = random.Random(seed)
    for i in range(n * 4):
        ph = (age / life * rnd.uniform(.7, 1.4) + rnd.random()) % 1 if age > .2 else age / life * rnd.uniform(.5, 2)
        d = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.6, 1))).normalized() * rnd.uniform(.25, 1.0)
        sz = size * rnd.uniform(.12, .42) * max(0, 1 - ph)
        swirl = V((S(age * 4 + i), C(age * 3.3 + i * 1.7), 0)) * .18 * ph
        fx.mote.get(V(center) + d * spread * ph + swirl + V((ph * ph * .6, 0, up * ph * ph)), (sz, sz, sz * 2.2), (d.y + age, d.x, i), mul(col, rnd.uniform(2.5, 7)), alpha * (1 - ph * .5))
def E_cubes(where, col, t0=0.0, **kw):
    def f(c): cubes(where(c) if callable(where) else V(where), c.u - t0, col, **kw)
    return f
def E_levitate(amt, rise, center=(0, 0, 0)):
    def f(c): fx.levitate(center, c.t, amt, rise(c.u) if callable(rise) else rise)
    return f
def E_cracks(amount, glow=1.0, center=(0, 0, 0), col=GOLD):
    def f(c): fx.cracks(center, amount(c.u) if callable(amount) else amount, glow, c.t, col)
    return f
def E_gather(who, k, r=1.6):
    def f(c):
        x = c.g if who == 'g' else c.p; a = k(c.u) if callable(k) else k; col, hi = (GOLD, GOLD_HI) if who == 'g' else (PINK, PINK_HI)
        fx.orb(x.hands, .1 + .42 * a, c.t + (0 if who == 'g' else 2), col, hi, 1.0, 4); fx.gather(x.hands, c.t, a, r, hi)
    return f
def E_beams(meet, grow=None, width=1.0):
    """both beams; meet(u) in -1 (on gold) .. +1 (on pink)"""
    def f(c):
        a0 = c.g.hands + c.g.fwd * .2; b0 = c.p.hands + c.p.fwd * .2; m = .5 + .5 * meet(c.u); mp = a0.lerp(b0, m)
        g = grow(c.u) if grow else 1.0
        for start, col, hi, off in ((a0, GOLD, GOLD_HI, 0), (b0, PINK, PINK_HI, 5)):
            d = mp - start; fx.beam(start, d, d.length * g, .22 * width, c.t + off, col, hi, 1.0)
        if g > .97:
            fx.orb(mp, .40 * width + .05 * S(c.t * 31), c.t * 1.3, PURPLE, WHITE, .6, 7)
            for i in range(6): fx.lightning(mp, mp + V((C(i * 1.3 + c.t * 7) * 2.6, S(i + c.t * 5), S(i * 1.3 + c.t * 7) * 2.6)), i + int(c.t * 24), .35, .03, PURPLE if i % 2 else GOLD_HI, 8, 7)
            fx.shockwave((mp.x, mp.y, .1), (c.t * 1.7) % .9 / 1.3, 4.5, PINK_HI, 1.2, alpha=.5)
            fx.levitate((mp.x, mp.y, 0), c.t, .7, 1.2)
    return f

def E_memory(t_hit, seed=1):
    """a golden memory is knocked out of his chest, hangs for a moment and shatters"""
    def f(c):
        a = c.u - t_hit
        if a < 0 or not c.g: return
        rnd = random.Random(seed); side = V((-1.3, -.5, 1.5)) + V((rnd.uniform(-.4, .4), rnd.uniform(-.3, .3), rnd.uniform(-.2, .5)))
        k = min(1.0, a / .34); k = 1 - (1 - k) ** 3; pos = c.g.chest + side * k + V((0, -.25, 0))
        if a < .46:
            fx.orb(pos, .17 + .03 * S(a * 40), c.t, GOLD, WHITE, 1.3, 3)
            fx.trail([c.g.chest.lerp(pos, 1 - i / 6) for i in range(7)], .07, GOLD, GOLD_HI, .8)
        else:
            if a < .6: fx.impact(pos, a - .46, .8, GOLD_HI, seed + 5)
            cubes(pos, a - .46, (1.0, .72, .2), 26, 1.5, .5, .15, seed, life=.9)
    return f
def beat(t0, name, cam_, gp, pp, hits, **kw):
    """one burst of the villain's combo: he strikes, the hero reels, a memory tears loose"""
    def gpose(u):
        k = 0.0
        for h in hits: k = max(k, clamp((u - h + .04) / .05) * (1 - clamp((u - h - .22) / .2)))
        return M.mix(air(GG) if kw.get('aerial') else GBLOCK, air(GHIT) if kw.get('aerial') else GHIT, k)
    def ppose(u):
        P = K.pose(K.PW if hasattr(K, 'PW') else K.G, y=0.0)
        for i, h in enumerate(hits):
            if u >= h - .14: P = K.mix(P, K.pose(K.PH if i % 2 == 0 else K.mirror(K.PH), y=0.0, **({'fist_bigR': 1.8, 'stretchR': 1.2} if i % 2 == 0 else {'fist_bigL': 1.8, 'stretchL': 1.2})), clamp((u - h + .1) / .1))
        return P
    fx_ = []
    for i, h in enumerate(hits): fx_ += [E_impact(h, lambda c: c.g.chest + V((.35, -.35, .2)), PINK_HI, 1.5, 20 + i), E_memory(h + .04, int(t0 * 10) + i)]
    extra = kw.pop('fx_', []); kw.pop('aerial', None)
    shot(t0, name, cam_, gch(gpose, gp, YG), pch(ppose, pp, YP), fx_ + extra, shake_at=(hits[0], .15), hitstop=(hits[0] + .03, .08), **kw)

# ================================================================ shots
SHOTS = []
def shot(t0, name, cam_, g=None, p=None, fx_=(), **kw):
    SHOTS.append(dict(t0=t0, name=name, cam=cam_, g=g, p=p, fx=list(fx_), kw=kw))
L, R = V((-1.15, 0, 0)), V((1.15, 0, 0)); YG, YP = 90, -90        # gold on the left facing +X, pink on the right facing -X
def H(x, z=0.0, y=0.0): return V((x, y, z))
chest = lambda who: (lambda c: (c.g if who == 'g' else c.p).chest)
head = lambda who: (lambda c: (c.g if who == 'g' else c.p).head)
hand = lambda who, s: (lambda c: (c.g if who == 'g' else c.p).hand(s))

# ---------------- hook: 0 - 2.72 "In this fight, the loser disappears."
shot(0.00, 'collision', cam([(0, 0, 3.0), (0, 0, 2.9)], [12.5, 8.0], [14, 6], [5, 2], 34, -4),
     gch(const(air(GJR)), go((-4.6, 0, 1.6), (-.75, 0, 1.7), .15, False), YG), pch(const(air(PJR)), go((4.6, 0, 1.6), (.75, 0, 1.7), .15, False), YP),
     [E_trail('g', GOLD, GOLD_HI, .5), E_trail('p', PINK, PINK_HI, .5), E_impact(.15, (0, -.2, 2.8), WHITE, 2.0), E_ring(.16, (0, 0, 2.8), PINK_HI, 9, 1.0, False, .5), E_ring(.2, (0, 0, .1), GOLD_HI, 11, .9)],
     shake_at=(.15, .2), flash_at=(.15, .22), blast=lambda u: (0, 0, max(0, u - .15) * 22, 1.0), hitstop=(.19, .08))
shot(0.42, 'through the rock', cam([(6.9, 1.8, 1.9), (9.2, 2.6, 2.0)], 6.6, -12, 4, 42, 5),
     gch(const(air(M.FLYBACK)), go((3.2, 1.4, .9), (10.4, 3.1, 1.3), .42, False), YG), None,
     [E_trail('g', GOLD, GOLD_HI, .5, (1, .25, 0)), E_impact(.2, (8.4, 2.6, 2.2), WHITE, 2.2), E_boom(.2, (8.8, 2.8, 1.6), 1.0, GOLD, GOLD_HI)], shake=.14, smash=.20)
shot(0.83, 'behind him', cam((-.3, 0, 2.6), 5.0, [-35, -20], 6, 45, -6),
     gch(const(air(M.FLYBACK)), H(.1, 1.2), YG),
     pch(lambda u: K.pose(K.mirror(K.HH), free=1.0, air=0.0, flat=0.0, g=clamp((u - .06) / .08, .02, 1.0)), H(-1.75, 1.6), YG),
     [E_impact(.04, (-1.7, 0, 2.9), PINK_HI, 1.3, 9), E_impact(.2, (-.6, -.2, 2.7), PINK_HI, 1.4, 4), E_ring(.2, (-.6, 0, 2.7), PINK_HI, 3.0, 1.6, False, .5)], shake=.1, flash=.25)
shot(1.17, 'machine gun', cam((0, 0, 1.75), [4.6, 4.0], [48, 30], 3, 50, 6),
     gch(g_exchange(0), H(-.85), YG), pch(p_exchange(0), H(.85), YP), [E_punches(every=.075, size=.8)], shake=.07)
shot(1.62, 'beams collide', cam((0, 0, 1.8), [7.6, 6.6], 38, 3, 40, -5),
     gch(const(M.FIRE), H(-2.3), YG), pch(const(K.THRUST), H(2.3), YP), [E_beams(lambda u: .25 - u)], shake=.12, flash=.6, split=1.0, exposure=.9)
shot(2.04, 'the hand disappears', cam(lambda u: V((-.55, -.5, 1.85)), [2.5, 1.9], [52, 40], 8, 62),
     gch(const(M.pose(M.STAND, M.armR((-88, -6, 0), (-30, 0, 0)), M.armL((6, -20, 0), (-20, 0, 0)), Head=(22, 0, -20))), H(-.9), 40), None,
     [E_cubes(hand('g', 'R'), GOLD_HI, .02, n=44, spread=1.1, up=1.0, size=.07, life=.8)], fstop=2.0, dark=.55, look=('g', 'R', .25),
     dissolve=lambda c: ('gold', c.g.hand('R'), lin((0, .1), (.65, .62))(c.u)), hush=1)

# ---------------- 2.72 - 8.64 "And if the golden warrior loses, the whole world disappears with him."
shot(2.72, 'golden warrior', cam([(-.2, 0, 1.6), (-.2, 0, 2.0)], [4.6, 3.7], [30, 8], -5, 45),
     gch(mv(M.FN['reposo'] if 'reposo' in M.FN else M.idle), H(0), 8), None, [E_aura('g', lambda u: .4 + u * .4)])
shot(3.90, 'he gets hit', cam((0, 0, 1.6), 5.0, [-52, -38], 2, 48, 4),
     gch(lambda u: M.mix(GBLOCK, GHIT, clamp((u - .45) / .1)), go((-.6, 0, 0), (-1.7, 0, 0), 1.3), YG),
     pch(lambda u: K.mix(K.PW, K.pose(K.PH, y=0.0), clamp((u - .32) / .12)), go((1.3, 0, 0), (.1, 0, 0), .5), YP),
     [E_impact(.45, chest('g'), PINK_HI, 1.6), E_ring(.48, (-1, 0, .1), PINK_HI, 4.0, 1.2)], shake_at=(.45, .14))
shot(5.20, 'the canyon', cam([(0, 8, 4.0), (0, 10, 5.0)], [24, 28], [28, 12], [10, 7], 30), gch(const(M.G), L, YG), pch(const(K.G), R, YP), [],
     erase=lambda u: .2 + .2 * ramp(u, 0, .9), voidk=lambda u: .2 * ramp(u, .2, .9), dark=.2)
shot(6.10, 'the whole world', cam([(0, 4, 3.0), (0, 6, 8.0)], [14, 26], [0, -14], [12, 6], 30), gch(const(M.G), L, YG), pch(const(K.G), R, YP), [],
     erase=lambda u: .2 + .22 * ramp(u, 0, .8), voidk=lambda u: .4 * ramp(u, 0, .8), dark=.45)
shot(6.95, 'charge', cam((0, 0, 1.5), 5.4, [62, 48], 2, 40, -8),
     gch(const(M.DASH), go((-6, 0, 0), (-1.6, 0, .5), .75, False), YG), pch(const(K.LUNGE), go((6, 0, 0), (1.6, 0, .5), .75, False), YP),
     [E_trail('g', GOLD, GOLD_HI, .55), E_trail('p', PINK, PINK_HI, .55), E_wind('g', (30, 0, 0))])
shot(7.70, 'mid-air clash', cam((0, 0, 3.0), [6.2, 8.6], [-10, 25], -6, 38, 6),
     gch(const(air(GJR)), go((-.75, 0, 1.6), (-1.0, 0, 1.8), .9), YG), pch(const(air(PJR)), go((.75, 0, 1.6), (1.0, 0, 1.8), .9), YP),
     [E_impact(.02, (0, -.2, 2.9), WHITE, 2.4), E_ring(.03, (0, 0, 2.9), PINK_HI, 7, .9, False, .45), E_ring(.12, (0, 0, .1), GOLD_HI, 9, .8), E_punches(size=.7, offset=.3, every=.1)], shake_at=(0, .18), flash_at=(0, .55))

# ---------------- 8.64 - 14.48 "I'm going to erase everything." / "You'll have to erase me first."
shot(8.64, 'pink grin', cam(lambda u: V((.95, -.2, 2.55)), [2.5, 1.9], [-42, -28], -2, 70, 7), None,
     pch(mv(K.smirk, .9, 1.2), H(1.1), -35), [E_aura('p', .35, h=3.0, close=True)], fstop=1.8)
shot(9.60, 'he erases the ground', cam([(2.5, 2.0, 1.2), (1.0, 6.0, 2.2)], [8.5, 14], [-24, -6], [9, 17], 36), None,
     pch(mv(K.burst, .9, 1.0), H(1.6), -20), [E_ring(.35, (1.6, 0, .1), PURPLE, 14, .55), E_aura('p', .7)], erase=lambda u: .26 + .27 * ramp(u, .35, 1.6), voidk=lambda u: .28 * ramp(u, .3, 1.5), dark=.35, blast=lambda u: (1.6, 0, max(0, u - .35) * 11, 1.0 - ramp(u, .9, 1.5)), shake_at=(.35, .12))
shot(11.20, 'first me', cam(lambda u: V((-1.0, -.2, 2.5)), [2.4, 1.85], [40, 30], -3, 70, -5),
     gch(const(M.pose(M.POWER, Head=(10, 0, 0))), H(-1.1), 30), None, [E_aura('g', .5, close=True)], fstop=1.8)
shot(12.30, 'he goes', cam(lambda u: V((-2.0 + u * 3.2, 0, 1.5)), 5.2, 28, 3, 40, -6),
     gch(const(M.DASH), go((-5.5, 0, 0), (-.4, 0, .1), .7, False), YG), pch(const(K.G), H(1.3), YP), [E_trail('g', GOLD, GOLD_HI, .55), E_ring(0, (-5, 0, .1), GOLD_HI, 4, 1.4)])
shot(13.00, 'uppercut', cam([(.4, 0, 1.7), (.6, 0, 3.6)], [5.0, 6.6], [-30, -18], -4, 42),
     gch(lambda u: M.mix(M.UP0, M.UP1, clamp((u - .08) / .1)), H(-.15), YG),
     pch(lambda u: dict(K.pose(K.FLYBACK, air=0.0, free=1.0)) if u > .18 else dict(K.G), lambda u: V((1.0 + max(0, u - .18) * 1.6, 0, max(0, u - .18) * 4.4 - max(0, u - .18) ** 2 * 1.2)), YP),
     [E_impact(.18, chest('p'), GOLD_HI, 2.0), E_ring(.2, (1, 0, .1), GOLD_HI, 6, 1.1), E_trail('p', PINK, PINK_HI, .4, (-.35, 0, -1))], shake_at=(.18, .16), flash_at=(.18, .3))

# ---------------- 14.48 - 25.4 the stakes
shot(14.30, 'the horizon', cam([(-17, 30, 7), (-19, 33, 8)], [24, 29], [20, 30], [4, 7], 38), None, None, [], erase=lambda u: .26 + .26 * ramp(u, 0, 1.4), dark=.25, voidk=.2)
shot(15.70, 'what he fights for', cam([(-.9, 0, 1.9), (-.9, 0, 2.0)], [4.6, 3.6], [44, 22], 0, 55), gch(const(M.pose(M.STAND, Head=(-4, 0, 0))), H(-.9), 35), None,
     [E_aura('g', .35), E_wind('g', (14, 0, 0))], erase=lambda u: .3 + .16 * ramp(u, 0, 1.6), voidk=.2, dark=.3, fstop=2.4)
shot(17.35, 'the earth', cam([(0, 8, 2), (0, 14, 6)], [34, 52], [10, -20], [34, 26], 30), gch(const(M.G), L, YG), pch(const(K.G), R, YP), [],
     erase=lambda u: .3 + .25 * ramp(u, .1, 1.7), voidk=lambda u: .28 + .25 * ramp(u, 0, 1.6), dark=.45, town=.8)
shot(19.45, 'only one', cam([(-.4, 0, 1.7), (-.4, 0, 2.3)], [5.6, 4.4], [-62, 34], -7, 40),
     gch(const(M.pose(M.HOVER, air=.7)), H(-.4), 0), None, [E_aura('g', lambda u: .55 + .3 * u), E_cracks(.45, .7, (-.4, 0, 0)), E_levitate(.5, lambda u: .2 + u * .6, (-.4, 0, 0))])
shot(20.85, 'exchange low', cam((0, 0, 1.6), [4.8, 4.2], [-56, -34], -2, 45, -6),
     gch(g_exchange(1), go((-1.1, 0, 0), (-.3, 0, 0), 1.0), YG), pch(p_exchange(1), go((.6, 0, 0), (1.4, 0, 0), 1.0), YP), [E_punches(every=.1)], shake=.05)
shot(21.65, 'exchange air', cam([(0, 0, 3.6), (0, 0, 4.4)], 5.6, [18, 44], -10, 45, 8),
     gch(g_exchange(0, True), go((-.9, 0, 2.0), (-.7, 0, 2.7), .8), YG), pch(p_exchange(0, True), go((.8, 0, 2.0), (1.0, 0, 2.7), .8), YP), [E_punches(every=.08, size=.75), E_ring(.3, (0, 0, .1), GOLD_HI, 8, 1.0)], shake=.07)
shot(22.45, 'eight billion', cam([(0, 14, 5), (0, 16, 7)], [28, 40], [-20, -6], [14, 20], 32), gch(const(M.G), L, YG), pch(const(K.G), R, YP), [], erase=lambda u: .28 + .1 * ramp(u, 0, 1.5), voidk=.15, dark=.15)
shot(23.95, 'two fists', cam(lambda u: V((0, -.3, 1.65)), [2.9, 2.3], [6, -6], 3, 62),
     gch(lambda u: M.mix(M.pose(M.STAND, M.armL((-20, -14, 0), (-110, 0, 0)), M.armR((-20, 14, 0), (-110, 0, 0))), M.pose(M.STAND, M.armL((-88, -8, 0), (-6, 0, 0)), M.armR((-88, 8, 0), (-6, 0, 0)), Torso=(8, 0, 0)), clamp((u - .62) / .12)), H(0), 0), None,
     [E_gather('g', lambda u: .12 * ramp(u, 0, .5), 1.0), E_impact(.74, lambda c: c.g.hands + V((0, .3, -.4)), GOLD_HI, .7)], shake_at=(.74, .16), flash_at=(.74, .2), fstop=2.2, exposure=.75)

# ---------------- 25.4 - 34.6 "There's just one problem. His enemy cannot be broken." / "Cut me, burn me..."
shot(25.40, 'one problem', cam(lambda u: V((1.2, -.2, 2.6)), [3.2, 2.2], [-12, -22], [0, -6], 65),
     None, pch(mv(K.glare, .5, 1.0), H(1.2), -8), [E_cubes((1.2, -.5, .4), GOLD_HI, 0, n=14, spread=1.8, up=.6, size=.04)], fstop=2.0, dark=.3)
shot(27.05, 'arm blown off', cam((.6, 0, 1.9), [5.4, 4.6], [-40, -28], 2, 45, 7),
     gch(const(M.FIRE), H(-2.2), YG), pch(lambda u: dict(K.pose(K.HIT, growR=1.0 if u < .42 else .001, y=0.0)) if u > .34 else dict(K.G), H(1.3), YP),
     [lambda c: fx.projectile(c.g.hands.lerp(c.p.chest, clamp(c.u / .38)), c.p.chest - c.g.hands, .3, c.t, GOLD, GOLD_HI) if c.u < .38 else None,
      E_boom(.38, lambda c: c.p.chest + V((0, -.4, .1)), .75, PINK, PINK_HI, 5), E_cubes(chest('p'), PINK, .42, n=60, spread=2.6, up=-.8, size=.14, life=1.2)], shake_at=(.38, .18), flash_at=(.38, .4))
shot(28.20, 'it grows back', cam(lambda u: V((.95, -.35, 1.75)), [3.6, 2.8], [-34, -14], 4, 55),
     None, pch(mv(K.regen, .75, .75), H(1.1), -18), [E_cubes(lambda c: c.p.H['UpperArm.R'], PINK_HI, 0, n=46, spread=1.0, up=.2, size=.07, life=.7)], fstop=2.4)
shot(30.10, 'cut me', cam((.3, 0, 1.9), 4.4, [32, 48], 0, 50, -9),
     gch(lambda u: M.mix(M.CHAMBER, M.HIGH_L, clamp((u - .2) / .12)), H(-.7), YG), pch(lambda u: dict(K.pose(K.HIT, y=0.0)) if u > .34 else dict(K.SMIRK, closed=0.0), H(.9), YP),
     [E_impact(.34, head('p'), WHITE, 1.7), lambda c: [fx.segment(fx.tube, (-.2, -.6, 3.6), (1.7, -.6, 1.2), .08, mul(WHITE, 5), 1 - ramp(c.u, .5, .9))] if c.u > .3 else None,
      E_cubes(head('p'), PINK, .36, n=40, spread=2.0, up=.3, size=.11)], shake_at=(.34, .14))
shot(31.30, 'burn me', cam((1.3, 0, 2.0), [6.6, 7.6], [-18, -30], 3, 40), None,
     pch(const(K.pose(K.ROAR, yell=1.0)), H(1.3), -15), [E_boom(.12, (1.3, 0, 1.6), 2.0, PINK, GOLD_HI, 7)], shake_at=(.12, .14), flash_at=(.12, .45))
shot(32.45, 'walks out of the fire', cam([(1.2, -.5, 1.6), (1.1, -1.2, 1.9)], [5.2, 4.0], [-6, -16], -4, 50),
     None, pch(mv(K.smirk, .3, .9), go((1.4, .5, 0), (1.1, -1.0, 0), 1.0), 0),
     [E_aura('p', .5), E_cubes((1.3, .3, 1.2), PINK_HI, 0, n=50, spread=2.4, up=1.6, size=.08)], dark=.25)
shot(33.45, 'I come back', cam(lambda u: V((1.05, -1.3, 2.55)), [2.3, 2.0], [8, -10], -5, 70, 8), None,
     pch(mv(K.smirk, 1.4, 1.0), H(1.1, 0, -1.0), 0), [E_aura('p', .4, close=True)], fstop=1.8)

# ---------------- 34.6 - 47 "every hit the hero takes steals one of his memories"
shot(34.65, 'a hit', cam((-.8, -.1, 2.35), [2.7, 2.3], -30, 3, 55, 8),
     gch(lambda u: M.mix(air(GG), air(GHIT), clamp((u - .1) / .09)), go((-.7, 0, 0), (-1.3, 0, .1), .6), YG), pch(lambda u: K.mix(K.pose(PJL, y=0.0), K.pose(K.mirror(K.PH), y=0.0, fist_bigL=1.5), clamp(u / .1)), H(.8), YP),
     [E_impact(.12, lambda c: c.g.head + V((.35, -.3, 0)), PINK_HI, 1.6), E_cubes(head('g'), GOLD_HI, .14, n=44, spread=2.0, up=1.6, size=.11)], shake_at=(.12, .15), flash_at=(.12, .3),
     dissolve=lambda c: ('gold', c.g.head + V((-.3, 0, .2)), .3 * ramp(c.u, .15, .6)))
shot(35.65, 'long arm', cam((-.3, 0, 1.6), [6.6, 7.4], [6, -10], 3, 40, -5),
     gch(lambda u: M.mix(GBLOCK, GHIT, clamp((u - .42) / .08)), go((-2.4, 0, 0), (-2.4, 0, 0), 1), YG), pch(mv(K.stretch_punch, .2, 1.0), H(1.9), YP),
     [E_impact(.45, chest('g'), PINK_HI, 1.9), E_ring(.45, (-2.4, 0, .1), PINK_HI, 4, 1.3)], shake_at=(.45, .15))
shot(36.65, 'into the ground', cam((-3.4, 0, 1.1), [5.6, 4.8], [28, 40], [22, 30], 45, 6),
     gch(lambda u: dict(air(M.FLYBACK)) if u < .3 else dict(M.LYING), lambda u: V((-2.0 - 1.6 * clamp(u / .3), 0, max(0, 1.8 * (1 - (u / .3) ** 2)) if u < .3 else 0)), YG), None,
     [E_impact(.3, (-3.6, 0, .5), WHITE, 2.0), E_ring(.3, (-3.6, 0, .1), PINK_HI, 7, 1.0), lambda c: fx.dust_puff((-3.6, 0, 0), c.u - .3, 2.0, 44, .7)], shake_at=(.3, .2), crater=(-3.6, 0, 1.9, .3, .3))
beat(37.75, 'the song', cam([(-.6, 0, 1.9), (-.9, 0, 1.9)], [5.2, 4.4], [-34, -20], 3, 45, 7), go((-.7, 0, 0), (-1.2, 0, 0), 1.6), go((.9, 0, 0), (.25, 0, 0), 1.6), [.3, 1.2], dark=.3)
beat(39.65, 'the bike', cam(lambda u: V((-1.0, 0, 3.0)), [5.8, 5.0], [38, 20], -8, 40, -9), go((-.9, 0, 1.4), (-1.5, 0, 1.9), 1.2), go((.7, 0, 1.5), (0, 0, 2.0), 1.2), [.2, .7], aerial=True, dark=.35)
shot(40.85, 'then the big ones', cam((0, 0, 1.7), [5.6, 4.8], [-44, -30], 0, 45, 9),
     gch(lambda u: M.mix(GBLOCK, GHIT, clamp((u - .16) / .08)), H(-.9), YG), pch(p_exchange(0), H(.75), YP), [E_punches(PINK_HI, .11, .9), E_memory(.18, 61), E_memory(.42, 67)], shake=.08, dark=.4)
beat(41.55, 'his home', cam((-.8, 0, 2.2), [6.4, 5.4], [8, -8], -6, 40, -6), go((-.8, 0, .2), (-1.5, 0, .7), .9), go((.8, 0, .1), (.1, 0, .6), .9), [.18, .66], aerial=True, dark=.42)
beat(42.75, 'his best friend', cam(lambda u: V((-1.2 - u * .3, -.2, 2.2)), [4.8, 3.6], [-58, -30], 2, 50, 10), go((-.9, 0, 0), (-1.9, 0, 0), 1.6), go((.6, 0, 0), (-.5, 0, 0), 1.6), [.2, .62, 1.05], dark=.45)
shot(44.35, 'thrown back', cam([(-1.6, 0, 1.4), (-3.0, 0, 1.4)], 5.2, [-18, -30], 6, 45, -7),
     gch(const(air(M.FLYBACK)), go((-.6, 0, .9), (-4.2, 0, .3), .7, False), YG), pch(const(K.pose(K.PH, y=0.0, stretchR=2.6, fist_bigR=1.6)), H(1.5), YP),
     [E_trail('g', PINK, PINK_HI, .35, (-1, 0, -.2)), E_impact(0, chest('g'), PINK_HI, 1.6)], shake_at=(0, .16), dark=.45)
shot(45.05, 'their faces', cam(lambda u: V((-1.0, -.25, 2.55)), [2.3, 1.75], [30, 14], 2, 72, -4),
     gch(lambda u: M.mix(M.STAND, M.pose(M.STAND, M.armR((-70, -38, 0), (-125, 0, 0)), M.armL((8, -18, 0), (-20, 0, 0)), Torso=(8, 0, 0), Head=(18, 6, 0)), ramp(u, 0, .5)), H(-1.1), 24), None,
     [E_cubes(head('g'), GOLD_HI, .2, n=40, spread=1.2, up=1.0, size=.06)], dark=.55, fstop=1.8, dissolve=lambda c: ('gold', c.g.head + V((.3, -.1, .35)), .18 + .3 * ramp(c.u, .2, 1.7)))

# ---------------- 47 - 66 "the world is already fading" ... "Who am I even fighting for?"
shot(46.95, 'the sky fades', cam([(0, 10, 5), (0, 10, 10)], [20, 27], [-30, -6], [4, -3], 30), gch(const(M.STAND), H(-1.1), 30), None, [],
     erase=lambda u: .36 + .12 * ramp(u, 0, 1.5), voidk=lambda u: .15 + .34 * ramp(u, 0, 1.5), dark=lambda u: .35 + .3 * ramp(u, 0, 1.5))
shot(48.55, 'mountains vanish', cam([(-19, 34, 9), (-19, 34, 8)], [30, 24], [12, 26], [3, 6], 42), None, None, [],
     erase=lambda u: .46 + .22 * ramp(u, .1, 1.4), voidk=.45, dark=.55, fx_world=lambda c: cubes((-19, 33, 9), c.u + .2, PINK_HI, 110, 11, 5, .55, 31, life=2.0))
shot(50.15, 'ridges', cam([(24, 46, 9), (24, 46, 7)], [34, 27], [30, 18], [6, 9], 40), None, None, [], erase=lambda u: .45 + .3 * ramp(u, 0, 1.3), voidk=.45, dark=.6)
shot(51.55, 'plains', cam([(-30, 40, 4), (-34, 46, 5)], [34, 28], [-34, -22], [20, 15], 40), None, None, [], erase=lambda u: .42 + .34 * ramp(u, 0, 1.0), voidk=.5, dark=.6)
shot(52.75, 'he stands alone', cam((-1.3, 0, 2.0), [5.6, 9.0], [34, 10], [4, 12], 36), gch(const(M.pose(M.STAND, Head=(14, 0, 0))), H(-1.3), 24), None, [E_wind('g', (9, 0, 0))],
     erase=lambda u: .42 + .2 * ramp(u, 0, 1.7), voidk=.5, dark=.65)
shot(54.65, 'dragged', cam(lambda u: V((-2.6 + u * 1.5, 0, .9)), [5.4, 4.8], [-20, -8], 14, 40, -8),
     gch(const(M.pose(M.LYING, free=0.0)), go((-4.2, 0, 0), (-1.4, 0, 0), 1.35), -YG), pch(const(K.pose(K.PH, y=0.0, stretchR=3.0, fist_bigR=1.8, Torso=(34, 0, 20))), go((1.0, 0, 0), (2.4, 0, 0), 1.35), YP),
     [lambda c: [fx.dust_puff(c.g.chest * V((1, 1, 0)) if False else V((c.g.chest.x - .3 * i, 0, 0)), (c.u * 2 + i * .17) % .7, .9, 14, .7, i) for i in range(3)], E_cubes(chest('g'), GOLD_HI, 0, n=30, spread=1.6, up=1.0)], shake=.05, dark=.75, voidk=.5, erase=.45)
shot(56.05, 'give up', cam(lambda u: V((1.0, -.5, 2.45)), [3.4, 2.7], [-30, -16], [-12, -8], 55, 9),
     None, pch(const(K.pose(K.SMIRK, closed=0.0, Head=(30, 0, 0), Torso=(16, 0, 0), lids=.5)), H(1.0), -14), [E_aura('p', .55, h=3.2, close=True)], dark=.8, voidk=.5, erase=.45, fstop=2.0)
shot(57.45, 'no one will know', cam([(-2.4, 0, .6), (-2.6, 0, .5)], [5.0, 3.8], [34, 20], [30, 22], 48),
     gch(const(M.LYING), H(-2.6), 40), pch(const(K.G), H(1.4, 0, 2.5), -40), [E_cubes(chest('g'), GOLD_HI, 0, n=34, spread=1.4, up=2.0, size=.06)], dark=.8, voidk=.5, erase=.45,
     dissolve=lambda c: ('gold', c.g.foot('L'), .25 + .3 * ramp(c.u, 0, 1.3)))
shot(58.90, 'alone in the void', cam(lambda u: V((-1.5, .3, .2)), [6.0, 11.0], [0, 18], [68, 74], 45), gch(const(M.LYING), H(-1.5), 15), None,
     [E_cubes((-1.5, 0, .4), GOLD_HI, 0, n=60, spread=2.4, up=3.0, size=.07, life=2.4)], dark=.95, voidk=.75, erase=.6, hush=1)
shot(60.95, 'he is right', cam(lambda u: V((-1.5, -.1, 1.55)), [2.4, 2.0], [12, 4], 6, 72), gch(const(M.pose(M.SIT, Head=(36, 0, 0))), H(-1.5, 0, -1.2), 10), None,
     [E_cubes(head('g'), GOLD_HI, 0, n=24, spread=.9, up=1.0, size=.04)], dark=.9, voidk=.7, erase=.55, fstop=1.6, eyes=.85, look=('g', 'head', -.05))
shot(62.45, 'one more', cam((-1.2, 0, 1.3), 4.6, [-40, -30], 4, 50, 8), gch(lambda u: M.mix(M.SIT, M.pose(M.LYING, y=1.0), clamp((u - .2) / .15)), H(-1.5), YG),
     pch(lambda u: K.mix(K.PW, K.pose(K.HH, y=0.0), clamp((u - .1) / .1)), H(.3), YP), [E_impact(.22, chest('g'), PINK_HI, 1.8), E_cubes(chest('g'), GOLD_HI, .25, n=40, spread=2, up=1)], shake_at=(.22, .15), dark=.85, voidk=.6, erase=.5)
shot(63.15, 'for who', cam([(-1.3, -.4, 1.6), (-1.3, -.4, 1.7)], [3.8, 2.6], [34, 14], [10, 4], 58),
     gch(const(M.pose(M.SIT, M.armL((-78, -10, 0), (-50, 0, 0)), M.armR((-78, 10, 0), (-50, 0, 0)), Head=(26, 0, 0))), H(-1.3, 0, -1.2), 14), None,
     [E_cubes(hand('g', 'L'), GOLD_HI, 0, n=40, spread=1.0, up=1.2, size=.055), E_cubes(hand('g', 'R'), GOLD_HI, .15, n=30, spread=1.0, up=1.2, size=.055)],
     dark=.85, voidk=.6, erase=.5, fstop=2.0, dissolve=lambda c: ('gold', c.g.hand('L'), .2 + .45 * ramp(c.u, 0, 2.6)), hush=1)

# ---------------- 66 - 80 the last memory
shot(66.00, 'then he hears it', cam(lambda u: V((-1.3, -.6, 1.95)), [1.7, 1.25], [4, -4], 2, 85),
     gch(const(M.pose(M.SIT, Head=(20, 0, 0))), H(-1.3, 0, -1.2), 4), None, [], dark=.92, voidk=.6, erase=.5, fstop=1.4, look=('g', 'head', 0.0), eyes=lambda u: .9 - .8 * ramp(u, 1.0, 1.5), hush=1)
shot(68.00, 'a tiny light', cam([(-1.0, -1.0, 2.1), (-1.2, -.8, 2.0)], [4.4, 3.0], [-22, 6], 0, 60),
     gch(const(M.pose(M.SIT, Head=(-14, 0, 6))), H(-1.3, 0, -1.2), 10), None,
     [lambda c: (lambda p: [fx.orb(p, .09, c.t, GOLD, GOLD_HI, 1.1, 0), fx.trail([p + V((i * .18, i * .05, i * .1)) for i in range(7)], .09, GOLD, GOLD_HI, .8)])(V((1.6, -1.2, 3.6)).lerp(V((-1.0, -1.5, 2.2)), ramp(c.u, .1, 1.9)))], dark=.92, voidk=.6, erase=.5, fstop=2.0, hush=1)
EYES = M.pose(M.SIT, Head=(-6, 0, 0))
def eyecam(h0, h1, az0, az1): return cam(lambda u: V((-1.3, -.7, 1.92)), [h0, h1], [az0, az1], 0, 100)
shot(70.30, 'the last memory', eyecam(1.9, 1.15, -10, -3), gch(const(EYES), H(-1.3, 0, -1.2), 0), None, [E_cubes((-1.3, -.9, 1.0), GOLD_HI, 0, n=14, spread=1.4, up=1.6, size=.025, life=2.6)],
     dark=.8, voidk=.55, erase=.48, fstop=1.6, look=('g', 'head', -.08), eyes=lambda u: .6 * (1 - ramp(u, .5, 1.6)), reflect=lambda u: ramp(u, 1.0, 2.0), memflash=lambda u: .25 * ramp(u, 1.4, 2.1), hush=1)
shot(72.45, 'coming back?', eyecam(1.15, .98, 4, -4), gch(const(EYES), H(-1.3, 0, -1.2), 0), None, [], dark=.6, voidk=.45, erase=.45, fstop=1.8, look=('g', 'head', -.08),
     reflect=1.0, memflash=lambda u: .25 + .55 * ramp(u, 0, .5) - .45 * ramp(u, 1.7, 2.4), hush=1)
shot(74.90, 'you are', cam(lambda u: V((-1.3, -.8, 1.35)), [2.6, 2.2], [-20, -8], 4, 65), gch(lambda u: M.mix(EYES, M.pose(M.SIT, M.armR((-62, 12, 0), (-108, 0, 0)), Head=(8, 0, 0)), ramp(u, .2, .9)), H(-1.3, 0, -1.2), 0), None,
     [E_gather('g', lambda u: .12 * ramp(u, .6, 1.6), .7)], dark=.75, voidk=.5, erase=.46, fstop=1.8, look=('g', 'head', -.45), reflect=1.0, memflash=lambda u: .3 * (1 - ramp(u, 0, 1.0)), hush=1)
shot(76.50, 'I promised', cam(lambda u: V((-1.3, -.7, 1.75)), [1.9, 1.5], [-8, 4], -3, 80),
     gch(lambda u: M.mix(M.pose(M.SIT, Head=(30, 0, 0)), M.pose(M.SIT, M.armR((-60, 14, 0), (-112, 0, 0)), Head=(-6, 0, 0)), ramp(u, .1, .7)), H(-1.3, 0, -1.2), 0), None,
     [E_cubes((-1.3, -.8, .6), GOLD_HI, 0, n=30, spread=1.6, up=2.4, size=.045)], dark=.85, voidk=.55, erase=.48, fstop=1.6, eyes=lambda u: .7 * (1 - ramp(u, .1, .35)), look=('g', 'head', -.05), gold_k=lambda u: .2 * ramp(u, .8, 2.1))
shot(78.62, 'I PROMISED', cam([(-1.0, 0, 1.6), (-1.0, 0, 2.2)], [3.0, 6.2], [8, -12], [-2, -8], 45, 6),
     gch(mv(lambda t: M.mix(M.CROUCH, M.ROAR, ramp(t, 0, .22))), H(-1.0), 0), None,
     [E_aura('g', lambda u: .5 + .9 * ramp(u, 0, .5), h=4.2, wide=1.4), E_ring(.05, (-1, 0, .1), GOLD_HI, 16, .75), E_ring(.4, (-1, 0, .1), GOLD_HI, 12, .8), E_cracks(lambda u: ramp(u, 0, .7), 1.3, (-1, 0, 0)), E_impact(.03, chest('g'), GOLD_HI, 2.6)],
     shake=.12, flash_at=(0, .8), gold_k=lambda u: .2 + .6 * ramp(u, 0, 1.0), dark=lambda u: .7 - .6 * ramp(u, 0, 1.0), voidk=lambda u: .5 - .32 * ramp(u, .2, 1.5), erase=.42,
     blast=lambda u: (-1, 0, u * 14, 1.0 - ramp(u, 1.0, 1.5)), gale=lambda u: ramp(u, 0, .3), crater=(-1, 0, 2.6, .35, 0.0), hair=1.6)
shot(80.20, 'the ground explodes', cam([(-1, 0, 1.6), (-1, 0, 3.0)], [7.0, 11.0], [-40, -12], [6, 14], 36, -6),
     gch(const(M.pose(M.ROAR, air=.3)), H(-1.0), 10), None,
     [E_aura('g', 1.1, h=4.6, wide=1.6), E_levitate(1.0, lambda u: .3 + u * 2.0, (-1, 0, 0)), E_cracks(1.0, 1.4, (-1, 0, 0)), E_boom(.05, (-4.2, 2.0, .2), 1.3, GOLD, GOLD_HI, 11), E_boom(.3, (2.8, 1.4, .2), 1.1, GOLD, GOLD_HI, 12), E_boom(.55, (-2.0, -3.0, .2), .8, GOLD, GOLD_HI, 13)],
     shake=.12, gold_k=1.0, dark=.1, voidk=.18, erase=.4, gale=1.0, hair=1.6)
shot(81.85, 'the sky turns gold', cam([(-1, 0, 3.2), (-1, 0, 6.5)], [6.0, 12.0], [14, -16], [-20, -28], 30), gch(const(M.pose(M.ROAR, air=.4)), H(-1.0), 0), None,
     [E_aura('g', 1.3, h=5.5, wide=1.5), lambda c: fx.beam((-1, 0, 2.6), (0, 0, 1), 30 * ramp(c.u, 0, .5), .5, c.t, GOLD, GOLD_HI, .9), E_levitate(1.0, 3.6, (-1, 0, 0)), E_ring(.2, (-1, 0, .1), GOLD_HI, 18, .7)],
     shake=.09, gold_k=1.0, dark=0, voidk=.12, erase=.34, gale=.9, hair=1.6)
shot(83.35, 'one memory left', cam([(-1, 0, 1.8), (-1, 0, 2.2)], [4.8, 3.6], [-70, 24], -6, 45),
     gch(mv(lambda t: M.mix(M.ROAR, M.POWER, ramp(t, 0, .6))), H(-1.0), 0), None, [E_aura('g', .9, h=4.0, wide=1.2, close=True), E_levitate(.8, 3.0, (-1, 0, 0)), E_cracks(1.0, 1.0, (-1, 0, 0))],
     gold_k=1.0, voidk=.1, erase=.3, gale=.4, hair=1.6)
shot(84.65, 'faster than light', cam(lambda u: V((-2.0 + u * 6, 0, 1.6)), 5.0, 22, 3, 36, -10),
     gch(const(M.DASH), go((-6, 0, .3), (2.6, 0, .5), .6, False), YG), pch(const(K.G), H(3.6), YP),
     [E_trail('g', GOLD, GOLD_HI, .7, None, 9, .7), E_wind('g', (40, 0, 0)), E_ring(0, (-5, 0, .1), GOLD_HI, 5, 1.5)], gold_k=1.0, voidk=.1, erase=.3, hair=1.6, shake=.06, ghosts=1)
shot(85.25, 'kick', cam((3.4, .2, 1.9), [4.8, 5.4], [-20, -6], -2, 45, 8),
     gch(lambda u: M.mix(air(M.CHAMBER), air(M.FLYKICK), clamp(u / .1)), go((1.4, 0, .5), (2.9, 0, .7), .2), YG), pch(lambda u: dict(K.pose(K.FLYBACK, free=1.0, air=0.0)) if u > .14 else dict(K.BLK), lambda u: V((3.9 + max(0, u - .14) * 6, max(0, u - .14) * 3, .3)), YP),
     [E_impact(.14, chest('p'), GOLD_HI, 2.4), E_ring(.16, (3.8, 0, 2.0), GOLD_HI, 6, 1.0, False, .5), E_trail('p', PINK, PINK_HI, .45, (.9, .45, 0))], shake_at=(.14, .22), flash_at=(.14, .5), gold_k=1.0, erase=.3, voidk=.1, hair=1.6, ghosts=1, hitstop=(.3, .08))
shot(86.20, 'through the mountain', cam((9.0, 2.8, 2.6), [9.0, 10.5], [-16, -30], 6, 40, -5),
     None, pch(const(K.pose(K.FLYBACK, free=1.0, air=0.0)), go((4.6, 1.0, .8), (11.8, 3.8, 1.6), .45, False), YP),
     [E_trail('p', PINK, PINK_HI, .6, (.9, .4, 0)), E_impact(.24, (8.4, 2.5, 2.2), WHITE, 2.6), E_boom(.26, (9.0, 2.8, 1.8), 1.7, GOLD, GOLD_HI, 14), lambda c: fx.dust_puff((9, 2.8, 0), c.u - .3, 3.2, 60, .9)], shake_at=(.24, .2), smash=.24, gold_k=1.0, erase=.3, voidk=.1, hitstop=(.25, .08))
shot(87.45, 'take it from you', cam(lambda u: V((2.6, -.3, 2.55)), [2.4, 1.9], [-36, -22], -3, 70, 9), None,
     pch(const(K.pose(K.ROAR, rage=1.0, yell=0.0, anger=1.0)), H(2.6), -26), [E_aura('p', .7, close=True)], shake=.05, fstop=1.8, gold_k=.6, split=.3, erase=.3)
shot(88.45, 'pink power', cam([(2.6, 0, 1.6), (2.6, 0, 2.4)], [4.4, 6.8], [20, -12], -5, 42), None,
     pch(mv(K.burst, .7, 1.1), H(2.6), -15), [E_aura('p', lambda u: .6 + .7 * ramp(u, 0, .6), h=4.4, wide=1.4), E_ring(.45, (2.6, 0, .1), PINK_HI, 12, .9), E_cracks(.7, 1.1, (2.6, 0, 0), PINK), E_levitate(.8, lambda u: .4 + u * 1.5, (2.6, 0, 0))],
     shake=.09, gold_k=.3, split=.55, erase=.3, gale=.6)

# ---------------- 89.5 - 104.7 every ounce of power
shot(89.50, 'gold charges', cam((-2.3, 0, 1.7), [4.6, 3.6], [-55, 20], 2, 45, -5),
     gch(const(M.CHG), H(-2.3), YG), None, [E_gather('g', lambda u: .35 + .6 * u), E_aura('g', 1.0, close=True), E_levitate(.7, 2.0, (-2.3, 0, 0))], shake=.04, gold_k=.8, split=.5, erase=.3, hair=1.5)
shot(90.65, 'pink charges', cam((2.3, 0, 1.7), [4.6, 3.6], [55, -20], 2, 45, 5),
     None, pch(const(K.pose(K.SIDE, rage=1.0)), H(2.3), YP), [E_gather('p', lambda u: .35 + .6 * u), E_aura('p', 1.0, close=True), E_levitate(.7, 2.0, (2.3, 0, 0))], shake=.04, gold_k=.2, split=.8, erase=.3)
shot(91.80, 'two lights', cam((0, 0, 2.4), [13.5, 12.0], [0, 8], [5, 2], 32),
     gch(const(M.CHG), H(-2.5), YG), pch(const(K.SIDE), H(2.5), YP), [E_gather('g', 1.0, 2.4), E_gather('p', 1.0, 2.4), E_aura('g', .9), E_aura('p', .9), E_cracks(1.0, 1.0)], shake=.05, split=1.0, erase=.3, gale=.6)
shot(93.30, 'fire', cam((0, 0, 1.9), [7.0, 9.0], [34, 22], 3, 36, -6),
     gch(lambda u: M.mix(M.CHG, M.FIRE, clamp(u / .12)), H(-2.5), YG), pch(lambda u: K.mix(K.SIDE, K.THRUST, clamp(u / .12)), H(2.5), YP),
     [E_beams(lambda u: 0.0, lambda u: ramp(u, .08, .45)), E_impact(.42, (0, 0, 1.6), WHITE, 3.0), E_ring(.45, (0, 0, .1), PINK_HI, 16, .8)], shake=.14, flash_at=(.42, .6), split=1.0, erase=.3, gale=.8, blast=lambda u: (0, 0, max(0, u - .4) * 16, 1.0), exposure=.72)
shot(94.75, 'for everyone', cam(lambda u: V((-2.4, -.3, 2.25)), [2.6, 2.1], [52, 38], 2, 60, -7),
     gch(const(M.pose(M.FIRE, mouth='yell')), H(-2.5), YG), pch(const(K.THRUST), H(2.5), YP), [E_beams(lambda u: -.15 * u)], shake=.1, split=1.0, erase=.3, gale=.8, fstop=2.4, exposure=.68, hair=1.2, look=('g', 'head', -.1))
shot(96.05, 'struggle', cam((0, 0, 1.9), [8.0, 7.0], [-34, -16], [3, 9], 36, 6),
     gch(const(M.FIRE), go((-2.5, 0, 0), (-2.9, 0, 0), 1.5), YG), pch(const(K.THRUST), H(2.5), YP), [E_beams(lambda u: -.15 - .3 * ramp(u, 0, 1.4))], shake=.11, split=1.0, erase=lambda u: .3 + .12 * ramp(u, 0, 1.5), voidk=lambda u: .2 * ramp(u, 0, 1.5), gale=1.0, exposure=.72,
     crater=(0, 0, 3.4, .5, .0))
shot(97.65, "can't remember", cam(lambda u: V((-2.9, -.3, 2.45)), [2.2, 1.8], [30, 20], 1, 75),
     gch(const(M.pose(M.FIRE, mouth='yell')), H(-2.9), 70), pch(const(K.THRUST), H(2.5), YP), [E_beams(lambda u: -.5 - .1 * u), E_cubes(head('g'), GOLD_HI, 0, n=54, spread=1.7, up=1.2, size=.075, life=1.0)],
     shake=.09, split=1.0, voidk=.3, erase=.42, fstop=2.0, exposure=.68, look=('g', 'head', -.05), dissolve=lambda c: ('gold', c.g.head + V((-.35, -.1, .2)), .28 + .28 * ramp(c.u, 0, 1.4)))
shot(99.20, 'pushed back', cam((-1.0, 0, 1.6), [7.0, 6.4], [66, 50], 4, 40, -9),
     gch(const(M.FIRE), go((-2.9, 0, 0), (-3.9, 0, 0), 1.1), YG), pch(const(K.THRUST), H(2.5), YP), [E_beams(lambda u: -.6 - .2 * ramp(u, 0, 1.1)), E_cubes(lambda c: c.g.foot('L'), GOLD_HI, 0, n=40, spread=1.5, up=1.0)], shake=.13, split=1.0, voidk=.35, erase=.45, gale=1.0, exposure=.72,
     dissolve=lambda c: ('gold', c.g.foot('L'), .35 + .3 * ramp(c.u, 0, 1.1)))
shot(100.30, 'impossible', cam(lambda u: V((2.4, -.3, 2.5)), [2.8, 2.2], [-46, -34], 0, 62, 8),
     gch(const(M.FIRE), H(-3.9), YG), pch(const(K.pose(K.THRUST, Head=(-20, 0, 0), rage=0.0, yell=1.0, lids=0.0, anger=-.4)), H(2.5), YP), [E_beams(lambda u: -.75)], shake=.08, split=1.0, voidk=.35, erase=.45, fstop=2.4, exposure=.72)
shot(101.55, 'you do not know', cam((-.6, 0, 1.8), [8.4, 7.4], [-12, 30], 7, 36), gch(const(M.FIRE), H(-3.9), YG), pch(const(K.THRUST), H(2.5), YP),
     [E_beams(lambda u: -.75 + .12 * ramp(u, .5, 1.6))], shake=.1, split=1.0, voidk=.35, erase=.45, gale=1.0, exposure=.72)
shot(103.20, 'I do not need to', cam(lambda u: V((-3.9, -.5, 2.3)), [2.2, 1.6], [46, 28], -2, 80),
     gch(const(M.pose(M.FIRE, Head=(8, 0, 0), mouth='')), H(-3.9), 62), None, [E_aura('g', lambda u: .2 + .9 * ramp(u, .5, 1.4), close=True), E_cubes((-3.4, -1.0, 1.4), GOLD_HI, 0, n=30, spread=1.6, up=1.6, size=.04)],
     shake=.02, split=.4, voidk=.35, erase=.45, fstop=1.6, gold_k=lambda u: ramp(u, .6, 1.4), hush=1, look=('g', 'head', -.05))

# ---------------- 104.7 - 113.7 through the blast
def through(u0, u1, a, b): return lambda u: V(a).lerp(V(b), clamp((u - u0) / (u1 - u0)))
def E_part_beam(c):
    """the pink beam splitting around the fighter as he flies up it"""
    tip = c.g.hands + c.g.fwd * .25; src = V((2.2, 0, 2.1))
    d = src - tip; fx.beam(src, -d, d.length, .19, c.t, PINK, PINK_HI, .8)
    for k, off in enumerate((V((0, -.9, .8)), V((0, .9, -.5)), V((0, .5, 1.2)), V((0, -.6, -.7)))):
        p = tip + V((-.7, 0, 0)) + off * .5; q = tip + V((-3.2, 0, 0)) + off * 2.0
        fx.segment(fx.tube_soft, tip, p, .22, mul(PINK, 2.5), .8); fx.segment(fx.tube_soft, p, q, .16, mul(PINK_HI, 2.0), .5); fx.lightning(p, q, k + int(c.t * 24), .25, .025, PINK_HI, 7, 6, False)
    fx.orb(tip, .2, c.t, GOLD, WHITE, .7, 5)
SUPER = M.pose(M.HOVER, M.armR((-94, 0, 0), (-4, 0, 0)), M.armL((34, -30, 0), (-60, 0, 0)), M.legs((10, -8, 0), (30, 0, 0), (-6, 8, 0), (60, 0, 0)), Torso=(28, 0, 14), Head=(-30, 0, -10), air=0.0, mouth='yell')
shot(104.70, 'straight through', cam(lambda u: V((-2.6 + u * 1.9, 0, 2.0)), [5.6, 4.6], [-22, -38], 2, 42, -8),
     gch(const(SUPER), through(0, 1.5, (-3.9, 0, .7), (-1.0, 0, .8)), YG), pch(const(K.THRUST), H(2.5), YP), [E_part_beam, E_trail('g', GOLD, GOLD_HI, .6, (1, 0, 0), 8, .6), E_wind('g', (30, 0, 0))],
     shake=.12, gold_k=1.0, split=.8, voidk=.3, erase=.45, gale=.8, exposure=.72, hair=1.4, ghosts=1)
shot(106.20, 'closer', cam(lambda u: V((-.6 + u * 1.2, -.2, 2.3)), [3.4, 2.8], [52, 40], -3, 55, 9),
     gch(const(SUPER), through(0, 1.0, (-1.0, 0, .8), (.2, 0, .9)), YG), pch(const(K.pose(K.THRUST, rage=0.0, yell=1.0, anger=-.5)), H(2.5), YP), [E_part_beam, E_cubes(chest('g'), GOLD_HI, 0, n=40, spread=2.0, up=.4)],
     shake=.12, gold_k=1.0, split=.7, voidk=.3, erase=.45, exposure=.72, hair=1.4, ghosts=1)
shot(107.20, 'the crystal', cam(lambda u: V((2.0, -.35, 2.95)), [2.5, 1.7], [-24, -10], 2, 75),
     gch(const(SUPER), through(0, 1.3, (.1, -.2, 1.05), (.92, -.3, 1.3)), 82), pch(const(K.pose(K.G, lids=0.0, yell=1.0, anger=-.6)), H(2.45), -55),
     [E_gather('g', lambda u: .15 * u, .8)], gold_k=1.0, split=.3, voidk=.3, erase=.45, fstop=1.8, hush=1, hair=1.6, slow=1)
shot(108.20, 'shattered', cam(lambda u: V((2.1, -.4, 2.9)), [2.4, 5.4], [-14, -30], 0, 55, -6),
     gch(const(SUPER), through(0, .25, (.92, -.3, 1.3), (1.2, -.3, 1.35)), 82), pch(const(K.pose(K.HIT, hit='', y=0.0)), H(2.55), -55),
     [E_impact(.04, lambda c: c.crystal, WHITE, 2.6), E_cubes(lambda c: c.crystal, (.6, .2, 1.0), .04, n=90, spread=3.4, up=-.6, size=.13, life=1.4), E_ring(.06, (2.4, -.3, 3.0), PURPLE, 8, .7, False, .6), E_boom(.3, (2.6, 0, 2.0), 1.2, PURPLE, WHITE, 17)],
     no_crystal=.05, flash_at=(.04, 1.0), shake_at=(.04, .24), gold_k=.6, voidk=.25, erase=.45)
PSTAND = K.pose(K.STAND, K.armL((-40, -26, 0), (-50, 0, 0)), Head=(4, 0, 0), lids=.35, anger=-1.0, closed=0.0, yell=.25, hitstop=(.08, .12))
shot(109.50, 'remember me', cam(lambda u: V((2.3, -.3, 2.45)), [2.8, 2.2], [-20, -10], 0, 65), None, pch(const(PSTAND), H(2.4), -18),
     [E_cubes(chest('p'), PINK_HI, .1, n=60, spread=1.8, up=2.6, size=.08, life=2.0)], dissolve=lambda c: ('pink', c.p.hand('L') , .3 + .9 * ramp(c.u, 0, 2.3)), pink_body=lambda u: .38 * ramp(u, .3, 2.3), voidk=.2, erase=.4, dark=.25, fstop=2.0, hush=1)
shot(111.80, 'no one will', cam((2.4, 0, 1.8), [4.6, 5.6], [8, -6], [2, 6], 50), None, pch(const(PSTAND), H(2.4), -8),
     [E_cubes((2.4, 0, 1.8), PINK_HI, 0, n=130, spread=2.2, up=3.4, size=.11, life=2.2)], pink_body=lambda u: .38 + .65 * ramp(u, 0, 1.4), voidk=.18, erase=.4, dark=.2, hush=1)

# ---------------- 113.7 - 131.95 the world comes back
def rebuild(t): return ramp(t, 113.9, 118.9)
shot(113.70, 'it comes back', cam([(0, 14, 7), (0, 10, 4)], [44, 30], [-22, 2], [26, 14], 30), gch(const(M.STAND), H(-.5), 0), None,
     [E_cubes((0, 8, 1), (.7, .9, 1.0), 0, n=140, spread=16, up=4, size=.3, life=2.4)], restore=1, flash_at=(0, .35))
shot(115.35, 'every ridge', cam([(-17, 30, 8), (-18, 32, 9)], [24, 28], [6, 20], [5, 8], 38), None, None, [], restore=1)
shot(116.65, 'every mesa', cam([(30, 46, 9), (40, 62, 10)], [34, 44], [-40, -20], [14, 10], 36), None, None, [], restore=1)
shot(117.85, 'every name', cam([(0, 8, 3), (0, 10, 4)], [14, 26], [-14, 8], [6, 14], 32), gch(const(M.STAND), H(-.5), 0), None, [], restore=1)
shot(119.25, 'he saved them all', cam([(-.5, 0, 1.6), (-.5, 0, 2.4)], [4.6, 11.0], [-36, 16], [-2, 8], 40), gch(const(M.pose(M.STAND, Head=(-8, 0, 0))), H(-.5), 0), None,
     [E_cubes((-.5, -.3, 0), GOLD_HI, 0, n=18, spread=1.8, up=2.6, size=.03, life=3.0)], restore=1)
shot(121.40, 'nobody knows', cam([(-.5, 0, 2.2), (-.5, 0, 2.6)], [8.0, 13.0], [150, 128], [8, 14], 34), gch(const(M.STAND), H(-.5), 0), None, [], restore=1)
LOOK = M.pose(M.STAND, M.armR((-70, 6, 0), (-60, 0, 0)), Head=(22, 0, -18))
shot(123.45, 'who was I fighting', cam([(-.6, -.3, 2.2), (-.6, -.3, 2.35)], [3.8, 2.4], [22, 6], 0, 68),
     gch(lambda u: M.mix(LOOK, M.pose(M.STAND, Head=(-6, 0, 14)), ramp(u, 1.3, 2.2)), H(-.5), 6), None, [], restore=1, fstop=1.8, hush=1)
shot(126.30, 'careful', cam([(-.4, 0, 2.0), (-.45, -.2, 2.35)], [5.4, 3.4], [2, -2], 1, 62),
     gch(const(M.pose(M.STAND, Head=(4, 0, 0))), H(-.5, 0, -1.0), 0), pch(const(K.pose(K.SMIRK, closed=0.0, anger=1.0)), H(.55, 0, 2.2), 0),
     [E_cubes((.55, 2.2, 1.8), PINK_HI, .5, n=150, spread=1.8, up=.8, size=.09, life=1.8)], restore=1, fstop=3.0, pink_hidden_until=1.4,
     pink_body=lambda u: 1.0 - 1.05 * ramp(u, 1.4, 3.8), dark=lambda u: .35 * ramp(u, 1.0, 4.0), hush=1)
shot(130.05, 'he is here', cam(lambda u: V((.0, -.6, 2.45)), [3.4, 2.8], [-6, -2], -2, 65),
     gch(const(M.pose(M.STAND, Head=(0, 0, 0))), H(-.5, 0, -1.0), 0), pch(lambda u: K.mix(K.G, K.PW, ramp(u, 0, .7)), H(.45, 0, .7), 0), [E_aura('p', .8, close=True)], restore=1, dark=.45, fstop=2.2, hush=1, flash_at=(0, .2))
shot(130.90, 'BEHIND YOU', cam(lambda u: V((.0, -.8, 2.4)), [3.1, 2.0], [0, 6], -2, 60, lambda u: -10 * ramp(u, .5, .8)),
     gch(lambda u: M.mix(M.pose(M.STAND, Head=(0, 0, 40)), M.pose(GHIT, free=1.0, air=0.0), clamp((u - .78) / .1)), H(-.85, 0, -1.0), lambda u: 120 * ramp(u, .1, .45)),
     pch(lambda u: K.mix(K.PW, K.pose(K.PH, y=0.0, stretchR=1.9, fist_bigR=2.2), ramp(u, .4, .72)), go((1.05, .5, 0), (.55, -.6, 0), .9), 0),
     [E_aura('p', .8, close=True), E_impact(.78, lambda c: c.p.hand('R'), WHITE, 1.8)], restore=1, dark=.4, shake_at=(.78, .2), flash_at=(.82, .9))

for i, s_ in enumerate(SHOTS):
    s_['t1'] = SHOTS[i + 1]['t0'] if i + 1 < len(SHOTS) else DUR
    s_['f0'] = int(round(s_['t0'] * FPS)); s_['f1'] = int(round(s_['t1'] * FPS))
if args.list:
    for i, s_ in enumerate(SHOTS): print(f"{i:3d} {s_['t0']:7.2f} {s_['t1'] - s_['t0']:5.2f}s  {s_['name']}")
    print(len(SHOTS), 'shots'); sys.exit()

# ================================================================ world state over the whole film
ERASE = lin((0, 0.0), (8.6, 0.0), (11, .22), (19, .25), (34, .24), (47, .3), (54, .4), (80, .36), (95, .26), (113.7, .36))
VOID = lin((0, 0.0), (8.6, 0.0), (11, .12), (19, .2), (25, .12), (34, .12), (47, .2), (54, .5), (113.7, .2))
DARK = lin((0, 0.0), (19, .05), (34, .1), (47, .35), (54, .65), (58, .8), (113.7, .2))
TOWN = lin((0, 0.0), (14.3, .1), (19, .5), (47, .5), (54, .9), (113.7, .9))
CRATERS = [(0.0, -1.3, .1, 1.3, .10), (7.7, 0, 0, 2.8, .25), (13.2, 1.0, 0, 1.8, .16), (36.95, -3.6, 0, 2.1, .32), (78.62, -1.0, 0, 3.0, .35), (88.9, 2.6, 0, 2.4, .25), (96.0, 0, 0, 4.2, .5)]
SMASHES = [(0.62, .2), (86.44, .24)]

def world_state(t, s, u):
    kw = s['kw']
    def val(name, default):
        v = kw.get(name); return default if v is None else (v(u) if callable(v) else v)
    re = rebuild(t) if kw.get('restore') else 0.0; keep = 1 - re
    w = dict(erase=val('erase', ERASE(t)) * keep, void=val('voidk', VOID(t)) * keep, dark=val('dark', DARK(t) if not kw.get('restore') else 0.0),
             town=val('town', TOWN(t)) * keep, gold=val('gold_k', 0.0), split=val('split', 0.0), flat=val('gale', 0.0))
    if kw.get('restore') and t < 116.5: w['void'] = .2 * keep; w['erase'] = .42 * keep
    w['craters'] = [(cx, cy, r, d, ramp(t, t0, t0 + .3) * keep) for t0, cx, cy, r, d in CRATERS if t > t0 and keep > 0]
    w['smash'] = None
    for t0, _ in SMASHES:
        if t >= t0: w['smash'] = t - t0
    if t > 3.0 and t < 86.44: w['smash'] = None if t < .62 else 30.0 if False else w['smash']
    if 3.0 < t < 86.44 or (87.45 < t < 113.7): w['smash'] = min(w['smash'], 4.0) if w['smash'] is not None else None
    if kw.get('restore'): w['smash'] = 1.6 * (1 - re) if re < 1 else None
    if 'blast' in kw: w['blasts'] = [kw['blast'](u)]
    w['gale_clouds'] = 0
    w['skyk'] = val('skyk', 1.0)
    return w

# ================================================================ one frame
cam_data = bpy.data.cameras.new('FilmCam'); camo = bpy.data.objects.new('FilmCam', cam_data); AR.coll('CAMERAS').objects.link(camo); scene.camera = camo
cam_data.sensor_width = 36

class PC:
    """pink character points in world space"""
    def __init__(c, A, Hh): c.A, c.H = A, Hh
    def hand(c, s): return c.H[f'Hand.{s}'] + c.A[f'Hand.{s}'] @ V((0, 0, -.16))
    def foot(c, s): return c.H[f'Foot.{s}'] + c.A[f'Foot.{s}'] @ V((0, -.2, -.15))
    @property
    def hands(c): return (c.hand('L') + c.hand('R')) / 2
    @property
    def chest(c): return c.H['Chest'] + c.A['Chest'] @ V((0, 0, .1))
    @property
    def head(c): return c.H['Head'] + c.A['Head'] @ V((0, 0, .45))
    @property
    def crystal(c): return c.H['Head'] + c.A['Head'] @ V((0, -.40, .86))
    @property
    def fwd(c): return c.A['Hips'] @ V((0, -1, 0))

class Ctx: pass

def gold_state(s, u):
    P, pos, yaw = s['g'](u); P = dict(P); P['x'] = 0; P['y'] = P.get('y', 0) * .4
    st = D.State(P, pos, yaw); g = D.Ctx(st)
    # hair follows the movement
    P0, pos0, yaw0 = s['g'](max(0, u - .09)); v = (pos - pos0) / .09
    f = v.dot(g.fwd); lift = max(-25, min(38, f * 3.2 - v.z * 3.6)); boost = s['kw'].get('hair', 1.0); tt = s['t0'] + u
    for i, n in enumerate(('HairA', 'HairB', 'HairC')):
        base = P.get(n, (0, 0, 0))
        if isinstance(base, tuple): P[n] = (base[0] + lift * .5 + 2.5 * S(tt * 9 - i) * boost + (boost - 1) * (22 + 9 * S(tt * 27 - i * 1.3)), base[1], base[2])
    st.P = P; return st, D.Ctx(st)

def pink_pose_fn(s):
    def f(u):
        P, pos, yaw = s['p'](u); P = dict(P); P['x'] = 0; P['y'] = P.get('y', 0) * .35; P['_yaw'] = math.radians(yaw) if False else yaw; P['_pos'] = pos
        eyes = s['kw'].get('eyes')
        return P
    return f
SIMS = {}
def pink_state(si, u, ov=None):
    s = SHOTS[si]; fn = pink_pose_fn(s)
    if ov is None:
        sim = SIMS.get(si)
        if sim is None: SIMS.clear(); sim = SIMS[si] = K.Sim(fn)
        P, A, Hh, Sc = sim(max(0.0, u))
        ov = {n: A[n] for c in sim.c for n in c.names}
    else:
        P = fn(u); A, Hh, Sc = K.solve(P, ov)
    return P, A, Hh, Sc, ov

ghost_mats = []
for _k, _a in enumerate((.10, .17, .28)):
    _m = bpy.data.materials.new(f'Ghost{_k}'); _m.use_nodes = True; _m.node_tree.nodes.clear(); _nt = AR.NT(_m.node_tree); _o = _nt.n('ShaderNodeOutputMaterial')
    _nt.t.links.new(_nt.mixs(_a, _nt.n('ShaderNodeBsdfTransparent').outputs[0], _nt.emit((1.0, .66, .1, 1), 2.6)), _o.inputs['Surface']); ghost_mats.append(_m)
def set_visible(objs, on):
    for o in objs:
        if o.hide_render == on: o.hide_render = not on

def pose_at(si, u, frame, ov=None):
    """pose characters and camera for shot si at local time u and key them on `frame`"""
    s = SHOTS[si]; c = Ctx(); c.u = u; c.t = s['t0'] + u; c.g = c.p = None; c.crystal = V((0, 0, -50)); st = None; pdata = None
    if s['g']:
        st, c.g = gold_state(s, u); M.apply(c.g.A, c.g.H)
        for n in (M.ORDER if frame is not None else ()):
            pb = grig.pose.bones[n]
            for path in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(path, frame=frame)
    if s['p']:
        P, A, Hh, Sc, ov = pink_state(si, u, ov)
        o = voice.open('p', s['t0'] + u)
        if o is not None: P = dict(P); P['yell'] = max(.05, o); P['closed'] = 0.0; P['rage'] = min(P.get('rage', 0.0), .3)
        K.apply(A, Hh, Sc, P, frame=frame); c.p = PC(A, Hh); c.crystal = c.p.crystal; pdata = P
        crystal.location = c.p.crystal; crystal.rotation_mode = 'QUATERNION'; crystal.rotation_quaternion = A['Head']
        crystal.keyframe_insert('location', frame=frame); crystal.keyframe_insert('rotation_quaternion', frame=frame)
    cm = s['cam']
    if getattr(cm, 'factory', False): cm = s['cam'] = cm(s['t1'] - s['t0'])
    loc, tgt, lens, roll = cm(u)
    if 'look' in s['kw']:                                  # keep a face (or hand) framed wherever the pose puts it
        who, what, dz = s['kw']['look']; x = c.g if who == 'g' else c.p
        point = x.head if what == 'head' else x.hand(what)
        delta = point + V((0, 0, dz)) - tgt; tgt = tgt + delta; loc = loc + delta
    sh = s['kw'].get('shake', 0.0)
    if 'shake_at' in s['kw']:
        t0, a = s['kw']['shake_at']
        if t0 <= u < t0 + .5: sh += a * (1 - (u - t0) / .5) ** 2
    if sh > 0:
        n = lambda k: noise.noise(V((c.t * 19.0, k * 9.3, 0))); off = V((n(1), n(2), n(3))) * sh * (tgt - loc).length * .12; tgt = tgt + off; loc = loc + off * .3
    q = (tgt - loc).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll))
    camo.rotation_mode = 'QUATERNION'
    if frame is not None and camo.rotation_quaternion.dot(q) < 0: q.negate()
    camo.location = loc; camo.rotation_quaternion = q; cam_data.lens = lens
    if frame is not None: camo.keyframe_insert('location', frame=frame); camo.keyframe_insert('rotation_quaternion', frame=frame); cam_data.keyframe_insert('lens', frame=frame)
    c.loc, c.tgt, c.shake, c.st, c.ov, c.pdata = loc, tgt, sh, st, ov, pdata
    return c

def effects(c, s, w):
    fx.begin()
    for f in s['fx']: f(c)
    if 'fx_world' in s['kw']: s['kw']['fx_world'](c)
    if not s['kw'].get('memory'):
        fx.motes((c.tgt.x, c.tgt.y, 0), c.t, 26, 8.0, mul(PINK_HI if w['erase'] > .2 else (1.0, .95, .7), .35), .1)
    fx.end(camo.location, 1.0)

def moving():
    for pool in fx.pools:
        for o in pool.objs[:pool.used]: yield o
    for o in fx.lights[:fx.nl]: yield o
def key_objects(frame):
    for o in moving():
        o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_euler', frame=frame); o.keyframe_insert('scale', frame=frame)

from bpy_extras.object_utils import world_to_camera_view
def shot_of(i):
    return next(k for k, s in enumerate(SHOTS) if s['f0'] <= i < s['f1'])

def held(kw, u):
    if 'hitstop' in kw:
        t0, d = kw['hitstop']
        if u > t0: return max(t0, u - d)
    return u
def talk(c, s, u):
    """mouths follow the narration; pain clenches the hero's teeth, a roar opens them wide"""
    t = s['t0'] + u
    if s['g']:
        P = c.st.P; o = voice.open('g', t); hurt = bool(P.get('hit')) and P.get('hit') in ('chest', 'head') and o is None
        yell = P.get('mouth') == 'yell'
        if hurt: face.set(0, True)
        elif o is not None: face.set(o, False, .6 * o if t > 78.0 and t < 80.2 else 0.0)
        elif yell: face.set(.9, False, 1.0)
        else: face.set(0.0, False)
def render_frame(i, path, W, Hres):
    si = shot_of(i); s = SHOTS[si]; kw = s['kw']; u = held(kw, (i - s['f0']) / FPS); t = s['t0'] + u; frame = 10
    for o in [camo, cam_data, grig, prig, crystal] + list(fx.lights):
        if o.animation_data: o.animation_data_clear() if o not in (grig, prig) else setattr(o.animation_data, 'action', None)
    for pool in fx.pools:
        for o in pool.objs:
            if o.animation_data: o.animation_data_clear()
    main = pose_at(si, u, frame)                          # advances the springs to u
    w = world_state(t, s, u)
    for dt in (-1, 1):
        c = pose_at(si, max(0, u + dt / FPS), frame + dt, main.ov); effects(c, s, w); key_objects(frame + dt)
    c = pose_at(si, u, frame, main.ov); effects(c, s, w); key_objects(frame)
    scene.frame_set(frame)
    mem = None
    world.update(t, w); world.ash(t, w['erase'] if (s['g'] or s['p'] or 'erase' in kw) else 0.0, camo.location); effects(c, s, w)
    talk(c, s, u)
    # characters on stage
    set_visible(gold_objs, bool(s['g']))
    pvis = bool(s['p']) and u >= kw.get('pink_hidden_until', 0)
    set_visible(pink_objs, pvis); crystal.hide_render = not pvis or (kw.get('no_crystal') is not None and u >= kw['no_crystal'])
    if s['g']:
        palms = c.st.P.get('palms', 0) > .5
        eyes = kw.get('eyes', 0.0); eyes = eyes(u) if callable(eyes) else eyes
        for o in gold_objs:
            if o.name.startswith('Palm_'): o.hide_render = not palms
            elif o.name.startswith(('Fist_', 'FingerLines_')): o.hide_render = palms
            elif o.name.startswith('EyeShine'): o.hide_render = eyes > .5
        for side in 'LR':
            pb = grig.pose.bones.get(f'Eye.{side}') or grig.pose.bones.get(f'Eye_{side}')
            if pb: pb.scale = (1, max(.08, 1 - eyes), 1)
    # disappearing
    for key in ('gold', 'pink'):
        AR.put(key + '.r', 0.0); AR.put(key + '.body', 0.0)
    if 'dissolve' in kw:
        key, centre, rad = kw['dissolve'](c)
        AR.put(key + '.x', centre.x); AR.put(key + '.y', centre.y); AR.put(key + '.z', centre.z); AR.put(key + '.r', rad)
    if 'pink_body' in kw: AR.put('pink.body', max(0.0, kw['pink_body'](u)))
    cam_data.dof.use_dof = 'fstop' in kw
    if 'fstop' in kw: cam_data.dof.focus_distance = (c.tgt - c.loc).length; cam_data.dof.aperture_fstop = kw['fstop']
    bpy.context.view_layer.update()
    ghosts = []
    if 'ghosts' in kw and s['g']:                                    # golden afterimages of the last instants
        for k, back in enumerate((.11, .07, .035)):
            g_ = pose_at(si, max(0, u - back), None, main.ov); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            for o in gold_objs:
                if o.hide_render: continue
                me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.materials.clear(); me.materials.append(ghost_mats[k])
                for poly in me.polygons: poly.material_index = 0
                g = bpy.data.objects.new('Ghost', me); scene.collection.objects.link(g); g.matrix_world = o.matrix_world.copy(); g.visible_shadow = False; ghosts.append(g)
        pose_at(si, u, frame, main.ov); scene.frame_set(frame); bpy.context.view_layer.update()
    scene.render.filepath = path; bpy.ops.render.render(write_still=True)
    for g in ghosts: me = g.data; bpy.data.objects.remove(g); bpy.data.meshes.remove(me)
    def screen(p):
        v = world_to_camera_view(scene, camo, V(p)); return [v.x * W, (1 - v.y) * Hres, v.z]
    flash = kw.get('flash', 0.0) * max(0, 1 - u / .2)
    if 'flash_at' in kw:
        t0, a = kw['flash_at']
        if t0 <= u < t0 + .25: flash += a * (1 - (u - t0) / .25)
    info = {'exposure': kw.get('exposure', .93 if not mem else .9), 'fade': 1.0, 'shake': c.shake, 't': t, 'flash': flash, 'zoomblur': 0.0, 'center': screen(c.tgt)[:2], 'distort': []}
    if 'shake_at' in kw:
        t0, a = kw['shake_at']
        if t0 <= u < t0 + .18: info['zoomblur'] = .06 * (1 - (u - t0) / .18)
        if t0 <= u < t0 + .45:
            info['distort'].append(['ring', info['center'], W * (.08 + (u - t0) * 1.6), 16 * (1 - (u - t0) / .45)])
    info['memflash'] = max(0.0, kw['memflash'](u)) if 'memflash' in kw else 0.0
    rf = kw.get('reflect', 0.0); rf = rf(u) if callable(rf) else rf; info['eyes'] = []; info['reflect'] = rf
    if rf > 0 and s['g']:
        pb = grig.pose.bones['Head']; T = grig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
        for sx in (1, -1):
            q = [T @ V((sx * .1355 + dx, -.29, 2.12 + dz)) for dx, dz in ((-.062, .09), (.062, .09), (.062, -.09), (-.062, -.09))]
            info['eyes'].append([screen(p)[:2] for p in q])
    info['sun'] = [0, 0, -1] if mem else screen(camo.location + AR.SUN_DIR * 500)
    json.dump(info, open(path[:-4] + '.json', 'w'))

def setup_render(W, Hres, samples):
    r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, Hres; r.resolution_percentage = 100; r.fps = FPS
    cy = scene.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.adaptive_min_samples = 8
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 24
    cy.sample_clamp_indirect = 6.0; cy.blur_glossy = 1.0; cy.use_light_tree = True; cy.seed = 7
    r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.film_transparent = False
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'; r.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'

def overlay(png, info_path):
    """the child: reflected in his eyes, and as a warm breath of light over the frame"""
    import cv2
    info = json.load(open(info_path)); rf, mf = info.get('reflect', 0), info.get('memflash', 0)
    if rf <= 0 and mf <= 0: return
    img = cv2.imread(png).astype(np.float32); H_, W_ = img.shape[:2]; child = cv2.imread(os.path.join(HERE, 'child.png')).astype(np.float32)
    face_ = child[60:540, 130:470]; h0, w0 = face_.shape[:2]
    for quad in info.get('eyes', []):
        M_ = cv2.getPerspectiveTransform(np.float32([(0, 0), (w0, 0), (w0, h0), (0, h0)]), np.float32(quad))
        warp = cv2.warpPerspective(face_, M_, (W_, H_))
        mask = np.zeros((h0, w0), np.float32); cv2.ellipse(mask, (w0 // 2, h0 // 2), (int(w0 * .46), int(h0 * .46)), 0, 0, 360, 1.0, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), w0 * .05); mask = cv2.warpPerspective(mask, M_, (W_, H_))[..., None] * (.82 * rf)
        img = img * (1 - mask) + np.minimum(255, warp * 1.12 + 12) * mask
    if mf > 0:
        big = cv2.resize(child, (W_, W_)); layer = np.zeros_like(img); y0 = int(H_ * .10); layer[y0:y0 + W_] = big
        yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32)
        m = np.clip(1.25 - np.hypot((xx - W_ / 2) / (W_ * .50), (yy - y0 - W_ * .5) / (W_ * .52)), 0, 1)[..., None] * mf
        screen_ = 255 - (255 - img) * (255 - layer * .92) / 255
        img = img * (1 - m) + screen_ * m
        rays = np.clip(np.sin(np.arctan2(yy + 200, xx - W_ * .8) * 34) * .5 + .5, 0, 1)[..., None] ** 3
        img = img + rays * np.float32((60, 150, 230)) * (mf * .22)
    cv2.imwrite(png, np.clip(img, 0, 255).astype(np.uint8))

def main():
    import post
    W, Hres = map(int, args.res.split('x')); setup_render(W, Hres, args.samples)
    os.makedirs(os.path.join(OUT, 'exr'), exist_ok=True); os.makedirs(os.path.join(OUT, 'png'), exist_ok=True)
    if args.frames: jobs = [int(x) for x in args.frames.split(',')]
    elif args.shots:
        a, _, b = args.shots.partition('-'); jobs = [i for s in SHOTS[int(a):int(b or a) + 1] for i in range(s['f0'], s['f1'])]
    else: jobs = list(range(N))
    print('frames:', len(jobs), flush=True); t0 = time.time(); done = 0
    for i in jobs:
        png = os.path.join(OUT, 'png', f'f_{i:04d}.png')
        if os.path.exists(png): continue
        exr = os.path.join(OUT, 'exr', f'f_{i:04d}.exr'); render_frame(i, exr, W, Hres); post.process((exr, png, i)); overlay(png, exr[:-4] + '.json')
        if not args.keep_exr: os.remove(exr)
        done += 1; print(f'FRAME {i} shot {shot_of(i)} avg {(time.time() - t0) / done:.1f}s', flush=True)
    print('RENDER DONE', done, time.time() - t0)

if __name__ == '__main__': main()
