"""
WOW BUILDING BREAKER — every model for the estate (-29,130). Run: python3 gods/blender/build_smash.py [part ...]
  plaza.glb          paved temple-town plaza, the arena ring, sakura, lanterns, houses, shrine, pond, gate
  walls.glb          sealed box: painted far city + snowy mountain on every edge, sky ceiling (single-sided, inward)
  b{t}_{k}.glb       floor k of building type t (origin = floor bottom centre), five types
  debris_{m}.glb     a broken chunk per material
  sword_{0..4}.glb   the blade in the player's hand (grip at origin, blade along +y)
  slash.glb spark.glb dust.glb
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
GODS = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(GODS, '..'))
sys.path.insert(0, os.path.join(REPO, 'blender'))
sys.path.insert(0, HERE)
import bpy  # noqa
import common as C  # noqa
from common import Mats, Builder, export, tri_count  # noqa
import sky_layout as L  # noqa
from scipy.ndimage import zoom as nd_zoom, gaussian_filter  # noqa

C.TEX_DIR = os.path.join(HERE, 'textures')
C.MODELS = os.path.join(GODS, 'models')
IMAGES = os.path.join(GODS, 'images')
os.makedirs(C.TEX_DIR, exist_ok=True)
REPORT = {}
BUILDINGS = []   # filled by build_buildings: per type, list of floor heights (written to src/buildings.ts)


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


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise2(h, w, cell, seed):
    rng = np.random.default_rng(seed)
    gh_, gw = max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)
    g = rng.random((gh_, gw))
    z = nd_zoom(g, (h / (gh_ - 3), w / (gw - 3)), order=3)
    return np.clip(z[:h, :w], 0, 1)


def fbm2(h, w, cell, seed, o=4):
    t = np.zeros((h, w))
    amp, n = 0.5, 0
    for k in range(o):
        t += amp * noise2(h, w, max(2, cell / (2 ** k)), seed + k * 13)
        n += amp
        amp *= 0.5
    return t / n


def tileable(t):
    n = t.shape[0]
    w = np.minimum(np.arange(n), n - np.arange(n)) / (n / 2)
    wx, wy = np.meshgrid(w, w)
    r = np.roll(np.roll(t, n // 2, 0), n // 2, 1)
    k = np.minimum(wx, wy) ** 0.5
    return t * k + r * (1 - k)


def save_tex(name, arr, q=88):
    out = tpath(name)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(out, quality=q)
    return out


def unlit(M, name, tex):
    M.add(name, '#ffffff', rough=1.0, tex=tex, emit_tex=True, strength=1.0)
    m = M.m[name]
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    for lk in list(nt.links):
        if lk.to_socket == bsdf.inputs['Base Color']:
            nt.links.remove(lk)
    bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
    bsdf.inputs['Specular IOR Level'].default_value = 0.0
    M.tile[name] = None
    return name


# ───────────────────────── textures (photo-ish, procedural, tileable) ─────────────────────────
def tex_pavement():
    n = 512
    a = tileable(fbm2(n, n, 60, 1))
    b = tileable(fbm2(n, n, 8, 2))
    base = np.array((0.60, 0.58, 0.55))[None, None, :] * (0.82 + 0.25 * a[..., None]) * (0.9 + 0.15 * b[..., None])
    rng = np.random.default_rng(3)
    k = 4                                    # 4 x 4 slabs per tile
    s = n // k
    for i in range(k):
        for j in range(k):
            base[i * s:(i + 1) * s, j * s:(j + 1) * s] *= 0.9 + 0.18 * rng.random()
    for i in range(k + 1):
        base[max(0, i * s - 2):i * s + 2, :] *= 0.55
        base[:, max(0, i * s - 2):i * s + 2] *= 0.55
    return save_tex('pave.jpg', base)


def tex_grass():
    n = 512
    a = tileable(fbm2(n, n, 40, 11))
    b = tileable(fbm2(n, n, 4, 12))
    g = np.array((0.30, 0.48, 0.18))[None, None, :] * (0.75 + 0.35 * a[..., None]) * (0.85 + 0.3 * b[..., None])
    return save_tex('grass.jpg', g)


def tex_plaster():
    n = 256
    a = tileable(fbm2(n, n, 30, 21))
    b = tileable(fbm2(n, n, 3, 22))
    p = np.array((0.93, 0.91, 0.86))[None, None, :] * (0.9 + 0.1 * a[..., None]) * (0.95 + 0.07 * b[..., None])
    return save_tex('plaster.jpg', p)


def tex_wood():
    n = 256
    a = tileable(fbm2(n, n, 40, 31))
    yy, xx = np.mgrid[0:n, 0:n] / n
    grain = 0.5 + 0.5 * np.sin((xx * 40 + a * 6) * 2 * np.pi / 4)
    w = np.array((0.42, 0.26, 0.15))[None, None, :] * (0.75 + 0.35 * grain[..., None])
    return save_tex('wood.jpg', w)


def tex_tile():
    """dark clay roof tiles in rows"""
    n = 256
    a = tileable(fbm2(n, n, 20, 41))
    yy, xx = np.mgrid[0:n, 0:n]
    row = (yy // 16) % 2
    cx = ((xx + row * 8) % 16) / 16
    bump = 0.65 + 0.35 * np.sin(cx * np.pi)
    edge = (yy % 16) < 2
    t = np.array((0.24, 0.26, 0.29))[None, None, :] * (bump[..., None] * (0.85 + 0.25 * a[..., None]))
    t[edge] *= 0.5
    return save_tex('rooftile.jpg', t)


def tex_brick():
    n = 256
    a = tileable(fbm2(n, n, 16, 51))
    yy, xx = np.mgrid[0:n, 0:n]
    rh, rw = 16, 32
    row = yy // rh
    off = (row % 2) * (rw // 2)
    rng = np.random.default_rng(5)
    shade = rng.random((n // rh + 1, n // rw + 2))
    col = np.array((0.55, 0.25, 0.17))[None, None, :] * (0.8 + 0.35 * shade[row, (xx + off) // rw][..., None]) * (0.85 + 0.25 * a[..., None])
    mortar = ((yy % rh) < 2) | (((xx + off) % rw) < 2)
    col[mortar] = np.array((0.72, 0.70, 0.66))
    return save_tex('brick.jpg', col)


def tex_stone():
    n = 256
    a = tileable(fbm2(n, n, 24, 61))
    b = tileable(fbm2(n, n, 4, 62))
    yy, xx = np.mgrid[0:n, 0:n]
    rh = 32
    row = yy // rh
    off = (row % 2) * 24
    rng = np.random.default_rng(6)
    shade = rng.random((n // rh + 1, n // 48 + 3))
    col = np.array((0.58, 0.55, 0.50))[None, None, :] * (0.78 + 0.3 * shade[row, (xx + off) // 48][..., None]) * (0.85 + 0.2 * a[..., None]) * (0.92 + 0.12 * b[..., None])
    joint = ((yy % rh) < 3) | (((xx + off) % 48) < 3)
    col[joint] *= 0.5
    return save_tex('stone.jpg', col)


def tex_concrete():
    n = 256
    a = tileable(fbm2(n, n, 30, 71))
    b = tileable(fbm2(n, n, 3, 72))
    return save_tex('concrete.jpg', np.array((0.68, 0.67, 0.65))[None, None, :] * (0.85 + 0.2 * a[..., None]) * (0.93 + 0.1 * b[..., None]))


def tex_bark():
    n = 128
    a = tileable(fbm2(n, n, 6, 81))
    yy, xx = np.mgrid[0:n, 0:n] / n
    s = 0.5 + 0.5 * np.sin((xx * 9 + a * 2) * 2 * np.pi)
    return save_tex('bark.jpg', np.array((0.25, 0.17, 0.13))[None, None, :] * (0.7 + 0.4 * s[..., None]))


def tex_petals():
    n = 256
    r = np.random.default_rng(93)
    g = tileable(fbm2(n, n, 30, 94))
    c = np.array((0.90, 0.66, 0.74))[None, None, :] * (0.8 + 0.3 * g[..., None])
    dots = r.random((n, n))
    p = gaussian_filter((dots > 0.985).astype(float), 1.1, mode='wrap')
    p = np.clip(p * 6, 0, 1)[..., None]
    c = c * (1 - p) + np.array((1.0, 0.80, 0.87))[None, None, :] * p
    return save_tex('petals.jpg', c)


def tex_blossom():
    n = 256
    a = tileable(fbm2(n, n, 10, 91))
    b = tileable(fbm2(n, n, 2.5, 92))
    pink = np.array((0.98, 0.74, 0.84))[None, None, :] * (0.85 + 0.2 * a[..., None])
    white = np.array((1.0, 0.92, 0.95))
    k = smoothstep(0.55, 0.75, b)[..., None]
    c = pink * (1 - k) + white * k
    d = smoothstep(0.2, 0.32, a)[..., None]
    c = c * (0.75 + 0.25 * d)
    return save_tex('blossom.jpg', c)


def bake_backdrop():
    """the far world on the walls (v = y / WALL_TOP, u tiles every 96 m): sky, a snowy cone mountain, low hills with
    sakura, a dense far city. Opaque."""
    W, H = 2048, 1024
    T = L.WALL_TOP
    ys = T * (1 - (np.arange(H) + 0.5) / H)
    Y = np.repeat(ys[:, None], W, 1)
    u = np.arange(W) / W
    sky_lo, sky_hi = np.array((0.80, 0.89, 0.97)), np.array((0.33, 0.58, 0.92))
    t = np.clip((Y - 6) / (T - 6), 0, 1)[..., None] ** 0.75
    img = sky_lo * (1 - t) + sky_hi * t
    tex = fbm2(H, W, 50, 5)
    tex2 = fbm2(H, W, 10, 7)
    # a big snowy cone (twice around the box) + a far range
    def cone(cx, h, w):
        d = np.abs(((u - cx + 0.5) % 1.0) - 0.5) * 96
        return np.maximum(0, h - d * (h / w)) + 0.6 * np.sin(u * 2 * np.pi * 37) * (d < w)
    far = 14 + 6 * (0.5 + 0.5 * np.sin(2 * np.pi * (3 * u + 0.2))) + 3 * np.sin(2 * np.pi * (7 * u))
    prof = np.maximum.reduce([far, cone(0.25, 46, 40), cone(0.72, 38, 34)])
    inside = Y <= prof[None, :]
    sm = gaussian_filter(np.concatenate([prof, prof, prof]), 18)[W:2 * W]
    lit = np.clip(0.85 - np.gradient(sm) * W / 96 * 0.5, 0.55, 1.1)[None, :] * (0.9 + 0.15 * tex)
    rock = np.array((0.46, 0.52, 0.62))[None, None, :] * lit[..., None]
    snowline = prof[None, :] - (6 + 10 * tex)
    snow = np.array((0.95, 0.97, 1.0))[None, None, :] * np.clip(lit * 1.02, 0.7, 1.05)[..., None]
    c = np.where((Y > snowline)[..., None] & (Y > 22)[..., None], snow, rock)
    c = c * 0.62 + img * 0.38                       # haze
    img[inside] = c[inside]
    # sakura hills
    hills = 9 + 2.5 * np.sin(2 * np.pi * (2 * u + 0.4)) + 1.5 * np.sin(2 * np.pi * (5 * u + 0.1)) + 0.8 * tex2[0]
    hin = Y <= hills[None, :]
    hc = np.where((tex2 > 0.52)[..., None], np.array((0.93, 0.70, 0.80))[None, None, :], np.array((0.30, 0.44, 0.30))[None, None, :])
    hc = hc * (0.85 + 0.2 * tex[..., None]) * 0.85 + img * 0.15
    img[hin] = hc[hin]
    # the far city: rows of boxes with lit windows
    rng = np.random.default_rng(9)
    x = 0
    while x < W:
        w = int(14 + rng.random() * 40)
        h = 3 + rng.random() ** 2 * 13
        col = np.array((0.52, 0.58, 0.68)) * (0.75 + 0.35 * rng.random())
        x1 = min(W, x + w)
        rows = ys <= h
        block = np.zeros((rows.sum(), x1 - x, 3)) + col
        # windows
        rr = np.arange(rows.sum())
        cc = np.arange(x1 - x)
        win = ((rr[:, None] % 6) < 3) & ((cc[None, :] % 5) < 2) & (rr[:, None] > 2)
        block[win] = block[win] * 0.7 + np.array((0.95, 0.95, 0.85)) * 0.3
        img[rows, x:x1] = block * 0.8 + img[rows, x:x1] * 0.2
        x = x1 + int(rng.random() * 4)
    return save_tex('backdrop.jpg', img, 90)


def bake_sky():
    W, H = 640, 896
    c = fbm2(H, W, 140, 61)
    d = fbm2(H, W, 30, 63)
    cl = smoothstep(0.55, 0.8, c * 0.75 + d * 0.25)
    sky = np.array((0.33, 0.58, 0.92))
    img = sky[None, None, :] * (1 - cl[..., None] * 0.7) + np.array((0.97, 0.98, 1.0))[None, None, :] * cl[..., None] * 0.7
    return save_tex('sky.jpg', img, 90)


def common_mats(M):
    """the shared material set for buildings and the plaza"""
    M.add('pave', '#ffffff', rough=0.9, tex=tex_pavement(), tile=4.0)
    M.add('grass', '#ffffff', rough=0.95, tex=tex_grass(), tile=4.0)
    M.add('plaster', '#ffffff', rough=0.9, tex=tex_plaster(), tile=3.0)
    M.add('wood', '#ffffff', rough=0.75, tex=tex_wood(), tile=2.0)
    M.add('rooftile', '#ffffff', rough=0.6, tex=tex_tile(), tile=1.6)
    M.add('brick', '#ffffff', rough=0.9, tex=tex_brick(), tile=2.4)
    M.add('stone', '#ffffff', rough=0.9, tex=tex_stone(), tile=3.0)
    M.add('concrete', '#ffffff', rough=0.85, tex=tex_concrete(), tile=3.0)
    M.add('bark', '#ffffff', rough=0.95, tex=tex_bark(), tile=1.0)
    M.add('blossom', '#ffffff', rough=0.9, tex=tex_blossom(), tile=1.5)
    M.add('blossom2', '#E8A8BC', rough=0.9, tex=tex_blossom(), tile=1.2)
    M.add('petals', '#ffffff', rough=1.0, tex=tex_petals(), tile=3.0)
    M.add('red', '#B8281E', rough=0.45, metal=0.05)
    M.add('darkwood', '#3A2418', rough=0.7)
    M.add('gold', '#D4A63A', rough=0.3, metal=0.9)
    M.add('copper', '#4E9A86', rough=0.5, metal=0.4)
    M.add('glass', '#24445E', rough=0.05, metal=0.8)
    M.add('steel', '#7A828C', rough=0.35, metal=0.85)
    M.add('window', '#FFE4A0', emit='#FFD27A', strength=1.4)
    M.add('paper', '#F4EEDC', emit='#FFF2D0', strength=0.4)
    M.add('water', '#1F5E7A', rough=0.05, metal=0.3)
    M.add('dark', '#1C1E22', rough=0.8)


# ───────────────────────── shape helpers ─────────────────────────
def frustum(B, x, y, z, w0, d0, w1, d1, h, m):
    """a box tapering from w0 x d0 (bottom) to w1 x d1 (top)"""
    vs = [(x - w0 / 2, y, z - d0 / 2), (x + w0 / 2, y, z - d0 / 2), (x + w0 / 2, y, z + d0 / 2), (x - w0 / 2, y, z + d0 / 2),
          (x - w1 / 2, y + h, z - d1 / 2), (x + w1 / 2, y + h, z - d1 / 2), (x + w1 / 2, y + h, z + d1 / 2), (x - w1 / 2, y + h, z + d1 / 2)]
    fs = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    B.faces(B.a(m), vs, fs)


def eave_roof(B, y, w, overhang, rise, m, under='darkwood', lift=0.35, segs=4):
    """a temple roof: hipped, flared, corners turned up. y = base of the roof, w = the wall width"""
    W = w / 2 + overhang
    rings = []
    for k in range(segs + 1):
        t = k / segs
        hw = W * (1 - t) + (w / 2 * 0.55) * t
        yy = y + rise * (t ** 0.7)
        rings.append((hw, yy))
    vs, fs = [], []
    npts = 4 * 6
    for (hw, yy) in rings:
        for side in range(4):
            for q in range(6):
                s = -1 + 2 * q / 6
                px, pz = [(s * hw, -hw), (hw, s * hw), (-s * hw, hw), (-hw, -s * hw)][side]
                corner = abs(s) ** 6 if q else 1.0
                vs.append((px, yy + lift * corner * (1 if yy == rings[0][1] else 0.4), pz))
    for k in range(segs):
        for i in range(npts):
            a0, a1 = k * npts + i, k * npts + (i + 1) % npts
            fs.append([a0, a1, a1 + npts, a0 + npts])
    top = len(vs)
    hw, yy = rings[-1]
    vs.append((0, yy + 0.1, 0))
    for i in range(npts):
        fs.append([segs * npts + i, segs * npts + (i + 1) % npts, top])
    B.faces(B.a(m), vs, fs, smooth=True)
    # the underside
    us = [(-W, y + 0.02, -W), (W, y + 0.02, -W), (W, y + 0.02, W), (-W, y + 0.02, W)]
    B.faces(B.a(under), us, [[0, 1, 2, 3]])


def window_grid(B, x, y, z, w, h, face, nx_, ny_, m='glass', frame='steel', inset=0.04, fw=0.06):
    """a grid of windows on one face of a box (face: 'n','s','e','w'), x,y,z = face centre bottom"""
    cw, ch = w / nx_, h / ny_
    for i in range(nx_):
        for j in range(ny_):
            u = -w / 2 + (i + 0.5) * cw
            v = y + (j + 0.5) * ch
            gw, gh = cw - fw * 2, ch - fw * 2
            if face in ('n', 's'):
                zz = z + (inset if face == 'n' else -inset)
                B.box(x + u, v, zz, gw, gh, 0.02, m)
                B.box(x + u, v, zz + (0.01 if face == 'n' else -0.01), cw, fw, 0.03, frame)
            else:
                xx = x + (inset if face == 'e' else -inset)
                B.box(xx, v, z + u, 0.02, gh, gw, m)
                B.box(xx + (0.01 if face == 'e' else -0.01), v, z + u, 0.03, fw, cw, frame)


def four_faces(fn, x, z, w, d):
    fn('s', x, z - d / 2, w)
    fn('n', x, z + d / 2, w)
    fn('w', x - w / 2, z, d)
    fn('e', x + w / 2, z, d)


# ───────────────────────── the five buildings ─────────────────────────
def floor_pagoda(B, k, n):
    w = 9.0 - k * 0.65
    h = 3.6
    B.box2(-w / 2 * 0.86, 0, -w / 2 * 0.86, w / 2 * 0.86, h * 0.62, w / 2 * 0.86, 'plaster')
    # vermilion posts + rails
    c = w / 2 * 0.86
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box(sx * c, h * 0.31, sz * c, 0.32, h * 0.62, 0.32, 'red')
    for f in ('n', 's', 'e', 'w'):
        for q in (-1, 1):
            pos = q * c * 0.45
            if f in ('n', 's'):
                zz = c * (1 if f == 'n' else -1)
                B.box(pos, h * 0.31, zz, 0.2, h * 0.62, 0.22, 'red')
                B.box(0, h * 0.32, zz + (0.05 if f == 'n' else -0.05), c * 0.62, h * 0.36, 0.05, 'paper')
                B.box(0, h * 0.32, zz + (0.08 if f == 'n' else -0.08), c * 0.64, 0.06, 0.04, 'darkwood')
            else:
                xx = c * (1 if f == 'e' else -1)
                B.box(xx, h * 0.31, pos, 0.22, h * 0.62, 0.2, 'red')
                B.box(xx + (0.05 if f == 'e' else -0.05), h * 0.32, 0, 0.05, h * 0.36, c * 0.62, 'paper')
                B.box(xx + (0.08 if f == 'e' else -0.08), h * 0.32, 0, 0.04, 0.06, c * 0.64, 'darkwood')
    # balcony ring
    B.box2(-c - 0.4, h * 0.62, -c - 0.4, c + 0.4, h * 0.66, c + 0.4, 'darkwood')
    eave_roof(B, h * 0.66, w * 0.86, 1.4, h * 0.34 if k < n - 1 else 1.6, 'rooftile')
    if k == n - 1:     # the spire
        y = h * 0.66 + 1.6
        B.cyl(0, y, 0, 0.12, 3.4, 'gold', seg=8)
        for r in range(6):
            B.cyl(0, y + 0.5 + r * 0.42, 0, 0.42 - r * 0.04, 0.08, 'gold', seg=12)
        B.sphere(0, y + 3.5, 0, 0.22, 'gold', lon=10, lat=6)
    return h


def floor_apartment(B, k, n):
    w, h = 8.6, 3.0
    B.box2(-w / 2, 0, -w / 2, w / 2, h, w / 2, 'brick' if k > 0 else 'concrete')
    B.box2(-w / 2 - 0.05, h - 0.2, -w / 2 - 0.05, w / 2 + 0.05, h, w / 2 + 0.05, 'concrete')
    for f in ('n', 's', 'e', 'w'):
        if f in ('n', 's'):
            zz = (w / 2) * (1 if f == 'n' else -1)
            window_grid(B, 0, 0.8, zz, w * 0.85, 1.5, f, 3, 1, 'glass', 'concrete')
            if k > 0 and f == 's':     # balconies
                for i in (-1, 1):
                    B.box(i * w * 0.28, 0.35, zz - 0.55, 2.0, 0.12, 1.1, 'concrete')
                    B.box(i * w * 0.28, 0.75, zz - 1.08, 2.0, 0.7, 0.04, 'steel')
            if f == 'n' and k > 0:     # AC units
                B.box(w * 0.3, 0.5, zz + 0.25, 0.8, 0.55, 0.4, 'concrete')
        else:
            xx = (w / 2) * (1 if f == 'e' else -1)
            window_grid(B, xx, 0.8, 0, w * 0.85, 1.5, f, 3, 1, 'glass', 'concrete')
    if k == 0:
        B.box(0, 1.1, -w / 2 - 0.05, 1.4, 2.2, 0.1, 'glass')
        B.box(0, 2.4, -w / 2 - 0.6, 2.6, 0.12, 1.2, 'concrete')
    if k == n - 1:
        B.box2(-w / 2, h, -w / 2, w / 2, h + 0.6, -w / 2 + 0.25, 'brick')
        B.box2(-w / 2, h, w / 2 - 0.25, w / 2, h + 0.6, w / 2, 'brick')
        B.cyl(1.8, h, 1.5, 1.0, 2.2, 'steel', seg=12)
        B.box(-2.0, h + 0.6, -1.5, 1.4, 1.2, 1.4, 'concrete')
    return h


def floor_office(B, k, n):
    w, h = 8.0, 3.2
    B.box2(-w / 2, 0, -w / 2, w / 2, 0.45, w / 2, 'concrete')
    B.box2(-w / 2 + 0.1, 0.45, -w / 2 + 0.1, w / 2 - 0.1, h, w / 2 - 0.1, 'glass')
    for f in ('n', 's', 'e', 'w'):
        for i in range(9):
            u = -w / 2 + i * w / 8
            if f in ('n', 's'):
                zz = (w / 2 - 0.08) * (1 if f == 'n' else -1)
                B.box(u, h / 2 + 0.2, zz, 0.08, h - 0.4, 0.1, 'steel')
            else:
                xx = (w / 2 - 0.08) * (1 if f == 'e' else -1)
                B.box(xx, h / 2 + 0.2, u, 0.1, h - 0.4, 0.08, 'steel')
    # some lit offices inside
    for i in range(4):
        if (k + i) % 3 == 0:
            B.box(-w / 2 + 1.2 + i * 1.9, 1.6, -w / 2 + 0.5, 1.2, 1.4, 0.05, 'window')
    if k == n - 1:
        B.box2(-w / 2, h, -w / 2, w / 2, h + 0.4, w / 2, 'concrete')
        B.cyl(0, h + 0.4, 0, 1.6, 0.06, 'dark', seg=16)
        B.cyl(2.6, h + 0.4, 2.6, 0.08, 5.0, 'steel', seg=6)
        B.box(2.6, h + 5.5, 2.6, 0.18, 0.18, 0.18, 'window')
    return h


def floor_castle(B, k, n):
    w = 9.4 - k * 0.3
    h = 3.6
    B.box2(-w / 2, 0, -w / 2, w / 2, h, w / 2, 'stone')
    for f in ('n', 's', 'e', 'w'):
        for i in (-1, 0, 1):
            u = i * w * 0.3
            if f in ('n', 's'):
                zz = (w / 2 + 0.02) * (1 if f == 'n' else -1)
                B.box(u, h * 0.55, zz, 0.22, 0.9, 0.04, 'dark')
            else:
                xx = (w / 2 + 0.02) * (1 if f == 'e' else -1)
                B.box(xx, h * 0.55, u, 0.04, 0.9, 0.22, 'dark')
    B.box2(-w / 2 - 0.15, h - 0.3, -w / 2 - 0.15, w / 2 + 0.15, h, w / 2 + 0.15, 'stone')
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.cyl(sx * w / 2, 0, sz * w / 2, 0.7, h, 'stone', seg=10)
    if k == 0:
        B.box(0, 1.3, -w / 2 - 0.05, 1.6, 2.6, 0.1, 'darkwood')
    if k == n - 1:
        for i in range(-3, 4):
            for f in (-1, 1):
                B.box(i * w / 7, h + 0.4, f * (w / 2 - 0.2), 0.7, 0.8, 0.4, 'stone')
                B.box(f * (w / 2 - 0.2), h + 0.4, i * w / 7, 0.4, 0.8, 0.7, 'stone')
        for sx in (-1, 1):
            for sz in (-1, 1):
                B.cyl(sx * w / 2, h, sz * w / 2, 0.75, 0.6, 'stone', seg=10)
                B.cyl(sx * w / 2, h + 0.6, sz * w / 2, 0.85, 1.6, 'rooftile', seg=10, r_top=0.0)
        B.cyl(0, h, 0, 0.06, 3.0, 'darkwood', seg=6)
        B.box(0.5, h + 2.6, 0, 1.0, 0.6, 0.03, 'red')
    return h


def floor_clock(B, k, n):
    w = 7.2 if k < n - 2 else 6.4
    h = 3.4
    B.box2(-w / 2, 0, -w / 2, w / 2, h, w / 2, 'brick' if k % 2 else 'stone')
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box(sx * (w / 2 - 0.2), h / 2, sz * (w / 2 - 0.2), 0.5, h, 0.5, 'stone')
    B.box2(-w / 2 - 0.1, h - 0.25, -w / 2 - 0.1, w / 2 + 0.1, h, w / 2 + 0.1, 'stone')
    if k == n - 2:     # the clock faces
        for f in ('n', 's', 'e', 'w'):
            if f in ('n', 's'):
                zz = (w / 2 + 0.03) * (1 if f == 'n' else -1)
                B.cyl(0, 0, 0, 0, 0, 'dark') if False else None
                B.box(0, h / 2, zz, 2.4, 2.4, 0.05, 'paper')
                B.box(0, h / 2 + 0.45, zz + (0.04 if f == 'n' else -0.04), 0.08, 0.9, 0.02, 'dark')
                B.box(0.3, h / 2, zz + (0.04 if f == 'n' else -0.04), 0.6, 0.08, 0.02, 'dark')
                B.box(0, h / 2, zz + (0.02 if f == 'n' else -0.02), 2.6, 2.6, 0.04, 'gold')
            else:
                xx = (w / 2 + 0.03) * (1 if f == 'e' else -1)
                B.box(xx, h / 2, 0, 0.05, 2.4, 2.4, 'paper')
                B.box(xx + (0.04 if f == 'e' else -0.04), h / 2 + 0.45, 0, 0.02, 0.9, 0.08, 'dark')
                B.box(xx, h / 2, 0, 0.04, 2.6, 2.6, 'gold')
    else:
        for f in ('n', 's', 'e', 'w'):
            if f in ('n', 's'):
                zz = (w / 2 + 0.02) * (1 if f == 'n' else -1)
                B.box(0, h * 0.5, zz, 1.0, 1.6, 0.04, 'glass')
            else:
                xx = (w / 2 + 0.02) * (1 if f == 'e' else -1)
                B.box(xx, h * 0.5, 0, 0.04, 1.6, 1.0, 'glass')
    if k == n - 1:
        frustum(B, 0, h, 0, w + 0.4, w + 0.4, 0.3, 0.3, 6.0, 'copper')
        B.cyl(0, h + 6.0, 0, 0.08, 1.5, 'gold', seg=6)
        B.sphere(0, h + 7.6, 0, 0.18, 'gold', lon=8, lat=5)
    return h


TYPES = [  # name, floors, builder, debris material
    ('pagoda', 5, floor_pagoda, 'plaster'),
    ('apartment', 6, floor_apartment, 'brick'),
    ('office', 8, floor_office, 'glass'),
    ('castle', 5, floor_castle, 'stone'),
    ('clock', 7, floor_clock, 'brick'),
]


def build_buildings():
    print('buildings')
    out = []
    for t, (name, n, fn, deb) in enumerate(TYPES):
        hs = []
        for k in range(n):
            M = scene()
            common_mats(M)
            B = Builder(M)
            hs.append(fn(B, k, n))
            B.emit(f'b{t}_{k}')
            finish(f'b{t}_{k}')
        out.append({'name': name, 'floors': hs, 'debris': deb})
    src = '// generated by gods/blender/build_smash.py — do not edit by hand\nexport const BUILDINGS = ' + \
        __import__('json').dumps(out) + ' as const\n'
    open(os.path.join(GODS, 'src', 'buildings.ts'), 'w').write(src)


def build_debris():
    print('debris')
    rng = np.random.default_rng(4)
    for m in ('plaster', 'brick', 'glass', 'stone', 'rooftile', 'concrete', 'wood'):
        M = scene()
        common_mats(M)
        B = Builder(M)
        # a jagged chunk: a box with jittered corners
        vs = []
        for (x, y, z) in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            vs.append((x * (0.3 + rng.random() * 0.15), y * (0.18 + rng.random() * 0.12), z * (0.25 + rng.random() * 0.15)))
        fs = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        B.faces(B.a(m if m != 'glass' else 'glass'), vs, fs)
        if m == 'brick':
            B.box(0.32, 0.12, 0.0, 0.3, 0.14, 0.18, 'brick', yaw=20)
        B.emit('debris')
        finish(f'debris_{m}')


SWORDS = [  # name, main colour, glow (None = none), length, width, curve, second colour, style
    ('Bokken', '#B8915A', None, 0.95, 0.05, 0.05, '#3A2418', 'wood'),
    ('Frying Pan', '#2A2A30', None, 0.8, 0.0, 0.0, '#45454E', 'pan'),
    ('Poop on a Stick', '#7A4A22', None, 0.9, 0.0, 0.0, '#5A3418', 'poop'),
    ('Giant Fork', '#C8CED6', None, 1.1, 0.0, 0.0, '#3A3A40', 'fork'),
    ('Baseball Bat', '#C89A60', None, 1.0, 0.0, 0.0, '#2A2A30', 'bat'),
    ('Frozen Tuna', '#5A7A9A', None, 0.95, 0.0, 0.0, '#C8D8E8', 'fish'),
    ('Steel Katana', '#D8DDE2', None, 1.05, 0.045, 0.08, '#D4A63A', 'katana'),
    ('Spiked Club', '#7A5030', None, 1.0, 0.0, 0.0, '#B8BCC4', 'club'),
    ('Squeaky Hammer', '#E8302A', None, 0.9, 0.0, 0.0, '#FFD020', 'toyhammer'),
    ('Sledgehammer', '#4A4E55', None, 1.15, 0.0, 0.0, '#8A6A40', 'sledge'),
    ('Giant Lollipop', '#FF6AB0', '#FF4A9A', 1.0, 0.0, 0.0, '#FFFFFF', 'lollipop'),
    ('Frost Brand', '#D8F4FF', '#9FE8FF', 1.25, 0.08, 0.0, '#E8F4FF', 'crystal'),
    ('Sword of Fire', '#FF7A2A', '#FF5A10', 1.3, 0.08, 0.03, '#2A1E1E', 'flame'),
    ('Giant Green Fist', '#4CB040', None, 0.0, 0.0, 0.0, '#2E7A2A', 'fist'),
    ('Spiked Mace', '#6A6E76', None, 1.05, 0.0, 0.0, '#3A2418', 'mace'),
    ('Shadow Katana', '#3A2A5A', '#8A4AF0', 1.3, 0.05, 0.1, '#1A1A22', 'katana'),
    ('Plasma Blade', '#BFF8FF', '#30E0FF', 1.2, 0.0, 0.0, '#2A2E36', 'plasma'),
    ('Lightning Bolt', '#F4FBFF', '#7FD8FF', 1.5, 0.0, 0.0, '#2A3A5A', 'bolt'),
    ('Thunder Hammer', '#7A8AA8', '#58C8FF', 1.0, 0.0, 0.0, '#3A2A1A', 'thunder'),
    ('100 m Pencil', '#FFC820', None, 100.0, 0.0, 0.0, '#F2A6B4', 'pencil'),
    ('Dragon Fang', '#E8C060', '#FF9A2A', 1.35, 0.09, 0.12, '#8A2A20', 'serrated'),
    ('Golden Scythe', '#FFD84A', '#FFB020', 1.6, 0.0, 0.0, '#3A2418', 'scythe'),
    ('Heaven Splitter', '#E8FFF8', '#7CFFD8', 1.55, 0.14, 0.0, '#D4A63A', 'great'),
    ('Legend of WOW', '#FFD84A', '#FFB020', 1.65, 0.12, 0.05, '#FFFFFF', 'legend'),
    ('Blazing Dragon Tail', '#7A0E0A', None, 2.4, 0.0, 0.0, '#FFC030', 'dragontail'),
]


def disc_z(B, cx, cy, cz, r, th, m, seg=20, r_in=0.0):
    """a flat disc (or ring) facing +-z"""
    vs, fs = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for z in (cz - th / 2, cz + th / 2):
            vs.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z))
    for i in range(seg):
        j = (i + 1) % seg
        fs.append([i * 2, j * 2, j * 2 + 1, i * 2 + 1])
    fs.append([i * 2 for i in range(seg)])
    fs.append([i * 2 + 1 for i in range(seg)][::-1])
    B.faces(B.a(m), vs, fs)


def weapon_model(B, k):
    """every weapon is held at the origin and points along +y"""
    name, col, glow, ln, wd, curve, c2, style = SWORDS[k]
    if style == 'pan':
        B.cyl(0, -0.15, 0, 0.026, 0.5, 'wrap', seg=8)
        limb(B, (0, 0.33, 0), (0, 0.4, 0), 0.03, 0.05, 'blade', 8)
        disc_z(B, 0, 0.62, 0, 0.23, 0.05, 'blade', 24)
        disc_z(B, 0, 0.62, 0.028, 0.2, 0.01, 'guard', 24)
    elif style == 'fork':
        B.cyl(0, -0.2, 0, 0.03, 0.75, 'wrap', seg=8)
        B.box(0, 0.62, 0, 0.26, 0.1, 0.04, 'blade')
        for i in range(4):
            x = -0.105 + i * 0.07
            B.box(x, 0.86, 0, 0.03, 0.42, 0.03, 'blade')
            B.box(x, 1.08, 0, 0.018, 0.06, 0.018, 'blade')
    elif style == 'bat':
        B.cyl(0, -0.15, 0, 0.026, 0.25, 'guard', seg=8)
        B.cyl(0, 0.1, 0, 0.028, 0.85, 'blade', seg=10, r_top=0.065)
        B.sphere(0, 0.95, 0, 0.065, 'blade', lon=10, lat=5)
    elif style == 'fish':
        for sx in (-1, 1):
            limb(B, (0, 0.02, 0), (sx * 0.12, -0.12, 0), 0.03, 0.005, 'blade', 4)
        B.cyl(0, -0.02, 0, 0.025, 0.12, 'blade', seg=8)
        B.sphere(0, 0.5, 0, 0.11, 'blade', lon=12, lat=8, ry=0.42, rz=0.075)
        B.sphere(0, 0.55, 0.06, 0.07, 'guard', lon=10, lat=6, ry=0.3, rz=0.03)
        for sx in (-1, 1):
            B.sphere(sx * 0.07, 0.82, 0.03, 0.022, 'dark', lon=6, lat=4)
        B.box(0, 0.5, -0.09, 0.012, 0.16, 0.08, 'blade')
    elif style == 'club':
        B.cyl(0, -0.15, 0, 0.03, 1.05, 'blade', seg=10, r_top=0.09)
        r2 = np.random.default_rng(k)
        for i in range(14):
            yy = 0.45 + r2.random() * 0.45
            a = r2.random() * 2 * math.pi
            rr = 0.04 + 0.05 * (yy - 0.45) / 0.45
            B.octa(math.cos(a) * (rr + 0.02), yy, math.sin(a) * (rr + 0.02), 0.025, 0.06, 'guard')
    elif style == 'toyhammer':
        B.cyl(0, -0.15, 0, 0.03, 0.85, 'guard', seg=8)
        B.box(0, 0.78, 0, 0.42, 0.24, 0.24, 'blade')
        for sx in (-1, 1):
            B.box(sx * 0.23, 0.78, 0, 0.05, 0.27, 0.27, 'guard')
    elif style == 'sledge':
        B.cyl(0, -0.2, 0, 0.028, 1.15, 'guard', seg=8)
        B.box(0, 0.92, 0, 0.42, 0.17, 0.17, 'blade')
        B.box(0, 0.92, 0, 0.12, 0.2, 0.2, 'dark')
    elif style == 'lollipop':
        B.cyl(0, -0.15, 0, 0.018, 0.8, 'guard', seg=8)
        for i, rr in enumerate((0.26, 0.2, 0.14, 0.08)):
            disc_z(B, 0, 0.88, 0.0, rr, 0.06 + i * 0.004, 'blade' if i % 2 == 0 else 'guard', 24)
    elif style == 'fist':
        # a huge green fist around your hand: palm, four knuckles, a thumb, a torn purple cuff
        B.box(0, 0.02, 0.02, 0.32, 0.3, 0.3, 'blade')
        for i in range(4):
            B.box(-0.12 + i * 0.08, 0.2, 0.06, 0.075, 0.12, 0.2, 'blade')
            B.box(-0.12 + i * 0.08, 0.27, 0.06, 0.06, 0.03, 0.16, 'guard')
        B.box(0.17, 0.06, 0.1, 0.09, 0.18, 0.1, 'blade')
        B.cyl(0, -0.3, 0.02, 0.15, 0.2, 'cuff', seg=10, r_top=0.17)
    elif style == 'mace':
        B.cyl(0, -0.2, 0, 0.028, 0.95, 'guard', seg=8)
        B.sphere(0, 0.88, 0, 0.13, 'blade', lon=12, lat=8)
        for i in range(10):
            a = 2 * math.pi * i / 10
            for yy in (0.82, 0.94):
                B.octa(math.cos(a + yy * 3) * 0.14, yy, math.sin(a + yy * 3) * 0.14, 0.03, 0.08, 'blade')
        B.octa(0, 1.03, 0, 0.03, 0.12, 'blade')
    elif style == 'plasma':
        B.cyl(0, -0.2, 0, 0.032, 0.36, 'guard', seg=10)
        B.cyl(0, 0.14, 0, 0.038, 0.04, 'dark', seg=10)
        B.cyl(0, 0.18, 0, 0.026, ln, 'blade', seg=10)
        B.sphere(0, 0.18 + ln, 0, 0.026, 'blade', lon=8, lat=4)
    elif style == 'thunder':
        B.cyl(0, -0.2, 0, 0.03, 0.8, 'guard', seg=8)
        B.box(0, 0.72, 0, 0.36, 0.26, 0.24, 'blade')
        B.box(0, 0.72, 0.125, 0.12, 0.12, 0.02, 'glowgem')
        B.box(0, 0.72, -0.125, 0.12, 0.12, 0.02, 'glowgem')
    elif style == 'scythe':
        B.cyl(0, -0.25, 0, 0.026, ln, 'guard', seg=8)
        n = 10
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            a0, a1 = t0 * 2.2, t1 * 2.2
            p0 = (math.sin(a0) * 0.55, ln - 0.3 + math.cos(a0) * 0.18 - 0.18, 0)
            p1 = (math.sin(a1) * 0.55, ln - 0.3 + math.cos(a1) * 0.18 - 0.18, 0)
            limb(B, p0, p1, 0.06 * (1 - t0 * 0.8), 0.06 * (1 - t1 * 0.8), 'blade', 4)
    elif style == 'poop':
        B.cyl(0, -0.15, 0, 0.02, 0.6, 'guard', seg=8)
        for i, (rr, yy) in enumerate(((0.2, 0.52), (0.15, 0.66), (0.1, 0.78))):
            B.sphere(0, yy, 0, rr, 'blade', lon=14, lat=7, ry=rr * 0.55)
        B.octa(0, 0.9, 0, 0.05, 0.08, 'blade')
        for sx in (-1, 1):
            B.sphere(sx * 0.06, 0.66, 0.13, 0.035, 'white', lon=8, lat=5)
            B.sphere(sx * 0.06, 0.665, 0.16, 0.016, 'dark', lon=6, lat=4)
        B.box(0, 0.6, 0.18, 0.08, 0.015, 0.01, 'dark')
    elif style == 'bolt':
        B.cyl(0, -0.2, 0, 0.03, 0.34, 'guard', seg=8)
        pts = [(0, 0.12), (0.14, 0.42), (-0.06, 0.52), (0.16, 0.86), (-0.04, 0.98), (0.2, 1.42)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            limb(B, (x0, y0, 0), (x1, y1, 0), 0.05, 0.045, 'blade', 5)
            limb(B, (x0, y0, 0), (x1, y1, 0), 0.085, 0.075, 'aura', 6)
    elif style == 'pencil':
        # held at the eraser end: eraser, metal band, a long hexagonal yellow body, the sharpened wood and the graphite tip
        L0 = ln
        B.cyl(0, -0.35, 0, 0.16, 0.35, 'guard', seg=6)
        B.cyl(0, 0.0, 0, 0.17, 0.3, 'band', seg=12)
        B.cyl(0, 0.3, 0, 0.18, L0 - 1.6, 'blade', seg=6)
        for i in range(6):
            a = 2 * math.pi * (i + 0.5) / 6
            B.box(math.cos(a) * 0.155, 0.3 + (L0 - 1.6) / 2, math.sin(a) * 0.155, 0.02, L0 - 1.6, 0.02, 'blade2', yaw=-math.degrees(a))
        B.cyl(0, L0 - 1.3, 0, 0.18, 1.0, 'wood', seg=6, r_top=0.045)
        B.cyl(0, L0 - 0.3, 0, 0.045, 0.3, 'dark', seg=6, r_top=0.0)
    elif style == 'dragontail':
        # a long scaled tail curling up and back, a row of golden spikes, a blazing tip of fire
        r2 = np.random.default_rng(24)
        n = 16
        pts = []
        for i in range(n + 1):
            t = i / n
            a = t * 1.9
            pts.append((math.sin(a * 0.6) * 0.18, 0.1 + math.sin(a) * 1.3 + t * 0.5, -0.5 * (1 - math.cos(a)) * 0.8))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            r0, r1 = 0.16 * (1 - t0 * 0.8), 0.16 * (1 - t1 * 0.8)
            limb(B, pts[i], pts[i + 1], r0, r1, 'blade' if i % 2 == 0 else 'blade2', 8)
            # belly plates and spikes
            px, py, pz = pts[i]
            B.octa(px, py + 0.02, pz - r0 - 0.03, 0.06, 0.17 * (1 - t0 * 0.5), 'guard')
            for sx in (-1, 1):
                B.octa(px + sx * (r0 + 0.02), py, pz - r0 * 0.3, 0.03, 0.08 * (1 - t0 * 0.5), 'guard')
        B.cyl(0, -0.25, 0, 0.07, 0.35, 'wrap', seg=8)
        tx, ty, tz = pts[-1]
        B.octa(tx, ty + 0.12, tz, 0.08, 0.22, 'guard')
        for i in range(12):
            a = 2 * math.pi * i / 12
            rr = 0.06 + r2.random() * 0.12
            B.octa(tx + math.cos(a) * rr, ty + 0.1 + r2.random() * 0.25, tz + math.sin(a) * rr, 0.05, 0.18 + r2.random() * 0.2, 'fire')
        for i in range(14):
            t = 0.3 + i * 0.05
            j = int(t * n)
            px, py, pz = pts[j]
            B.octa(px + (r2.random() - 0.5) * 0.25, py + 0.18, pz + (r2.random() - 0.5) * 0.25, 0.06, 0.22 + 0.1 * t, 'fire')
            B.octa(px + (r2.random() - 0.5) * 0.12, py + 0.14, pz + (r2.random() - 0.5) * 0.12, 0.03, 0.12 + 0.06 * t, 'fire2')
        B.sphere(tx, ty + 0.2, tz, 0.13, 'fire2', lon=10, lat=6)
    else:
        sword_model(B, k)
        if style == 'flame':
            r2 = np.random.default_rng(11)
            for i in range(7):
                yy = 0.3 + i * (ln * 0.13)
                B.octa((r2.random() - 0.5) * 0.06, yy, 0, 0.04, 0.16, 'fire')


def sword_model(B, k):
    name, col, glow, ln, wd, curve, guard, style = SWORDS[k]
    th = 0.014 if style != 'great' else 0.022
    seg = 10
    # the blade: a curved, tapered ribbon along +y (curve bends it towards +z), edge profile by style
    left, right = [], []
    for i in range(seg + 1):
        t = i / seg
        y = 0.15 + ln * t
        z = curve * ln * (t ** 2)
        w = wd * (1 - 0.25 * t)
        if style in ('rapier',):
            w = wd * (1 - 0.7 * t)
        if style == 'leaf':
            w = wd * (0.7 + 0.6 * math.sin(math.pi * min(1, t * 1.1)))
        if style == 'serrated' and i % 2 == 1 and i < seg:
            w *= 1.35
        if style == 'flame':
            w *= 1 + 0.25 * math.sin(t * math.pi * 6)
        if style == 'crystal':
            w *= 0.75 + 0.5 * abs(math.sin(t * math.pi * 3))
        if style in ('wood', 'katana', 'sabre'):
            l, r = -w * 0.15, w * 0.85         # single edge
        else:
            l, r = -w / 2, w / 2
        left.append((l, y, z))
        right.append((r, y, z))
    tip = (0.0 if style not in ('katana', 'sabre', 'wood') else wd * 0.3, 0.15 + ln * 1.06, curve * ln * 1.12)
    vs, fs = [], []
    for i in range(seg + 1):
        (lx, y, z), (rx, _, _) = left[i], right[i]
        vs += [(lx, y, z), (rx, y, z - th), (rx, y, z + th), ((lx + rx) / 2, y, z - th * 1.6 if style != 'wood' else z - th), ((lx + rx) / 2, y, z + th * 1.6 if style != 'wood' else z + th)]
    # faces between consecutive rings: front (+z) and back (-z) halves
    for i in range(seg):
        a, b = i * 5, (i + 1) * 5
        fs += [[a + 0, b + 0, b + 4, a + 4], [a + 4, b + 4, b + 2, a + 2], [a + 2, b + 2, b + 1, a + 1], [a + 1, b + 1, b + 3, a + 3], [a + 3, b + 3, b + 0, a + 0]]
    ti = len(vs)
    vs.append(tip)
    a = seg * 5
    fs += [[a + 0, ti, a + 4], [a + 4, ti, a + 2], [a + 2, ti, a + 1], [a + 1, ti, a + 3], [a + 3, ti, a + 0]]
    fs.append([4, 2, 1, 3, 0][::-1])
    B.faces(B.a('blade'), vs, fs, smooth=style in ('katana', 'sabre', 'rapier'))
    # the guard, grip, pommel
    gw = {'great': 0.36, 'legend': 0.42, 'rapier': 0.24, 'katana': 0.11, 'wood': 0.0}.get(style, 0.22)
    if style in ('katana',):
        B.cyl(0, 0.12, 0, 0.065, 0.03, 'guard', seg=10)
    elif gw:
        B.box(0, 0.13, 0, gw, 0.04, 0.07, 'guard')
        if style in ('legend', 'great'):
            for sx in (-1, 1):
                B.box(sx * gw / 2, 0.16, 0, 0.06, 0.1, 0.06, 'guard')
    B.cyl(0, -0.16 if ln < 1.3 else -0.22, 0, 0.022, 0.28 if ln < 1.3 else 0.34, 'wrap', seg=8)
    B.sphere(0, -0.18 if ln < 1.3 else -0.24, 0, 0.035, 'guard', lon=8, lat=5)
    if style == 'legend':
        B.sphere(0, 0.18, 0.0, 0.05, 'glowgem', lon=8, lat=6)


def build_swords():
    print('swords')
    for k in [int(v) for v in os.environ.get('ONLY', '').split(',') if v] or range(len(SWORDS)):
        name, col, glow, ln, wd, curve, guard, style = SWORDS[k]
        M = scene()
        metal = style not in ('wood',)
        M.add('blade', col, metal=0.9 if metal and not glow else 0.3, rough=0.22 if metal else 0.7, emit=glow, strength=3.5 if glow else 0)
        M.add('guard', guard, metal=0.8, rough=0.35)
        M.add('wrap', '#2A1E3A' if k else '#6A4A2A', rough=0.85)
        M.add('glowgem', '#FFF4C0', emit='#FFD040', strength=8)
        M.add('dark', '#1E1E22', rough=0.6)
        M.add('cuff', '#5A2A8A', rough=0.8)
        M.add('fire', '#FF4A00', emit='#FF3A00', strength=2.2, alpha=0.92)
        M.add('fire2', '#FFD040', emit='#FFB020', strength=2.5)
        M.add('white', '#FFFFFF', rough=0.4)
        M.add('band', '#C8CCD4', metal=0.9, rough=0.3)
        M.add('wood', '#E8C89A', rough=0.8)
        M.add('blade2', '#E8A010' if style == 'pencil' else '#FF6A1A', rough=0.6, emit=('#FF3A08' if style == 'dragontail' else None), strength=1.2 if style == 'dragontail' else 0)
        M.add('aura', '#FFFFFF', emit=(glow or '#FFFFFF'), strength=4, alpha=0.35)
        if style in ('pan', 'fork', 'bat', 'fish', 'club', 'toyhammer', 'sledge', 'lollipop', 'fist', 'mace', 'plasma', 'thunder', 'scythe', 'poop', 'bolt', 'pencil', 'dragontail'):
            M.m['blade'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.7 if style in ('pan', 'fork', 'sledge', 'mace', 'thunder', 'scythe') else 0.0
            M.m['blade'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.35 if style in ('pan', 'fork', 'mace', 'thunder', 'scythe', 'plasma', 'lollipop') else 0.7
            M.m['guard'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.1
            M.m['guard'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.6
        B = Builder(M)
        weapon_model(B, k)
        B.emit('sword')
        finish(f'sword_{k}')


def render_sword_icons():
    """256 px icons of every sword, lying diagonally"""
    from mathutils import Vector
    for k in [int(v) for v in os.environ.get('ONLY', '').split(',') if v] or range(len(SWORDS)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, f'sword_{k}.glb'))
        root = bpy.data.objects.new('root', None)
        sc.collection.objects.link(root)
        for o in bpy.data.objects:
            if o is not root and o.parent is None:
                o.parent = root
        root.rotation_euler = (0, math.radians(-45), 0)
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.4
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.6, -0.4, 0.3)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        cam.data.type = 'ORTHO'
        sc.collection.objects.link(cam)
        sc.camera = cam
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = (lo + hi) / 2
        cam.location = ctr + Vector((0, -10, 0))
        cam.rotation_euler = (math.radians(90), 0, 0)
        cam.data.ortho_scale = max(hi.x - lo.x, hi.z - lo.z) * 1.1
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 16
        sc.render.film_transparent = True
        sc.render.resolution_x = sc.render.resolution_y = 192
        sc.render.filepath = os.path.join(IMAGES, f'icon_sword_{k}.png')
        bpy.ops.render.render(write_still=True)


def build_portal():
    """the gate to WOW Nightswarm: a black-lacquer torii with gold caps, stone steps, two lanterns; a swirling violet vortex inside"""
    print('portal')
    M = scene()
    M.add('lacq', '#1A0E18', rough=0.35)
    M.add('vermil', '#7A1630', rough=0.5)
    M.add('goldP', '#E8B84A', rough=0.3, metal=1.0)
    M.add('stoneP', '#8A8680', rough=0.9)
    M.add('runeP', '#C890FF', emit='#B070FF', strength=5)
    M.add('lampP', '#FFE2B0', emit='#FFC870', strength=3)
    B = Builder(M)
    for x in (-1.9, 1.9):
        B.cyl(x, 0.4, 0, 0.24, 4.6, 'vermil', seg=16)
        B.cyl(x, 0.4, 0, 0.3, 0.35, 'goldP', seg=16)
        B.cyl(x, 4.0, 0, 0.27, 0.12, 'goldP', seg=16)
        B.box(x, 0.2, 0, 0.9, 0.4, 0.9, 'stoneP')
        # rune strips up the posts
        for k in range(5):
            B.box(x, 1.2 + k * 0.6, -0.25, 0.08, 0.3, 0.02, 'runeP')
    B.box(0, 4.0, 0, 4.9, 0.3, 0.32, 'vermil')
    B.box(0, 4.35, 0, 0.35, 0.5, 0.2, 'lacq')
    B.box(0, 4.36, -0.11, 0.24, 0.36, 0.02, 'goldP')
    # the curved top beam (kasagi): segments rising at the ends
    n = 12
    for i in range(n):
        t0 = -1 + 2 * i / n
        t1 = -1 + 2 * (i + 1) / n
        x0, x1 = t0 * 3.2, t1 * 3.2
        y0, y1 = 4.75 + 0.35 * t0 * t0, 4.75 + 0.35 * t1 * t1
        vs = [(x0, y0, -0.35), (x1, y1, -0.35), (x1, y1 + 0.4, -0.35), (x0, y0 + 0.4, -0.35),
              (x0, y0, 0.35), (x1, y1, 0.35), (x1, y1 + 0.4, 0.35), (x0, y0 + 0.4, 0.35)]
        B.faces(B.a('lacq'), vs, [[0, 1, 2, 3], [5, 4, 7, 6], [3, 2, 6, 7], [4, 5, 1, 0], [1, 5, 6, 2], [4, 0, 3, 7]])
        B.box((x0 + x1) / 2, (y0 + y1) / 2 + 0.43, 0, abs(x1 - x0) + 0.02, 0.06, 0.72, 'goldP')
    # stone steps and a pair of lanterns
    B.box(0, 0.1, -0.6, 5.6, 0.2, 2.2, 'stoneP')
    B.box(0, 0.05, -1.9, 4.6, 0.1, 0.8, 'stoneP')
    for x in (-3.4, 3.4):
        B.box(x, 0.3, -0.6, 0.7, 0.6, 0.7, 'stoneP')
        B.cyl(x, 0.6, -0.6, 0.14, 0.8, 'stoneP', seg=8)
        B.box(x, 1.65, -0.6, 0.6, 0.5, 0.6, 'lampP')
        B.box(x, 2.0, -0.6, 0.85, 0.15, 0.85, 'stoneP')
        B.box(x, 2.15, -0.6, 0.35, 0.2, 0.35, 'stoneP')
    # a glowing rune circle on the floor
    B.ring(0, 0.21, -0.6, 1.5, 1.65, 0.02, 'runeP', seg=40)
    B.emit('portal_gate')
    finish('portal_gate')
    # the vortex: spiral arms in the x-y plane, centred at the origin (spins around z)
    M = scene()
    M.add('vortA', '#B880FF', emit='#9A50FF', strength=6)
    M.add('vortB', '#FFFFFF', emit='#E8D0FF', strength=9)
    M.add('vortC', '#3A0A6A', emit='#2A0050', strength=2)
    B = Builder(M)
    B.faces(B.a('vortC'), [(math.cos(a) * 1.7, math.sin(a) * 1.9, 0.02) for a in np.linspace(0, 2 * math.pi, 33)[:-1]],
            [list(range(32)), list(range(31, -1, -1))])
    for arm in range(5):
        vs, fs = [], []
        seg = 28
        for i in range(seg + 1):
            t = i / seg
            a = arm * 2 * math.pi / 5 + t * 3.4
            r = 0.15 + 1.55 * t
            w = 0.05 + 0.22 * math.sin(math.pi * t)
            vs.append((math.cos(a) * r, math.sin(a) * r * 1.12, 0))
            vs.append((math.cos(a + w / max(r, 0.2)) * (r + w * 0.4), math.sin(a + w / max(r, 0.2)) * (r + w * 0.4) * 1.12, 0))
        for i in range(seg):
            q = i * 2
            fs.append([q, q + 2, q + 3, q + 1])
            fs.append([q + 1, q + 3, q + 2, q])
        B.faces(B.a('vortA' if arm % 2 else 'vortB'), vs, fs)
    B.sphere(0, 0, 0, 0.28, 'vortB', lon=10, lat=6, rz=0.06)
    B.emit('portal_vortex')
    finish('portal_vortex')



# ───────────────────────── wormholes: glowing oval portals that show where they lead ─────────────────────────
WORM_W, WORM_H, WORM_Y = 2.4, 3.5, 0.2     # the oval's size and the height of its bottom


def worm_textures():
    """the view through each portal (a render from the other end) with a blue vignette; the swirl overlay (RGBA)"""
    out = {}
    for name, src in (('worm_view_a', '/tmp/dest_street.png'), ('worm_view_b', '/tmp/dest_arena.png')):
        im = np.asarray(Image.open(src).convert('RGB')).astype(float) / 255.0
        im = np.clip(im ** 0.75 * 1.12, 0, 1)            # brighter: the portal glows
        h, w = im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
        vig = np.clip((d - 0.55) / 0.45, 0, 1)[..., None]
        tint = np.array((0.25, 0.55, 1.0))[None, None, :]
        im = im * (1 - vig * 0.85) + tint * vig * 0.9
        im = im * 0.92 + np.array((0.02, 0.05, 0.1))[None, None, :]
        out[name] = save_tex(name + '.jpg', im, 92)
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    x = (xx - n / 2) / (n / 2)
    y = (yy - n / 2) / (n / 2)
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    arms = 0.5 + 0.5 * np.cos(3 * (a + r * 5.5))
    arms = arms ** 3
    fade = np.clip((r - 0.42) / 0.35, 0, 1) * np.clip((1.02 - r) / 0.08, 0, 1)
    alpha = np.clip(arms * fade * 0.9 + fade * 0.25, 0, 1)
    col = np.zeros((n, n, 3))
    col[..., 0] = 0.35 + 0.5 * arms
    col[..., 1] = 0.75 + 0.25 * arms
    col[..., 2] = 1.0
    r2 = np.random.default_rng(5)
    for _ in range(140):
        px, py = r2.integers(0, n, 2)
        rr = np.hypot(px - n / 2, py - n / 2) / (n / 2)
        if 0.35 < rr < 1.0:
            m = np.hypot(xx - px, yy - py) < r2.uniform(1.2, 3.0)
            alpha[m] = 1.0
            col[m] = (0.85, 0.95, 1.0) if r2.random() > 0.3 else (1.0, 0.6, 1.0)
    rgba = np.dstack([col, alpha])
    path = tpath('worm_swirl.png')
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA').save(path)
    out['swirl'] = path
    # the floor glow
    g = np.clip(1 - r, 0, 1) ** 1.6
    rgba = np.dstack([np.full((n, n), 0.3), np.full((n, n), 0.75), np.ones((n, n)), g * 0.8])
    path = tpath('worm_floor.png')
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA').save(path)
    out['floor'] = path
    return out


def oval(cx, cy, rx, ry, k):
    a = 2 * math.pi * k
    return (cx + math.cos(a) * rx, cy + math.sin(a) * ry)


def build_worm():
    print('worm')
    T = worm_textures()
    rx, ry, cy = WORM_W / 2, WORM_H / 2, WORM_Y + WORM_H / 2
    seg = 40
    for which in ('a', 'b'):
        M = scene()
        unlit(M, 'view', T['worm_view_' + which])
        M.add('rim', '#BFF4FF', emit='#5AD8FF', strength=9)
        M.add('rim2', '#5A7CFF', emit='#3A5CFF', strength=5)
        M.add('back', '#1A2A6A', emit='#2A4AFF', strength=1.5)
        M.add('floor', '#ffffff', emit='#5AB8FF', strength=2.0, tex=T['floor'], emit_tex=True)
        B = Builder(M)
        # the view: an oval fan facing -z (the side you walk in from), UVs from the picture
        vs = [(0, cy, -0.01)]
        uvs_c = [(0.5, 0.5)]
        for i in range(seg):
            x, y = oval(0, cy, rx, ry, i / seg)
            vs.append((x, y, -0.01))
            uvs_c.append((0.5 - x / (2 * rx), (y - (cy - ry)) / (2 * ry)))
        fs, uvf = [], []
        for i in range(seg):
            j = 1 + (i + 1) % seg
            fs.append([0, j, 1 + i])
            uvf.append([uvs_c[0], uvs_c[j], uvs_c[1 + i]])
        B.faces(B.a('view'), vs, fs, uvs=uvf)
        # the back: a dim blue oval
        vb = [(0, cy, 0.01)] + [(oval(0, cy, rx, ry, i / seg)[0], oval(0, cy, rx, ry, i / seg)[1], 0.01) for i in range(seg)]
        B.faces(B.a('back'), vb, [[0, 1 + i, 1 + (i + 1) % seg] for i in range(seg)])
        # the glowing rim: a tube around the oval
        for (rr, w, m) in ((0.0, 0.06, 'rim'), (0.1, 0.035, 'rim2')):
            pts = [oval(0, cy, rx + rr, ry + rr, i / seg) for i in range(seg)]
            for i in range(seg):
                p0, p1 = pts[i], pts[(i + 1) % seg]
                limb(B, (p0[0], p0[1], 0), (p1[0], p1[1], 0), w, w, m, 6)
        # the glow on the ground
        B.faces(B.a('floor'), [(-2.2, 0.08, -2.2), (2.2, 0.08, -2.2), (2.2, 0.08, 2.2), (-2.2, 0.08, 2.2)], [[0, 1, 2, 3], [3, 2, 1, 0]],
                uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1), (1, 1), (1, 0), (0, 0)]])
        B.emit('worm')
        finish('worm_' + which)
    # the swirl overlay (spins in the scene), centred on the origin, facing -z
    M = scene()
    M.add('swirl', '#ffffff', emit='#9AD8FF', strength=3.0, tex=T['swirl'], emit_tex=True)
    B = Builder(M)
    B.faces(B.a('swirl'), [(-rx, -ry, 0), (rx, -ry, 0), (rx, ry, 0), (-rx, ry, 0)], [[0, 1, 2, 3], [3, 2, 1, 0]],
            uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1), (1, 1), (1, 0), (0, 0)]])
    B.emit('swirl')
    finish('worm_swirl')



def build_fx():
    print('fx')
    # the slash: a glowing crescent in the x-y plane (faces z)
    M = scene()
    M.add('slash', '#E8F6FF', emit='#BFE8FF', strength=6)
    B = Builder(M)
    vs, fs = [], []
    seg = 18
    for i in range(seg + 1):
        a = math.pi * (0.1 + 0.8 * i / seg)
        th = 0.25 * math.sin(math.pi * i / seg) + 0.02
        vs.append((math.cos(a) * 2.0, math.sin(a) * 2.0, 0))
        vs.append((math.cos(a) * (2.0 - th), math.sin(a) * (2.0 - th), 0))
    for i in range(seg):
        a = i * 2
        fs.append([a, a + 2, a + 3, a + 1])
        fs.append([a + 1, a + 3, a + 2, a])
    B.faces(B.a('slash'), vs, fs)
    B.emit('slash')
    finish('slash')
    M = scene()
    M.add('spark', '#FFF2B0', emit='#FFD060', strength=8)
    B = Builder(M)
    for a in range(4):
        B.box(0, 0, 0, 0.9, 0.06, 0.06, 'spark', yaw=a * 45, roll=a * 30)
    B.emit('spark')
    finish('spark')
    # a ninja headband for the avatar's head: red cloth ring, steel plate in front, two tails behind
    M = scene()
    M.add('band', '#C8202A', rough=0.75)
    M.add('plate', '#C0C8D4', metal=0.9, rough=0.25)
    M.add('mark', '#3A4250', metal=0.6, rough=0.4)
    B = Builder(M)
    n = 16
    vs, fs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for (rr, yy) in ((0.118, -0.024), (0.118, 0.024), (0.126, 0.024), (0.126, -0.024)):
            vs.append((math.cos(a) * rr, yy, math.sin(a) * rr * 1.08))
    for i in range(n):
        j = (i + 1) % n
        for k in range(4):
            a0, a1 = i * 4 + k, i * 4 + (k + 1) % 4
            b0, b1 = j * 4 + k, j * 4 + (k + 1) % 4
            fs.append([a0, b0, b1, a1])
    B.faces(B.a('band'), vs, fs)
    B.box(0, 0, 0.134, 0.1, 0.05, 0.012, 'plate')
    B.box(0, 0, 0.141, 0.05, 0.012, 0.004, 'mark')
    for sx, ln in ((-0.02, 0.26), (0.025, 0.22)):
        limb(B, (sx, 0.0, -0.125), (sx * 3, -0.12, -0.125 - ln), 0.018, 0.01, 'band', 4)
    B.emit('headband')
    finish('headband')
    # the guide over the ring: a big golden arrow pointing down + a soft beam of light
    M = scene()
    M.add('arrowG', '#FFD050', emit='#FFB020', strength=4, metal=0.6, rough=0.3)
    M.add('arrowE', '#FF5A2A', emit='#FF4A1A', strength=3)
    B = Builder(M)
    B.cyl(0, 1.2, 0, 0.32, 2.2, 'arrowG', seg=12)
    B.cyl(0, -0.4, 0, 0.0, 1.6, 'arrowG', seg=12, r_top=0.95)
    B.cyl(0, 3.4, 0, 0.42, 0.2, 'arrowE', seg=12)
    B.emit('arrow')
    finish('guide_arrow')
    M = scene()
    M.add('beam', '#FFE6A0', emit='#FFD070', strength=1.2, alpha=0.18)
    B = Builder(M)
    B.cyl(0, 0.1, 0, 2.2, 40, 'beam', seg=20, r_top=1.6, caps=False)
    B.emit('beam')
    finish('guide_beam')
    M = scene()
    M.add('petal', '#FFC8D8', rough=0.9, emit='#FF9EB8', strength=0.35)
    B = Builder(M)
    B.faces(B.a('petal'), [(-0.06, 0, -0.04), (0.06, 0, -0.03), (0.07, 0, 0.03), (-0.04, 0, 0.05)], [[0, 1, 2, 3], [3, 2, 1, 0]])
    B.emit('petal')
    finish('petal')
    M = scene()
    M.add('dust', '#B8AFA2', rough=1.0, emit='#5A554E', strength=0.3)
    B = Builder(M)
    B.sphere(0, 0, 0, 0.5, 'dust', lon=8, lat=5)
    B.emit('dust')
    finish('dust')


# ───────────────────────── the plaza ─────────────────────────
def parcel_of(x, z):
    return (math.floor(x / 16), math.floor(z / 16))


class PB:
    def __init__(self, M):
        self.M = M
        self.bs = {}

    def at(self, x, z):
        k = parcel_of(x, z)
        if k not in self.bs:
            self.bs[k] = Builder(self.M)
        return self.bs[k]

    def emit(self, prefix):
        for (cx, cz), b in sorted(self.bs.items()):
            b.emit(f'{prefix}_{cx}_{cz}')


def limb(B, p0, p1, r0, r1, m, seg=6):
    """a tapered tube between two points"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    d /= (np.linalg.norm(d) + 1e-9)
    up = np.array((0, 1, 0)) if abs(d[1]) < 0.9 else np.array((1, 0, 0))
    u = np.cross(d, up)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    vs = []
    for (c, r) in ((p0, r0), (p1, r1)):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            vs.append(tuple(c + (u * math.cos(a) + v * math.sin(a)) * r))
    fs = [[k, (k + 1) % seg, seg + (k + 1) % seg, seg + k] for k in range(seg)]
    B.faces(B.a(m), vs, fs)


def clump(B, cx, cy, cz, r, m, rng, flat=0.7):
    """a fluffy blossom clump: a lumpy sphere, flattened underneath"""
    lon, lat = 8, 5
    vs, fs = [], []
    jit = 0.82 + 0.3 * rng.random((lat + 1, lon))
    for i in range(lat + 1):
        th = math.pi * i / lat
        for j in range(lon):
            ph = 2 * math.pi * j / lon
            rr = r * (jit[i, j] if 0 < i < lat else 0.9)
            y = math.cos(th) * rr * (flat if math.cos(th) < 0 else 0.85)
            vs.append((cx + math.sin(th) * math.cos(ph) * rr, cy + y, cz + math.sin(th) * math.sin(ph) * rr))
    for i in range(lat):
        for j in range(lon):
            a0, a1 = i * lon + j, i * lon + (j + 1) % lon
            fs.append([a0, a1, a1 + lon, a0 + lon][::-1])
    B.faces(B.a(m), vs, fs, smooth=True)


def sakura(B, x, z, s, rng):
    """a cherry tree in full bloom: a leaning trunk that forks into limbs, many fluffy blossom clumps, petals on the ground"""
    lean = rng.random() * 2 * math.pi
    h = 2.3 * s
    top = (x + math.cos(lean) * 0.35 * s, h, z + math.sin(lean) * 0.35 * s)
    B.collider(x - 0.28 * s, 0, z - 0.28 * s, x + 0.28 * s, h, z + 0.28 * s)       # only the trunk blocks you
    limb(B, (x, -0.05, z), (x + math.cos(lean) * 0.15 * s, h * 0.5, z + math.sin(lean) * 0.15 * s), 0.3 * s, 0.22 * s, 'bark', 7)
    limb(B, (x + math.cos(lean) * 0.15 * s, h * 0.5, z + math.sin(lean) * 0.15 * s), top, 0.22 * s, 0.17 * s, 'bark', 7)
    tips = []
    for k in range(5):
        a = k * 2 * math.pi / 5 + rng.random() * 0.7
        ln = (1.5 + rng.random() * 0.9) * s
        mid = (top[0] + math.cos(a) * ln * 0.5, top[1] + (0.5 + rng.random() * 0.4) * s, top[2] + math.sin(a) * ln * 0.5)
        end = (top[0] + math.cos(a) * ln, top[1] + (0.9 + rng.random() * 0.7) * s, top[2] + math.sin(a) * ln)
        limb(B, top, mid, 0.13 * s, 0.09 * s, 'bark', 5)
        limb(B, mid, end, 0.09 * s, 0.04 * s, 'bark', 5)
        tips.append(end)
        tips.append(mid)
    tips.append((top[0], top[1] + 1.7 * s, top[2]))
    for (ex, ey, ez) in tips:
        for q in range(1):
            r = (0.85 + rng.random() * 0.45) * s
            m = 'blossom' if rng.random() > 0.3 else 'blossom2'
            clump(B, ex + (rng.random() - 0.5) * 0.9 * s, ey + (rng.random() - 0.2) * 0.5 * s, ez + (rng.random() - 0.5) * 0.9 * s, r, m, rng)
    # fallen petals: an irregular pink carpet under the crown
    n = 14
    rr = [(2.6 + rng.random() * 0.9) * s for _ in range(n)]
    ring = [(x + math.cos(2 * math.pi * k / n) * rr[k], 0.06, z + math.sin(2 * math.pi * k / n) * rr[k]) for k in range(n)]
    B.faces(B.a('petals'), [(x, 0.06, z)] + ring, [[0, 1 + (k + 1) % n, 1 + k] for k in range(n)])


def lantern(B, x, z):
    B.collider(x - 0.35, 0, z - 0.35, x + 0.35, 2.0, z + 0.35)
    B.box(x, 0.1, z, 0.7, 0.2, 0.7, 'stone')
    B.cyl(x, 0.2, z, 0.14, 0.9, 'stone', seg=8)
    B.box(x, 1.15, z, 0.6, 0.12, 0.6, 'stone')
    B.box(x, 1.45, z, 0.42, 0.48, 0.42, 'stone')
    B.box(x, 1.45, z, 0.44, 0.24, 0.3, 'paper')
    B.box(x, 1.45, z, 0.3, 0.24, 0.44, 'paper')
    B.cyl(x, 1.69, z, 0.5, 0.32, 'stone', seg=8, r_top=0.08)


def house(B, x, z, w, d, yaw, floors):
    """a two-storey wooden town house (machiya) with a tiled roof"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # build axis aligned then rotate points: simplest is to swap w/d for 90/270
    if yaw % 180:
        w, d = d, w
    fh = 2.9
    for f in range(floors):
        y = f * fh
        B.box2(x - w / 2, y, z - d / 2, x + w / 2, y + fh, z + d / 2, 'plaster')
        for sx in (-1, 0, 1):
            B.box(x + sx * (w / 2 - 0.1), y + fh / 2, z - d / 2 - 0.05, 0.16, fh, 0.12, 'darkwood')
            B.box(x + sx * (w / 2 - 0.1), y + fh / 2, z + d / 2 + 0.05, 0.16, fh, 0.12, 'darkwood')
        for q in (-1, 1):
            B.box(x + q * w * 0.22, y + 1.3, z - d / 2 - 0.06, w * 0.32, 1.4, 0.05, 'wood' if f == 0 else 'paper')
            B.box(x + q * w * 0.22, y + 1.3, z + d / 2 + 0.06, w * 0.32, 1.4, 0.05, 'wood' if f == 0 else 'paper')
        B.box2(x - w / 2 - 0.5, y + fh - 0.1, z - d / 2 - 0.6, x + w / 2 + 0.5, y + fh, z + d / 2 + 0.6, 'darkwood')
        if f < floors - 1:
            frustum(B, x, y + fh - 0.1, z - d / 2 - 0.3, w + 1.0, 0.9, w + 0.6, 0.1, 0.5, 'rooftile')
    y = floors * fh
    # gable roof along x
    vs = [(x - w / 2 - 0.6, y, z - d / 2 - 0.7), (x + w / 2 + 0.6, y, z - d / 2 - 0.7), (x + w / 2 + 0.6, y + 1.6, z), (x - w / 2 - 0.6, y + 1.6, z),
          (x - w / 2 - 0.6, y, z + d / 2 + 0.7), (x + w / 2 + 0.6, y, z + d / 2 + 0.7)]
    B.faces(B.a('rooftile'), vs, [[0, 1, 2, 3], [5, 4, 3, 2], [3, 2, 1, 0], [2, 3, 4, 5]])
    B.faces(B.a('plaster'), [(x - w / 2, y, z - d / 2), (x - w / 2, y, z + d / 2), (x - w / 2, y + 1.5, z), (x + w / 2, y, z - d / 2), (x + w / 2, y + 1.5, z), (x + w / 2, y, z + d / 2)],
            [[0, 1, 2], [3, 4, 5]])
    B.box(x, y + 1.62, z, w + 1.4, 0.18, 0.3, 'rooftile')
    # a noren curtain + a lantern at the door
    B.box(x, 2.0, z - d / 2 - 0.12, 1.4, 0.7, 0.03, 'red')
    B.box(x + w * 0.38, 2.2, z - d / 2 - 0.25, 0.3, 0.45, 0.3, 'paper')


def build_plaza():
    print('plaza')
    M = scene()
    common_mats(M)
    M.add('ringstone', '#ffffff', rough=0.85, tex=tex_stone(), tile=2.0)
    M.add('mark', '#E8E0C8', rough=0.8)
    M.add('gravel', '#A8A296', rough=1.0)
    P = PB(M)
    rng = np.random.default_rng(12)
    ax, az = L.ARENA
    # ground: paving everywhere, grass in the north garden
    for (cx, cz) in L.CELLS:
        B = P.at(cx * 16 + 8, cz * 16 + 8)
        m = 'grass' if cz >= 3 else 'pave'
        B.collider(cx * 16, -0.4, cz * 16, cx * 16 + 16, 0.0, cz * 16 + 16)
        B.quad((cx * 16, 0.0, cz * 16), (cx * 16, 0.0, cz * 16 + 16), (cx * 16 + 16, 0.0, cz * 16 + 16), (cx * 16 + 16, 0.0, cz * 16), m)
        if cz >= 3:   # gravel paths in the garden
            for k in range(16):
                px, pz = cx * 16 + k + 0.5, cz * 16 + 8 + math.sin((cx * 16 + k) * 0.25) * 2.5
                B.box(px, 0.02, pz, 0.98, 0.02, 1.6, 'gravel')
    # the arena: a raised ring of dressed stone and a target in the middle
    seg = 48
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        for (r0, r1, y, m) in ((0, L.ARENA_R, 0.04, 'ringstone'), (L.ARENA_R, L.ARENA_R + 0.8, 0.12, 'stone')):
            pts = [(ax + math.cos(a) * r, az + math.sin(a) * r) for (a, r) in ((a0, r0), (a1, r0), (a1, r1), (a0, r1))]
            mx = sum(p[0] for p in pts) / 4
            mz = sum(p[1] for p in pts) / 4
            B = P.at(mx, mz)
            B.faces(B.a(m), [(p[0], y, p[1]) for p in pts], [[3, 2, 1, 0]])
    for (r, wdt) in ((3.0, 0.12), (6.5, 0.1)):
        for i in range(seg):
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            pts = [(ax + math.cos(a) * rr, az + math.sin(a) * rr) for (a, rr) in ((a0, r - wdt), (a1, r - wdt), (a1, r + wdt), (a0, r + wdt))]
            B = P.at(sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4)
            B.faces(B.a('mark'), [(p[0], 0.09, p[1]) for p in pts], [[3, 2, 1, 0]])
    for (x, z) in L.LANTERNS:
        lantern(P.at(x, z), x, z)
    for (x, z, s) in L.SAKURA:
        sakura(P.at(x, z), x, z, s, rng)
    # the gate (torii) on the way in
    gx, gz = L.GATE
    B = P.at(gx, gz)
    for sx in (-1, 1):
        B.cyl(gx + sx * 2.6, 0, gz, 0.28, 5.6, 'red', seg=12)
        B.collider(gx + sx * 2.6 - 0.36, 0, gz - 0.36, gx + sx * 2.6 + 0.36, 5.6, gz + 0.36)
        B.cyl(gx + sx * 2.6, 0, gz, 0.36, 0.5, 'dark', seg=12)
    B.box(gx, 4.6, gz, 6.4, 0.32, 0.4, 'red')
    B.box(gx, 5.7, gz, 7.6, 0.36, 0.55, 'dark')
    B.box(gx, 5.45, gz, 7.2, 0.18, 0.45, 'red')
    B.box(gx, 5.15, gz, 0.35, 0.8, 0.3, 'red')
    # the shrine
    sx_, sz_ = L.SHRINE
    B = P.at(sx_, sz_)
    B.box2(sx_ - 4, 0, sz_ - 3, sx_ + 4, 0.6, sz_ + 3, 'stone')
    B.collider(sx_ - 4, 0, sz_ - 3, sx_ + 4, 0.6, sz_ + 3)
    B.collider(sx_ - 3.3, 0.6, sz_ - 2.5, sx_ + 3.3, 4.6, sz_ + 2.5)
    B.box2(sx_ - 3, 0.6, sz_ - 2.2, sx_ + 3, 3.4, sz_ + 2.2, 'wood')
    for q in (-1, 1):
        for r in (-1, 1):
            B.cyl(sx_ + q * 3.1, 0.6, sz_ + r * 2.3, 0.18, 2.8, 'red', seg=8)
    eave = Builder(M)
    eave_roof(eave, 3.4, 6.4, 1.3, 2.0, 'rooftile')
    # (shift the roof into place by building it in place instead)
    vs_shift = []
    for m, a in eave.acc.items():
        a.v = [(vx + sx_, vy, vz + sz_) for (vx, vy, vz) in a.v]
        Bm = B.a(m)
        base = len(Bm.v)
        Bm.v.extend(a.v)
        for (f, sm, uv) in a.f:
            Bm.f.append(([base + i for i in f], sm, uv))
    # the pond
    px, pz, pr = L.POND
    B = P.at(px, pz)
    for i in range(24):
        a0, a1 = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
        B.faces(B.a('water'), [(px, 0.06, pz), (px + math.cos(a1) * pr, 0.06, pz + math.sin(a1) * pr), (px + math.cos(a0) * pr, 0.06, pz + math.sin(a0) * pr)], [[0, 1, 2]])
        sx2, sz2 = px + math.cos(a0) * (pr + 0.3), pz + math.sin(a0) * (pr + 0.3)
        B.box(sx2, 0.15, sz2, 0.9, 0.3, 0.7, 'stone', yaw=-math.degrees(a0))
    town_mats(M)
    build_town(M, P)
    P.emit('plaza')
    finish('plaza')


# ───────────────────────── the town: machiya rows, the street, poles, lanterns ─────────────────────────
def tex_tatami():
    n = 256
    g = tileable(fbm2(n, n, 30, 141))
    x = np.arange(n)[None, :].repeat(n, 0)
    weave = 0.92 + 0.08 * np.sin(x * 2 * np.pi / 4)
    c = np.array((0.74, 0.70, 0.46))[None, None, :] * (weave * (0.9 + 0.15 * g))[..., None]
    edge = ((np.arange(n) % 128) < 7)[:, None].repeat(n, 1)
    c[edge] = np.array((0.18, 0.22, 0.16))
    return save_tex('tatami.jpg', c)


def tex_asphalt():
    n = 512
    a = tileable(fbm2(n, n, 40, 101))
    b = tileable(fbm2(n, n, 2.5, 102))
    c = np.array((0.23, 0.235, 0.25))[None, None, :] * (0.85 + 0.25 * a[..., None]) * (0.85 + 0.3 * b[..., None])
    return save_tex('asphalt.jpg', c)


def town_mats(M):
    M.add('asphalt', '#ffffff', rough=0.92, tex=tex_asphalt(), tile=6.0)
    for k, c in (('woodD', '#2E1E16'), ('woodM', '#5A3A24'), ('woodL', '#8A6440'), ('plasterB', '#E8DCC4'), ('indigo', '#24345A'),
                 ('noren2', '#B8281E'), ('noren3', '#EDE6D6'), ('curb', '#9A968E'), ('poleC', '#A8A49C'), ('wire', '#1A1A1A'),
                 ('vend', '#E8E8EC'), ('vendR', '#C8281E'), ('vendB', '#2E6FD0'), ('pot', '#7A4A30'), ('leaf', '#3E7A34'), ('line', '#EDEDED'),
                 ('signY', '#E8C04A'), ('signW', '#F4F0E6')):
        M.add(k, c, rough=0.8)
    M.add('chochinR', '#E8402A', emit='#FF5A30', strength=2.2)
    M.add('tatami', '#ffffff', rough=0.9, tex=tex_tatami(), tile=1.8)
    M.add('shoji', '#FFF4DC', emit='#FFE6B0', strength=0.9)
    M.add('chochinW', '#FFF2D8', emit='#FFE0A0', strength=1.8)
    M.add('vendGlow', '#DDEEFF', emit='#BFE0FF', strength=1.6)
    M.add('lampG', '#FFF4D0', emit='#FFE6A0', strength=3)
    korea_mats(M)


def frame_to_world(x0, z0, x1, z1, face):
    """a row's local frame: u along the street, v back from the front (0 = front), returns fn(u, y, v) -> (x, y, z), length, depth"""
    if face == 'e':
        return (lambda u, y, v: (x1 - v, y, z0 + u)), z1 - z0, x1 - x0
    if face == 'w':
        return (lambda u, y, v: (x0 + v, y, z1 - u)), z1 - z0, x1 - x0
    if face == 's':
        return (lambda u, y, v: (x0 + u, y, z0 + v)), x1 - x0, z1 - z0
    return (lambda u, y, v: (x1 - u, y, z1 - v)), x1 - x0, z1 - z0


def lbox(B, F, u, y, v, su, sy, sv, m):
    """an axis-aligned box given in a row's frame"""
    a = F(u - su / 2, y - sy / 2, v - sv / 2)
    b = F(u + su / 2, y + sy / 2, v + sv / 2)
    B.box2(min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]), max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]), m)


def lcol(B, F, u0, u1, y0, y1, v0, v1):
    """an invisible collider box given in a row's frame"""
    a, b = F(u0, y0, v0), F(u1, y1, v1)
    B.box2(min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]), max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]), None, collide=True)


COL_FLIP = True    # Builder's DCL->Blender conversion mirrors x, so DCL-outward windings must be reversed


def colfaces(B, verts, faces):
    """invisible collider faces of a closed solid, each wound to face outwards (so a ray / a body knows in from out)"""
    V = np.array(verts, float)
    c = V.mean(0)
    out = []
    for f in faces:
        p = V[f]
        n = np.zeros(3)
        for i in range(len(f)):
            a, b = p[i], p[(i + 1) % len(f)]
            n += np.cross(a, b)
        fc = p.mean(0)
        g = list(f) if np.dot(n, fc - c) > 0 else list(f)[::-1]
        out.append(g[::-1] if COL_FLIP else g)
    B.faces(B.col, verts, out)


def lquad(B, F, pts, m):
    B.faces(B.a(m), [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 1, 0]])


CASTLE_BEHIND = [False]


def house_room(B, F, u0, w, d, fh, plaster, wood, rng):
    """the ground floor as a real room: plaster walls inside and out, a raised tatami floor, a wooden ceiling,
    a glowing shoji screen at the back, a low table with cushions, a hanging scroll and a paper lantern"""
    ua, ub = u0 + 0.12, u0 + w - 0.12
    va, vb = 0.6, d - 0.05
    uc = u0 + w / 2

    def quad(pts, m):
        B.faces(B.a(m), [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 1, 0]])
    # walls (double-sided, so they read from inside and out)
    quad([(ua, 0, va), (ua, 0, vb), (ua, fh, vb), (ua, fh, va)], plaster)
    quad([(ub, 0, va), (ub, 0, vb), (ub, fh, vb), (ub, fh, va)], plaster)
    quad([(ua, 0, vb), (ub, 0, vb), (ub, fh, vb), (ua, fh, vb)], plaster)
    # the front wall with the doorway
    quad([(ua, 0, va), (uc - 0.6, 0, va), (uc - 0.6, fh, va), (ua, fh, va)], plaster)
    quad([(uc + 0.6, 0, va), (ub, 0, va), (ub, fh, va), (uc + 0.6, fh, va)], plaster)
    quad([(uc - 0.6, 2.2, va), (uc + 0.6, 2.2, va), (uc + 0.6, fh, va), (uc - 0.6, fh, va)], plaster)
    # ceiling, floor
    quad([(ua, fh - 0.06, va), (ub, fh - 0.06, va), (ub, fh - 0.06, vb), (ua, fh - 0.06, vb)], 'woodM')
    quad([(ua, 0.16, va), (ub, 0.16, va), (ub, 0.16, vb), (ua, 0.16, vb)], 'tatami')
    lbox(B, F, uc, 0.08, va + 0.05, w - 0.3, 0.16, 0.1, 'woodD')
    # a beam, a glowing shoji at the back, a hanging scroll
    lbox(B, F, uc, fh - 0.25, (va + vb) / 2, w - 0.3, 0.12, 0.12, wood)
    sw = min(2.6, w - 1.2)
    lbox(B, F, uc - 0.4, 1.35, vb - 0.03, sw, 1.7, 0.03, 'shoji')
    for k in range(5):
        lbox(B, F, uc - 0.4 - sw / 2 + k * sw / 4, 1.35, vb - 0.05, 0.035, 1.7, 0.02, 'woodD')
    lbox(B, F, uc - 0.4, 1.35, vb - 0.05, sw, 0.035, 0.02, 'woodD')
    lbox(B, F, ub - 0.5, 1.5, vb - 0.03, 0.5, 1.1, 0.02, 'paper')
    lbox(B, F, ub - 0.5, 1.6, vb - 0.04, 0.2, 0.35, 0.01, 'dark')
    lbox(B, F, ub - 0.5, 2.07, vb - 0.04, 0.6, 0.04, 0.04, 'woodD')
    # low table, cushions, tea
    vm = (va + vb) / 2
    lbox(B, F, uc, 0.45, vm, 1.1, 0.06, 0.7, 'woodM')
    for du, dv in ((-0.42, -0.42), (0.42, 0.42)):
        lbox(B, F, uc + du * 0.0 + (0.3 if du > 0 else -0.3), 0.3, vm + dv * 0.0 + (0.25 if dv > 0 else -0.25), 0.06, 0.28, 0.06, 'woodD')
    for dv in (-0.62, 0.62):
        lbox(B, F, uc, 0.22, vm + dv, 0.5, 0.08, 0.45, ('noren2', 'indigo')[int(rng.random() * 2)])
    x, y, z = F(uc + 0.2, 0.52, vm)
    B.cyl(x, y, z, 0.05, 0.08, 'stone', seg=8)
    # a paper lantern hanging in the room
    x, y, z = F(uc, fh - 0.75, vm)
    B.cyl(x, y, z, 0.2, 0.42, 'chochinW', seg=10)
    B.box(x, y + 0.5, z, 0.02, 0.2, 0.02, 'woodD')


def machiya(B, F, u0, w, d, floors, rng):
    """one town house: lattice ground floor, little eave, upper floor with slit windows, tiled gable roof, lanterns, noren"""
    fh = 3.0
    wood = ('woodD', 'woodM')[int(rng.random() * 2)]
    plaster = ('plaster', 'plasterB')[int(rng.random() * 2)]
    uc = u0 + w / 2
    for f in range(floors):
        y = f * fh
        if f == 0:
            house_room(B, F, u0, w, d, fh, plaster, wood, rng)
        else:
            lbox(B, F, uc, y + fh / 2, d / 2 + 0.3, w - 0.1, fh, d - 0.6, plaster)
        # posts at both ends of the front
        for q in (u0 + 0.12, u0 + w - 0.12):
            lbox(B, F, q, y + fh / 2, 0.25, 0.22, fh, 0.22, wood)
        lbox(B, F, uc, y + fh - 0.12, 0.25, w, 0.22, 0.24, wood)
        if f == 0:
            # koshi lattice over the front, a sliding door in the middle
            n = int((w - 0.6) / 0.11)
            for i in range(n):
                uu = u0 + 0.3 + i * 0.11
                if abs(uu - uc) < 0.6:
                    continue
                lbox(B, F, uu, 1.15, 0.28, 0.045, 1.9, 0.05, wood)
            # the sliding doors stand open: both panels pushed to the left
            lbox(B, F, uc - 0.95, 1.0, 0.33, 0.55, 2.0, 0.04, 'woodL')
            lbox(B, F, uc - 0.9, 1.0, 0.38, 0.55, 2.0, 0.04, 'paper')
            lbox(B, F, uc, 2.15, 0.3, w - 0.4, 0.08, 0.06, wood)
            nc = ('indigo', 'noren2', 'noren3')[int(rng.random() * 3)]
            for k in range(3):     # the noren curtain, split in three
                lbox(B, F, uc - 0.4 + k * 0.4, 2.1, 0.18, 0.36, 0.7, 0.02, nc)
            # a stone step + a potted pine
            lbox(B, F, uc, 0.06, -0.15, 1.6, 0.12, 0.5, 'stone')
            if rng.random() > 0.4:
                pu = u0 + 0.6
                lbox(B, F, pu, 0.25, -0.3, 0.45, 0.5, 0.45, 'pot')
                lbox(B, F, pu, 0.75, -0.3, 0.6, 0.5, 0.6, 'leaf')
            # red / white lanterns
            ch = 'chochinR' if rng.random() > 0.4 else 'chochinW'
            for q in (u0 + 0.7, u0 + w - 0.7):
                x, yy, z = F(q, 2.35, -0.25)
                B.cyl(x, yy - 0.28, z, 0.17, 0.5, ch, seg=8)
                B.box(x, yy + 0.24, z, 0.08, 0.06, 0.08, 'woodD')
            # a shop sign on the eave
            if rng.random() > 0.35:
                lbox(B, F, uc, fh + 0.55, -0.55, min(2.4, w - 1.0), 0.5, 0.08, ('signW', 'signY', 'woodL')[int(rng.random() * 3)])
                for k in range(3):
                    lbox(B, F, uc - 0.6 + k * 0.6, fh + 0.55, -0.6, 0.32, 0.3, 0.02, 'woodD')
        else:
            # mushiko slit windows in the plaster
            for k in range(4):
                lbox(B, F, uc - 0.75 + k * 0.5, y + 1.5, 0.27, 0.08, 0.9, 0.04, 'woodD')
            lbox(B, F, uc, y + 1.5, 0.29, 2.0, 1.0, 0.02, 'dark')
            lbox(B, F, uc, y + 0.15, 0.25, w, 0.3, 0.3, wood)
        if f < floors - 1:
            # the little tiled eave between the floors
            lquad(B, F, [(u0 - 0.05, y + fh + 0.05, -0.9), (u0 + w + 0.05, y + fh + 0.05, -0.9), (u0 + w + 0.05, y + fh + 0.55, 0.3), (u0 - 0.05, y + fh + 0.55, 0.3)], 'rooftile')
    y = floors * fh
    # the main roof: a gable whose eaves face the street
    rid = d * 0.5 + 0.3
    lquad(B, F, [(u0 - 0.1, y, -0.8), (u0 + w + 0.1, y, -0.8), (u0 + w + 0.1, y + 1.7, rid), (u0 - 0.1, y + 1.7, rid)], 'rooftile')
    lquad(B, F, [(u0 - 0.1, y + 1.7, rid), (u0 + w + 0.1, y + 1.7, rid), (u0 + w + 0.1, y, d + 0.2), (u0 - 0.1, y, d + 0.2)], 'rooftile')
    lbox(B, F, uc, y + 1.75, rid, w + 0.3, 0.2, 0.3, 'rooftile')
    for (uu,) in ((u0 + 0.06,), (u0 + w - 0.06,)):
        B.faces(B.a(plaster), [F(uu, y, 0.3), F(uu, y, d - 0.3), F(uu, y + 1.6, rid)], [[0, 1, 2], [2, 1, 0]])
    # colliders: the body as one box, the roof as the street-side slope + a flat top reaching back to the castle
    # wall (no trench behind the house, no V where you could get wedged)
    back = d + (1.85 if CASTLE_BEHIND[0] else 0.2)
    # the ground floor is a room you can walk into through the open door; the floors above are solid
    lcol(B, F, u0, u0 + 0.16, 0, fh, 0.2, back)
    lcol(B, F, u0 + w - 0.16, u0 + w, 0, fh, 0.2, back)
    lcol(B, F, u0, u0 + w, 0, fh, d - 0.08, back)
    lcol(B, F, u0, uc - 0.62, 0, fh, 0.2, 0.62)
    lcol(B, F, uc + 0.62, u0 + w, 0, fh, 0.2, 0.62)
    lcol(B, F, uc - 0.62, uc + 0.62, 2.25, fh, 0.2, 0.62)
    lcol(B, F, u0 + 0.16, u0 + w - 0.16, 0, 0.16, 0.62, d - 0.08)
    lcol(B, F, u0, u0 + w, fh - 0.08, y, 0.2, back)
    pts = [(u0 - 0.1, y, -0.8), (u0 + w + 0.1, y, -0.8), (u0 + w + 0.1, y + 1.75, rid), (u0 - 0.1, y + 1.75, rid),
           (u0 + w + 0.1, y + 1.75, back), (u0 - 0.1, y + 1.75, back), (u0 + w + 0.1, y, back), (u0 - 0.1, y, back)]
    colfaces(B, [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7], [0, 3, 5, 7], [1, 6, 4, 2], [0, 7, 6, 1]])


# ───────────── Korean street (hanok shops, Euljiro neon, the Korean BBQ restaurant) ─────────────
import korea as K
KTEX = {}
NEON_COL = ['#3CFF78', '#FF3CAA', '#FF463C', '#5AAAFF', '#FFD246', '#BE6EFF']


def korea_mats(M):
    KTEX.update(K.make_all(os.path.join(C.TEX_DIR, 'korea')))
    M.add('giwa', '#ffffff', rough=0.55, metal=0.1)
    M.add('giwaD', '#3A3D44', rough=0.5)
    M.add('tileEnd', '#ffffff', rough=0.6)
    M.add('dancheong', '#ffffff', rough=0.7)
    M.add('kred', '#6E2A1C', rough=0.7)
    M.add('kgreen', '#2E7A62', rough=0.7)
    M.add('ondol', '#D8A860', rough=0.5)
    M.add('changho', '#ffffff', emit='#FFD8A0', strength=1.0)
    M.add('taegeuk', '#ffffff', emit='#FFE0B0', strength=0.9)
    M.add('menuB', '#ffffff', emit='#FFFFFF', strength=0.8)
    M.add('acunit', '#C8CCD0', rough=0.6, metal=0.2)
    M.add('pipe', '#8A8E94', rough=0.4, metal=0.6)
    M.add('steelT', '#9AA0A6', rough=0.3, metal=0.9)
    M.add('grate', '#2A2A2C', rough=0.4, metal=0.8)
    M.add('coal', '#FF5A1E', emit='#FF6A20', strength=4.0)
    M.add('stoolR', '#C8281E', rough=0.5)
    M.add('soju', '#2E9A4E', rough=0.1, alpha=0.85)
    M.add('kimchi', '#D8402A', rough=0.6)
    M.add('rice', '#F6F4EE', rough=0.7)
    M.add('greenV', '#4E9A3A', rough=0.7)
    M.add('neonFrame', '#141418', rough=0.5, metal=0.4)
    M.add('chorongR', '#D8282A', emit='#FF4030', strength=1.6)
    M.add('chorongB', '#2848B8', emit='#3050E0', strength=1.2)
    RT = K.make_resto(os.path.join(C.TEX_DIR, 'korea'))
    M.add('planks', '#ffffff', rough=0.55)
    _tex(M, 'planks', RT['planks'])
    M.add('planksBox', '#ffffff', rough=0.55, tex=RT['planks'], tile=1.0)
    M.add('floorT', '#ffffff', rough=0.4)
    _tex(M, 'floorT', RT['floorT'])
    M.add('grateM', '#ffffff', metal=0.9, rough=0.3, tex=RT['grateM'], clip=True)
    M.add('bellyR', '#ffffff', rough=0.45)
    _tex(M, 'bellyR', RT['bellyR'])
    M.add('bellyC', '#ffffff', rough=0.45)
    _tex(M, 'bellyC', RT['bellyC'])
    M.add('coalT', '#ffffff', emit='#ffffff', strength=3.0)
    _tex(M, 'coalT', RT['coalT'], emit=True)
    M.add('charcoal', '#1C1612', rough=0.9)
    M.add('woodC', '#7A4424', rough=0.6)
    M.add('plateW', '#F4F2EE', rough=0.25)
    M.add('ttuk', '#1E1A18', rough=0.5)
    M.add('eggY', '#F2D46A', rough=0.6)
    M.add('stew', '#9A5A2A', rough=0.6)
    M.add('noodle', '#7A5E48', rough=0.6)
    M.add('sprout', '#EEE6B8', rough=0.6)
    M.add('cola', '#3A1A10', rough=0.1, alpha=0.9)
    M.add('glassW', '#DDEEF4', rough=0.05, alpha=0.5)
    for k in ('giwa', 'dancheong', 'tileEnd', 'changho', 'taegeuk', 'menuB'):
        pass
    _tex(M, 'giwa', KTEX['giwa'])
    _tex(M, 'tileEnd', KTEX['tileends'])
    _tex(M, 'dancheong', KTEX['dancheong'])
    _tex(M, 'changho', KTEX['changho'], emit=True)
    _tex(M, 'taegeuk', KTEX['taegeuk'], emit=True)
    _tex(M, 'menuB', KTEX['menu'], emit=True)
    M.add('meatR', '#ffffff', rough=0.5, tex=KTEX['meatR'], tile=0.3)
    M.add('meatC', '#ffffff', rough=0.5, tex=KTEX['meatC'], tile=0.3)
    for i in range(len(K.SHOP_NAMES)):
        M.add(f'ksign{i}', '#ffffff', rough=0.6, emit='#ffffff', strength=0.25, tex=KTEX[f'ksign{i}'], emit_tex=True)
        M.add(f'kneon{i}', '#ffffff', emit='#ffffff', strength=2.2, tex=KTEX[f'kneon{i}'], emit_tex=True)
    M.add('ksignR', '#ffffff', rough=0.6, emit='#ffffff', strength=0.35, tex=KTEX['ksignR'], emit_tex=True)


def _tex(M, name, path, emit=False):
    """hook an image into an existing material (explicit-UV quads use it 0..1)"""
    m = bpy.data.materials[name]
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(path)
    nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    if emit:
        nt.links.new(tn.outputs['Color'], bsdf.inputs['Emission Color'])


def kq(B, F, pts, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), both=True, back=None):
    """a quad in a row's frame with explicit UVs; `both` adds a reverse face 8 mm behind it (coincident opposite faces
    would share merged vertices and shade black)"""
    V = [F(*p) for p in pts]
    B.faces(B.a(m), V, [[0, 1, 2, 3]], uvs=[list(uv)])
    if both:
        P = np.array(V, float)
        n = np.cross(P[1] - P[0], P[3] - P[0])
        n = n / (np.linalg.norm(n) or 1)
        V2 = [tuple(p - n * 0.008) for p in P]
        V3 = [tuple(p + n * 0.008) for p in P]
        # put the back face on whichever side is NOT the front face's visible side: test both, keep the one behind
        B.faces(B.a(back or m), V2 if not COL_FLIP else V3, [[3, 2, 1, 0]], uvs=[[uv[3], uv[2], uv[1], uv[0]]])


def neon_sign(B, F, u, y0, i, h=2.6, out=1.0):
    """an Euljiro vertical neon sign sticking out from the facade, readable from both directions along the street"""
    v0, v1 = -0.12, -0.12 - out
    lbox(B, F, u, y0 + h / 2, (v0 + v1) / 2, 0.14, h + 0.12, out + 0.08, 'neonFrame')
    m = f'kneon{i % len(K.SHOP_NAMES)}'
    for s in (-1, 1):
        uu = u + s * 0.075
        a, b = (v0, v1) if s > 0 else (v1, v0)
        B.faces(B.a(m), [F(uu, y0, a), F(uu, y0, b), F(uu, y0 + h, b), F(uu, y0 + h, a)], [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]],
                uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)] if s > 0 else [(1, 1), (0, 1), (0, 0), (1, 0)]])
    lbox(B, F, u, y0 + h + 0.1, v0 - 0.1, 0.05, 0.05, 0.3, 'pipe')
    lbox(B, F, u, y0 - 0.1, v0 - 0.1, 0.05, 0.05, 0.3, 'pipe')


def giwa_roof(B, F, u0, w, y, d, rid, top):
    """a Korean tiled roof seen from the street: a curved front slope (flatter at the eave), the eave corners lifted
    (cheoma), a row of white tile ends along the eave, a dark ridge with raised ends, a plain back slope"""
    N = 8
    lift = lambda u: 0.35 * ((2 * (u - (u0 + w / 2)) / (w + 0.5)) ** 4)
    ue = [u0 - 0.25 + (w + 0.5) * k / N for k in range(N + 1)]
    prof = [(-1.15, 0.0), (-0.35, 0.42), (rid, top)]
    for k in range(N):
        ua, ub = ue[k], ue[k + 1]
        for j in range(2):
            (va, ya), (vb, yb) = prof[j], prof[j + 1]
            la, lb = (lift(ua), lift(ub)) if j == 0 else (0, 0)
            la2, lb2 = (lift(ua) * 0.3, lift(ub) * 0.3) if j == 0 else (0, 0)
            sa = 0 if j == 0 else 0.9
            sb = sa + math.hypot(vb - va, yb - ya)
            kq(B, F, [(ua, y + ya + la, va), (ub, y + ya + lb, va), (ub, y + yb + lb2, vb), (ua, y + yb + la2, vb)], 'giwa',
               uv=((ua / 0.5, sa / 0.5), (ub / 0.5, sa / 0.5), (ub / 0.5, sb / 0.5), (ua / 0.5, sb / 0.5)), both=True, back='giwaD')
        # the tile ends: a strip hanging under the eave edge
        kq(B, F, [(ua, y - 0.16 + lift(ua), -1.17), (ub, y - 0.16 + lift(ub), -1.17), (ub, y + 0.02 + lift(ub), -1.17), (ua, y + 0.02 + lift(ua), -1.17)],
           'tileEnd', uv=((ua / 0.5, 0), (ub / 0.5, 0), (ub / 0.5, 1), (ua / 0.5, 1)), both=False)
    kq(B, F, [(u0 - 0.25, y + top, rid), (u0 + w + 0.25, y + top, rid), (u0 + w + 0.25, y, d + 0.2), (u0 - 0.25, y, d + 0.2)], 'giwaD')
    lbox(B, F, u0 + w / 2, y + top + 0.12, rid, w + 0.2, 0.28, 0.36, 'giwaD')
    lbox(B, F, u0 + w / 2, y + top + 0.28, rid, w + 0.1, 0.06, 0.2, 'tileEnd')
    for s in (-1, 1):
        x, yy, z = F(u0 + w / 2 + s * (w / 2 + 0.05), y + top + 0.35, rid)
        lbox(B, F, u0 + w / 2 + s * (w / 2 + 0.02), y + top + 0.32, rid, 0.3, 0.42, 0.4, 'giwaD')
    # gable ends
    for uu in (u0 + 0.06, u0 + w - 0.06):
        B.faces(B.a('plaster'), [F(uu, y, -0.3), F(uu, y, d - 0.3), F(uu, y + top - 0.1, rid)], [[0, 1, 2], [2, 1, 0]])


def kroom(B, F, u0, w, d, fh, rng):
    """the ground floor room of a Korean shop: ondol floor, plaster walls, wooden ceiling, a soban with side dishes,
    a lit lattice screen at the back, a silk lantern"""
    ua, ub = u0 + 0.12, u0 + w - 0.12
    va, vb = 0.6, d - 0.05
    uc = u0 + w / 2

    def quad(pts, m):
        B.faces(B.a(m), [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 1, 0]])
    quad([(ua, 0, va), (ua, 0, vb), (ua, fh, vb), (ua, fh, va)], 'plasterB')
    quad([(ub, 0, va), (ub, 0, vb), (ub, fh, vb), (ub, fh, va)], 'plasterB')
    quad([(ua, 0, vb), (ub, 0, vb), (ub, fh, vb), (ua, fh, vb)], 'plasterB')
    quad([(ua, 0, va), (uc - 0.6, 0, va), (uc - 0.6, fh, va), (ua, fh, va)], 'plasterB')
    quad([(uc + 0.6, 0, va), (ub, 0, va), (ub, fh, va), (uc + 0.6, fh, va)], 'plasterB')
    quad([(uc - 0.6, 2.2, va), (uc + 0.6, 2.2, va), (uc + 0.6, fh, va), (uc - 0.6, fh, va)], 'plasterB')
    quad([(ua, fh - 0.06, va), (ub, fh - 0.06, va), (ub, fh - 0.06, vb), (ua, fh - 0.06, vb)], 'woodM')
    quad([(ua, 0.16, va), (ub, 0.16, va), (ub, 0.16, vb), (ua, 0.16, vb)], 'ondol')
    lbox(B, F, uc, 0.08, va + 0.05, w - 0.3, 0.16, 0.1, 'woodD')
    lbox(B, F, uc, fh - 0.25, (va + vb) / 2, w - 0.3, 0.12, 0.12, 'woodM')
    sw = min(2.4, w - 1.2)
    kq(B, F, [(uc - 0.4 - sw / 2, 0.5, vb - 0.03), (uc - 0.4 + sw / 2, 0.5, vb - 0.03), (uc - 0.4 + sw / 2, 2.2, vb - 0.03), (uc - 0.4 - sw / 2, 2.2, vb - 0.03)],
       'changho', uv=((0, 0), (sw / 0.8, 0), (sw / 0.8, 2.1), (0, 2.1)), both=False)
    vm = (va + vb) / 2
    x, y, z = F(uc, 0.16, vm)
    B.cyl(x, y, z, 0.5, 0.32, 'woodM', seg=12)
    for k, mm in enumerate(('kimchi', 'rice', 'greenV', 'kimchi', 'rice')):
        a = k * 1.25
        B.cyl(x + math.cos(a) * 0.28, 0.48, z + math.sin(a) * 0.28, 0.08, 0.05, mm, seg=8)
    for dv in (-0.75, 0.75):
        lbox(B, F, uc, 0.22, vm + dv, 0.5, 0.08, 0.45, ('noren2', 'indigo')[int(rng.random() * 2)])
    x, y, z = F(uc, fh - 0.8, vm)
    B.cyl(x, y, z, 0.2, 0.36, 'chorongR', seg=10)
    B.cyl(x, y + 0.36, z, 0.2, 0.1, 'chorongB', seg=10)


def hanok(B, F, u0, w, d, floors, rng, idx):
    """one Korean shop house: dancheong-painted posts and beams, lit lattice windows, a wooden name board,
    an Euljiro neon sign, AC units + pipes on the upper floors, a curved giwa roof with white tile ends"""
    fh = 3.0
    uc = u0 + w / 2
    for f in range(floors):
        y = f * fh
        if f == 0:
            kroom(B, F, u0, w, d, fh, rng)
        else:
            lbox(B, F, uc, y + fh / 2, d / 2 + 0.3, w - 0.1, fh, d - 0.6, ('plaster', 'plasterB')[int(rng.random() * 2)])
        for q in (u0 + 0.14, u0 + w - 0.14):
            lbox(B, F, q, y + fh / 2, 0.25, 0.26, fh, 0.26, 'kred')
        # painted beam across the top of each storey
        kq(B, F, [(u0, y + fh - 0.42, 0.1), (u0 + w, y + fh - 0.42, 0.1), (u0 + w, y + fh - 0.06, 0.1), (u0, y + fh - 0.06, 0.1)], 'dancheong',
           uv=((0, 0), (w / 1.4, 0), (w / 1.4, 1), (0, 1)), both=False)
        lbox(B, F, uc, y + fh - 0.24, 0.2, w, 0.38, 0.16, 'kgreen')
        if f == 0:
            # stone plinth, big lit lattice windows either side of the open door, the door leaf swung open
            for (a, b) in ((u0 + 0.28, uc - 0.62), (uc + 0.62, u0 + w - 0.28)):
                if b - a < 0.3:
                    continue
                lbox(B, F, (a + b) / 2, 0.3, 0.3, b - a, 0.6, 0.12, 'stone')
                kq(B, F, [(a, 0.6, 0.24), (b, 0.6, 0.24), (b, 2.25, 0.24), (a, 2.25, 0.24)], 'changho',
                   uv=((0, 0), ((b - a) / 0.8, 0), ((b - a) / 0.8, 2.0), (0, 2.0)), both=False)
            lbox(B, F, uc, 2.3, 0.28, w - 0.3, 0.1, 0.1, 'kred')
            lbox(B, F, uc - 0.95, 1.1, 0.0, 0.06, 2.1, 0.7, 'woodL')
            lbox(B, F, uc, 0.06, -0.15, 1.6, 0.12, 0.5, 'stone')
            if rng.random() > 0.4:
                pu = u0 + 0.6
                lbox(B, F, pu, 0.25, -0.3, 0.45, 0.5, 0.45, 'pot')
                lbox(B, F, pu, 0.7, -0.3, 0.55, 0.45, 0.55, 'leaf')
            # the wooden name board over the door
            sw = min(2.8, w - 0.8)
            si = idx % len(K.SHOP_NAMES)
            lbox(B, F, uc, fh + 0.05, -0.02, sw + 0.12, 0.8, 0.08, 'woodD')
            kq(B, F, [(uc - sw / 2, fh - 0.32, -0.07), (uc + sw / 2, fh - 0.32, -0.07), (uc + sw / 2, fh + 0.42, -0.07), (uc - sw / 2, fh + 0.42, -0.07)],
               f'ksign{si}', both=False)
            # silk lanterns
            for q in (u0 + 0.6, u0 + w - 0.6):
                x, yy, z = F(q, 2.2, -0.35)
                B.cyl(x, yy - 0.3, z, 0.16, 0.42, 'chorongR', seg=8)
                B.cyl(x, yy + 0.12, z, 0.16, 0.08, 'chorongB', seg=8)
                B.box(x, yy + 0.3, z, 0.03, 0.2, 0.03, 'woodD')
        else:
            # lit lattice windows, an AC unit, a pipe running up
            ww = min(2.2, w - 1.4)
            kq(B, F, [(uc - ww / 2, y + 0.8, 0.27), (uc + ww / 2, y + 0.8, 0.27), (uc + ww / 2, y + 2.2, 0.27), (uc - ww / 2, y + 2.2, 0.27)], 'changho',
               uv=((0, 0), (ww / 0.7, 0), (ww / 0.7, 2.0), (0, 2.0)), both=False)
            lbox(B, F, uc, y + 0.75, 0.24, ww + 0.2, 0.1, 0.12, 'woodD')
            if rng.random() > 0.35:
                au = u0 + w - 0.75 if rng.random() > 0.5 else u0 + 0.75
                lbox(B, F, au, y + 0.6, 0.0, 0.8, 0.55, 0.32, 'acunit')
                lbox(B, F, au, y + 0.6, -0.17, 0.5, 0.42, 0.02, 'grate')
            if rng.random() > 0.5:
                x, yy, z = F(u0 + 0.35, y, 0.16)
                B.cyl(x, yy, z, 0.04, fh, 'pipe', seg=6)
    y = floors * fh
    if rng.random() > 0.3 and w >= 3.5:
        neon_sign(B, F, u0 + 0.45 if rng.random() > 0.5 else u0 + w - 0.45, fh + 0.5, idx * 7 + 3, h=min(2.8, y - fh - 0.6), out=0.95)
    rid = d * 0.5 + 0.3
    giwa_roof(B, F, u0, w, y, d, rid, 1.75)
    # colliders: identical to the old town houses (checked by the wedge simulation)
    back = d + (1.85 if CASTLE_BEHIND[0] else 0.2)
    lcol(B, F, u0, u0 + 0.16, 0, fh, 0.2, back)
    lcol(B, F, u0 + w - 0.16, u0 + w, 0, fh, 0.2, back)
    lcol(B, F, u0, u0 + w, 0, fh, d - 0.08, back)
    lcol(B, F, u0, uc - 0.62, 0, fh, 0.2, 0.62)
    lcol(B, F, uc + 0.62, u0 + w, 0, fh, 0.2, 0.62)
    lcol(B, F, uc - 0.62, uc + 0.62, 2.25, fh, 0.2, 0.62)
    lcol(B, F, u0 + 0.16, u0 + w - 0.16, 0, 0.16, 0.62, d - 0.08)
    lcol(B, F, u0, u0 + w, fh - 0.08, y, 0.2, back)
    pts = [(u0 - 0.1, y, -0.8), (u0 + w + 0.1, y, -0.8), (u0 + w + 0.1, y + 1.75, rid), (u0 - 0.1, y + 1.75, rid),
           (u0 + w + 0.1, y + 1.75, back), (u0 - 0.1, y + 1.75, back), (u0 + w + 0.1, y, back), (u0 - 0.1, y, back)]
    colfaces(B, [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7], [0, 3, 5, 7], [1, 6, 4, 2], [0, 7, 6, 1]])


GRILLS = []


def grill_table(B, F, u, v, rng):
    """a round steel BBQ table: charcoal glowing in the middle, a grate, pork belly on it, side dishes, soju,
    an exhaust hood on a silver pipe from the ceiling, four red stools"""
    x, _, z = F(u, 0, v)
    B.cyl(x, 0.16, z, 0.09, 0.56, 'steelT', seg=10)
    B.cyl(x, 0.72, z, 0.62, 0.05, 'steelT', seg=20)
    B.cyl(x, 0.68, z, 0.24, 0.1, 'grate', seg=14)
    B.cyl(x, 0.74, z, 0.2, 0.03, 'coal', seg=14)
    B.ring(x, 0.79, z, 0.19, 0.23, 0.02, 'grate', seg=18)
    for k in range(5):
        B.box(x - 0.16 + k * 0.08, 0.795, z, 0.012, 0.012, 0.38, 'grate')
    for k in range(4):
        B.box(x - 0.09 + (k % 2) * 0.18, 0.815, z - 0.07 + (k // 2) * 0.14, 0.14, 0.02, 0.07, 'meatR' if k % 3 else 'meatC', yaw=rng.random() * 20)
    for k, mm in enumerate(('kimchi', 'greenV', 'rice', 'kimchi', 'greenV', 'rice')):
        a = k * math.pi / 3 + 0.3
        B.cyl(x + math.cos(a) * 0.43, 0.77, z + math.sin(a) * 0.43, 0.07, 0.04, mm, seg=8)
    B.cyl(x + 0.3, 0.77, z + 0.3, 0.04, 0.22, 'soju', seg=8)
    B.cyl(x + 0.3, 0.99, z + 0.3, 0.018, 0.05, 'greenV', seg=6)
    B.cyl(x, 1.75, z, 0.32, 0.35, 'steelT', seg=14, r_top=0.12)
    B.cyl(x, 2.1, z, 0.1, 1.5, 'steelT', seg=10)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        B.cyl(x + math.cos(a) * 0.85, 0.0, z + math.sin(a) * 0.85, 0.18, 0.44, 'stoolR', seg=10)
    B.collider(x - 0.62, 0, z - 0.62, x + 0.62, 0.77, z + 0.62)
    GRILLS.append((round(x, 2), round(z, 2)))


def hdisc(B, x, y, z, r, m, seg=20, both=False):
    """a horizontal disc with 0..1 UVs (for textured grates, coals, food tops)"""
    V = [(x, y, z)] + [(x + math.cos(2 * math.pi * i / seg) * r, y, z + math.sin(2 * math.pi * i / seg) * r) for i in range(seg)]
    uv0 = [(0.5, 0.5)] + [(0.5 + 0.5 * math.cos(2 * math.pi * i / seg), 0.5 + 0.5 * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    F_, U_ = [], []
    for i in range(seg):
        j = 1 + (i + 1) % seg
        F_.append([0, j, 1 + i])
        U_.append([uv0[0], uv0[j], uv0[1 + i]])
        if both:
            F_.append([0, 1 + i, j])
            U_.append([uv0[0], uv0[1 + i], uv0[j]])
    B.faces(B.a(m), V, F_, uvs=U_)


def hstrip(B, x, y, z, L, W, yaw, m):
    """a flat textured strip (a slice of pork belly) lying on a surface"""
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    P = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    V = [(x + a * c - b * s_, y, z + a * s_ + b * c) for a, b in P]
    B.faces(B.a(m), V, [[0, 3, 2, 1]], uvs=[[(0, 0), (0, 1), (1, 1), (1, 0)]])
    B.faces(B.a(m), [(vx, y - 0.012, vz) for vx, _, vz in V], [[0, 1, 2, 3]], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])


def wood_chair(B, x, z, face):
    """a plain wooden restaurant chair, its back away from the table (face = direction to the table: +1/-1 along z)"""
    B.box(x, 0.45, z, 0.42, 0.04, 0.42, 'woodC')
    for dx in (-0.18, 0.18):
        for dz in (-0.18, 0.18):
            B.box(x + dx, 0.22, z + dz, 0.035, 0.45, 0.035, 'woodC')
    bz = z - face * 0.19
    for dx in (-0.18, 0.18):
        B.box(x + dx, 0.72, bz, 0.035, 0.55, 0.035, 'woodC')
    B.box(x, 0.9, bz, 0.4, 0.12, 0.03, 'woodC')
    B.box(x, 0.66, bz, 0.4, 0.06, 0.03, 'woodC')


def bbq_table(B, F, u, v, rng, ceil=4.0):
    """a 병철이네-style BBQ table: wooden 4-seater with a round charcoal grill sunk in the middle (glowing coals,
    steel mesh, pork belly sizzling), a telescoping silver duct with a bell hood, raw belly on white plates,
    gyeran-jjim + doenjang in black ttukbaegi, naengmyeon in steel bowls, banchan, soju / cola / water bottles,
    rice bowls, a tissue box, the side drawer with scissors + chopsticks, four wooden chairs"""
    x, _, z = F(u, 0, v)
    T = 0.74
    B.box(x, T - 0.025, z, 1.5, 0.05, 0.9, 'woodM')
    B.box(x, T - 0.1, z, 1.42, 0.1, 0.82, 'woodD')
    for dx in (-0.66, 0.66):
        for dz in (-0.36, 0.36):
            B.box(x + dx, (T - 0.1) / 2, z + dz, 0.06, T - 0.1, 0.06, 'woodD')
    # the drawer (scissors + chopsticks live here)
    B.box(x + 0.5, T - 0.12, z + 0.455, 0.36, 0.09, 0.02, 'woodL')
    B.box(x + 0.5, T - 0.12, z + 0.47, 0.1, 0.02, 0.02, 'steelT')
    # the grill: steel bowl, coals, charcoal logs, the mesh, meat
    B.cyl(x, T - 0.2, z, 0.31, 0.22, 'steelT', seg=20)
    B.ring(x, T - 0.01, z, 0.3, 0.34, 0.02, 'steelT', seg=24)
    hdisc(B, x, T - 0.06, z, 0.29, 'coalT')
    for k in range(4):
        B.box(x - 0.12 + k * 0.08, T - 0.03, z + (rng.random() - 0.5) * 0.1, 0.05, 0.04, 0.34, 'charcoal', yaw=rng.random() * 40 - 20)
    hdisc(B, x, T + 0.02, z, 0.31, 'grateM', both=True)
    for k in range(3):
        hstrip(B, x - 0.1 + k * 0.1, T + 0.035, z, 0.36, 0.075, 90 + rng.random() * 12 - 6, ('bellyC', 'bellyR', 'bellyC')[k])
    # hood + telescoping duct
    B.cyl(x, 1.42, z, 0.29, 0.06, 'steelT', seg=20)
    B.cyl(x, 1.48, z, 0.28, 0.22, 'steelT', seg=20, r_top=0.11)
    B.cyl(x, 1.7, z, 0.085, 0.95, 'steelT', seg=12)
    B.cyl(x, 2.62, z, 0.105, ceil - 2.62, 'steelT', seg=12)
    B.box(x + 0.12, 1.85, z, 0.06, 0.03, 0.03, 'grate')
    # food: two sides of the table
    for sd in (-1, 1):
        zz = z + sd * 0.3
        B.cyl(x - 0.42, T, zz, 0.17, 0.02, 'plateW', seg=16)
        for k in range(3):
            hstrip(B, x - 0.42, T + 0.025 + k * 0.004, zz - 0.06 + k * 0.06, 0.28, 0.06, 0, 'bellyR')
        B.cyl(x + 0.44, T, zz, 0.075, 0.08, 'ttuk', seg=12)
        hdisc(B, x + 0.44, T + 0.081, zz, 0.065, 'eggY' if sd > 0 else 'stew', seg=12)
        B.cyl(x + 0.2, T, zz - sd * 0.02, 0.11, 0.07, 'steelT', seg=14, r_top=0.12)
        hdisc(B, x + 0.2, T + 0.065, zz - sd * 0.02, 0.105, 'noodle', seg=14)
        B.cyl(x - 0.15, T, z + sd * 0.38, 0.06, 0.012, 'plateW', seg=10)
        hdisc(B, x - 0.15, T + 0.014, z + sd * 0.38, 0.045, ('kimchi', 'sprout')[int(rng.random() * 2)], seg=10)
        B.cyl(x + 0.62, T, z + sd * 0.12, 0.045, 0.05, 'steelT', seg=10)
        B.box(x - 0.66, T + 0.01, z + sd * 0.12, 0.12, 0.02, 0.06, 'plateW')
    for k, mm in enumerate(('soju', 'soju', 'cola', 'glassW')):
        bx, bz = x - 0.6 + (k % 2) * 0.06, z - 0.05 + (k // 2) * 0.1
        if rng.random() > 0.25:
            B.cyl(bx, T, bz, 0.034, 0.17, mm, seg=8)
            B.cyl(bx, T + 0.17, bz, 0.034, 0.06, mm, seg=8, r_top=0.014)
    B.box(x + 0.66, T + 0.06, z - 0.32, 0.14, 0.12, 0.1, 'plateW')
    # chairs on the long sides
    for sd in (-1, 1):
        for du in (-0.38, 0.38):
            wood_chair(B, x + du, z + sd * 0.72, -sd)
    B.collider(x - 0.75, 0, z - 0.45, x + 0.75, T + 0.02, z + 0.45)
    GRILLS.append((round(x, 2), round(z, 2)))


def plank_wall(B, F, pts, L, H):
    kq(B, F, pts, 'planks', uv=((0, 0), (L / 1.0, 0), (L / 1.0, H / 1.0), (0, H / 1.0)))


def restaurant(B, F, u0, w, d, rng):
    """한국식당 — the Korean BBQ restaurant: hanok front with a gabled entrance canopy and hanging lantern, a carved name
    board, taegeuk windows, flower pots; inside a wooden floor, wainscot, menu board, kitchen pass, six grill tables"""
    fh = 4.0
    uc = u0 + w / 2
    ua, ub = u0 + 0.15, u0 + w - 0.15
    va, vb = 0.5, d - 0.05

    def quad(pts, m):
        B.faces(B.a(m), [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 1, 0]])
    # inside shell: warm wooden board walls, dark tile floor, wooden ceiling with beams
    H = fh
    plank_wall(B, F, [(ua, 0, va), (ua, 0, vb), (ua, H, vb), (ua, H, va)], vb - va, H)
    plank_wall(B, F, [(ub, 0, vb), (ub, 0, va), (ub, H, va), (ub, H, vb)], vb - va, H)
    plank_wall(B, F, [(ua, 0, vb), (ub, 0, vb), (ub, H, vb), (ua, H, vb)], ub - ua, H)
    quad([(ua, H - 0.05, va), (ub, H - 0.05, va), (ub, H - 0.05, vb), (ua, H - 0.05, vb)], 'woodD')
    kq(B, F, [(ua, 0.05, va), (ub, 0.05, va), (ub, 0.05, vb), (ua, 0.05, vb)], 'floorT', uv=((0, 0), ((ub - ua) / 2, 0), ((ub - ua) / 2, (vb - va) / 2), (0, (vb - va) / 2)))
    for k in range(int(w / 1.6) + 1):
        lbox(B, F, ua + k * 1.6, H - 0.2, (va + vb) / 2, 0.16, 0.24, vb - va, 'woodD')
    lbox(B, F, uc, 1.0, vb - 0.03, w - 0.3, 0.05, 0.04, 'woodD')
    # menu board on the back wall (left), warm pendant lamps
    kq(B, F, [(ua + 0.5, 2.0, vb - 0.06), (ua + 3.5, 2.0, vb - 0.06), (ua + 3.5, 3.5, vb - 0.06), (ua + 0.5, 3.5, vb - 0.06)], 'menuB', both=False)
    for k in range(6):
        x, y, z = F(ua + (k + 0.5) * (ub - ua) / 6, H - 0.9, (va + vb) / 2)
        B.cyl(x, y + 0.3, z, 0.006, H - y - 0.35, 'grate', seg=4)
        B.cyl(x, y, z, 0.18, 0.18, 'lampG', seg=12, r_top=0.06)
    # the open kitchen / side-dish bar along the back right: counter, steel top, bowls, ladles hanging, a fire
    k0, k1 = uc + 0.6, ub - 0.1
    lbox(B, F, (k0 + k1) / 2, 0.5, vb - 0.45, k1 - k0, 1.0, 0.7, 'planksBox')
    lbox(B, F, (k0 + k1) / 2, 1.03, vb - 0.45, k1 - k0 + 0.05, 0.06, 0.78, 'steelT')
    lbox(B, F, (k0 + k1) / 2, 1.45, vb - 0.12, k1 - k0, 0.04, 0.3, 'plateW')
    for k in range(int((k1 - k0) / 0.32)):
        x, y, z = F(k0 + 0.2 + k * 0.32, 1.06, vb - 0.55)
        B.cyl(x, y, z, 0.1, 0.05, 'plateW', seg=10)
        hdisc(B, x, y + 0.055, z, 0.085, ('kimchi', 'sprout', 'eggY', 'greenV')[k % 4], seg=10)
        x, y, z = F(k0 + 0.2 + k * 0.32, 1.48, vb - 0.12)
        B.cyl(x, y, z, 0.06, 0.05, ('plateW', 'ttuk')[k % 2], seg=8)
    for k in range(5):
        x, y, z = F(k1 - 0.3 - k * 0.22, 2.2, vb - 0.07)
        B.box(x, y, z, 0.02, 0.5, 0.02, 'steelT')
        B.cyl(x, y - 0.32, z, 0.05, 0.03, ('steelT', 'woodL')[k % 2], seg=8)
    x, y, z = F(k1 - 0.6, 1.06, vb - 0.3)
    B.cyl(x, y, z, 0.12, 0.05, 'coal', seg=10)
    B.collider(*[min(F(k0, 0, vb - 0.85)[i], F(k1, 0, vb)[i]) if i != 1 else 0 for i in range(3)],
               *[max(F(k0, 0, vb - 0.85)[i], F(k1, 0, vb)[i]) if i != 1 else 1.1 for i in range(3)])
    # six BBQ tables: four along the front windows (clear of the door), two at the back left
    for cu in (ua + 1.35, ua + 3.65, ub - 3.65, ub - 1.35):
        bbq_table(B, F, cu, va + 1.2, rng, ceil=H)
    for cu in (ua + 1.35, ua + 3.65):
        bbq_table(B, F, cu, va + 3.35, rng, ceil=H)
    # front: posts, plinth, taegeuk windows, the door
    for q in (u0 + 0.15, u0 + w - 0.15, uc - 0.9, uc + 0.9):
        lbox(B, F, q, fh / 2, 0.25, 0.3, fh, 0.3, 'kred')
    for (a, b) in ((u0 + 0.3, uc - 1.05), (uc + 1.05, u0 + w - 0.3)):
        lbox(B, F, (a + b) / 2, 0.35, 0.3, b - a, 0.7, 0.14, 'stone')
        n = max(1, int((b - a) / 2.0))
        for k in range(n):
            pa, pb = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            kq(B, F, [(pa, 0.7, 0.24), (pb, 0.7, 0.24), (pb, 2.7, 0.24), (pa, 2.7, 0.24)], 'taegeuk')
            lbox(B, F, pb, 1.7, 0.24, 0.08, 2.0, 0.1, 'woodD')
        quad([(a, 2.75, 0.3), (b, 2.75, 0.3), (b, fh, 0.3), (a, fh, 0.3)], 'plaster')
    quad([(uc - 0.9, 2.6, 0.3), (uc + 0.9, 2.6, 0.3), (uc + 0.9, fh, 0.3), (uc - 0.9, fh, 0.3)], 'plaster')
    kq(B, F, [(u0, fh - 0.45, 0.12), (u0 + w, fh - 0.45, 0.12), (u0 + w, fh - 0.05, 0.12), (u0, fh - 0.05, 0.12)], 'dancheong',
       uv=((0, 0), (w / 1.4, 0), (w / 1.4, 1), (0, 1)), both=False)
    for k in range(int(w / 0.7)):   # carved bracket ends (gongpo) under the eave
        lbox(B, F, u0 + 0.35 + k * 0.7, fh + 0.1, -0.05, 0.16, 0.22, 0.5, 'kgreen')
        lbox(B, F, u0 + 0.35 + k * 0.7, fh + 0.1, -0.31, 0.1, 0.1, 0.04, 'kred')
    # the main name board on the front wall
    kq(B, F, [(uc - 2.4, fh + 0.5, -0.12), (uc + 2.4, fh + 0.5, -0.12), (uc + 2.4, fh + 1.9, -0.12), (uc - 2.4, fh + 1.9, -0.12)], 'ksignR', both=False)
    lbox(B, F, uc, fh + 1.2, -0.06, 5.0, 1.6, 0.1, 'woodD')
    lbox(B, F, uc, fh + 1.2, d / 2, w - 0.2, 2.4, d - 0.6, 'plaster')
    # the gabled entrance canopy with a hanging lantern
    cy = 3.05
    for s in (-1, 1):
        lbox(B, F, uc + s * 1.1, cy / 2, -1.6, 0.18, cy, 0.18, 'kred')
        kq(B, F, [(uc, cy + 0.9, -2.0), (uc, cy + 0.9, 0.25), (uc + s * 1.55, cy, 0.25), (uc + s * 1.55, cy, -2.0)], 'giwa',
           uv=((0, 0), (4.5, 0), (4.5, 3.6), (0, 3.6)), back='giwaD')
    lbox(B, F, uc, cy + 0.95, -0.9, 0.22, 0.16, 2.4, 'giwaD')
    lbox(B, F, uc, cy - 0.15, -1.6, 2.4, 0.22, 0.22, 'kgreen')
    x, y, z = F(uc, cy - 0.7, -1.2)
    B.cyl(x, y, z, 0.24, 0.48, 'chorongR', seg=12)
    B.cyl(x, y + 0.48, z, 0.24, 0.1, 'chorongB', seg=12)
    B.box(x, y + 0.75, z, 0.03, 0.3, 0.03, 'woodD')
    for q in (u0 + 0.7, u0 + w - 0.7, uc - 1.6, uc + 1.6):
        lbox(B, F, q, 0.25, -0.35, 0.5, 0.5, 0.5, 'pot')
        x, y, z = F(q, 0.5, -0.35)
        B.sphere(x, y + 0.25, z, 0.32, 'leaf', lon=8, lat=5)
        B.sphere(x + 0.1, y + 0.45, z, 0.12, 'chorongR', lon=6, lat=4)
    y = fh + 2.4
    giwa_roof(B, F, u0, w, y, d, d * 0.5 + 0.3, 2.2)
    # colliders
    back = d + (1.85 if CASTLE_BEHIND[0] else 0.2)
    lcol(B, F, u0, u0 + 0.2, 0, fh, 0.2, back)
    lcol(B, F, u0 + w - 0.2, u0 + w, 0, fh, 0.2, back)
    lcol(B, F, u0, u0 + w, 0, fh, d - 0.08, back)
    lcol(B, F, u0, uc - 0.92, 0, fh, 0.15, 0.4)
    lcol(B, F, uc + 0.92, u0 + w, 0, fh, 0.15, 0.4)
    lcol(B, F, uc - 0.92, uc + 0.92, 2.6, fh, 0.15, 0.4)
    lcol(B, F, u0, u0 + w, fh - 0.05, y, 0.15, back)
    for s in (-1, 1):
        lcol(B, F, uc + s * 1.1 - 0.12, uc + s * 1.1 + 0.12, 0, cy, -1.72, -1.48)
    rid = d * 0.5 + 0.3
    pts = [(u0 - 0.1, y, -0.8), (u0 + w + 0.1, y, -0.8), (u0 + w + 0.1, y + 2.2, rid), (u0 - 0.1, y + 2.2, rid),
           (u0 + w + 0.1, y + 2.2, back), (u0 - 0.1, y + 2.2, back), (u0 + w + 0.1, y, back), (u0 - 0.1, y, back)]
    colfaces(B, [F(*p) for p in pts], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7], [0, 3, 5, 7], [1, 6, 4, 2], [0, 7, 6, 1]])


def build_town(M, P):
    rng = np.random.default_rng(31)
    idx = 0
    for ri, (x0, z0, x1, z1, face) in enumerate(L.ROWS):
        F, length, depth = frame_to_world(x0, z0, x1, z1, face)
        u = 0.0
        while u < length - 3.0:
            if ri == L.RESTO[0] and abs(u - L.RESTO[1]) < 0.01:
                mid = F(u + L.RESTO[2] / 2, 0, depth / 2)
                bk = F(u + L.RESTO[2] / 2, 0, depth + 1.0)
                CASTLE_BEHIND[0] = L.edge_dist(bk[0], bk[2]) < 1.6
                restaurant(P.at(mid[0], mid[2]), F, u + 0.05, L.RESTO[2] - 0.1, depth, rng)
                # fill the notch between the lower neighbour roof and the restaurant's side wall (no wedge spot)
                lcol(P.at(mid[0], mid[2]), F, u - 0.9, u + 0.3, 4.0, 8.6, -0.8, depth + (1.85 if CASTLE_BEHIND[0] else 0.2))
                u += L.RESTO[2]
                continue
            w = 4.0 + rng.random() * 2.0
            w = min(w, length - u)
            if ri == L.RESTO[0] and u < L.RESTO[1] < u + w + 3.0:
                w = L.RESTO[1] - u
            # keep every house inside one parcel
            a, b = F(u, 0, 0), F(u + w, 0, depth)
            pa, pb = (math.floor(min(a[0], b[0]) / 16), math.floor(min(a[2], b[2]) / 16)), (math.floor((max(a[0], b[0]) - 0.01) / 16), math.floor((max(a[2], b[2]) - 0.01) / 16))
            if pa != pb:
                # cut the house at the parcel line
                cut = None
                for t in np.arange(0.5, w, 0.25):
                    c = F(u + t, 0, 0)
                    if (math.floor(c[0] / 16), math.floor(c[2] / 16)) != (math.floor(a[0] / 16) if face in ('s', 'n') else math.floor(a[0] / 16), math.floor(a[2] / 16) if face in ('e', 'w') else math.floor(a[2] / 16)):
                        cut = t - 0.25
                        break
                w = max(1.5, cut if cut else w)
            mid = F(u + w / 2, 0, depth / 2)
            B = P.at(mid[0], mid[2])
            c0, c1 = F(u, 0, -1.0), F(u + w, 0, depth)
            hx0, hx1, hz0, hz1 = min(c0[0], c1[0]), max(c0[0], c1[0]), min(c0[2], c1[2]), max(c0[2], c1[2])
            if any(hx0 < t[2] and hx1 > t[0] and hz0 < t[3] and hz1 > t[1] for t in L.TOWERS):
                u += w
                continue
            bk = F(u + w / 2, 0, depth + 1.0)
            CASTLE_BEHIND[0] = L.edge_dist(bk[0], bk[2]) < 1.6
            if w >= 3.0:
                hanok(B, F, u + 0.05, w - 0.1, depth, 2 if rng.random() > 0.25 else 3, rng, idx)
                idx += 1
            u += w
    # the west street: asphalt, curbs, a centre line
    rx0, rx1, rz0, rz1 = L.ROAD
    zz = rz0
    while zz < rz1:
        z2 = min(rz1, (math.floor(zz / 16) + 1) * 16 - 0.01)
        B = P.at((rx0 + rx1) / 2, (zz + z2) / 2)
        B.quad((rx0, 0.04, zz), (rx0, 0.04, z2), (rx1, 0.04, z2), (rx1, 0.04, zz), 'asphalt')
        B.box2(rx0 - 0.25, 0, zz, rx0, 0.14, z2, 'curb')
        for k in np.arange(zz + 1.0, z2 - 1.0, 3.0):
            B.box((rx0 + rx1) / 2, 0.07, k + 0.75, 0.12, 0.02, 1.5, 'line')
        zz = z2 + 0.01
    # utility poles with wires + paper-lantern strings across the street
    for i, (x, z) in enumerate(L.POLES):
        B = P.at(x, z)
        B.cyl(x, 0, z, 0.16, 8.5, 'poleC', seg=8, r_top=0.12)
        B.collider(x - 0.18, 0, z - 0.18, x + 0.18, 8.5, z + 0.18)
        B.box(x, 7.6, z, 1.6, 0.1, 0.12, 'poleC') if x < 16 else B.box(x, 7.6, z, 0.12, 0.1, 1.6, 'poleC')
        B.cyl(x + (0.35 if x < 16 else 0), 6.6, z + (0 if x < 16 else 0.35), 0.22, 0.6, 'poleC', seg=8)
        B.box(x, 3.6, z, 0.18, 0.16, 0.18, 'lampG')
    west = [p for p in L.POLES if p[0] < 16]
    for a, b in zip(west, west[1:]):
        for off in (-0.6, 0.6):
            n = 10
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                za, zb = a[1] + (b[1] - a[1]) * t0, a[1] + (b[1] - a[1]) * t1
                sag = 0.6 * (math.sin(math.pi * t0) + math.sin(math.pi * t1)) / 2
                if math.floor(za / 16) != math.floor(zb / 16):
                    continue
                B = P.at(a[0], (za + zb) / 2)
                B.box(a[0] + off, 7.55 - sag, (za + zb) / 2, 0.025, 0.025, abs(zb - za), 'wire')
    # lantern strings over the street (from house eaves to poles)
    for (x, z) in west:
        for k in range(7):
            t = (k + 0.5) / 7
            lx = x - 0.3 - t * (x - 8.6)
            ly = 4.4 - 0.45 * math.sin(math.pi * t)
            B = P.at(lx, z)
            B.cyl(lx, ly - 0.17, z, 0.14, 0.34, 'chochinR' if k % 2 else 'chochinW', seg=8)
            B.box(lx, ly + 0.2, z, 0.02, 0.1, 0.02, 'wire')
        B = P.at((x + 8.6) / 2, z)
        B.box((x + 8.6) / 2, 4.35, z, x - 8.6, 0.015, 0.015, 'wire')
    # vending machines, benches, bicycles at the street side
    for (x, z) in ((13.4, 8.0), (13.4, 30.0), (60.0, 69.4), (52.0, -22.6)):
        B = P.at(x, z)
        face = -1 if x < 16 else 1
        B.box(x, 0.9, z, 0.75, 1.8, 0.7, 'vend')
        B.collider(x - 0.4, 0, z - 0.37, x + 0.4, 1.85, z + 0.37)
        B.box(x - 0.36 * (1 if x < 16 else 0), 1.15, z + (0 if x < 16 else -0.36), 0.03 if x < 16 else 0.6, 0.9, 0.6 if x < 16 else 0.03, 'vendGlow')
        B.box(x, 1.75, z, 0.78, 0.12, 0.72, 'vendR' if z > 10 else 'vendB')
    for (x, z) in ((12.9, 20.0), (12.9, 40.0)):
        B = P.at(x, z)
        B.box(x, 0.42, z, 0.45, 0.06, 1.6, 'woodL')
        B.collider(x - 0.23, 0, z - 0.8, x + 0.23, 0.45, z + 0.8)
        for q in (-0.65, 0.65):
            B.box(x, 0.2, z + q, 0.4, 0.4, 0.08, 'woodD')



# ───────────────────────── the castle wall: ishigaki stone, white dobei, tiled roof, corner yagura ─────────────────────────
def tex_ishigaki():
    """neat cut-stone courses (kirikomi-hagi): staggered dressed blocks, slight colour shifts, thin dark joints (wraps)"""
    n = 512
    r = np.random.default_rng(77)
    img = np.zeros((n, n, 3))
    grain = tileable(fbm2(n, n, 14, 78))
    spot = tileable(fbm2(n, n, 60, 80))
    y = 0
    rows = []
    while y < n:
        h = int(r.integers(44, 72))
        if n - y - h < 40:
            h = n - y
        rows.append((y, h))
        y += h
    for (y0, h) in rows:
        x = int(r.integers(0, 90))
        widths = []
        while sum(widths) < n:
            widths.append(int(r.integers(70, 150)))
        widths[-1] -= sum(widths) - n
        for w in widths:
            tone = 0.80 + 0.28 * r.random()
            tint = np.array((1.0, 0.98 + 0.03 * r.random(), 0.93 + 0.06 * r.random()))
            yy, xx = np.mgrid[y0:y0 + h, 0:w]
            cols = (x + xx) % n
            ex = np.minimum(xx, w - 1 - xx)
            ey = np.minimum(yy - y0, y0 + h - 1 - yy)
            e = np.minimum(ex, ey).astype(float)
            joint = np.clip(e / 3.0, 0, 1)
            bevel = 0.82 + 0.18 * np.clip(e / 10.0, 0, 1)
            light = 1.0 + 0.06 * (ey == np.minimum(yy - y0, 99)) * (yy - y0 < 6)
            base = np.array((0.60, 0.59, 0.56)) * tone * tint
            v = base[None, None, :] * (bevel * light * (0.88 + 0.22 * grain[yy, cols]))[..., None]
            v = v * (0.25 + 0.75 * joint)[..., None]
            img[yy, cols] = v
            x += w
    lich = smoothstep(0.62, 0.78, spot)[..., None] * 0.35
    img = img * (1 - lich) + np.array((0.48, 0.50, 0.40))[None, None, :] * lich
    return save_tex('ishigaki.jpg', img)


def tex_namako():
    """black-board wainscot (shitami-itabari): vertical dark boards with fine grain"""
    n = 256
    g = tileable(fbm2(n, n, 6, 81))
    x = np.arange(n)[None, :].repeat(n, 0)
    board = 0.75 + 0.25 * ((x % 32) > 1)
    c = np.array((0.11, 0.10, 0.10))[None, None, :] * (board * (0.85 + 0.3 * g))[..., None]
    return save_tex('itabari.jpg', c)


def castle_mats(M):
    M.add('ishigaki', '#ffffff', rough=0.92, tex=tex_ishigaki(), tile=4.5)
    M.add('dobei', '#ffffff', rough=0.9, tex=tex_plaster(), tile=3.0)
    M.add('blackP', '#22201E', rough=0.6)
    M.add('itabari', '#ffffff', rough=0.8, tex=tex_namako(), tile=2.0)
    M.add('window2', '#2A2622', rough=0.9)
    M.add('woodD', '#2E1E16', rough=0.8)
    M.add('slit', '#0E0C0C', rough=1.0)
    M.add('shachi', '#E8B84A', rough=0.3, metal=1.0)


def near_row(x, z, pad=3.0):
    return any(r[0] - pad < x < r[2] + pad and r[1] - pad < z < r[3] + pad for r in L.ROWS)


def castle_wall(P, e, D, _H):
    """one edge's wall in 8 m pieces of varying height, like a castle keep cut into the estate's edge:
    a curved ishigaki stone foot (12 m), then storeys of white plaster over black boards, each storey
    capped by a tiled eave that sticks out 1.5 m (the eaves are the climbing ledges, 6 m apart),
    and on top a walkway behind a dobei wall and roof"""
    horiz = e['z0'] == e['z1']
    a, b = (e['x0'], e['x1']) if horiz else (e['z0'], e['z1'])
    nx, nz = e['nx'], e['nz']

    def W(sv, y, n):
        n = max(n, 0.12)                        # never on the painted wall's plane
        return (sv, y, e['z0'] + nz * n) if horiz else (e['x0'] + nx * n, y, sv)

    def ext(sv, sgn):
        p = (sv + sgn * 0.5, 0, e['z0'] - nz * 0.5) if horiz else (e['x0'] - nx * 0.5, 0, sv + sgn * 0.5)
        return D if L.owned(p[0], p[2]) else 0.0
    a2, b2 = a - ext(a, -1), b + ext(b, 1)
    cuts = sorted(set([a2, b2] + [k * 8.0 for k in range(-8, 16) if a2 < k * 8 < b2]))
    TOP = 0.75                                  # the plaster storeys' face, measured from the line
    EAVE = 2.25                                 # how far the eaves reach
    WALK = 2.3
    SB = L.H_MIN                                # the stone foot's height
    for s0, s1 in zip(cuts, cuts[1:]):
        if s1 - s0 < 0.05:
            continue
        m = W((s0 + s1) / 2, 0, D / 2)
        B = P.at(m[0], m[2])
        H = L.wall_h(*W((min(max((s0 + s1) / 2, a), b)), 0, 0)[::2])

        def q(p0, p1, p2, p3, mat):
            B.faces(B.a(mat), [W(*p0), W(*p1), W(*p2), W(*p3)], [[0, 1, 2, 3], [3, 2, 1, 0]])

        def bx(sa, sb, ya, yb, na, nb, mat):
            p0, p1 = W(sa, ya, na), W(sb, yb, nb)
            B.box2(min(p0[0], p1[0]), ya, min(p0[2], p1[2]), max(p0[0], p1[0]), yb, max(p0[2], p1[2]), mat)

        def eave(y, na, nb, drop):
            """a tiled eave from the wall face (na, y) down-and-out to (nb, y - drop), with a ridge strip and a dark fascia"""
            q((s0, y, na), (s1, y, na), (s1, y - drop, nb), (s0, y - drop, nb), 'rooftile')
            bx(s0, s1, y - drop - 0.18, y - drop + 0.02, nb - 0.08, nb + 0.04, 'blackP')
            bx(s0, s1, y - 0.05, y + 0.16, na - 0.02, na + 0.22, 'rooftile')
        # a plain back skin just inside the line: from outside (a neighbouring parcel, the hole in the middle)
        # the wall reads as one solid castle wall instead of the inside of a stage set
        q((s0, -0.2, 0.16), (s1, -0.2, 0.16), (s1, H + 2.4, 0.16), (s0, H + 2.4, 0.16), 'dobei')
        # the stone foot: a gentle concave curve
        prof = [(0.0, D)] + [(SB * k / 6, TOP + (D - TOP) * (1 - k / 6) ** 1.8) for k in range(1, 7)]
        for (y0, n0), (y1, n1) in zip(prof, prof[1:]):
            q((s0, y0, n0), (s1, y0, n0), (s1, y1, n1), (s0, y1, n1), 'ishigaki')
            for sv in (s0, s1):
                q((sv, y0, 0.02), (sv, y0, n0), (sv, y1, n1), (sv, y1, 0.02), 'ishigaki')
        # storeys above the stone (6 m each): black boards below, white plaster above, a pair of lattice windows
        y = SB
        while y < H - 0.01:
            y1 = min(H, y + 6.0)
            q((s0, y, TOP), (s1, y, TOP), (s1, y + 1.6, TOP), (s0, y + 1.6, TOP), 'itabari')
            q((s0, y + 1.6, TOP), (s1, y + 1.6, TOP), (s1, y1, TOP), (s0, y1, TOP), 'dobei')
            for sv in (s0, s1):
                q((sv, y, 0.02), (sv, y, TOP), (sv, y1, TOP), (sv, y1, 0.02), 'dobei')
            if s1 - s0 > 5:
                for c in (s0 + (s1 - s0) * 0.3, s0 + (s1 - s0) * 0.7):
                    bx(c - 0.65, c + 0.65, y + 2.6, y + 3.7, TOP, TOP + 0.04, 'window2')
            y = y1
        # an eave on the stone and at every storey line: the climbing ledges
        y = SB
        while y < H - 0.01:
            eave(y + 0.05, TOP, EAVE, 0.55)
            y += 6.0
        # the walkway, dobei and its roof on top
        bx(s0, s1, H - 0.3, H, 0.02, WALK, 'stone')
        lo, hi = 0.05, 0.45
        bx(s0, s1, H + 0.005, H + 2.3, lo, hi, 'dobei')
        bx(s0, s1, H + 0.01, H + 0.6, hi, hi + 0.02, 'itabari')
        sv = math.ceil(s0 / 2.0) * 2.0 + 1.0
        k = 0
        while sv < s1 - 0.4:
            if sv - 0.3 > s0:
                if k % 2:
                    q((sv - 0.2, H + 1.1, hi + 0.03), (sv + 0.2, H + 1.1, hi + 0.03), (sv + 0.2, H + 1.5, hi + 0.03), (sv - 0.2, H + 1.5, hi + 0.03), 'slit')
                else:
                    B.faces(B.a('slit'), [W(sv - 0.24, H + 1.1, hi + 0.03), W(sv + 0.24, H + 1.1, hi + 0.03), W(sv, H + 1.54, hi + 0.03)], [[0, 1, 2], [2, 1, 0]])
            sv += 2.0
            k += 1
        # colliders: plain boxes only (no slopes, no V-shaped gaps): stepped stone foot, storeys, a flat ledge at every
        # eave, the walkway, the dobei and its roof as one block
        def cb(ya, yb, na, nb):
            p0, p1 = W(s0, ya, na), W(s1, yb, nb)
            B.box2(min(p0[0], p1[0]), ya, min(p0[2], p1[2]), max(p0[0], p1[0]), yb, max(p0[2], p1[2]), None, collide=True)
        cb(0, 4, 0.12, 1.58)
        cb(4, 8, 0.12, 1.08)
        cb(8, SB, 0.12, 0.8)
        if H > SB:
            cb(SB, H - 0.3, 0.12, TOP)
        y = SB
        while y < H - 0.01:
            cb(y - 0.5, y - 0.15, TOP - 0.05, EAVE)
            y += 6.0
        cb(H - 0.3, H, 0.12, WALK)
        cb(H, H + 2.8, 0.12, 0.45)
        ry = H + 2.75
        q((s0, ry, 0.25), (s1, ry, 0.25), (s1, H + 2.25, 1.05), (s0, H + 2.25, 1.05), 'rooftile')
        q((s0, ry, 0.25), (s1, ry, 0.25), (s1, H + 2.4, 0.02), (s0, H + 2.4, 0.02), 'rooftile')
        bx(s0, s1, ry - 0.05, ry + 0.2, 0.1, 0.4, 'rooftile')


def hip_roof(B, cx, cz, y, w0, w1, h, m):
    """a square hip roof from half-width w0 (eave) up to w1 at height h"""
    a = [(cx - w0, y, cz - w0), (cx + w0, y, cz - w0), (cx + w0, y, cz + w0), (cx - w0, y, cz + w0)]
    b = [(cx - w1, y + h, cz - w1), (cx + w1, y + h, cz - w1), (cx + w1, y + h, cz + w1), (cx - w1, y + h, cz + w1)]
    vs = a + b
    fs = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]
    B.faces(B.a(m), vs, fs + [f[::-1] for f in fs])


def yagura(B, x0, z0, x1, z1, H):
    """a corner keep: stone foot, plaster storeys with an eave all round every 6 m, a two-storey turret on top"""
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    hw = (x1 - x0) / 2
    SB = L.H_MIN
    base = min(H, SB)
    frustum(B, cx, 0, cz, hw * 2 - 0.3, hw * 2 - 0.3, hw * 2 - 1.2, hw * 2 - 1.2, base, 'ishigaki')
    w = hw * 2 - 1.2
    y = base
    while y < H - 0.01:
        y1 = min(H, y + 6.0)
        B.box(cx, y + 0.8, cz, w, 1.6, w, 'itabari')
        B.box(cx, (y + 1.6 + y1) / 2, cz, w, y1 - y - 1.6, w, 'dobei')
        y = y1
    y = base
    while y < H - 0.01:
        hip_roof(B, cx, cz, y - 0.5, hw - 0.15, w / 2, 0.55, 'rooftile')
        y += 6.0
    B.box(cx, H + 0.15, cz, w + 0.2, 0.3, w + 0.2, 'stone')
    # colliders: the keep as one box, a flat ledge all round at every eave, the turret as a box
    B.box2(x0 + 0.15, 0, z0 + 0.15, x1 - 0.15, base, z1 - 0.15, None, collide=True)
    B.box2(cx - w / 2, base, cz - w / 2, cx + w / 2, H + 0.3, cz + w / 2, None, collide=True)
    yy = base
    while yy < H - 0.01:
        B.box2(x0 + 0.15, yy - 0.5, z0 + 0.15, x1 - 0.15, yy - 0.15, z1 - 0.15, None, collide=True)
        yy += 6.0
    B.box2(cx - (hw - 0.9), H + 0.3, cz - (hw - 0.9), cx + (hw - 0.9), H + 0.3 + 9.0, cz + (hw - 0.9), None, collide=True)
    y = H + 0.3
    f1 = hw - 0.9
    B.box(cx, y + 1.6, cz, f1 * 2, 3.2, f1 * 2, 'dobei')
    B.box(cx, y + 0.4, cz, f1 * 2 + 0.04, 0.8, f1 * 2 + 0.04, 'itabari')
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in (-1, 1):
            px, pz = cx + dx * (f1 + 0.02) + dz * k * 1.2, cz + dz * (f1 + 0.02) + dx * k * 1.2
            B.box(px, y + 2.0, pz, 0.9 if dz else 0.06, 0.9, 0.06 if dz else 0.9, 'slit')
    hip_roof(B, cx, cz, y + 3.2, hw - 0.15, f1 - 0.9, 1.3, 'rooftile')
    y2 = y + 4.5
    f2 = f1 - 1.0
    B.box(cx, y2 + 1.25, cz, f2 * 2, 2.5, f2 * 2, 'dobei')
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        B.box(cx + dx * (f2 + 0.02), y2 + 1.5, cz + dz * (f2 + 0.02), 1.4 if dz else 0.06, 0.8, 0.06 if dz else 1.4, 'slit')
    hip_roof(B, cx, cz, y2 + 2.5, f2 + 1.0, 0.25, 2.0, 'rooftile')
    B.box(cx, y2 + 4.55, cz, 1.6, 0.18, 0.3, 'rooftile')
    for k in (-1, 1):
        B.box(cx + k * 0.75, y2 + 4.85, cz, 0.18, 0.45, 0.14, 'shachi')


def build_castle():
    print('castle')
    M = scene()
    common_mats(M)
    castle_mats(M)
    P = PB(M)
    for e in L.EDGES:
        castle_wall(P, e, L.CASTLE_D, L.CASTLE_H)
    for (x0, z0, x1, z1) in L.TOWERS:
        # as tall as the tallest wall that meets this corner
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        hs = [L.wall_h(x, z) for x, z in ((x0 + 0.01, cz), (x1 - 0.01, cz), (cx, z0 + 0.01), (cx, z1 - 0.01)) if L.edge_dist(x, z) < 0.1]
        yagura(P.at(cx, cz), x0, z0, x1, z1, max(hs or [L.H_MIN]) + 6.0)
    P.emit('castle')
    finish('castle')


OUTER_TOP = 160.0      # the outer wall's ridge
OUTER_SPLIT = 88.0     # everything above this goes into walls_hi.glb (a stricter height limit would only hide that part)


def build_walls():
    """the OUTER wall: a sheer cliff of dressed stone blocks with white plaster bands and tiled eaves every 12 m,
    rising behind the castle walls to 160 m and capped by a great tiled roof - no painted backdrop, no ceiling.
    The eaves are flat ledges: a ninja who reaches the castle walkway can keep climbing."""
    print('walls')
    for part in ('lo', 'hi'):
        M = scene()
        common_mats(M)
        castle_mats(M)
        M.add('oblock', '#ffffff', rough=0.9, tex=tex_ishigaki(), tile=7.0)
        out = {part: (M, PB(M))}
        outer_wall(out)
        out[part][1].emit('walls' if part == 'lo' else 'walls_hi')
        finish('walls' if part == 'lo' else 'walls_hi')


def outer_wall(out):
    D = 0.06            # the face's distance from the line
    EAVE = 1.5
    for e in L.EDGES:
        horiz = e['z0'] == e['z1']
        a, b = (e['x0'], e['x1']) if horiz else (e['z0'], e['z1'])
        nx, nz = e['nx'], e['nz']

        def W(sv, y, n):
            return (sv, y, e['z0'] + nz * n) if horiz else (e['x0'] + nx * n, y, sv)

        def ext(sv, sgn):
            p = (sv + sgn * 0.5, 0, e['z0'] - nz * 0.5) if horiz else (e['x0'] - nx * 0.5, 0, sv + sgn * 0.5)
            return EAVE + 0.2 if L.owned(p[0], p[2]) else 0.0
        a2, b2 = a - ext(a, -1), b + ext(b, 1)
        cuts = sorted(set([a2, b2] + [k * 8.0 for k in range(-8, 16) if a2 < k * 8 < b2]))
        for s0, s1 in zip(cuts, cuts[1:]):
            if s1 - s0 < 0.05:
                continue
            m = W((s0 + s1) / 2, 0, 0.5)
            mid = W(min(max((s0 + s1) / 2, a), b), 0, 0)
            H = L.wall_h(mid[0], mid[2])
            near_tower = any(t[0] - 1 < mid[0] < t[2] + 1 and t[1] - 1 < mid[2] < t[3] + 1 for t in L.TOWERS)
            y0 = (H + 16.0 if near_tower else H + 4.0)
            y0 = 12.0 * math.ceil(y0 / 12.0)

            def put(ya, yb):
                return [(part, max(ya, lo), min(yb, hi)) for part, lo, hi in (('lo', -1, OUTER_SPLIT), ('hi', OUTER_SPLIT, 999)) if part in out and min(yb, hi) > max(ya, lo)]

            def q(ya, yb, na, nb, mat, part_override=None):
                for part, ya2, yb2 in put(ya, yb):
                    B = out[part][1].at(m[0], m[2])
                    vs = [W(s0, ya2, na), W(s1, ya2, na), W(s1, yb2, nb), W(s0, yb2, nb)]
                    B.faces(B.a(mat), vs, [[0, 1, 2, 3], [3, 2, 1, 0]])

            def bx(ya, yb, na, nb, mat, collide=False):
                for part, ya2, yb2 in put(ya, yb):
                    B = out[part][1].at(m[0], m[2])
                    p0, p1 = W(s0, ya2, na), W(s1, yb2, nb)
                    B.box2(min(p0[0], p1[0]), ya2, min(p0[2], p1[2]), max(p0[0], p1[0]), yb2, max(p0[2], p1[2]), mat, collide=collide)
            # the sheer face of blocks, all the way up (behind the castle it is hidden; above it, it is the sky line)
            q(-0.5, OUTER_TOP, D, D, 'oblock')
            for sv in (s0, s1):      # thin end caps
                for part, ya2, yb2 in put(-0.5, OUTER_TOP):
                    B = out[part][1].at(m[0], m[2])
                    B.faces(B.a('oblock'), [W(sv, ya2, 0.0), W(sv, ya2, D), W(sv, yb2, D), W(sv, yb2, 0.0)], [[0, 1, 2, 3], [3, 2, 1, 0]])
            # a solid collider for the whole face (nobody leaves the estate)
            bx(-0.5, OUTER_TOP + 3, 0.0, D, None, collide=True)
            # tiers above the castle: 8 m of blocks, then a 3 m white plaster band with arrow slits, then a tiled eave
            y = y0
            while y < OUTER_TOP - 6:
                bx(y + 8.0, y + 11.0, D, D + 0.12, 'dobei')
                bx(y + 8.0, y + 8.6, D + 0.12, D + 0.14, 'itabari')
                sv = math.ceil(s0 / 2.5) * 2.5 + 1.25
                while sv < s1 - 0.4:
                    if sv - 0.4 > s0:
                        for part, ya2, yb2 in put(y + 9.4, y + 10.0):
                            B = out[part][1].at(m[0], m[2])
                            B.faces(B.a('slit'), [W(sv - 0.25, ya2, D + 0.15), W(sv + 0.25, ya2, D + 0.15), W(sv + 0.25, yb2, D + 0.15), W(sv - 0.25, yb2, D + 0.15)], [[0, 1, 2, 3], [3, 2, 1, 0]])
                    sv += 2.5
                ye = y + 12.0
                q(ye + 0.05, ye - 0.55, D + 0.1, EAVE, 'rooftile')
                bx(ye - 0.75, ye - 0.53, EAVE - 0.1, EAVE + 0.04, 'blackP')
                bx(ye - 0.05, ye + 0.18, D, D + 0.3, 'rooftile')
                bx(ye - 0.6, ye - 0.25, D, EAVE, None, collide=True)       # the ledge
                y = ye
            # the great roof on top
            q(OUTER_TOP, OUTER_TOP - 1.6, D, 3.0, 'rooftile')
            bx(OUTER_TOP - 1.85, OUTER_TOP - 1.55, 2.85, 3.05, 'blackP')
            bx(OUTER_TOP - 0.1, OUTER_TOP + 0.5, 0.0, 0.5, 'rooftile')
            bx(OUTER_TOP + 0.5, OUTER_TOP + 0.9, 0.0, 0.2, 'shachi')


def draw_ui():
    """flat, readable UI pictures (supersampled)"""
    print('ui')
    SS = 3

    def canvas(n=256):
        im = Image.new('RGBA', (n * SS, n * SS), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)

    def save(im, n, name):
        im.resize((n, n), Image.LANCZOS).save(os.path.join(IMAGES, name))

    def heart(d, cx, cy, r, fill, outline=None):
        pts = []
        for k in range(80):
            tt = 2 * math.pi * k / 80
            x = 16 * math.sin(tt) ** 3
            y = 13 * math.cos(tt) - 5 * math.cos(2 * tt) - 2 * math.cos(3 * tt) - math.cos(4 * tt)
            pts.append((cx + x * r / 16, cy - y * r / 16))
        d.polygon(pts, fill=fill, outline=outline, width=6 * SS if outline else 0)
    im, d = canvas(128)
    heart(d, 64 * SS, 62 * SS, 52 * SS, (235, 50, 70, 255), (255, 255, 255, 255))
    d.ellipse([34 * SS, 34 * SS, 52 * SS, 50 * SS], fill=(255, 170, 180, 255))
    save(im, 128, 'heart_full.png')
    im, d = canvas(128)
    heart(d, 64 * SS, 62 * SS, 52 * SS, (40, 30, 40, 180), (255, 255, 255, 200))
    save(im, 128, 'heart_empty.png')
    # the guard shield (防)
    im, d = canvas(128)
    d.polygon([(64 * SS, 10 * SS), (112 * SS, 28 * SS), (104 * SS, 82 * SS), (64 * SS, 118 * SS), (24 * SS, 82 * SS), (16 * SS, 28 * SS)], fill=(60, 130, 220, 255), outline=(255, 255, 255, 255), width=6 * SS)
    from PIL import ImageFont
    F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    d.text((64 * SS, 60 * SS), '防', fill=(255, 255, 255, 255), font=ImageFont.truetype(F, 56 * SS, index=0), anchor='mm')
    save(im, 128, 'guard.png')
    # swords (icons)
    cols = [(184, 145, 90), (216, 221, 226), (154, 163, 172), (255, 122, 42), (255, 224, 122)]
    for i, c in enumerate(cols):
        im, d = canvas(128)
        w = [7, 6, 12, 9, 11][i]
        d.polygon([(30 * SS, 98 * SS), (98 * SS - w * SS, 22 * SS), (106 * SS, 22 * SS), (106 * SS, 30 * SS - 0 + w * SS), (38 * SS, 106 * SS)], fill=c + (255,), outline=(30, 30, 40, 255), width=2 * SS)
        d.line([(22 * SS, 86 * SS), (50 * SS, 114 * SS)], fill=(212, 166, 58, 255) if i else (90, 60, 30, 255), width=8 * SS)
        d.line([(12 * SS, 116 * SS), (34 * SS, 94 * SS)], fill=(60, 40, 80, 255), width=10 * SS)
        if i >= 3:
            for k in range(6):
                x = 40 + k * 11
                d.ellipse([(x - 4) * SS, (96 - k * 11 - 4) * SS, (x + 4) * SS, (96 - k * 11 + 4) * SS], fill=(255, 240, 160, 200))
        pass  # sword icons are rendered from the models (swordicons)
    # upgrade icons
    def arrow_up(d, col):
        d.polygon([(128 * SS, 30 * SS), (200 * SS, 110 * SS), (160 * SS, 110 * SS), (160 * SS, 210 * SS), (96 * SS, 210 * SS), (96 * SS, 110 * SS), (56 * SS, 110 * SS)], fill=col)
    im, d = canvas()
    arrow_up(d, (90, 200, 255, 255))
    d.ellipse([88 * SS, 214 * SS, 168 * SS, 240 * SS], fill=(255, 255, 255, 120))
    save(im, 256, 'up_jump.png')
    im, d = canvas()
    d.polygon([(140 * SS, 20 * SS), (70 * SS, 140 * SS), (124 * SS, 140 * SS), (104 * SS, 236 * SS), (190 * SS, 108 * SS), (134 * SS, 108 * SS)], fill=(255, 200, 60, 255))
    save(im, 256, 'up_power.png')
    im, d = canvas()
    for k in range(3):
        y = 60 + k * 50
        d.polygon([((40 + k * 20) * SS, y * SS), ((150 + k * 20) * SS, y * SS), ((210 + k * 10) * SS, (y + 20) * SS), ((150 + k * 20) * SS, (y + 40) * SS), ((40 + k * 20) * SS, (y + 40) * SS)], fill=(120, 255, 160, 255 - k * 50))
    save(im, 256, 'up_speed.png')
    im, d = canvas()
    d.polygon([(128 * SS, 20 * SS), (220 * SS, 54 * SS), (206 * SS, 160 * SS), (128 * SS, 236 * SS), (50 * SS, 160 * SS), (36 * SS, 54 * SS)], fill=(60, 130, 220, 255), outline=(255, 255, 255, 255), width=8 * SS)
    save(im, 256, 'up_guard.png')
    im, d = canvas()
    d.arc([30 * SS, 30 * SS, 226 * SS, 226 * SS], 200, 340, fill=(255, 255, 255, 255), width=14 * SS)
    d.arc([60 * SS, 60 * SS, 196 * SS, 196 * SS], 200, 340, fill=(190, 230, 255, 220), width=10 * SS)
    d.line([(128 * SS, 230 * SS), (128 * SS, 120 * SS)], fill=(255, 210, 80, 255), width=14 * SS)
    save(im, 256, 'up_reach.png')
    # how-to pictures: a little figure, a falling building
    def figure(d, x, y, s, col=(40, 90, 200, 255)):
        d.ellipse([(x - 9 * s) * SS, (y - 60 * s) * SS, (x + 9 * s) * SS, (y - 42 * s) * SS], fill=col)
        d.line([(x * SS, (y - 42 * s) * SS), (x * SS, (y - 16 * s) * SS)], fill=col, width=int(7 * s * SS))
        d.line([(x * SS, (y - 16 * s) * SS), ((x - 10 * s) * SS, y * SS)], fill=col, width=int(6 * s * SS))
        d.line([(x * SS, (y - 16 * s) * SS), ((x + 10 * s) * SS, y * SS)], fill=col, width=int(6 * s * SS))

    def tower(d, x, ybot, floors, w=70):
        for k in range(floors):
            y1 = ybot - k * 26
            d.rectangle([(x - w / 2) * SS, (y1 - 22) * SS, (x + w / 2) * SS, y1 * SS], fill=(240, 236, 226, 255), outline=(60, 50, 50, 255), width=2 * SS)
            d.polygon([((x - w / 2 - 12) * SS, (y1 - 22) * SS), ((x + w / 2 + 12) * SS, (y1 - 22) * SS), ((x + w / 2 - 4) * SS, (y1 - 30) * SS), ((x - w / 2 + 4) * SS, (y1 - 30) * SS)], fill=(50, 54, 60, 255))
            d.rectangle([(x - 6) * SS, (y1 - 18) * SS, (x + 6) * SS, (y1 - 4) * SS], fill=(190, 40, 30, 255))
    for name in ('howto_jump', 'howto_slash', 'howto_guard'):
        im, d = canvas()
        d.rounded_rectangle([4 * SS, 4 * SS, 252 * SS, 252 * SS], 24 * SS, fill=(110, 170, 235, 255))
        d.rectangle([4 * SS, 220 * SS, 252 * SS, 252 * SS], fill=(160, 150, 135, 255))
        if name == 'howto_jump':
            tower(d, 128, 90, 3)
            figure(d, 128, 200, 1.2)
            d.line([(128 * SS, 214 * SS), (128 * SS, 236 * SS)], fill=(255, 255, 255, 200), width=4 * SS)
            arrow = [(128, 112), (146, 134), (136, 134), (136, 150), (120, 150), (120, 134), (110, 134)]
            d.polygon([(x * SS, y * SS) for x, y in arrow], fill=(255, 220, 80, 255))
        elif name == 'howto_slash':
            tower(d, 128, 120, 3)
            figure(d, 128, 186, 1.2)
            d.arc([86 * SS, 96 * SS, 170 * SS, 170 * SS], 200, 340, fill=(255, 255, 255, 255), width=8 * SS)
            for k in range(6):
                a = k * 1.05
                d.polygon([((128 + math.cos(a) * 30) * SS, (118 + math.sin(a) * 10) * SS), ((136 + math.cos(a) * 44) * SS, (124 + math.sin(a) * 16) * SS), ((124 + math.cos(a) * 40) * SS, (128 + math.sin(a) * 14) * SS)], fill=(240, 236, 226, 255))
        else:
            tower(d, 128, 120, 3)
            figure(d, 128, 210, 1.2)
            d.polygon([(128 * SS, 128 * SS), (156 * SS, 138 * SS), (152 * SS, 166 * SS), (128 * SS, 180 * SS), (104 * SS, 166 * SS), (100 * SS, 138 * SS)], fill=(60, 130, 220, 255), outline=(255, 255, 255, 255), width=4 * SS)
            for k in range(3):
                d.line([((96 + k * 32) * SS, 64 * SS), ((96 + k * 32) * SS, 30 * SS)], fill=(255, 255, 255, 230), width=5 * SS)
                d.polygon([((88 + k * 32) * SS, 36 * SS), ((104 + k * 32) * SS, 36 * SS), ((96 + k * 32) * SS, 22 * SS)], fill=(255, 255, 255, 230))
        save(im, 256, name + '.png')


PARTS = {'swordicons': render_sword_icons, 'ui': draw_ui, 'plaza': build_plaza, 'walls': build_walls, 'buildings': build_buildings, 'debris': build_debris, 'swords': build_swords, 'fx': build_fx, 'portal': build_portal, 'castle': build_castle, 'worm': build_worm}

if __name__ == '__main__':
    L.write_ts()
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
    print('done', REPORT)
