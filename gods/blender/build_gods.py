"""
LAND OF THE GODS — every model for the estate (-29,130). Run: python3 gods/blender/build_gods.py [part ...]
parts: terrain veins tower god bags fx (default: all)

  models/terrain.glb        jagged mountain rim + valleys (collider = the visible mesh)
  models/crags.glb          rock spires on the ridges + boulders
  models/vein.glb           a bitcoin gold vein (placed 17× by the scene, faces +z)
  models/vein_glow.glb      its pulsing glow (spun / scaled in TS)
  models/podium.glb         the tower plaza: podium + the offering mosaic + 4 ₿ braziers
  models/floor_00..10.glb   one tower floor per material, unit size (r = 1, h = 1); TS scales + stacks 110 of them
  models/scaffold.glb       the floor being built (unit size)
  models/crown.glb          the beacon on top of the tower (unit size)
  models/god_body.glb       the colossus: torso, arms resting on the mountains, halo
  models/god_head.glb       the head (pivot at the neck) — TS turns it to watch you
  models/god_eyes.glb, god_eyes_red.glb   the eyes (calm gold / hunting red)
  models/god_hand.glb, god_fist.glb       the hand that comes for idlers
  models/bag_00..10.glb     the eleven bags (pivot at the bag centre)
  models/coin.glb           a ₿ coin (fly / float fx)
  models/fx_spark.glb, fx_ring.glb, fx_pillar.glb, fx_beam.glb
"""
import os, sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GODS = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(GODS, '..'))
sys.path.insert(0, os.path.join(REPO, 'blender'))
sys.path.insert(0, HERE)
import bpy  # noqa
import common as C  # noqa
from common import Mats, Builder, export, tri_count, rot, fbm as fbm2d  # noqa
import layout as L  # noqa

C.TEX_DIR = os.path.join(HERE, 'textures')
C.MODELS = os.path.join(GODS, 'models')
os.makedirs(C.TEX_DIR, exist_ok=True)
os.makedirs(C.MODELS, exist_ok=True)
FONT = os.path.join(REPO, 'fonts', 'Cinzel-Bold.ttf')
REPORT = {}
rng = np.random.default_rng(1111)


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return Mats()


def finish(name):
    out = os.path.join(C.MODELS, f'{name}.glb')
    export(out)
    REPORT[name] = {'tris': tri_count(), 'kb': os.path.getsize(out) // 1024}
    print(f'  {name}: {REPORT[name]}')


def tpath(n):
    return os.path.join(C.TEX_DIR, n)


def save(name, arr, mode=None):
    a = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(a, mode or ('RGBA' if a.shape[-1] == 4 else 'RGB'))
    im.save(tpath(name), quality=86)
    return tpath(name)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


# ═════════════════════════ textures ═════════════════════════
def tex_rock(n=1024):
    t = fbm2d(n, 6, 5)
    t2 = fbm2d(n, 4, 8)
    yy = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    strata = 0.5 + 0.5 * np.sin((yy * 22 + t * 6) * math.pi)
    cracks = np.clip(1 - np.abs(t2 - 0.5) * 30, 0, 1)
    base = np.array([0.105, 0.09, 0.095]) * (0.55 + 0.9 * t[..., None]) * (0.7 + 0.45 * strata[..., None])
    rust = np.clip((fbm2d(n, 3, 12) - 0.55) * 4, 0, 1)[..., None]
    col = base * (1 - rust * 0.5) + np.array([0.30, 0.15, 0.07]) * rust * (0.6 + 0.5 * strata[..., None])
    hi = np.clip((strata - 0.85) * 6, 0, 1)[..., None] * 0.08
    col = (col + hi) * (1 - 0.75 * cracks[..., None])
    h = t * 0.6 + strata * 0.2 - cracks * 0.4
    return C.save_img('rock.jpg', col), C.save_normal('rock_n.jpg', h, 9.0)


def tex_sandstone(n=1024):
    """Zhangjiajie quartz sandstone: pale grey-cream with dark vertical rain streaks and horizontal bedding"""
    t = fbm2d(n, 6, 141)
    yy = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    xx = np.ones((n, 1)) * np.linspace(0, 1, n)[None, :]
    bed = 0.5 + 0.5 * np.sin((yy * 18 + t * 2.5) * math.pi)
    streak_n = fbm2d(n, 3, 147)
    streak = np.clip((np.sin(xx * 90 + streak_n * 14) - 0.55) * 2.2, 0, 1) * np.clip(fbm2d(n, 4, 149) * 1.6 - 0.4, 0, 1)
    base = np.array([0.62, 0.58, 0.52]) * (0.72 + 0.5 * t[..., None]) * (0.86 + 0.18 * bed[..., None])
    col = base * (1 - 0.55 * streak[..., None]) + np.array([0.10, 0.09, 0.07]) * streak[..., None] * 0.4
    moss = np.clip((fbm2d(n, 4, 151) - 0.62) * 5, 0, 1)[..., None] * 0.6
    col = col * (1 - moss) + np.array([0.20, 0.33, 0.12]) * moss
    h = t * 0.5 + bed * 0.25 - streak * 0.35
    return C.save_img('sandstone.jpg', col), C.save_normal('sandstone_n.jpg', h, 6.0)


def tex_grass(n=1024):
    t = fbm2d(n, 6, 161)
    g = fbm2d(n, 3, 163)
    col = np.array([0.16, 0.30, 0.10]) * (0.7 + 0.6 * t[..., None])
    col = col * (1 - 0.25 * g[..., None]) + np.array([0.30, 0.42, 0.14]) * (g[..., None] * 0.25)
    blades = (rng.random((n, n)) > 0.7) * 0.06
    col = col + blades[..., None] * np.array([0.3, 0.5, 0.15])
    return C.save_img('grass.jpg', col), C.save_normal('grass_n.jpg', t * 0.6 + g * 0.2, 3.0)


def tex_moss(n=512):
    t = fbm2d(n, 5, 171)
    col = np.array([0.12, 0.26, 0.08]) * (0.6 + 0.8 * t[..., None])
    return C.save_img('moss.jpg', col)


def tex_fog(n=512):
    t = fbm2d(n, 5, 181)
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1)
    edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    a = np.clip((t - 0.32) * 1.6, 0, 1) * np.clip(edge * 6, 0, 1) * 0.55
    rgba = np.dstack([np.full((n, n), 0.93), np.full((n, n), 0.95), np.full((n, n), 0.97), a])
    return save('fog.png', rgba)


def tex_ground(n=1024):
    t = fbm2d(n, 6, 31)
    g = rng.random((n, n))
    pebbles = (g > 0.985).astype(float)
    pebbles = np.asarray(Image.fromarray((pebbles * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)), float) / 255
    col = np.array([0.22, 0.18, 0.15]) * (0.7 + 0.6 * t[..., None])
    col = col * (1 - 0.25 * pebbles[..., None]) + np.array([0.5, 0.45, 0.4]) * pebbles[..., None] * 0.25
    gold = (fbm2d(n, 4, 44) > 0.7) * (g > 0.996)
    col = col + np.array([1.0, 0.7, 0.2]) * gold[..., None] * 0.6
    return C.save_img('ground.jpg', col), C.save_normal('ground_n.jpg', t * 0.7 + pebbles * 0.3, 4.0)


def btc_glyph(size, col='#FFF3C4', stroke=None):
    """₿ drawn with Cinzel 'B' + two strokes"""
    im = Image.new('L', (size, size), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, int(size * 0.72))
    bb = d.textbbox((0, 0), 'B', font=f)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x0, y0 = (size - w) / 2 - bb[0], (size - h) / 2 - bb[1]
    d.text((x0, y0), 'B', font=f, fill=255)
    lw = max(2, size // 22)
    for dx in (-0.08, 0.08):
        cx = size / 2 + dx * size - size * 0.03
        d.rectangle([cx - lw / 2, size * 0.1, cx + lw / 2, size * 0.24], fill=255)
        d.rectangle([cx - lw / 2, size * 0.76, cx + lw / 2, size * 0.9], fill=255)
    return im


def tex_coin(n=512):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r = np.hypot(xx, yy)
    g = np.asarray(btc_glyph(n), float) / 255
    g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((int(n * 0.8), int(n * 0.8))), float) / 255
    G = np.zeros((n, n))
    o = (n - g.shape[0]) // 2
    G[o:o + g.shape[0], o:o + g.shape[1]] = g
    rim = np.clip(1 - np.abs(r - 0.86) / 0.06, 0, 1)
    shade = 0.75 + 0.25 * (-xx * 0.6 - yy * 0.8)
    col = np.array([1.0, 0.66, 0.12]) * shade[..., None]
    col = col * (1 - 0.35 * G[..., None]) + np.array([1.0, 0.93, 0.6]) * G[..., None] * 0.9
    col = col * (1 - 0.3 * rim[..., None]) + np.array([1, 0.85, 0.45]) * rim[..., None] * 0.6
    a = (r < 0.98).astype(float)
    return save('coin.png', np.concatenate([col, a[..., None]], -1))


def tex_glow(name, col, n=256, power=2.0, ring=False):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r = np.hypot(xx, yy)
    if ring:
        a = np.clip(1 - np.abs(r - 0.8) / 0.18, 0, 1) ** 1.5 + np.clip(1 - r, 0, 1) ** 4 * 0.25
    else:
        a = np.clip(1 - r, 0, 1) ** power
    c = hexc(col)[None, None, :] * np.ones((n, n, 1))
    c = c * (1 - a[..., None] ** 3 * 0.6) + a[..., None] ** 3 * 0.6
    return save(name, np.concatenate([c, a[..., None]], -1))


def tex_band(name, col, n=256):
    """vertical light band: bright in the middle (u), fading upward (v)"""
    v = np.linspace(1, 0, n)[:, None]
    u = np.linspace(-1, 1, n)[None, :]
    a = np.clip(1 - np.abs(u), 0, 1) ** 1.6 * v ** 0.8
    c = hexc(col)[None, None, :] * np.ones((n, n, 1))
    c = c * (1 - a[..., None] ** 2 * 0.5) + a[..., None] ** 2 * 0.5
    return save(name, np.concatenate([c, a[..., None]], -1))


# the eleven towers: (name, wall colour, mortar colour, window glow colour, emissive strength, metal, rough)
TIERS = [
    ('crumbling', '#8E7A63', '#4A3E33', '#FFB45A', 0.0, 0.0, 0.95),
    ('clay', '#A5583A', '#5C2E1E', '#FFB060', 0.4, 0.0, 0.9),
    ('bronze', '#8C5A2B', '#3D6B58', '#FFC870', 0.6, 0.85, 0.45),
    ('silver', '#BFC6CF', '#6E7782', '#9FD0FF', 0.6, 0.9, 0.3),
    ('gold', '#E8B43A', '#8A5E14', '#FFC860', 0.7, 1.0, 0.25),
    ('diamond', '#B9F1FF', '#5FB7D9', '#E8FFFF', 1.6, 0.2, 0.05),
    ('magma', '#2A1A16', '#FF4A10', '#FF7A20', 3.0, 0.0, 0.8),
    ('titanium', '#7C8794', '#3A4350', '#6FD8FF', 1.8, 0.95, 0.35),
    ('quantum', '#E9F0F6', '#55F0FF', '#7CF9FF', 2.6, 0.3, 0.2),
    ('darkenergy', '#140A24', '#A04BFF', '#C78CFF', 3.0, 0.4, 0.3),
    ('god', '#FFF8EC', '#E8B23A', '#FFFFFF', 3.2, 0.3, 0.2),
]


def tex_tier(i, n=512):
    """one arcade tile (2 arches) of a storey. v = 0 bottom … 1 top of the storey (the texture's top row is v = 1)."""
    name, wall, mortar, glow, *_ = TIERS[i]
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n
    v = 1 - yy
    t = fbm2d(n, 5, 100 + i)
    rows = 22
    ry = v * rows
    row = ry.astype(int)
    bx = (xx * 5 + 0.5 * (row % 2)) % 1
    jy = np.clip(np.minimum(ry % 1, 1 - ry % 1) / 0.09, 0, 1)
    jx = np.clip(np.minimum(bx, 1 - bx) / 0.035, 0, 1)
    brick = jy * jx
    tint = (fbm2d(n, 2, 120 + i) * 0.3 + 0.85)[..., None]
    col = hexc(wall)[None, None, :] * (0.72 + 0.45 * t[..., None]) * tint
    col = col * brick[..., None] + hexc(mortar)[None, None, :] * 0.7 * (1 - brick[..., None])
    ax = (xx * 2) % 1
    cx = (ax - 0.5) / 0.3
    top = 0.6
    win = ((np.abs(cx) < 1) & (v > 0.1) & (v < top)) | ((cx ** 2 + ((v - top) / 0.24) ** 2 < 1) & (v >= top))
    fr = ((np.abs(cx) < 1.22) & (v > 0.07) & (v < top)) | ((cx ** 2 / 1.22 ** 2 + ((v - top) / 0.3) ** 2 < 1) & (v >= top))
    frame = fr & ~win
    trim = hexc(mortar) * 0.55 + hexc(wall) * 0.45
    col = np.where(frame[..., None], trim[None, None, :] * (0.85 + 0.3 * t[..., None]), col)
    # bands: plinth at the bottom, frieze near the top
    band = ((v < 0.06) | ((v > 0.88) & (v < 0.94)))
    col = np.where(band[..., None], trim[None, None, :] * 0.9, col)
    glowing = TIERS[i][4] > 0
    depth = np.clip(1 - np.abs(cx), 0, 1) ** 0.5
    inner = (np.array([0.03, 0.025, 0.03]) + hexc(glow) * 0.08 * depth[..., None]) if not glowing else hexc(glow) * (0.35 + 0.65 * depth[..., None]) * (0.6 + 0.4 * (1 - v[..., None]))
    col = np.where(win[..., None], inner, col)
    emis = np.zeros_like(col)
    if glowing:
        emis = np.where(win[..., None], hexc(glow)[None, None, :] * (0.4 + 0.6 * depth[..., None]), 0)
    if name in ('magma', 'darkenergy', 'quantum'):
        vein = np.clip(1 - np.abs(fbm2d(n, 4, 140 + i) - 0.5) * 22, 0, 1) * (1 - win)
        col = col * (1 - vein[..., None]) + hexc(mortar)[None, None, :] * vein[..., None]
        emis = np.maximum(emis, hexc(mortar)[None, None, :] * vein[..., None])
    if name in ('titanium', 'quantum', 'god', 'gold'):
        line = (np.abs(v - 0.91) < 0.012) | (np.abs(v - 0.03) < 0.01)
        emis = np.maximum(emis, hexc(glow)[None, None, :] * line[..., None] * (0.6 if name == 'gold' else 1))
        col = np.where(line[..., None], hexc(glow), col)
    if name == 'crumbling':
        cr = np.clip(1 - np.abs(fbm2d(n, 5, 150) - 0.5) * 26, 0, 1)
        holes = (fbm2d(n, 4, 160) > 0.66) & ~win
        col = col * (1 - 0.75 * cr[..., None])
        col = np.where(holes[..., None], col * 0.3, col)
        moss = (fbm2d(n, 4, 170) > 0.62) & ~win
        col = np.where(moss[..., None], col * 0.6 + np.array([0.08, 0.12, 0.05]) * 0.4, col)
    if name == 'diamond':
        facet = (np.sin(xx * 60 + v * 40) * np.sin(xx * 47 - v * 53) > 0.3)
        col = col * (0.85 + 0.25 * facet[..., None])
    h = brick * 0.6 + t * 0.2 + frame * 0.3 - win * 0.6
    return C.save_img(f'tier_{i:02d}.jpg', col), C.save_img(f'tier_{i:02d}_e.jpg', emis), C.save_normal(f'tier_{i:02d}_n.jpg', h, 7.0)


def tex_cloth(name, base, seed, n=512, weave=48, patch=False, stars=False):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n
    t = fbm2d(n, 5, seed)
    w = (np.sin(xx * weave * math.pi * 2) * np.sin(yy * weave * math.pi * 2) > 0) * 0.15
    col = hexc(base)[None, None, :] * (0.75 + 0.4 * t[..., None] + w[..., None])
    if patch:
        m = (np.abs(xx - 0.3) < 0.12) & (np.abs(yy - 0.6) < 0.1)
        col = np.where(m[..., None], hexc('#6B5034') * (0.8 + 0.3 * t[..., None]), col)
        st = (np.abs(np.abs(xx - 0.3) - 0.12) < 0.006) & (np.abs(yy - 0.6) < 0.1) & ((yy * 80).astype(int) % 2 == 0)
        col = np.where(st[..., None], 0.85, col)
    if stars:
        s = rng.random((n, n)) > 0.996
        s = np.asarray(Image.fromarray((s * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255
        col = col + s[..., None] * 1.6
    return C.save_img(name, col)


# ═════════════════════════ mesh helpers ═════════════════════════
def ering(B, cx, y0, cz, r_in, r_out, h, m, seg=32, kz=0.62):
    """elliptical ring (z squashed by kz) — keeps the colossus's collars and belts inside its parcels"""
    vs = []
    for i in range(seg):
        c, s_ = math.cos(2 * math.pi * i / seg), math.sin(2 * math.pi * i / seg) * kz
        vs += [(cx + c * r_in, y0, cz + s_ * r_in), (cx + c * r_out, y0, cz + s_ * r_out),
               (cx + c * r_out, y0 + h, cz + s_ * r_out), (cx + c * r_in, y0 + h, cz + s_ * r_in)]
    fs = []
    for i in range(seg):
        a, b = 4 * i, 4 * ((i + 1) % seg)
        for k in range(4):
            k2 = (k + 1) % 4
            fs.append([a + k, b + k, b + k2, a + k2])
    B.faces(B.a(m), vs, fs)


def blob(B, cx, cy, cz, rx, ry, rz, m, seed=0, rough=0.25, lon=12, lat=8, flat_bottom=None):
    """noisy ellipsoid (rocks, bags, heads)"""
    vs = []
    r2 = np.random.default_rng(seed)
    ph0 = r2.random() * 10
    for j in range(lat + 1):
        th = math.pi * j / lat
        for i in range(lon):
            ph = 2 * math.pi * i / lon
            k = 1 + rough * (L.fbm(math.cos(ph) * 1.7 + ph0, th * 1.7, seed) - 0.5) * 2
            y = cy + ry * math.cos(th) * k
            if flat_bottom is not None:
                y = max(y, flat_bottom)
            vs.append((cx + rx * math.sin(th) * math.cos(ph) * k, y, cz + rz * math.sin(th) * math.sin(ph) * k))
    fs = []
    for j in range(lat):
        for i in range(lon):
            a = j * lon + i
            b = j * lon + (i + 1) % lon
            fs.append([a, b, b + lon, a + lon])
    B.faces(B.a(m), vs, fs, smooth=True)


def spire(B, cx, cy, cz, r, h, m, seed, seg=7, lean=(0, 0)):
    r2 = np.random.default_rng(seed)
    rings = 5
    vs = []
    for k in range(rings + 1):
        t = k / rings
        rr = r * (1 - t) ** 1.15 * (0.85 + 0.3 * r2.random()) + 0.05
        for i in range(seg):
            a = 2 * math.pi * i / seg + r2.random() * 0.3
            rj = rr * (0.7 + 0.5 * r2.random())
            vs.append((cx + math.cos(a) * rj + lean[0] * t * h, cy + t * h + (r2.random() - 0.5) * 0.4 * h / rings, cz + math.sin(a) * rj + lean[1] * t * h))
    fs = []
    for k in range(rings):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            fs.append([a, b, b + seg, a + seg])
    top = len(vs)
    vs.append((cx + lean[0] * h, cy + h * 1.04, cz + lean[1] * h))
    for i in range(seg):
        fs.append([rings * seg + i, rings * seg + (i + 1) % seg, top])
    B.faces(B.a(m), vs, fs, smooth=False)


def disc(B, cx, cy, cz, r, m, seg=24, up=True, uv=True):
    vs = [(cx, cy, cz)] + [(cx + math.cos(2 * math.pi * i / seg) * r, cy, cz + math.sin(2 * math.pi * i / seg) * r) for i in range(seg)]
    fs, uvs = [], []
    for i in range(seg):
        f = [0, 1 + i, 1 + (i + 1) % seg] if not up else [0, 1 + (i + 1) % seg, 1 + i]
        fs.append(f)
        uvs.append([(0.5 + 0.5 * (math.cos(2 * math.pi * k / seg) if k >= 0 else 0), 0.5 + 0.5 * (math.sin(2 * math.pi * k / seg) if k >= 0 else 0)) for k in [(-1 if q == 0 else (q - 1)) for q in f]])
    if uv:
        uvs = [[(0.5, 0.5) if q == 0 else (0.5 + 0.5 * math.cos(2 * math.pi * (q - 1) / seg), 0.5 - 0.5 * math.sin(2 * math.pi * (q - 1) / seg)) for q in f] for f in fs]
        B.faces(B.a(m), vs, fs, uvs=uvs)
    else:
        B.faces(B.a(m), vs, fs)


def coin_mesh(B, cx, cy, cz, r, th, m_face, m_edge, yaw=0.0, pitch=0.0, seg=20):
    """a ₿ coin: two textured faces + an edge band. Faces ±z before rotation."""
    def P(x, y, z):
        x, y, z = rot(x, y, z, yaw, pitch, 0)
        return (cx + x, cy + y, cz + z)
    for s in (1, -1):
        vs = [P(0, 0, s * th / 2)] + [P(math.cos(2 * math.pi * i / seg) * r, math.sin(2 * math.pi * i / seg) * r, s * th / 2) for i in range(seg)]
        fs, uvs = [], []
        for i in range(seg):
            f = [0, 1 + i, 1 + (i + 1) % seg] if s < 0 else [0, 1 + (i + 1) % seg, 1 + i]
            fs.append(f)
            uvs.append([(0.5, 0.5) if q == 0 else (0.5 + 0.5 * math.cos(2 * math.pi * (q - 1) / seg) * (-s), 0.5 + 0.5 * math.sin(2 * math.pi * (q - 1) / seg)) for q in f])
        B.faces(B.a(m_face), vs, fs, uvs=uvs)
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        vs += [P(math.cos(a) * r, math.sin(a) * r, -th / 2), P(math.cos(a) * r, math.sin(a) * r, th / 2)]
    fs = [[2 * i, 2 * ((i + 1) % seg), 2 * ((i + 1) % seg) + 1, 2 * i + 1] for i in range(seg)]
    B.faces(B.a(m_edge), vs, fs)


def capsule(B, p0, p1, r0, r1, m, seg=8, rings=3):
    """tapered tube with rounded ends between p0 and p1 (fingers, arms)"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    ax = p1 - p0
    ln = np.linalg.norm(ax)
    ax /= ln
    up = np.array([0, 1, 0]) if abs(ax[1]) < 0.9 else np.array([1, 0, 0])
    u = np.cross(ax, up)
    u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    vs, fs = [], []
    prof = []
    for k in range(rings + 1):  # start cap
        a = (math.pi / 2) * (1 - k / rings)
        prof.append((-math.sin(a) * r0, math.cos(a) * r0))
    for k in range(rings + 1):  # end cap
        a = (math.pi / 2) * k / rings
        prof.append((ln + math.sin(a) * r1, math.cos(a) * r1))
    for (t, r) in prof:
        c = p0 + ax * t
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append(tuple(c + (u * math.cos(a) + v * math.sin(a)) * max(r, 0.001)))
    for k in range(len(prof) - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            fs.append([a, b, b + seg, a + seg])
    B.faces(B.a(m), vs, fs, smooth=True)


# ═════════════════════════ normals ═════════════════════════
def fix_normals(objs, mode):
    """make every face of an open mesh point the right way (an inconsistent winding renders as black checkerboards):
    mode 'up' → faces point up (terrain); 'out' → faces point away from their own piece's centre (spires, boulders)"""
    import bmesh
    from mathutils import Vector
    for ob in objs:
        if ob.type != 'MESH' or 'collider' in ob.name:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        if mode == 'up':
            flip = [f for f in bm.faces if f.normal.z < 0]
        else:
            flip = []
            seen = set()
            for f0 in bm.faces:
                if f0.index in seen:
                    continue
                part, stack = [], [f0]
                seen.add(f0.index)
                while stack:
                    f = stack.pop()
                    part.append(f)
                    for e in f.edges:
                        for g in e.link_faces:
                            if g.index not in seen:
                                seen.add(g.index)
                                stack.append(g)
                vs = {v for f in part for v in f.verts}
                c = sum((v.co for v in vs), Vector()) / len(vs)
                for f in part:
                    d = f.calc_center_median() - c
                    d.z *= 0.35  # tall spires: judge mostly sideways
                    if f.normal.dot(d) < 0:
                        flip.append(f)
        if flip:
            bmesh.ops.reverse_faces(bm, faces=flip)
        bm.normal_update()
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()


# ═════════════════════════ TERRAIN ═════════════════════════
def build_terrain():
    print('terrain')
    M = scene()
    tex_rock()
    rock = tex_sandstone()
    grd = tex_grass()
    tex_moss()
    tex_fog()
    M.add('rock', '#ffffff', rough=0.92, tex=rock, tile=9.0)
    M.add('ground', '#ffffff', rough=0.95, tex=grd, tile=6.0)
    B = Builder(M)
    S = 1.0
    H = {}

    def hv(x, z):
        k = (round(x / S), round(z / S))
        if k not in H:
            H[k] = L.height(x, z)
        return H[k]
    EPS = 0.0004
    for (cx, cz) in sorted(L.CELLS):
        for j in range(int(16 / S)):
            for i in range(int(16 / S)):
                x0, z0 = cx * 16 + i * S, cz * 16 + j * S
                q = [(x0, z0), (x0 + S, z0), (x0 + S, z0 + S), (x0, z0 + S)]
                ys = [hv(x, z) for x, z in q]
                cl = lambda v, lo: min(max(v, lo + EPS), lo + 16 - EPS)
                vs = [(cl(x, cx * 16), y, cl(z, cz * 16)) for (x, z), y in zip(q, ys)]
                dy = max(ys) - min(ys)
                m = 'rock' if dy > 0.75 * S else 'ground'
                B.faces(B.a(m), vs, [[0, 3, 2, 1]], smooth=True)
        fix_normals(B.emit(f'terrain_{cx}_{cz}'), 'up')
    finish('terrain')

    print('crags')
    M = scene()
    M.add('rock', '#ffffff', rough=0.92, tex=rock, tile=6.0)
    M.add('rockd', '#b8b0a0', rough=0.95, tex=rock, tile=4.0)
    BS = {}

    def BP(cx, cz):
        if (cx, cz) not in BS:
            BS[(cx, cz)] = Builder(M)
        return BS[(cx, cz)]
    n = 0
    tries = 0
    placed = []
    while n < 46 and tries < 6000:
        tries += 1
        x = rng.uniform(L.X0, L.X1)
        z = rng.uniform(L.Z0, L.Z1)
        if not L.owned(x, z):
            continue
        d = L.dist_out(x, z)
        if d > 3.0:
            continue
        r = rng.uniform(1.6, 3.4)
        if L.dist_out(x, z) < r * 0.1 or any(math.hypot(x - a, z - b) < 4.5 for a, b in placed):
            continue
        h = rng.uniform(5, 16) * (1.6 if z > 60 else 1.0)
        y0 = L.height(x, z) - 1.5
        if y0 + h > L.MAX_H - 3:
            continue
        # keep the whole spire inside ONE parcel (bounds are checked per mesh)
        cx, cz = math.floor(x / 16), math.floor(z / 16)
        room = min(x - cx * 16, cx * 16 + 16 - x, z - cz * 16, cz * 16 + 16 - z) - 0.1
        r = min(r, room / 1.45)
        if r < 0.9:
            continue
        spire(BP(cx, cz), x, y0, z, r, h, 'rock' if n % 3 else 'rockd', seed=int(tries))
        placed.append((x, z))
        n += 1
    # boulders on the valley floor
    k = 0
    tries = 0
    while k < 28 and tries < 5000:
        tries += 1
        x = rng.uniform(L.X0, L.X1)
        z = rng.uniform(L.Z0, L.Z1)
        if not L.owned(x, z):
            continue
        d = L.dist_out(x, z)
        if d < L.CW - 0.5 or d > L.CW + 4:
            continue
        if math.hypot(x - L.TOWER[0], z - L.TOWER[1]) < L.OFFER_R + 3 or math.hypot(x - L.SPAWN[0], z - L.SPAWN[1]) < 8:
            continue
        if any(math.hypot(x - v['x'], z - v['z']) < 4 for v in L.VEINS):
            continue
        r = rng.uniform(0.7, 1.6)
        cx, cz = math.floor(x / 16), math.floor(z / 16)
        if min(x - cx * 16, cx * 16 + 16 - x, z - cz * 16, cz * 16 + 16 - z) < r * 1.7:
            continue
        blob(BP(cx, cz), x, L.ground(x, z) + r * 0.35, z, r * 1.2, r * 0.8, r, 'rock', seed=tries, rough=0.35, lon=9, lat=6)
        k += 1
    for (cx, cz), b in BS.items():
        fix_normals(b.emit(f'crags_{cx}_{cz}'), 'out')
    finish('crags')


# ═════════════════════════ VEINS ═════════════════════════
def build_veins():
    print('veins')
    tex_coin()
    rock = tpath('rock.jpg'), tpath('rock_n.jpg')
    M = scene()
    M.add('vrock', '#ffffff', rough=0.85, tex=rock, tile=2.5)
    M.add('quartz', '#FFC23A', metal=0.6, rough=0.25, emit='#FF9A10', strength=2.2)
    M.add('coinf', '#ffffff', metal=0.7, rough=0.3, tex=tpath('coin.png'), emit_tex=True, strength=1.4, tile=None, clip=True)
    M.add('coine', '#E6A21E', metal=1.0, rough=0.3, emit='#FF9A10', strength=0.6)
    M.add('ore', '#3A2A1E', rough=0.6, emit='#FF8A10', strength=0.5)
    B = Builder(M)
    # the lump: faces +z (into the valley). Origin = foot centre.
    blob(B, 0, 1.0, -0.2, 1.7, 1.45, 1.2, 'vrock', seed=3, rough=0.3, lon=14, lat=9, flat_bottom=-0.3)
    blob(B, -1.0, 0.5, 0.25, 0.8, 0.7, 0.7, 'vrock', seed=5, rough=0.35, lon=9, lat=6, flat_bottom=-0.3)
    blob(B, 1.1, 0.4, 0.3, 0.7, 0.55, 0.6, 'ore', seed=6, rough=0.4, lon=9, lat=6, flat_bottom=-0.3)
    # gold quartz crystals bursting out
    for (x, y, z, s, yaw, pitch) in [(-0.4, 1.8, 0.75, 0.55, 20, 30), (0.5, 1.4, 0.95, 0.45, -30, 40), (0.0, 2.3, 0.4, 0.4, 0, 15),
                                     (-1.1, 1.0, 0.85, 0.35, 50, 45), (1.0, 0.9, 0.9, 0.38, -40, 55), (0.2, 0.6, 1.15, 0.3, 10, 70)]:
        vs = []
        for (px, py, pz) in [(0, s * 2.2, 0), (0, -s * 0.4, 0), (s * 0.45, s * 0.5, 0), (0, s * 0.5, s * 0.45), (-s * 0.45, s * 0.5, 0), (0, s * 0.5, -s * 0.45)]:
            px, py, pz = rot(px, py, pz, yaw, pitch, 0)
            vs.append((x + px, y + py, z + pz))
        B.faces(B.a('quartz'), vs, [[0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 2], [1, 3, 2], [1, 4, 3], [1, 5, 4], [1, 2, 5]])
    # embedded ₿ coins
    for (x, y, z, r, yaw, pitch) in [(-0.75, 1.35, 1.0, 0.32, 15, -10), (0.35, 1.95, 0.95, 0.28, -10, -25), (0.85, 1.25, 1.05, 0.25, -25, 5),
                                     (-0.2, 0.75, 1.25, 0.3, 5, 10), (-1.35, 0.55, 0.95, 0.22, 35, 0)]:
        coin_mesh(B, x, y, z, r, 0.06, 'coinf', 'coine', yaw=yaw, pitch=pitch)
    B.emit('vein')
    finish('vein')

    M = scene()
    tex_glow('glow_gold.png', '#FFB020', power=2.2)
    M.add('g', '#ffffff', tex=tpath('glow_gold.png'), emit_tex=True, strength=3.0, tile=None)
    B = Builder(M)
    import fxlib  # noqa
    fxlib.cross3(B, 3.4, 'g')
    B.emit('veing')
    finish('vein_glow')

    M = scene()
    M.add('coinf', '#ffffff', metal=0.7, rough=0.3, tex=tpath('coin.png'), emit_tex=True, strength=1.6, tile=None, clip=True)
    M.add('coine', '#E6A21E', metal=1.0, rough=0.3, emit='#FF9A10', strength=0.8)
    B = Builder(M)
    coin_mesh(B, 0, 0, 0, 0.2, 0.04, 'coinf', 'coine')
    B.emit('coin')
    finish('coin')


# ═════════════════════════ TOWER ═════════════════════════
SLICES = 10  # floors per storey


def tube(B, r0, r1, y0, h, m, seg):
    """open tube band with outward-facing quads (bottom radius r0, top radius r1)"""
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        B.quad((c0 * r0, y0, s0 * r0), (c1 * r0, y0, s1 * r0), (c1 * r1, y0 + h, s1 * r1), (c0 * r1, y0 + h, s0 * r1), m, uv=((0, 0), (1, 0), (1, 1), (0, 1)))


def slice_module(B, k, wall, band, cap, seg=32, arches=16):
    """slice k of a storey: unit radius, height 1 (the scene scales it to the storey radius × floor height).
    The wall's v runs k/10 … (k+1)/10 of the arcade texture, so ten slices make one storey of arches."""
    v0, v1 = k / SLICES, (k + 1) / SLICES
    tiles = arches // 2
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        u0, u1 = tiles * i / seg, tiles * (i + 1) / seg
        p0, p1 = (math.cos(a0), math.sin(a0)), (math.cos(a1), math.sin(a1))
        B.quad((p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p1[0], 1, p1[1]), (p0[0], 1, p0[1]), wall, uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    # pilasters between the arches
    for j in range(arches):
        a = 2 * math.pi * (j + 0.5) / arches + 2 * math.pi / arches * 0.5
        a = 2 * math.pi * j / arches
        c, s_ = math.cos(a), math.sin(a)
        B.box(c * 1.012, 0.5, s_ * 1.012, 0.035, 1.0, 0.055, band, yaw=-math.degrees(a) + 90)
    if k == 0:  # plinth
        tube(B, 1.03, 1.03, 0, 0.45, band, seg)
    if k == SLICES - 1:  # cornice + the terrace ledge on top
        tube(B, 1.03, 1.075, 0.45, 0.25, band, seg)
        tube(B, 1.075, 1.075, 0.7, 0.3, band, seg)
        vs = [(0, 1.0, 0)] + [(math.cos(2 * math.pi * i / seg) * 1.075, 1.0, math.sin(2 * math.pi * i / seg) * 1.075) for i in range(seg)]
        B.faces(B.a(cap), vs, [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)])
        # little merlons on the terrace rim
        for j in range(arches * 2):
            a = 2 * math.pi * j / (arches * 2)
            B.box(math.cos(a) * 1.06, 1.09, math.sin(a) * 1.06, 0.03, 0.18, 0.03, band)


def tower_mats(i):
    name, wall, mortar, glow, es, metal, rough = TIERS[i]
    col, emi, nrm = tex_tier(i)
    M = scene()
    m = bpy.data.materials.new(f'wall_{i:02d}')
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(col)
    nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
    if es > 0:
        te = nt.nodes.new('ShaderNodeTexImage')
        te.image = bpy.data.images.load(emi)
        nt.links.new(te.outputs['Color'], bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value = es
    ni = bpy.data.images.load(nrm)
    ni.colorspace_settings.name = 'Non-Color'
    nn = nt.nodes.new('ShaderNodeTexImage')
    nn.image = ni
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(nn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    m.use_backface_culling = False
    M.m['wall'] = m
    M.tile['wall'] = None
    trim = '#FFD45A' if name in ('gold', 'god') else ('#E8FFFF' if name == 'diamond' else mortar)
    M.add(f'band_{i:02d}', trim, metal=min(1, metal + 0.2), rough=max(0.15, rough - 0.2), emit=trim if es >= 1.5 else None, strength=es * 0.35)
    M.add(f'cap_{i:02d}', wall, metal=metal, rough=rough)
    return M


def export_sep(path):
    kw = dict(filepath=path, export_format='GLTF_SEPARATE', export_texture_dir='tex', export_yup=True, export_apply=True,
              export_image_format='AUTO', export_jpeg_quality=85, export_cameras=False, export_animations=False)
    bpy.ops.export_scene.gltf(**kw)


def build_tower():
    print('tower')
    tdir = os.path.join(C.MODELS, 'tower')
    os.makedirs(tdir, exist_ok=True)
    for i in range(len(TIERS)):
        for k in range(SLICES):
            M = tower_mats(i)
            B = Builder(M)
            slice_module(B, k, 'wall', f'band_{i:02d}', f'cap_{i:02d}')
            B.emit('s')
            export_sep(os.path.join(tdir, f't{i:02d}_{k}.gltf'))
        REPORT[f'tower_t{i:02d}'] = {'tris': tri_count(), 'kb': 0}
    print('  slices', len(os.listdir(tdir)), 'files; tris/slice', tri_count())

    # podium + offering mosaic + braziers
    M = scene()
    stone = C.tex_stone('podium.jpg', base=(0.55, 0.48, 0.40), seed=77, rows=6)
    M.add('stone', '#ffffff', rough=0.8, tex=stone, tile=3.0)
    M.add('gold', '#E8B43A', metal=1.0, rough=0.25, emit='#FF9A10', strength=0.35)
    M.add('mosaic', '#3A2A20', rough=0.7)
    M.add('flame', '#ffffff', tex=tex_glow('flame.png', '#FF8A20', power=1.6), emit_tex=True, strength=3, tile=None)
    M.add('coinf', '#ffffff', metal=0.7, rough=0.3, tex=tpath('coin.png'), emit_tex=True, strength=1.4, tile=None, clip=True)
    M.add('coine', '#E6A21E', metal=1.0, rough=0.3, emit='#FF9A10', strength=0.6)
    B = Builder(M)
    tx, tz = L.TOWER
    R0 = L.TOWER_R0
    B.cyl(tx, 0, tz, R0 + 0.9, L.PODIUM_H, 'stone', seg=32)
    B.cyl(tx, L.PODIUM_H - 0.12, tz, R0 + 1.1, 0.14, 'gold', seg=32)
    # mosaic ring (where you stand to offer) with gold spokes
    B.ring(tx, 0.0, tz, R0 + 0.9, L.OFFER_R, 0.05, 'mosaic', seg=40)
    B.ring(tx, 0.02, tz, L.OFFER_R - 0.25, L.OFFER_R, 0.06, 'gold', seg=40)
    for k in range(16):
        a = 2 * math.pi * k / 16
        c, s = math.cos(a), math.sin(a)
        r0, r1 = R0 + 1.0, L.OFFER_R - 0.3
        w = 0.12
        B.quad((tx + c * r0 - s * w, 0.06, tz + s * r0 + c * w), (tx + c * r1 - s * w, 0.06, tz + s * r1 + c * w),
               (tx + c * r1 + s * w, 0.06, tz + s * r1 - c * w), (tx + c * r0 + s * w, 0.06, tz + s * r0 - c * w), 'gold')
    # 4 ₿ braziers at the cardinal points
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bx, bz = tx + math.cos(a) * (R0 + 2.2), tz + math.sin(a) * (R0 + 2.2)
        B.cyl(bx, 0, bz, 0.42, 1.1, 'stone', seg=10, r_top=0.3)
        B.cyl(bx, 1.1, bz, 0.35, 0.3, 'gold', seg=12, r_top=0.6)
        B.billboard_cross(bx, 1.3, bz, 1.0, 1.4, 'flame', n=3)
        coin_mesh(B, bx, 2.7, bz, 0.35, 0.06, 'coinf', 'coine', yaw=math.degrees(-a) + 90)
    # the way in: a ramp from the valley floor up onto the podium, ending where the spiral begins (north side)
    H = L.PODIUM_H
    r0, r1 = L.TOWER_R0 + 0.02, L.TOWER_R0 + 2.6
    N = 10
    P = lambda r, t, y: (tx + r * math.sin(t), y, tz + r * math.cos(t))
    for i in range(N):
        t0, t1 = math.radians(-50 + 50 * i / N), math.radians(-50 + 50 * (i + 1) / N)
        y0, y1 = 0.02 + H * i / N, 0.02 + H * (i + 1) / N
        B.quad(P(r0, t0, y0), P(r0, t1, y1), P(r1, t1, y1), P(r1, t0, y0), 'stone', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
        B.quad(P(r1, t0, y0), P(r1, t1, y1), P(r1, t1, 0), P(r1, t0, 0), 'gold', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
    B.emit('podium')
    finish('podium')

    # scaffold (unit: r = 1, h = 1)
    M = scene()
    M.add('wood', '#7A5634', rough=0.9)
    M.add('rope', '#C9A46A', rough=0.9)
    B = Builder(M)
    for k in range(12):
        a = 2 * math.pi * k / 12
        x, z = math.cos(a) * 1.08, math.sin(a) * 1.08
        B.box(x, 0.5, z, 0.025, 1.0, 0.025, 'wood')
    for y in (0.3, 0.75):
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            x0, z0, x1, z1 = math.cos(a0) * 1.08, math.sin(a0) * 1.08, math.cos(a1) * 1.08, math.sin(a1) * 1.08
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            B.box(mx, y, mz, 0.02, 0.02, math.hypot(x1 - x0, z1 - z0), 'wood', yaw=-math.degrees(math.atan2(z1 - z0, x1 - x0)) + 90)
    B.emit('scaffold')
    finish('scaffold')

    # crown beacon (unit: sits on top of the highest floor, r = 1)
    M = scene()
    M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.8)
    M.add('fire', '#ffffff', tex=tex_glow('beacon.png', '#FFE7A0', power=1.4), emit_tex=True, strength=5, tile=None)
    B = Builder(M)
    B.cyl(0, 0, 0, 0.9, 0.18, 'gold', seg=16, r_top=1.0)
    for k in range(8):
        a = 2 * math.pi * k / 8
        spire(B, math.cos(a) * 0.82, 0.15, math.sin(a) * 0.82, 0.12, 0.9, 'gold', seed=k, seg=5)
    B.billboard_cross(0, 0.1, 0, 1.6, 2.2, 'fire', n=3)
    B.emit('crown')
    finish('crown')


# ═════════════════════════ THE GOD ═════════════════════════
K = 1 / 0.5707  # metaball radius for a wanted surface radius (stiffness 2)


class Meta:
    """metaball sculpting in DCL coordinates → decimated triangle mesh pushed into a Builder"""

    def __init__(self, name, res=0.55):
        self.d = bpy.data.metaballs.new(name)
        self.d.resolution = res
        self.d.render_resolution = res
        self.o = bpy.data.objects.new(name, self.d)
        bpy.context.scene.collection.objects.link(self.o)

    def ball(self, p, r, neg=False, stiff=2.0):
        e = self.d.elements.new(type='BALL')
        e.co = C.to_b(p)
        e.radius = r * K
        e.stiffness = stiff
        e.use_negative = neg
        return e

    def ell(self, p, r, sx, sy, sz, yaw=0.0, pitch=0.0, roll=0.0, neg=False):
        from mathutils import Euler
        e = self.d.elements.new(type='ELLIPSOID')
        e.co = C.to_b(p)
        e.radius = r * K
        e.size_x, e.size_y, e.size_z = sx, sz, sy  # DCL x→B X, DCL z→B Y, DCL y→B Z
        e.rotation = Euler((math.radians(pitch), math.radians(roll), math.radians(-yaw)), 'XYZ').to_quaternion()
        e.use_negative = neg
        return e

    def cap(self, p0, p1, r, neg=False):
        from mathutils import Vector
        a, b = Vector(C.to_b(p0)), Vector(C.to_b(p1))
        e = self.d.elements.new(type='CAPSULE')
        e.co = (a + b) / 2
        e.radius = r * K
        e.size_x = (b - a).length / 2
        e.rotation = Vector((1, 0, 0)).rotation_difference((b - a).normalized())
        e.use_negative = neg
        return e

    def to(self, B, m, ratio=0.3, offset=(0, 0, 0)):
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(self.o.evaluated_get(dg))
        tmp = bpy.data.objects.new(self.o.name + '_m', me)
        bpy.context.scene.collection.objects.link(tmp)
        mod = tmp.modifiers.new('dec', 'DECIMATE')
        mod.ratio = ratio
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = tmp.evaluated_get(dg).to_mesh()
        vs = [(-v.co.x - offset[0], v.co.z - offset[1], -v.co.y - offset[2]) for v in me2.vertices]
        fs = [list(p.vertices) for p in me2.polygons]
        B.faces(B.a(m), vs, fs, smooth=True)
        n = len(fs)
        bpy.data.objects.remove(tmp)
        bpy.data.objects.remove(self.o)
        return n


def build_god():
    print('god')
    marble = C.tex_marble('marble.jpg', (0.74, 0.70, 0.66), (0.80, 0.52, 0.12), seed=4, sharp=10.0)
    gx, gz = L.GOD
    NECK = (gx, 47.0, gz - 1.5)

    def mats():
        M = scene()
        M.add('skin', '#ffffff', metal=0.1, rough=0.42, tex=marble, tile=9.0)
        M.add('gold', '#F2B53A', metal=1.0, rough=0.22, emit='#FF9A10', strength=0.25)
        M.add('cloth', '#4A1E6E', metal=0.2, rough=0.55)
        M.add('dark', '#0A0608', rough=0.9)
        M.add('halo', '#ffffff', tex=tex_glow('halo.png', '#FFD36A', ring=True, n=512), emit_tex=True, strength=4, tile=None)
        return M

    # ── body: torso rising from the mountain behind, arms leaning on the ridges ──
    M = mats()
    B = Builder(M)
    S = Meta('Body', res=0.9)
    S.ell((gx, 6, gz + 0.5), 9.5, 1.0, 1.4, 0.75)            # hips / waist (buried in the ridge)
    S.ell((gx, 18, gz), 10.5, 1.0, 1.15, 0.7)               # abdomen
    S.ell((gx, 30, gz), 13.0, 1.05, 0.95, 0.62)             # rib cage
    for sx in (-1, 1):
        S.ell((gx + sx * 6.2, 33.0, gz - 5.0), 5.2, 1.15, 0.8, 0.55, yaw=sx * 12)   # pecs
        S.ball((gx + sx * 14.5, 38.5, gz), 6.2)                                      # deltoids
        S.ell((gx + sx * 7.5, 41.5, gz + 1.0), 5.0, 1.4, 0.6, 0.9)                  # trapezius
        S.ell((gx + sx * 3.2, 22.0, gz - 5.6), 2.4, 1.0, 0.75, 0.5)                 # abs
        S.ell((gx + sx * 3.2, 17.0, gz - 5.4), 2.3, 1.0, 0.75, 0.5)
        sh = (gx + sx * 16.0, 37.0, gz)
        el = (gx + sx * 20.5, 20.0, gz - 3.5)
        wr = (gx + sx * 22.5, 9.5, gz - 11.5)
        S.cap(sh, el, 4.6)
        S.ell(((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2 + 1, gz - 1.2), 3.4, 1, 1.6, 1)  # biceps
        S.cap(el, wr, 3.7)
        # hand: palm + fingers draped over the ridge towards the valley (-z)
        hp = (wr[0], wr[1] - 0.8, wr[2] - 3.0)
        S.ell(hp, 3.0, 1.15, 0.5, 1.2)
        for f in range(4):
            fx = hp[0] + (f - 1.5) * 1.45 * (1 if sx > 0 else -1)
            k1 = (fx, hp[1] + 0.2, hp[2] - 2.6)
            k2 = (fx, hp[1] - 0.8, hp[2] - 5.0 + abs(f - 1.5) * 0.4)
            k3 = (fx, hp[1] - 3.4, hp[2] - 5.6 + abs(f - 1.5) * 0.4)
            S.cap(k1, k2, 0.72)
            S.cap(k2, k3, 0.6)
        tb = (hp[0] - sx * 2.6, hp[1], hp[2] - 0.2)
        S.cap(tb, (hp[0] - sx * 3.6, hp[1] - 1.6, hp[2] - 2.8), 0.78)
    S.cap((gx, 40, gz), (gx, 47.5, gz - 1.4), 4.2)           # neck base
    n = S.to(B, 'skin', ratio=0.22)
    print('   body tris', n)
    # gold armour: pauldrons, collar, bracers, belt
    for sx in (-1, 1):
        blob(B, gx + sx * 15.2, 41.0, gz, 7.4, 4.0, 7.0, 'gold', seed=20 + sx, rough=0.05, lon=16, lat=8)
        for k in range(3):
            B.ring(gx + sx * (16.6 + k * 0.9), 37.8 - k * 2.2, gz, 0.1, 7.0 - k * 0.6, 0.9, 'gold', seg=18)
        el = (gx + sx * 20.5, 20.0, gz - 3.5)
        wr = (gx + sx * 22.5, 9.5, gz - 11.5)
        for t in (0.45, 0.62, 0.8):
            c = [el[i] + (wr[i] - el[i]) * t for i in range(3)]
            B.ring(c[0], c[1] - 0.6, c[2], 0.1, 3.9 - t * 1.2, 1.2, 'gold', seg=14)
    ering(B, gx, 44.0, gz, 4.0, 11.5, 1.2, 'gold', seg=28, kz=0.62)
    ering(B, gx, 45.2, gz, 3.6, 8.0, 0.8, 'gold', seg=28, kz=0.7)
    for k in range(9):  # collar medallions
        a = math.pi * (0.15 + 0.7 * k / 8)
        coin_mesh(B, gx - math.cos(a) * 9.6, 43.6, gz - math.sin(a) * 6.4, 1.0, 0.25, 'gold', 'gold', yaw=math.degrees(-a) + 90, pitch=-25)
    ering(B, gx, 9.5, gz + 0.3, 0.1, 13.6, 2.6, 'gold', seg=28, kz=0.62)  # belt
    ering(B, gx, 12.6, gz + 0.3, 0.1, 12.8, 0.8, 'gold', seg=28, kz=0.62)
    # a royal sash
    for k in range(14):
        t = k / 13
        x = gx + 11 - 22 * t
        y = 41 - 30 * t
        B.box(x, y, gz - 7.4 + abs(t - 0.5) * 2.2, 3.2, 3.0, 0.5, 'cloth', roll=-52, pitch=-6)
    # halo behind the head
    hy, rr, hz = 59.0, 15.0, gz + 6.5
    B.quad((gx + rr, hy - rr, hz), (gx - rr, hy - rr, hz), (gx - rr, hy + rr, hz), (gx + rr, hy + rr, hz), 'halo')
    B.quad((gx - rr, hy - rr, hz + 0.05), (gx + rr, hy - rr, hz + 0.05), (gx + rr, hy + rr, hz + 0.05), (gx - rr, hy + rr, hz + 0.05), 'halo')
    B.emit('god')
    finish('god_body')

    # ── head (authored relative to the neck pivot; faces -z) ──
    M = mats()
    B = Builder(M)
    H = Meta('Head', res=0.32)
    H.cap((0, -1.5, 0.2), (0, 3.5, 0.3), 3.6)                         # neck
    H.ell((0, 10.0, 0.4), 6.0, 0.9, 1.08, 1.0)                       # cranium
    H.ell((0, 6.2, -2.6), 4.0, 0.95, 0.9, 0.85)                      # jaw / chin
    H.ell((0, 4.4, -4.6), 1.9, 1.15, 0.85, 0.7)                      # chin tip
    for sx in (-1, 1):
        H.ell((sx * 3.0, 8.0, -4.2), 2.0, 1.0, 0.75, 0.8)             # cheekbones
        H.ell((sx * 5.6, 8.8, 0.4), 1.3, 0.5, 1.4, 0.9)               # ears
        H.ell((sx * 2.2, 10.0, -5.6), 1.25, 1.3, 0.85, 0.9, neg=True) # eye sockets
    H.ell((0, 11.3, -5.0), 2.1, 2.5, 0.42, 0.8)                      # brow ridge
    H.cap((0, 10.4, -5.9), (0, 7.6, -7.3), 0.95)                     # nose bridge → tip
    H.ell((0, 7.4, -7.0), 1.1, 1.35, 0.7, 0.8)                       # nostrils
    H.ell((0, 5.6, -6.0), 1.3, 1.6, 0.42, 0.6)                       # lips
    n = H.to(B, 'skin', ratio=0.3)
    print('   head tris', n)
    # flowing golden beard + hair
    Bd = Meta('Beard', res=0.38)
    for k in range(9):
        x = (k - 4) * 0.95
        Bd.cap((x * 1.2, 6.3, -5.0 + abs(k - 4) * 0.55), (x * 0.9, 0.2 - (4 - abs(k - 4)) * 0.6, -5.4 + abs(k - 4) * 0.4), 0.95)
    Bd.ell((0, 6.0, -4.2), 3.6, 1.3, 0.6, 0.8)
    for k in range(9):  # hair sweeping back over the shoulders
        a = math.pi * (0.05 + 0.9 * k / 8)
        x, z = -math.cos(a) * 5.4, -math.sin(a) * 4.0 + 4.0
        Bd.cap((x, 14.0, z - 1.0), (x * 1.35, 3.0, z + 2.2), 1.0)
    Bd.to(B, 'gold', ratio=0.3)
    # eyes (dark pits; the glowing eyes are their own models)
    for sx in (-1, 1):
        blob(B, sx * 2.2, 10.0, -4.95, 1.1, 0.7, 0.4, 'dark', seed=50 + sx, rough=0.0, lon=10, lat=6)
    # crown of rays
    B.ring(0, 15.0, 0.4, 5.3, 6.4, 1.3, 'gold', seg=28)
    for k in range(13):
        a = math.pi * (0.04 + 0.92 * k / 12)
        x, z = -math.cos(a) * 5.9, -math.sin(a) * 5.7 + 0.4
        spire(B, x, 16.0, z, 0.6, 5.5 + (4 if k == 6 else 0) - abs(k - 6) * 0.35, 'gold', seed=70 + k, seg=5, lean=(x * 0.025, z * 0.02))
    B.emit('head')
    finish('god_head')

    # ── eyes (relative to the neck pivot) ──
    for name, col, s in (('god_eyes', '#FFE9A0', 7.0), ('god_eyes_red', '#FF2414', 10.0)):
        M = scene()
        M.add('eye', col, emit=col, strength=s)
        M.add('glow', '#ffffff', tex=tex_glow(f'{name}.png', col, power=1.8), emit_tex=True, strength=4, tile=None)
        B = Builder(M)
        for sx in (-1, 1):
            blob(B, sx * 2.2, 10.0, -5.2, 0.85, 0.5, 0.35, 'eye', seed=80, rough=0.0, lon=10, lat=6)
            B.quad((sx * 2.2 + 2.2, 10.0 - 2.2, -5.9), (sx * 2.2 - 2.2, 10.0 - 2.2, -5.9), (sx * 2.2 - 2.2, 10.0 + 2.2, -5.9), (sx * 2.2 + 2.2, 10.0 + 2.2, -5.9), 'glow')
        B.emit('eyes')
        finish(name)

    # ── the hand that comes for you (palm down, fingers towards -z; origin = palm centre) ──
    for name, closed in (('god_hand', False), ('god_fist', True)):
        M = mats()
        B = Builder(M)
        Hm = Meta('Hand', res=0.18)
        Hm.ell((0, 0, 0), 2.2, 1.1, 0.45, 1.15)
        for f in range(4):
            fx = (f - 1.5) * 1.05
            if closed:
                k1, k2, k3 = (fx, -0.1, -2.2), (fx, -1.5, -3.0), (fx, -2.4, -1.6)
            else:
                k1, k2, k3 = (fx, -0.1, -2.2), (fx * 1.2, -0.7, -4.4 + abs(f - 1.5) * 0.3), (fx * 1.3, -1.9, -5.6 + abs(f - 1.5) * 0.3)
            Hm.cap(k1, k2, 0.55)
            Hm.cap(k2, k3, 0.46)
        Hm.cap((2.1, -0.1, -0.6), (1.3, -2.1, -2.2) if closed else (3.6, -1.0, -2.4), 0.6)
        Hm.cap((0, 0.1, 1.6), (0, 0.6, 5.0), 1.7)  # wrist
        Hm.to(B, 'skin', ratio=0.35)
        B.ring(0, -0.3, 3.6, 0.1, 2.1, 1.4, 'gold', seg=16)
        B.emit('hand')
        finish(name)
    return NECK


# ═════════════════════════ BAGS ═════════════════════════
BAGS = [
    # name, cloth colour, style, emissive
    ('tattered', '#8A7458', 'sack', None),
    ('burlap', '#B89A62', 'sack', None),
    ('leather', '#6E4426', 'pouch', None),
    ('satchel', '#5A3A22', 'satchel', None),
    ('iron', '#4A3A2C', 'banded', None),
    ('bronze', '#8C5A2B', 'box', None),
    ('silver', '#9AA4AE', 'chest', None),
    ('golden', '#E2AE38', 'hoard', '#FFB020'),
    ('dragon', '#5A1E1A', 'dragon', '#FF5A20'),
    ('celestial', '#1C2A6A', 'celestial', '#7FB8FF'),
    ('god', '#FFF6E6', 'god', '#FFE29A'),
]


def build_bags():
    print('bags')
    for i, (name, col, style, glow) in enumerate(BAGS):
        M = scene()
        cloth = tex_cloth(f'bag_{i:02d}.jpg', col, seed=200 + i, weave=40 if style in ('sack', 'pouch') else 18, patch=(style == 'sack' and i == 0), stars=(style == 'celestial'))
        M.add('cloth', '#ffffff', metal=0.6 if style in ('box', 'chest', 'hoard', 'god') else 0.0, rough=0.85 if i < 5 else 0.4, tex=cloth, tile=0.6,
              emit=glow, strength=0.25 if glow else 0.0)
        M.add('band', '#3A3A3E' if i < 6 else ('#D9DEE4' if i == 6 else '#F2C14E'), metal=1.0, rough=0.3, emit=glow, strength=0.6 if glow else 0.0)
        M.add('rope', '#C9A46A', rough=0.9)
        M.add('coinf', '#ffffff', metal=0.7, rough=0.3, tex=tpath('coin.png'), emit_tex=True, strength=1.2, tile=None, clip=True)
        M.add('coine', '#E6A21E', metal=1.0, rough=0.3, emit='#FF9A10', strength=0.6)
        if glow:
            M.add('aura', '#ffffff', tex=tex_glow(f'bagglow_{i}.png', glow, power=2.0), emit_tex=True, strength=2.5, tile=None)
        B = Builder(M)
        s = 0.42 + i * 0.012
        if style in ('sack', 'pouch', 'satchel', 'banded', 'hoard', 'dragon', 'celestial', 'god'):
            blob(B, 0, 0, 0, s * 1.0, s * 1.05, s * 0.8, 'cloth', seed=300 + i, rough=0.18 if i < 2 else 0.1, lon=14, lat=10)
            # neck + tie
            B.cyl(0, s * 0.85, 0, s * 0.28, s * 0.35, 'cloth', seg=10, r_top=s * 0.42)
            B.ring(0, s * 0.92, 0, s * 0.26, s * 0.33, s * 0.08, 'rope', seg=12)
            if style == 'satchel':
                B.box(0, s * 0.1, -s * 0.82, s * 1.4, s * 0.12, s * 0.1, 'rope')
                B.box(0, s * 0.35, s * 0.6, s * 0.9, s * 0.6, s * 0.16, 'cloth', pitch=10)
            if style in ('banded', 'hoard', 'god', 'dragon'):
                for y in (-0.35, 0.3):
                    B.ring(0, s * y, 0, s * 0.98 * math.cos(y), s * 1.06 * math.cos(y), s * 0.1, 'band', seg=18)
            if style == 'dragon':
                for k in range(6):
                    a = k * math.pi / 3
                    spire(B, math.cos(a) * s * 0.7, s * 0.55, math.sin(a) * s * 0.55, s * 0.12, s * 0.45, 'band', seed=k, seg=4, lean=(math.cos(a) * 0.4, math.sin(a) * 0.4))
            if style == 'god':
                for sx in (-1, 1):  # little wings
                    for k in range(4):
                        B.box(sx * (s * 0.95 + k * s * 0.18), s * (0.3 - k * 0.08), -s * 0.1, s * 0.18, s * (0.9 - k * 0.15), s * 0.04, 'band', roll=sx * (25 + k * 8))
        else:  # box / chest
            B.box(0, -s * 0.1, 0, s * 1.7, s * 1.1, s * 1.2, 'cloth')
            B.box(0, s * 0.55, 0, s * 1.78, s * 0.25, s * 1.28, 'band')
            for x in (-0.6, 0.6):
                B.box(x * s, -s * 0.1, 0, s * 0.12, s * 1.16, s * 1.26, 'band')
        # coins spilling from the top
        for k in range(6 + i):
            a = k * 2.4
            r = s * 0.25 * math.sqrt(k / (6 + i)) + 0.02
            coin_mesh(B, math.cos(a) * r, s * (1.18 if style not in ('box', 'chest') else 0.75) + 0.02 * k, math.sin(a) * r, s * 0.16, 0.025, 'coinf', 'coine', yaw=k * 40, pitch=70 + k * 7)
        if glow:
            import fxlib  # noqa
            B2 = B
            h = s * 2.6
            B2.quad((h, -h, 0), (-h, -h, 0), (-h, h, 0), (h, h, 0), 'aura')
        B.emit('bag')
        finish(f'bag_{i:02d}')


# ═════════════════════════ FX ═════════════════════════
def build_fx():
    print('fx')
    import fxlib  # noqa
    M = scene()
    M.add('g', '#ffffff', tex=tex_glow('spark.png', '#FFC23A', power=3.0), emit_tex=True, strength=5, tile=None)
    B = Builder(M)
    fxlib.cross3(B, 1.0, 'g')
    for k in range(6):
        a = k * math.pi / 3
        x, y, z = math.cos(a) * 0.45, (k % 2) * 0.3 - 0.1, math.sin(a) * 0.45
        B.quad((x - 0.12, y - 0.12, z), (x + 0.12, y - 0.12, z), (x + 0.12, y + 0.12, z), (x - 0.12, y + 0.12, z), 'g')
    B.emit('spark')
    finish('fx_spark')

    M = scene()
    M.add('r', '#ffffff', tex=tex_glow('ring.png', '#FFC23A', ring=True, n=512), emit_tex=True, strength=4, tile=None)
    B = Builder(M)
    fxlib.flat(B, 2, 2, 'r', y=0.05)
    B.emit('ring')
    finish('fx_ring')

    M = scene()
    M.add('p', '#ffffff', tex=tex_band('pillar.png', '#FFE7A0'), emit_tex=True, strength=4, tile=None)
    B = Builder(M)
    fxlib.open_cyl(B, 1.0, 1.0, 'p', seg=20)
    B.emit('pillar')
    finish('fx_pillar')

    # the god's gaze: a red cone from the eyes (unit length along +z, radius 1 at the far end)
    M = scene()
    M.add('b', '#ffffff', tex=tex_band('beam.png', '#FF3020'), emit_tex=True, strength=3, tile=None)
    B = Builder(M)
    seg = 14
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        B.quad((0, 0, 0), (0, 0, 0), (math.cos(a1), math.sin(a1), 1), (math.cos(a0), math.sin(a0), 1), 'b', uv=((0.5, 1), (0.5, 1), (1, 0), (0, 0)))
    B.emit('beam')
    finish('fx_beam')


def build_chest():
    """a treasure chest spilled from the fallen tower (origin = floor centre, ~1.3 m wide)"""
    print('chest')
    M = scene()
    wood = tex_cloth('chest_wood.jpg', '#6A3E1E', seed=77, weave=10)
    M.add('wood', '#ffffff', rough=0.8, tex=wood, tile=0.8)
    M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.6)
    M.add('coinf', '#ffffff', metal=0.7, rough=0.3, tex=tpath('coin.png'), emit_tex=True, strength=1.6, tile=None, clip=True)
    M.add('coine', '#E6A21E', metal=1.0, rough=0.3, emit='#FF9A10', strength=0.8)
    M.add('aura', '#ffffff', tex=tex_glow('chest_glow.png', '#FFC23A', power=1.8), emit_tex=True, strength=3, tile=None)
    B = Builder(M)
    B.box(0, 0.32, 0, 1.3, 0.64, 0.85, 'wood')
    for x in (-0.5, 0, 0.5):
        B.box(x, 0.33, 0, 0.08, 0.68, 0.9, 'gold')
    B.box(0, 0.62, 0, 1.36, 0.06, 0.91, 'gold')
    # the open lid, tilted back
    B.box(0, 0.98, 0.52, 1.3, 0.7, 0.12, 'wood', pitch=-20)
    B.box(0, 0.98, 0.5, 1.34, 0.08, 0.16, 'gold', pitch=-20)
    # a heap of coins + a lock
    blob(B, 0, 0.66, 0, 0.55, 0.16, 0.34, 'gold', seed=5, rough=0.2, lon=10, lat=6)
    for k in range(14):
        a = k * 2.39
        r = 0.42 * math.sqrt((k + 1) / 14)
        coin_mesh(B, math.cos(a) * r, 0.74 + 0.05 * math.sin(k), math.sin(a) * r * 0.6, 0.11, 0.025, 'coinf', 'coine', yaw=k * 33, pitch=70 + k * 5)
    B.box(0, 0.5, -0.45, 0.16, 0.2, 0.06, 'gold')
    import fxlib  # noqa
    fxlib.cross3(B, 2.6, 'aura')
    B.emit('chest')
    finish('chest')


def build_tools():
    """the Miner's Shop machines (held like the Armory weapons: grip at the origin, pointing +z) + the shop stall"""
    print('tools')
    wood = tex_cloth('handle_wood.jpg', '#7A4A24', seed=91, weave=6)

    def tm():
        M = scene()
        M.add('wood', '#ffffff', rough=0.8, tex=wood, tile=0.4)
        M.add('steel', '#B8C0C8', metal=1.0, rough=0.25)
        M.add('dark', '#2A2A30', metal=0.6, rough=0.5)
        M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.5)
        M.add('yellow', '#F2B81E', metal=0.3, rough=0.45)
        M.add('blue', '#5FD8FF', emit='#5FD8FF', strength=3)
        M.add('red', '#C8281E', rough=0.6)
        M.add('fuse', '#FFE08A', emit='#FF8A20', strength=6)
        M.add('glass', '#9FD8FF', metal=0.2, rough=0.05, alpha=0.5)
        return M

    # 1. pickaxe
    M = tm()
    B = Builder(M)
    B.cyl(0, 0, 0, 0.035, 1.0, 'wood', seg=8)  # along +y first; rotated below via rot()
    B.emit('tmp')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = tm()
    B = Builder(M)
    capsule(B, (0, 0, -0.12), (0, 0, 1.0), 0.035, 0.035, 'wood', seg=8, rings=1)
    # the head: a curved double pick across x
    pts = []
    for k in range(9):
        t = -1 + 2 * k / 8
        pts.append((t * 0.42, 0.06 - 0.12 * t * t, 1.0))
    for i in range(8):
        capsule(B, pts[i], pts[i + 1], 0.05 - abs(i - 3.5) * 0.006, 0.05 - abs(i + 1 - 3.5) * 0.006, 'steel', seg=6, rings=1)
    for sx in (-1, 1):
        spire(B, sx * 0.44, pts[0][1] - 0.02, 1.0, 0.035, -0.12, 'gold', seed=3 + sx, seg=5, lean=(sx * 1.2, 0))
    B.box(0, 0.04, 1.0, 0.1, 0.12, 0.1, 'dark')
    B.emit('pick')
    finish('tool_pickaxe')

    # 2. electric drill
    M = tm()
    B = Builder(M)
    B.box(0, -0.08, 0.02, 0.07, 0.2, 0.08, 'dark')                   # grip
    B.box(0, 0.06, 0.18, 0.12, 0.13, 0.42, 'yellow')                # body
    B.box(0, -0.2, 0.02, 0.12, 0.06, 0.14, 'dark')                  # battery
    B.box(0, 0.12, 0.22, 0.125, 0.015, 0.2, 'blue')                 # LED strip
    B.cyl(0, 0, 0, 0.05, 0.08, 'steel', seg=10)
    # chuck + spiral bit along +z
    capsule(B, (0, 0.06, 0.39), (0, 0.06, 0.47), 0.05, 0.04, 'steel', seg=10, rings=1)
    # a straight fluted bit: a cone along +z with a spiral ridge
    vs, fs = [], []
    seg, rings = 10, 12
    for k in range(rings + 1):
        t = k / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            r = 0.032 * (1 - t) + 0.002
            r *= 1 + 0.35 * max(0, math.cos(a * 2 - t * 18))
            vs.append((math.cos(a) * r, 0.06 + math.sin(a) * r, 0.47 + t * 0.5))
    for k in range(rings):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            fs.append([a, a + seg, b + seg, b])
    B.faces(B.a('steel'), vs, fs, smooth=True)
    B.emit('drill')
    finish('tool_drill')

    # 3. dynamite bundle
    M = tm()
    B = Builder(M)
    for (x, y) in ((-0.045, 0), (0.045, 0), (0, 0.075)):
        capsule(B, (x, y, -0.05), (x, y, 0.42), 0.04, 0.04, 'red', seg=10, rings=1)
    for z in (0.06, 0.3):
        B.box(0, 0.03, z, 0.19, 0.17, 0.035, 'dark')
    capsule(B, (0, 0.04, 0.42), (0.02, 0.1, 0.52), 0.008, 0.008, 'dark', seg=4, rings=1)
    blob(B, 0.02, 0.1, 0.53, 0.035, 0.035, 0.035, 'fuse', seed=1, rough=0.0, lon=8, lat=5)
    B.emit('dyn')
    finish('tool_dynamite')

    # 4. excavator (a mini machine that follows you; origin = ground under its centre, faces +z)
    M = tm()
    B = Builder(M)
    for sx in (-1, 1):
        B.box(sx * 0.42, 0.14, 0, 0.22, 0.28, 1.1, 'dark')
        for k in range(5):
            B.cyl(sx * 0.42 - 0.12, 0.14, -0.4 + k * 0.2, 0.09, 0.02, 'steel', seg=8)
    B.box(0, 0.4, -0.05, 0.8, 0.22, 0.9, 'yellow')
    B.box(0, 0.7, -0.15, 0.62, 0.4, 0.6, 'yellow')
    B.box(0.16, 0.78, 0.16, 0.28, 0.3, 0.02, 'glass')
    B.box(0, 0.93, -0.15, 0.66, 0.04, 0.64, 'dark')
    B.box(-0.22, 0.95, -0.38, 0.06, 0.25, 0.06, 'dark')  # exhaust
    B.emit('exc')
    finish('tool_excavator')
    # its arm (pivot at the shoulder, digs forward along +z; TS swings it)
    M = tm()
    B = Builder(M)
    capsule(B, (0, 0, 0), (0, 0.55, 0.7), 0.07, 0.06, 'yellow', seg=8, rings=1)
    capsule(B, (0, 0.55, 0.7), (0, 0.05, 1.2), 0.06, 0.05, 'yellow', seg=8, rings=1)
    B.box(0, -0.02, 1.25, 0.32, 0.18, 0.22, 'steel', pitch=30)
    for k in range(4):
        spire(B, -0.12 + k * 0.08, -0.12, 1.33, 0.025, -0.08, 'steel', seed=k, seg=4)
    B.emit('arm')
    finish('tool_excavator_arm')

    # the shop stall (origin = floor centre, counter faces -z)
    M = scene()
    M.add('wood', '#ffffff', rough=0.8, tex=wood, tile=0.8)
    M.add('stripe', '#ffffff', tex=save('awning.png', np.dstack([np.where(((np.mgrid[0:64, 0:256][1] // 32) % 2)[..., None] == 0, hexc('#C8281E'), hexc('#F2D9A0')), np.ones((64, 256, 1))])), tile=None)
    M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.6)
    M.add('lamp', '#FFE7A0', emit='#FFC860', strength=5)
    B = Builder(M)
    B.box(0, 0.5, -0.35, 3.6, 1.0, 0.7, 'wood')
    B.box(0, 1.03, -0.35, 3.7, 0.06, 0.8, 'gold')
    for x in (-1.75, 1.75):
        B.box(x, 1.4, -0.65, 0.12, 2.8, 0.12, 'wood')
        B.box(x, 1.4, 0.65, 0.12, 2.8, 0.12, 'wood')
    B.box(0, 1.6, 0.68, 3.6, 3.2, 0.1, 'wood')  # back wall
    # striped awning sloping forward
    B.quad((-1.9, 2.75, -1.2), (1.9, 2.75, -1.2), (1.9, 3.05, 0.75), (-1.9, 3.05, 0.75), 'stripe', uv=((0, 0), (8, 0), (8, 1), (0, 1)))
    B.quad((1.9, 2.75, -1.2), (-1.9, 2.75, -1.2), (-1.9, 3.05, 0.75), (1.9, 3.05, 0.75), 'stripe', uv=((0, 0), (8, 0), (8, 1), (0, 1)))
    for x in (-1.2, 0, 1.2):
        blob(B, x, 2.55, -0.9, 0.12, 0.12, 0.12, 'lamp', seed=2, rough=0, lon=8, lat=5)
    B.box(0, 2.05, 0.6, 3.2, 0.06, 0.25, 'wood')  # tool shelf
    B.emit('shop')
    finish('shop')


def render_icons():
    """256 px transparent icons of the four machines for the shop UI"""
    from mathutils import Vector
    out = os.path.join(GODS, 'images')
    for name, eye, look in (('tool_pickaxe', (0.9, 0.9, 1.4), (0, 0, 0.6)), ('tool_drill', (0.7, 0.4, 0.9), (0, 0.03, 0.35)),
                            ('tool_dynamite', (0.5, 0.35, 0.6), (0, 0.03, 0.22)), ('tool_excavator', (2.0, 1.4, 1.8), (0, 0.5, 0.1))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, name + '.glb'))
        if name == 'tool_excavator':
            bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, 'tool_excavator_arm.glb'))
            for o in bpy.data.objects:
                if o.name.startswith('arm'):
                    o.location = C.to_b((0.2, 0.55, 0.3))
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.2
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.8, 0.2, 0.6)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        cam.data.type = 'ORTHO'
        sc.collection.objects.link(cam)
        sc.camera = cam
        pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = (lo + hi) / 2
        d = (Vector(C.to_b(eye)) - Vector(C.to_b(look))).normalized()
        cam.location = ctr + d * 10
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = (hi - lo).length * 0.95
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 16
        sc.render.film_transparent = True
        sc.render.resolution_x = sc.render.resolution_y = 256
        sc.render.filepath = os.path.join(out, f'icon_{name[5:]}.png')
        bpy.ops.render.render(write_still=True)


def make_key_icon():
    """a SPACE keycap for the 'hold to mine' hint"""
    w, h = 300, 96
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 10, w - 4, h - 2], 16, fill=(30, 24, 40, 255))
    d.rounded_rectangle([4, 4, w - 4, h - 12], 16, fill=(250, 236, 200, 255), outline=(255, 200, 80, 255), width=4)
    f = ImageFont.truetype(FONT, 40)
    bb = d.textbbox((0, 0), 'SPACE', font=f)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - 12 - (bb[3] - bb[1])) / 2 - bb[1]), 'SPACE', font=f, fill=(60, 40, 10, 255))
    im.save(os.path.join(GODS, 'images', 'key_space.png'))
    # a mouse with the left button lit
    im = Image.new('RGBA', (96, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, 88, 120], 40, fill=(250, 236, 200, 255), outline=(255, 200, 80, 255), width=4)
    d.pieslice([8, 8, 88, 96], 180, 270, fill=(255, 176, 32, 255))
    d.line([48, 10, 48, 60], fill=(60, 40, 10, 255), width=4)
    d.line([10, 60, 86, 60], fill=(60, 40, 10, 255), width=4)
    im.save(os.path.join(GODS, 'images', 'key_mouse.png'))


RAMP_W = [2.6 - s_ * 0.09 for s_ in range(11)]


def build_ramp():
    """the spiral way up the tower: one 36° segment per floor (one turn per storey), rising one floor height.
    Segment for storey s: inner edge on the storey wall, from yaw 0° to 36° (point at yaw t = (r·sin t, y, r·cos t)), y 0 → FLOOR_H.
    The scene places floor f's segment at yaw f·36° on top of floor f. Outer parapet + an invisible rail you cannot fall through."""
    print('ramp')
    stone = tpath('podium.jpg')
    H = L.FLOOR_H
    for si in range(11):
        r0 = L.STOREY_R[si] + 0.02
        W = RAMP_W[si]
        r1 = r0 + W
        M = scene()
        M.add('stone', '#ffffff', rough=0.85, tex=stone, tile=2.0)
        M.add('gold', '#F2C14E', metal=1.0, rough=0.25, emit='#FFB020', strength=0.35)
        B = Builder(M)
        N = 8
        P = lambda r, t, y: (r * math.sin(t), y, r * math.cos(t))
        for i in range(N):
            t0, t1 = math.radians(36 * i / N), math.radians(36 * (i + 1) / N)
            y0, y1 = H * i / N, H * (i + 1) / N
            # walkable top
            B.quad(P(r0, t0, y0), P(r0, t1, y1), P(r1, t1, y1), P(r1, t0, y0), 'stone', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
            # underside + outer face
            B.quad(P(r1, t0, y0 - 0.3), P(r1, t1, y1 - 0.3), P(r0, t1, y1 - 0.3), P(r0, t0, y0 - 0.3), 'stone', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
            B.quad(P(r1, t0, y0), P(r1, t1, y1), P(r1, t1, y1 - 0.3), P(r1, t0, y0 - 0.3), 'gold', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
            # parapet
            ra, rb = r1 - 0.14, r1
            B.quad(P(rb, t0, y0 + 0.55), P(rb, t1, y1 + 0.55), P(rb, t1, y1), P(rb, t0, y0), 'stone', uv=((0, 0), (1, 0), (1, 0.3), (0, 0.3)))
            B.quad(P(ra, t1, y1 + 0.55), P(ra, t0, y0 + 0.55), P(ra, t0, y0), P(ra, t1, y1), 'stone', uv=((0, 0), (1, 0), (1, 0.3), (0, 0.3)))
            B.quad(P(ra, t0, y0 + 0.55), P(ra, t1, y1 + 0.55), P(rb, t1, y1 + 0.6), P(rb, t0, y0 + 0.6), 'gold', uv=((0, 0), (1, 0), (1, 1), (0, 1)))
            # invisible rail (taller than the parapet)
            B.faces(B.col, [P(rb, t0, y0), P(rb, t1, y1), P(rb, t1, y1 + 1.4), P(rb, t0, y0 + 1.4)], [[0, 1, 2, 3], [3, 2, 1, 0]])
        B.emit('ramp')
        finish(f'ramp_{si:02d}')


def build_altar():
    """the construction site on top of the tower (unit radius 1 — scaled to the storey): a gold-rimmed floor you
    walk onto to lay your stones, scaffold posts + a glowing ring"""
    print('altar')
    M = scene()
    M.add('stone', '#ffffff', rough=0.85, tex=tpath('podium.jpg'), tile=0.25)
    M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.8)
    M.add('ring', '#ffffff', tex=tex_glow('altar_ring.png', '#FFD86A', ring=True, n=512), emit_tex=True, strength=3, tile=None)
    B = Builder(M)
    seg = 32
    vs = [(0, 0, 0)] + [(math.cos(2 * math.pi * i / seg) * 1.0, 0, math.sin(2 * math.pi * i / seg) * 1.0) for i in range(seg)]
    B.faces(B.a('stone'), vs, [[0, 1 + (i + 1) % seg, 1 + i] for i in range(seg)])
    B.ring(0, 0.0, 0, 0.95, 1.02, 0.05, 'gold', seg=seg)
    B.quad((0.9, 0.03, -0.9), (-0.9, 0.03, -0.9), (-0.9, 0.03, 0.9), (0.9, 0.03, 0.9), 'ring')
    B.emit('altar')
    finish('altar')


def build_arrow():
    """the big golden 'go here' arrow (points down, tip at the origin)"""
    print('arrow')
    M = scene()
    M.add('gold', '#FFD45A', metal=0.6, rough=0.3, emit='#FFB020', strength=2.2)
    M.add('glow', '#ffffff', tex=tex_glow('arrow_glow.png', '#FFC23A', power=1.6), emit_tex=True, strength=3, tile=None)
    B = Builder(M)
    seg = 4
    # a chunky 4-sided arrow: cone tip + square shaft
    tip = [(0, 0, 0)] + [(math.cos(math.pi / 4 + i * math.pi / 2) * 0.9, 1.1, math.sin(math.pi / 4 + i * math.pi / 2) * 0.9) for i in range(4)]
    B.faces(B.a('gold'), tip, [[0, 1 + (i + 1) % 4, 1 + i] for i in range(4)] + [[1, 2, 3, 4]])
    B.box(0, 1.9, 0, 0.6, 1.6, 0.6, 'gold')
    import fxlib  # noqa
    fxlib.cross3(B, 3.2, 'glow')
    B.emit('arrow')
    finish('arrow')


def render_howto():
    """three big pictures for the first-time 'how to play': MINE · CLIMB · BUILD"""
    from mathutils import Vector
    out = os.path.join(GODS, 'images')
    shots = {
        'howto_mine': (['vein'], (3.6, 3.0, 6.0), (0, 1.0, 0.5)),
        'howto_climb': (['climb'], None, None),
        'howto_home': (['home'], (-5.5, 4.6, 7.5), (0, 1.6, 0.3)),
    }
    for name, (parts, eye0, look0) in shots.items():
        eye, look = eye0, look0
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene

        def imp(f, loc=(0, 0, 0), yaw=0.0, scale=(1, 1, 1)):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, f))
            root = bpy.data.objects.new('r', None)
            sc.collection.objects.link(root)
            for o in bpy.data.objects:
                if o not in before and o.parent is None and o is not root:
                    o.parent = root
            for o in bpy.data.objects:
                if o not in before and 'collider' in o.name:
                    o.hide_render = True
            root.location = C.to_b(loc)
            root.rotation_euler = (0, 0, math.radians(yaw))
            root.scale = (scale[0], scale[2], scale[1])
        if parts[0] == 'vein':
            imp('vein.glb')
            imp('coin.glb', (0.9, 2.6, 1.4), 30, (2, 2, 2))
            imp('tool_pickaxe.glb', (-1.2, 1.6, 2.2), 140)
        elif parts[0] == 'climb':
            M = Mats()
            M.add('rock', '#ffffff', rough=0.93, tex=(tpath('rock.jpg'), tpath('rock_n.jpg')), tile=2.5)
            M.add('gold', '#F2C14E', metal=0.9, rough=0.25, emit='#FFB020', strength=0.9)
            M.add('ledge', '#ffffff', rough=0.9, tex=tpath('podium.jpg'), tile=1.5)
            B = Builder(M)
            B.box(3, 3, -1.5, 16, 12, 2.0, 'rock')
            for i in range(8):
                st = {'x': i * 1.85 - 3.0, 'z': L.HOLD_OFF - 0.5, 'nx': 0, 'nz': 1, 'tx': 1, 'tz': 0, 'y': i * 0.75}
                _rock_block(B, st, -0.65, 0.65, -0.6, L.HOLD_OFF + 0.75, st['y'], 0.45, 'ledge', 900 + i)
                B.box(st['x'], st['y'] - 0.04, 1.15, 1.1, 0.08, 0.05, 'gold')
            B.emit('climbpic')
            imp('arrow.glb', (10.0, 8.4, 0.9), 0, (0.8, 0.8, 0.8))
            eye, look = (3.0, 4.0, 14.0), (3.5, 3.2, 0)
        elif parts[0] == 'home':
            imp('plot.glb')
            imp('house_3.glb', (0, 0, 0.25), 0, (0.7, 0.7, 0.7))
            imp('guard_2.glb')
            for k in range(7):
                imp('coin.glb', (-1.0 + math.cos(k) * 0.8, 1.2 + k * 0.4, -2.0 + math.sin(k) * 0.6), k * 50, (1.4, 1.4, 1.4))
        elif parts[0] == 'tower':
            for f in range(36):
                si = f // 10
                r = L.STOREY_R[si]
                imp(f'tower/t04_{f % 10}.gltf', (0, L.PODIUM_H + f * L.FLOOR_H, 0), si * 11.25, (r, L.FLOOR_H, r))
                imp(f'ramp_{si:02d}.glb', (0, L.PODIUM_H + f * L.FLOOR_H, 0), f * 36)
            imp('arrow.glb', (0, L.PODIUM_H + 36 * L.FLOOR_H + 4, 0), 0, (2.5, 2.5, 2.5))
        else:
            imp('altar.glb', (0, 0, 0), 0, (3, 1, 3))
            imp('tower/t04_0.gltf', (0, -0.74, 0), 0, (3, 0.74, 3))
            imp('scaffold.glb', (0, 0, 0), 0, (3, 0.6, 3))
            imp('bag_03.glb', (0.4, 0.9, 0.3), 0, (1.6, 1.6, 1.6))
            for k in range(7):
                imp('coin.glb', (math.cos(k) * 1.2, 1.6 + k * 0.35, math.sin(k) * 1.2), k * 50, (1.5, 1.5, 1.5))
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes['Background']
        bg.inputs['Color'].default_value = (0.25, 0.12, 0.3, 1)
        bg.inputs['Strength'].default_value = 1.0
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4
        sun.data.color = (1, 0.85, 0.65)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.9, 0.2, 0.7)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        cam.data.lens = 40
        sc.collection.objects.link(cam)
        sc.camera = cam
        e, l = Vector(C.to_b(eye)), Vector(C.to_b(look))
        cam.location = e
        cam.rotation_euler = (l - e).to_track_quat('-Z', 'Y').to_euler()
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 24
        sc.cycles.use_denoising = True
        sc.render.film_transparent = True
        sc.render.resolution_x = sc.render.resolution_y = 384
        sc.render.filepath = os.path.join(out, f'{name}.png')
        bpy.ops.render.render(write_still=True)




# ═════════════════════════ THE GODS' CLIFF: massif, climbing holds, house plots, houses ═════════════════════════
def _frame(st, u, v, y):
    """local (u along the face, v out from the face line, y) → world, for a route step"""
    fx, fz = st['x'] - st['nx'] * L.HOLD_OFF, st['z'] - st['nz'] * L.HOLD_OFF
    return (fx + st['tx'] * u + st['nx'] * v, y, fz + st['tz'] * u + st['nz'] * v)


def _rock_block(B, st, u0, u1, v0, v1, ytop, thick, m, seed, apex=1.6):
    """a rock ledge sticking out of the face: flat top, jagged sides, tapering to a point under it"""
    j = lambda k, a=0.12: (L._hash1(seed * 31 + k, 77) - 0.5) * 2 * a
    top = [(u0 + j(0), v0), (u1 + j(1), v0), (u1 + j(2), v1 + j(3, 0.08)), (u0 + j(4), v1 + j(5, 0.08))]
    mid = [(u + (0.18 if i in (0, 3) else -0.18) * 0 + j(10 + i, 0.15), v + j(20 + i, 0.1)) for i, (u, v) in enumerate(top)]
    vs = [_frame(st, u, v, ytop) for u, v in top] + [_frame(st, u, v, ytop - thick) for u, v in mid]
    vs.append(_frame(st, (u0 + u1) / 2 + j(30, 0.3), v0 + (v1 - v0) * 0.25, ytop - thick - apex))
    fs = [[0, 1, 2, 3], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0], [4, 8, 5], [5, 8, 6], [6, 8, 7], [7, 8, 4]]
    B.faces(B.a(m), vs, fs)


def build_cliff():
    """the climbable stone pillars: sandstone columns with moss, a grassy summit each"""
    print('pillars')
    M = scene()
    M.add('rock', '#ffffff', rough=0.93, tex=(tpath('sandstone.jpg'), tpath('sandstone_n.jpg')), tile=8.0)
    M.add('moss', '#ffffff', rough=0.95, tex=tpath('moss.jpg'), tile=3.0)
    M.add('summit', '#ffffff', rough=0.95, tex=(tpath('grass.jpg'), tpath('grass_n.jpg')), tile=3.0)
    for pi, P in enumerate(L.PILLARS):
        B = Builder(M)
        NU, H = 64, P['h']
        ys = [-1.0] + [round(y, 3) for y in np.linspace(0, H, int(H / 2.6) + 1)]
        rows = []
        for y in ys:
            a, b = L.pil_half(P, max(0, y))
            Pl = L.rr_len(a, b, 0.0, P['rc'])
            row = []
            for i in range(NU):
                sp = Pl * i / NU
                k = 1.0 if y < H - 0.6 else 0.0
                carve = k * (0.65 * L.fbm(sp * 0.15 + pi * 7, y * 0.06, 501) + 0.5 * L.fbm(sp * 0.5, y * 0.2, 503) + 0.3 * max(0, math.sin(sp * 1.3 + L.fbm(sp * 0.05, y * 0.3, 505) * 6)))
                x, z, nx, nz, *_ = L.rr_point(sp, a, b, 0.0, P)
                row.append((x - nx * carve, y, z - nz * carve, sp))
            rows.append(row)
        rockf, mossf = [], []
        vs = [(p[0], p[1], p[2]) for row in rows for p in row]
        for r in range(len(rows) - 1):
            for i in range(NU):
                a0, a1 = r * NU + i, r * NU + (i + 1) % NU
                y = rows[r][i][1]
                sp = rows[r][i][3]
                mossy = L.fbm(sp * 0.2 + pi * 3, y * 0.08, 511) > 0.6 or (y > H - 6 and L.fbm(sp * 0.3, y * 0.3, 513) > 0.38)
                (mossf if mossy else rockf).append([a0, a1, a1 + NU, a0 + NU])
        B.faces(B.a('rock'), vs, rockf)
        B.faces(B.a('moss'), vs, mossf)
        top = rows[-1]
        cvs = [(P['c'][0], H, P['c'][1])] + [(p[0], p[1], p[2]) for p in top]
        B.faces(B.a('summit'), cvs, [[0, 1 + (i + 1) % NU, 1 + i] for i in range(NU)])
        fix_normals(B.emit(f'pillar{pi}'), 'out')
    finish('cliff')


def _tree(B, x, y, z, s, seed, kind):
    """a low-poly pine (stacked cones) or a round shrub"""
    r2 = np.random.default_rng(seed)
    if kind == 0:
        B.cyl(x, y - 0.2, z, 0.18 * s, 1.2 * s, 'bark', seg=5, smooth=False)
        for k in range(3):
            r = (1.5 - k * 0.38) * s
            B.cyl(x, y + (0.8 + k * 0.95) * s, z, r, 1.5 * s, 'leaf' if k % 2 == 0 else 'leaf2', seg=7, r_top=0.0, smooth=False)
    else:
        for k in range(3):
            ox, oz = (r2.random() - 0.5) * 1.2 * s, (r2.random() - 0.5) * 1.2 * s
            B.sphere(x + ox, y + 0.6 * s, z + oz, (0.7 + 0.4 * r2.random()) * s, 'leaf2' if k else 'leaf', lon=7, lat=5, smooth=False)


def build_trees():
    """pines on the column tops and the valley floor, shrubs at the foot of the pillars — kept inside one parcel each"""
    print('trees')
    M = scene()
    M.add('bark', '#5A3E2A', rough=0.9)
    M.add('leaf', '#2F6B2A', rough=0.85)
    M.add('leaf2', '#3F8A35', rough=0.85)
    BS = {}

    def BP(cx, cz):
        if (cx, cz) not in BS:
            BS[(cx, cz)] = Builder(M)
        return BS[(cx, cz)]
    r3 = np.random.default_rng(77)
    placed = []
    n = tries = 0
    while n < 260 and tries < 30000:
        tries += 1
        x, z = r3.uniform(L.X0, L.X1), r3.uniform(L.Z0, L.Z1)
        if not L.owned(x, z):
            continue
        cx, cz = math.floor(x / 16), math.floor(z / 16)
        if min(x - cx * 16, cx * 16 + 16 - x, z - cz * 16, cz * 16 + 16 - z) < 3.2:
            continue
        y = L.height(x, z)
        e = 0.8
        slope = max(abs(L.height(x + e, z) - y), abs(L.height(x - e, z) - y), abs(L.height(x, z + e) - y), abs(L.height(x, z - e) - y))
        if slope > 0.5:
            continue
        high = y - L.ground(x, z) > 8
        if not high:
            # the valley floor: keep paths, pillars, plots, veins, spawn and shop clear
            if L.pillars_sd(x, z, 0) < 4.5 or math.hypot(x - L.SPAWN[0], z - L.SPAWN[1]) < 10 or math.hypot(x - L.SHOP[0], z - L.SHOP[1]) < 6:
                continue
            if any(math.hypot(x - v['x'], z - v['z']) < 5 for v in L.VEINS) or r3.random() < 0.55:
                continue
            if any(math.hypot(x - p['x'], z - p['z']) < 6 and p['y'] < 14 for p in L.PLOTS):
                continue
        if any(math.hypot(x - a, z - b) < 2.4 for a, b in placed):
            continue
        s_ = r3.uniform(0.9, 1.7) * (1.15 if high else 1.0)
        if y + 5.5 * s_ > L.MAX_H - 1:
            continue
        _tree(BP(cx, cz), x, y, z, s_, tries, 0 if (high or r3.random() < 0.6) else 1)
        placed.append((x, z))
        n += 1
    for (cx, cz), b in BS.items():
        b.emit(f'trees_{cx}_{cz}')
    finish('trees')


def build_fog():
    """soft mist sheets drifting between the pillars (one quad per parcel per layer)"""
    print('fog')
    M = scene()
    M.add('fog', '#ffffff', tex=tpath('fog.png'), emit_tex=True, strength=0.6, tile=None)
    for li, y in enumerate((21.0, 37.0)):
        for (cx, cz) in sorted(L.CELLS):
            B = Builder(M)
            x0, z0 = cx * 16 + 0.05, cz * 16 + 0.05
            x1, z1 = x0 + 15.9, z0 + 15.9
            yy = y + (L._hash1(cx * 31 + cz, 700 + li) - 0.5) * 3
            B.quad((x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), 'fog')
            B.quad((x0, yy, z1), (x1, yy, z1), (x1, yy, z0), (x0, yy, z0), 'fog')
            B.emit(f'fog{li}_{cx}_{cz}')
    finish('fog')


def build_holds():
    """every jump hold, rest ledge and plot bridge, one object per route, in one model (collider = the visible mesh)"""
    print('holds')
    M = scene()
    M.add('rock', '#ffffff', rough=0.93, tex=(tpath('sandstone.jpg'), tpath('sandstone_n.jpg')), tile=2.5)
    M.add('ledge', '#ffffff', rough=0.9, tex=(tpath('grass.jpg'), tpath('grass_n.jpg')), tile=2.0)
    M.add('gold', '#F2C14E', metal=0.9, rough=0.25, emit='#FFB020', strength=0.9)
    M.add('lamp', '#FFE6A0', emit='#FFC24A', strength=5.0)
    for r, steps in enumerate(L.ROUTES):
        BS = {}
        for st in steps:
            y = st['y']
            seed = r * 1000 + st['i']
            key = (math.floor(st['x'] / 16), math.floor(st['z'] / 16))
            if key not in BS:
                BS[key] = Builder(M)
            B = BS[key]
            if 'plot' in st:
                # the bridge to a house plot: a broad grassy ledge out to the plot slab, two lanterns
                _rock_block(B, st, -1.3, 1.3, -1.4, L.PLOT_IN + 0.35, y, 0.55, 'ledge', seed, apex=1.2)
                for u in (-1.25, 1.25):
                    B.box(*_frame(st, u, L.PLOT_IN - 0.1, y + 0.45), 0.12, 0.9, 0.12, 'gold')
                    B.box(*_frame(st, u, L.PLOT_IN - 0.1, y + 0.98), 0.22, 0.18, 0.22, 'lamp')
            elif st['kind'] == 'rest':
                _rock_block(B, st, -L.REST_ALONG / 2, L.REST_ALONG / 2, -1.4, 2.6, y, 0.6, 'ledge', seed, apex=1.8)
                B.box(*_frame(st, L.REST_ALONG / 2 - 0.3, 2.3, y + 0.55), 0.12, 1.1, 0.12, 'gold')
                B.box(*_frame(st, L.REST_ALONG / 2 - 0.3, 2.3, y + 1.18), 0.24, 0.2, 0.24, 'lamp')
            else:
                w = L.HOLD_ALONG * (0.92 + 0.16 * L._hash1(seed, 5))
                _rock_block(B, st, -w / 2, w / 2, -1.4, L.HOLD_OFF + L.HOLD_OUT / 2, y, 0.45, 'rock', seed)
                # a thin gold lip so the next hold reads from below
                a_ = _frame(st, -w / 2 + 0.1, L.HOLD_OFF + L.HOLD_OUT / 2 + 0.01, y - 0.06)
                b_ = _frame(st, w / 2 - 0.1, L.HOLD_OFF + L.HOLD_OUT / 2 + 0.01, y - 0.06)
                B.quad(a_, b_, (b_[0], y + 0.005, b_[2]), (a_[0], y + 0.005, a_[2]), 'gold')
        for (cx, cz), b in BS.items():
            b.emit(f'holds{r}_{cx}_{cz}')
    finish('holds')


def build_plot():
    """a floating rock ledge for one house (local: +z out from the cliff, x along the face, top at y = 0)"""
    print('plot')
    M = scene()
    M.add('rock', '#ffffff', rough=0.93, tex=(tpath('sandstone.jpg'), tpath('sandstone_n.jpg')), tile=3.0)
    M.add('top', '#ffffff', rough=0.9, tex=(tpath('grass.jpg'), tpath('grass_n.jpg')), tile=2.5)
    M.add('gold', '#F2C14E', metal=0.9, rough=0.25, emit='#FFB020', strength=0.6)
    B = Builder(M)
    hx, hz = L.PLOT_ALONG / 2, (L.PLOT_OUT - L.PLOT_IN) / 2
    B.box(0, -0.25, 0, 2 * hx, 0.5, 2 * hz, 'top')
    # jagged underside: a ring of points + a deep apex
    ring = []
    n = 14
    for i in range(n):
        t = 2 * math.pi * i / n
        rx, rz = hx * 0.96, hz * 0.96
        c, s_ = math.cos(t), math.sin(t)
        k = 1 / max(abs(c) / rx, abs(s_) / rz)
        ring.append((c * k, -0.5, s_ * k))
    mid = [(x * 0.62 + (L._hash1(i, 91) - 0.5) * 0.6, -1.4 - L._hash1(i, 92) * 0.6, z * 0.62 + (L._hash1(i, 93) - 0.5) * 0.5) for i, (x, _, z) in enumerate(ring)]
    apex = (0.3, -3.1, -0.3)
    vs = ring + mid + [apex]
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]
    B.faces(B.a('rock'), vs, fs)
    # gold kerb around the outer three sides
    for (x0, z0, x1, z1) in ((-hx, hz - 0.12, hx, hz), (-hx, -hz, -hx + 0.12, hz), (hx - 0.12, -hz, hx, hz)):
        B.box2(x0, 0, z0, x1, 0.18, z1, 'gold')
    objs = B.emit('plot')
    fix_normals([o for o in objs if o.name.startswith('plot_rock')], 'out')
    finish('plot')


def build_sale_sign():
    print('sign')
    M = scene()
    M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.0)
    M.add('gold', '#F2C14E', metal=0.9, rough=0.25, emit='#FFB020', strength=0.8)
    B = Builder(M)
    B.box(0, 0.9, 0, 0.14, 1.8, 0.14, 'wood')
    B.box(0, 1.75, 0, 1.6, 0.8, 0.08, 'wood')
    B.box(0, 1.75, -0.05, 1.68, 0.88, 0.04, 'gold')
    B.emit('sign')
    finish('sale_sign')


def build_lift():
    """the rope lift at the foot of each route: two posts, a beam, a pulley and a rope up the cliff"""
    print('lift')
    M = scene()
    M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.0)
    M.add('gold', '#F2C14E', metal=0.9, rough=0.25, emit='#FFB020', strength=1.0)
    M.add('rope', '#b8925a', rough=0.9)
    B = Builder(M)
    for x in (-1.4, 1.4):
        B.box(x, 1.8, 0, 0.3, 3.6, 0.3, 'wood', collide=True)
    B.box(0, 3.7, 0, 3.4, 0.3, 0.36, 'wood')
    B.cyl(0, 3.2, -0.05, 0.35, 0.1, 'gold', seg=14)
    B.box(0, 1.55, 0, 0.05, 2.9, 0.05, 'rope')
    B.box(0, 0.12, 0.0, 1.6, 0.12, 1.6, 'gold')
    B.emit('lift')
    finish('lift')


# ── the eight homes (local: origin on the plot top, door facing -z = the cliff side, fits x ±3.4, z -2.6..3.3) ──
HOUSES = ['Tent', 'Wooden Shack', 'Stone Hut', 'Log Cabin', 'Cliff Villa', 'Mansion', 'Golden Palace', 'Temple of the Gods']


def _gable(B, x0, x1, z0, z1, y0, ridge, m, over=0.25):
    """a gable roof: ridge along x"""
    zc = (z0 + z1) / 2
    a = (x0 - over, y0, z0 - over)
    b = (x1 + over, y0, z0 - over)
    c = (x1 + over, ridge, zc)
    d = (x0 - over, ridge, zc)
    e = (x1 + over, y0, z1 + over)
    f = (x0 - over, y0, z1 + over)
    B.faces(B.a(m), [a, b, c, d, e, f], [[0, 1, 2, 3], [1, 4, 2], [4, 5, 3, 2], [5, 0, 3]])
    B.faces(B.a(m), [(x0, y0, z0), (x0, y0, z1), (x0, ridge, zc)], [[0, 1, 2]])
    B.faces(B.a(m), [(x1, y0, z0), (x1, y0, z1), (x1, ridge, zc)], [[0, 2, 1]])


def _windows(B, x0, x1, y, z, n, m, w=0.7, h=0.8, face=-1):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        B.box(x, y, z + face * 0.02, w, h, 0.06, m)


def build_houses():
    for lv, name in enumerate(HOUSES):
        print('house', lv, name)
        M = scene()
        M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.4)
        M.add('stone', '#ffffff', rough=0.9, tex=tpath('podium.jpg'), tile=1.6)
        M.add('marble', '#ffffff', rough=0.45, tex=tpath('marble.jpg'), tile=2.5)
        M.add('canvas', '#E7D7B0', rough=0.9)
        M.add('stripe', '#B8322A', rough=0.8)
        M.add('roof', '#7A2E22', rough=0.7)
        M.add('tin', '#8D949C', metal=0.6, rough=0.45)
        M.add('thatch', '#B8903E', rough=1.0)
        M.add('white', '#F2EEE6', rough=0.6)
        M.add('dark', '#2A1E18', rough=0.8)
        M.add('glass', '#9FD8FF', metal=0.2, rough=0.1, emit='#FFD98A', strength=1.6)
        M.add('gold', '#F2C14E', metal=1.0, rough=0.2, emit='#FFB020', strength=0.5)
        M.add('flame', '#FFB347', emit='#FF8A1A', strength=6)
        M.add('water', '#3FB7E8', metal=0.3, rough=0.05, emit='#2A8FD0', strength=0.4)
        B = Builder(M)
        col = B.collider
        if lv == 0:   # Tent + campfire
            hw, d, h = 1.6, 1.5, 2.3
            vs = [(-hw, 0, -d), (hw, 0, -d), (hw, h, 0), (-hw, h, 0), (hw, 0, d), (-hw, 0, d)]
            B.faces(B.a('canvas'), vs, [[0, 1, 2, 3], [4, 5, 3, 2]])
            B.faces(B.a('stripe'), [(hw, 0, -d), (hw, 0, d), (hw, h, 0)], [[0, 1, 2]])
            B.faces(B.a('dark'), [(-hw, 0, -d * 0.55), (-hw, 0, d * 0.55), (-hw, h * 0.55, 0)], [[0, 2, 1]])
            B.box(0, h + 0.02, 0, 2 * hw + 0.1, 0.06, 0.06, 'stripe')
            B.box(2.6, 0.12, -1.4, 0.7, 0.24, 0.7, 'stone')
            B.billboard_cross(2.6, 0.24, -1.4, 0.55, 0.7, 'flame')
            B.box(-2.4, 0.3, 1.8, 0.6, 0.6, 0.6, 'wood')
            col(-hw, 0, -d, hw, h * 0.7, d)
        elif lv == 1:  # Wooden Shack
            B.box2(-1.9, 0, -1.4, 1.9, 2.5, 1.8, 'wood')
            B.box(0, 2.75, 0.18, 4.4, 0.08, 3.95, 'tin', pitch=-10)
            B.box(0.6, 0.95, -1.42, 0.9, 1.9, 0.06, 'dark')
            B.box(-1.0, 1.5, -1.42, 0.8, 0.7, 0.06, 'glass')
            B.box(2.5, 0.35, -1.6, 0.7, 0.7, 0.7, 'wood')
            col(-1.9, 0, -1.4, 1.9, 3.0, 1.8)
        elif lv == 2:  # Stone Hut
            B.cyl(0, 0, 0.4, 2.0, 2.8, 'stone', seg=14, smooth=False)
            B.cyl(0, 2.7, 0.4, 2.6, 2.4, 'thatch', seg=14, r_top=0.0, smooth=False)
            B.box(0, 1.0, -1.58, 0.95, 2.0, 0.3, 'dark')
            for a in (-50, 50):
                x, z = 2.0 * math.sin(math.radians(a)), 0.4 - 2.0 * math.cos(math.radians(a))
                B.box(x, 1.6, z, 0.55, 0.6, 0.2, 'glass', yaw=-a)
            col(-1.9, 0, -1.5, 1.9, 4.2, 2.3)
        elif lv == 3:  # Log Cabin
            B.box2(-2.6, 0, -1.6, 2.6, 3.0, 2.4, 'wood')
            for i in range(10):
                y = 0.15 + i * 0.3
                B.box(0, y, -1.62, 5.4, 0.08, 0.06, 'dark')
            _gable(B, -2.6, 2.6, -1.6, 2.4, 3.0, 5.0, 'roof', over=0.35)
            B.box(1.6, 4.6, 1.2, 0.7, 2.0, 0.7, 'stone')
            B.box(-0.4, 1.0, -1.64, 1.0, 2.0, 0.08, 'dark')
            _windows(B, 0.6, 2.4, 1.7, -1.6, 1, 'glass', w=1.0, h=0.9)
            _windows(B, -2.4, -1.2, 1.7, -1.6, 1, 'glass', w=0.9, h=0.9)
            B.box2(-2.9, 0, -2.6, 2.9, 0.16, -1.6, 'wood')
            for x in (-2.8, 2.8):
                B.box(x, 1.5, -2.5, 0.16, 3.0, 0.16, 'wood')
            col(-2.6, 0, -1.6, 2.6, 4.6, 2.4)
        elif lv == 4:  # Cliff Villa
            B.box2(-3.2, 0, -1.8, 3.2, 3.0, 2.8, 'white')
            B.box2(-3.3, 3.0, -1.9, 3.3, 3.2, 2.9, 'stone')
            B.box2(-2.6, 3.2, -0.4, 1.4, 5.8, 2.8, 'white')
            B.box2(-2.7, 5.8, -0.5, 1.5, 6.0, 2.9, 'stone')
            B.box2(-3.1, 0.5, -1.84, 3.1, 2.6, -1.8, 'glass')
            B.box2(-2.4, 3.8, -0.44, 1.2, 5.4, -0.4, 'glass')
            B.box2(1.6, 3.2, 0.0, 3.1, 3.35, 2.6, 'water')
            for x in (-3.25, 3.25):
                B.box(x, 3.65, 0.5, 0.06, 0.9, 4.6, 'glass')
            col(-3.2, 0, -1.8, 3.2, 3.2, 2.8)
            col(-2.6, 3.2, -0.4, 1.4, 6.0, 2.8)
        elif lv == 5:  # Mansion
            B.box2(-3.2, 0, -1.4, 3.2, 6.2, 3.0, 'white')
            B.box2(-3.3, 3.0, -1.5, 3.3, 3.2, 3.1, 'stone')
            # hipped roof
            vs = [(-3.5, 6.2, -1.7), (3.5, 6.2, -1.7), (3.5, 6.2, 3.3), (-3.5, 6.2, 3.3), (-1.6, 8.8, 0.8), (1.6, 8.8, 0.8)]
            B.faces(B.a('roof'), vs, [[0, 1, 5, 4], [1, 2, 5], [2, 3, 4, 5], [3, 0, 4]])
            for x in (-2.4, 2.4):
                B.box(x, 9.0, 1.6, 0.6, 1.6, 0.6, 'stone')
            # portico
            B.box2(-1.8, 0, -2.6, 1.8, 0.2, -1.4, 'marble')
            for x in (-1.6, -0.55, 0.55, 1.6):
                B.cyl(x, 0.2, -2.35, 0.2, 5.6, 'marble', seg=10)
            B.box2(-1.9, 5.8, -2.6, 1.9, 6.2, -1.4, 'marble')
            B.box(0, 1.2, -1.45, 1.1, 2.4, 0.08, 'dark')
            _windows(B, -3.0, -1.0, 1.7, -1.4, 2, 'glass', w=0.6, h=1.1)
            _windows(B, 1.0, 3.0, 1.7, -1.4, 2, 'glass', w=0.6, h=1.1)
            _windows(B, -3.0, 3.0, 4.7, -1.4, 5, 'glass', w=0.6, h=1.1)
            col(-3.2, 0, -1.4, 3.2, 7.5, 3.0)
        elif lv == 6:  # Golden Palace
            B.box2(-2.6, 0, -1.6, 2.6, 4.8, 2.6, 'white')
            B.box2(-2.7, 4.8, -1.7, 2.7, 5.1, 2.7, 'gold')
            B.cyl(0, 5.1, 0.5, 1.6, 1.4, 'white', seg=16)
            B.sphere(0, 6.5, 0.5, 1.9, 'gold', lon=16, lat=10, ry=2.3)
            B.cyl(0, 8.6, 0.5, 0.12, 1.6, 'gold', seg=6)
            B.sphere(0, 10.3, 0.5, 0.25, 'gold', lon=8, lat=6)
            for (x, z) in ((-3.0, -2.0), (3.0, -2.0), (-3.0, 3.0), (3.0, 3.0)):
                B.cyl(x, 0, z, 0.55, 6.0, 'white', seg=10)
                B.sphere(x, 6.6, z, 0.72, 'gold', lon=10, lat=8, ry=0.95)
                B.cyl(x, 7.4, z, 0.06, 0.8, 'gold', seg=5)
            B.box(0, 1.4, -1.64, 1.4, 2.8, 0.1, 'gold')
            _windows(B, -2.4, -1.0, 2.8, -1.6, 1, 'glass', w=0.7, h=1.4)
            _windows(B, 1.0, 2.4, 2.8, -1.6, 1, 'glass', w=0.7, h=1.4)
            col(-2.6, 0, -1.6, 2.6, 8.0, 2.6)
            for (x, z) in ((-3.0, -2.0), (3.0, -2.0), (-3.0, 3.0), (3.0, 3.0)):
                col(x - 0.55, 0, z - 0.55, x + 0.55, 7.0, z + 0.55)
        else:          # Temple of the Gods
            B.box2(-3.4, 0, -2.4, 3.4, 0.25, 3.2, 'marble')
            B.box2(-3.1, 0.25, -2.1, 3.1, 0.5, 2.9, 'marble')
            cols = [(x, z) for x in (-2.7, -1.35, 0.0, 1.35, 2.7) for z in (-1.8, 2.6)] + [(x, z) for x in (-2.7, 2.7) for z in (-0.3, 1.1)]
            for (x, z) in cols:
                B.cyl(x, 0.5, z, 0.26, 5.4, 'marble', seg=12)
                B.box(x, 5.95, z, 0.7, 0.2, 0.7, 'gold')
            B.box2(-1.8, 0.5, -0.6, 1.8, 5.0, 2.0, 'marble')
            B.box(0, 2.0, -0.62, 1.3, 3.0, 0.08, 'gold')
            B.box2(-3.2, 6.05, -2.2, 3.2, 6.65, 3.0, 'marble')
            B.box2(-3.25, 6.65, -2.25, 3.25, 6.8, 3.05, 'gold')
            _gable(B, -3.2, 3.2, -2.2, 3.0, 6.8, 8.6, 'marble', over=0.1)
            # the eternal flame + a floating halo
            B.cyl(0, 8.5, 0.4, 0.5, 0.5, 'gold', seg=10)
            B.billboard_cross(0, 9.0, 0.4, 1.2, 1.8, 'flame', n=3)
            B.ring(0, 10.9, 0.4, 1.3, 1.5, 0.1, 'gold', seg=28)
            col(-1.8, 0.5, -0.6, 1.8, 6.8, 2.0)
            col(-3.4, 0, -2.4, 3.4, 0.5, 3.2)
            col(-3.2, 6.05, -2.2, 3.2, 8.0, 3.0)
            for (x, z) in cols:
                col(x - 0.26, 0.5, z - 0.26, x + 0.26, 6.05, z + 0.26)
        B.emit(f'house{lv}')
        finish(f'house_{lv}')




def build_guards():
    """home defences (local plot frame, -z = the cliff side where raiders come from): barricade, spike trap, cannon"""
    hz = (L.PLOT_OUT - L.PLOT_IN) / 2
    # 1 barricade: crossed spiked logs along the bridge edge
    M = scene()
    M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.0)
    M.add('iron', '#5d6168', metal=0.8, rough=0.4)
    B = Builder(M)
    for x in (-2.4, -1.2, 1.2, 2.4):
        B.box(x, 0.55, -hz + 0.5, 0.18, 1.3, 0.18, 'wood', pitch=35)
        B.box(x, 0.55, -hz + 0.5, 0.18, 1.3, 0.18, 'wood', pitch=-35)
        B.box(x, 1.05, -hz + 0.05, 0.08, 0.08, 0.4, 'iron')
    B.box(0, 0.5, -hz + 0.5, 5.2, 0.16, 0.16, 'wood')
    B.emit('guard1')
    finish('guard_1')
    # 2 spike trap: a plate of iron spikes on the path in
    M = scene()
    M.add('iron', '#8a8f96', metal=0.9, rough=0.3)
    M.add('dark', '#2b2a2a', rough=0.7)
    M.add('red', '#C0281E', emit='#FF2A1A', strength=1.2)
    B = Builder(M)
    B.box(0, 0.04, -hz + 1.0, 4.4, 0.08, 1.4, 'dark')
    for i in range(9):
        for j in range(3):
            B.cyl(-2.0 + i * 0.5, 0.08, -hz + 0.55 + j * 0.45, 0.07, 0.45, 'iron', seg=5, r_top=0.0, smooth=False)
    for x in (-2.25, 2.25):
        B.box(x, 0.1, -hz + 1.0, 0.1, 0.06, 1.4, 'red')
    B.emit('guard2')
    finish('guard_2')
    # 3 cannon: a bronze barrel on a carriage, aimed at the bridge
    M = scene()
    M.add('bronze', '#B07A3A', metal=0.9, rough=0.35)
    M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.0)
    M.add('iron', '#3c3f44', metal=0.8, rough=0.4)
    B = Builder(M)
    for x in (-2.2, 2.2):
        cx, cz = x, -hz + 1.6
        B.box(cx, 0.35, cz, 0.9, 0.5, 1.4, 'wood')
        for sx in (-0.5, 0.5):
            B.cyl(cx + sx, 0.0, cz, 0.38, 0.12, 'iron', seg=12)
        # barrel tilted towards -z
        B.box(cx, 0.85, cz - 0.3, 0.5, 0.5, 1.9, 'bronze', pitch=-8)
        B.box(cx, 0.85, cz - 1.25, 0.6, 0.6, 0.15, 'iron', pitch=-8)
    objs = B.emit('guard3')
    finish('guard_3')


def build_rubble():
    """rubble at the foot of a damaged home (local plot frame)"""
    print('rubble')
    M = scene()
    M.add('stone', '#ffffff', rough=0.9, tex=tpath('podium.jpg'), tile=1.0)
    M.add('wood', '#ffffff', rough=0.8, tex=tpath('chest_wood.jpg'), tile=1.0)
    B = Builder(M)
    for i in range(18):
        x = (L._hash1(i, 601) - 0.5) * 5.6
        z = (L._hash1(i, 602) - 0.5) * 4.0
        sz = 0.25 + L._hash1(i, 603) * 0.5
        B.box(x, sz / 2, z, sz * 1.3, sz, sz, 'stone' if i % 3 else 'wood', yaw=L._hash1(i, 604) * 90, pitch=(L._hash1(i, 605) - 0.5) * 40)
    B.emit('rubble')
    finish('rubble')




def render_home_icons():
    """256 px icons of the eight homes + three defences (front view), and flat UI symbols"""
    from mathutils import Vector
    out = os.path.join(GODS, 'images')
    jobs = [(f'house_{i}', f'icon_house_{i}', (-1.0, 0.75, -1.5)) for i in range(8)] + [(f'guard_{i}', f'icon_guard_{i}', (-0.9, 1.1, -1.4)) for i in (1, 2, 3)]
    for model, icon, eye in jobs:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, model + '.glb'))
        for o in bpy.data.objects:
            if 'collider' in o.name:
                o.hide_render = True
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.3
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.8, 0.2, -2.4)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        cam.data.type = 'ORTHO'
        sc.collection.objects.link(cam)
        sc.camera = cam
        pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' and 'collider' not in o.name for v in o.data.vertices]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = (lo + hi) / 2
        d = Vector(C.to_b(eye)).normalized()
        cam.location = ctr + d * 30
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = (hi - lo).length * 0.92
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 16
        sc.render.film_transparent = True
        sc.render.resolution_x = sc.render.resolution_y = 256
        sc.render.filepath = os.path.join(out, f'{icon}.png')
        bpy.ops.render.render(write_still=True)
    # flat symbols (drawn, so they never depend on a font having the glyph)
    def canvas():
        im = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)
    gold, dark, white = (255, 210, 80, 255), (40, 24, 0, 255), (255, 255, 255, 255)
    im, d = canvas()  # crossed swords
    for sgn in (1, -1):
        cx = 128
        pts = [(cx - sgn * 90, 200), (cx - sgn * 78, 212), (cx + sgn * 92, 46), (cx + sgn * 100, 30), (cx + sgn * 84, 36)]
        d.line([(cx - sgn * 84, 206), (cx + sgn * 92, 40)], fill=(225, 230, 240, 255), width=22)
        d.line([(cx - sgn * 100, 170), (cx - sgn * 56, 214)], fill=gold, width=18)
        d.ellipse([cx - sgn * 96 - 14, 210 - 14, cx - sgn * 96 + 14, 210 + 14], fill=gold)
    im.save(os.path.join(out, 'icon_raid.png'))
    im, d = canvas()  # shield
    d.polygon([(128, 18), (226, 52), (214, 150), (128, 238), (42, 150), (30, 52)], fill=(70, 130, 210, 255), outline=gold)
    d.polygon([(128, 40), (204, 66), (194, 146), (128, 214), (62, 146), (52, 66)], outline=gold)
    d.line([(128, 40), (128, 214)], fill=gold, width=10)
    d.line([(52, 100), (204, 100)], fill=gold, width=10)
    im.save(os.path.join(out, 'icon_shield.png'))
    im, d = canvas()  # up arrow (upgrade)
    d.polygon([(128, 20), (230, 130), (170, 130), (170, 236), (86, 236), (86, 130), (26, 130)], fill=(80, 220, 120, 255), outline=(20, 90, 40, 255))
    im.save(os.path.join(out, 'icon_up.png'))
    im, d = canvas()  # repair hammer
    d.line([(70, 220), (170, 90)], fill=(150, 100, 60, 255), width=26)
    d.polygon([(120, 40), (230, 120), (200, 160), (90, 80)], fill=(180, 190, 200, 255), outline=(80, 80, 90, 255))
    im.save(os.path.join(out, 'icon_repair.png'))
    im, d = canvas()  # boot
    d.polygon([(70, 30), (140, 30), (140, 150), (220, 180), (226, 226), (60, 226)], fill=(150, 90, 50, 255), outline=(60, 30, 10, 255))
    d.rectangle([60, 206, 226, 226], fill=(60, 30, 10, 255))
    im.save(os.path.join(out, 'icon_boot.png'))
    im, d = canvas()  # heart (condition)
    d.ellipse([28, 40, 132, 144], fill=(240, 70, 80, 255))
    d.ellipse([124, 40, 228, 144], fill=(240, 70, 80, 255))
    d.polygon([(34, 112), (222, 112), (128, 230)], fill=(240, 70, 80, 255))
    im.save(os.path.join(out, 'icon_heart.png'))
    im, d = canvas()  # lift (rope + arrow up)
    d.line([(128, 10), (128, 246)], fill=(184, 146, 90, 255), width=12)
    d.polygon([(128, 30), (200, 110), (56, 110)], fill=gold)
    d.rectangle([80, 150, 176, 200], fill=(140, 90, 50, 255))
    im.save(os.path.join(out, 'icon_lift.png'))
    im, d = canvas()  # globe (language)
    d.ellipse([24, 24, 232, 232], outline=white, width=14)
    d.ellipse([84, 24, 172, 232], outline=white, width=10)
    d.line([(24, 128), (232, 128)], fill=white, width=10)
    d.line([(44, 76), (212, 76)], fill=white, width=8)
    d.line([(44, 180), (212, 180)], fill=white, width=8)
    im.save(os.path.join(out, 'icon_lang.png'))


PARTS = {'homeicons': render_home_icons, 'trees': build_trees, 'fog': build_fog, 'guards': build_guards, 'rubble': build_rubble, 'cliff': build_cliff, 'holds': build_holds, 'plot': build_plot, 'sign': build_sale_sign, 'lift': build_lift, 'houses': build_houses, 'ramp': build_ramp, 'altar': build_altar, 'arrow': build_arrow, 'howto': render_howto, 'tools': build_tools, 'icons': render_icons, 'keys': make_key_icon, 'chest': build_chest, 'terrain': build_terrain, 'veins': build_veins, 'tower': build_tower, 'god': build_god, 'bags': build_bags, 'fx': build_fx}

if __name__ == '__main__':
    want = sys.argv[1:] or list(PARTS)
    L.write_ts()
    if 'veins' not in want and not os.path.exists(tpath('coin.png')):
        tex_coin()
    for p in want:
        PARTS[p]()
    rp = os.path.join(HERE, 'report.json')
    old = json.load(open(rp)) if os.path.exists(rp) else {}
    old.update(REPORT)
    json.dump(old, open(rp, 'w'), indent=1)
    print('total tris', sum(v['tris'] for v in old.values()))
