"""
WOW SKY ACES — every model for the estate (-29,130). Run: python3 gods/blender/build_sky.py [part ...]
  sea.glb            shallows + foam around the land (the water is an animated plane in the scene)
  islands.glb        1 m voxel islands, towns, trees, lighthouse, piers, bridges, the pilot HQ
  cliffs.glb         the canyon walls + the painted horizon walls (nothing outside the estate shows)
  clouds.glb         little voxel clouds + the low fog bank along the horizon walls
  mill_blades / boat / balloon_0..2   things the scene animates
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


# ───────────────────────── textures ─────────────────────────
def _save_px(arr, name, scale=8, alpha=None):
    a = np.clip(arr * 255, 0, 255).astype(np.uint8)
    if alpha is not None:
        a = np.dstack([a, np.clip(alpha * 255, 0, 255).astype(np.uint8)])
        im = Image.fromarray(a, 'RGBA')
    else:
        im = Image.fromarray(a, 'RGB')
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return im


def tex_water(out):
    n = 32
    rng = np.random.default_rng(3)
    base = np.zeros((n, n, 3))
    base[:] = (0.20, 0.47, 0.80)
    yy, xx = np.mgrid[0:n, 0:n]
    wave = (np.sin((xx + yy * 0.5) * 2 * np.pi / 16) + np.sin((xx * 0.5 - yy) * 2 * np.pi / 32)) * 0.5
    base *= (0.92 + 0.08 * wave)[..., None]
    shade = np.kron(rng.random((n // 4, n // 4)), np.ones((4, 4)))
    base *= (0.95 + 0.07 * shade)[..., None]
    crest = (wave > 0.82) & (rng.random((n, n)) > 0.35)
    base[crest] = (0.62, 0.82, 0.98)
    spark = rng.random((n, n)) > 0.985
    base[spark] = (0.92, 0.97, 1.0)
    _save_px(base, out, 8).save(out)
    return out


def tex_waterfall(out):
    w, h = 16, 32
    rng = np.random.default_rng(9)
    a = np.zeros((h, w, 3))
    a[:] = (0.55, 0.78, 0.95)
    for x in range(w):
        streak = rng.random() * 0.25
        a[:, x] *= 0.9 + streak
        for y in range(h):
            if rng.random() > 0.86:
                a[y, x] = (0.95, 0.98, 1.0)
    _save_px(np.clip(a, 0, 1), out, 8).save(out)
    return out


def tex_cliff():
    """pixel rock strata (tiles every 16 m)"""
    n = 64
    rng = np.random.default_rng(21)
    pal = [(0.74, 0.58, 0.42), (0.66, 0.50, 0.37), (0.80, 0.66, 0.50), (0.60, 0.46, 0.36), (0.71, 0.60, 0.48)]
    a = np.zeros((n, n, 3))
    y = 0
    bands = []
    while y < n:
        hgt = int(3 + rng.random() * 7)
        bands.append((y, min(n, y + hgt), pal[len(bands) % len(pal)]))
        y += hgt
    for (y0, y1, c) in bands:
        a[y0:y1] = c
        a[y0] = np.array(c) * 0.72                      # dark seam on top of each band
        for x in range(n):                              # mossy tufts hanging from the seams
            if rng.random() > 0.8:
                a[y0 + 1:min(y1, y0 + 1 + int(rng.random() * 3)), x] = (0.36, 0.55, 0.28)
    noise = np.kron(rng.random((n // 2, n // 2)), np.ones((2, 2)))
    a *= (0.88 + 0.2 * noise)[..., None]
    for k in range(26):                                 # vertical cracks
        x = int(rng.random() * n)
        y0 = int(rng.random() * n)
        ln = int(4 + rng.random() * 14)
        for yy in range(y0, min(n, y0 + ln)):
            a[yy, x] *= 0.55
            if rng.random() > 0.7:
                x = (x + (1 if rng.random() > 0.5 else -1)) % n
    out = tpath('cliff.png')
    _save_px(np.clip(a, 0, 1), out, 8).save(out)
    return out


HOR_Y = 11.0     # where the painted horizon sits on the walls (m)


def tex_horizon():
    """the painted far world on the outer walls: sea → haze + distant islands → sky, fading out on top. v = y / WALL_TOP"""
    W, H = 192, 256
    rng = np.random.default_rng(13)
    a = np.zeros((H, W, 3))
    al = np.ones((H, W))
    hv = HOR_Y / L.WALL_TOP
    sea_lo, sea_hi = np.array((0.22, 0.48, 0.80)), np.array((0.62, 0.78, 0.90))
    haze, sky_lo, sky_hi = np.array((0.86, 0.92, 0.96)), np.array((0.70, 0.84, 0.95)), np.array((0.42, 0.66, 0.92))
    for r in range(H):
        v = 1 - (r + 0.5) / H                           # image row 0 = top
        if v < hv:
            t = (v / hv) ** 1.6
            c = sea_lo * (1 - t) + sea_hi * t
        else:
            t = min(1.0, (v - hv) / 0.55)
            c = haze * (1 - min(1, t * 3)) + sky_lo * min(1, t * 3) if t < 0.33 else sky_lo * (1 - (t - 0.33) / 0.67) + sky_hi * ((t - 0.33) / 0.67)
        a[r] = c
        if v > 0.72:
            al[r] = max(0.0, 1 - (v - 0.72) / 0.26)
    # distant islands: periodic silhouettes sitting on the horizon
    hr = int((1 - hv) * H)
    prof = np.zeros(W)
    for k in range(7):
        cx, wd, ht = rng.random() * W, 6 + rng.random() * 22, 2 + rng.random() * 9
        for x in range(W):
            d = min(abs(x - cx), W - abs(x - cx)) / wd
            if d < 1:
                prof[x] = max(prof[x], ht * (1 - d ** 2) * (0.8 + 0.2 * rng.random()))
    for x in range(W):
        top = int(round(prof[x]))
        for k in range(top):
            r = hr - 1 - k
            a[r, x] = np.array((0.60, 0.72, 0.82)) * (0.94 + 0.06 * (k / max(1, top))) if k < top - 1 else (0.68, 0.78, 0.86)
    # a soft band of pixel clouds
    for k in range(14):
        cx, cy = rng.random() * W, (1 - (hv + 0.10 + rng.random() * 0.35)) * H
        w, h = 8 + rng.random() * 18, 2 + rng.random() * 3
        for x in range(int(cx - w), int(cx + w)):
            for y in range(int(cy - h), int(cy + h)):
                if 0 <= y < H and ((x - cx) / w) ** 2 + ((y - cy) / h) ** 2 < 1:
                    a[y, x % W] = a[y, x % W] * 0.35 + np.array((0.98, 0.99, 1.0)) * 0.65
    # a thin bright line on the horizon
    a[hr] = a[hr] * 0.6 + np.array((0.95, 0.97, 1.0)) * 0.4
    out = tpath('horizon.png')
    _save_px(np.clip(a, 0, 1), out, 4, al).save(out)
    return out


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


# ───────────────────────── the miniature world ─────────────────────────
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
    """a footprint fully inside one owned parcel and not in the cliffs"""
    k = parcel_of(x0 + 0.001, z0 + 0.001)
    if k != parcel_of(x1 - 0.001, z1 - 0.001) or k not in L.CSET:
        return False
    return all(L.gh(x, z) < L.BLOCK for x in (x0, x1 - 0.01) for z in (z0, z1 - 0.01))


def build_sea():
    """shallows + foam rings around the land (the water itself is an animated plane in the scene)"""
    print('sea')
    M = scene()
    M.add('shallow', '#4FB0E4', rough=0.3, emit='#2F8CC8', strength=0.15)
    M.add('foam', '#EAF7FF', rough=0.6, emit='#FFFFFF', strength=0.2)
    P = PB(M)
    G = L.GRID
    for j in range(L.GNZ):
        for i in range(L.GNX):
            x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
            if G[j][i] != 0 or not L.owned(x, z):
                continue
            near = 9
            for dj in range(-2, 3):
                for di in range(-2, 3):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < L.GNZ and 0 <= ii < L.GNX and 0 < G[jj][ii] < L.BLOCK:
                        near = min(near, max(abs(dj), abs(di)))
                    elif 0 <= jj < L.GNZ and 0 <= ii < L.GNX and G[jj][ii] == L.BLOCK and max(abs(dj), abs(di)) == 1:
                        near = min(near, 1)
            if near > 2:
                continue
            m = 'foam' if near == 1 and L._hash(i, j, 5) > 0.25 else 'shallow'
            yy = L.WATER_Y + (0.03 if m == 'foam' else 0.02)
            B = P.at(x, z)
            B.faces(B.a(m), [(x - 0.5, yy, z - 0.5), (x - 0.5, yy, z + 0.5), (x + 0.5, yy, z + 0.5), (x + 0.5, yy, z - 0.5)], [[0, 1, 2, 3]])
    P.emit('sea')
    finish('sea')


ISLE = {n[0]: n for n in L.ISLES}
TOP_COL = {
    'sand': '#EAD48E', 'grass': '#62B84C', 'grassB': '#58AD45', 'grass2': '#3F9A3F', 'grass2B': '#38903A', 'rock': '#8E7D6C', 'rockB': '#857463',
    'snow': '#F4F6F8', 'ash': '#5A524E', 'lava': '#FF5A1A', 'runway': '#4A4E55', 'pave': '#B9B2A6', 'path': '#D8C49A',
    'field1': '#E7C84A', 'field2': '#9ACD4A', 'field3': '#C99A55', 'dirt': '#8A6A44', 'moss': '#4C8E3C',
}


def top_mat(i, j, h, kind):
    x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
    ch = L._hash(i // 2, j // 2, 3) > 0.5
    if kind == 'hq':
        if L.RUNWAY[0] <= x <= L.RUNWAY[1] and L.RUNWAY[2] <= z <= L.RUNWAY[3]:
            return 'runway'
        if z < 13.5:
            return 'pave'
        return 'grassB' if ch else 'grass'
    if kind == 'stack':
        return 'moss'
    if h <= 1:
        return 'sand'
    if kind == 'volcano':
        v = ISLE['volcano']
        if math.hypot(x - v[1], z - v[2]) < v[3] * 0.24:
            return 'lava'
        return 'ash' if h >= 17 else ('rockB' if ch else 'rock') if h >= 10 else ('grassB' if ch else 'grass')
    if kind == 'mountain':
        if h >= 36:
            return 'snow'
        if h >= 27:
            return 'rockB' if ch else 'rock'
        if 9 <= h <= 21 and L._hash(i // 3, j // 2, 11) > 0.35:
            return ('field1', 'field2', 'field3')[(h // 3 + int(L._hash(i // 4, j // 3, 12) * 3)) % 3]
        return ('grass2B' if ch else 'grass2') if h > 12 else ('grassB' if ch else 'grass')
    if h <= 3:
        return 'grassB' if ch else 'grass'
    return 'grass2B' if ch else 'grass2'


def side_mats(top, h):
    """(lip material, body material) of an exposed side"""
    if top in ('sand',):
        return None, 'sand'
    if top in ('moss',):
        return 'moss', 'rockside'
    if top in ('rock', 'rockB', 'ash', 'snow', 'lava'):
        return (None if top != 'snow' else 'snow'), ('ash' if top in ('ash', 'lava') else 'rockside')
    if top in ('runway', 'pave'):
        return None, 'pave'
    return top, ('dirt' if h < 10 else 'rockside')


def build_islands():
    print('islands')
    M = scene()
    for k, c in TOP_COL.items():
        if k == 'lava':
            M.add(k, c, emit='#FF5A1A', strength=3.0)
        else:
            M.add(k, c, rough=0.9)
    M.add('rockside', '#ffffff', rough=0.95, tex=tex_cliff(), tile=8.0)
    for k, c in (('trunk', '#6A4A2A'), ('leaf', '#3F9A3F'), ('leaf2', '#5CB84A'), ('pine', '#2E7A3C'), ('palm', '#4CAF50'),
                 ('wall', '#F3EBDD'), ('wall2', '#F2D7B5'), ('wall3', '#DDE8F0'), ('roofR', '#C8453A'), ('roofB', '#3A6FB8'),
                 ('roofT', '#2E9A8A'), ('roofO', '#E08A2E'), ('door', '#3A2A20'), ('wood', '#9A6A3A'), ('stone', '#A8A29A'),
                 ('hangar', '#9AA3AE'), ('line', '#F2F2F2'), ('yellow', '#FFD84A'), ('red', '#D8342A'), ('white', '#F6F6F6'), ('rope', '#C8B08A')):
        M.add(k, c, rough=0.85)
    M.add('window', '#FFE6A0', emit='#FFC860', strength=1.5)
    M.add('glass', '#9FE0FF', emit='#9FE0FF', strength=0.8)
    M.add('lamp', '#FFF2A0', emit='#FFE060', strength=6)
    G = L.GRID
    K = L.KIND
    P = PB(M)
    used = set()          # cells with something built on them (no trees)
    TOP = [[None] * L.GNX for _ in range(L.GNZ)]
    for j in range(L.GNZ):
        for i in range(L.GNX):
            if 0 < G[j][i] < L.BLOCK:
                TOP[j][i] = top_mat(i, j, G[j][i], K[j][i])

    def flat(i, j):
        h = G[j][i]
        return all(0 <= j + dj < L.GNZ and 0 <= i + di < L.GNX and G[j + dj][i + di] == h for dj in (-1, 0, 1) for di in (-1, 0, 1))

    # ── houses (placed first: their cells become paths) ──
    houses = []
    for ti, (tx, tz, tr, tn) in enumerate(L.TOWNS):
        cand = []
        for j in range(L.GNZ):
            for i in range(L.GNX):
                x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
                h = G[j][i]
                if not (2 <= h < L.BLOCK) or math.hypot(x - tx, z - tz) > tr or not flat(i, j) or TOP[j][i] in ('runway', 'lava', 'snow'):
                    continue
                cand.append((L._hash(i, j, 70 + ti), i, j))
        cand.sort()
        n = 0
        for _, i, j in cand:
            x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
            if any(math.hypot(x - hx, z - hz) < 1.8 for (hx, hz, *_r) in houses):
                continue
            houses.append((x, z, G[j][i], i, j, ti, n))
            n += 1
            if n >= tn:
                break
    for (x, z, h, i, j, ti, n) in houses:
        TOP[j][i] = 'path'
        used.add((i, j))
        for (di, dj) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ii, jj = i + di, j + dj
            if 0 <= ii < L.GNX and 0 <= jj < L.GNZ and G[jj][ii] == h and L._hash(ii, jj, 71) > 0.45:
                TOP[jj][ii] = 'path'
                used.add((ii, jj))

    # ── greedy top faces per parcel ──
    for (cx, cz) in L.CELLS:
        i0, j0 = cx * 16 - L.GX0, cz * 16 - L.GZ0
        done = [[False] * 16 for _ in range(16)]
        for dj in range(16):
            for di in range(16):
                i, j = i0 + di, j0 + dj
                if done[dj][di] or not (0 < G[j][i] < L.BLOCK):
                    continue
                key = (G[j][i], TOP[j][i])
                w = 1
                while di + w < 16 and not done[dj][di + w] and 0 < G[j][i + w] < L.BLOCK and (G[j][i + w], TOP[j][i + w]) == key:
                    w += 1
                hgt = 1
                while dj + hgt < 16:
                    jj = j + hgt
                    if all(not done[dj + hgt][di + q] and 0 < G[jj][i + q] < L.BLOCK and (G[jj][i + q], TOP[jj][i + q]) == key for q in range(w)):
                        hgt += 1
                    else:
                        break
                for a in range(hgt):
                    for b in range(w):
                        done[dj + a][di + b] = True
                x0, z0 = L.GX0 + i, L.GZ0 + j
                y = float(key[0])
                B = P.at(x0 + 0.5, z0 + 0.5)
                B.faces(B.a(key[1]), [(x0, y, z0), (x0, y, z0 + hgt), (x0 + w, y, z0 + hgt), (x0 + w, y, z0 + w * 0 + 0)], [[0, 1, 2, 3]])
        # (the last vertex above is (x0 + w, y, z0))

    # ── sides: wherever the neighbour is lower ──
    def neigh(i, j):
        if 0 <= i < L.GNX and 0 <= j < L.GNZ:
            v = G[j][i]
            return -1 if v == L.BLOCK else v
        return -1
    for j in range(L.GNZ):
        for i in range(L.GNX):
            h = G[j][i]
            if not (0 < h < L.BLOCK):
                continue
            x0, z0 = L.GX0 + i, L.GZ0 + j
            B = P.at(x0 + 0.5, z0 + 0.5)
            lip, body = side_mats(TOP[j][i], h)
            for (di, dj, pa, pb) in ((1, 0, (x0 + 1, z0), (x0 + 1, z0 + 1)), (-1, 0, (x0, z0 + 1), (x0, z0)),
                                     (0, 1, (x0 + 1, z0 + 1), (x0, z0 + 1)), (0, -1, (x0, z0), (x0 + 1, z0))):
                nh = neigh(i + di, j + dj)
                if nh < 0 or nh >= h:
                    continue
                lo = 0.0 if nh == 0 else float(nh)
                mid = max(lo, h - 0.25) if lip else float(h)
                if mid > lo:
                    B.faces(B.a(body), [(pa[0], lo, pa[1]), (pb[0], lo, pb[1]), (pb[0], mid, pb[1]), (pa[0], mid, pa[1])], [[0, 1, 2, 3]])
                if lip and h > mid:
                    B.faces(B.a(lip), [(pa[0], mid, pa[1]), (pb[0], mid, pb[1]), (pb[0], h, pb[1]), (pa[0], h, pa[1])], [[0, 1, 2, 3]])

    # ── houses ──
    walls = ('wall', 'wall2', 'wall3')
    roofs = ('roofR', 'roofB', 'roofT', 'roofO')
    for (x, z, h, i, j, ti, n) in houses:
        B = P.at(x, z)
        r = L._hash(i, j, 80)
        w, d, hh = 0.62 + r * 0.25, 0.5 + L._hash(i, j, 81) * 0.2, 0.42 + L._hash(i, j, 82) * 0.22
        if L._hash(i, j, 83) > 0.5:
            w, d = d, w
        wall, roof = walls[int(L._hash(i, j, 84) * 3)], roofs[int(L._hash(i, j, 85) * 4)]
        y = float(h)
        if n == 0 and ti in (0, 2):         # the town hall / temple: a tower with a spire
            B.box2(x - 0.4, y, z - 0.4, x + 0.4, y + 1.6, z + 0.4, 'stone')
            B.faces(B.a('roofR' if ti == 0 else 'roofT'), [(x - 0.5, y + 1.6, z - 0.5), (x + 0.5, y + 1.6, z - 0.5), (x + 0.5, y + 1.6, z + 0.5), (x - 0.5, y + 1.6, z + 0.5), (x, y + 2.6, z)],
                    [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
            B.box(x, y + 1.15, z - 0.41, 0.22, 0.22, 0.02, 'window')
            B.box(x, y + 0.2, z - 0.41, 0.2, 0.4, 0.02, 'door')
            continue
        B.box2(x - w / 2, y, z - d / 2, x + w / 2, y + hh, z + d / 2, wall)
        ov = 0.07
        if w >= d:   # ridge along x
            vs = [(x - w / 2 - ov, y + hh, z - d / 2 - ov), (x + w / 2 + ov, y + hh, z - d / 2 - ov), (x + w / 2 + ov, y + hh + 0.32, z), (x - w / 2 - ov, y + hh + 0.32, z),
                  (x - w / 2 - ov, y + hh, z + d / 2 + ov), (x + w / 2 + ov, y + hh, z + d / 2 + ov)]
            B.faces(B.a(roof), vs, [[0, 1, 2, 3], [5, 4, 3, 2]])
            B.faces(B.a(wall), [(x - w / 2, y + hh, z - d / 2), (x - w / 2, y + hh, z + d / 2), (x - w / 2, y + hh + 0.3, z), (x + w / 2, y + hh, z - d / 2), (x + w / 2, y + hh, z + d / 2), (x + w / 2, y + hh + 0.3, z)], [[0, 1, 2], [3, 5, 4]])
            B.box(x, y + 0.14, z - d / 2 - 0.01, 0.14, 0.28, 0.02, 'door')
            B.box(x + w * 0.28, y + hh * 0.62, z - d / 2 - 0.01, 0.12, 0.12, 0.02, 'window')
            B.box(x - w * 0.28, y + hh * 0.62, z - d / 2 - 0.01, 0.12, 0.12, 0.02, 'window')
        else:        # ridge along z
            vs = [(x - w / 2 - ov, y + hh, z - d / 2 - ov), (x - w / 2 - ov, y + hh, z + d / 2 + ov), (x, y + hh + 0.32, z + d / 2 + ov), (x, y + hh + 0.32, z - d / 2 - ov),
                  (x + w / 2 + ov, y + hh, z - d / 2 - ov), (x + w / 2 + ov, y + hh, z + d / 2 + ov)]
            B.faces(B.a(roof), vs, [[0, 1, 2, 3], [5, 4, 3, 2]])
            B.faces(B.a(wall), [(x - w / 2, y + hh, z - d / 2), (x + w / 2, y + hh, z - d / 2), (x, y + hh + 0.3, z - d / 2), (x - w / 2, y + hh, z + d / 2), (x + w / 2, y + hh, z + d / 2), (x, y + hh + 0.3, z + d / 2)], [[0, 1, 2], [4, 3, 5]])
            B.box(x - w / 2 - 0.01, y + 0.14, z, 0.02, 0.28, 0.14, 'door')
            B.box(x - w / 2 - 0.01, y + hh * 0.62, z + d * 0.28, 0.02, 0.12, 0.12, 'window')
        if L._hash(i, j, 86) > 0.6:
            B.box(x + w * 0.25, y + hh + 0.3, z + 0.1, 0.09, 0.3, 0.09, 'stone')

    # ── windmill towers (the blades spin in the scene) ──
    for wm in L.WINDMILLS:
        x, z, y = wm['x'], wm['z'], float(wm['y'])
        c = L.cell_of(x, z)
        used.add(c)
        B = P.at(x, z)
        B.cyl(x, y, z, 0.32, 1.9, 'white', seg=8, r_top=0.22)
        B.faces(B.a('roofR'), [(x + math.cos(a) * 0.3, y + 1.9, z + math.sin(a) * 0.3) for a in [k * math.pi / 4 for k in range(8)]] + [(x, y + 2.35, z)],
                [[k, (k + 1) % 8, 8] for k in range(8)][::-1])
        B.box(x, y + 1.95, z - 0.3, 0.12, 0.12, 0.2, 'wood')
        B.box(x, y + 0.2, z - 0.31, 0.16, 0.4, 0.02, 'door')

    # ── lighthouse ──
    lx, lz, ly = L.LIGHTHOUSE
    used.add(L.cell_of(lx, lz))
    B = P.at(lx, lz)
    for k in range(5):
        B.cyl(lx, ly + k * 0.6, lz, 0.42 - k * 0.04, 0.6, 'red' if k % 2 == 0 else 'white', seg=10, r_top=0.38 - k * 0.04)
    B.cyl(lx, ly + 3.0, lz, 0.38, 0.08, 'stone', seg=10)
    B.cyl(lx, ly + 3.08, lz, 0.2, 0.42, 'lamp', seg=8)
    B.cyl(lx, ly + 3.5, lz, 0.28, 0.32, 'red', seg=8, r_top=0.0)

    # ── piers + moored boats next to the towns ──
    for ti, (tx, tz, tr, tn) in enumerate(L.TOWNS):
        best = None
        for k in range(24):
            a = 2 * math.pi * k / 24
            for dd in range(2, 16):
                x, z = tx + math.cos(a) * dd, tz + math.sin(a) * dd
                if L.gh(x, z) == 0:
                    ok = all(L.gh(x + math.cos(a) * q, z + math.sin(a) * q) == 0 and L.free(x + math.cos(a) * q, z + math.sin(a) * q, 1.0) for q in (0.5, 1.5, 2.5, 3.2))
                    if ok and (best is None or dd < best[0]):
                        best = (dd, x, z, a)
                    break
        if not best:
            continue
        _, x, z, a = best
        ca, sa = math.cos(a), math.sin(a)
        for q in range(7):
            px, pz = x + ca * (q * 0.45 - 0.3), z + sa * (q * 0.45 - 0.3)
            if not fits(px - 0.4, pz - 0.4, px + 0.4, pz + 0.4):
                break
            B = P.at(px, pz)
            B.box(px, L.WATER_Y + 0.32, pz, 0.5, 0.06, 0.5, 'wood', yaw=-math.degrees(a))
            if q % 2 == 0:
                B.box(px, L.WATER_Y + 0.1, pz, 0.08, 0.5, 0.08, 'wood')
        bx, bz = x + ca * 1.6 - sa * 0.7, z + sa * 1.6 + ca * 0.7
        if fits(bx - 0.6, bz - 0.6, bx + 0.6, bz + 0.6):
            B = P.at(bx, bz)
            B.box(bx, L.WATER_Y + 0.12, bz, 0.34, 0.16, 0.8, 'red' if ti % 2 else 'roofB', yaw=-math.degrees(a) + 90)
            B.box(bx, L.WATER_Y + 0.22, bz, 0.26, 0.04, 0.6, 'wood', yaw=-math.degrees(a) + 90)

    # ── rope bridges between close sea stacks ──
    st = sorted(L.STACKS, key=lambda s: s[0])
    bridges = 0
    for a_ in range(len(st)):
        for b_ in range(a_ + 1, len(st)):
            sa_, sb = st[a_], st[b_]
            d = math.hypot(sa_[0] - sb[0], sa_[1] - sb[1])
            if d > 10 or min(sa_[3], sb[3]) < 18 or bridges >= 4:
                continue
            y = min(sa_[3], sb[3]) - 5
            ux, uz = (sb[0] - sa_[0]) / d, (sb[1] - sa_[1]) / d
            n = int(d / 0.35)
            for k in range(n + 1):
                t = k / n
                if t * d < sa_[2] - 0.2 or (1 - t) * d < sb[2] - 0.2:
                    continue
                px, pz = sa_[0] + ux * d * t, sa_[1] + uz * d * t
                if not fits(px - 0.35, pz - 0.35, px + 0.35, pz + 0.35):
                    continue
                sag = math.sin(math.pi * t) * 0.9
                B = P.at(px, pz)
                B.box(px, y - sag, pz, 0.22, 0.04, 0.5, 'wood', yaw=-math.degrees(math.atan2(uz, ux)) + 90)
            bridges += 1

    # ── trees, palms, rocks ──
    for j in range(L.GNZ):
        for i in range(L.GNX):
            h = G[j][i]
            top = TOP[j][i]
            if not (0 < h < L.BLOCK) or (i, j) in used or top is None:
                continue
            x, z = L.GX0 + i + 0.5 + (L._hash(i, j, 94) - 0.5) * 0.4, L.GZ0 + j + 0.5 + (L._hash(i, j, 95) - 0.5) * 0.4
            k = K[j][i]
            r = L._hash(i, j, 91)
            if not fits(x - 0.45, z - 0.45, x + 0.45, z + 0.45):
                continue
            y = float(h)
            B = P.at(x, z)
            s = 0.7 + L._hash(i, j, 92) * 0.6
            if top == 'sand' and k in ('atoll', 'village', 'south', 'light', 'islet', 'stackfoot', 'north', 'harbour') and r > 0.86:
                lean = (L._hash(i, j, 96) - 0.5) * 0.3
                for q in range(4):
                    B.box(x + lean * q * 0.25, y + 0.12 + q * 0.22, z, 0.07, 0.24, 0.07, 'trunk')
                ty = y + 0.95
                tx = x + lean
                for q in range(4):
                    a = q * math.pi / 2 + 0.4
                    B.box(tx + math.cos(a) * 0.22, ty - 0.05, z + math.sin(a) * 0.22, 0.42, 0.05, 0.14, 'palm', yaw=-math.degrees(a))
                continue
            dens = {'mountain': 0.55, 'stack': 0.45, 'west': 0.5, 'harbour': 0.62, 'volcano': 0.72, 'rocks': 0.6, 'hq': 0.9}.get(k, 0.7)
            if top in ('grass', 'grassB', 'grass2', 'grass2B', 'moss') and r > dens:
                if h >= 12 or k == 'stack':
                    B.box(x, y + 0.12 * s, z, 0.1 * s, 0.24 * s, 0.1 * s, 'trunk')
                    for q, ww in enumerate((0.62, 0.44, 0.26)):
                        B.box(x, y + (0.3 + q * 0.26) * s, z, ww * s, 0.24 * s, ww * s, 'pine')
                else:
                    B.box(x, y + 0.17 * s, z, 0.11 * s, 0.34 * s, 0.11 * s, 'trunk')
                    B.box(x, y + 0.5 * s, z, 0.56 * s, 0.4 * s, 0.56 * s, 'leaf' if L._hash(i, j, 93) > 0.5 else 'leaf2')
                    B.box(x, y + 0.78 * s, z, 0.34 * s, 0.22 * s, 0.34 * s, 'leaf2')
            elif top in ('rock', 'rockB', 'ash') and r > 0.9:
                B.box(x, y + 0.15, z, 0.4 * s, 0.3 * s, 0.35 * s, 'stone', yaw=r * 90)
    # rocks in the shallows
    for j in range(0, L.GNZ):
        for i in range(0, L.GNX):
            if G[j][i] != 0 or L._hash(i, j, 97) < 0.975:
                continue
            x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
            if not L.owned(x, z) or not fits(x - 0.5, z - 0.5, x + 0.5, z + 0.5):
                continue
            near = any(0 < L.gh(x + dx, z + dz) < L.BLOCK for dx in (-2, 0, 2) for dz in (-2, 0, 2))
            if near:
                s = 0.4 + L._hash(i, j, 98) * 0.5
                B = P.at(x, z)
                B.box(x, L.WATER_Y + s * 0.2, z, s, s * 0.7, s * 0.8, 'stone', yaw=L._hash(i, j, 99) * 90)

    # ── the pilot HQ (human scale) + mini runway markings ──
    rx = (L.RUNWAY[0] + L.RUNWAY[1]) / 2
    for zz in np.arange(L.RUNWAY[2] + 3, L.RUNWAY[3] - 1, 2.0):
        B = P.at(rx, zz)
        B.box(rx, L.RUNWAY_Y + 0.01, zz, 0.12, 0.02, 0.9, 'line')
    for xx in (L.RUNWAY[0] + 0.15, L.RUNWAY[1] - 0.15):
        for z0 in (L.RUNWAY[2], 16.0, 32.0):
            z1 = min(L.RUNWAY[3], z0 + 16 if z0 > L.RUNWAY[2] else 16.0)
            B = P.at(xx, (z0 + z1) / 2)
            B.box2(xx - 0.05, L.RUNWAY_Y + 0.005, z0 + 0.05, xx + 0.05, L.RUNWAY_Y + 0.02, z1 - 0.05, 'yellow')
    for k in range(4):   # threshold stripes
        B = P.at(rx, L.RUNWAY[2] + 0.8)
        B.box(L.RUNWAY[0] + 0.5 + k * 0.67, L.RUNWAY_Y + 0.01, L.RUNWAY[2] + 0.8, 0.3, 0.02, 1.0, 'line')
    hx, hz = L.HANGAR
    B = P.at(hx, hz)
    y0 = L.RUNWAY_Y
    B.box2(hx - 4.2, y0, hz - 3.2, hx - 3.8, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx + 3.8, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx - 4.2, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz - 2.8, 'hangar', collide=True)
    for k in range(9):
        a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
        p = [(hx + math.cos(a) * 4.3, y0 + 4.2 + math.sin(a) * 1.8) for a in (a0, a1)]
        B.faces(B.a('roofR'), [(p[0][0], p[0][1], hz - 3.3), (p[1][0], p[1][1], hz - 3.3), (p[1][0], p[1][1], hz + 3.1), (p[0][0], p[0][1], hz + 3.1)],
                [[0, 1, 2, 3], [3, 2, 1, 0]])
    B.box(hx, y0 + 4.6, hz + 3.05, 5.0, 0.8, 0.1, 'yellow')
    tx, tz = hx + 6.0, hz - 1.0
    B.box2(tx - 0.9, y0, tz - 0.9, tx + 0.9, y0 + 6, tz + 0.9, 'hangar', collide=True)
    B.box2(tx - 1.3, y0 + 6, tz - 1.3, tx + 1.3, y0 + 7.4, tz + 1.3, 'glass')
    B.box2(tx - 1.4, y0 + 7.4, tz - 1.4, tx + 1.4, y0 + 7.7, tz + 1.4, 'roofR')
    B.box(tx, y0 + 8.1, tz, 0.08, 0.8, 0.08, 'white')
    B.box(tx, y0 + 8.55, tz, 0.16, 0.16, 0.16, 'lamp')
    P.emit('isl')
    finish('islands')


def build_cliffs():
    """the canyon walls (rock, to the sky) + the painted horizon walls + ledges, caves, little temples, waterfall pools"""
    print('cliffs')
    M = scene()
    M.add('cliff', '#ffffff', rough=0.95, tex=tex_cliff(), tile=16.0)
    unlit(M, 'horizon', tex_horizon(), 1.0)
    for k, c in (('moss', '#4C8E3C'), ('pine', '#2E7A3C'), ('trunk', '#6A4A2A'), ('rock', '#857463'), ('cave', '#1E1A18'), ('vine', '#3E8A34'),
                 ('temple', '#C8453A'), ('gold', '#F2C14E'), ('wood', '#9A6A3A')):
        M.add(k, c, rough=0.9)
    M.add('foam', '#F4FBFF', emit='#FFFFFF', strength=0.4)
    G = L.GRID
    P = PB(M)
    T = L.WALL_TOP

    def is_cliff(i, j):
        return 0 <= i < L.GNX and 0 <= j < L.GNZ and G[j][i] == L.BLOCK

    def open_(i, j):
        if not (0 <= i < L.GNX and 0 <= j < L.GNZ):
            return False
        x, z = L.GX0 + i + 0.5, L.GZ0 + j + 0.5
        return L.owned(x, z) and G[j][i] != L.BLOCK

    faces = []   # (x, z, nx, nz, top) centres of exposed 1 m faces, for decoration
    CH = {}
    for j in range(L.GNZ):
        for i in range(L.GNX):
            if is_cliff(i, j):
                CH[(i, j)] = L.cliff_h(L.GX0 + i + 0.5, L.GZ0 + j + 0.5)
    tops = []
    for (i, j), h in CH.items():
        x0, z0 = L.GX0 + i, L.GZ0 + j
        B = P.at(x0 + 0.5, z0 + 0.5)
        B.faces(B.a('moss'), [(x0, h, z0), (x0, h, z0 + 1), (x0 + 1, h, z0 + 1), (x0 + 1, h, z0)], [[0, 1, 2, 3]])
        for (di, dj, pa, pb, nx, nz) in ((1, 0, (x0 + 1, z0), (x0 + 1, z0 + 1), 1, 0), (-1, 0, (x0, z0 + 1), (x0, z0), -1, 0),
                                         (0, 1, (x0 + 1, z0 + 1), (x0, z0 + 1), 0, 1), (0, -1, (x0, z0), (x0 + 1, z0), 0, -1)):
            ii, jj = i + di, j + dj
            if open_(ii, jj):
                lo = 0.0
            elif (ii, jj) in CH and CH[(ii, jj)] < h:
                lo = CH[(ii, jj)]
            else:
                continue
            B.faces(B.a('cliff'), [(pa[0], lo, pa[1]), (pb[0], lo, pb[1]), (pb[0], h, pb[1]), (pa[0], h, pa[1])], [[0, 1, 2, 3]])
            B.faces(B.a('moss'), [(pa[0], h - 0.3, pa[1]), (pb[0], h - 0.3, pb[1]), (pb[0], h, pb[1]), (pa[0], h, pa[1])], [[3, 2, 1, 0]])
            if lo == 0.0:
                faces.append(((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, nx, nz, h))
        if L._hash(i, j, 141) > 0.8:
            tops.append((x0 + 0.5 + (L._hash(i, j, 142) - 0.5) * 0.5, z0 + 0.5 + (L._hash(i, j, 143) - 0.5) * 0.5, h))
    for (x, z, h) in tops:            # pines on the mesas
        if not fits(x - 0.45, z - 0.45, x + 0.45, z + 0.45) and not all(L.owned(x + dx, z + dz) for dx in (-0.45, 0.45) for dz in (-0.45, 0.45)):
            continue
        if parcel_of(x - 0.45, z - 0.45) != parcel_of(x + 0.45, z + 0.45):
            continue
        s = 0.8 + L._hash(int(x * 7), int(z * 7), 144) * 0.9
        B = P.at(x, z)
        B.box(x, h + 0.15 * s, z, 0.1 * s, 0.3 * s, 0.1 * s, 'trunk')
        for qq, ww in enumerate((0.62, 0.44, 0.26)):
            B.box(x, h + (0.38 + qq * 0.26) * s, z, ww * s, 0.24 * s, ww * s, 'pine')

    # the painted horizon on every edge (behind the cliffs it shows above them)
    for e in L.EDGES:
        ins = 0.03
        x0, z0, x1, z1 = e['x0'] + e['nx'] * ins, e['z0'] + e['nz'] * ins, e['x1'] + e['nx'] * ins, e['z1'] + e['nz'] * ins
        B = P.at((x0 + x1) / 2 + e['nx'] * 0.5, (z0 + z1) / 2 + e['nz'] * 0.5)
        if e['x0'] == e['x1']:
            u0, u1 = e['z0'] / 48, e['z1'] / 48
        else:
            u0, u1 = e['x0'] / 48, e['x1'] / 48
        B.quad((x0, 0.0, z0), (x1, 0.0, z1), (x1, T, z1), (x0, T, z0), 'horizon', uv=((u0, 0), (u1, 0), (u1, 1), (u0, 1)))

    # ledges with moss + pines + vines, caves, two little temples
    rng = np.random.default_rng(17)
    temples = 0
    for k, (x, z, nx, nz, ftop) in enumerate(faces):
        r = rng.random()
        if r < 0.05 and ftop > 14:
            w = 1.6 + rng.random() * 2.4
            dpt = 0.6 + rng.random() * 1.0
            y = 6 + rng.random() * (ftop - 10)
            th = 0.4 + rng.random() * 0.6
            cx, cz = x + nx * dpt / 2, z + nz * dpt / 2
            sx, sz = (dpt, w) if nx else (w, dpt)
            if not fits(cx - sx / 2 - 0.05, cz - sz / 2 - 0.05, cx + sx / 2 + 0.05, cz + sz / 2 + 0.05) and not all(
                    L.owned(px, pz) for px in (cx - sx / 2, cx + sx / 2) for pz in (cz - sz / 2, cz + sz / 2)):
                continue
            if parcel_of(cx - sx / 2 + 0.01, cz - sz / 2 + 0.01) != parcel_of(cx + sx / 2 - 0.01, cz + sz / 2 - 0.01):
                continue
            B = P.at(cx, cz)
            B.box(cx, y - th / 2, cz, sx, th, sz, 'rock')
            B.box(cx, y + 0.04, cz, sx, 0.08, sz, 'moss')
            big = w > 3.0 and dpt > 1.2 and temples < 3
            if big:
                temples += 1
                for q, (ww, hh) in enumerate(((0.9, 0.45), (0.7, 0.4), (0.5, 0.35))):
                    yy = y + 0.08 + q * 0.5
                    B.box(cx, yy + hh / 2 - 0.05, cz, ww * 0.6, hh, ww * 0.6, 'temple' if q % 2 == 0 else 'wood')
                    B.box(cx, yy + hh - 0.02, cz, ww, 0.06, ww, 'temple')
                B.box(cx, y + 1.65, cz, 0.06, 0.3, 0.06, 'gold')
            else:
                for q in range(int(1 + rng.random() * 3)):
                    off = (rng.random() - 0.5) * (w - 0.6)
                    px, pz = (cx + (rng.random() - 0.5) * (dpt - 0.3), cz + off) if nx else (cx + off, cz + (rng.random() - 0.5) * (dpt - 0.3))
                    s = 0.6 + rng.random() * 0.6
                    B.box(px, y + 0.15 * s, pz, 0.08 * s, 0.3 * s, 0.08 * s, 'trunk')
                    for qq, ww in enumerate((0.5, 0.34, 0.2)):
                        B.box(px, y + (0.34 + qq * 0.22) * s, pz, ww * s, 0.2 * s, ww * s, 'pine')
            if rng.random() > 0.4:   # a vine hanging under it
                vl = 1.5 + rng.random() * 5
                off = (rng.random() - 0.5) * (w - 0.4)
                vx, vz = (x + nx * 0.06, z + off) if nx else (x + off, z + nz * 0.06)
                if L.owned(vx, vz):
                    B.box(vx, y - th - vl / 2, vz, 0.05 if nx else 0.18, vl, 0.18 if nx else 0.05, 'vine')
        elif r < 0.075 and ftop > 10:
            y = 3 + rng.random() * (ftop - 7)
            cw, chh = 0.8 + rng.random() * 1.2, 0.8 + rng.random() * 1.0
            B = P.at(x + nx * 0.3, z + nz * 0.3)
            px, pz = x + nx * 0.02, z + nz * 0.02
            if nx:
                B.faces(B.a('cave'), [(px, y, z - cw / 2), (px, y, z + cw / 2), (px, y + chh, z + cw / 2), (px, y + chh, z - cw / 2)], [[0, 1, 2, 3]])
            else:
                B.faces(B.a('cave'), [(x - cw / 2, y, pz), (x + cw / 2, y, pz), (x + cw / 2, y + chh, pz), (x - cw / 2, y + chh, pz)], [[0, 1, 2, 3]])

    # waterfall pools + a lip of rock where each one pours from
    for wf in L.WATERFALLS:
        x, z, nx, nz, top, w = wf['x'], wf['z'], wf['nx'], wf['nz'], wf['top'], wf['w']
        fx, fz = x + nx * 0.45, z + nz * 0.45       # the rock face
        B = P.at(fx + nx * 1.0, fz + nz * 1.0)
        lx, lz = fx + nx * 0.4, fz + nz * 0.4
        B.box(lx, top + 0.2, lz, 0.8 if nx else w + 0.8, 0.5, w + 0.8 if nx else 0.8, 'rock')
        B.box(lx, top + 0.48, lz, 0.8 if nx else w + 0.8, 0.08, w + 0.8 if nx else 0.8, 'moss')
        for q in range(9):
            a = q / 8
            px = fx + nx * (0.4 + rng.random() * 1.6) + (0 if nx else (a - 0.5) * (w + 1.2))
            pz = fz + nz * (0.4 + rng.random() * 1.6) + (0 if nz else (a - 0.5) * (w + 1.2))
            s = 0.35 + rng.random() * 0.45
            if L.owned(px, pz):
                B.box(px, L.WATER_Y + s * 0.25, pz, s, s * 0.5, s, 'foam')
    P.emit('cliff')
    finish('cliffs')


def cloud_blob(B, x, y, z, r, seed, flat=0.55):
    rng = np.random.default_rng(seed)
    n = int(5 + r * 2.2)
    for k in range(n):
        a = rng.random() * 2 * math.pi
        d = rng.random() ** 0.7 * r
        s = (0.7 + rng.random() * 0.7) * (0.6 + r * 0.3) * (1 - 0.35 * d / r)
        cx, cz = x + math.cos(a) * d, z + math.sin(a) * d
        cy = y + (rng.random() - 0.3) * r * flat * 0.6
        B.box(cx, cy, cz, s, s * 0.75, s, 'cloud')
        B.box(cx, cy - s * 0.4, cz, s * 0.92, s * 0.1, s * 0.92, 'cloudsh')


def build_clouds():
    print('clouds')
    M = scene()
    M.add('cloud', '#FFFFFF', rough=1.0, emit='#FFFFFF', strength=0.35)
    M.add('cloudsh', '#C9D6E6', rough=1.0)
    M.add('fog', '#EEF5FA', rough=1.0, emit='#E8F2F8', strength=0.55)
    P = PB(M)
    for c in L.CLOUDS:
        B = P.at(c['x'], c['z'])
        cloud_blob(B, c['x'], c['y'], c['z'], c['r'], c['seed'])
    # a low fog bank along the horizon walls hides where the sea meets the painting
    k = 0
    for e in L.EDGES:
        if e['kind'] != 'sky':
            continue
        ln = abs(e['x1'] - e['x0']) + abs(e['z1'] - e['z0'])
        u = 0.6
        while u < ln - 0.6:
            k += 1
            s = 1.4 + h1(k, 51) * 1.6
            bx = e['x0'] + (u if e['z0'] == e['z1'] else 0) + e['nx'] * (0.5 + s / 2 + h1(k, 52) * 0.8)
            bz = e['z0'] + (u if e['x0'] == e['x1'] else 0) + e['nz'] * (0.5 + s / 2 + h1(k, 52) * 0.8)
            if fits(bx - s / 2, bz - s / 2, bx + s / 2, bz + s / 2) and L.gh(bx, bz) == 0:
                B = P.at(bx, bz)
                B.box(bx, L.WATER_Y + s * 0.18 + h1(k, 53) * 0.5, bz, s, s * 0.45, s, 'fog')
            u += 1.1 + h1(k, 54) * 0.9
    P.emit('cloud')
    finish('clouds')


def build_props():
    """little moving things: windmill blades, sailboats, hot-air balloons, the waterfall / water textures"""
    print('props')
    tex_water(os.path.join(IMAGES, 'water.png'))
    tex_waterfall(os.path.join(IMAGES, 'waterfall.png'))
    # windmill blades: spin about z, centred on the hub
    M = scene()
    M.add('sail', '#F4EEDC', rough=0.8)
    M.add('wood', '#7A5230', rough=0.8)
    B = Builder(M)
    B.box(0, 0, 0, 0.12, 0.12, 0.08, 'wood')
    for k in range(4):
        a = k * 90
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        B.box(ca * 0.48, sa * 0.48, 0, 0.9 if k % 2 == 0 else 0.05, 0.05 if k % 2 == 0 else 0.9, 0.03, 'wood')
        B.box(ca * 0.55 - sa * 0.09, sa * 0.55 + ca * 0.09, 0.01, 0.62 if k % 2 == 0 else 0.16, 0.16 if k % 2 == 0 else 0.62, 0.02, 'sail')
    B.emit('blades')
    finish('mill_blades')
    # sailboat (nose +z, 1.3 m)
    M = scene()
    M.add('hull', '#F4F4F4', rough=0.6)
    M.add('stripe', '#2E6FD0', rough=0.6)
    M.add('deck', '#B07A44', rough=0.8)
    M.add('sail', '#FFFFFF', rough=0.7)
    M.add('flag', '#D8342A', rough=0.7)
    B = Builder(M)
    loft(B, [(-0.6, 0.2, 0.14, 0.12), (0.2, 0.26, 0.16, 0.12), (0.62, 0.03, 0.08, 0.16)], 'hull', seg=8, flat=0.7)
    B.box(0, 0.24, -0.05, 0.4, 0.03, 0.9, 'deck')
    B.box(0, 0.2, -0.05, 0.47, 0.04, 1.0, 'stripe')
    B.box(0, 0.85, 0.0, 0.04, 1.25, 0.04, 'deck')
    B.faces(B.a('sail'), [(0.0, 0.32, -0.5), (0.0, 0.32, 0.0), (0.0, 1.42, 0.0)], [[0, 1, 2], [2, 1, 0]])
    B.faces(B.a('sail'), [(0.0, 0.36, 0.05), (0.0, 0.36, 0.5), (0.0, 1.3, 0.05)], [[0, 1, 2], [2, 1, 0]])
    B.box(0, 1.5, -0.08, 0.02, 0.1, 0.16, 'flag')
    B.emit('boat')
    finish('boat')
    # hot-air balloons (3 colours)
    for n, (c1, c2) in enumerate((('#E8453A', '#FFD84A'), ('#3A8AE8', '#F6F6F6'), ('#2EAA6A', '#F2A23A'))):
        M = scene()
        M.add('a', c1, rough=0.7)
        M.add('b', c2, rough=0.7)
        M.add('basket', '#8A5A30', rough=0.9)
        M.add('rope', '#4A3A2A', rough=0.9)
        M.add('fire', '#FFB347', emit='#FF8A2A', strength=5)
        B = Builder(M)
        rows = [(0.35, 0.3), (0.62, 0.28), (0.78, 0.28), (0.82, 0.28), (0.76, 0.28), (0.6, 0.26), (0.36, 0.22)]
        y = 0.7
        for q, (r, hh) in enumerate(rows):
            for k in range(8):
                a = 2 * math.pi * k / 8
                B.box(math.cos(a) * r * 0.82, y + hh / 2, math.sin(a) * r * 0.82, r * 0.68, hh, r * 0.68, 'a' if (k + q) % 2 == 0 else 'b', yaw=-math.degrees(a))
            y += hh
        B.box(0, 0.15, 0, 0.32, 0.26, 0.32, 'basket')
        for (sx, sz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            B.box(sx * 0.15, 0.48, sz * 0.15, 0.02, 0.44, 0.02, 'rope')
        B.box(0, 0.62, 0, 0.1, 0.12, 0.1, 'fire')
        B.emit('balloon')
        finish(f'balloon_{n}')


# ───────────────────────── planes ─────────────────────────
JETS = [
    # name, body, trim, glow
    ('Sparrow', '#E8E2D0', '#C8402A', '#FFB347'),
    ('Falcon', '#B9C3CE', '#2E6FD0', '#FF9A3A'),
    ('Raptor', '#7D8894', '#E8B030', '#FF8A2A'),
    ('Phantom', '#2C2A38', '#8A4AF0', '#B07AFF'),
    ('Sky God', '#F4EEDC', '#F2C14E', '#FFE07A'),
]


def jet_model(B, tier):
    if tier == 0:   # propeller plane
        loft(B, [(-1.0, 0.08, 0.1, 0.0), (-0.4, 0.2, 0.22, 0.02), (0.5, 0.24, 0.26, 0.02), (0.95, 0.2, 0.2, 0.0)], 'body', seg=8)
        wing(B, -0.05, 0.4, 1.15, 0.0, 0.3, -0.05, 0.06, 'body', dihedral=0.06)
        wing(B, -1.0, -0.75, 0.5, -1.0, -0.85, 0.05, 0.04, 'trim')
        fin(B, -1.0, -0.7, -0.98, -0.85, 0.45, 0.0, 'trim')
        B.box(0, 0.22, 0.2, 0.28, 0.16, 0.45, 'glass')
        B.cyl(0, -0.05, 1.0, 0.08, 0.1, 'dark', seg=8) if False else B.box(0, 0.02, 1.0, 0.12, 0.12, 0.1, 'dark')
        B.box(0, 0.02, 1.07, 0.9, 0.07, 0.03, 'dark')   # prop blade (spun as the engine runs)
        for s in (-1, 1):
            B.box(s * 1.08, -0.02, 0.15, 0.1, 0.04, 0.3, 'trim')
        return
    L_ = 1.15 if tier < 3 else 1.0
    if tier == 3:   # flying wing
        wing(B, -0.9, 0.9, 1.3, -0.95, -0.6, 0.0, 0.12, 'body', root_x=0.0)
        loft(B, [(-0.8, 0.18, 0.1, 0.02), (0.2, 0.3, 0.16, 0.04), (0.95, 0.06, 0.04, 0.0)], 'body', seg=6)
        B.box(0, 0.14, 0.3, 0.24, 0.1, 0.4, 'glass')
        for s in (-1, 1):
            B.box(s * 0.55, 0.0, -0.45, 0.6, 0.04, 0.06, 'trim')
            B.box(s * 0.3, 0.02, -0.85, 0.16, 0.08, 0.05, 'flame')
        return
    loft(B, [(-1.05, 0.12, 0.12, 0.0), (-0.5, 0.2, 0.18, 0.0), (0.3, 0.2, 0.2, 0.02), (0.8, 0.12, 0.12, 0.0), (L_, 0.02, 0.02, 0.0)], 'body', seg=8)
    B.box(0, 0.19, 0.42, 0.22, 0.14, 0.5, 'glass')
    sweep = 0.55 if tier == 1 else 0.7
    wing(B, -0.6, 0.35, 1.0 if tier < 4 else 1.15, -0.6 - sweep * 0.2, -0.35, 0.0, 0.06, 'body')
    wing(B, -1.05, -0.75, 0.5, -1.1, -0.95, 0.02, 0.04, 'body')
    if tier == 1:
        fin(B, -1.05, -0.6, -1.08, -0.92, 0.55, 0.0, 'trim')
    else:
        for s in (-1, 1):
            fin(B, -1.05, -0.65, -1.08, -0.92, 0.5, s * 0.18, 'trim', cant=s * 0.25)
    for s in (-1, 1):
        B.box(s * 0.6, 0.0, -0.15, 0.5, 0.065, 0.08, 'trim')
        B.box(s * 0.28, -0.08, -0.2, 0.12, 0.1, 0.6, 'dark')   # intakes
    B.box(0, 0.0, -1.1, 0.16, 0.16, 0.08, 'flame')
    if tier == 4:
        B.ring(0, 0.32, -0.2, 0.42, 0.5, 0.04, 'trim', seg=20)
        for s in (-1, 1):
            B.box(s * 1.1, 0.0, -0.45, 0.06, 0.25, 0.25, 'trim')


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
    mats_plane(M, '#3A3E46', '#D8342A', glow='#FF5030')
    B = Builder(M)
    jet_model(B, 2)
    B.emit('drone')
    finish('drone')
    # boss bomber (6 m)
    M = scene()
    mats_plane(M, '#4A3A3A', '#D8342A', glow='#FF5030')
    B = Builder(M)
    loft(B, [(-3.0, 0.3, 0.35, 0.0), (-1.5, 0.55, 0.6, 0.0), (1.5, 0.55, 0.6, 0.0), (2.6, 0.35, 0.4, 0.0), (3.0, 0.05, 0.05, 0.0)], 'body', seg=10)
    wing(B, -0.8, 0.8, 3.4, -1.4, -0.6, 0.1, 0.16, 'body', root_x=0.3)
    wing(B, -3.0, -2.3, 1.3, -3.1, -2.7, 0.3, 0.1, 'body')
    fin(B, -3.0, -2.0, -3.0, -2.6, 1.3, 0.0, 'trim', th=0.1)
    for s in (-1, 1):
        for xx in (1.1, 2.2):
            B.box(s * xx, -0.15, 0.0, 0.34, 0.34, 1.1, 'dark')
            B.box(s * xx, -0.15, -0.58, 0.24, 0.24, 0.06, 'flame')
    B.box(0, 0.45, 1.9, 0.5, 0.3, 0.7, 'glass')
    B.box(0, 0.62, 0.0, 0.4, 0.06, 4.0, 'trim')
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


PARTS = {'sea': build_sea, 'islands': build_islands, 'cliffs': build_cliffs, 'clouds': build_clouds, 'props': build_props, 'jets': build_jets, 'fx': build_fx,
         'planeicons': render_plane_icons, 'icons': draw_icons}

if __name__ == '__main__':
    L.write_ts()
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
    print('done', REPORT)
