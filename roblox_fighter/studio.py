"""Shared studio: flat-but-rich Roblox lighting, gradient backdrop, contact shadows."""
import bpy, bmesh, math
from mathutils import Vector
def _mat(name, rgb, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; return m
def setup_studio(scene, coll):
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = True; scene.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('Studio'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (.55, .65, .85, 1); amb.inputs[1].default_value = .55
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); ramp = nt.nodes.new('ShaderNodeValToRGB'); sky = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value']); mr.inputs['From Min'].default_value = -.25; mr.inputs['From Max'].default_value = .35
    nt.links.new(mr.outputs['Result'], ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position = 0; e[0].color = (.20, .27, .42, 1); e[1].position = 1; e[1].color = (.035, .07, .20, 1)
    m2 = ramp.color_ramp.elements.new(.45); m2.color = (.30, .46, .72, 1)
    nt.links.new(ramp.outputs['Color'], sky.inputs[0])
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(amb.outputs[0], mix.inputs[1]); nt.links.new(sky.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    def mesh(name, build, m):
        me = bpy.data.meshes.new(name); b = bmesh.new(); build(b); b.to_mesh(me); b.free(); me.materials.append(m); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o
    mesh('Floor', lambda b: bmesh.ops.create_circle(b, cap_ends=True, radius=40, segments=96), _mat('floor', (.20, .25, .36))).is_shadow_catcher = True
    mesh('Podium', lambda b: bmesh.ops.create_cone(b, cap_ends=True, radius1=1.75, radius2=1.70, depth=.08, segments=96), _mat('podium', (.32, .36, .46), .7)).location.z = -.042
    def light(name, kind, loc, energy, color=(1, 1, 1), size=3):
        l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
        if kind == 'AREA': l.size = size
        if kind == 'SUN': l.angle = math.radians(14)
        o = bpy.data.objects.new(name, l); coll.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, 1.3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    light('Key', 'SUN', (4, -6, 7), 2.4, (1, .95, .88)); light('Fill', 'AREA', (-5, -4, 2.5), 160, (.75, .85, 1), 5)
    light('RimL', 'AREA', (-3.5, 4, 3.5), 260, (.7, .82, 1), 2.5); light('RimR', 'AREA', (3.8, 3.6, 3), 200, (1, .82, .55), 2.5); light('BackFill', 'SUN', (-2, 7, 4), .45)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); coll.objects.link(cam); scene.camera = cam; return cam
def aim(cam, loc, tgt, lens):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def shoot(scene, cam, loc, tgt, lens, path):
    aim(cam, loc, tgt, lens); scene.render.filepath = path; bpy.ops.render.render(write_still=True)
def backdrop(path):
    """composite the transparent render over a smooth studio gradient with a soft glow behind the character"""
    from PIL import Image
    import numpy as np
    im = Image.open(path).convert('RGBA'); W, H = im.size
    y, x = np.mgrid[0:H, 0:W].astype('float32'); y /= H; x /= W
    top, bot = np.array([28, 40, 82], 'float32'), np.array([120, 152, 204], 'float32')
    bg = top + (bot - top) * np.clip(y * 1.15, 0, 1)[..., None]
    glow = np.exp(-(((x - .5) / .34) ** 2 + ((y - .46) / .30) ** 2))[..., None]
    bg = bg + (np.array([190, 214, 255], 'float32') - bg) * glow * .55
    bg += np.random.default_rng(1).uniform(-.6, .6, bg.shape)
    out = Image.fromarray(np.clip(bg, 0, 255).astype('uint8'), 'RGB').convert('RGBA'); out.alpha_composite(im); out.convert('RGB').save(path)
