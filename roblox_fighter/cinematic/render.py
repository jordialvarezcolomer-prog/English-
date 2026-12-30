"""Render the trailer frames (Cycles, linear EXR + json of screen-space data for compositing). Resumable.
  python3 render.py                          all shots, 1280x720
  python3 render.py --shots 05,17 --every 8  quick test frames
  python3 render.py --res 3840x2160 --samples 256 --out out4k      4K master (use a GPU machine)
  python3 render.py --frames 05:40,17:80 --res 3840x2160 --out stills
"""
import bpy, os, sys, math, json, time, argparse
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view
ap = argparse.ArgumentParser()
ap.add_argument('--shots'); ap.add_argument('--every', type=int, default=1); ap.add_argument('--frames'); ap.add_argument('--res', default='1280x720')
ap.add_argument('--samples', type=int, default=24); ap.add_argument('--out', default='out'); ap.add_argument('--part', default='0/1'); ap.add_argument('--save-blend', action='store_true')
args = ap.parse_args()
import moves as M, stage as X, director as D
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = args.out if os.path.isabs(args.out) else os.path.join(HERE, args.out); os.makedirs(os.path.join(OUT, 'exr'), exist_ok=True)
FPS = D.FPS; scene = bpy.context.scene; rig = M.rig
rig.animation_data_clear()

# ---------------- scene set-up
arena = X.Arena(); fx = X.FX(None); X.sky_world()
cam = bpy.data.cameras.new('CineCam'); camo = bpy.data.objects.new('CineCam', cam); scene.collection.objects.link(camo); scene.camera = camo
cam.sensor_width = 36; cam.dof.use_dof = True
lc = X.collection('Lights_Key')
def sun(name, color, power, direction, angle):
    l = bpy.data.lights.new(name, 'SUN'); l.color = color; l.energy = power; l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); lc.objects.link(o); o.rotation_euler = Vector(direction).to_track_quat('Z', 'Y').to_euler(); return o
sun('SunKey', (1.0, .62, .36), 3.4, X.SUN_DIR, 3)
sun('FrontFill', (.62, .70, 1.0), 1.15, (.45, -.75, .45), 20)
sun('SkyRim', (.55, .35, 1.0), 1.3, (.75, .55, .35), 6)
# characters' own drivers would override visibility set here
for o in M.parts:
    if o.animation_data:
        for d in list(o.animation_data.drivers): o.animation_data.drivers.remove(d)
if rig.animation_data:
    for d in list(rig.animation_data.drivers):
        if d.data_path.startswith('pose.bones["Brow') or d.data_path.startswith('pose.bones["Eye'): rig.animation_data.drivers.remove(d)

W, H = map(int, args.res.split('x'))
VERTICAL = H > W
# 9:16 framing per shot: (sensor height in mm = how far out, how much to re-centre on the subject, subject)
VFRAME = {'02': (36, 1.0, 'head'), '05': (38, 1.0, 'chest'), '06': (36, .9, 'chest'), '07': (40, .9, 'chest'),
          '08': (42, .7, 'chest'), '09': (44, 1.0, 'chest'), '11': (38, 1.0, 'chest'), '15': (44, .9, 'chest'),
          '15b': (58, 1.0, 'mid'), '16': (40, 1.0, 'chest'), '17': (40, .9, 'chest'), '17b': (52, .55, 'chest')}
vkey = ['']
def frame_vertical(st, c):
    h, k, who = VFRAME.get(vkey[0], (40, .8, 'chest'))
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = h; cam.shift_x = 0
    bpy.context.view_layer.update()
    p = c.head if who == 'head' else c.chest if who == 'chest' else (Vector(st.cam_tgt) + c.chest) / 2 if who == 'mid' else Vector(st.cam_tgt)
    v = world_to_camera_view(scene, camo, Vector(p))
    cam.shift_x = (v.x - .5) * W / H * k if v.z > 0 else 0
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100; r.fps = FPS
cy = scene.cycles; cy.device = 'CPU'; cy.samples = args.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 24; cy.sample_clamp_indirect = 6.0; cy.blur_glossy = 1.0; cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.film_transparent = False
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'; r.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'Standard'

# ---------------- apply a state, with keys on neighbouring frames for motion blur
def secondary(shot_fn, t, st):
    """hair and belt drag from the body's own motion (sampled a moment earlier)"""
    a = D.Ctx(shot_fn(max(0, t - .09))); b = D.Ctx(st)
    v = (b.H['Torso'] - a.H['Torso']) / .09
    if v.length > 40: v = v * 0
    fwd = b.fwd; f = v.dot(fwd); side = v.dot(Vector((-fwd.y, fwd.x, 0)))
    lift = max(-25, min(38, f * 3.2 - v.z * 3.6)); sw = max(-20, min(20, side * 2.6))
    P = dict(st.P)
    for i, n in enumerate(('HairA', 'HairB', 'HairC')):
        base = P.get(n, (0, 0, 0))
        if isinstance(base, tuple): P[n] = (base[0] + lift * (.55, .5, .5)[i] + 2.5 * math.sin(t * 9 - i), base[1] + sw * (.5, .45, .45)[i], base[2])
    wind = max(0, f) * 3.5 + abs(v.z) * 2 + 3 * math.sin(t * 7)
    for k, n in enumerate(('BeltA', 'BeltB')): P[n] = (max(-20, min(80, wind + 5 * math.sin(t * 13 + k * 2))), sw * .6 + (k * 2 - 1) * 4, 0)
    st.P = P

def cam_matrix(st, t):
    loc = st.cam_loc.copy(); tgt = st.cam_tgt.copy(); sh = st.shake
    if sh > 0:
        n = lambda k: noise.noise(Vector((t * 17.0, k * 9.3, 0)))
        d = (tgt - loc).length
        off = Vector((n(1), n(2), n(3))) * sh * d * .12; tgt += off; loc += off * .35
    q = (tgt - loc).to_track_quat('-Z', 'Y')
    from mathutils import Quaternion
    q = q @ Quaternion((0, 0, 1), st.roll + (noise.noise(Vector((t * 13, 5, 0))) * sh * .12))
    return loc, q

def near_limit(st):
    d = (st.cam_loc - Vector(st.focus if st.focus is not None else st.cam_tgt)).length
    return d + .3 if st.lens >= 58 else 1.6

def apply_state(shot_fn, t, frame, visible_update):
    """pose, camera and effects for time t, keyed at `frame`"""
    st = shot_fn(t); secondary(shot_fn, t, st); c = D.Ctx(st)
    M.apply(c.A, c.H)
    for s, sg in (('L', 1), ('R', -1)):
        pb = rig.pose.bones[f'Brow.{s}']; pb.rotation_mode = 'QUATERNION'
        from mathutils import Matrix, Quaternion
        pb.matrix_basis = pb.matrix_basis @ Matrix.Translation((0, -.035 * st.anger, 0)) @ Quaternion((0, 0, 1), sg * .34 * st.anger).to_matrix().to_4x4()
        e = rig.pose.bones[f'Eye.{s}']; e.scale = (1, 1 - .55 * st.squint, 1)
    for n in M.ORDER:
        pb = rig.pose.bones[n]
        for path in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(path, frame=frame)
    loc, q = cam_matrix(st, t); camo.rotation_mode = 'QUATERNION'; camo.location = loc; camo.rotation_quaternion = q; cam.lens = st.lens
    camo.keyframe_insert('location', frame=frame); camo.keyframe_insert('rotation_quaternion', frame=frame); cam.keyframe_insert('lens', frame=frame)
    if VERTICAL: frame_vertical(st, c); cam.keyframe_insert('shift_x', frame=frame)
    arena.update(st)
    for o, _, _ in arena.tiles: pass
    fx.begin()
    for f in st.fx: f(fx, c)
    for P, pos, yaw, col, al in st.ghosts:
        g = D.Ctx(D.State(P, pos, yaw)); fx.ghost(g.A, g.H, col, al)
    fx.end(camo.location, near_limit(st))
    return st, c

def moving_objects():
    for p in fx.pools:
        for o in p.objs[:p.used]: yield o
    for o in fx.lights[:fx.nl]: yield o
    for key, (_, blocks, _) in arena.pillars.items():
        for b in blocks: yield b[0]
def key_objects(frame):
    for o in moving_objects():
        o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_euler', frame=frame); o.keyframe_insert('scale', frame=frame)

def screen(p):
    v = world_to_camera_view(scene, camo, Vector(p)); return [v.x * W, (1 - v.y) * H, v.z]
def screen_radius(p, radius):
    p = Vector(p); right = camo.matrix_world.to_3x3() @ Vector((1, 0, 0)); a = screen(p); b = screen(p + right * radius)
    return math.hypot(a[0] - b[0], a[1] - b[1])

def render_frame(sname, fn, dur, i, path):
    t = i / FPS; frame = i + 10
    vkey[0] = sname[:2] + ('b' if (sname[:2] == '15' and i >= 60) or (sname[:2] == '17' and i >= 68) else '')
    rig.animation_data_clear(); cam.animation_data_clear(); camo.animation_data_clear()
    for o in list(scene.collection.all_objects):
        if o != rig and o != camo and o.type != 'MESH' and o.type != 'LIGHT': continue
        if o.animation_data and o.animation_data.action: o.animation_data_clear()
    # neighbours first, the frame itself last so that its visibility and mesh data win
    for dt, fr in ((-1, frame - 1), (1, frame + 1)):
        apply_state(fn, max(0, t + dt / FPS), fr, False); key_objects(fr)
    st, c = apply_state(fn, t, frame, True); key_objects(frame)
    scene.frame_set(frame)
    fx.begin()                                   # frame_set re-evaluates keys; restate non-keyed data
    for f in st.fx: f(fx, c)
    for P, pos, yaw, col, al in st.ghosts:
        g = D.Ctx(D.State(P, pos, yaw)); fx.ghost(g.A, g.H, col, al)
    fx.end(camo.location, near_limit(st))
    yell = st.P.get('mouth') == 'yell'; palms = st.P.get('palms', 0) > .5
    for o in M.parts:
        if o.name.startswith('Palm_'): o.hide_render = not palms
        elif o.name.startswith(('Fist_', 'FingerLines_')): o.hide_render = palms
        elif o.name.endswith('_Yell'): o.hide_render = not yell
        elif o.name in ('Mouth', 'Teeth', 'Tongue'): o.hide_render = yell
    bpy.context.view_layer.update()
    focus = st.focus if st.focus is not None else st.cam_tgt
    cam.dof.focus_distance = (Vector(focus) - camo.location).length; cam.dof.aperture_fstop = st.fstop
    r.filepath = path; bpy.ops.render.render(write_still=True)
    # data for the compositor
    info = {'exposure': st.exposure, 'flash': st.flash, 'fade': st.fade, 'zoomblur': st.zoomblur, 'shake': st.shake, 'distort': [], 't': t, 'shot': sname}
    info['center'] = screen(c.chest)[:2]
    for d in st.distort:
        kind, ref, rad, amp = d
        if amp <= .1: continue
        if kind == 'line':
            a, b = screen(ref[:3]), screen(ref[3:]); info['distort'].append(['line', a, b, screen_radius(ref[:3], rad), amp]); continue
        p = c.foot(ref[4]) if kind == 'hand' and ref.startswith('foot') else c.hand(ref) if kind == 'hand' else c.hands if kind == 'hands' else Vector(ref)
        s = screen(p)
        if s[2] > 0: info['distort'].append(['ring' if kind == 'ring' else 'pt', s, screen_radius(p, rad), amp])
    sp = screen(camo.location + X.SUN_DIR * 100); info['sun'] = sp
    # quality-control facts: where the head/feet land on screen, and limb clipping
    pts = [screen(c.head + Vector((0, 0, .5))), screen(c.head), screen(c.chest), screen(c.foot('L')), screen(c.foot('R'))]
    info['qc'] = {'screen': pts}
    json.dump(info, open(path[:-4] + '.json', 'w'))

shots = [s for s in D.SHOTS if not args.shots or s[0][:2] in args.shots.split(',')]
jobs = []
for sname, dur, fn in shots:
    n = int(round(dur * FPS)); jobs += [(sname, fn, dur, i) for i in range(0, n, args.every)]
if args.frames:
    jobs = []
    for spec in args.frames.split(','):
        sh, i = spec.split(':'); sname, dur, fn = [s for s in D.SHOTS if s[0].startswith(sh)][0]; jobs.append((sname, fn, dur, int(i)))
k, m = map(int, args.part.split('/')); jobs = jobs[k::m]
print('frames to render:', len(jobs), flush=True)
t0 = time.time(); done = 0
for sname, fn, dur, i in jobs:
    path = os.path.join(OUT, 'exr', f'{sname}_{i:04d}.exr')
    if os.path.exists(path) and os.path.exists(path[:-4] + '.json'): continue
    render_frame(sname, fn, dur, i, path); done += 1
    print(f'FRAME {sname} {i} avg {(time.time() - t0) / done:.1f}s', flush=True)
print('RENDER DONE', done, time.time() - t0)
if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'trailer_scene.blend'))
