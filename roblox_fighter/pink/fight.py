"""A ~10 s test fight: golden fighter (left) against the pink brawler (right), with their techniques.
  python3 fight.py [--res 854x480 --samples 10 --frames 0,60,120 --out out_fight]     render (resumable)
  python3 fight.py --video [--out out_fight]                                          composite, sound, fight.mp4"""
import os, sys, math, json, time, random, argparse, subprocess, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); CINE = os.path.join(ROOT, 'cinematic')
ap = argparse.ArgumentParser(); ap.add_argument('--res', default='854x480'); ap.add_argument('--samples', type=int, default=10)
ap.add_argument('--frames'); ap.add_argument('--out', default='out_fight'); ap.add_argument('--video', action='store_true')
args = ap.parse_args(); OUT = os.path.join(HERE, args.out); FPS = 24; DUR = 10.5; N = int(DUR * FPS)

# (time, kind) used both for effects and for the soundtrack
SOUNDS = [(0.15, 'charge', .9, .35), (1.15, 'whoosh', .7, .9), (1.95, 'boom', 1.4, 1.0), (2.45, 'hit', 0, .9), (2.75, 'hit', 0, .9), (3.05, 'hit', 0, .8),
          (3.30, 'whoosh', .35, .9), (3.55, 'zap', .4, .8), (3.85, 'boom', .8, .9), (4.45, 'whoosh', .5, 1.0), (4.70, 'boom', 1.0, 1.0),
          (5.15, 'charge', 1.3, .65), (5.35, 'zap', 1.0, .8), (6.45, 'boom', .7, .7), (6.45, 'beam', 1.9, .55), (8.35, 'boom', 2.0, 1.0), (8.55, 'boom', 1.2, .6),
          (9.15, 'zap', .7, .6), (9.55, 'charge', .7, .4)]

def make_video():
    png = os.path.join(OUT, 'png')
    subprocess.run([sys.executable, os.path.join(CINE, 'post.py'), OUT], check=True)
    src = open(os.path.join(CINE, 'audio.py')).read()
    ns = {}; exec('import numpy as np\nSR = 44100; rng = np.random.default_rng(4)\n' + src[src.index('def t_('):src.index('def add(')] + src[src.index('def boom('):src.index('at = 0.0')], ns)
    import numpy as np
    SR = 44100; mixbus = np.zeros(int((DUR + 2) * SR), np.float32)
    def add(at, x, g):
        i = int(at * SR); n = min(len(x), len(mixbus) - i); mixbus[i:i + n] += x[:n] * g
    for at, kind, d, g in SOUNDS:
        add(at, ns['hit']() if kind == 'hit' else ns['boom'](d) if kind == 'boom' else ns[kind](d), g * .8)
    drone = ns['lowpass'](ns['noise'](DUR + 1), 110) * 1.4; mixbus[:len(drone)] += drone * .3
    mixbus = np.tanh(mixbus[:int(DUR * SR)] * .75); mixbus *= .84 / np.abs(mixbus).max()
    fade = int(.2 * SR); mixbus[:fade] *= np.linspace(0, 1, fade); mixbus[-fade:] *= np.linspace(1, 0, fade)
    wav = os.path.join(OUT, 'fight.wav')
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mixbus * 32000).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-i', os.path.join(png, 'f_%04d.png'), '-i', wav, '-vf', 'scale=1280:720:flags=lanczos,unsharp=5:5:0.4',
                    '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', os.path.join(HERE, 'fight.mp4')], check=True)
    print('video ok')
if args.video: make_video(); sys.exit()

os.makedirs(os.path.join(OUT, 'exr'), exist_ok=True)
sys.path.insert(0, CINE); sys.path.insert(0, HERE)
_argv, sys.argv = sys.argv, sys.argv[:1]
import bpy
from mathutils import Vector, Quaternion, Matrix, noise
import moves as M, stage as X, director as D
os.environ['PINK_APPEND'] = '1'
import anim as K                                   # the pink brawler
sys.argv = _argv
S, C, PI = math.sin, math.cos, math.pi
V = Vector; lin, ramp, clamp, mul = D.lin, M.ramp, M.clamp, X.mul
GOLD, GOLD_HI, BLUE, BLUE_HI, WHITE = X.GOLD, X.GOLD_HI, X.BLUE, X.BLUE_HI, X.WHITE
PINK, PINK_HI, PURPLE = (1.0, .05, .40), (1.0, .42, .80), (.38, .04, .95)
scene = bpy.context.scene; grig = M.rig; prig = K.rig; grig.animation_data_clear()

# ---------------------------------------------------------------- choreography
def track(*segs, mixer=None, blend=.12):
    """segs: (start, function, local_start, rate). Cross-fades between consecutive moves."""
    def f(t):
        i = max(k for k, s in enumerate(segs) if s[0] <= t or k == 0)
        def at(k): s = segs[k]; return dict(s[1](max(0.0, s[2] + (t - s[0]) * s[3])))
        P = at(i)
        if i and t - segs[i][0] < blend: P = mixer(at(i - 1), P, (t - segs[i][0]) / blend)
        return P
    return f
const = lambda P: (lambda t: P)
gold_air = M.pose(M.DASH if hasattr(M, 'DASH') else M.AIRUP, free=1.0, air=.9)
gold_pose = track((0, M.idle, 0, 1), (1.05, const(M.CROUCH), 0, 1), (1.45, const(M.pose(M.JAB_R, free=1.0, air=1.0, flat=0.0)), 0, 1),
                  (2.2, M.punches, .15, 1.25), (3.05, M.uppercut, .35, 1.0), (3.9, M.knock, .42, 1.0), (4.72, M.knock, .42, 1.15),
                  (5.2, M.power, .5, 1.6), (6.15, M.blast, 1.25, 1.55), (6.5, const(M.FIRE), 0, 1), (8.35, M.knock, .45, .8),
                  (9.0, M.idle, 0, 1), mixer=M.mix)
pink_pose = track((0, K.smirk, .3, 1), (1.05, K.dash, .25, 1), (1.45, const(K.pose(K.PH, free=1.0, air=1.0, flat=0.0, y=0.0)), 0, 1),
                  (2.25, K.block, .1, 1.3), (3.15, K.teleport, .15, 1.0), (3.6, K.hook, .22, 1.0), (4.15, K.stretch_punch, .15, 1.05),
                  (5.15, K.charge, .25, 1.6), (6.3, K.energy_attack, 1.45, 1.0), (6.62, const(K.THRUST), 0, 1), (8.35, K.impact, .3, .9),
                  (9.0, K.regen, .1, 1.7), mixer=K.mix)
def hermite(*kf):
    """smoothed position track [(t, (x, y, z))]"""
    def f(t):
        if t <= kf[0][0]: return V(kf[0][1])
        for (a, va), (b, vb) in zip(kf, kf[1:]):
            if t <= b: u = (t - a) / (b - a); u = u * u * (3 - 2 * u); return V(va).lerp(V(vb), u)
        return V(kf[-1][1])
    return f
gpos = hermite((0, (-3.1, 0, 0)), (1.15, (-3.1, 0, 0)), (1.95, (-.95, 0, .5)), (2.3, (-1.05, 0, 0)), (3.2, (-.75, 0, 0)), (3.85, (-.75, 0, 0)), (4.25, (-2.3, 0, 0)),
               (4.7, (-2.3, 0, 0)), (5.15, (-3.7, 0, 0)), (6.5, (-3.6, 0, 0)), (8.35, (-3.85, 0, 0)), (8.95, (-4.7, 0, 0)), (10.5, (-3.0, 0, 0)))
ppos = hermite((0, (3.1, 0, 0)), (1.15, (3.1, 0, 0)), (1.95, (.95, 0, .5)), (2.3, (.85, 0, 0)), (3.05, (.95, 0, 0)), (3.38, (.95, 0, 0)), (3.55, (-2.45, .25, 0)),
               (4.05, (-2.3, .25, 0)), (4.1, (.55, 0, 0)), (5.15, (1.1, 0, 0)), (5.5, (3.6, 0, 0)), (8.35, (3.7, 0, 0)), (8.95, (4.3, 0, 0)), (10.5, (2.9, 0, 0)))
def gyaw(t): return 72 if not (3.6 < t < 4.1) else -72
def pyaw(t): return -68 if not (3.45 < t < 4.1) else 68
def gstate(t):
    P = gold_pose(t); P['x'] = 0; P['y'] = P.get('y', 0) * .4
    return D.State(P, gpos(t), gyaw(t))
def pfn(t):
    P = pink_pose(t); P['x'] = 0; P['y'] = P.get('y', 0) * .35; P['_yaw'] = pyaw(t); P['_pos'] = ppos(t)
    if 3.6 <= t < 4.1: P.pop('g', None)
    return P
psim = K.Sim(pfn)

def gold_secondary(t, st):
    a = D.Ctx(gstate(max(0, t - .09))); b = D.Ctx(st); v = (b.H['Torso'] - a.H['Torso']) / .09
    if v.length > 40: v = v * 0
    f = v.dot(b.fwd); lift = max(-25, min(38, f * 3.2 - v.z * 3.6)); P = dict(st.P)
    for i, n in enumerate(('HairA', 'HairB', 'HairC')):
        base = P.get(n, (0, 0, 0))
        if isinstance(base, tuple): P[n] = (base[0] + lift * .5 + 2.5 * S(t * 9 - i), base[1], base[2])
    st.P = P

class PC:
    """pink character points in world space"""
    def __init__(c, A, H): c.A, c.H = A, H
    def hand(c, s): return c.H[f'Hand.{s}'] + c.A[f'Hand.{s}'] @ V((0, 0, -.16))
    @property
    def hands(c): return (c.hand('L') + c.hand('R')) / 2
    @property
    def chest(c): return c.H['Chest'] + c.A['Chest'] @ V((0, 0, .1))
    @property
    def head(c): return c.H['Head'] + c.A['Head'] @ V((0, 0, .45))

# ---------------------------------------------------------------- camera
cam_pos = hermite((0, (0, -13.0, 2.7)), (1.1, (0, -9.4, 2.0)), (1.95, (.8, -6.2, 1.5)), (2.35, (1.5, -6.8, 1.9)), (3.2, (-1.7, -6.6, 2.1)),
                  (3.85, (-1.9, -6.4, 1.6)), (4.45, (.9, -8.4, 2.0)), (5.1, (-.6, -9.6, 2.0)), (5.4, (-.5, -5.0, 1.3)), (5.79, (-.9, -4.6, 1.5)),
                  (5.8, (.6, -5.4, 1.7)), (6.3, (1.0, -5.2, 2.1)), (6.55, (0, -12.0, 2.4)), (8.3, (0, -9.8, 2.6)), (8.9, (0, -15.5, 4.6)), (9.6, (0, -11.0, 2.4)), (10.5, (0, -10.0, 2.2)))
cam_aim = hermite((0, (0, 0, 1.6)), (1.1, (0, 0, 1.6)), (1.95, (0, 0, 2.0)), (2.35, (0, 0, 1.6)), (3.2, (-.2, 0, 1.6)), (3.85, (-1.3, 0, 1.6)),
                  (4.45, (-.9, 0, 1.5)), (5.1, (-1.2, 0, 1.4)), (5.4, (-3.5, 0, 1.7)), (5.79, (-3.6, 0, 1.8)), (5.8, (3.5, 0, 2.0)), (6.3, (3.5, 0, 2.0)),
                  (6.55, (0, 0, 1.7)), (8.3, (0, 0, 1.7)), (8.9, (0, 0, 1.8)), (9.6, (0, 0, 1.6)), (10.5, (0, 0, 1.6)))
cam_lens = D.lin((0, 40), (1.95, 38), (3.85, 42), (5.1, 40), (5.45, 50), (6.3, 52), (6.55, 40), (8.9, 36), (10.5, 45))
SHAKES = [(1.95, .5, .10), (2.45, .25, .04), (2.75, .25, .04), (3.05, .25, .05), (3.85, .4, .08), (4.70, .6, .11), (6.45, .4, .06), (8.35, 1.3, .12)]
def shake_at(t):
    s = sum(a * max(0, 1 - (t - t0) / d) ** 2 for t0, d, a in SHAKES if t0 <= t < t0 + d)
    if 6.5 < t < 8.35: s += .022 + .02 * ramp(t, 7.2, 8.3)
    return s

# ---------------------------------------------------------------- scene
arena = X.Arena(); fx = X.FX(None); X.sky_world()
for k in ('core', 'soft'): pass
cam = bpy.data.cameras.new('FightCam'); camo = bpy.data.objects.new('FightCam', cam); scene.collection.objects.link(camo); scene.camera = camo
cam.sensor_width = 36
lc = X.collection('Lights_Key')
def sun(name, color, power, direction, angle):
    l = bpy.data.lights.new(name, 'SUN'); l.color = color; l.energy = power; l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); lc.objects.link(o); o.rotation_euler = V(direction).to_track_quat('Z', 'Y').to_euler(); return o
sun('SunKey', (1.0, .62, .36), 3.0, X.SUN_DIR, 3); sun('FrontFill', (.66, .72, 1.0), 1.35, (.35, -.8, .45), 20); sun('SkyRim', (.55, .35, 1.0), 1.3, (.75, .55, .35), 6)
for o in M.parts:
    if o.animation_data:
        for d in list(o.animation_data.drivers): o.animation_data.drivers.remove(d)
if grig.animation_data:
    for d in list(grig.animation_data.drivers):
        if d.data_path.startswith('pose.bones["Brow') or d.data_path.startswith('pose.bones["Eye'): grig.animation_data.drivers.remove(d)

W, H = map(int, args.res.split('x'))
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; r.fps = FPS
cy = scene.cycles; cy.device = 'CPU'; cy.samples = args.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .05; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 24; cy.sample_clamp_indirect = 6.0; cy.blur_glossy = 1.0; cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.film_transparent = False
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'; r.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'Standard'

# ---------------------------------------------------------------- effects
HITS = [(2.45, 'g', 'R', GOLD_HI, .9), (2.75, 'g', 'L', GOLD_HI, .9), (3.05, 'g', 'R', GOLD_HI, 1.0), (3.85, 'p', 'L', PINK_HI, 1.3), (4.70, 'p', 'R', PINK_HI, 1.7)]
def effects(t, g, p):
    fx.motes((0, 0, 0), t, 46, 7.5, mul(GOLD_HI, .5), .15)
    # opening auras
    if t < 1.9:
        k = .25 + .45 * ramp(t, .2, 1.3)
        fx.aura(g.chest, t, k * .8, GOLD, 3.0, .8); fx.aura(p.chest, t + 3, k, PINK, 3.2, .9)
    if 1.2 < t < 1.95:
        for c, col, hi in ((g, GOLD, GOLD_HI), (p, PINK, PINK_HI)):
            sgn = -1 if c is g else 1
            fx.trail([c.chest + V((sgn * i * .55, .2, -i * .06)) for i in range(5)], .42, col, hi, .7)
    # the clash
    a = t - 1.95; mid = V((0, -.1, 2.0))
    fx.impact(mid, a, 1.35, WHITE, 3); fx.shockwave(mid, a, 7.5, PINK_HI, .8, ground=False, alpha=.35); fx.shockwave((0, 0, .1), a - .05, 9, GOLD_HI, .7)
    if 0 <= a < .5:
        for i in range(6): fx.lightning(mid, mid + V((C(i * 1.05 + t * 9) * 2.2, -.2, S(i * 1.05 + t * 9) * 1.7)), i + int(t * 24), .25, .03, PINK_HI if i % 2 else GOLD_HI, 8, 7)
    for th, who, side, col, size in HITS:
        c = g if who == 'g' else p; other = p if who == 'g' else g
        if 0 <= t - th < .34:
            pt = c.hand(side).lerp(other.chest, .25); fx.impact(pt, t - th, size, col, int(th * 10))
    if .0 < t - 4.70 < 1.0:
        fx.shockwave((g.chest.x, 0, .1), t - 4.70, 4.5, PINK_HI, .9); fx.dust_puff((g.chest.x, 0, 0), t - 4.70, 1.4) if hasattr(fx, 'dust_puff') else None
    # vanish and reappear
    for th, pos in ((3.33, V((.95, 0, 1.6))), (3.55, V((-2.45, .25, 1.6)))):
        a = t - th
        if 0 <= a < .3:
            fx.impact(pos, a, 1.1, PINK_HI, 9)
            for i in range(8): fx.lightning(pos + V((C(i) * .2, 0, S(i * 2) * 1.2)), pos + V((C(i * 2.3) * 1.1, -.2, S(i * 1.7) * 1.4)), i + int(t * 24), .18, .016, PURPLE, 7, 5)
    # power up
    if 5.15 < t < 8.4:
        k = ramp(t, 5.15, 5.8) * (1 - ramp(t, 8.25, 8.4))
        fx.aura(g.chest, t, .95 * k, GOLD, 3.6, 1.0); fx.aura(p.chest, t + 3, .85 * k, PINK, 3.6, 1.1)
        fx.arcs(g.chest, t, 6 * k, 1.0, 1.4); fx.arcs(p.chest, t + 1.7, 6 * k, 1.1, 1.5, PINK_HI)
        fx.arcs((g.chest.x, 0, .7), t + 4.1, 3 * k, 1.0, .7, ground=True); fx.arcs((p.chest.x, 0, .7), t + 6.3, 3 * k, 1.0, .7, PURPLE, ground=True)
    if 5.3 < t < 6.45:
        k = ramp(t, 5.3, 6.4)
        fx.orb(g.hands, .08 + .34 * k, t, BLUE, BLUE_HI, 1.0, 4); fx.gather(g.hands, t, k)
        fx.orb(p.hands, .08 + .44 * k, t + 2, PINK, PINK_HI, 1.0, 4); fx.gather(p.hands, t + 1, k, 1.6, PINK_HI)
    # the beam struggle
    if 6.45 <= t < 8.4:
        a0, b0 = g.hands + V((.2, 0, 0)), p.hands + V((-.2, 0, 0))
        mx = D.lin((6.45, 0.0), (6.75, .1), (7.1, -.9), (7.5, .7), (7.9, -.35), (8.35, .05))(t)
        meet = V((mx, (a0.y + b0.y) / 2, (a0.z + b0.z) / 2)); grow = ramp(t, 6.45, 6.72); fade = 1 - ramp(t, 8.3, 8.4)
        for start, col, hi, off in ((a0, BLUE, BLUE_HI, 0), (b0, PINK, PINK_HI, 5)):
            d = meet - start; fx.beam(start, d, d.length * grow, .24 + .05 * ramp(t, 7.4, 8.3), t + off, col, hi, fade)
        if grow > .99:
            fx.orb(meet, .42 + .5 * ramp(t, 7.2, 8.35), t * 1.3, PURPLE, WHITE, .9, 7)
            for i in range(5): fx.lightning(meet, meet + V((C(i * 1.3 + t * 7) * 2.0, S(i + t * 5) * .8, S(i * 1.3 + t * 7) * 2.0)), i + int(t * 24), .3, .025, PURPLE, 8, 7)
            fx.shockwave((mx, 0, .1), (t * 1.6) % .9 / 1.3, 3.5, PINK_HI, 1.2, alpha=.5)
    fx.explosion(V((.05, 0, 1.9)), t - 8.35, 2.3, PURPLE, PINK_HI, 4)
    # regeneration goo and the last word
    if 9.05 < t < 10.3:
        k = ramp(t, 9.05, 9.2) * (1 - ramp(t, 10.0, 10.3)); sh = p.H['UpperArm.R']
        rnd = random.Random(12)
        for i in range(int(46 * k)):
            ph = (t * rnd.uniform(1.0, 2.2) + rnd.random()) % 1; d = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
            q = sh + d * (.9 * (1 - ph) + .08); sz = .05 * (1 - ph) + .015
            fx.mote.get(q, (sz, sz, sz), color=mul(PINK_HI, 3), alpha=.9)
        fx.light(sh + V((0, -.6, 0)), PINK, 90 * k, .5)

def craters_at(t):
    out = []
    if t > 1.95: out.append(((0, 0), 2.6, .22, ramp(t, 1.95, 2.2)))
    if t > 4.7: out.append(((-3.4, 0), 1.8, .18, ramp(t, 4.7, 4.95)))
    if t > 8.35: out.append(((0, 0), 4.6, .55, ramp(t, 8.35, 8.75)))
    return out

# ---------------------------------------------------------------- one frame
def apply_frame(t, frame, sim_pose=None):
    st = gstate(t); gold_secondary(t, st); g = D.Ctx(st)
    M.apply(g.A, g.H)
    for n in M.ORDER:
        pb = grig.pose.bones[n]
        for path in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(path, frame=frame)
    if sim_pose is None:                                   # neighbouring sub-frame: same springs, pose at time t
        P = pfn(t); A, Hh, Sc = K.solve(P, {n: q for n, q in psim_rot.items()})
    else: P, A, Hh, Sc = sim_pose
    K.apply(A, Hh, Sc, P, frame=frame); p = PC(A, Hh)
    loc, tgt = cam_pos(t), cam_aim(t); sh = shake_at(t)
    if sh > 0:
        n = lambda k: noise.noise(V((t * 17.0, k * 9.3, 0))); off = V((n(1), n(2), n(3))) * sh * (tgt - loc).length * .12; tgt = tgt + off; loc = loc + off * .35
    camo.rotation_mode = 'QUATERNION'; camo.location = loc; camo.rotation_quaternion = (tgt - loc).to_track_quat('-Z', 'Y'); cam.lens = cam_lens(t)
    camo.keyframe_insert('location', frame=frame); camo.keyframe_insert('rotation_quaternion', frame=frame); cam.keyframe_insert('lens', frame=frame)
    fake = D.State(st.P); fake.craters = craters_at(t)
    arena.update(fake); fx.begin(); effects(t, g, p); fx.end(camo.location, 1.6)
    return st, g, p, loc, tgt, sh

def moving():
    for pool in fx.pools:
        for o in pool.objs[:pool.used]: yield o
    for o in fx.lights[:fx.nl]: yield o
def key_objects(frame):
    for o in moving():
        o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_euler', frame=frame); o.keyframe_insert('scale', frame=frame)

def screen(p):
    v = world_to_camera_view(scene, camo, V(p)); return [v.x * W, (1 - v.y) * H, v.z]
from bpy_extras.object_utils import world_to_camera_view
psim_rot = {}
hidden_pillars = {'A'}
def render_frame(i, path):
    global psim_rot
    t = i / FPS; frame = i + 10
    for ob in (grig, prig, camo, cam): ob.animation_data_clear() if ob not in (grig, prig) else None
    for ob in (grig, prig):
        if ob.animation_data and ob.animation_data.action: ob.animation_data.action = None
    for o in list(scene.collection.all_objects):
        if o.type in ('MESH', 'LIGHT') and o.animation_data and o.animation_data.action: o.animation_data_clear()
    pose = psim(t); psim_rot = {n: pose[1][n] for c in psim.c for n in c.names}
    for dt, fr in ((-1, frame - 1), (1, frame + 1)):
        apply_frame(max(0, t + dt / FPS), fr); key_objects(fr)
    st, g, p, loc, tgt, sh = apply_frame(t, frame, pose); key_objects(frame)
    for key, (_, blocks, _) in arena.pillars.items():
        for b in blocks: b[0].hide_render = key in hidden_pillars
    scene.frame_set(frame)
    fx.begin(); effects(t, g, p); fx.end(camo.location, 1.6)
    yell = st.P.get('mouth') == 'yell'; palms = st.P.get('palms', 0) > .5
    for o in M.parts:
        if o.name.startswith('Palm_'): o.hide_render = not palms
        elif o.name.startswith(('Fist_', 'FingerLines_')): o.hide_render = palms
        elif o.name.endswith('_Yell'): o.hide_render = not yell
        elif o.name in ('Mouth', 'Teeth', 'Tongue'): o.hide_render = yell
    bpy.context.view_layer.update()
    r.filepath = path; bpy.ops.render.render(write_still=True)
    info = {'exposure': 1.0 - .14 * ramp(t, 5.2, 6.4) * (1 - ramp(t, 8.3, 8.5)), 'fade': ramp(t, 0, .35) * (1 - ramp(t, 10.15, 10.5)), 'shake': sh, 't': t,
            'flash': sum(a * max(0, 1 - (t - t0) / .22) for t0, a in ((1.95, .22), (8.35, .45)) if t0 <= t < t0 + .22),
            'zoomblur': .05 * max(0, 1 - abs(t - 1.75) / .25) + .05 * max(0, 1 - abs(t - 8.4) / .2), 'center': screen(tgt)[:2], 'distort': []}
    if 6.45 < t < 8.4:
        for a, b in ((g.hands, V((0, 0, g.hands.z))), (p.hands, V((0, 0, p.hands.z)))):
            sa, sb = screen(a), screen(b); info['distort'].append(['line', sa, sb, W * .04, 4.0])
    if 0 < t - 1.95 < .5: s = screen((0, -.1, 2)); info['distort'].append(['ring', s, W * (.05 + (t - 1.95) * .9), 14 * (1 - (t - 1.95) / .5)])
    if 0 < t - 8.35 < .8: s = screen((0, 0, 1.9)); info['distort'].append(['ring', s, W * (.08 + (t - 8.35) * .7), 16 * (1 - (t - 8.35) / .8)])
    info['sun'] = screen(camo.location + X.SUN_DIR * 100)
    json.dump(info, open(path[:-4] + '.json', 'w'))

jobs = [int(x) for x in args.frames.split(',')] if args.frames else list(range(N))
print('frames:', len(jobs), flush=True); t0 = time.time(); done = 0
for i in jobs:
    path = os.path.join(OUT, 'exr', f'f_{i:04d}.exr')
    if os.path.exists(path) and os.path.exists(path[:-4] + '.json'): continue
    render_frame(i, path); done += 1
    print(f'FRAME {i} avg {(time.time() - t0) / done:.1f}s', flush=True)
print('RENDER DONE', done, time.time() - t0)
