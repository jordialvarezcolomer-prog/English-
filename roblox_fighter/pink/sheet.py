"""Cinematic studio and model sheet: a large close-up beside front / three-quarter / side / back, no empty cells.
Env: SCALE (resolution factor), SAMPLES, VIEWS=front,face,..."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
VIEWS = dict(face=((1.3, -5.7, 2.75), (.02, 0, 2.50), 85, 1600, 2400),
             front=((0, -10.4, 2.1), (0, 0, 1.80), 85, 900, 1200), three_quarter=((5.9, -8.6, 2.7), (0, .12, 1.80), 85, 900, 1200),
             side=((10.6, .25, 2.1), (0, .28, 1.80), 85, 900, 1200), back=((-3.4, 9.9, 2.7), (0, .1, 1.80), 85, 900, 1200))

def setup(scene, coll):
    scene.render.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02
    cy.max_bounces = 5; cy.sample_clamp_indirect = 5.0
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = True; scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('SheetWorld'); scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.20, .17, .30, 1); bg.inputs[1].default_value = .42
    def light(name, loc, energy, color, size, tgt=(0, 0, 1.8)):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.color = color; l.size = size
        o = bpy.data.objects.new(name, l); coll.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    light('Key', (3.8, -4.6, 5.4), 300, (1.0, .90, .80), 2.2)
    light('Fill', (-5.2, -3.6, 1.9), 60, (.62, .74, 1.0), 4.5)
    light('Rim_Cyan', (-3.6, 3.0, 3.4), 290, (.30, .72, 1.0), 1.2)
    light('Rim_Magenta', (3.9, 2.9, 2.7), 230, (1.0, .28, .70), 1.2)
    light('Hair_Top', (.3, 1.6, 6.2), 150, (1.0, .85, .72), 1.6)
    light('Softbox_Low', (-1.2, -5.0, .5), 25, (1.0, .72, .55), 2.0)
    me = bpy.data.meshes.new('Floor'); bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=9, segments=96); bm.to_mesh(me); bm.free()
    fl = bpy.data.objects.new('Floor', me); coll.objects.link(fl); fl.is_shadow_catcher = True
    cam = bpy.data.objects.new('SheetCam', bpy.data.cameras.new('SheetCam')); coll.objects.link(cam); scene.camera = cam; return cam

def backdrop(path, face=False):
    im = Image.open(path).convert('RGBA'); W, H = im.size
    y, x = np.mgrid[0:H, 0:W].astype('float32'); y /= H; x /= W
    top, mid, bot = np.array([13, 10, 27], 'f4'), np.array([46, 34, 74], 'f4'), np.array([17, 13, 31], 'f4')
    t = np.clip(y / .72, 0, 1)[..., None]; b = np.clip((y - .72) / .28, 0, 1)[..., None]
    bg = top + (mid - top) * t ** 1.3; bg = bg + (bot - bg) * b
    glow = np.exp(-(((x - .5) / (.42 if face else .36)) ** 2 + ((y - .45) / .30) ** 2))[..., None]
    bg = bg + (np.array([128, 96, 172], 'f4') - bg) * glow * .55
    bg *= (1 - .38 * np.clip(((x - .5) ** 2 + (y - .5) ** 2) * 2.2 - .15, 0, 1))[..., None]
    bg += np.random.default_rng(3).uniform(-1.2, 1.2, bg.shape)
    fg = np.asarray(im, 'f4') / 255; a = fg[..., 3:]; out = fg[..., :3] * a + bg / 255 * (1 - a)
    # gentle bloom on the brightest highlights and gems
    import cv2
    hot = np.clip(out - .80, 0, 1) * a; k = W / 1600
    out = np.clip(out + cv2.GaussianBlur(hot, (0, 0), 14 * k) * .9 + cv2.GaussianBlur(hot, (0, 0), 3 * k) * .35, 0, 1)
    Image.fromarray((out * 255 + .5).astype('uint8'), 'RGB').save(path)

def compose(S):
    W1, H1, w, h = int(1600 * S), int(2400 * S), int(900 * S), int(1200 * S)
    sheet = Image.new('RGB', (W1 + 2 * w, H1), (20, 16, 36))
    paste = lambda n, x, y: sheet.paste(Image.open(os.path.join(HERE, f'render_{n}.png')), (x, y))
    paste('face', 0, 0)
    for n, x, y in (('front', W1, 0), ('three_quarter', W1 + w, 0), ('side', W1, h), ('back', W1 + w, h)): paste(n, x, y)
    d = ImageDraw.Draw(sheet); g = max(2, int(5 * S))
    for r in ((W1 - g // 2, 0, W1 + g // 2, H1), (W1 + w - g // 2, 0, W1 + w + g // 2, H1), (W1, h - g // 2, W1 + 2 * w, h + g // 2)): d.rectangle(r, fill=(226, 172, 60))
    font = ImageFont.load_default(size=max(10, int(34 * S)))
    for txt, x, y in (('PRIMER PLANO', 0, H1), ('FRONTAL', W1, h), ('TRES CUARTOS', W1 + w, h), ('LATERAL', W1, H1), ('TRASERA', W1 + w, H1)):
        d.text((x + int(36 * S), y - int(64 * S)), txt, fill=(236, 214, 160), font=font)
    sheet.save(os.path.join(HERE, 'model_sheet.png'))

def render_sheet(scene, coll):
    cam = setup(scene, coll)
    scene.cycles.samples = int(os.environ.get('SAMPLES', 72)); S = float(os.environ.get('SCALE', 1))
    only = os.environ.get('VIEWS', '')
    for name, (loc, tgt, lens, w, h) in VIEWS.items():
        if only and name not in only.split(','): continue
        cam.location = loc; cam.data.lens = lens; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = int(w * S), int(h * S)
        p = os.path.join(HERE, f'render_{name}.png'); scene.render.filepath = p; bpy.ops.render.render(write_still=True)
        backdrop(p, name == 'face'); print('rendered', name, flush=True)
    if all(os.path.exists(os.path.join(HERE, f'render_{n}.png')) for n in VIEWS): compose(S); print('sheet ok')
