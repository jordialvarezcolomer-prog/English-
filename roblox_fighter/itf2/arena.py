"""IN THIS FIGHT - the natural battlefield and everything that happens to it.
Every visual is a deterministic function of the state passed each frame, so any frame renders on its own."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
S, C, PI = math.sin, math.cos, math.pi
V = Vector
SUN_DIR = V((-.48, -.30, .82)).normalized()

def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c

class NT:
    def __init__(s, tree): s.t = tree
    def n(s, kind, **kw):
        nd = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def set(s, sock, v):
        if isinstance(v, (int, float, tuple, list)): sock.default_value = v
        else: s.t.links.new(v, sock)
    def math(s, op, a, b=None):
        nd = s.n('ShaderNodeMath', operation=op); s.set(nd.inputs[0], a)
        if b is not None: s.set(nd.inputs[1], b)
        return nd.outputs[0]
    def clamp01(s, a): return s.math('MINIMUM', s.math('MAXIMUM', a, 0.0), 1.0)
    def vm(s, op, a, b=None, scale=None):
        nd = s.n('ShaderNodeVectorMath', operation=op); s.set(nd.inputs[0], a)
        if b is not None: s.set(nd.inputs[1], b)
        if scale is not None: s.set(nd.inputs['Scale'], scale)
        return nd.outputs['Value' if op in ('LENGTH', 'DISTANCE', 'DOT_PRODUCT') else 'Vector']
    def mixc(s, fac, a, b):
        nd = s.n('ShaderNodeMix', data_type='RGBA'); s.set(nd.inputs[0], fac); s.set(nd.inputs[6], a); s.set(nd.inputs[7], b); return nd.outputs[2]
    def noise(s, vec, scale, detail=3.0, rough=.55):
        nd = s.n('ShaderNodeTexNoise'); s.set(nd.inputs['Vector'], vec); nd.inputs['Scale'].default_value = scale; nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough; return nd.outputs['Fac']
    def mixs(s, fac, a, b):
        nd = s.n('ShaderNodeMixShader'); s.set(nd.inputs[0], fac); s.t.links.new(a, nd.inputs[1]); s.t.links.new(b, nd.inputs[2]); return nd.outputs[0]
    def emit(s, color, strength=1.0):
        nd = s.n('ShaderNodeEmission'); s.set(nd.inputs['Color'], color); s.set(nd.inputs['Strength'], strength); return nd.outputs[0]

# ------------------------------------------------------------------ disappearance ("erased from existence")
VALUES = {}                       # name -> list of value sockets to drive
def value(nt, name, default=0.0):
    nd = nt.n('ShaderNodeValue'); nd.outputs[0].default_value = default; VALUES.setdefault(name, []).append(nd.outputs[0]); return nd.outputs[0]
def put(name, v):
    for s in VALUES.get(name, []):
        if abs(s.default_value - v) > 1e-6: s.default_value = v

def field(P, freq=1.0):
    """0..1 smooth pseudo-noise, identical to the shader's"""
    x, y, z = P[..., 0] * freq, P[..., 1] * freq, P[..., 2] * freq
    big = np.sin(.21 * x + 1.3 * np.sin(.17 * y)) + np.sin(.19 * y + 1.1 * np.sin(.23 * z)) + np.sin(.31 * z + .9 * np.sin(.13 * x))
    fine = np.sin(1.3 * x + 2.0) * np.sin(1.7 * y) * np.sin(1.9 * z + 1.0)
    return .5 + .17 * big + .08 * fine
def keep_field(P):
    d = np.hypot(P[..., 0], P[..., 1]); return field(P) + np.maximum(1 - d / 16.0, 0) * 1.6
BODY_FREQ = 16.0
def erase_group(key, glow, cell, keep_center):
    g = bpy.data.node_groups.new('Erase_' + key, 'ShaderNodeTree')
    g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    nt = NT(g); gi = nt.n('NodeGroupInput'); go = nt.n('NodeGroupOutput')
    world = key in ('world', 'town'); geo = nt.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    q = pos if world else nt.vm('SCALE', pos, scale=BODY_FREQ)
    X, Y, Z = (nt.vm('DOT_PRODUCT', q, a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    M, A = (lambda a, b: nt.math('MULTIPLY', a, b)), (lambda a, b: nt.math('ADD', a, b))
    sn = lambda a: nt.math('SINE', a)
    big = A(A(sn(A(M(X, .21), M(sn(M(Y, .17)), 1.3))), sn(A(M(Y, .19), M(sn(M(Z, .23)), 1.1)))), sn(A(M(Z, .31), M(sn(M(X, .13)), .9))))
    fine = M(M(sn(A(M(X, 1.3), 2.0)), sn(M(Y, 1.7))), sn(A(M(Z, 1.9), 1.0)))
    nz = A(A(M(big, .17), M(fine, .08)), .5)
    body = value(nt, key + '.body'); thr = nz
    if keep_center:
        d = nt.vm('LENGTH', nt.vm('MULTIPLY', pos, (1, 1, 0)))
        thr = A(nz, M(nt.math('MAXIMUM', nt.math('SUBTRACT', 1.0, nt.math('DIVIDE', d, 16.0)), 0.0), 1.6))
    diff = nt.math('SUBTRACT', body, thr); on = nt.math('GREATER_THAN', body, .001)
    diff = nt.math('SUBTRACT', diff, nt.math('SUBTRACT', 1.0, on))
    if not world:
        cen = nt.n('ShaderNodeCombineXYZ')
        for i, a in enumerate('xyz'): nt.set(cen.inputs[i], value(nt, f'{key}.{a}'))
        rad = value(nt, key + '.r'); dist = nt.vm('DISTANCE', pos, cen.outputs[0])
        ds = nt.math('SUBTRACT', M(rad, A(.8, M(fine, .45))), dist)
        ds = nt.math('SUBTRACT', ds, nt.math('LESS_THAN', rad, .001))
        diff = nt.math('MAXIMUM', diff, ds)
    gone = nt.math('GREATER_THAN', diff, 0.0)
    band = .05 if world else .07
    edge = nt.clamp01(nt.math('ADD', 1.0, nt.math('DIVIDE', diff, band)))       # ramps up to the dissolving front
    vio = nt.clamp01(A(M(fine, 1.4), .5))
    col = nt.mixc(vio, (*glow, 1), (.55, .20, 1.0, 1) if key != 'pink' else (1.0, .75, .9, 1))
    em = nt.n('ShaderNodeEmission'); nt.set(em.inputs['Color'], col); em.inputs['Strength'].default_value = 3.2
    lit = nt.mixs(M(edge, edge), gi.outputs[0], em.outputs[0])
    tr = nt.n('ShaderNodeBsdfTransparent').outputs[0]
    g.links.new(nt.mixs(gone, lit, tr), go.inputs[0])
    return g

GROUPS = {}
def add_erase(mat, key):
    if not mat or not mat.use_nodes or mat.get('erased'): return
    out = next((n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].is_linked), None)
    if not out: return
    src = out.inputs['Surface'].links[0].from_socket
    nd = mat.node_tree.nodes.new('ShaderNodeGroup'); nd.node_tree = GROUPS[key]
    mat.node_tree.links.new(src, nd.inputs[0]); mat.node_tree.links.new(nd.outputs[0], out.inputs['Surface']); mat['erased'] = True

HAZE = (.80, .66, .52)
def surf(name, build, rough=.9, key='world', haze=True, bump=None):
    """material: build(nt, position) -> colour socket; atmospheric haze + disappearance"""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); nt = NT(m.node_tree)
    out = nt.n('ShaderNodeOutputMaterial'); geo = nt.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    col = build(nt, pos, geo)
    bs = nt.n('ShaderNodeBsdfPrincipled'); nt.set(bs.inputs['Base Color'], col); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Specular IOR Level'].default_value = .25
    if bump:
        bm = nt.n('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump[0]; bm.inputs['Distance'].default_value = bump[1]
        nt.set(bm.inputs['Height'], nt.noise(pos, bump[2], 4.0)); nt.t.links.new(bm.outputs[0], bs.inputs['Normal'])
    sh = bs.outputs[0]
    if haze:
        cam = nt.n('ShaderNodeCameraData'); d = nt.math('MAXIMUM', nt.math('SUBTRACT', cam.outputs['View Distance'], 30.0), 0.0)
        fac = nt.math('SUBTRACT', 1.0, nt.math('POWER', 2.71828, nt.math('MULTIPLY', d, -.0042)))
        hz = nt.mixc(value(nt, 'gold'), (*HAZE, 1), (.98, .66, .26, 1)); hz = nt.mixc(value(nt, 'dark'), hz, (.16, .085, .14, 1))
        sh = nt.mixs(fac, sh, nt.emit(hz, 1.0))
    nt.t.links.new(sh, out.inputs['Surface'])
    if key: add_erase(m, key)
    return m

def rocky(c1, c2, strata=True):
    """stratified sandstone: bands of ochre, terracotta and cream by height, with grain"""
    def b(nt, pos, geo):
        n = nt.noise(pos, .35, 6.0, .65)
        col = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', n, .42), 6.0)), (*c1, 1), (*c2, 1))
        if strata:
            for scale, thr, tint in ((.75, .52, (.20, .060, .025, 1)), (1.6, .57, (.60, .40, .20, 1)), (3.4, .56, (.16, .055, .03, 1))):
                band = nt.noise(nt.vm('MULTIPLY', pos, (.02, .02, 1.0)), scale, 1.0)
                col = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', band, thr), 14.0)), col, tint)
        return col
    return b
def flat(c, var=.25, scale=2.0):
    def b(nt, pos, geo):
        n = nt.noise(pos, scale, 3.0)
        return nt.mixc(nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('SUBTRACT', n, .5), 2.5), .5)), (*[x * (1 - var) for x in c], 1), (*[x * (1 + var) for x in c], 1))
    return b

def dirt_amount(x, y):
    """>0 where the ground is bare earth / rock (same field used to leave grass out)"""
    path = abs(y - 7.0 - 4.0 * S(x * .11) - 1.5 * S(x * .31))
    return max(noise.noise(V((x * .085 + 3.1, y * .085, 0))) - .22, (1.3 - path) * .35, noise.noise(V((x * .33, y * .33, 5))) - .52)
def ground_z(x, y):
    r = math.hypot(x, y)
    k = min(1.0, max(0.0, (r - 9) / 22)); k = k * k * (3 - 2 * k)
    far = min(1.0, max(0.0, (r - 45) / 80))
    return k * (noise.noise(V((x * .045, y * .045, 0))) * 2.2 + noise.noise(V((x * .12, y * .12, 3))) * .55) + far * noise.noise(V((x * .016, y * .016, 7))) * 7

def mesh_from(name, verts, faces, mats=(), smooth=False, fmat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for m in mats: me.materials.append(m)
    if fmat is not None: me.polygons.foreach_set('material_index', np.array(fmat, np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); me.update(); return me
def obj(name, me, c, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.location = loc; o.scale = scale; o.rotation_euler = rot; return o
def bm_mesh(name, build, mat, smooth=False):
    me = bpy.data.meshes.new(name); b = bmesh.new(); build(b); b.to_mesh(me); b.free(); me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); return me
def cube(name, mat, bevel=.04):
    def bd(b):
        bmesh.ops.create_cube(b, size=1)
        if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=2, affect='EDGES')
    return bm_mesh(name, bd, mat)
def rock_mesh(name, mat, seed, sub=3, disp=.45):
    def bd(b):
        bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
        for v in b.verts:
            v.co *= 1 + disp * noise.noise(v.co * 1.3 + V((seed * 7.7, 0, 0))) + disp * .4 * noise.noise(v.co * 3.7 + V((0, seed * 3.1, 0)))
            v.co.z *= .72
    return bm_mesh(name, bd, mat)

def mountain_mesh(name, mats, seed, rad, hgt, segs=64, rings=44, taper=.8):
    """flat-topped stratified mesa: stacked ledges, vertical flutes, talus at the foot"""
    rnd = random.Random(seed); verts, faces = [], []
    ledge = []; r = 1.0
    for k in range(11):
        ledge.append(r * rnd.uniform(.95, 1.06)); r *= rnd.uniform(.93, 1.0) if k != 6 else .80
    for j in range(rings + 1):
        u = j / rings; k = min(10, int(u * 10.999))
        for i in range(segs):
            a = i / segs * 2 * PI; p = V((C(a) * 2.0, S(a) * 2.0, seed * 5.3))
            flute = 1 - abs(noise.noise(p * 1.7)); broad = noise.noise(p * .8)
            r = rad * (1 - (1 - taper) * u) * ledge[k] * (.70 + .30 * flute + .25 * broad + .04 * noise.noise(V((C(a) * 9, S(a) * 9, u * 14)))) + rad * .75 * max(0, 1 - u / .28) ** 2
            verts.append((C(a) * r, S(a) * r, hgt * u + noise.noise(p * 2.1 + V((0, 0, u * 6))) * hgt * .015 - .6))
    for j in range(rings):
        for i in range(segs):
            a, b = j * segs + i, j * segs + (i + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    top = len(verts); verts.append((0, 0, hgt - .5))
    for i in range(segs): faces.append((rings * segs + i, rings * segs + (i + 1) % segs, top))
    return mesh_from(name, verts, faces, mats)

def figure(c, name, mats, loc, h=1.0, yaw=0.0):
    """tiny blocky person; mats = (skin, shirt, legs, hair)"""
    root = bpy.data.objects.new(name, None); c.objects.link(root); root.location = loc; root.scale = (h,) * 3; root.rotation_euler = (0, 0, yaw)
    parts = []
    def add(n, mat, at, size, rot=(0, 0, 0)):
        o = obj(f'{name}_{n}', cube(f'{name}_{n}', mat, .06), c, at, size, rot); o.parent = root; parts.append(o); return o
    skin, shirt, legs, hair = mats
    add('legL', legs, (-.13, 0, .24), (.22, .24, .48)); add('legR', legs, (.13, 0, .24), (.22, .24, .48))
    add('torso', shirt, (0, 0, .74), (.54, .28, .54))
    add('armL', skin, (-.36, 0, .72), (.15, .17, .52), (0, .12, 0)); arm = add('armR', skin, (.36, 0, .72), (.15, .17, .52), (0, -.12, 0))
    add('head', skin, (0, 0, 1.22), (.42, .40, .40)); add('hair', hair, (0, .03, 1.46), (.48, .46, .16)); add('hairb', hair, (0, .20, 1.24), (.48, .10, .46))
    eye = surf(f'{name}_eye', flat((.01, .006, .005), 0), key=None, haze=False)
    add('eyeL', eye, (-.09, -.21, 1.25), (.055, .02, .085)); add('eyeR', eye, (.09, -.21, 1.25), (.055, .02, .085)); add('mouth', eye, (0, -.21, 1.11), (.13, .02, .03))
    return root, arm, parts

# ------------------------------------------------------------------ world
class World:
    def __init__(s):
        for k, glow, cell, keep in (('world', (.62, .25, 1.0), .7, True), ('gold', (1.0, .72, .18), .085, False), ('pink', (1.0, .15, .55), .085, False),
                                    ('town', (.62, .25, 1.0), .22, False), ('memo', (1.0, .72, .3), .11, False)):
            GROUPS[k] = erase_group(k, glow, cell, keep)
        root = coll('ENVIRONMENT_BASE'); s.ce = root
        s.cm = coll('MOUNTAINS', root); s.cr = coll('ROCKS', root); s.cv = coll('VEGETATION', root); s.cs = coll('SKY_AND_LIGHTING'); s.cd = coll('DESTRUCTION')
        rnd = random.Random(11)
        s.rockm = surf('Rock', rocky((.40, .17, .07), (.50, .26, .11)), bump=(.55, .12, 3.0))
        s.rockg = surf('RockGrey', rocky((.30, .13, .06), (.46, .27, .13), False), bump=(.55, .12, 3.0))
        s.mtn = surf('Mountain', rocky((.42, .17, .06), (.54, .27, .10)), bump=(.7, .5, .9))
        s.mtn2 = surf('MountainGrey', rocky((.36, .13, .055), (.50, .31, .15)), bump=(.7, .5, .9))
        s.sky_world(); s.lights(); s.terrain(); s.grass(rnd); s.mountains(rnd); s.stones(rnd); s.breakable(rnd)
        s.town = V((-17.0, 19.0, ground_z(-17.0, 19.0))); s.ash_setup()

    # ---- sky
    def sky_world(s):
        w = bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); nt = NT(w.node_tree)
        tc = nt.n('ShaderNodeTexCoord'); d = tc.outputs['Generated']
        z = nt.vm('DOT_PRODUCT', d, (0, 0, 1))
        cr = nt.n('ShaderNodeValToRGB'); nt.set(cr.inputs['Fac'], nt.clamp01(z)); el = cr.color_ramp.elements
        el[0].position = 0; el[0].color = (*HAZE, 1); el[1].position = .07; el[1].color = (.46, .62, .86, 1)
        for p, c in ((.26, (.085, .27, .72, 1)), (.75, (.010, .075, .40, 1))): e = el.new(p); e.color = c
        gr = nt.n('ShaderNodeValToRGB'); nt.set(gr.inputs['Fac'], nt.clamp01(z)); el = gr.color_ramp.elements
        el[0].position = 0; el[0].color = (1.0, .72, .28, 1); el[1].position = .12; el[1].color = (.95, .50, .08, 1)
        for p, c in ((.40, (.42, .17, .02, 1)), (.8, (.10, .03, .03, 1))): e = el.new(p); e.color = c
        sky = nt.mixc(value(nt, 'gold'), cr.outputs[0], gr.outputs[0])
        # clouds: two layers projected onto a plane, so they shrink towards the horizon
        inv = nt.math('DIVIDE', 1.0, nt.math('ADD', nt.math('MAXIMUM', z, 0.0), .16))
        plane = nt.vm('SCALE', d, scale=inv)
        shift = nt.n('ShaderNodeCombineXYZ'); nt.set(shift.inputs[0], value(nt, 'wind'))
        plane = nt.vm('ADD', nt.vm('MULTIPLY', plane, (1, 1, 0)), shift.outputs[0])
        a = nt.noise(plane, .85, 9.0, .66); shade = nt.noise(nt.vm('ADD', plane, (.09, -.07, 0)), .85, 9.0, .66)
        cov = nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', a, .50), 7.0))
        lit = nt.clamp01(nt.math('ADD', .62, nt.math('MULTIPLY', nt.math('SUBTRACT', a, shade), 7.0)))
        ccol = nt.mixc(lit, (.40, .50, .75, 1), (1.25, 1.22, 1.18, 1))
        ccol = nt.mixc(value(nt, 'gold'), ccol, nt.mixc(lit, (.55, .22, .04, 1), (2.2, 1.35, .45, 1)))
        hfade = nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', z, .015), 14.0))
        sky = nt.mixc(nt.math('MULTIPLY', cov, hfade), sky, ccol)
        sunv = nt.vm('DOT_PRODUCT', d, tuple(SUN_DIR))
        sky = nt.vm('ADD', sky, nt.vm('SCALE', (1.0, .88, .62), scale=nt.math('MULTIPLY', nt.math('POWER', nt.math('MAXIMUM', sunv, 0.0), 700.0), 9.0)))
        # the sky splits between the two powers
        side = nt.vm('DOT_PRODUCT', d, (1, 0, 0))
        k = nt.clamp01(nt.math('ADD', .5, nt.math('MULTIPLY', side, 2.2)))
        split = nt.mixc(k, (1.1, .52, .03, 1), (.85, .01, .30, 1))
        sky = nt.mixc(nt.math('MULTIPLY', value(nt, 'split'), .78), sky, nt.vm('MULTIPLY', split, nt.vm('ADD', nt.vm('SCALE', sky, scale=.5), (.35, .35, .35))))
        # losing colour, then the void
        grey = nt.vm('DOT_PRODUCT', sky, (.2, .7, .1))
        gv = nt.n('ShaderNodeCombineXYZ')
        for i in range(3): nt.set(gv.inputs[i], grey)
        sky = nt.mixc(value(nt, 'dark'), sky, nt.vm('MULTIPLY', gv.outputs[0], (.30, .14, .30)))
        # twilight storm: churning violet and ember clouds instead of holes
        sw = nt.noise(nt.vm('MULTIPLY', plane, (1, 1, 0)), 1.6, 8.0, .68)
        storm = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', sw, .46), 5.0)), (.018, .008, .045, 1), (.19, .065, .17, 1))
        low = nt.clamp01(nt.math('SUBTRACT', 1.0, nt.math('MULTIPLY', nt.math('MAXIMUM', z, 0.0), 6.0)))
        storm = nt.mixc(nt.math('MULTIPLY', low, low), storm, (.75, .22, .07, 1))
        sky = nt.mixc(nt.clamp01(nt.math('MULTIPLY', value(nt, 'void'), 1.9)), sky, storm)
        # below the horizon (seen where the land has been erased): a soft abyss of mist, never a flat fill
        mist = nt.noise(nt.vm('MULTIPLY', d, (1, 1, 3.0)), 3.0, 6.0, .65)
        under = nt.mixc(value(nt, 'dark'), (.56, .47, .47, 1), (.050, .024, .095, 1))
        under = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', mist, .48), 4.0)), under, nt.mixc(value(nt, 'dark'), (.95, .80, .66, 1), (.22, .09, .24, 1)))
        sky = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', -0.0, z), 14.0)), sky, under)
        bg = nt.n('ShaderNodeBackground'); nt.set(bg.inputs['Color'], sky); nt.set(bg.inputs['Strength'], value(nt, 'skyk', 1.0))
        out = nt.n('ShaderNodeOutputWorld'); nt.t.links.new(bg.outputs[0], out.inputs['Surface'])

    def lights(s):
        def sun(name, color, power, direction, angle):
            l = bpy.data.lights.new(name, 'SUN'); l.color = color; l.energy = power; l.angle = math.radians(angle)
            o = bpy.data.objects.new(name, l); s.cs.objects.link(o); o.rotation_euler = V(direction).to_track_quat('Z', 'Y').to_euler(); return o
        s.sun = sun('Sun', (1.0, .93, .80), 3.4, SUN_DIR, 1.2)
        s.fill = sun('SkyFill', (.55, .72, 1.0), .7, (.55, -.7, .35), 40)
        s.rim = sun('Rim', (1.0, .86, .62), 2.2, (.35, .85, .42), 4)

    # ---- ground
    def terrain(s):
        def col(nt, pos, geo):
            att = nt.n('ShaderNodeAttribute', attribute_name='dirt').outputs['Fac']
            n = nt.noise(pos, .23, 5.0, .65); fine = nt.noise(pos, 3.2, 3.0)
            grass = nt.mixc(nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('SUBTRACT', n, .5), 4.0), .5)), (.42, .20, .065, 1), (.55, .31, .11, 1))
            grass = nt.mixc(nt.clamp01(nt.math('MULTIPLY', nt.math('SUBTRACT', fine, .55), 5.0)), grass, (.62, .40, .17, 1))
            earth = nt.mixc(nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('SUBTRACT', fine, .5), 3.0), .5)), (.24, .075, .03, 1), (.36, .13, .05, 1))
            k = nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('ADD', att, nt.math('MULTIPLY', nt.math('SUBTRACT', fine, .5), .22)), 5.0), .2))
            return nt.mixc(k, grass, earth)
        m = surf('Ground', col, bump=(.6, .14, 4.0))
        N = 300
        def axis(i): u = i / N * 2 - 1; return math.copysign(abs(u) ** 2.3, u) * 330 + u * 14
        xs = [axis(i) for i in range(N + 1)]
        verts = [(x, y, ground_z(x, y)) for y in xs for x in xs]
        faces = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
        me = mesh_from('Ground', verts, faces, [m], smooth=True)
        a = me.attributes.new('dirt', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array([dirt_amount(v[0], v[1]) for v in verts], np.float32))
        s.ground = obj('Ground', me, s.ce); s.gbase = np.array(verts, np.float32); s.gcur = None
        r = np.hypot(s.gbase[:, 0], s.gbase[:, 1]); s.gnear = np.nonzero(r < 16)[0]

    def craters(s, craters):
        """[(cx, cy, radius, depth, amount)]"""
        key = tuple(tuple(round(v, 3) for v in c) for c in craters)
        if key == s.gcur: return
        s.gcur = key; co = s.gbase.copy(); x, y = co[s.gnear, 0], co[s.gnear, 1]; z = co[s.gnear, 2]
        for cx, cy, rad, depth, amt in craters:
            q = np.hypot(x - cx, y - cy) / rad
            z -= np.where(q < 1, depth * amt * (1 - q * q), 0)
            z += depth * .5 * amt * np.maximum(0, 1 - np.abs(q - 1.12) / .28)
        co[s.gnear, 2] = z
        s.ground.data.vertices.foreach_set('co', co.ravel()); s.ground.data.update()

    def grass(s, rnd):
        def gcol(nt, pos, geo):
            h = nt.vm('DOT_PRODUCT', pos, (0, 0, 1)); n = nt.noise(pos, .23, 5.0, .65)
            base = nt.mixc(nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('SUBTRACT', n, .5), 4.0), .5)), (.22, .13, .03, 1), (.40, .28, .08, 1))
            return nt.mixc(nt.clamp01(nt.math('MULTIPLY', h, 2.6)), base, (.70, .52, .18, 1))
        m = surf('Grass', gcol, rough=.75)
        clumps = []
        for k in range(8):
            r = random.Random(100 + k); verts, faces = [], []
            for b in range(26):
                a = r.uniform(0, 2 * PI); d = r.uniform(0, .42) ** .8; bx, by = C(a) * d, S(a) * d
                h = r.uniform(.14, .40); w = r.uniform(.011, .021); face = r.uniform(0, PI); lean = V((r.uniform(-.5, .5), r.uniform(-.5, .5), 0)) * h
                side = V((C(face), S(face), 0)); n0 = len(verts)
                for j, (u, ww) in enumerate(((0, 1.0), (.55, .75), (1.0, 0.0))):
                    p = V((bx, by, h * u)) + lean * u * u
                    if ww: verts.extend([p - side * w * ww, p + side * w * ww])
                    else: verts.append(p)
                faces.extend([(n0, n0 + 1, n0 + 3, n0 + 2), (n0 + 2, n0 + 3, n0 + 4)])
            clumps.append(mesh_from(f'Clump{k}', verts, faces, [m]))
        s.blades = []
        def scatter(count, r0, r1, sc):
            n = 0
            while n < count:
                a = rnd.uniform(0, 2 * PI); r = math.sqrt(rnd.uniform(r0 * r0, r1 * r1)); x, y = C(a) * r, S(a) * r
                if dirt_amount(x, y) > -.02: continue
                k = rnd.uniform(.7, 1.3) * sc * (.55 if r < 6 else 1.0)
                o = obj(f'G{len(s.blades)}', clumps[rnd.randrange(8)], s.cv, (x, y, ground_z(x, y) - .02), (k, k, k), (0, 0, rnd.uniform(0, 6.28)))
                s.blades.append((o, x, y, ground_z(x, y), k, o.rotation_euler.z)); n += 1
        scatter(260, 3, 15, .7); scatter(320, 15, 34, 1.0); scatter(260, 34, 62, 1.4)

    def mountains(s, rnd):
        variants = [mountain_mesh(f'Mtn{i}', [s.mtn if i % 3 else s.mtn2], 3 + i, 1.0, rnd.uniform(1.6, 3.2) if i < 5 else rnd.uniform(5.0, 7.0), taper=rnd.uniform(.72, .9)) for i in range(7)]
        def put_(i, x, y, r, h, yaw=0.0):
            hm = variants[i].vertices[-1].co.z
            o = obj(f'Mountain_{len(s.cm.objects)}', variants[i], s.cm, (x, y, ground_z(x, y) - .5), (r, r, h / hm), (0, 0, yaw)); return o
        for i, (x, y, r, h) in enumerate(((-19, 34, 4.5, 17), (-13, 40, 3.0, 10), (24, 46, 6.0, 23), (31, 40, 3.2, 12), (-44, 20, 7, 19), (48, 8, 8, 22), (6, 78, 7, 30), (-30, 66, 9, 24),
                                          (-52, -18, 8, 20), (38, -40, 7, 18), (-12, -62, 9, 24), (20, -70, 6, 27), (60, -12, 6, 29), (-70, 40, 10, 26))):
            put_(i % 7, x, y, r * (1.0 if i % 7 < 5 else .5), h * .85, rnd.uniform(0, 6))
        for k in range(46):                                     # ranges layered on the horizon
            a = k / 46 * 2 * PI + rnd.uniform(-.05, .05); layer = k % 3; r = (125, 180, 245)[layer] + rnd.uniform(-12, 12)
            put_(rnd.randrange(7), C(a) * r, S(a) * r, rnd.uniform(14, 30), rnd.uniform(14, 30) + layer * 14, rnd.uniform(0, 6))

    def stones(s, rnd):
        meshes = [rock_mesh(f'Stone{i}', s.rockm if i % 2 else s.rockg, i) for i in range(8)]
        def put_(x, y, sz, sink=.25):
            obj(f'Stone_{len(s.cr.objects)}', meshes[rnd.randrange(8)], s.cr, (x, y, ground_z(x, y) + sz * (.5 - sink)),
                (sz * rnd.uniform(.8, 1.3), sz * rnd.uniform(.8, 1.2), sz * rnd.uniform(.7, 1.25)), (rnd.uniform(-.15, .15), rnd.uniform(-.15, .15), rnd.uniform(0, 6)))
        for x, y, sz in ((-8.5, 6.5, 1.5), (-10, 7.4, .8), (9.5, 9, 1.9), (11.4, 8.0, .9), (-13, -3, 1.2), (12.5, -5, 1.4), (-4, 15, 2.6), (6, 21, 3.4), (-31, 7, 2.0), (19, 17, 2.8), (3, -15, 1.6), (-7, -12, 1.0)):
            put_(x, y, sz)
        for k in range(240):
            a = rnd.uniform(0, 2 * PI); r = rnd.uniform(5.5, 70)
            sz = rnd.uniform(.08, .5) if r < 16 else rnd.uniform(.2, 1.4)
            if math.hypot(C(a) * r + 17, S(a) * r - 16) > 11: put_(C(a) * r, S(a) * r, sz)
        for k in range(420):                                    # pebbles
            x, y = rnd.uniform(-14, 14), rnd.uniform(-14, 14)
            put_(x, y, rnd.uniform(.025, .075), .1)

    def plants(s, rnd):
        leafm = surf('Leaves', flat((.055, .19, .022), .45, 1.6), rough=.8, bump=(.8, .25, 6.0))
        leafm2 = surf('Leaves2', flat((.10, .28, .03), .4, 1.6), rough=.8, bump=(.8, .25, 6.0))
        trunkm = surf('Trunk', flat((.11, .055, .025), .3, 4.0))
        blobs = [rock_mesh(f'Blob{i}', leafm if i % 2 else leafm2, 40 + i, 4, .5) for i in range(4)]
        def cyl(b): bmesh.ops.create_cone(b, cap_ends=True, radius1=.5, radius2=.3, depth=1, segments=8)
        trunk = bm_mesh('TrunkMesh', cyl, trunkm)
        for k in range(46):
            a = rnd.uniform(0, 2 * PI); r = rnd.uniform(24, 85); x, y = C(a) * r, S(a) * r; h = rnd.uniform(2.0, 4.2); z = ground_z(x, y)
            if math.hypot(x + 17, y - 16) < 12: continue
            obj(f'Trunk_{k}', trunk, s.cv, (x, y, z + h * .4), (h * .18, h * .18, h * .85))
            for j in range(5):
                obj(f'Crown_{k}_{j}', blobs[rnd.randrange(4)], s.cv, (x + rnd.uniform(-.35, .35) * h, y + rnd.uniform(-.35, .35) * h, z + h * (.85 + rnd.uniform(0, .45))), (h * rnd.uniform(.28, .46),) * 3, (0, 0, rnd.uniform(0, 6)))
        for k in range(130):
            a = rnd.uniform(0, 2 * PI); r = rnd.uniform(8, 45); x, y = C(a) * r, S(a) * r; sz = rnd.uniform(.18, .55)
            if math.hypot(x + 17, y - 16) < 11: continue
            obj(f'Bush_{k}', blobs[rnd.randrange(4)], s.cv, (x, y, ground_z(x, y) + sz * .4), (sz, sz, sz * .8), (0, 0, rnd.uniform(0, 6)))

    def village(s, rnd):
        c = coll('VILLAGE', s.ce)
        wall = surf('Wall', flat((.75, .66, .50), .08), key='town'); roof = surf('Roof', flat((.45, .075, .035), .2), key='town'); door = surf('Door', flat((.10, .05, .025), .1), key='town')
        def roofm(b):
            bmesh.ops.create_cone(b, cap_ends=True, radius1=.72, radius2=0, depth=1, segments=4, matrix=Matrix.Rotation(PI / 4, 4, 'Z'))
        rm = bm_mesh('RoofMesh', roofm, roof); wm = cube('WallMesh', wall, .02); dm = cube('DoorMesh', door, .02)
        cx, cy = -17.0, 19.0; s.town = V((cx, cy, ground_z(cx, cy)))
        for i, (dx, dy, sc) in enumerate(((0, 0, 1.3), (3.4, 1.0, 1.0), (-3.0, 1.6, 1.1), (1.2, 4.0, .9), (-1.8, -3.0, .8), (4.6, -2.2, .85), (-5.4, -1.0, .9))):
            x, y = cx + dx, cy + dy; z = ground_z(x, y); yaw = rnd.uniform(-.4, .4)
            obj(f'House_{i}', wm, c, (x, y, z + .75 * sc), (2.0 * sc, 1.7 * sc, 1.5 * sc), (0, 0, yaw))
            obj(f'Roof_{i}', rm, c, (x, y, z + 2.0 * sc), (2.5 * sc, 2.2 * sc, 1.0 * sc), (0, 0, yaw))
            obj(f'DoorO_{i}', dm, c, (x + S(yaw) * .86 * sc, y - C(yaw) * .86 * sc, z + .42 * sc), (.45 * sc, .06, .8 * sc), (0, 0, yaw))
        skin = surf('TSkin', flat((.55, .30, .18), .05), key='town'); hair = surf('THair', flat((.05, .025, .012), .1), key='town')
        shirts = [surf(f'TShirt{i}', flat(col, .08), key='town') for i, col in enumerate(((.02, .12, .45), (.5, .04, .05), (.6, .4, .02), (.1, .35, .25)))]
        for i, (dx, dy) in enumerate(((1.6, -2.4), (-.8, -4.6), (3.0, -4.2), (-3.8, -3.4), (5.6, -4.6), (.6, -6.0))):
            x, y = cx + dx, cy + dy
            figure(c, f'Folk{i}', (skin, shirts[i % 4], shirts[(i + 2) % 4], hair), (x, y, ground_z(x, y)), rnd.uniform(.8, 1.05), rnd.uniform(-.5, .5))

    def water(s):
        def col(nt, pos, geo): return nt.mixc(nt.clamp01(nt.math('ADD', nt.math('MULTIPLY', nt.math('SUBTRACT', nt.noise(pos, .3, 3), .5), 3), .5)), (.01, .10, .25, 1), (.02, .22, .42, 1))
        m = surf('Water', col, rough=.06, bump=(.25, .1, 1.5))
        n = 64; verts = [(C(i / n * 2 * PI) * 1.0, S(i / n * 2 * PI) * 1.0, 0) for i in range(n)]
        s.sea = obj('Sea', mesh_from('Sea', verts, [tuple(range(n))], [m]), s.ce, (46, 70, ground_z(46, 70) + 1.4), (34, 26, 1))

    def breakable(s, rnd):
        """the rock spire a fighter is driven through"""
        meshes = [rock_mesh(f'Chunk{i}', s.mtn, 60 + i, 2, .35) for i in range(6)]
        base = V((8.6, 2.6, 0)); s.spire = base; s.chunks = []
        for k in range(16):
            rad = 1.55 - k * .055 + rnd.uniform(-.12, .12)
            for i in range(9):
                a = i / 9 * 2 * PI + k * .37; rr = rad * .62 if i < 8 else 0.0
                p = base + V((C(a) * rr, S(a) * rr, k * .42 + .15)); sz = rnd.uniform(.5, .66) * (1 - k * .018)
                o = obj(f'Chunk_{k}_{i}', meshes[rnd.randrange(6)], s.cd, p, (sz, sz, sz), (rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), rnd.uniform(0, 6)))
                vel = V((rnd.uniform(1.5, 7), rnd.uniform(-4, 4), rnd.uniform(0, 5))); spin = V((rnd.uniform(-7, 7), rnd.uniform(-7, 7), rnd.uniform(-7, 7)))
                s.chunks.append((o, p.copy(), o.rotation_euler.copy(), vel, spin, sz))

    def smash(s, age, height=2.0):
        """age < 0: intact; age >= 0 the spire bursts where hit"""
        for o, p, r, v, w, sz in s.chunks:
            if age is None or age < 0 or p.z < height - 1.4:
                o.location = p; o.rotation_euler = r; continue
            near = 1 / (1 + .45 * abs(p.z - height)); vel = v * (near + .18)
            q = p + vel * age + V((0, 0, -4.9 * age * age)); floor = sz * .45
            if q.z < floor:
                a, b, cc = -4.9, vel.z, p.z - floor; tl = (-b - math.sqrt(max(0, b * b - 4 * a * cc))) / (2 * a); q = p + vel * tl * 1.1; q.z = floor
                o.rotation_euler = (r.x + w.x * tl, r.y + w.y * tl, r.z + w.z * tl)
            else: o.rotation_euler = (r.x + w.x * age * near, r.y + w.y * age * near, r.z + w.z * age * near)
            o.location = q

    # ---- ash that peels off whatever is being erased
    def ash_setup(s):
        rs = np.random.default_rng(5); pts = []; bpy.context.view_layer.update()
        for o in list(s.cm.objects) + list(s.cr.objects)[::2]:
            co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M_ = np.array(o.matrix_world); n = min(len(co), 500 if o.name.startswith('Mountain') else 8)
            idx = rs.choice(len(co), n, replace=False); base = co[idx] @ M_[:3, :3].T + M_[:3, 3]
            pts.append(base + rs.normal(0, .35, base.shape))
        g = s.gbase[rs.choice(len(s.gbase), 18000, replace=False)]; g = g[np.hypot(g[:, 0], g[:, 1]) < 90]
        P = np.concatenate(pts + [g]).astype(np.float32); s.ashP = P; s.ashF = keep_field(P); s.ashR = rs.random((len(P), 4)).astype(np.float32)
        NMAX = 9000; s.NMAX = NMAX
        tet = np.array(((1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)), np.float32) / 1.7; s.tet = tet
        tris = ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2))
        faces = [tuple(i * 4 + v for v in t) for i in range(NMAX) for t in tris]
        mats = []
        for nm, col in (('AshGold', (1.0, .62, .16)), ('AshViolet', (.55, .18, 1.0))):
            m = bpy.data.materials.new(nm); m.use_nodes = True; m.node_tree.nodes.clear(); nt = NT(m.node_tree); out = nt.n('ShaderNodeOutputMaterial')
            nt.t.links.new(nt.emit((*col, 1), 4.0), out.inputs['Surface']); mats.append(m)
        me = mesh_from('Ash', [(0, 0, -50)] * (NMAX * 4), faces, mats, fmat=[(i % 2) for i in range(NMAX) for _ in tris])
        s.ashob = obj('Ash', me, s.cd); s.ashob.visible_shadow = False
    def ash(s, t, amount, cam):
        co = np.zeros((s.NMAX, 4, 3), np.float32); co[..., 2] = -50
        if amount > .01:
            age = (amount - s.ashF) / .30                                   # how long ago the front passed
            sel = np.nonzero((age > -.12) & (age < 1.0))[0]
            if len(sel):
                loop = (np.clip(age[sel], 0, 1) + t * (.10 + .12 * s.ashR[sel, 0]) + s.ashR[sel, 1]) % 1.0
                if len(sel) > s.NMAX:
                    order = np.argsort(s.ashR[sel, 3])[:s.NMAX]; sel, loop = sel[order], loop[order]
                r = s.ashR[sel]; p = s.ashP[sel].copy()
                p[:, 2] += loop * (2.0 + 6.0 * r[:, 2]); p[:, 0] += loop * loop * 3.5 + np.sin(t * 1.7 + r[:, 1] * 20) * loop; p[:, 1] += np.cos(t * 1.3 + r[:, 0] * 20) * loop
                d = np.linalg.norm(p - np.array(cam, np.float32), axis=1)
                sz = (.022 + d * .0042) * (.4 + r[:, 3]) * np.clip((1 - loop) * 1.6, 0, 1) * np.clip(loop * 8, 0, 1)
                co[:len(sel)] = p[:, None, :] + s.tet[None] * sz[:, None, None]
        s.ashob.data.vertices.foreach_set('co', co.ravel()); s.ashob.data.update()

    # ---- per frame
    def update(s, t, w):
        """w: dict(gold, dark, void, erase, split, town, craters, smash, blasts=[(x, y, radius, strength)], show=bool)"""
        for k in ('gold', 'dark', 'void', 'split'): put(k, w.get(k, 0.0))
        put('world.body', w.get('erase', 0.0)); put('town.body', w.get('town', 0.0)); put('wind', t * .012 + w.get('gale', 0.0))
        put('skyk', w.get('skyk', 1.0))
        s.craters(w.get('craters', [])); s.smash(w.get('smash'))
        gold, dark, split = w.get('gold', 0), w.get('dark', 0), w.get('split', 0)
        def lerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
        s.sun.data.color = lerp(lerp((1.0, .93, .80), (1.0, .70, .28), gold), (.45, .38, .75), dark); s.sun.data.energy = 3.4 * (1 - .68 * dark) * (1 - .45 * split)
        s.fill.data.color = lerp((.55, .72, 1.0), (1.0, .20, .55), split); s.fill.data.energy = .7 + .7 * split
        s.rim.data.color = lerp(lerp((1.0, .86, .62), (.62, .30, 1.0), dark), (1.0, .66, .12), split); s.rim.data.energy = 2.2 + 1.2 * split + .8 * dark
        craters = w.get('craters', []); blasts = w.get('blasts', []); gale = w.get('flat', 0.0)
        for o, x, y, z, k, yaw in s.blades:
            d2 = x * x + y * y
            if d2 > 1200: continue
            ph = x * .37 + y * .29
            rx = .10 * S(t * 2.1 + ph) + .05 * S(t * 5.3 + ph * 2.3); ry = .08 * S(t * 1.7 + ph * 1.7); hk = 1.0; zz = z
            for bx, by, rad, st in blasts:
                dx, dy = x - bx, y - by; d = math.hypot(dx, dy) + 1e-4
                f = st * max(0.0, 1 - abs(d - rad) / 3.0) + st * .45 * (d < rad) * max(0.0, 1 - d / 14)
                if f > .01: rx += -dy / d * f * 1.25; ry += dx / d * f * 1.25; hk *= 1 - .35 * min(1, f)
            if gale:
                d = math.sqrt(d2) + 1e-4; f = gale * max(0.0, 1 - d / 22)
                rx += -y / d * f * (1.0 + .25 * S(t * 19 + ph * 3)); ry += x / d * f * (1.0 + .25 * S(t * 23 + ph)); hk *= 1 - .3 * f
            for cx, cy, rad, depth, amt in craters:
                if (x - cx) ** 2 + (y - cy) ** 2 < (rad * 1.15) ** 2: hk *= 1 - amt
            o.rotation_euler = (rx, ry, yaw); o.scale = (k, k, k * hk) if hk > .06 else (0, 0, 0); o.location = (x, y, zz)
