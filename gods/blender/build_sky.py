"""
WOW SKY ACES — every model for the estate (-29,130). Run: python3 gods/blender/build_sky.py [part ...]
  terrain.glb        the smooth mountain/lake terrain, one baked photo-style texture (snow, rock, forest, meadow, lake bed)
  nature.glb         pines, wildflowers, the airstrip, the pilot HQ, a lodge and a dock
  walls.glb          painted far peaks + sky on every edge up to the height limit (nothing outside shows)
  jet_0..4.glb       the player's plane, five evolutions (nose +z, ~2.2 m)
  drone.glb          enemy fighter · bomber.glb boss
  missile.glb · bullet.glb · puff.glb · boom.glb · flare.glb
  images: icons + how-to pictures
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
GODS = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(GODS, '..'))
sys.path.insert(0, os.path.join(REPO, 'blender'))
sys.path.insert(0, HERE)
import bpy  # noqa
import common as C  # noqa
from common import Mats, Builder, export, tri_count  # noqa
import sky_layout as L  # noqa

C.TEX_DIR = os.path.join(HERE, 'textures')
C.MODELS = os.path.join(GODS, 'models')
IMAGES = os.path.join(GODS, 'images')
os.makedirs(C.TEX_DIR, exist_ok=True)
os.makedirs(C.MODELS, exist_ok=True)
REPORT = {}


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


def h1(i, s):
    return L._hash(i, 0, s)


# ───────────────────────── helpers ─────────────────────────
def slab(B, pts, y0, y1, m):
    """extrude a convex polygon given in (x, z) between y0 and y1"""
    n = len(pts)
    vs = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    fs = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    B.faces(B.a(m), vs, fs)


def loft(B, secs, m, seg=8, flat=1.0):
    """a body along z: secs = [(z, rx, ry, yc)], elliptic rings"""
    vs = []
    for (z, rx, ry, yc) in secs:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append((math.cos(a) * rx, yc + math.sin(a) * ry * (flat if math.sin(a) < 0 else 1), z))
    fs = []
    for k in range(len(secs) - 1):
        for i in range(seg):
            a0, a1 = k * seg + i, k * seg + (i + 1) % seg
            fs.append([a0, a0 + seg, a1 + seg, a1])
    fs.append(list(range(seg)))
    last = (len(secs) - 1) * seg
    fs.append(list(range(last, last + seg))[::-1])
    B.faces(B.a(m), vs, fs)


def wing(B, root_z0, root_z1, tip_x, tip_z0, tip_z1, y, th, m, side=(1, -1), dihedral=0.0, root_x=0.12):
    for s in side:
        pts = [(s * root_x, root_z1), (s * tip_x, tip_z1), (s * tip_x, tip_z0), (s * root_x, root_z0)]
        if s < 0:
            pts = pts[::-1]
        vs0 = [(x, y + abs(x) * dihedral, z) for x, z in pts]
        n = 4
        vs = [(x, yy - th / 2, z) for x, yy, z in vs0] + [(x, yy + th / 2, z) for x, yy, z in vs0]
        fs = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        B.faces(B.a(m), vs, fs)


def fin(B, z0, z1, ztip0, ztip1, h, x, m, th=0.05, cant=0.0):
    pts = [(z1, 0.0), (ztip1, h), (ztip0, h), (z0, 0.0)]
    vs = []
    for dx in (-th / 2, th / 2):
        for z, yy in pts:
            vs.append((x + dx + yy * cant, 0.08 + yy, z))
    fs = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
    B.faces(B.a(m), vs, fs)


def mats_plane(M, body, trim, dark='#2A2E36', glow='#FF8A2A'):
    M.add('body', body, metal=0.3, rough=0.5)
    M.add('trim', trim, metal=0.3, rough=0.45)
    M.add('dark', dark, metal=0.4, rough=0.6)
    M.add('glass', '#7FD8FF', metal=0.3, rough=0.1, emit='#3FA8E8', strength=0.6)
    M.add('flame', '#FFB347', emit=glow, strength=6)


# ───────────────────────── helpers ─────────────────────────
from scipy.ndimage import zoom as nd_zoom, gaussian_filter


def unlit(M, name, tex, strength=1.0):
    """an emissive-only textured material (looks the same in any light)"""
    M.add(name, '#ffffff', rough=1.0, tex=tex, emit_tex=True, strength=strength)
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


def parcel_of(x, z):
    return (math.floor(x / 16), math.floor(z / 16))


class PB:
    """one Builder per parcel so every mesh stays inside its parcel"""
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


def fits(x0, z0, x1, z1):
    """a footprint fully inside one owned parcel"""
    k = parcel_of(x0 + 0.001, z0 + 0.001)
    return k == parcel_of(x1 - 0.001, z1 - 0.001) and k in L.CSET


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise2(h, w, cell, seed):
    """smooth value noise (0..1) at h x w pixels with features ~cell pixels"""
    rng = np.random.default_rng(seed)
    gh_, gw = max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)
    g = rng.random((gh_, gw))
    z = nd_zoom(g, (h / (gh_ - 3) * 1.0, w / (gw - 3) * 1.0), order=3)
    return np.clip(z[:h, :w], 0, 1)


def fbm2(h, w, cell, seed, o=4):
    t = np.zeros((h, w))
    amp, n = 0.5, 0
    for k in range(o):
        t += amp * noise2(h, w, max(2, cell / (2 ** k)), seed + k * 13)
        n += amp
        amp *= 0.5
    return t / n


CORNER = np.array(L.CORNER)          # [z][x] heights at the 1 m grid corners
PPM = 10                              # terrain texture pixels per metre


def height_at(x, z):
    """bilinear terrain height at any point"""
    fx, fz = x - L.GX0, z - L.GZ0
    i, j = int(min(max(math.floor(fx), 0), L.GNX - 1)), int(min(max(math.floor(fz), 0), L.GNZ - 1))
    u, v = fx - i, fz - j
    c = CORNER
    return (c[j][i] * (1 - u) * (1 - v) + c[j][i + 1] * u * (1 - v) + c[j + 1][i] * (1 - u) * v + c[j + 1][i + 1] * u * v)


def slope_at(x, z):
    e = 0.5
    return math.hypot(height_at(x + e, z) - height_at(x - e, z), height_at(x, z + e) - height_at(x, z - e)) / (2 * e)


# ───────────────────────── the terrain texture (baked, top-down) ─────────────────────────
def bake_terrain():
    W, H = L.GNX * PPM, L.GNZ * PPM
    # heights per pixel (image row 0 = north = high z)
    hi = nd_zoom(CORNER, (H / L.GNZ, W / L.GNX), order=1)[:H, :W]
    hi = np.flipud(hi)
    gy, gx = np.gradient(hi, 1.0 / PPM)
    slope = np.hypot(gx, gy)
    n1 = fbm2(H, W, 120, 1)
    n2 = fbm2(H, W, 40, 2)
    n3 = fbm2(H, W, 8, 3)
    wy = L.WATER_Y
    col = np.zeros((H, W, 3))
    meadow = np.array((0.38, 0.60, 0.22))
    meadow2 = np.array((0.52, 0.66, 0.26))
    forest = np.array((0.10, 0.27, 0.13))
    forest2 = np.array((0.16, 0.33, 0.15))
    rock = np.array((0.46, 0.45, 0.44))
    rock2 = np.array((0.34, 0.33, 0.34))
    scree = np.array((0.62, 0.60, 0.56))
    snow = np.array((0.94, 0.96, 0.99))
    pebble = np.array((0.66, 0.63, 0.56))
    bed = np.array((0.30, 0.46, 0.36))
    deep = np.array((0.10, 0.24, 0.28))
    m = (n2[..., None] * meadow + (1 - n2[..., None]) * meadow2)
    col[:] = m
    fw = smoothstep(0.36, 0.5, n1) * smoothstep(wy + 0.4, wy + 2.0, hi) * (1 - smoothstep(30, 42, hi))
    fw *= (1 - smoothstep(5.5, 7.5, slope))
    # the airstrip meadow stays open
    yy, xx = np.mgrid[0:H, 0:W]
    px = xx / PPM + L.GX0
    pz = (H - 1 - yy) / PPM + L.GZ0
    m0, m1, m2, m3 = L.MEADOW
    fw *= 1 - ((px > m0) & (px < m1) & (pz > m2) & (pz < m3 - 2))
    fcol = n3[..., None] * forest + (1 - n3[..., None]) * forest2
    col = col * (1 - fw[..., None]) + fcol * fw[..., None]
    strata = 0.5 + 0.5 * np.sin(hi * 1.7 + n2 * 6)
    rcol = rock * strata[..., None] + rock2 * (1 - strata[..., None])
    rcol = rcol * (0.85 + 0.3 * n3[..., None])
    rw = np.maximum(smoothstep(6.0, 9.0, slope) * smoothstep(wy + 4, wy + 12, hi), smoothstep(26, 40, hi) * 0.9)
    col = col * (1 - rw[..., None]) + rcol * rw[..., None]
    sw = smoothstep(2.0, 4.0, slope) * smoothstep(22, 34, hi) * (1 - smoothstep(7.0, 9.0, slope)) * 0.45
    col = col * (1 - sw[..., None]) + scree * sw[..., None]
    snowline = 27 + 4 * n1
    snw = smoothstep(snowline - 4, snowline + 4, hi) * (1 - smoothstep(8.0, 12.0, slope) * 0.5)
    col = col * (1 - snw[..., None]) + snow * snw[..., None]
    # shores and the lake bed (seen through the clear water)
    shore = smoothstep(wy - 0.5, wy, hi) * (1 - smoothstep(wy + 0.35, wy + 0.8, hi))
    col = col * (1 - shore[..., None]) + pebble[None, None, :] * (0.85 + 0.3 * n3[..., None]) * shore[..., None]
    under = 1 - smoothstep(wy - 0.6, wy - 0.1, hi)
    depth = np.clip((wy - hi) / wy, 0, 1)
    bcol = bed * (1 - depth[..., None]) + deep * depth[..., None]
    col = col * (1 - under[..., None]) + bcol * under[..., None]
    # sunlight baked in (soft), so the relief reads from far away
    nx, nz = -gx, gy
    ny = np.ones_like(hi)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    sun = np.array((0.45, 0.75, 0.48))
    sun /= np.linalg.norm(sun)
    lam = np.clip((nx * sun[0] * 0.35 + ny * sun[1] + nz * sun[2] * 0.35) / np.sqrt(nx * nx * 0.1225 + ny * ny + nz * nz * 0.1225), 0, 1)
    col *= (0.55 + 0.55 * lam)[..., None]
    # wildflowers sprinkled on the meadows
    rng = np.random.default_rng(7)
    fl = (rng.random((H, W)) > 0.985) & (hi > wy + 0.4) & (hi < 10) & (slope < 0.5) & (fw < 0.3) & (rw < 0.2)
    pal = np.array([(0.98, 0.84, 0.18), (0.95, 0.45, 0.65), (0.72, 0.48, 0.90), (0.98, 0.98, 0.95), (0.98, 0.55, 0.20)])
    col[fl] = pal[rng.integers(0, len(pal), fl.sum())]
    # runway asphalt painted in
    r0, r1, r2, r3 = L.RUNWAY
    rw_ = (px >= r0) & (px <= r1) & (pz >= r2) & (pz <= r3)
    col[rw_] = np.array((0.24, 0.25, 0.27)) * (0.9 + 0.2 * n3[rw_][..., None])
    out = tpath('terrain.jpg')
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).save(out, quality=88)
    return out


def bake_peaks():
    """the far world painted on the walls: sky, two snowy ranges fading into haze, a pine ridge.
    u tiles every 96 m, v = y / WALL_TOP"""
    W, H = 2048, 1024
    T = L.WALL_TOP
    ys = T * (1 - (np.arange(H) + 0.5) / H)            # metres per row (row 0 = top)
    u = np.arange(W) / W
    Y = np.repeat(ys[:, None], W, 1)

    def ridge(fs, amp, base, seed, sharp=1.6):
        r = np.random.default_rng(seed)
        p = np.zeros(W)
        for k, f in enumerate(fs):
            ph = r.random()
            p += (1 - np.abs(np.sin(np.pi * (f * u + ph)))) ** sharp * amp / (1.5 ** k)
        for f in (23, 41):
            p += np.sin(2 * np.pi * (f * u + r.random())) * 0.35
        return base + p

    sky_lo, sky_hi = np.array((0.84, 0.90, 0.96)), np.array((0.36, 0.60, 0.92))   # sky_hi == SKY_TOP
    t = np.clip((Y - 14) / (T - 14), 0, 1)[..., None] ** 0.8
    img = sky_lo * (1 - t) + sky_hi * t
    tex = fbm2(H, W, 60, 51)
    tex2 = fbm2(H, W, 14, 53)
    sun_dir = -1.0     # light from the left

    def paint(prof, rockc, snowc, snowline, haze):
        smooth = gaussian_filter(np.concatenate([prof, prof, prof]), 22)[W:2 * W]
        d = np.gradient(smooth) * W / 96.0          # metres per metre
        lit = np.clip(0.8 + sun_dir * d * 0.45, 0.5, 1.08)[None, :]
        lit = gaussian_filter(np.repeat(lit, H, 0), (0, 6), mode='wrap')
        lit = lit * (0.9 + 0.2 * tex)
        inside = Y <= prof[None, :]
        depth = prof[None, :] - Y
        rock = rockc[None, None, :] * (lit * (0.78 + 0.32 * tex + 0.12 * tex2))[..., None]
        # snow: on the upper slopes, with a ragged lower edge and gullies
        edge = snowline + 4 * (tex - 0.5) * 2 + 3 * (tex2 - 0.5)
        sn = (Y > edge) & (depth < 2.5 + (Y - snowline) * 1.6)
        snow = snowc[None, None, :] * np.clip(lit * 1.02, 0.55, 1.05)[..., None] * (0.92 + 0.08 * tex2[..., None])
        c = np.where(sn[..., None], snow, rock)
        c = c * (1 - haze) + img * haze
        img[inside] = c[inside]
    far = ridge((2, 3, 5, 8), 26, 24, 1)
    paint(far, np.array((0.52, 0.58, 0.68)), np.array((0.95, 0.97, 1.0)), 40 + 3 * np.sin(u * 2 * np.pi * 3)[None, :], 0.5)
    mid = ridge((3, 5, 7, 11), 18, 16, 2, sharp=1.3)
    paint(mid, np.array((0.36, 0.39, 0.44)), np.array((0.96, 0.97, 1.0)), 30 + 2 * np.sin(u * 2 * np.pi * 4 + 1)[None, :], 0.18)
    # the pine ridge
    rng = np.random.default_rng(3)
    fr = 11 + 2.0 * np.sin(2 * np.pi * (2 * u + 0.3)) + 1.2 * np.sin(2 * np.pi * (5 * u + 0.1))
    saw = np.abs(((np.arange(W) / 9.0) % 1.0) - 0.5) * 2
    fr = fr + saw * (0.8 + 0.6 * rng.random(W))
    inside = Y <= fr[None, :]
    green = np.array((0.11, 0.22, 0.17))[None, None, :] * (0.8 + 0.3 * tex2[..., None])
    img[inside] = (green * 0.85 + img * 0.15)[inside]
    out = tpath('peaks.jpg')
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out, quality=90)
    return out


SKY_TOP = np.array((0.36, 0.60, 0.92))


def bake_sky():
    """the ceiling: the same blue as the top of the walls, a few soft high clouds"""
    W, H = 640, 896
    c = fbm2(H, W, 140, 61)
    d = fbm2(H, W, 30, 63)
    cl = smoothstep(0.55, 0.78, c * 0.75 + d * 0.25)
    img = SKY_TOP[None, None, :] * (1 - cl[..., None] * 0.7) + np.array((0.95, 0.97, 1.0))[None, None, :] * cl[..., None] * 0.7
    # stay pure sky blue near the walls so the seam vanishes
    yy, xx = np.mgrid[0:H, 0:W]
    out = tpath('sky.jpg')
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out, quality=90)
    return out


def tex_rock(name, snow=False):
    """a tileable rock face (strata, cracks), for the steep faces the top-down bake would smear"""
    n = 512
    a = fbm2(n, n, 96, 41 + snow)
    b = fbm2(n, n, 20, 43 + snow)
    c = fbm2(n, n, 5, 47 + snow)
    # tile it: blend with the rolled copy
    def tile(t):
        w = np.minimum(np.arange(n), n - np.arange(n)) / (n / 2)
        wx, wy_ = np.meshgrid(w, w)
        r = np.roll(np.roll(t, n // 2, 0), n // 2, 1)
        k = np.minimum(wx, wy_) ** 0.5
        return t * k + r * (1 - k)
    a, b, c = tile(a), tile(b), tile(c)
    yy = np.mgrid[0:n, 0:n][0] / n
    strata = 0.5 + 0.5 * np.sin(yy * 2 * np.pi * 6 + a * 7)
    base = np.array((0.47, 0.46, 0.45)) * (0.7 + 0.35 * strata[..., None]) * (0.8 + 0.4 * b[..., None])
    base *= (0.85 + 0.3 * c[..., None])
    crack = (np.abs(b - 0.5) < 0.012)
    base[crack] *= 0.45
    if snow:
        sn = smoothstep(0.52, 0.62, a * 0.6 + c * 0.4 + strata * 0.15)
        base = base * (1 - sn[..., None]) + np.array((0.93, 0.95, 0.99)) * sn[..., None]
    else:
        moss = smoothstep(0.6, 0.7, b * 0.7 + c * 0.3) * 0.6
        base = base * (1 - moss[..., None]) + np.array((0.20, 0.34, 0.16)) * moss[..., None]
    out = tpath(name)
    Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).save(out, quality=88)
    return out


# ───────────────────────── the world ─────────────────────────
def build_terrain():
    print('terrain')
    M = scene()
    M.add('terrain', '#ffffff', rough=0.92, tex=bake_terrain(), tile=1.0)
    M.tile['terrain'] = None
    M.add('crag', '#ffffff', rough=0.95, tex=tex_rock('crag.jpg'), tile=10.0)
    M.add('cragsnow', '#ffffff', rough=0.9, tex=tex_rock('cragsnow.jpg', True), tile=10.0)
    P = PB(M)
    S = 1.0
    for (cx, cz) in L.CELLS:
        B = P.at(cx * 16 + 8, cz * 16 + 8)
        verts, faces, uvs = [], [], []
        for dj in range(17):
            for di in range(17):
                x, z = cx * 16 + di, cz * 16 + dj
                i, j = x - L.GX0, z - L.GZ0
                verts.append((float(x), float(CORNER[j][i]), float(z)))
        steep = {'crag': ([], []), 'cragsnow': ([], [])}
        for dj in range(16):
            for di in range(16):
                a = dj * 17 + di
                q = [a, a + 17, a + 18, a + 1]
                hs = [verts[k][1] for k in q]
                if max(hs) - min(hs) > 2.6 and max(hs) > 14:      # a steep high face: side-projected rock
                    m = 'cragsnow' if min(hs) > 36 + 8 * L.fbm(verts[a][0] * 0.05, verts[a][2] * 0.05, 1) else 'crag'
                    base = len(steep[m][0])
                    steep[m][0].extend(verts[k] for k in q)
                    steep[m][1].append([base, base + 1, base + 2, base + 3])
                    continue
                faces.append(q)
                uvs.append([((verts[k][0] - L.GX0) / L.GNX, (verts[k][2] - L.GZ0) / L.GNZ) for k in q])
        B.faces(B.a('terrain'), verts, faces, smooth=True, uvs=uvs)
        for m, (vs, fs) in steep.items():
            if fs:
                B.faces(B.a(m), vs, fs, smooth=False)
    P.emit('ter')
    finish('terrain')


def pine(B, x, y, z, s, m, m2):
    B.cyl(x, y - 0.05, z, 0.05 * s, 0.4 * s, 'trunk', seg=4, smooth=False, caps=False)
    B.cyl(x, y + 0.25 * s, z, 0.42 * s, 0.75 * s, m, seg=7, r_top=0.0, smooth=True)
    B.cyl(x, y + 0.7 * s, z, 0.3 * s, 0.7 * s, m2, seg=7, r_top=0.0, smooth=True)


def build_nature():
    """pines on the slopes, wildflowers on the meadows, the airstrip, the HQ, a lodge and a dock on the lake"""
    print('nature')
    M = scene()
    for k, c in (('pine', '#1E4A2A'), ('pine2', '#2A5C30'), ('pine3', '#173F26'), ('trunk', '#4A3422'),
                 ('fy', '#F7D52E'), ('fp', '#F26FA6'), ('fv', '#A97BE6'), ('fw', '#FAFAF4'), ('fo', '#F7882E'), ('stem', '#3E7A2A'),
                 ('hangar', '#9AA3AE'), ('roof', '#7A2F24'), ('line', '#F2F2F2'), ('yellow', '#FFD84A'), ('white', '#F6F6F6'),
                 ('wood', '#8A5E36'), ('wood2', '#6A4426'), ('stone', '#8E8A84'), ('door', '#2A1E16')):
        M.add(k, c, rough=0.85)
    M.add('glass', '#9FE0FF', emit='#9FE0FF', strength=0.6, rough=0.1)
    M.add('lamp', '#FFF2A0', emit='#FFE060', strength=6)
    M.add('window', '#FFE6A0', emit='#FFC860', strength=1.2)
    P = PB(M)
    wy = L.WATER_Y
    # ── pines ──
    n_tree = 0
    rng = np.random.default_rng(5)
    for zz in np.arange(L.Z0 + 0.4, L.Z1, 0.95):
        for xx in np.arange(L.X0 + 0.4, L.X1, 0.95):
            x, z = xx + (rng.random() - 0.5) * 0.7, zz + (rng.random() - 0.5) * 0.7
            if not L.owned(x, z) or L.edge_dist(x, z) < 0.6:
                continue
            h = height_at(x, z)
            if h < wy + 0.5 or h > 42:
                continue
            sl = slope_at(x, z)
            if sl > 6.5:
                continue
            m0, m1, m2, m3 = L.MEADOW
            if m0 < x < m1 and m2 < z < m3 - 2:
                if rng.random() > 0.03 or L.RUNWAY[0] - 2 < x < L.RUNWAY[1] + 2:
                    continue
            if L.x_hq(x, z):
                continue
            dens = L.fbm(x * 0.12, z * 0.12, 1)
            p = np.clip((dens - 0.30) * 3.5, 0, 1) * (1 - np.clip((h - 26) / 12, 0, 1)) * (1 - np.clip((sl - 2.0) / 4.5, 0, 1) * 0.7)
            if rng.random() > p * 0.85:
                continue
            s = (0.7 + rng.random() * 0.9) * (1.15 - 0.4 * np.clip(h / 40, 0, 1))
            if not fits(x - 0.45 * s, z - 0.45 * s, x + 0.45 * s, z + 0.45 * s):
                continue
            mm = ('pine', 'pine2', 'pine3')[int(rng.random() * 3)]
            pine(P.at(x, z), x, h - min(0.5, sl * 0.08) * s, z, s, mm, 'pine2' if mm != 'pine2' else 'pine')
            n_tree += 1
            if n_tree >= 2600:
                break
    # ── wildflowers (human scale around the HQ meadow, small elsewhere) ──
    n_fl = 0
    cols = ('fy', 'fp', 'fv', 'fw', 'fo')
    for k in range(20000):
        if k % 3:
            x, z = L.MEADOW[0] + rng.random() * (L.MEADOW[1] - L.MEADOW[0]), L.MEADOW[2] + rng.random() * (L.MEADOW[3] - L.MEADOW[2])
        else:
            x, z = L.X0 + rng.random() * (L.X1 - L.X0), L.Z0 + rng.random() * (L.Z1 - L.Z0)
        if not L.owned(x, z) or L.edge_dist(x, z) < 1.0:
            continue
        h = height_at(x, z)
        if h < wy + 0.35 or h > 9 or slope_at(x, z) > 0.45:
            continue
        if L.RUNWAY[0] - 0.6 < x < L.RUNWAY[1] + 0.6 and L.RUNWAY[2] - 0.6 < z < L.RUNWAY[3] + 0.6:
            continue
        if L.x_hq(x, z):
            continue
        near_hq = x < 15 and z < 48
        if not near_hq and rng.random() > 0.35:
            continue
        s = (0.28 + rng.random() * 0.22) if near_hq else (0.12 + rng.random() * 0.08)
        if not fits(x - 0.1, z - 0.1, x + 0.1, z + 0.1):
            continue
        B = P.at(x, z)
        c = cols[int(rng.random() * len(cols))]
        B.box(x, h + s * 0.45, z, 0.02, s * 0.9, 0.02, 'stem')
        B.octa(x, h + s * 0.95, z, s * 0.16, s * 0.08, c)
        n_fl += 1
        if n_fl >= 1800:
            break
    print('  trees', n_tree, 'flowers', n_fl)
    # ── the airstrip markings ──
    ry = L.RUNWAY_Y + 0.012
    rx = (L.RUNWAY[0] + L.RUNWAY[1]) / 2
    for zz in np.arange(L.RUNWAY[2] + 3, L.RUNWAY[3] - 1, 2.0):
        B = P.at(rx, zz)
        B.box(rx, ry, zz, 0.12, 0.02, 0.9, 'line')
    for xx in (L.RUNWAY[0] + 0.15, L.RUNWAY[1] - 0.15):
        z0 = L.RUNWAY[2]
        while z0 < L.RUNWAY[3] - 0.1:
            z1 = min(L.RUNWAY[3], (math.floor(z0 / 16) + 1) * 16)
            B = P.at(xx, (z0 + z1) / 2)
            B.box2(xx - 0.05, ry - 0.008, z0 + 0.05, xx + 0.05, ry + 0.004, z1 - 0.05, 'white')
            z0 = z1
    for k in range(4):
        B = P.at(rx, L.RUNWAY[2] + 0.8)
        B.box(L.RUNWAY[0] + 0.5 + k * 0.67, ry, L.RUNWAY[2] + 0.8, 0.3, 0.02, 1.0, 'line')
    # runway edge lights
    for zz in np.arange(L.RUNWAY[2] + 1, L.RUNWAY[3], 4.0):
        for xx in (L.RUNWAY[0] - 0.25, L.RUNWAY[1] + 0.25):
            B = P.at(xx, zz)
            B.box(xx, ry + 0.06, zz, 0.06, 0.12, 0.06, 'lamp')
    # ── the HQ (human scale) ──
    hx, hz = L.HANGAR
    B = P.at(hx, hz)
    y0 = L.RUNWAY_Y
    B.box2(hx - 4.6, y0 - 0.6, hz - 3.6, hx + 4.6, y0 + 0.02, hz + 3.4, 'stone', collide=True)
    B.box2(hx - 4.2, y0, hz - 3.2, hx - 3.8, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx + 3.8, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx - 4.2, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz - 2.8, 'hangar', collide=True)
    for k in range(9):
        a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
        p = [(hx + math.cos(a) * 4.3, y0 + 4.2 + math.sin(a) * 1.8) for a in (a0, a1)]
        B.faces(B.a('roof'), [(p[0][0], p[0][1], hz - 3.3), (p[1][0], p[1][1], hz - 3.3), (p[1][0], p[1][1], hz + 3.1), (p[0][0], p[0][1], hz + 3.1)],
                [[0, 1, 2, 3], [3, 2, 1, 0]])
    B.box(hx, y0 + 4.6, hz + 3.05, 5.0, 0.8, 0.1, 'yellow')
    tx, tz = hx + 6.0, hz - 1.0
    B.box2(tx - 0.9, y0, tz - 0.9, tx + 0.9, y0 + 6, tz + 0.9, 'hangar', collide=True)
    B.box2(tx - 1.3, y0 + 6, tz - 1.3, tx + 1.3, y0 + 7.4, tz + 1.3, 'glass')
    B.box2(tx - 1.4, y0 + 7.4, tz - 1.4, tx + 1.4, y0 + 7.7, tz + 1.4, 'roof')
    B.box(tx, y0 + 8.1, tz, 0.08, 0.8, 0.08, 'white')
    B.box(tx, y0 + 8.55, tz, 0.16, 0.16, 0.16, 'lamp')
    # ── a log lodge + a wooden dock where the meadow meets the north lake ──
    lx, lz = 4.6, 43.5
    ly = height_at(lx, lz)
    B = P.at(lx, lz)
    for q in range(6):
        B.box2(lx - 1.2, ly + q * 0.22, lz - 0.9, lx + 1.2, ly + q * 0.22 + 0.2, lz + 0.9, 'wood' if q % 2 == 0 else 'wood2')
    B.faces(B.a('roof'), [(lx - 1.45, ly + 1.3, lz - 1.1), (lx + 1.45, ly + 1.3, lz - 1.1), (lx + 1.45, ly + 2.1, lz), (lx - 1.45, ly + 2.1, lz)], [[0, 1, 2, 3]])
    B.faces(B.a('roof'), [(lx + 1.45, ly + 1.3, lz + 1.1), (lx - 1.45, ly + 1.3, lz + 1.1), (lx - 1.45, ly + 2.1, lz), (lx + 1.45, ly + 2.1, lz)], [[0, 1, 2, 3]])
    B.faces(B.a('wood2'), [(lx - 1.2, ly + 1.32, lz - 0.9), (lx - 1.2, ly + 1.32, lz + 0.9), (lx - 1.2, ly + 2.05, lz)], [[0, 1, 2]])
    B.faces(B.a('wood2'), [(lx + 1.2, ly + 1.32, lz - 0.9), (lx + 1.2, ly + 2.05, lz), (lx + 1.2, ly + 1.32, lz + 0.9)], [[0, 1, 2]])
    B.box(lx + 0.4, ly + 0.45, lz + 0.91, 0.36, 0.9, 0.04, 'door')
    B.box(lx - 0.5, ly + 0.75, lz + 0.91, 0.4, 0.3, 0.04, 'window')
    B.box(lx + 0.8, ly + 2.0, lz - 0.3, 0.25, 0.6, 0.25, 'stone')
    for q in range(12):   # the dock
        dz = 46.2 + q * 0.4
        if dz >= 48:
            break
        B = P.at(8.5, dz)
        B.box(8.5, wy + 0.25, dz, 1.0, 0.06, 0.36, 'wood')
        if q % 2 == 0:
            for sx in (-0.45, 0.45):
                B.box(8.5 + sx, wy - 0.1, dz, 0.07, 0.8, 0.07, 'wood2')
    P.emit('nat')
    finish('nature')


def build_walls():
    """a closed box: the painted far world on every edge + a sky ceiling, all opaque, all facing inward.
    single-sided, so seen from the sun's side they are culled and throw no shadow on the world"""
    print('walls')
    M = scene()
    unlit(M, 'peaks', bake_peaks(), 1.0)
    unlit(M, 'sky', bake_sky(), 1.0)
    for k in ('peaks', 'sky'):
        M.m[k].use_backface_culling = True
    P = PB(M)
    T = L.WALL_TOP
    want = []
    for e in L.EDGES:
        ins = 0.02
        x0, z0, x1, z1 = e['x0'] + e['nx'] * ins, e['z0'] + e['nz'] * ins, e['x1'] + e['nx'] * ins, e['z1'] + e['nz'] * ins
        B = P.at((x0 + x1) / 2 + e['nx'] * 0.5, (z0 + z1) / 2 + e['nz'] * 0.5)
        if e['x0'] == e['x1']:
            u0, u1 = e['z0'] / 96, e['z1'] / 96
        else:
            u0, u1 = e['x0'] / 96, e['x1'] / 96
        B.quad((x0, -0.5, z0), (x1, -0.5, z1), (x1, T, z1), (x0, T, z0), 'peaks', uv=((u0, 0), (u1, 0), (u1, 1), (u0, 1)))
    for (cx, cz) in L.CELLS:
        x0, z0 = cx * 16 + 0.02, cz * 16 + 0.02
        x1, z1 = cx * 16 + 15.98, cz * 16 + 15.98
        uv = lambda x, z: ((x - L.X0) / (L.X1 - L.X0), (z - L.Z0) / (L.Z1 - L.Z0))
        B = P.at(cx * 16 + 8, cz * 16 + 8)
        B.quad((x0, T, z0), (x1, T, z0), (x1, T, z1), (x0, T, z1), 'sky', uv=(uv(x0, z0), uv(x1, z0), uv(x1, z1), uv(x0, z1)))
    P.emit('wall')
    # turn every face to look inward (walls) / down (the ceiling)
    from mathutils import Vector
    cen = {}
    for e in L.EDGES:
        pass
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        for poly in me.polygons:
            c = poly.center
            n = poly.normal
            if abs(n.z) > 0.9:                      # the ceiling (blender z = DCL y): must face down
                good = n.z < 0
            else:
                x, z = -c.x, -c.y                   # back to DCL x, z
                nd = Vector((-n.x, -n.y))           # DCL (nx, nz)
                px, pz = x + nd.x * 0.5, z + nd.y * 0.5
                good = L.owned(px, pz)
            if not good:
                poly.flip()
        me.update()
    finish('walls')


def tex_lake(out):
    """a soft tileable lake surface (bilinear, not pixel art)"""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n * 2 * np.pi
    w = (np.sin(xx * 3 + np.sin(yy * 2) * 0.8) + np.sin(yy * 4 + np.sin(xx * 3) * 0.6) + 0.5 * np.sin((xx + yy) * 7)) / 2.5
    base = np.array((0.17, 0.52, 0.70))
    hi_ = np.array((0.55, 0.82, 0.92))
    t = np.clip((w + 1) / 2, 0, 1) ** 3
    img = base * (1 - t[..., None] * 0.6) + hi_ * (t[..., None] * 0.6)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out)
    return out


def build_props():
    print('props')
    tex_lake(os.path.join(IMAGES, 'water.png'))


# ───────────────────────── planes ─────────────────────────
JETS = [
    # name, body, trim, glow
    ('Sparrow', '#E9ECEF', '#C8402A', '#FFB347'),
    ('Falcon', '#A9B4BF', '#2E6FD0', '#FF9A3A'),
    ('Raptor', '#7E8893', '#E8B030', '#FF8A2A'),
    ('Phantom', '#3A3D46', '#8A4AF0', '#B07AFF'),
    ('Sky God', '#F4EEDC', '#F2C14E', '#FFE07A'),
]


def sloft(B, secs, m, seg=14):
    """a smooth body along z: secs = [(z, rx, ry, yc, flat_bottom)]"""
    vs = []
    for sec in secs:
        z, rx, ry, yc = sec[:4]
        fb = sec[4] if len(sec) > 4 else 1.0
        for i in range(seg):
            a = 2 * math.pi * i / seg
            sy = math.sin(a)
            vs.append((math.cos(a) * rx, yc + sy * ry * (fb if sy < 0 else 1.0), z))
    fs = []
    for k in range(len(secs) - 1):
        for i in range(seg):
            a0, a1 = k * seg + i, k * seg + (i + 1) % seg
            fs.append([a0, a1, a1 + seg, a0 + seg])
    vs.append((0, secs[0][3], secs[0][0]))
    vs.append((0, secs[-1][3], secs[-1][0]))
    c0, c1 = len(vs) - 2, len(vs) - 1
    last = (len(secs) - 1) * seg
    for i in range(seg):
        fs.append([c0, (i + 1) % seg, i])
        fs.append([c1, last + i, last + (i + 1) % seg])
    B.faces(B.a(m), vs, fs, smooth=True)


def panel(B, pts, y, th, m, dihedral=0.0, mirror=True):
    """a thin tapered lifting surface from a planform (x, z) polygon, mirrored left/right"""
    sides = (1, -1) if mirror else (1,)
    for s in sides:
        P = [(s * x, z) for x, z in pts]
        if s < 0:
            P = P[::-1]
        n = len(P)
        top, bot = [], []
        for (x, z) in P:
            yy = y + abs(x) * dihedral
            top.append((x, yy + th / 2, z))
            bot.append((x, yy - th / 2, z))
        vs = top + bot
        fs = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            fs.append([j, i, n + i, n + j])
        B.faces(B.a(m), vs, fs)


def vfin(B, z0, z1, zt0, zt1, h, x, m, th=0.035, cant=0.0, y0=0.1):
    """a vertical (or canted) tail fin, tapered"""
    pts = [(z1, 0.0), (zt1, h), (zt0, h), (z0, 0.0)]
    vs = []
    for k in range(2):
        for (z, yy) in pts:
            t = (th / 2 if k else -th / 2) * (1 - yy / h * 0.6)
            vs.append((x + t + yy * cant, y0 + yy, z))
    fs = [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
    B.faces(B.a(m), vs, fs)


def nozzle(B, x, y, z, r, ln=0.22):
    vs, fs = [], []
    seg = 12
    for (zz, rr) in ((z + ln, r * 1.05), (z, r * 0.92)):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append((x + math.cos(a) * rr, y + math.sin(a) * rr, zz))
    for i in range(seg):
        fs.append([i, (i + 1) % seg, seg + (i + 1) % seg, seg + i])
    B.faces(B.a('metal'), vs, fs, smooth=True)
    flame = [(x + math.cos(2 * math.pi * i / seg) * r * 0.8, y + math.sin(2 * math.pi * i / seg) * r * 0.8, z + 0.02) for i in range(seg)]
    B.faces(B.a('flame'), flame, [list(range(seg))[::-1]])


def canopy(B, z0, z1, w, h, y, m='glass'):
    secs = []
    for k in range(7):
        t = k / 6
        f = math.sin(math.pi * min(0.999, t)) ** 0.55
        if t > 0.6:
            f *= 1 - (t - 0.6) / 0.4 * 0.75
        secs.append((z0 + (z1 - z0) * t, w * max(0.06, f), h * max(0.06, f), y, 0.05))
    sloft(B, secs, m, seg=12)


def mats_plane(M, body, trim, dark='#2A2E36', glow='#FF8A2A'):
    M.add('body', body, metal=0.55, rough=0.35)
    M.add('trim', trim, metal=0.4, rough=0.4)
    M.add('dark', dark, metal=0.5, rough=0.5)
    M.add('metal', '#4A4E55', metal=0.9, rough=0.3)
    M.add('glass', '#1E3A55', metal=0.6, rough=0.05, emit='#2E6A9A', strength=0.25)
    M.add('flame', '#FFB347', emit=glow, strength=8)
    M.add('light_r', '#FF3030', emit='#FF2020', strength=4)
    M.add('light_g', '#30FF60', emit='#20FF50', strength=4)


def jet_model(B, tier):
    """nose +z, ~2.3 m long, wings at y=0"""
    if tier == 0:    # light trainer: slim body, straight-ish wing, single tail
        sloft(B, [(-1.1, 0.06, 0.06, 0.04), (-0.8, 0.13, 0.13, 0.04), (-0.2, 0.17, 0.18, 0.03, 0.8), (0.4, 0.16, 0.17, 0.02, 0.8),
                  (0.9, 0.1, 0.1, 0.0), (1.2, 0.02, 0.02, -0.02)], 'body')
        canopy(B, 0.05, 0.75, 0.12, 0.14, 0.12)
        panel(B, [(0.12, 0.35), (1.0, 0.05), (1.0, -0.12), (0.12, -0.3)], -0.02, 0.05, 'body', dihedral=0.05)
        panel(B, [(0.06, -0.78), (0.45, -0.95), (0.45, -1.05), (0.06, -1.08)], 0.04, 0.03, 'body')
        vfin(B, -1.08, -0.7, -1.1, -0.95, 0.45, 0.0, 'trim')
        for s in (-1, 1):
            B.box(s * 1.0, -0.02 + 0.05, -0.03, 0.03, 0.05, 0.35, 'trim')
        nozzle(B, 0, 0.03, -1.18, 0.06)
        B.box(1.0, 0.03, 0.17, 0.03, 0.03, 0.03, 'light_g')
        B.box(-1.0, 0.03, 0.17, 0.03, 0.03, 0.03, 'light_r')
        return
    if tier == 1:    # single-engine multirole: blended body, chin intake, bubble canopy
        sloft(B, [(-1.15, 0.12, 0.12, 0.02), (-0.8, 0.17, 0.16, 0.02), (-0.2, 0.21, 0.17, 0.0, 0.7), (0.4, 0.17, 0.15, 0.02, 0.8),
                  (0.85, 0.11, 0.1, 0.02), (1.15, 0.03, 0.03, 0.0)], 'body')
        B.box(0, -0.16, 0.2, 0.2, 0.12, 0.5, 'dark')
        canopy(B, 0.25, 0.95, 0.11, 0.15, 0.12)
        panel(B, [(0.18, 0.45), (0.95, -0.3), (0.95, -0.42), (0.18, -0.5)], 0.0, 0.045, 'body')
        panel(B, [(0.12, 0.6), (0.25, 0.42), (0.22, 0.35), (0.12, 0.35)], 0.02, 0.02, 'body')
        panel(B, [(0.1, -0.85), (0.55, -1.12), (0.55, -1.2), (0.1, -1.15)], 0.0, 0.03, 'body', dihedral=-0.1)
        vfin(B, -1.12, -0.62, -1.18, -0.98, 0.62, 0.0, 'body')
        B.box(0, 0.6, -1.08, 0.04, 0.1, 0.18, 'trim')
        for s in (-1, 1):
            B.box(s * 0.94, 0.0, -0.36, 0.03, 0.03, 0.4, 'trim')
            B.box(s * 0.5, -0.06, 0.0, 0.05, 0.05, 0.35, 'metal')
            B.box(s * 0.5, -0.11, 0.0, 0.035, 0.035, 0.5, 'trim')
        nozzle(B, 0, 0.02, -1.3, 0.11)
        B.box(0.95, 0.0, -0.3, 0.03, 0.03, 0.03, 'light_g')
        B.box(-0.95, 0.0, -0.3, 0.03, 0.03, 0.03, 'light_r')
        return
    if tier == 2:    # twin-engine air superiority: wide body, side intakes, twin tails
        sloft(B, [(-1.15, 0.26, 0.11, 0.0, 0.6), (-0.6, 0.3, 0.13, 0.0, 0.6), (0.0, 0.26, 0.16, 0.02, 0.7), (0.5, 0.16, 0.15, 0.04, 0.8),
                  (0.95, 0.1, 0.1, 0.03), (1.25, 0.02, 0.02, 0.0)], 'body')
        canopy(B, 0.35, 1.0, 0.11, 0.14, 0.16)
        for s in (-1, 1):
            B.box(s * 0.26, -0.03, 0.15, 0.13, 0.17, 0.55, 'dark')
            B.box(s * 0.26, -0.03, 0.43, 0.14, 0.19, 0.03, 'metal')
        panel(B, [(0.25, 0.25), (1.05, -0.45), (1.05, -0.6), (0.25, -0.62)], 0.02, 0.05, 'body')
        panel(B, [(0.2, -0.88), (0.7, -1.12), (0.7, -1.22), (0.2, -1.2)], 0.0, 0.035, 'body')
        for s in (-1, 1):
            vfin(B, -1.15, -0.65, -1.2, -1.0, 0.55, s * 0.2, 'body')
            B.box(s * 0.2, 0.68, -1.1, 0.03, 0.08, 0.14, 'trim')
            nozzle(B, s * 0.13, 0.0, -1.32, 0.1)
            B.box(s * 0.62, -0.08, -0.2, 0.035, 0.035, 0.5, 'trim')
        B.box(1.05, 0.02, -0.52, 0.03, 0.03, 0.03, 'light_g')
        B.box(-1.05, 0.02, -0.52, 0.03, 0.03, 0.03, 'light_r')
        return
    if tier == 3:    # stealth: faceted diamond wing, canted tails, hidden nozzles
        sloft(B, [(-1.15, 0.28, 0.08, 0.0, 0.5), (-0.5, 0.33, 0.12, 0.0, 0.5), (0.2, 0.24, 0.15, 0.02, 0.6), (0.7, 0.14, 0.11, 0.03, 0.8),
                  (1.25, 0.02, 0.02, 0.0)], 'body', seg=8)
        canopy(B, 0.35, 1.0, 0.11, 0.13, 0.15)
        panel(B, [(0.3, 0.35), (1.1, -0.48), (1.1, -0.62), (0.3, -0.7)], 0.02, 0.05, 'body')
        panel(B, [(0.25, -0.75), (0.75, -1.05), (0.68, -1.25), (0.25, -1.2)], 0.0, 0.035, 'body')
        for s in (-1, 1):
            vfin(B, -1.05, -0.62, -1.12, -0.94, 0.5, s * 0.25, 'body', cant=s * 0.45)
            B.box(s * 0.3, -0.02, 0.2, 0.12, 0.15, 0.4, 'dark')
            B.box(s * 0.12, 0.0, -1.18, 0.14, 0.05, 0.05, 'flame')
            B.box(s * 0.75, 0.05, -0.25, 0.4, 0.012, 0.02, 'trim')
        return
    # tier 4 — the Sky God: canards + big delta, twin engines, glowing trim
    sloft(B, [(-1.2, 0.24, 0.12, 0.0, 0.6), (-0.6, 0.28, 0.15, 0.0, 0.6), (0.1, 0.22, 0.17, 0.02, 0.7), (0.6, 0.14, 0.13, 0.04, 0.8),
              (1.0, 0.08, 0.08, 0.03), (1.35, 0.02, 0.02, 0.0)], 'body')
    canopy(B, 0.4, 1.05, 0.1, 0.14, 0.16)
    panel(B, [(0.22, 0.3), (1.2, -0.8), (1.2, -0.95), (0.22, -1.0)], 0.0, 0.05, 'body')
    panel(B, [(0.12, 0.82), (0.45, 0.62), (0.45, 0.55), (0.12, 0.58)], 0.06, 0.025, 'trim')
    for s in (-1, 1):
        vfin(B, -1.15, -0.7, -1.2, -1.02, 0.55, s * 0.22, 'body', cant=s * 0.3)
        nozzle(B, s * 0.13, 0.0, -1.38, 0.1)
        B.box(s * 0.7, 0.03, -0.5, 1.0, 0.012, 0.03, 'flame')
        B.box(s * 1.2, 0.0, -0.88, 0.03, 0.18, 0.15, 'trim')


def build_jets():
    for tier, (name, body, trim, glow) in enumerate(JETS):
        print('jet', tier, name)
        M = scene()
        mats_plane(M, body, trim, glow=glow)
        B = Builder(M)
        jet_model(B, tier)
        B.emit(f'jet{tier}')
        finish(f'jet_{tier}')
    # enemy fighter
    M = scene()
    mats_plane(M, '#4A4E57', '#B8281E', glow='#FF5030')
    B = Builder(M)
    jet_model(B, 2)
    B.emit('drone')
    finish('drone')
    # boss bomber (6 m)
    M = scene()
    mats_plane(M, '#4A3A3A', '#D8342A', glow='#FF5030')
    B = Builder(M)
    sloft(B, [(-3.0, 0.22, 0.28, 0.1), (-2.0, 0.45, 0.5, 0.0), (1.2, 0.5, 0.55, 0.0, 0.8), (2.4, 0.35, 0.38, 0.05), (3.1, 0.05, 0.05, 0.0)], 'body', seg=16)
    canopy(B, 1.9, 2.8, 0.26, 0.22, 0.38)
    panel(B, [(0.4, 1.0), (3.4, -1.2), (3.4, -1.55), (0.4, -0.8)], 0.15, 0.14, 'body')
    panel(B, [(0.15, -2.4), (1.3, -2.9), (1.3, -3.1), (0.15, -3.05)], 0.6, 0.06, 'body')
    vfin(B, -3.0, -1.9, -3.1, -2.6, 1.4, 0.0, 'trim', th=0.08, y0=0.3)
    for s in (-1, 1):
        for xx in (0.9, 1.6):
            nozzle(B, s * xx, -0.32, -0.75, 0.16, 1.2)
    B.box(0, 0.58, 0.0, 0.3, 0.05, 3.6, 'trim')
    B.emit('bomber')
    finish('bomber')


def build_fx():
    print('fx')
    M = scene()
    M.add('white', '#F4F4F4', emit='#FFFFFF', strength=0.5)
    M.add('red', '#E03A2A', rough=0.5)
    M.add('dark', '#2A2E36', rough=0.6)
    M.add('flame', '#FFB347', emit='#FF8A2A', strength=6)
    B = Builder(M)
    loft(B, [(-0.35, 0.05, 0.05, 0), (0.25, 0.05, 0.05, 0), (0.38, 0.01, 0.01, 0)], 'white', seg=6)
    B.box(0, 0, 0.3, 0.07, 0.07, 0.08, 'red')
    for a in (0, 90):
        B.box(0, 0, -0.3, 0.24 if a == 0 else 0.02, 0.02 if a == 0 else 0.24, 0.1, 'dark')
    B.box(0, 0, -0.38, 0.06, 0.06, 0.04, 'flame')
    B.emit('missile')
    finish('missile')
    M = scene()
    M.add('tracer', '#FFE07A', emit='#FFD040', strength=8)
    B = Builder(M)
    B.box(0, 0, 0, 0.06, 0.06, 0.7, 'tracer')
    B.emit('bullet')
    finish('bullet')
    M = scene()
    M.add('etracer', '#FF6A5A', emit='#FF3A2A', strength=8)
    B = Builder(M)
    B.box(0, 0, 0, 0.07, 0.07, 0.6, 'etracer')
    B.emit('ebullet')
    finish('ebullet')
    M = scene()
    M.add('puff', '#FFFFFF', emit='#FFFFFF', strength=0.4)
    B = Builder(M)
    B.box(0, 0, 0, 1, 1, 1, 'puff')
    B.emit('puff')
    finish('puff')
    M = scene()
    M.add('smoke', '#555A60', rough=1.0)
    B = Builder(M)
    B.box(0, 0, 0, 1, 1, 1, 'smoke')
    B.emit('smoke')
    finish('smoke')
    M = scene()
    M.add('boom', '#FFB347', emit='#FF7A1A', strength=7)
    M.add('boom2', '#FFF0A0', emit='#FFE060', strength=9)
    B = Builder(M)
    rng = np.random.default_rng(5)
    for k in range(9):
        d = rng.random(3) - 0.5
        s = 0.35 + rng.random() * 0.4
        B.box(d[0] * 1.0, d[1] * 1.0, d[2] * 1.0, s, s, s, 'boom' if k % 3 else 'boom2', yaw=rng.random() * 90, pitch=rng.random() * 90)
    B.emit('boom')
    finish('boom')
    # the lock-on bracket floating on a target (4 corner pieces), faces -z
    M = scene()
    M.add('lock', '#FF3A3A', emit='#FF2A2A', strength=6)
    B = Builder(M)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box(sx * 0.9, sy * 0.75, 0, 0.5, 0.08, 0.04, 'lock')
            B.box(sx * 1.11, sy * 0.55, 0, 0.08, 0.45, 0.04, 'lock')
    B.emit('lock')
    finish('lock')
    # a pickup ring (repair / gold)
    M = scene()
    M.add('ring', '#7CFF9A', emit='#3DFF6A', strength=3)
    B = Builder(M)
    seg = 16
    for i in range(seg):
        a = 2 * math.pi * i / seg
        B.box(math.cos(a) * 1.6, math.sin(a) * 1.6, 0, 0.35, 0.35, 0.2, 'ring', roll=-math.degrees(a))
    B.emit('ring')
    finish('ring')


# ───────────────────────── images ─────────────────────────
def render_plane_icons():
    """256 px top-down icons of the five jets + the enemy"""
    from mathutils import Vector
    for model in [f'jet_{i}' for i in range(5)] + ['drone', 'bomber']:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=os.path.join(C.MODELS, model + '.glb'))
        w = bpy.data.worlds.new('w')
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.3
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
        sun.data.energy = 4
        sc.collection.objects.link(sun)
        sun.rotation_euler = (0.5, 0.3, 0.4)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        cam.data.type = 'ORTHO'
        sc.collection.objects.link(cam)
        sc.camera = cam
        pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ctr = (lo + hi) / 2
        d = Vector(C.to_b((0.35, 1.0, -0.55))).normalized()
        cam.location = ctr + d * 30
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) * 1.08
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = 16
        sc.render.film_transparent = True
        sc.render.resolution_x = sc.render.resolution_y = 256
        sc.render.filepath = os.path.join(IMAGES, f'icon_{model}.png')
        bpy.ops.render.render(write_still=True)


def draw_icons():
    def canvas(n=256):
        im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)
    gold, white, red, green, blue = (255, 210, 80, 255), (255, 255, 255, 255), (255, 70, 60, 255), (90, 230, 120, 255), (90, 180, 255, 255)
    im, d = canvas()   # engine: chevrons
    for k in range(3):
        y = 40 + k * 60
        d.polygon([(40, y + 50), (128, y), (216, y + 50), (216, y + 80), (128, y + 30), (40, y + 80)], fill=blue)
    im.save(os.path.join(IMAGES, 'up_engine.png'))
    im, d = canvas()   # guns: bullets
    for k in range(3):
        x = 50 + k * 60
        d.rectangle([x, 90, x + 36, 220], fill=gold)
        d.polygon([(x, 90), (x + 18, 40), (x + 36, 90)], fill=(255, 160, 60, 255))
    im.save(os.path.join(IMAGES, 'up_guns.png'))
    im, d = canvas()   # missiles
    for k in range(2):
        x = 70 + k * 80
        d.rectangle([x, 70, x + 40, 210], fill=white)
        d.polygon([(x, 70), (x + 20, 20), (x + 40, 70)], fill=red)
        d.polygon([(x - 18, 210), (x, 170), (x, 210)], fill=(80, 80, 90, 255))
        d.polygon([(x + 58, 210), (x + 40, 170), (x + 40, 210)], fill=(80, 80, 90, 255))
        d.rectangle([x + 10, 210, x + 30, 236], fill=(255, 150, 40, 255))
    im.save(os.path.join(IMAGES, 'up_missile.png'))
    im, d = canvas()   # armor: shield
    d.polygon([(128, 18), (226, 52), (214, 150), (128, 238), (42, 150), (30, 52)], fill=(70, 130, 210, 255), outline=gold)
    d.line([(128, 40), (128, 214)], fill=gold, width=12)
    d.line([(52, 100), (204, 100)], fill=gold, width=12)
    im.save(os.path.join(IMAGES, 'up_armor.png'))
    im, d = canvas()   # lock: brackets + dot
    for sx in (0, 1):
        for sy in (0, 1):
            x = 30 if sx == 0 else 226
            y = 30 if sy == 0 else 226
            dx = 60 if sx == 0 else -60
            dy = 60 if sy == 0 else -60
            d.line([(x, y), (x + dx, y)], fill=red, width=16)
            d.line([(x, y), (x, y + dy)], fill=red, width=16)
    d.ellipse([108, 108, 148, 148], fill=red)
    im.save(os.path.join(IMAGES, 'up_lock.png'))
    im, d = canvas()   # crosshair (HUD)
    d.ellipse([28, 28, 228, 228], outline=(120, 255, 150, 230), width=8)
    for a, b in (((128, 0), (128, 60)), ((128, 196), (128, 256)), ((0, 128), (60, 128)), ((196, 128), (256, 128))):
        d.line([a, b], fill=(120, 255, 150, 230), width=8)
    d.ellipse([120, 120, 136, 136], fill=(120, 255, 150, 230))
    im.save(os.path.join(IMAGES, 'hud_cross.png'))
    im, d = canvas()   # lock reticle (HUD)
    d.rectangle([20, 20, 236, 236], outline=red, width=14)
    d.line([(128, 0), (128, 70)], fill=red, width=10)
    d.line([(128, 186), (128, 256)], fill=red, width=10)
    im.save(os.path.join(IMAGES, 'hud_lock.png'))
    im, d = canvas()   # arrows for the touch pad
    for name, pts in (('pad_up', [(128, 30), (220, 200), (36, 200)]), ('pad_down', [(128, 226), (220, 56), (36, 56)]),
                      ('pad_left', [(30, 128), (200, 36), (200, 220)]), ('pad_right', [(226, 128), (56, 36), (56, 220)])):
        im, d = canvas()
        d.polygon(pts, fill=(255, 255, 255, 230))
        im.save(os.path.join(IMAGES, f'{name}.png'))
    im, d = canvas()   # globe
    d.ellipse([24, 24, 232, 232], outline=white, width=14)
    d.ellipse([84, 24, 172, 232], outline=white, width=10)
    d.line([(24, 128), (232, 128)], fill=white, width=10)
    im.save(os.path.join(IMAGES, 'icon_lang.png'))
    im, d = canvas()   # gold coin
    d.ellipse([16, 16, 240, 240], fill=(242, 193, 78, 255), outline=(150, 100, 20, 255), width=10)
    d.ellipse([60, 60, 196, 196], outline=(255, 236, 150, 255), width=10)
    im.save(os.path.join(IMAGES, 'coin.png'))
    # how-to pictures (384 px): steer · auto-fire · lock + missile
    def pic():
        im = Image.new('RGBA', (384, 384), (28, 60, 110, 255))
        d = ImageDraw.Draw(im)
        for k in range(40):
            x, y = L._hash(k, 1, 5) * 384, L._hash(k, 2, 5) * 384
            d.rectangle([x, y, x + 6, y + 3], fill=(200, 225, 255, 255))
        return im, d
    jet = Image.open(os.path.join(IMAGES, 'icon_jet_1.png')).resize((150, 150))
    dr = Image.open(os.path.join(IMAGES, 'icon_drone.png')).resize((120, 120))
    im, d = pic()
    im.paste(jet, (117, 40), jet)
    for (x, y, lab) in ((152, 220, 'W'), (92, 290, 'A'), (152, 290, 'S'), (212, 290, 'D')):
        d.rounded_rectangle([x, y, x + 52, y + 52], 8, fill=(240, 240, 250, 255), outline=(60, 60, 80, 255), width=4)
        d.text((x + 18, y + 14), lab, fill=(30, 30, 40, 255), font_size=26)
    d.polygon([(60, 120), (20, 150), (60, 180)], fill=gold)
    d.polygon([(324, 120), (364, 150), (324, 180)], fill=gold)
    im.save(os.path.join(IMAGES, 'howto_steer.png'))
    im, d = pic()
    im.paste(dr, (210, 40), dr)
    im.paste(jet, (40, 200), jet)
    for k in range(4):
        x, y = 140 + k * 26, 230 - k * 40
        d.line([(x, y), (x + 14, y - 22)], fill=gold, width=7)
    d.ellipse([220, 50, 320, 150], outline=(120, 255, 150, 255), width=6)
    im.save(os.path.join(IMAGES, 'howto_fire.png'))
    im, d = pic()
    im.paste(dr, (200, 40), dr)
    d.rectangle([190, 30, 330, 170], outline=red, width=8)
    d.line([(80, 330), (160, 250), (230, 150)], fill=(230, 230, 240, 255), width=6)
    d.polygon([(226, 140), (246, 150), (232, 166)], fill=red)
    d.rounded_rectangle([20, 300, 150, 360], 10, fill=(200, 50, 40, 255))
    d.text((38, 316), 'MISSILE', fill=white, font_size=24)
    im.save(os.path.join(IMAGES, 'howto_lock.png'))

def draw_hud():
    """avionics HUD art: attitude cards per bank angle, the bezel, the radar scope, gunsights, glass panels"""
    print('hud')
    from PIL import ImageFilter
    HUD = (120, 255, 170, 255)
    SS = 3

    def big(n):
        im = Image.new('RGBA', (n * SS, n * SS), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)

    def save(im, n, name):
        im.resize((n, n), Image.LANCZOS).save(os.path.join(IMAGES, name))
    # attitude cards: sky over ground, pitch ladder every 10 deg (1.6 px per deg at 420 px), rotated by bank
    N, K = 420, 1.2
    for idx, roll in enumerate(range(-80, 81, 5)):
        im, d = big(N)
        c = N * SS / 2
        d.rectangle([0, 0, N * SS, c], fill=(38, 110, 190, 255))
        d.rectangle([0, c, N * SS, N * SS], fill=(120, 78, 40, 255))
        for k in range(1, 6):     # sky gradient bands
            d.rectangle([0, c - k * 40 * SS, N * SS, c - (k - 1) * 40 * SS], fill=(38 + k * 6, 110 + k * 8, 190 + k * 8, 255))
        d.line([(0, c), (N * SS, c)], fill=(255, 255, 255, 255), width=3 * SS)
        for p_ in range(-60, 61, 10):
            if p_ == 0:
                continue
            y = c - p_ * K * SS
            w = (46 if p_ % 20 == 0 else 26) * SS
            d.line([(c - w, y), (c + w, y)], fill=(255, 255, 255, 230), width=2 * SS)
            if p_ % 20 == 0:
                d.text((c + w + 6 * SS, y - 9 * SS), str(abs(p_)), fill=(255, 255, 255, 230), font_size=16 * SS)
        im = im.rotate(roll, resample=Image.BICUBIC)
        save(im, N, f'att_{idx}.png')
    # the bezel over the attitude window (square window 160, round glass): bank scale + the fixed aircraft symbol
    n = 160
    im, d = big(n)
    S_ = n * SS
    d.rectangle([0, 0, S_, S_], fill=(10, 16, 22, 255))
    d.ellipse([6 * SS, 6 * SS, S_ - 6 * SS, S_ - 6 * SS], fill=(0, 0, 0, 0))
    d.ellipse([6 * SS, 6 * SS, S_ - 6 * SS, S_ - 6 * SS], outline=(150, 160, 170, 255), width=3 * SS)
    cx = S_ / 2
    for a in (-60, -45, -30, -20, -10, 0, 10, 20, 30, 45, 60):
        r0, r1 = S_ / 2 - 8 * SS, S_ / 2 - (18 if a % 30 == 0 else 13) * SS
        ang = math.radians(a - 90)
        d.line([(cx + math.cos(ang) * r0, cx + math.sin(ang) * r0), (cx + math.cos(ang) * r1, cx + math.sin(ang) * r1)], fill=(255, 255, 255, 255), width=2 * SS)
    d.polygon([(cx, 20 * SS), (cx - 7 * SS, 32 * SS), (cx + 7 * SS, 32 * SS)], fill=(255, 210, 80, 255))
    y = cx
    d.line([(cx - 52 * SS, y), (cx - 18 * SS, y), (cx - 10 * SS, y + 9 * SS), (cx, y), (cx + 10 * SS, y + 9 * SS), (cx + 18 * SS, y), (cx + 52 * SS, y)],
           fill=(255, 210, 80, 255), width=4 * SS, joint='curve')
    d.ellipse([cx - 4 * SS, y - 4 * SS, cx + 4 * SS, y + 4 * SS], fill=(255, 210, 80, 255))
    save(im, n, 'att_bezel.png')
    # the radar scope
    n = 240
    im, d = big(n)
    S_ = n * SS
    c = S_ / 2
    d.ellipse([2 * SS, 2 * SS, S_ - 2 * SS, S_ - 2 * SS], fill=(4, 22, 14, 215), outline=(90, 200, 140, 255), width=3 * SS)
    for r in (0.33, 0.66):
        rr = (S_ / 2 - 4 * SS) * r
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(60, 150, 100, 200), width=2 * SS)
    d.line([(c, 6 * SS), (c, S_ - 6 * SS)], fill=(60, 150, 100, 150), width=SS * 2)
    d.line([(6 * SS, c), (S_ - 6 * SS, c)], fill=(60, 150, 100, 150), width=SS * 2)
    for k in range(36):
        ang = math.radians(k * 10)
        r0, r1 = S_ / 2 - 4 * SS, S_ / 2 - (12 if k % 9 == 0 else 8) * SS
        d.line([(c + math.cos(ang) * r0, c + math.sin(ang) * r0), (c + math.cos(ang) * r1, c + math.sin(ang) * r1)], fill=(90, 200, 140, 255), width=2 * SS)
    # the own-ship marker
    d.polygon([(c, c - 9 * SS), (c - 7 * SS, c + 7 * SS), (c, c + 3 * SS), (c + 7 * SS, c + 7 * SS)], fill=(255, 255, 255, 255))
    save(im, n, 'radar.png')
    # radar sweep wedge: 12 frames, the scene flips through them
    for f in range(12):
        im, d = big(n)
        for k in range(40):
            a0 = -90 + f * 30 - k
            d.pieslice([4 * SS, 4 * SS, S_ - 4 * SS, S_ - 4 * SS], a0 - 1, a0, fill=(90, 255, 150, int(100 * (1 - k / 40))))
        save(im, n, f'radar_sweep_{f}.png')
    # blips
    for name, col in (('blip_foe', (255, 70, 60, 255)), ('blip_boss', (255, 150, 30, 255)), ('blip_pal', (90, 200, 255, 255)), ('blip_lock', (255, 230, 60, 255))):
        im, d = big(32)
        if name == 'blip_lock':
            d.rectangle([3 * SS, 3 * SS, 29 * SS, 29 * SS], outline=col, width=4 * SS)
            d.ellipse([10 * SS, 10 * SS, 22 * SS, 22 * SS], fill=col)
        elif name == 'blip_pal':
            d.polygon([(16 * SS, 4 * SS), (28 * SS, 28 * SS), (4 * SS, 28 * SS)], fill=col)
        else:
            d.rectangle([7 * SS, 7 * SS, 25 * SS, 25 * SS], fill=col)
        save(im, 32, name + '.png')
    # gunsight + lock reticle (green HUD lines)
    im, d = big(128)
    c = 64 * SS
    d.ellipse([c - 30 * SS, c - 30 * SS, c + 30 * SS, c + 30 * SS], outline=HUD, width=3 * SS)
    for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line([(c + dx * 36 * SS, c + dy * 36 * SS), (c + dx * 54 * SS, c + dy * 54 * SS)], fill=HUD, width=3 * SS)
    d.ellipse([c - 3 * SS, c - 3 * SS, c + 3 * SS, c + 3 * SS], fill=HUD)
    save(im, 128, 'hud_cross.png')
    im, d = big(128)
    R = (255, 80, 60, 255)
    d.ellipse([c - 30 * SS, c - 30 * SS, c + 30 * SS, c + 30 * SS], outline=R, width=4 * SS)
    d.polygon([(c, c - 46 * SS), (c - 10 * SS, c - 34 * SS), (c + 10 * SS, c - 34 * SS)], fill=R)
    d.polygon([(c, c + 46 * SS), (c - 10 * SS, c + 34 * SS), (c + 10 * SS, c + 34 * SS)], fill=R)
    d.polygon([(c - 46 * SS, c), (c - 34 * SS, c - 10 * SS), (c - 34 * SS, c + 10 * SS)], fill=R)
    d.polygon([(c + 46 * SS, c), (c + 34 * SS, c - 10 * SS), (c + 34 * SS, c + 10 * SS)], fill=R)
    d.ellipse([c - 4 * SS, c - 4 * SS, c + 4 * SS, c + 4 * SS], fill=R)
    save(im, 128, 'hud_lock.png')
    # glass panels / buttons / tracks (cockpit avionics look)
    def glass(name, n, fill, edge, w=3, r=14):
        im, d = big(n)
        d.rounded_rectangle([SS, SS, n * SS - SS, n * SS - SS], r * SS, fill=fill, outline=edge, width=w * SS)
        d.line([(r * SS, 3 * SS), (n * SS - r * SS, 3 * SS)], fill=(255, 255, 255, 60), width=SS)
        save(im, n, name)
    glass('ui_panel.png', 96, (8, 16, 24, 200), (70, 190, 150, 220), 2, 10)
    glass('ui_modal.png', 128, (6, 12, 20, 235), (90, 210, 170, 255), 3, 14)
    glass('ui_btn.png', 96, (255, 255, 255, 235), (255, 255, 255, 120), 2, 14)
    glass('ui_track.png', 64, (0, 0, 0, 170), (60, 150, 110, 200), 2, 6)
    glass('gold_panel.png', 128, (8, 16, 24, 210), (230, 190, 90, 230), 3, 14)



PARTS = {'terrain': build_terrain, 'nature': build_nature, 'walls': build_walls, 'props': build_props, 'jets': build_jets, 'fx': build_fx,
         'planeicons': render_plane_icons, 'icons': draw_icons, 'hud': draw_hud}

if __name__ == '__main__':
    L.write_ts()
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
    print('done', REPORT)
