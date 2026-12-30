"""Arena (destructible) and procedural energy effects. Everything is a deterministic function of the
state passed in each frame, pooled so that Cycles motion blur can be keyed across sub-frames."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise
import moves as M
S, C, PI = math.sin, math.cos, math.pi
SUN_DIR = Vector((-.55, .78, .26)).normalized()
FOG = (.16, .09, .17)

def collection(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c

# ------------------------------------------------------------------ shaders
class N:
    """tiny node-building helper"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.out = s.n('OutputMaterial')
    def n(s, kind, **kw):
        nd = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def math(s, op, a, b=None):
        nd = s.n('Math', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): nd.inputs[i].default_value = v
            else: s.nt.links.new(v, nd.inputs[i])
        return nd.outputs[0]
    def link(s, a, b): s.nt.links.new(a, b)

def energy_mat(name, mode):
    """Additive energy shader. Object colour = tint (may exceed 1 for HDR glow), object alpha = opacity.
    modes: core (solid glow), soft (bright centre, fading rim), rim (bright edge shell), flame (noisy, fades upward)"""
    g = N(name); info = g.n('ObjectInfo'); em = g.n('Emission'); g.link(info.outputs['Color'], em.inputs['Color'])
    fac = info.outputs['Alpha']
    lw = g.n('LayerWeight'); lw.inputs['Blend'].default_value = .5
    geo = g.n('NewGeometry')
    nz = g.n('TexNoise', noise_dimensions='4D'); nz.inputs['Scale'].default_value = 2.6 if mode == 'flame' else 3.4; nz.inputs['Detail'].default_value = 3
    g.link(geo.outputs['Position'], nz.inputs['Vector'])
    drv = nz.inputs['W'].driver_add('default_value').driver; drv.expression = 'frame*0.11'
    noisy = g.n('MapRange'); noisy.inputs['From Min'].default_value = .38; noisy.inputs['From Max'].default_value = .66
    g.link(nz.outputs['Fac'], noisy.inputs['Value'])
    if mode == 'core': strength = fac
    elif mode == 'soft': strength = g.math('MULTIPLY', fac, g.math('POWER', g.math('SUBTRACT', 1.0, lw.outputs['Facing']), 1.6))
    elif mode == 'rim': strength = g.math('MULTIPLY', fac, g.math('ADD', g.math('POWER', lw.outputs['Facing'], 2.2), g.math('MULTIPLY', noisy.outputs[0], .25)))
    else:
        tc = g.n('TexCoord'); sep = g.n('SeparateXYZ'); g.link(tc.outputs['Object'], sep.inputs[0])
        fade = g.n('MapRange'); fade.inputs['From Min'].default_value = -.5; fade.inputs['From Max'].default_value = .5; fade.inputs['To Min'].default_value = 1; fade.inputs['To Max'].default_value = 0
        g.link(sep.outputs['Z'], fade.inputs['Value'])
        strength = g.math('MULTIPLY', fac, g.math('MULTIPLY', fade.outputs[0], g.math('ADD', g.math('MULTIPLY', noisy.outputs[0], 1.2), .12)))
    g.link(g.math('MULTIPLY', strength, .52), em.inputs['Strength'])
    tr = g.n('BsdfTransparent'); add = g.n('AddShader'); g.link(tr.outputs[0], add.inputs[0]); g.link(em.outputs[0], add.inputs[1]); g.link(add.outputs[0], g.out.inputs['Surface'])
    g.m.cycles.emission_sampling = 'NONE'
    return g.m

def rock_mat(name, col, rough=.95, noise_scale=1.3, emit=None):
    g = N(name); geo = g.n('NewGeometry'); nz = g.n('TexNoise'); nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 5; g.link(geo.outputs['Position'], nz.inputs['Vector'])
    ramp = g.n('MapRange'); ramp.inputs['From Min'].default_value = .3; ramp.inputs['From Max'].default_value = .7; ramp.inputs['To Min'].default_value = .72; ramp.inputs['To Max'].default_value = 1.18; g.link(nz.outputs['Fac'], ramp.inputs['Value'])
    mul = g.n('VectorMath', operation='SCALE'); mul.inputs[0].default_value = col; g.link(ramp.outputs[0], mul.inputs['Scale'])
    bs = g.n('BsdfPrincipled'); g.link(mul.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bump = g.n('Bump'); bump.inputs['Strength'].default_value = .35; bump.inputs['Distance'].default_value = .08; nz2 = g.n('TexNoise'); nz2.inputs['Scale'].default_value = 9; g.link(geo.outputs['Position'], nz2.inputs['Vector'])
    g.link(nz2.outputs['Fac'], bump.inputs['Height']); g.link(bump.outputs[0], bs.inputs['Normal'])
    # distance haze (atmospheric perspective) baked into the shader: noise free
    cam = g.n('CameraData'); d = g.math('MULTIPLY', g.math('MAXIMUM', g.math('SUBTRACT', cam.outputs['View Distance'], 14.0), 0.0), -0.014)
    fac = g.math('SUBTRACT', 1.0, g.math('POWER', 2.71828, d))
    fem = g.n('Emission'); fem.inputs['Color'].default_value = (*FOG, 1)
    mix = g.n('MixShader'); g.link(fac, mix.inputs[0]); g.link(bs.outputs[0], mix.inputs[1]); g.link(fem.outputs[0], mix.inputs[2]); g.link(mix.outputs[0], g.out.inputs['Surface'])
    return g.m

def sky_world():
    w = bpy.data.worlds.new('DuskSky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    def n(k, **kw):
        nd = nt.nodes.new(k)
        for a, b in kw.items(): setattr(nd, a, b)
        return nd
    tc = n('ShaderNodeTexCoord'); sep = n('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    cr = n('ShaderNodeValToRGB'); nt.links.new(sep.outputs['Z'], cr.inputs['Fac'])
    els = cr.color_ramp.elements; els[0].position = 0.0; els[0].color = (*FOG, 1); els[1].position = .07; els[1].color = (.62, .22, .11, 1)
    for p, c in ((.17, (.30, .10, .20, 1)), (.36, (.055, .045, .16, 1)), (.8, (.008, .012, .055, 1))): e = els.new(p); e.color = c
    mp = n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 1.6, 6.0); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nz = n('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.7; nz.inputs['Detail'].default_value = 7; nz.inputs['Roughness'].default_value = .62; nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    cl = n('ShaderNodeMapRange'); cl.inputs['From Min'].default_value = .5; cl.inputs['From Max'].default_value = .72; nt.links.new(nz.outputs['Fac'], cl.inputs['Value'])
    clmix = n('ShaderNodeMix', data_type='RGBA'); nt.links.new(cl.outputs[0], clmix.inputs['Factor']); nt.links.new(cr.outputs[0], clmix.inputs[6]); clmix.inputs[7].default_value = (.55, .20, .17, 1)
    dot = n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); nt.links.new(tc.outputs['Generated'], dot.inputs[0]); dot.inputs[1].default_value = SUN_DIR
    def pw(exp, k):
        a = n('ShaderNodeMath', operation='POWER'); a.use_clamp = True; nt.links.new(dot.outputs['Value'], a.inputs[0]); a.inputs[1].default_value = exp
        b = n('ShaderNodeMath', operation='MULTIPLY'); nt.links.new(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = k; return b.outputs[0]
    tot = n('ShaderNodeMath', operation='ADD'); nt.links.new(pw(2500, 30.0), tot.inputs[0]); nt.links.new(pw(24, .9), tot.inputs[1])
    sun = n('ShaderNodeVectorMath', operation='SCALE'); sun.inputs[0].default_value = (1.0, .52, .22); nt.links.new(tot.outputs[0], sun.inputs['Scale'])
    add = n('ShaderNodeVectorMath', operation='ADD'); nt.links.new(clmix.outputs[2], add.inputs[0]); nt.links.new(sun.outputs[0], add.inputs[1])
    bg = n('ShaderNodeBackground'); nt.links.new(add.outputs[0], bg.inputs['Color'])
    lp = n('ShaderNodeLightPath'); st = n('ShaderNodeMapRange'); st.inputs['To Min'].default_value = 1.5; st.inputs['To Max'].default_value = 1.0; nt.links.new(lp.outputs['Is Camera Ray'], st.inputs['Value']); nt.links.new(st.outputs[0], bg.inputs['Strength'])
    out = n('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], out.inputs['Surface']); return w

# ------------------------------------------------------------------ meshes
def mesh(name, build):
    me = bpy.data.meshes.new(name); b = bmesh.new(); build(b); b.to_mesh(me); b.free(); return me
def cube_me(name, mat, bevel=.04):
    def bd(b):
        bmesh.ops.create_cube(b, size=1)
        if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=1, affect='EDGES')
    me = mesh(name, bd); me.materials.append(mat); return me
def ico_me(name, mat, sub, disp=0.0, seed=0, smooth=True):
    def bd(b):
        bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
        for v in b.verts: v.co *= 1 + disp * noise.noise(v.co * 2.3 + Vector((seed * 7.1, 0, 0)))
        for f in b.faces: f.smooth = smooth
    me = mesh(name, bd); me.materials.append(mat); return me
def new_obj(name, me, coll, loc=(0, 0, 0), scale=(1, 1, 1), rot=None):
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc; o.scale = scale
    if rot: o.rotation_euler = rot
    return o
def align(d): return Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()

# ------------------------------------------------------------------ environment
class Arena:
    TILE = 1.5
    def __init__(s):
        root = collection('Environment'); s.cg = collection('Env_Ground', root); s.cr = collection('Env_Rocks', root); s.cd = collection('Env_Destructible', root)
        rnd = random.Random(11)
        mats = [rock_mat(f'Env_Stone{i}', c) for i, c in enumerate(((.115, .085, .082), (.14, .10, .09), (.092, .074, .085)))]
        dark = rock_mat('Env_StoneDark', (.045, .030, .038))
        meshes = [cube_me(f'Env_Slab{i}', m, .025) for i, m in enumerate(mats)]
        s.tiles = []
        R = 17
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                x, y = i * s.TILE, j * s.TILE
                if x * x + y * y > (R * s.TILE) ** 2: continue
                z = -.5 + rnd.uniform(-.012, 0); loc = Vector((x, y, z))
                o = new_obj(f'Ground_{i}_{j}', meshes[rnd.randrange(3)], s.cg, loc, (s.TILE - .035, s.TILE - .035, 1))
                s.tiles.append((o, loc.copy(), rnd.random()))
        new_obj('Ground_Base', cube_me('Env_Base', dark, 0), s.cg, (0, 0, -2.6), (600, 600, 3))
        cube = cube_me('Env_Block', mats[1], .05); cubed = cube_me('Env_BlockDark', dark, .05)
        for k in range(46):                                   # mesas on the horizon
            a = k / 46 * 2 * PI + rnd.uniform(-.05, .05); r = rnd.uniform(34, 75); base = Vector((C(a) * r, S(a) * r, 0))
            h = 0; w = rnd.uniform(4, 9)
            for lv in range(rnd.randint(2, 5)):
                hh = rnd.uniform(1.6, 4.2); new_obj(f'Mesa_{k}_{lv}', cube if lv % 2 else cubed, s.cr, base + Vector((rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), h + hh / 2 - .1)), (w, w * rnd.uniform(.7, 1.2), hh), (0, 0, rnd.uniform(0, 1.5)))
                h += hh; w *= rnd.uniform(.62, .85)
        for k in range(150):                                  # loose rubble
            a = rnd.uniform(0, 2 * PI); r = rnd.uniform(6.5, 30); sz = rnd.uniform(.1, .55)
            if abs(C(a) * r) < 2.5 and -9 < S(a) * r < 2: continue
            new_obj(f'Rubble_{k}', cube, s.cr, (C(a) * r, S(a) * r, sz * .3), (sz, sz * rnd.uniform(.6, 1.4), sz * rnd.uniform(.4, .9)), (rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(0, 3)))
        s.pillars = {}
        s.add_pillar('A', (0, -4.6, 0), 3, 9, .42, mats, rnd)
        s.add_pillar('B', (9, -13, 0), 4, 11, .62, mats, rnd)
        s.hide_pillars = set()

    def add_pillar(s, key, base, n, h, sz, mats, rnd):
        blocks = []; meshes = [cube_me(f'Env_Pillar{key}{i}', m, .05) for i, m in enumerate(mats)]
        for i in range(n):
            for j in range(n):
                for k in range(h):
                    loc = Vector(base) + Vector(((i - (n - 1) / 2) * sz, (j - (n - 1) / 2) * sz, k * sz + sz / 2))
                    o = new_obj(f'Pillar{key}_{i}{j}{k}', meshes[(i + j * 2 + k) % 3], s.cd, loc, (sz * .97,) * 3)
                    v = Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(-6, -1.5), rnd.uniform(0, 5.5))); w = Vector((rnd.uniform(-7, 7), rnd.uniform(-7, 7), rnd.uniform(-7, 7)))
                    blocks.append((o, loc.copy(), v, w, sz * .97))
        s.pillars[key] = (Vector(base), blocks, sz * h)

    def update(s, st):
        """st.craters: [(center, radius, depth, amount)], st.shatter: {key: (age, hit_height, power)}"""
        craters = st.craters
        for o, loc, r in s.tiles:
            p = loc.copy(); rot = (0, 0, 0)
            for c, rad, depth, amt in craters:
                d = math.hypot(loc.x - c[0], loc.y - c[1])
                if d < rad * 1.45:
                    q = d / rad
                    if q < 1: p.z -= depth * amt * (1 - q * q) * (.8 + .5 * r)
                    else: p.z += depth * .55 * amt * max(0, 1 - abs(q - 1.18) / .27) * (r + .2)
                    tilt = .38 * amt * max(0, 1 - abs(q - .85) / .6)
                    dx, dy = (loc.x - c[0]) / (d + 1e-5), (loc.y - c[1]) / (d + 1e-5); rot = (-dy * tilt + (r - .5) * tilt, dx * tilt, (r - .5) * tilt)
            o.location = p; o.rotation_euler = rot
        for key, (base, blocks, height) in s.pillars.items():
            sh = st.shatter.get(key); hidden = key in st.hide_pillars
            for o, loc, v, w, sz in blocks:
                o.hide_render = hidden
                if not sh or sh[0] <= 0 or loc.z < sh[1] - .9: o.location = loc; o.rotation_euler = (0, 0, 0); continue
                age = sh[0]; near = 1.0 / (1 + .5 * abs(loc.z - sh[1])); vel = v * (near * sh[2] + .25)
                p = loc + vel * age + Vector((0, 0, -4.9 * age * age)); floor = sz * .5
                if p.z < floor:   # land and stay
                    a, b, c = -4.9, vel.z, loc.z - floor; tl = (-b - math.sqrt(max(0, b * b - 4 * a * c))) / (2 * a); p = loc + vel * tl * 1.08; p.z = floor; o.rotation_euler = (round(w.x * tl / 1.57) * 1.57, round(w.y * tl / 1.57) * 1.57, w.z * tl)
                else: o.rotation_euler = w * age * near
                o.location = p

# ------------------------------------------------------------------ effects
class Pool:
    def __init__(s, coll, name, meshes, shadow=False):
        s.coll, s.name, s.meshes, s.objs, s.used, s.shadow = coll, name, meshes, [], 0, shadow
    def get(s, loc, scale=(1, 1, 1), rot=(0, 0, 0), color=(1, 1, 1), alpha=1.0, variant=0):
        if s.used == len(s.objs):
            o = new_obj(f'{s.name}_{s.used:03d}', s.meshes[0], s.coll); o.visible_shadow = s.shadow; s.objs.append(o)
        o = s.objs[s.used]; s.used += 1
        me = s.meshes[variant % len(s.meshes)]
        if o.data is not me: o.data = me
        o.location = loc; o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o.rotation_euler = rot; o.color = (*color, alpha); o.hide_render = False
        return o
GOLD = (1.0, .50, .045); GOLD_HI = (1.0, .82, .30); BLUE = (.05, .34, 1.0); BLUE_HI = (.45, .82, 1.0); WHITE = (1, .97, .9)
def mul(c, k): return (c[0] * k, c[1] * k, c[2] * k)

class FX:
    def __init__(s, chest):
        root = collection('Effects'); c = lambda n: collection('FX_' + n, root)
        m = {k: energy_mat('FX_Energy_' + k, k) for k in ('core', 'soft', 'rim', 'flame')}
        s.mats = m
        dustm = rock_mat('FX_DustMat', (.23, .17, .15)); rockm = rock_mat('FX_DebrisMat', (.12, .085, .08))
        def cone(b):
            bmesh.ops.create_cone(b, cap_ends=False, radius1=.5, radius2=0, depth=1, segments=7)
        def mk(mat, bd):
            me = mesh('FX_' + mat, bd); me.materials.append(m[mat]); return me
        def cyl(b): bmesh.ops.create_cone(b, cap_ends=True, radius1=1, radius2=1, depth=1, segments=28)
        def torus(b, R=1.0, r=.05, seg=72, sd=8):
            vs = [[b.verts.new(((R + r * C(2 * PI * j / sd)) * C(2 * PI * i / seg), (R + r * C(2 * PI * j / sd)) * S(2 * PI * i / seg), r * S(2 * PI * j / sd))) for j in range(sd)] for i in range(seg)]
            for i in range(seg):
                for j in range(sd): b.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sd], vs[i][(j + 1) % sd]))
        flame_mes = []
        for k in range(6):
            def fl(b, k=k):
                ret = bmesh.ops.create_cone(b, cap_ends=False, radius1=.5, radius2=0, depth=1, segments=9)
                bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .5], cuts=5)
                for v in b.verts:
                    h = v.co.z + .5; v.co.x += .35 * noise.noise(Vector((k * 3.1, h * 3.3, 0))) * h; v.co.y += .25 * noise.noise(Vector((0, h * 3.3, k * 5.7))) * h
                    bulge = 1 + .7 * S(PI * min(1, h * 1.25)); v.co.x *= bulge; v.co.y *= bulge
            me = mesh(f'FX_Flame{k}', fl); me.materials.append(m['flame']); flame_mes.append(me)
        s.flame = Pool(c('Aura'), 'AuraFlame', flame_mes)
        s.mote = Pool(c('Particles'), 'Mote', [cube_me('FX_Mote', m['core'], 0)])
        s.spark = Pool(c('Sparks'), 'Spark', [mk('core', cone)])
        s.orb_core = Pool(c('OrbCore'), 'OrbCore', [ico_me('FX_OrbCore', m['core'], 3)])
        s.orb_soft = Pool(c('OrbGlow'), 'OrbGlow', [ico_me('FX_OrbSoft', m['soft'], 3)])
        s.shell = Pool(c('Shells'), 'Shell', [ico_me(f'FX_Shell{k}', m['rim'], 4, .22, k) for k in range(3)])
        s.smooth_shell = Pool(c('SmoothShells'), 'SShell', [ico_me('FX_SShell', m['rim'], 4)])
        s.facet = Pool(c('Barrier'), 'Barrier', [ico_me('FX_Facet', m['rim'], 2, smooth=False)])
        s.tube = Pool(c('Beams'), 'BeamCore', [mk('core', cyl)]); s.tube_soft = Pool(c('BeamGlow'), 'BeamGlow', [mk('soft', cyl)])
        s.ring = Pool(c('Rings'), 'Ring', [mk('core', torus)]); s.ring_thick = Pool(c('ThickRings'), 'TRing', [mk('soft', lambda b: torus(b, 1.0, .16, 72, 14))])
        s.bolt = Pool(c('Electricity'), 'Bolt', [cube_me('FX_Bolt', m['core'], 0)])
        s.dust = Pool(c('Dust'), 'Dust', [cube_me(f'FX_Dust{k}', dustm, .12) for k in range(2)], True)
        s.debris = Pool(c('Debris'), 'Debris', [cube_me('FX_Debris', rockm, .08)], True)
        s.crack = Pool(c('Cracks'), 'Crack', [cube_me('FX_Crack', m['core'], 0)])
        s.pools = [v for v in vars(s).values() if isinstance(v, Pool)]
        lc = c('Lights'); s.lights = []
        for i in range(10):
            l = bpy.data.lights.new(f'FXLight_{i}', 'POINT'); o = bpy.data.objects.new(f'FXLight_{i}', l); lc.objects.link(o); o.visible_camera = False; s.lights.append(o)
        s.nl = 0
        # cracks network (fixed, revealed progressively)
        rnd = random.Random(3); s.crack_net = []
        for br in range(13):
            a = br / 13 * 2 * PI + rnd.uniform(-.2, .2); p = Vector((C(a) * .55, S(a) * .5, 0)); d = .55; w = .075
            while d < rnd.uniform(3.2, 6.6):
                a2 = a + rnd.uniform(-.75, .75); ln = rnd.uniform(.3, .65); q = p + Vector((C(a2) * ln, S(a2) * ln, 0))
                s.crack_net.append((p.copy(), q.copy(), w * max(.25, 1 - d / 6.5), d))
                if rnd.random() < .22:
                    a3 = a2 + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.2); r2 = q + Vector((C(a3) * .5, S(a3) * .5, 0)); s.crack_net.append((q.copy(), r2, w * .4, d + ln))
                p = q; d += ln
        s.rocks = [(rnd.uniform(0, 2 * PI), rnd.uniform(1.0, 5.2), rnd.uniform(.05, .24), rnd.uniform(0, 1), rnd.uniform(.5, 3.2)) for _ in range(90)]
        # afterimage ghosts
        verts, faces, groups = [], [], []
        for o in M.parts:
            if o.name.endswith('_Yell') or o.name.startswith('Palm_'): continue
            me = o.data; base = len(verts)
            for v in me.vertices:
                verts.append(v.co.copy()); groups.append(o.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name)
            faces += [[base + i for i in p.vertices] for p in me.polygons]
        s.gbase = np.array([v[:] for v in verts]); s.ggroups = np.array(groups); s.ghosts = []; gc = c('Afterimages')
        gm = energy_mat('FX_Ghost', 'rim'); gm.name = 'FX_Ghost'
        for i in range(7):
            me = bpy.data.meshes.new(f'Ghost_{i}'); me.from_pydata(verts, [], faces); me.materials.append(gm); o = new_obj(f'Ghost_{i}', me, gc); o.visible_shadow = False; s.ghosts.append(o)
        s.ng = 0

    def begin(s):
        for p in s.pools: p.used = 0
        s.nl = 0; s.ng = 0
    def end(s, cam=None, near=1.2):
        if cam is not None:                       # nothing small may sit right in front of the lens
            for p in (s.mote, s.spark, s.bolt, s.tube_soft, s.tube, s.debris, s.dust):
                for o in p.objs[:p.used]:
                    if (o.location - cam).length < near: o.scale = (0, 0, 0)
        for p in s.pools:
            for o in p.objs[p.used:]: o.hide_render = True
        for o in s.lights[s.nl:]: o.hide_render = True; o.data.energy = 0
        for o in s.ghosts[s.ng:]: o.hide_render = True

    # ---- primitives
    def light(s, loc, color, power, radius=.35):
        if s.nl >= len(s.lights) or power <= 1: return
        o = s.lights[s.nl]; s.nl += 1; o.hide_render = False; o.location = loc; o.data.color = color; o.data.energy = power; o.data.shadow_soft_size = radius
    def segment(s, pool, a, b, w, color, alpha):
        a, b = Vector(a), Vector(b); d = b - a
        if d.length < 1e-4: return
        pool.get((a + b) / 2, (w, w, d.length), align(d), color, alpha)
    def lightning(s, a, b, seed, jit=.18, w=.022, color=BLUE_HI, k=9.0, n=7, branch=True):
        rnd = random.Random(seed); a, b = Vector(a), Vector(b); prev = a
        for i in range(1, n + 1):
            p = a.lerp(b, i / n)
            if i < n: p = p + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jit
            s.segment(s.bolt, prev, p, w, mul(color, k), 1)
            s.segment(s.tube_soft, prev, p, w * 2.6, mul(color, 1.2), .5)
            if branch and rnd.random() < .22: s.segment(s.bolt, p, p + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jit * 2.2, w * .55, mul(color, k * .6), 1)
            prev = p

    # ---- composed effects
    def aura(s, center, t, amt, color=GOLD, height=3.6, wide=1.0, vel=None, close=False):
        """three transparent layers of flame tongues + rising motes + a soft halo"""
        if amt <= .01: return
        c = Vector(center); base = c.z - 1.45
        flick = .86 + .14 * S(t * 23) * S(t * 7.3)
        for layer, (n, rad, hgt, wid, k, al) in enumerate(((11, .72, 2.5, .78, 1.15, .50), (13, 1.05, 2.1, .62, .85, .40), (9, .52, 3.2, .60, 1.7, .26))):
            for i in range(n):
                ph = (t * (1.25 + .35 * layer) + i * .618 + layer * .37) % 1
                ang = i / n * 2 * PI + layer * .5 + .25 * S(t * 3 + i)
                r = rad * wide * (1 - .35 * ph); hh = hgt * (.65 + .5 * S(i * 2.4 + t * 9 + layer)) * amt * flick
                front = 1.0 if S(ang) > -.35 else .28     # keep the face readable
                if close: front = .35 if S(ang) > .2 else 0.0
                pos = Vector((c.x + C(ang) * r, c.y + S(ang) * r * .75 + .12, base + ph * height * .5 + hh * .5 - .2))
                rot = (S(ang) * .16, -C(ang) * .2, ang)
                if vel is not None and vel.length > 4: rot = align(-vel)
                fade = S(PI * min(.98, ph * .9 + .05))
                s.flame.get(pos, (wid * wide * amt, wid * .75 * wide * amt, hh), rot, mul(color, k * flick), al * fade * front, variant=i + layer * 2 + int(t * 8))
        if not close: s.orb_soft.get(c + Vector((0, .5, .1)), (1.9 * wide * amt, .5, 2.3 * amt), color=mul(color, .8), alpha=.16 * flick)
        rnd = random.Random(17)
        for i in range(int((20 if close else 90) * amt)):
            ang = rnd.uniform(0, 2 * PI); rr = rnd.uniform(.5, 1.9) * wide; sp = rnd.uniform(.5, 1.5); ph = (t * sp + rnd.random()) % 1
            p = Vector((c.x + C(ang) * rr * (1 - .3 * ph), c.y + S(ang) * rr * .8, base + ph * 4.2))
            sz = rnd.uniform(.018, .05) * (1 - ph)
            s.mote.get(p, (sz, sz, sz * rnd.uniform(1, 4)), color=mul(GOLD_HI if color == GOLD else color, 5), alpha=1 - ph)
        s.light((c.x, c.y - 1.0, c.z + .2), color, 90 * amt * flick, .8); s.light((c.x, c.y + 1.3, base + .5), color, 240 * amt * flick, 1.0)

    def motes(s, center, t, n, radius, color=GOLD_HI, rise=.5):
        c = Vector(center); rnd = random.Random(29)
        for i in range(int(n)):
            ang = rnd.uniform(0, 2 * PI); rr = rnd.uniform(.4, radius); ph = (t * rnd.uniform(.25, .7) * (1 + rise) + rnd.random()) % 1
            p = Vector((c.x + C(ang) * rr, c.y + S(ang) * rr, .05 + ph * 3.2)); sz = rnd.uniform(.02, .055) * S(PI * ph)
            s.mote.get(p, (sz,) * 3, (t * 3 + i, i, 0), mul(color, 6), 1)

    def arcs(s, center, t, n, rx=.95, rz=1.5, color=(.75, .85, 1.0), ground=False):
        c = Vector(center); step = int(t * 18)
        for i in range(int(n)):
            rnd = random.Random(step * 97 + i * 13)
            def pt():
                a = rnd.uniform(0, 2 * PI); z = rnd.uniform(-1, 1); return c + Vector((C(a) * rx, S(a) * rx * .8, z * rz))
            a = pt(); b = a + Vector((rnd.uniform(-.8, .8), rnd.uniform(-.5, .5), rnd.uniform(-.8, .8)))
            if ground: g = rnd.uniform(0, 2 * PI); rr = rnd.uniform(1.0, 3.6); b = Vector((c.x + C(g) * rr, c.y + S(g) * rr, .03)); a = Vector((c.x + C(g) * .4, c.y + S(g) * .4, rnd.uniform(.05, .8)))
            s.lightning(a, b, step * 31 + i, .13, .016, color, 8.0, 6)

    def orb(s, center, r, t, color=BLUE, hi=BLUE_HI, power=1.0, arcs=3, light=True):
        """concentrated energy sphere: white-hot core, two turbulent shells, halo, orbiting rings, arcs"""
        if r <= .005: return
        c = Vector(center); pulse = 1 + .06 * S(t * 41) + .03 * S(t * 67)
        s.orb_core.get(c, r * .55 * pulse, color=mul(WHITE, 2.0 * power), alpha=1)
        s.orb_soft.get(c, r * 1.08 * pulse, color=mul(hi, 2.6 * power), alpha=.9)
        s.shell.get(c, r * 1.12, (t * 5.1, t * 3.3, t * 2.2), mul(color, 3.6 * power), .9, variant=0)
        s.shell.get(c, r * 1.3 * pulse, (-t * 3.7, t * 4.4, -t * 2.9), mul(color, 2.0 * power), .65, variant=1)
        s.orb_soft.get(c, r * 2.6, color=mul(color, .9 * power), alpha=.35)
        for k in range(2): s.ring.get(c, r * (1.55 + .22 * k), (t * (7 + k * 3) + k, t * (4 - k * 5), k * 1.3), mul(hi, 3 * power), .6)
        rnd = random.Random(int(t * 20) * 7)
        for i in range(arcs):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
            s.lightning(c + d * r, c + d * r * rnd.uniform(1.8, 2.7) + Vector((rnd.uniform(-.3, .3), 0, rnd.uniform(-.3, .3))) * r, i + int(t * 20), .12 * r + .04, .012 + .01 * r, hi, 7, 5, False)
        if light: s.light(c + Vector((0, -r * .2, 0)), color, 160 * power * (.3 + r), max(.15, r * .8))

    def gather(s, center, t, amt, radius=1.6, color=BLUE_HI, n=46):
        """energy streaks sucked into a point (accumulation phase)"""
        c = Vector(center); rnd = random.Random(5)
        for i in range(int(n * amt)):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(); ph = (t * rnd.uniform(1.6, 3.0) + rnd.random()) % 1
            rr = radius * (1 - ph) + .1
            s.spark.get(c + d * rr, (.035, .035, .12 + .35 * ph), align(-d), mul(color, 5), ph)

    def trail(s, pts, r, color=BLUE, hi=BLUE_HI, alpha=1.0):
        for i in range(len(pts) - 1):
            k = 1 - i / len(pts); rr = r * k
            s.segment(s.tube_soft, pts[i], pts[i + 1], rr * 1.7, mul(color, 2.6), alpha * k)
            s.segment(s.tube, pts[i], pts[i + 1], rr * .45, mul(hi, 2.0), alpha * k)

    def projectile(s, pos, direction, r, t, color=BLUE, hi=BLUE_HI, tail=1.6, light=True):
        p = Vector(pos); d = Vector(direction).normalized()
        s.orb(p, r, t, color, hi, 1.0, 1, light)
        s.trail([p - d * (tail * i / 5) for i in range(6)], r * .8, color, hi)

    def beam(s, start, direction, length, r, t, color=BLUE, hi=BLUE_HI, fade=1.0):
        if length <= .05 or r <= .005: return
        a = Vector(start); d = Vector(direction).normalized(); b = a + d * length; mid = (a + b) / 2; rot = align(d); pulse = 1 + .07 * S(t * 61) + .04 * S(t * 97)
        s.tube.get(mid, (r * .42 * pulse, r * .42 * pulse, length), rot, mul(WHITE, 1.5), fade)
        s.tube_soft.get(mid, (r * pulse, r * pulse, length), rot, mul(hi, 1.5), fade)
        s.tube_soft.get(mid, (r * 1.8, r * 1.8, length), rot, mul(color, 1.7), .5 * fade)
        side = d.orthogonal().normalized(); up = d.cross(side)
        for k in range(3):                                   # helical filaments
            prev = None
            for i in range(int(length * 3.2) + 1):
                u = i / 3.2; ang = u * 2.6 - t * 22 + k * 2 * PI / 3
                p = a + d * u + (side * C(ang) + up * S(ang)) * r * 1.35
                if prev is not None: s.segment(s.tube, prev, p, r * .07, mul(hi, 4), fade)
                prev = p
        for i in range(int(length / 1.1)):
            u = (i * 1.1 + t * 16) % length; s.ring.get(a + d * u, r * 1.6, rot, mul(hi, 2.5), .5 * fade)
        rnd = random.Random(int(t * 22) * 3)
        for i in range(5):
            u = rnd.uniform(0, length * .7); p = a + d * u
            s.lightning(p, p + (side * rnd.uniform(-1, 1) + up * rnd.uniform(-1, 1) + d * rnd.uniform(.2, .8)) * r * 3.5, i + int(t * 22), .15, .02, hi, 7, 5, False)
        s.orb(a, r * 1.25, t, color, hi, 1.1, 4, False); s.orb(b, r * 1.8, t + 3, color, hi, 1.0, 4, False)
        for k, u in enumerate((0.0, .33, .66, 1.0)): s.light(a + d * length * u + Vector((0, 0, .1)), color, 380 * r * fade, r * 1.5)

    def shockwave(s, center, age, rmax, color=GOLD_HI, speed=1.0, ground=True, alpha=1.0):
        """expanding ring(s) and pressure shell; age in seconds"""
        dur = .9 / speed
        if not 0 <= age < dur: return
        u = age / dur; e = 1 - (1 - u) ** 3; r = .3 + rmax * e; fade = (1 - u) ** 1.6 * alpha; c = Vector(center)
        z = .12 if ground else c.z
        s.ring_thick.get((c.x, c.y, z), (r, r, r * .25 + .3), color=mul(color, 1.4), alpha=fade)
        s.ring.get((c.x, c.y, z + .05), (r * 1.03, r * 1.03, r * .5), color=mul(color, 2.0), alpha=fade * .8)
        s.ring.get((c.x, c.y, z + .02), (r * .78, r * .78, r * .4), color=mul(color, 3), alpha=fade * .7)
        s.smooth_shell.get(c, r * .8, color=mul(color, 1.0), alpha=fade * .3)
        if ground:
            rnd = random.Random(41)
            for i in range(70):
                a = rnd.uniform(0, 2 * PI); rr = r * rnd.uniform(.82, 1.02); sz = rnd.uniform(.12, .36) * (1 - u * .6)
                s.dust.get((c.x + C(a) * rr, c.y + S(a) * rr, sz * .3 + u * rnd.uniform(.1, .9)), sz, (a, u * 3, i), variant=i % 2)

    def impact(s, pos, age, size=1.0, color=GOLD_HI, seed=0):
        """hit flash: star spikes, small pressure ring, sparks"""
        if not 0 <= age < .34: return
        u = age / .34; p = Vector(pos); rnd = random.Random(seed * 101 + 7)
        s.orb_soft.get(p, size * (.16 + .38 * u), color=mul(WHITE, 2.4 * (1 - u)), alpha=1 - u)
        for i in range(13):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-.5, .5), rnd.uniform(-1, 1))).normalized(); ln = size * rnd.uniform(.5, 1.25) * (1 - u * .5)
            s.spark.get(p + d * (size * .2 + u * size * .9), (.09 * size * (1 - u), .09 * size * (1 - u), ln), align(d), mul(color, 6), 1 - u)
        s.smooth_shell.get(p, size * (.2 + 1.3 * u), color=mul(color, 1.4), alpha=(1 - u) ** 2 * .5)
        for i in range(26):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.6, 1))).normalized(); v = rnd.uniform(3, 9) * size
            q = p + d * v * age + Vector((0, 0, -7 * age * age)); sz = .03 * size * (1 - u)
            s.mote.get(q, (sz, sz, sz * 5), align(d), mul(color, 8), 1)
        s.light(p + Vector((0, -.4, .2)), color, 160 * size * (1 - u) ** 2, .3)

    def explosion(s, center, age, radius, color=BLUE, hi=BLUE_HI, seed=1):
        """flash -> expanding fireball shells -> secondary bursts -> debris, smoke, dissipation"""
        if age < 0 or age > 3.2: return
        c = Vector(center); u = min(1, age / .75); e = 1 - (1 - u) ** 3; r = radius * (.15 + .85 * e); fade = max(0, 1 - max(0, age - .45) / 1.1)
        if fade > 0:
            s.orb_core.get(c, r * .34 * fade, color=mul(WHITE, 2), alpha=fade)
            s.orb_soft.get(c, r * .85, color=mul(hi, 2.6), alpha=fade)
            for k in range(3):
                s.shell.get(c, r * (.92 + .17 * k), (age * (1.5 + k), age * (2 - k) + k, k * 2), mul(color if k else hi, 3.2 - k * .7), fade * (.9 - .2 * k), variant=k)
            s.orb_soft.get(c, r * 1.9, color=mul(color, .8), alpha=fade * .4)
        s.shockwave((c.x, c.y, max(.1, c.z - radius * .5)), age - .05, radius * 3.0, hi, .65)
        rnd = random.Random(seed * 31)
        for i in range(8):                                   # secondary explosions
            t0 = .18 + .11 * i + rnd.uniform(0, .08); a = age - t0
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.3, .8))).normalized() * radius * rnd.uniform(.8, 1.5)
            if 0 <= a < .4:
                k = a / .4; s.orb_soft.get(c + d, radius * .28 * (.3 + k), color=mul(WHITE, 3 * (1 - k)), alpha=1 - k)
                s.shell.get(c + d, radius * .34 * (.3 + k), (i, a * 4, 0), mul(color, 3), 1 - k, variant=i)
        for i in range(110):                                 # debris on ballistic paths
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.1, 1.1))).normalized(); v = rnd.uniform(4, 13)
            p = c + d * v * age * (1 - .12 * age) + Vector((0, 0, -4.9 * age * age)); sz = rnd.uniform(.07, .34)
            if p.z > sz * .3: s.debris.get(p, (sz, sz * .8, sz * .7), (age * rnd.uniform(-9, 9), age * rnd.uniform(-9, 9), i))
        for i in range(90):                                  # sparks
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.2, 1))).normalized(); v = rnd.uniform(6, 16)
            life = max(0, 1 - age / rnd.uniform(.8, 2.0))
            if life > 0: s.mote.get(c + d * v * age * (1 - .2 * age) + Vector((0, 0, -3 * age * age)), (.05 * life, .05 * life, .35 * life), align(d), mul(hi, 8), life)
        if age > .25:                                        # smoke
            for i in range(60):
                a = rnd.uniform(0, 2 * PI); rr = rnd.uniform(.3, 1.15) * radius * (1 + (age - .25) * .45); sz = rnd.uniform(.25, .7) * radius * .3 * max(0, 1 - (age - .25) / 2.8)
                s.dust.get((c.x + C(a) * rr, c.y + S(a) * rr, max(.2, c.z * .3) + rnd.uniform(0, radius * .8) + (age - .25) * rnd.uniform(.3, 1.3)), sz, (a + age, i, age), variant=i % 2)
        k = max(0, 1 - age / 1.6)
        s.light(c + Vector((0, 0, radius * .5)), color, 1900 * radius * k * k, radius); s.light(c + Vector((0, -radius, .5)), hi, 500 * radius * k * k, radius * .5)

    def barrier(s, center, r, t, alpha, color=BLUE, hi=BLUE_HI):
        if alpha <= .01: return
        c = Vector(center)
        s.facet.get(c, r, (0, 0, t * .7), mul(color, 1.7), .75 * alpha)
        s.facet.get(c, r * 1.04, (t * .4, 0, -t * .9), mul(hi, .8), .4 * alpha)
        s.smooth_shell.get(c, r * .98, color=mul(color, 1.0), alpha=alpha * .6)
        for i in range(3): s.ring.get(c, r * 1.02, (t * 2 + i * 1.05, i * 1.05, t + i), mul(hi, 1.1), alpha * .22)
        s.light(c + Vector((0, -r, 0)), color, 220 * alpha, .8)

    def dust_puff(s, center, age, size=1.0, n=26, dur=.8, seed=2):
        if not 0 <= age < dur: return
        u = age / dur; c = Vector(center); rnd = random.Random(seed * 53)
        for i in range(n):
            a = rnd.uniform(0, 2 * PI); rr = size * (.25 + 1.5 * (1 - (1 - u) ** 2) * rnd.uniform(.5, 1)); sz = rnd.uniform(.07, .22) * size * (1 - u)
            s.dust.get((c.x + C(a) * rr, c.y + S(a) * rr * .8, c.z + sz * .3 + u * rnd.uniform(.05, .7) * size), sz, (a, age * 4 + i, i), variant=i % 2)

    def levitate(s, center, t, amt, rise):
        c = Vector(center)
        for i, (a, rr, sz, ph, h) in enumerate(s.rocks[:int(90 * amt)]):
            z = sz * .3 + max(0, rise - ph * .45) * h * (1.0 + .08 * S(t * 3 + i))
            s.debris.get((c.x + C(a) * rr, c.y + S(a) * rr, z), (sz, sz * .85, sz * .7), (t * .9 * ph + i, t * .6 + i * 2, i))

    def cracks(s, center, amount, glow, t, color=GOLD):
        c = Vector(center)
        for p, q, w, d in s.crack_net:
            if d > amount * 6.8: continue
            m = c + (p + q) / 2; dv = q - p
            s.crack.get((m.x, m.y, .004), (w, dv.length + w * .6, .006), (0, 0, math.atan2(-dv.x, dv.y)), mul(color, 7 * glow * (.8 + .2 * S(t * 14 - d * 2.5))), 1)
        if glow > .05 and amount > .1:
            for k in range(2): s.light((c.x + (k * 2 - 1) * 1.4, c.y - .5, .15), color, 70 * glow * amount, .5)

    def wind(s, center, vel, t, n=40):
        """speed streaks travelling against the motion direction"""
        v = Vector(vel)
        if v.length < 3: return
        d = v.normalized(); side = d.orthogonal().normalized(); up = d.cross(side); c = Vector(center); rnd = random.Random(8)
        for i in range(n):
            a = rnd.uniform(0, 2 * PI); rr = rnd.uniform(1.1, 3.8); ph = (t * min(3.2, v.length * .13) * rnd.uniform(.8, 1.3) + rnd.random()) % 1
            p = c + (side * C(a) + up * S(a)) * rr + d * (6 - 12 * ph)
            s.spark.get(p, (.018, .018, rnd.uniform(.6, 1.8)), align(d), (1.6, 1.8, 2.3), .5 * S(PI * ph))

    def ghost(s, A, H, color, alpha):
        if s.ng >= len(s.ghosts): return
        o = s.ghosts[s.ng]; s.ng += 1; co = s.gbase.copy(); out = np.empty_like(co)
        for name in np.unique(s.ggroups):
            idx = s.ggroups == name; R = np.array(A[name].to_matrix()); h = np.array(M.BONES[name][0])
            out[idx] = (co[idx] - h) @ R.T + np.array(H[name])
        o.data.vertices.foreach_set('co', out.astype(np.float32).ravel()); o.data.update(); o.hide_render = False; o.color = (*color, alpha)
