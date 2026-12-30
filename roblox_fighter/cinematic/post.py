"""Compositing: heat distortion, bloom, anamorphic glow, god rays, zoom blur, grading, vignette, grain.
  python3 post.py [outdir] [--video]"""
import os, sys, json, glob, subprocess
import numpy as np, cv2, OpenEXR
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))

def noise_field(h, w, seed, cell):
    r = np.random.RandomState(seed); small = r.rand(max(2, h // cell + 3), max(2, w // cell + 3)).astype(np.float32) * 2 - 1
    return cv2.resize(small, ((small.shape[1]) * cell, (small.shape[0]) * cell), interpolation=cv2.INTER_CUBIC)

def distort(img, info, frame_no):
    h, w = img.shape[:2]; k = w / 1280.0
    if not info['distort']: return img
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); dx = np.zeros((h, w), np.float32); dy = np.zeros((h, w), np.float32)
    cell = max(4, int(14 * k)); scroll = int(frame_no * 7 * k) % cell
    nx = noise_field(h + cell * 2, w, 1 + frame_no % 5, cell)[scroll:scroll + h, :w]; ny = noise_field(h + cell * 2, w, 11 + frame_no % 5, cell)[scroll:scroll + h, :w]
    for d in info['distort']:
        if d[0] == 'line':
            _, a, b, rad, amp = d
            ax, ay, bx, by = a[0], a[1], b[0], b[1]; vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy + 1e-3
            u = np.clip(((xx - ax) * vx + (yy - ay) * vy) / L2, 0, 1); dist = np.hypot(xx - ax - u * vx, yy - ay - u * vy)
            m = np.exp(-((dist / max(8, rad * 1.6)) ** 2)) * amp * k; dx += nx * m; dy += ny * m
            continue
        kind, c, rad, amp = d; rad = max(6.0, rad); r = np.hypot(xx - c[0], yy - c[1]) + 1e-3
        if kind == 'ring':
            band = np.exp(-(((r - rad) / (rad * .13 + 8 * k)) ** 2)) * amp * k; dx -= (xx - c[0]) / r * band; dy -= (yy - c[1]) / r * band
        else:
            m = np.exp(-((r / rad) ** 2)) * amp * k; dx += nx * m; dy += ny * m
    return cv2.remap(img, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def bloom(img):
    h, w = img.shape[:2]
    lum = img @ np.array([.0722, .7152, .2126], np.float32)
    knee = np.clip((lum - .85) / .8, 0, 1)[..., None]; bright = np.minimum(img, 5.0) * knee
    out = np.zeros_like(img); level = bright
    weights = (.13, .12, .10, .08, .06, .04)
    for wgt in weights:
        level = cv2.pyrDown(level); out += cv2.resize(cv2.GaussianBlur(level, (0, 0), 1.6), (w, h), interpolation=cv2.INTER_LINEAR) * wgt
    # anamorphic streak from the very brightest areas
    s = cv2.resize(np.maximum(bright - 2.2, 0), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), sigmaX=w / 70, sigmaY=.8)
    out += cv2.resize(s, (w, h)) * np.array([1.0, .55, .35], np.float32) * .22
    return out, bright

def radial(img, center, amount, steps=8):
    h, w = img.shape[:2]; acc = img.copy()
    for i in range(1, steps):
        z = 1 + amount * i / steps
        M = np.float32([[z, 0, center[0] * (1 - z)], [0, z, center[1] * (1 - z)]])
        acc += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / steps

def tonemap(x):
    """keeps mid tones (the character's flat colours) true, rolls highlights off smoothly towards white"""
    a = .72
    y = np.where(x <= a, x, a + (1 - a) * (1 - np.exp(-(x - a) / (1 - a) * .75)))
    over = np.clip((x.max(axis=2, keepdims=True) - 1.6) / 6.0, 0, 1)
    return np.clip(y * (1 - over * .7) + over * .7, 0, 1)

def process(job):
    exr, out, n = job
    if os.path.exists(out): return out
    with OpenEXR.File(exr) as f: img = np.array(f.parts[0].channels['RGB'].pixels[..., ::-1], np.float32)   # BGR linear
    img = np.nan_to_num(img, nan=0.0, posinf=50.0, neginf=0.0)
    info = json.load(open(exr[:-4] + '.json')); h, w = img.shape[:2]
    img = distort(img, info, n)
    glow, bright = bloom(img)
    img = img + glow * 1.0
    sx, sy, sz = info['sun']
    if sz > 0 and -w * .4 < sx < w * 1.4 and -h * .6 < sy < h * 1.3:      # light shafts from the low sun
        small = cv2.resize(np.minimum(np.maximum(bright - .2, 0), 6), (w // 4, h // 4))
        rays = radial(radial(small, (sx / 4, sy / 4), .25, 10), (sx / 4, sy / 4), .12, 8)
        img += cv2.resize(rays, (w, h)) * np.array([.45, .7, 1.0], np.float32) * .18
    if info['zoomblur'] > .002: img = radial(img, info['center'], info['zoomblur'])
    img *= info['exposure'] * 1.08
    img += info['flash'] * np.array([1.0, 1.05, 1.15], np.float32) * .7
    img = tonemap(img)
    # to display (sRGB) then grade
    img = np.where(img <= .0031308, img * 12.92, 1.055 * np.power(np.maximum(img, 1e-6), 1 / 2.4) - .055).astype(np.float32)
    lum = (img @ np.array([.0722, .7152, .2126], np.float32))[..., None]
    img = lum + (img - lum) * 1.09                                             # saturation
    shadow = np.clip(1 - lum * 2.2, 0, 1); high = np.clip(lum * 1.8 - .8, 0, 1)
    img += shadow * np.array([.030, .004, -.012], np.float32) + high * np.array([-.018, .004, .022], np.float32)   # teal shadows, warm highlights
    img = np.clip(img, 0, 1); img = img + (img * img * (3 - 2 * img) - img) * .18     # gentle S curve
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = ((xx / w - .5) ** 2 + (yy / h - .5) ** 2) * 2
    img *= (1 - .30 * np.clip(d, 0, 1) ** 1.3)[..., None]
    ab = info['shake'] * 14 + .7
    if ab > .3:                                                               # chromatic aberration, stronger on impacts
        for ch, z in ((0, 1 - ab / w), (2, 1 + ab / w)):
            M = np.float32([[z, 0, w / 2 * (1 - z)], [0, z, h / 2 * (1 - z)]]); img[..., ch] = cv2.warpAffine(img[..., ch], M, (w, h), borderMode=cv2.BORDER_REFLECT)
    soft = cv2.GaussianBlur(img, (0, 0), 1.0); img = img + (img - soft) * .25          # output sharpening
    rnd = np.random.RandomState(n)
    img += cv2.resize(rnd.randn(h // 1, w // 1).astype(np.float32), (w, h))[..., None] * .008
    img *= info['fade']
    cv2.imwrite(out, (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))
    return out

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    OUT = os.path.join(HERE, args[0] if args else 'out'); os.makedirs(os.path.join(OUT, 'png'), exist_ok=True)
    exrs = sorted(glob.glob(os.path.join(OUT, 'exr', '*.exr')))
    jobs = [(e, os.path.join(OUT, 'png', os.path.basename(e)[:-4] + '.png'), i) for i, e in enumerate(exrs) if os.path.exists(e[:-4] + '.json')]
    with Pool(int(os.environ.get('POSTJOBS', 4))) as p: p.map(process, jobs)
    print('composited', len(jobs))
