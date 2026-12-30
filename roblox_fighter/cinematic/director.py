"""The trailer: shot list, camera work, time warps, character world motion and effect choreography.
State(shot, t) is a pure function, so any frame can be rendered on its own (and sub-frames for motion blur)."""
import math, random
from mathutils import Vector, Quaternion, noise
import moves as M
import stage as X
S, C, PI = math.sin, math.cos, math.pi
V = Vector; clamp, ramp, smooth, keys, mix, pose = M.clamp, M.ramp, M.smooth, M.keys, M.mix, M.pose
G, B, GH, BH, WH, mul = X.GOLD, X.BLUE, X.GOLD_HI, X.BLUE_HI, X.WHITE, X.mul
FPS = 24

def lin(*kf):
    """piecewise-linear number or vector track (time warps)"""
    def f(t):
        if t <= kf[0][0]: return kf[0][1]
        for (a, va), (b, vb) in zip(kf, kf[1:]):
            if t <= b: return va + (vb - va) * ((t - a) / (b - a))
        return kf[-1][1]
    return f
def spline(*kf):
    """Catmull-Rom through (time, value) keys: smooth camera and flight paths"""
    ts = [k[0] for k in kf]; vs = [V(k[1]) if isinstance(k[1], (tuple, list)) else k[1] for k in kf]
    def f(t):
        t = clamp(t, ts[0], ts[-1]); i = 0
        while i < len(ts) - 2 and t > ts[i + 1]: i += 1
        h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
        def tan(j):
            a, b = max(0, j - 1), min(len(ts) - 1, j + 1); return (vs[b] - vs[a]) * (1.0 / (ts[b] - ts[a])) if b != a else vs[j] * 0
        m0, m1 = tan(i) * h, tan(i + 1) * h; u2, u3 = u * u, u * u * u
        return vs[i] * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + vs[i + 1] * (-2 * u3 + 3 * u2) + m1 * (u3 - u2)
    return f
def orbit(center, ang, rad, h):
    a = math.radians(ang); return V(center) + V((S(a) * rad, -C(a) * rad, h))

class State:
    def __init__(s, P, pos=(0, 0, 0), yaw=0.0):
        s.P, s.pos, s.yaw = P, V(pos), yaw
        s.cam_loc, s.cam_tgt, s.lens, s.fstop, s.roll = V((0, -10, 2)), V((0, 0, 1.5)), 45.0, 4.0, 0.0
        s.focus = None; s.shake = 0.0; s.craters = []; s.shatter = {}; s.hide_pillars = set()
        s.fx = []; s.ghosts = []; s.distort = []; s.exposure = 1.0; s.flash = 0.0; s.fade = 1.0; s.anger = .3; s.squint = 0.0; s.zoomblur = 0.0
    def cam(s, loc, tgt, lens, fstop=4.0, roll=0.0): s.cam_loc, s.cam_tgt, s.lens, s.fstop, s.roll = V(loc), V(tgt), lens, fstop, roll

class Ctx:
    """solved pose in world space"""
    def __init__(c, st):
        A, H = M.solve(st.P); R = Quaternion((0, 0, 1), math.radians(st.yaw + st.P.get('yaw', 0)))
        for n in M.ORDER: A[n] = R @ A[n]; H[n] = R @ H[n] + st.pos
        c.A, c.H, c.yaw = A, H, R
    def hand(c, s): return c.H[f'Hand.{s}'] + c.A[f'Hand.{s}'] @ V((0, 0, -.24))
    def foot(c, s): return c.H[f'Foot.{s}'] + c.A[f'Foot.{s}'] @ V((0, -.28, -.2))
    @property
    def hands(c): return (c.hand('L') + c.hand('R')) / 2
    @property
    def chest(c): return c.H['Torso'] + c.A['Torso'] @ V((0, 0, .36))
    @property
    def head(c): return c.H['Head'] + c.A['Head'] @ V((0, 0, .34))
    @property
    def fwd(c): return c.yaw @ V((0, -1, 0))

def hit_fx(st, t, hits, color=GH, size=1.0):
    """hits: [(time, limb)] -> impact flash, camera shake and pressure distortion on each contact"""
    for i, (th, limb) in enumerate(hits):
        a = t - th
        if 0 <= a < .34:
            def f(fx, c, a=a, limb=limb, i=i):
                p = c.foot(limb[4]) if limb.startswith('foot') else c.hand(limb)
                p = p + c.fwd * .25; fx.impact(p, a, size, color, i + 3)
            st.fx.append(f); st.shake = max(st.shake, .09 * size * (1 - a / .34) ** 2); st.distort.append(('hand', limb, .9 * size, 9 * (1 - a / .34)))

# ================================================================ shots
def s01(t):
    """arrival: wide orbit around the fighter at dusk"""
    mt = t; st = State(M.idle(mt)); u = smooth(t / 3.6)
    st.cam(orbit((0, 0, 1.3), -58 + 40 * u, 19 - 10.5 * u, 3.6 - 2.4 * u), V((0, -.2 * u, 1.5 + .05 * u)), 34 + 12 * u, 2.8)
    st.fade = ramp(t, 0, .7); st.anger = .3
    st.fx.append(lambda fx, c: fx.motes((0, 0, 0), t, 40, 7.0, mul(GH, .5), .1))
    st.hide_pillars = {'A'}
    return st

def s02(t):
    """extreme close-up: the eyes harden"""
    g = pose(M.G, Head=(5 + 6 * ramp(t, .5, 1.6), 0, 0)); g.update(M.idle(t * .6)) if False else None
    st = State(g); c = Ctx(st); u = smooth(t / 2.2)
    st.cam(c.head + V((.95 - .55 * u, -4.4 + .9 * u, -.12)), c.head + V((0, 0, -.08 + .04 * u)), 68 + 16 * u, .9)
    st.anger = ramp(t, .6, 1.3); st.squint = .55 * ramp(t, .7, 1.4); st.focus = c.head + V((0, -.45, 0))
    st.fx.append(lambda fx, c: (fx.motes((0, 0, 0), t, 26 * ramp(t, .8, 2.0), 1.6, GH, .6), fx.light(c.head + V((-1.1, -.9, -.7)), G, 55 * ramp(t, .9, 2.0), .3)))
    st.hide_pillars = {'A'}
    return st

def powerup(st, mt, t, shock_t, close=False):
    """common part of the three power-up shots; mt = move time"""
    st.P = M.pplus(mt); st.anger = 1.0; st.squint = .25 + .3 * ramp(mt, 2.0, 3.8) * (1 - ramp(mt, 4.2, 4.4))
    amt = .28 * ramp(mt, 1.3, 2.4) + .42 * ramp(mt, 2.6, 4.0) + .55 * ramp(mt, 4.15, 4.45)
    cr = .45 * ramp(mt, 2.4, 3.9) + .55 * ramp(mt, 4.2, 5.0); rise = ramp(mt, 2.0, 4.6) + 1.2 * ramp(mt, 4.2, 6.0)
    def f(fx, c):
        ch = c.chest
        fx.motes((0, 0, 0), t, 130 * ramp(mt, .9, 2.6), 3.2, GH, .4 + amt)
        fx.aura(ch, t, amt, G, 3.8 + 2.0 * ramp(mt, 4.2, 4.7), 1.0 + .18 * ramp(mt, 4.2, 4.6), None, close)
        fx.arcs(ch, t, (9 * ramp(mt, 2.3, 4.3) + 4 * ramp(mt, 4.2, 4.4)) * (.3 if close else 1), 1.0, 1.4)
        if mt > 3.0: fx.arcs((0, 0, .8), t + 3.3, 5 * ramp(mt, 3.0, 4.4), 1.0, .8, ground=True)
        fx.levitate((0, 0, 0), t, ramp(mt, 1.6, 4.4), rise)
        fx.cracks((0, 0, 0), cr, ramp(mt, 2.4, 4.3) * (1 + .7 * ramp(mt, 4.2, 4.4)), t)
        if shock_t is not None:
            a = t - shock_t
            fx.shockwave((0, 0, 1.2), a, 15, GH, .42); fx.shockwave((0, 0, 1.2), a - .28, 10, G, .55)
    st.fx.append(f); st.craters = [((0, 0), 3.4, .34, .35 * ramp(mt, 2.8, 4.0) + .65 * ramp(mt, 4.2, 4.6))]
    st.exposure = 1.0 - .18 * ramp(mt, 1.4, 4.0)
    if amt > .1: st.distort.append(('pt', (0, .4, 2.2), 2.6, 3.5 * amt))
    st.shake = .012 * ramp(mt, 1.6, 4.0) * (1 - ramp(mt, 6.0, 6.8))

def s03(t):
    """low angle: feet plant, fists clench, camera cranes up"""
    mt = .15 + t * 1.02; st = State(M.G); powerup(st, mt, t, None); u = smooth(t / 2.7)
    st.cam((-2.6 + 1.2 * u, -4.6 + .1 * u, .22 + .5 * u), (0, -.1, .55 + 1.25 * u), 32, 2.0)
    st.hide_pillars = {'A'}
    return st

def s04(t):
    """face close-up while the energy builds"""
    mt = 2.9 + t * .68; st = State(M.G); powerup(st, mt, t + 2.7, None, True); c = Ctx(st); u = smooth(t / 1.9)
    st.cam(c.head + V((-.9 + .55 * u, -4.2 + .8 * u, -.4)), c.head + V((0, 0, -.05)), 66 + 16 * u, 1.2)
    st.focus = c.head + V((0, -.45, 0)); st.shake = .016 + .012 * u; st.exposure = .82
    st.hide_pillars = {'A'}
    return st

def s05(t):
    """the roar and the shockwave, in slow motion"""
    mt = lin((0, 4.12), (.45, 4.32), (2.3, 4.9), (4.4, 6.9))(t); st = State(M.G); ft = t + 4.6
    powerup(st, mt, ft, ft - (t - .36))
    u = smooth(clamp(t / 4.4))
    st.cam(orbit((0, 0, 0), -28 + 62 * u, 6.2 + 7.5 * smooth(clamp((t - .3) / 2.4)), .45 + 1.4 * u), (0, 0, 1.75 - .1 * u), 28, 5.6)
    a = t - .36
    st.shake = max(st.shake, .22 * max(0, 1 - a / 1.3) if a > 0 else 0); st.flash = .45 * max(0, 1 - abs(a - .03) / .14)
    if 0 < a < 1.4: st.distort.append(('ring', (0, 0, 1.2), 1.0 + 13 * (1 - (1 - a / 2.2) ** 3), 14 * (1 - a / 1.4))); st.zoomblur = .045 * max(0, 1 - a / .5)
    st.hide_pillars = {'A'}
    return st

# ---------------- sprint and dash toward the pillar
def run_pos(t):
    return V((0, lin((0, 13.5), (.5, 11.4), (1.45, 4.2))(t), 0)) if t < 1.45 else V((0, lin((1.45, 4.2), (1.62, 3.6), (1.95, -2.5), (2.6, -2.75))(t), 0))
def run_P(t):
    if t < 1.45: return M.sprint(t)
    if t < 1.62: return mix(M.sprint(1.45), pose(M.CROUCH, Torso=(46, 0, 0)), smooth((t - 1.45) / .17))
    if t < 2.0: return mix(M.DASH, M.DASH, 0)
    return keys((2.0, M.DASH), (2.2, pose(M.CROUCH, M.hair(-22, -12, -8), Torso=(10, 0, 0))), (2.7, M.G))(t)
def s06(t):
    """side tracking sprint, then a dash that leaves afterimages"""
    st = State(run_P(t), run_pos(t)); p = st.pos
    cam_y = spline((0, 12.0), (1.45, 3.0), (1.95, -.3), (2.8, -2.2))(t)
    st.cam((8.6 - 1.6 * ramp(t, 1.5, 2.6), cam_y - 1.2, 1.15), (0, cam_y * .55 + p.y * .45, 1.5), 36, 4.0, .02 * S(t * 5))
    st.anger = 1.0; st.shake = .015 if t < 1.45 else .06 * max(0, 1 - (t - 1.62) / .6) * (t > 1.62)
    if 1.6 < t < 2.3:
        for i in range(1, 7):
            tp = t - i * .045
            if tp > 1.6: st.ghosts.append((run_P(tp), run_pos(tp), 0, mul(G, .75), .5 * (1 - i / 7) * (1 - ramp(t, 2.0, 2.3))))
        st.zoomblur = .03 * (1 - ramp(t, 1.95, 2.3))
    def f(fx, c):
        if 1.55 < t < 2.2: fx.wind(c.chest, V((0, -30, 0)), t); fx.trail([run_pos(max(1.6, t - i * .05)) + V((0, 0, 1.5)) for i in range(7)], .12, G, GH, .45)
        for k in range(9):
            ts = .08 + k * .16
            if ts < 1.45: fx.dust_puff(run_pos(ts), t - ts, .5, 14, .7, k)
        fx.dust_puff((0, 3.8, 0), t - 1.62, 1.6, 40, .9, 11); fx.dust_puff((0, -2.6, 0), t - 1.96, 1.3, 36, .9, 12)
        fx.shockwave((0, 3.9, .9), t - 1.62, 3.5, GH, 1.5, False)
    st.fx.append(f)
    return st

# ---------------- close combat against the pillar
def seq(*segs, blend=.1):
    """segs: (move, t_from, t_to) -> (function, start times)"""
    starts, acc = [], 0.0
    for fn, a, b in segs: starts.append(acc); acc += b - a
    def f(t):
        i = 0
        while i < len(segs) - 1 and t >= starts[i + 1]: i += 1
        fn, a, b = segs[i]; lt = a + (t - starts[i]); P = fn(min(lt, b))
        if i and t - starts[i] < blend:
            pf, pa, pb = segs[i - 1]; Q = pf(pb); u = smooth((t - starts[i]) / blend); yaw = P.get('yaw', 0); P = mix(Q, P, u); P['yaw'] = yaw
        return P
    return f, starts, acc
combo, combo_t, combo_len = seq((M.punches, .2, 1.22), (M.hooks, .2, 1.2), (M.uppercut, .25, 1.35), (M.kicks, .15, 1.0), (M.spinkick, .25, 1.25))
def combo_hits():
    T = combo_t
    return [(T[0] + .16, 'R'), (T[0] + .80, 'L'), (T[1] + .19, 'R'), (T[1] + .81, 'L'), (T[2] + .30, 'R'), (T[3] + .25, 'footR'), (T[4] + .45, 'footL')]
def s07(t):
    """rapid combination; three camera setups, cut on the hits"""
    mt = t; P = combo(mt); st = State(P, (0, -2.75, 0)); st.anger = 1.0; c = Ctx(st)
    if t < combo_t[2]:
        u = smooth(t / combo_t[2]); st.cam(orbit((0, -3.0, 0), 55 + 24 * u, 6.4 - .8 * u, 1.55), (0, -3.15, 1.65), 46, 2.8)
    elif t < combo_t[3]:
        u = (t - combo_t[2]) / (combo_t[3] - combo_t[2]); st.cam((-3.6, -5.2, .35), (0, -2.9, 1.5 + 1.0 * smooth(clamp(u * 2.5))), 30, 2.8, -.08)
    else:
        u = smooth((t - combo_t[3]) / (combo_len - combo_t[3])); st.cam(orbit((0, -2.9, 0), -48 - 30 * u, 6.8, 2.1 - .9 * u), (0, -3.0, 1.55), 40, 2.8, .05)
    hit_fx(st, t, combo_hits(), GH, 1.0)
    def f(fx, c):
        fx.aura(c.chest, t, .22, G, 2.6, .85)
        for k, th in enumerate((combo_t[2] + .02, combo_t[2] + .95)): fx.dust_puff((0, -2.75, 0), t - th, 1.2, 30, .8, 20 + k)
    st.fx.append(f)
    return st

def s08(t):
    """charged electric punch: the pillar explodes (slow motion on contact)"""
    mt = lin((0, .1), (.95, 1.2), (1.1, 1.3), (1.8, 1.42), (2.6, 2.0), (3.2, 2.3))(t); st = State(M.epunch(mt), (0, -2.75, 0)); st.anger = 1.0; c = Ctx(st)
    hit = 1.1; a = lin((hit, 0), (1.8, .26), (3.4, 2.1))(t) if t > hit else 0
    if t < hit:
        u = smooth(t / hit); fist = c.hand('R')
        st.cam((-4.3 + .5 * u, -3.6 - .3 * u, 1.55), V((fist.x * .45, fist.y * .5 - 1.5, 1.85)), 52, 1.6); st.focus = fist
    else:
        u = smooth((t - hit) / 2.1); st.cam(orbit((0, -3.9, 0), 92 - 34 * u, 7.0 + 4.0 * u, 1.5 + 1.0 * u), (0, -4.4 - .8 * u, 1.9), 34, 4.0)
    st.shatter = {'A': (a, 1.9, 2.0)}
    st.shake = .03 * ramp(t, .3, 1.0) if t < hit else .2 * max(0, 1 - (t - hit) / 1.0)
    st.flash = .55 * max(0, 1 - abs(t - hit - .03) / .12)
    def f(fx, c):
        fist = c.hand('R'); ch = ramp(t, .15, 1.0)
        if t < hit + .5:
            k = 1 - ramp(t, hit, hit + .5)
            fx.orb(fist, (.07 + .17 * ch) * k, t, B, BH, .8, int(7 * ch) + 1)
            fx.gather(fist, t, ch * (t < hit), 1.5, BH, 34)
            fx.arcs(c.chest, t, 6 * ch * k, .9, 1.2)
            fx.lightning(c.H['UpperArm.R'], fist, int(t * 24), .14, .018)
        if t >= hit:
            p = V((0, -3.95, 1.95))
            fx.impact(p, (t - hit) * .45, 1.5, BH, 9); fx.shockwave(p, a * 1.4, 6.0, BH, .9, False)
            for i in range(6):
                if a < .6:
                    r = random.Random(i + int(t * 20)); fx.lightning(p, p + V((r.uniform(-2.5, 2.5), r.uniform(-2, .5), r.uniform(-1.5, 2.5))), i + int(t * 20), .3, .025)
            fx.dust_puff((0, -4.6, 0), a, 3.0, 90, 2.2, 31)
    st.fx.append(f); st.distort.append(('hand', 'R', 1.0, 5 * ramp(t, .3, 1.0) * (t < hit + .3)))
    if hit < t < hit + .9: st.distort.append(('ring', (0, -3.95, 1.95), .5 + 6 * (t - hit), 13 * (1 - (t - hit) / .9)))
    return st

# ---------------- defence
RED, RED_HI = (1.0, .03, .18), (1.0, .45, .55)
def enemy(st, t, launch, travel, start, end, result):
    """incoming projectile. result: 'miss' flies past and explodes behind, 'block' bursts at the end point"""
    a = t - launch
    def f(fx, c):
        s0, e0 = V(start), V(end); d = (e0 - s0).normalized()
        if 0 <= a < travel: fx.projectile(s0.lerp(e0, a / travel), d, .30, t, RED, RED_HI, 2.2)
        elif result == 'block': fx.impact(e0, a - travel, .85, RED_HI, int(launch * 10))
        else:
            p = e0 + d * (a - travel) * 26
            if a - travel < .25 and a >= travel: fx.projectile(p, d, .30, t, RED, RED_HI, 2.6)
            fx.explosion(V((e0.x + d.x * 7, e0.y + d.y * 7, .4)), a - travel - .25, 1.4, RED, RED_HI, int(launch * 7))
    st.fx.append(f)
def s09(t):
    """slip two blasts, raise the barrier, answer"""
    fP = keys((0, M.G), (.22, pose(M.SLIP, x=0), 'snap'), (.6, pose(M.SLIP, x=0)), (.82, pose(M.SLIP, Torso=(20, 34, 26), Head=(-10, -26, -22), x=0), 'snap'), (1.25, pose(M.BLOCK, x=0)), (1.5, pose(M.BARR, x=0), 'snap'))
    px = lin((0, 0), (.22, 1.15), (.6, 1.15), (.82, -1.1), (1.25, -1.0), (1.55, 0))(t)
    if t < 1.5: P = fP(t)
    elif t < 3.3: P = M.barrier(lin((1.5, .45), (2.2, 1.0), (2.45, 1.3), (2.9, 1.9), (3.3, 2.0))(t))
    else: P = mix(M.barrier(2.0), M.projectile(clamp(t - 3.3 + .3, 0, 1.5)), ramp(t, 3.3, 3.5))
    st = State(P, (px if t < 1.6 else 0, -2.75, 0)); st.anger = 1.0; st.hide_pillars = {'A'}; c = Ctx(st)
    if t < 1.5:
        st.cam((2.2 - .8 * t, 3.2 - .4 * t, 2.7), (0, -5.0, 1.5), 34, 4.0, .03 * S(t * 4))
    elif t < 3.3:
        u = smooth((t - 1.5) / 1.8); st.cam(orbit((0, -2.75, 0), 62 - 30 * u, 6.6, 1.7), (0, -3.4, 1.55), 38, 2.8)
    else:
        u = smooth((t - 3.3) / 1.3); st.cam(orbit((0, -2.75, 0), -28 - 10 * u, 5.2, 1.0), (0, -4.2 - 3 * ramp(t, 3.75, 4.3), 1.7), 30, 4.0)
    enemy(st, t, .02, .42, (-4, -24, 3.0), (-.1, -2.9, 2.0), 'miss'); enemy(st, t, .55, .45, (4, -24, 3.5), (.15, -2.9, 1.9), 'miss')
    for i, (L, sx) in enumerate(((1.45, -6), (1.68, 5), (1.9, -1))):
        enemy(st, t, L, .5, (sx, -20, 2.5 + i), (sx * .06, -4.05, 1.6 + .25 * i), 'block')
    hits = (1.95, 2.18, 2.4)
    st.shake = max([.14 * max(0, 1 - (t - h) / .3) for h in hits if t >= h] + [0]) + .0
    bar = ramp(t, 1.5, 1.66) * (1 - ramp(t, 2.95, 3.25))
    rel = 3.3 + .42
    def f(fx, c):
        fx.barrier(c.chest + V((0, -.1, -.1)), 1.55 * (1 + .25 * ramp(t, 2.9, 3.25)) * (.6 + .4 * ramp(t, 1.5, 1.72)), t, bar * (1 + .5 * sum(max(0, 1 - abs(t - h) / .1) for h in hits)))
        if 3.3 < t < rel: fx.orb(c.hand('R'), .22 * ramp(t, 3.35, rel), t, B, BH, 1.0, 3); fx.gather(c.hand('R'), t, 1.0, 1.1)
        a = t - rel
        if 0 <= a < .7: fx.projectile(V((-.5, -3.9, 2.0)) + V((0, -34 * a, 0)), (0, -1, 0), .42, t, B, BH, 3.0); fx.impact((-.5, -3.9, 2.0), a, 1.4, BH, 4)
        fx.explosion((-.5, -24, 2.0), a - .6, 2.6, B, BH, 5)
    st.fx.append(f)
    if bar > .1: st.distort.append(('pt', (0, -2.9, 1.7), 1.9, 4 * bar))
    return st

# ---------------- takeoff and flight
def to_z(t): return 0 if t < .95 else 15.5 * (1 - math.exp(-(t - .95) * 2.1)) * clamp((t - .95) * 3.2)
def s10(t):
    """gather, explode off the ground"""
    if t < .95: P = keys((0, M.G), (.55, pose(M.CROUCH, Torso=(42, 0, 0))), (.95, pose(M.CROUCH, Torso=(48, 0, 0), Head=(-36, 0, 0))))(t)
    else: P = mix(pose(M.CROUCH, Torso=(48, 0, 0), free=0.0), pose(M.AIRUP, M.armL((12, -24, 0), (-10, 0, 0)), M.armR((-178, 8, 0), (-2, 0, 0)), M.hair(-28, -16, -10), free=1.0, air=0.0, mouth='yell'), ramp(t, .95, 1.1))
    st = State(P, (0, 0, to_z(t))); st.anger = 1.0; a = t - .95
    u = ramp(t, 1.05, 2.4)
    st.cam((3.6 + 2.0 * u, -6.0 - 2.0 * u, .4 + .1 * u), V((0, 0, 1.2)).lerp(V((0, 0, to_z(t) * .93 + 1.6)), ramp(t, 1.0, 1.35)), 26 + 14 * u, 4.0, -.05)
    st.craters = [((0, 0), 4.3, .75, clamp(a * 9))] if a > 0 else [((0, 0), 3.4, .1, .3)]
    st.shake = .02 * ramp(t, .2, .9) if a < 0 else .28 * max(0, 1 - a / .9)
    def f(fx, c):
        fx.aura(c.chest, t, .35 + .6 * ramp(t, .3, .95), G, 3.4, 1.0, V((0, 0, 30)) if a > .1 else None)
        fx.arcs(c.chest, t, 7 * ramp(t, .2, .9), 1.0, 1.3); fx.levitate((0, 0, 0), t, .5, ramp(t, 0, .95) * .7 + 2.5 * max(0, a))
        fx.shockwave((0, 0, .3), a, 11, G, .7, True, .6); fx.dust_puff((0, 0, 0), a, 3.8, 150, 2.0, 41); fx.impact((0, 0, .3), a * .5, 1.4, GH, 12)
        fx.cracks((0, 0, 0), ramp(t, .1, 1.0), 1.2 - ramp(t, 1.2, 2.4), t)
        if a > .03:
            fx.trail([V((0, 0, to_z(max(.95, t - i * .04)) + .9)) for i in range(16)], .22, G, GH, .6)
            fx.wind(c.chest, V((0, 0, 40 * math.exp(-a))), t)
    st.fx.append(f)
    if 0 < a < 1: st.distort.append(('ring', (0, 0, .4), 1 + 11 * a, 12 * (1 - a)))
    st.hide_pillars = {'A'}
    return st

FLY = spline((0, (-34, 8, 15)), (.9, (-13, 1, 14)), (1.7, (1, -4, 13)), (2.3, (9, -3, 14.5)), (2.75, (10, 3, 17)), (3.4, (4, 7, 14)), (4.1, (.3, 2, 9.4)), (4.8, (0, 0, 8.0)), (5.2, (0, 0, 8.0)))
def fly_state(t):
    p = FLY(t); v = (FLY(t + .04) - FLY(t - .04)) * 12.5; sp = v.length
    hz = V((v.x, v.y, 0)); look = ramp(t, 3.75, 4.5)
    yaw = math.degrees(math.atan2(v.x, -v.y)) if hz.length > .5 else 0
    yaw = yaw * (1 - look) if abs(yaw) < 180 else yaw
    pitch = math.degrees(math.atan2(v.z, max(.1, hz.length)))
    P = M.flyP(t + 1.2, 1.0); P['air'] = 0; P['Hips'] = (clamp(72 - pitch * .8, 30, 110), 26 * S(t * 2.1) * (1 - look), 0)
    brake = ramp(t, 3.55, 4.2)
    if brake > 0:
        BR = pose(M.AIR_G, M.legs((-62, -12, 0), (40, 0, 0), (-20, 14, 0), (66, 0, 0)), M.hair(-34, -18, -12), Hips=(-24, 0, 0), air=0.0)
        P = mix(P, BR if t < 4.45 else mix(BR, M.AIR_G, ramp(t, 4.45, 4.9)), brake)
    return P, p, yaw, v
def s11(t):
    """high speed flight: the camera chases, swings around, and the fighter brakes into a hover"""
    P, p, yaw, v = fly_state(t); st = State(P, p, yaw); st.anger = .9
    d = v.normalized() if v.length > 1 else V((0, -1, 0)); side = d.cross(V((0, 0, 1))).normalized()
    ctr = p + V((0, 0, 1.4))
    off = spline((0, (9, -10, 1.0)), (1.2, (3.5, -7, .4)), (2.0, (7.5, -2, 1.2)), (2.9, (-6, -5, 2.5)), (4.0, (-2.5, -8.5, -.8)), (5.0, (1.8, -7.0, -.5)))(t)
    st.cam(ctr + off, ctr + d * .5 * ramp(v.length, 2, 15), lin((0, 40), (1.2, 30), (3.0, 34), (5.0, 46))(t), 4.0, .12 * S(t * 2.3) * (1 - ramp(t, 3.6, 4.4)))
    st.hide_pillars = {'A'}; st.shake = .025 * ramp(v.length, 8, 20) + .18 * max(0, 1 - abs(t - 4.2) / .3); st.zoomblur = .02 * ramp(v.length, 12, 25)
    def f(fx, c):
        fx.aura(c.chest, t, .42, G, 2.4, .8, v); fx.wind(c.chest, v, t, 55)
        fx.trail([FLY(max(0, t - i * .045)) + V((0, 0, 1.3)) for i in range(18)], .42 * ramp(v.length, 2, 12), G, GH)
        fx.shockwave(FLY(4.15) + V((0, 0, 1.4)), t - 4.15, 5, WH, 1.3, False)
        rnd = random.Random(77)
        for i in range(70): fx.smooth_shell.get((rnd.uniform(-40, 30), rnd.uniform(-20, 24), rnd.uniform(6, 22)), (rnd.uniform(1, 3), rnd.uniform(1, 2.5), rnd.uniform(.25, .6)), color=(.32, .2, .28), alpha=.13)
    st.fx.append(f)
    return st

HOVER = V((0, 0, 8.0))
def s12(t):
    """aerial acrobatics and combat"""
    if t < 1.6: P = M.aerial_flip(t)
    else:
        P = M.spinkick(clamp(t - 1.6 + .3, 0, 1.2)); P['free'] = 1.0; P['air'] = 0.0
        if t > 2.45: yaw = P.get('yaw', 0); P = mix(P, M.AIR_G, ramp(t, 2.45, 2.8)); P['yaw'] = 0
    st = State(P, HOVER + V((0, 0, .06 * S(t * 3)))); st.anger = 1.0; st.hide_pillars = {'A'}
    u = smooth(t / 2.8)
    st.cam(orbit(HOVER, 62 - 100 * u, 6.4 - .8 * S(PI * u), 1.0 + 1.0 * S(PI * u)), HOVER + V((0, -.2, 1.5)), 38 + 8 * S(PI * u), 2.4, .1 * S(PI * u))
    hit_fx(st, t, [(.29, 'R'), (.46, 'L'), (.81, 'footL'), (1.98, 'footL')], GH, 1.05)
    st.fx.append(lambda fx, c: (fx.aura(c.chest, t, .34, G, 2.6, .85), fx.motes(HOVER, t, 40, 3.0, GH, .3)))
    return st

GROUND_B = V((9, -13, 0))
def s13(t):
    """aerial bombardment on the far ruins"""
    st = State(M.bombard(t), HOVER, 34.7); st.anger = 1.0; st.hide_pillars = {'A'}; c = Ctx(st)
    if t < 1.3:
        u = smooth(t / 1.3); st.cam(HOVER + V((-4.6 + 1.0 * u, 5.0, 3.6)), GROUND_B * .5 + V((0, 0, 4.4)), 32, 4.0, -.06)
    else:
        u = smooth((t - 1.3) / 1.4); st.cam(V((22 - 3 * u, -2 - 3 * u, 3.2 + u)), V((6, -10, 3.0)), 30, 5.6)
    rnd = random.Random(9); shots = [(.42 + .16 * i, 'R' if i % 2 == 0 else 'L', V((GROUND_B.x + rnd.uniform(-3, 3), GROUND_B.y + rnd.uniform(-3, 3), .3))) for i in range(11)]
    def f(fx, c):
        fx.aura(c.chest, t, .4, G, 2.8, .9)
        for i, (t0, side, tgt) in enumerate(shots):
            a = t - t0; start = V((.0, 0, 9.6)) + V(((-.7 if side == 'R' else .7), -.8, 0)); dur = .42
            if 0 <= a < dur: fx.projectile(start.lerp(tgt, a / dur), tgt - start, .24, t + i, B, BH, 1.8, light=i % 3 == 0)
            if 0 <= a < .1: fx.impact(c.hand(side), a * 2, .7, BH, i)
            fx.explosion(tgt, a - dur, 1.15 if i < 10 else 2.8, B, BH, i + 2)
    st.fx.append(f)
    st.shatter = {'B': (max(0, t - 1.75), 1.5, 1.4)}; st.craters = [((9, -13), 4.6, .5, ramp(t, 1.0, 2.4))]
    st.shake = .04 * ramp(t, .8, 1.2) + .05 * ramp(t, 1.6, 2.2)
    return st

def s14(t):
    """omnidirectional shockwave"""
    st = State(M.omni(t), HOVER); st.anger = 1.0; st.hide_pillars = {'A', 'B'}
    a = t - 1.2; u = smooth(clamp(t / 2.7))
    st.cam(orbit(HOVER, -20 + 45 * u, 5.0 + 11 * ramp(t, 1.15, 2.0), -.6 + .5 * u), HOVER + V((0, 0, 1.4)), 30, 4.0)
    st.flash = .35 * max(0, 1 - abs(a - .02) / .12); st.shake = .03 * ramp(t, .3, 1.15) if a < 0 else .2 * max(0, 1 - a / .9)
    def f(fx, c):
        ch = c.chest; ch_amt = ramp(t, .1, 1.1)
        if a < 0: fx.gather(ch, t, ch_amt, 4.0, GH, 90); fx.orb_soft.get(ch, .5 + .7 * ch_amt, color=mul(GH, 1.6), alpha=.55 * ch_amt)
        fx.aura(ch, t, .4 + .5 * ch_amt * (1 - ramp(t, 1.9, 2.6)), G, 3.0, .9); fx.arcs(ch, t, 9 * ch_amt, 1.2, 1.4)
        if a >= 0:
            e = 1 - (1 - clamp(a / 1.3)) ** 3; fade = max(0, 1 - a / 1.35); r = .5 + 11 * e
            fx.shell.get(ch, r, (a, a * 2, 0), mul(G, 1.0), fade * .4, variant=0); fx.smooth_shell.get(ch, r * 1.04, color=mul(GH, 1.0), alpha=fade * .55); fx.shell.get(ch, r * .7, (-a * 2, 0, a), mul(G, .7), fade * .25, variant=1)
            for k, tilt in enumerate((0, 1.0, -1.0)): fx.ring_thick.get(ch, (r * 1.15, r * 1.15, r * .15 + .2), (tilt, k * .5, 0), mul(G, 1.6), fade)
            fx.light(ch + V((0, -2, 0)), GH, 700 * fade ** 2, 1.0)
    st.fx.append(f)
    if 0 < a < 1.2: st.distort.append(('ring', (0, 0, 9.4), .5 + 9 * a, 16 * (1 - a / 1.2)))
    return st

SPH_HIT = V((-2, -26, .5))
def s15(t):
    """the great sphere, then the wide shot of the blast"""
    mt = lin((0, 0), (.5, .5), (2.3, 1.85), (2.5, 2.05), (3.2, 2.7), (3.9, 3.3))(t); st = State(M.sphere(mt), HOVER); st.anger = 1.0; st.hide_pillars = {'A', 'B'}; c = Ctx(st)
    throw = 2.45; hit = throw + 1.0
    grow = ramp(t, .35, 2.2)
    top = HOVER + V((0, -.2, 4.4))
    if t < throw:
        u = smooth(t / throw); st.cam(orbit(HOVER, 24 - 46 * u, 7.0 + 3.0 * u, -1.3), HOVER + V((0, 0, 2.8 + .9 * u)), 28, 4.0)
    else:
        u = smooth(clamp((t - throw) / 3.2)); st.cam(V((24 + 10 * u, 8 + 6 * u, 10 + 4 * u)), V((-1, -18, 3.0 + 1.5 * u)), 30, 8.0)
    a = t - hit
    st.shake = .035 * grow * (t < throw) + (.24 * max(0, 1 - (a - .2) / 1.6) if a > .2 else 0); st.flash = .9 * max(0, 1 - abs(a - .06) / .2)
    st.craters = [((SPH_HIT.x, SPH_HIT.y), 8.0, 1.6, clamp(a * 4))] if a > 0 else []
    def f(fx, c):
        r = .1 + 1.55 * grow
        if t < throw:
            center = V((0, 0, 0)) + top if t > .4 else c.hands
            center = c.hands.lerp(HOVER + V((0, -.3, 3.1 + 1.55 * grow)), 1 - ramp(t, 2.3, throw))
            fx.orb(center, r, t, B, BH, 1.0 + .2 * grow, int(4 + 8 * grow)); fx.gather(center, t, ramp(t, .2, 1.0), 3.5 + 2 * grow, BH, 120)
            fx.aura(c.chest, t, .5 + .35 * grow, G, 3.2, 1.0); fx.lightning(center, c.hand('L'), int(t * 22), .2); fx.lightning(center, c.hand('R'), int(t * 22) + 1, .2)
        elif t < hit:
            u = (t - throw) / (hit - throw); start = HOVER + V((0, -1.2, 2.3)); p = start.lerp(SPH_HIT, u * u * .35 + u * .65)
            fx.orb(p, r, t, B, BH, 1.2, 9); fx.trail([start.lerp(SPH_HIT, max(0, (u - i * .05)) ** 2 * .35 + max(0, u - i * .05) * .65) for i in range(9)], r * .8, B, BH)
            fx.aura(c.chest, t, .45, G, 3.0, 1.0)
        else:
            fx.explosion(SPH_HIT + V((0, 0, 1.8)), a, 6.5, B, BH, 21); fx.explosion(SPH_HIT + V((3, 2, 1)), a - .45, 2.8, B, BH, 22); fx.explosion(SPH_HIT + V((-4, -1, 1)), a - .7, 2.4, B, BH, 23)
            fx.shockwave(SPH_HIT + V((0, 0, .5)), a - .15, 30, BH, .4)
    st.fx.append(f)
    if t < throw and grow > .1: st.distort.append(('pt', tuple(HOVER + V((0, -.3, 3.1 + 1.55 * grow))), .4 + 2.2 * grow, 6 * grow))
    if 0 < a < 1.4: st.distort.append(('ring', tuple(SPH_HIT + V((0, 0, 1.8))), 2 + 20 * a, 14 * (1 - a / 1.4)))
    st.exposure = 1.0 - .15 * grow * (t < throw)
    return st

def land_z(t): return lin((0, 17.0), (.5, 13.0), (1.0, 0.0))(t)
def s16(t):
    """dive and meteor landing, then recovery"""
    hit = 1.0
    if t < hit:
        P = mix(M.DIVE, M.FALLFIST, ramp(t, .55, .92)); z = land_z(t) if t < .5 else 13.0 * (1 - ((t - .5) / .5) ** 1.6)
        if t > .86: P = mix(P, pose(M.LANDED, free=0.0), ramp(t, .9, 1.0))
    else: P = M.land((t - hit) * 1.05); z = 0
    st = State(P, (0, 1.0, z)); st.anger = 1.0; st.hide_pillars = {'A'}; st.shatter = {'B': (6.0, 1.5, 1.4)}; st.craters = [((9, -13), 4.6, .5, 1.0)]
    a = t - hit
    if a < 0:
        st.cam((5.0, -7.5, .9), V((0, 1.0, z * .9 + 1.0)), 30, 4.0, .08)
    else:
        u = smooth(clamp(a / 2.4)); st.cam(orbit((0, 1.0, 0), 34 - 52 * u, 7.6 - 2.2 * u, 1.9 - 1.3 * u), (0, .9, 1.1 + .4 * u), 32 + 10 * u, 2.8)
        st.craters.append(((0, 1.0), 5.2, .95, clamp(a * 10)))
    st.shake = .34 * max(0, 1 - a / .9) if a >= 0 else .02
    st.flash = .5 * max(0, 1 - abs(a - .02) / .1)
    def f(fx, c):
        if a < 0: fx.aura(c.chest, t, .6, G, 3.6, .9, V((0, 0, -30))); fx.trail([V((0, 1.0, land_z(0) if False else z + i * .75 + 1.2)) for i in range(12)], .6, G, GH); fx.wind(c.chest, V((0, 0, -30)), t)
        else:
            fx.aura(c.chest, t, .45 * (1 - ramp(a, .2, 1.6)), G, 3.0, 1.0)
            fx.shockwave((0, 1.0, .3), a, 14, GH, .55); fx.shockwave((0, 1.0, .3), a - .18, 8, WH, .8); fx.impact((0, .2, .3), a * .4, 3.0, GH, 15)
            fx.dust_puff((0, 1.0, 0), a, 4.6, 180, 2.4, 51); fx.cracks((0, 1.0, 0), clamp(a * 5), 1.4 * (1 - ramp(a, .6, 2.6)), t)
            for i in range(60):
                r = random.Random(i * 7); ang = r.uniform(0, 2 * PI); v = r.uniform(3, 8); vz = r.uniform(3, 8); sz = r.uniform(.08, .3)
                p = V((C(ang) * (1 + v * a), 1.0 + S(ang) * (1 + v * a), vz * a - 4.9 * a * a))
                if p.z > 0 or a < 1.0: fx.debris.get((p.x, p.y, max(sz * .3, p.z)), sz, (a * 6 + i, a * 4, i))
    st.fx.append(f)
    if 0 <= a < 1: st.distort.append(('ring', (0, 1.0, .4), 1 + 12 * a, 14 * (1 - a)))
    return st

BEAM_T = V((0, -30, 2.2))
def s17(t):
    """the Solar Gate: ritual, charge at the hip, beam, detonation"""
    mt = lin((0, 0), (1.0, 1.0), (1.55, 1.55), (2.9, 2.6), (3.05, 2.74), (5.6, 4.6), (6.6, 5.4))(t); st = State(M.solarbeam(mt), (0, 0, 0)); st.anger = 1.0; st.hide_pillars = {'A', 'B'}; c = Ctx(st)
    rel = 3.05; a = t - rel; reach = rel + .45; end = 5.5
    if t < 1.5:
        u = smooth(t / 1.5); st.cam(orbit((0, 0, 0), -14 + 30 * u, 6.8, 1.0), (0, 0, 2.0), 36, 2.8)
    elif t < rel - .05:
        u = smooth((t - 1.5) / 1.5); st.cam(orbit((0, 0, 0), -66 + 14 * u, 6.6 - 1.0 * u, 1.35), c.hands.lerp(c.head, .45), 46 + 10 * u, 1.8); st.focus = c.hands
    elif t < 4.3:
        u = smooth((t - rel) / 1.25); st.cam(orbit((0, -1.0, 0), 68 + 10 * u, 7.5 + 5.5 * u, 1.5 + u), (0, -3.0 - 3 * u, 1.9), 30, 5.6)
    else:
        u = smooth(clamp((t - 4.3) / 2.3)); st.cam(V((26 + 6 * u, -6, 8 + 3 * u)), V((0, -19, 3.5 + 1.5 * u)), 32, 8.0)
    ch = ramp(t, 1.45, 2.95)
    st.shake = .03 * ch if a < 0 else (.11 if t < end else 0) + .2 * max(0, 1 - abs(t - rel - .12) / .25) + (.2 * max(0, 1 - (t - reach) / 1.8) if t > reach else 0)
    st.flash = .7 * max(0, 1 - abs(a - .02) / .12) + .55 * max(0, 1 - abs(t - reach - .1) / .2)
    st.craters = [((0, -28), 7.0, 1.4, clamp((t - reach) * 3))] if t > reach else []
    def f(fx, c):
        mid = c.hands
        fx.aura(c.chest, t, .2 + .6 * ch * (1 - ramp(t, end, end + .8)), G, 3.4, 1.05)
        if .2 < t < 1.5:    # gate: two light ribbons traced by the hands
            for s in ('L', 'R'): fx.trail([Ctx(State(M.solarbeam(max(0, mt - i * .045)))).hand(s) for i in range(9)], .12, G, GH)
        if 1.45 < t < rel:
            fx.orb(mid, .06 + .36 * ch, t, B, BH, 1.0, int(2 + 7 * ch)); fx.gather(mid, t, ch, 2.6, BH, 90); fx.arcs(c.chest, t, 6 * ch, 1.1, 1.3)
            fx.levitate((0, 0, 0), t, .4 * ch, ch)
        if a >= 0 and t < end + .35:
            start = mid + V((0, -.25, 0)); d = BEAM_T - start; L = d.length * clamp(a / .45); fade = 1 - ramp(t, end - .1, end + .35)
            fx.beam(start, d, L, .5 * fade * (.6 + .4 * ramp(a, 0, .2)), t, B, BH, fade)
            fx.shockwave(start, a, 4.5, BH, 1.0, False); fx.levitate((0, 0, 0), t, .4, 1.0 + a * .5)
            fx.dust_puff((0, .8, 0), a, 3.0, 80, 1.6, 61)
        fx.explosion(BEAM_T + V((0, 0, .5)), t - reach, 6.0, B, BH, 33); fx.explosion(BEAM_T + V((4, 1, 0)), t - reach - .5, 2.6, B, BH, 34); fx.explosion(BEAM_T + V((-4.5, 2, .5)), t - reach - .85, 2.8, B, BH, 35)
        fx.cracks((0, 0, 0), ramp(t, 2.0, 3.3), .9 * ramp(t, 2.0, 3.0) * (1 - ramp(t, end, end + 1)), t)
    st.fx.append(f)
    if 1.6 < t < rel: st.distort.append(('hands', None, .9, 7 * ch))
    if 0 <= a < end - rel: st.distort.append(('line', (0, -1.0, 1.7, 0, -20, 2.0), 1.0, 7))
    st.exposure = 1.0 - .2 * ch * (1 - ramp(t, end, end + .8))
    return st

def s18(t):
    """aftermath: recovery, a last clenched fist, low angle"""
    fP = keys((0, M.G), (.7, pose(M.STAND, Torso=(-4, 0, 0), Head=(10, 0, 0))), (1.7, pose(M.STAND, Torso=(-4, 0, 0), Head=(12, 0, 0))), (2.2, M.VICT, 'snap'), (5.0, pose(M.VICT, mouth='')))
    P = fP(t); b = S(2.4 * t)
    P.update(M.hair(10 + 7 * b, 7 + 9 * S(2.4 * t - 1), 7 + 11 * S(2.4 * t - 2), 4 * S(1.3 * t)))
    st = State(P); st.hide_pillars = {'A'}; st.shatter = {'B': (6.0, 1.5, 1.4)}; st.craters = [((9, -13), 4.6, .5, 1.0), ((0, 1.0), 5.2, .28, 1.0)]
    c = Ctx(st); u = smooth(clamp(t / 4.2))
    st.cam(orbit((0, 0, 0), 30 - 44 * u, 4.4 + 2.6 * u, .5), c.chest + V((0, 0, .15 + .3 * u)), 40 - 8 * u, 2.0)
    st.anger = .9 - .6 * ramp(t, 2.4, 3.2); st.fade = 1 - ramp(t, 4.0, 4.6)
    st.fx.append(lambda fx, c: (fx.motes((0, 0, 0), t, 90, 4.5, GH, .1), fx.aura(c.chest, t, .3 * ramp(t, 2.1, 2.4), G, 3.0, .95), fx.shockwave((0, 0, .5), t - 2.15, 6, GH, .8)))
    st.shake = .08 * max(0, 1 - (t - 2.15) / .4) if t > 2.15 else 0
    return st

SHOTS = [('01_llegada', 3.6, s01), ('02_mirada', 2.2, s02), ('03_plantarse', 2.7, s03), ('04_concentracion', 1.9, s04), ('05_explosion_de_poder', 4.4, s05),
         ('06_carrera_y_dash', 2.8, s06), ('07_combinacion', round(combo_len, 2), s07), ('08_puno_electrico', 3.2, s08), ('09_defensa', 4.6, s09), ('10_despegue', 2.5, s10),
         ('11_vuelo', 5.0, s11), ('12_combate_aereo', 2.8, s12), ('13_bombardeo', 2.7, s13), ('14_onda_total', 2.7, s14), ('15_gran_esfera', 5.8, s15),
         ('16_impacto_meteoro', 3.6, s16), ('17_puerta_solar', 6.6, s17), ('18_final', 4.6, s18)]
