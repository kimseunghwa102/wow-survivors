"""
WOW SKY ACES — every model for the estate (-29,130). Run: python3 gods/blender/build_sky.py [part ...]
  sea.glb            the water (one sheet per parcel) + shallows around the islands
  islands.glb        voxel islands (collider = the visible mesh), runway + hangar
  clouds.glb         puffy voxel clouds in the sky + the cloud wall along the estate edge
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


# ───────────────────────── the sea, islands, clouds ─────────────────────────
def tex_water():
    n = 64
    rng = np.random.default_rng(3)
    base = np.zeros((n, n, 3))
    base[:] = (0.16, 0.38, 0.72)
    shade = rng.random((n // 8, n // 8))
    shade = np.kron(shade, np.ones((8, 8)))
    base *= (0.9 + 0.12 * shade)[..., None]
    spark = rng.random((n, n)) > 0.975
    base[spark] = (0.85, 0.93, 1.0)
    Image.fromarray((base * 255).astype(np.uint8)).resize((256, 256), Image.NEAREST).save(tpath('water.png'))
    return tpath('water.png')


def build_sea():
    print('sea')
    M = scene()
    M.add('water', '#ffffff', rough=0.2, metal=0.1, tex=tex_water(), tile=10.0)
    M.add('shallow', '#5FB4E6', rough=0.3)
    M.add('foam', '#E8F6FF', rough=0.5)
    for (cx, cz) in L.CELLS:
        B = Builder(M)
        x0, z0 = cx * 16, cz * 16
        B.quad((x0, L.WATER_Y, z0), (x0, L.WATER_Y, z0 + 16), (x0 + 16, L.WATER_Y, z0 + 16), (x0 + 16, L.WATER_Y, z0), 'water',
               uv=((0, 0), (0, 4), (4, 4), (4, 0)))
        # shallows + foam: voxels of water next to land
        for j in range(L.GNZ):
            for i in range(L.GNX):
                x, z = L.GX0 + (i + 0.5) * L.VOX, L.GZ0 + (j + 0.5) * L.VOX
                if math.floor(x / 16) != cx or math.floor(z / 16) != cz or L.GRID[j][i] > 0:
                    continue
                near = 99
                for dj in range(-2, 3):
                    for di in range(-2, 3):
                        jj, ii = j + dj, i + di
                        if 0 <= jj < L.GNZ and 0 <= ii < L.GNX and L.GRID[jj][ii] > 0:
                            near = min(near, max(abs(dj), abs(di)))
                if near <= 2:
                    hv = L.VOX / 2
                    yy = L.WATER_Y + 0.02
                    B.faces(B.a('foam' if near == 1 else 'shallow'), [(x - hv, yy, z - hv), (x - hv, yy, z + hv), (x + hv, yy, z + hv), (x + hv, yy, z - hv)], [[0, 1, 2, 3]])
        B.emit(f'sea_{cx}_{cz}')
    finish('sea')


COL_SAND, COL_GRASS, COL_GRASS2, COL_ROCK, COL_SNOW = '#E9D28C', '#5BB04A', '#3F8E3A', '#8C7A68', '#F2F2F2'


def build_islands():
    print('islands')
    M = scene()
    for k, c in (('sand', COL_SAND), ('grass', COL_GRASS), ('grass2', COL_GRASS2), ('rock', COL_ROCK), ('lava', '#FF5A1A'), ('dirt', '#8A6A44'),
                 ('tree', '#2F7A34'), ('tree2', '#4C9A3E'), ('trunk', '#6A4A2A'), ('runway', '#4A4E55'), ('line', '#F2F2F2'),
                 ('hangar', '#9AA3AE'), ('roof', '#C85A3A'), ('door', '#2A2E36'), ('glass', '#9FE0FF'), ('yellow', '#FFD84A')):
        if k == 'lava':
            M.add(k, c, emit='#FF5A1A', strength=3.0)
        elif k == 'glass':
            M.add(k, c, emit='#9FE0FF', strength=0.8)
        else:
            M.add(k, c, rough=0.9)
    BS = {}

    def BP(x, z):
        key = (math.floor(x / 16), math.floor(z / 16))
        if key not in BS:
            BS[key] = Builder(M)
        return BS[key]
    for j in range(L.GNZ):
        for i in range(L.GNX):
            h = L.GRID[j][i]
            if h <= 0:
                continue
            x, z = L.GX0 + (i + 0.5) * L.VOX, L.GZ0 + (j + 0.5) * L.VOX
            B = BP(x, z)
            on_runway = L.RUNWAY[0] - 2 <= x <= L.RUNWAY[1] + 2 and L.RUNWAY[2] - 3 <= z <= L.RUNWAY[3] + 2 and h <= L.RUNWAY_Y
            top = 'sand' if h <= 1 else 'grass' if h <= 6 else 'grass2' if h <= 11 else 'rock'
            if h >= 13 and math.hypot(x - L.ISLES[0][0], z - L.ISLES[0][1]) < 3.5:
                top = 'lava'
            # a dirt column + a 0.4 m top layer of the surface colour (pixel stepped look)
            B.box2(x - 1, L.WATER_Y - 0.6, z - 1, x + 1, h - 0.4, z + 1, 'dirt' if h > 1 else 'sand')
            B.box2(x - 1, h - 0.4, z - 1, x + 1, h, z + 1, 'runway' if on_runway and L.RUNWAY[0] <= x <= L.RUNWAY[1] else top)
            # little voxel trees on the grass
            if top in ('grass', 'grass2') and L._hash(i, j, 91) > 0.72:
                s = 0.6 + L._hash(i, j, 92) * 0.5
                B.box(x, h + 0.5 * s, z, 0.3 * s, 1.0 * s, 0.3 * s, 'trunk')
                B.box(x, h + 1.3 * s, z, 1.2 * s, 0.9 * s, 1.2 * s, 'tree' if L._hash(i, j, 93) > 0.5 else 'tree2')
                B.box(x, h + 2.0 * s, z, 0.7 * s, 0.6 * s, 0.7 * s, 'tree2')
    # runway markings
    B = BP(8, 20)
    rx = (L.RUNWAY[0] + L.RUNWAY[1]) / 2
    for zz in np.arange(L.RUNWAY[2] + 6, L.RUNWAY[3] - 2, 4.0):
        B.box(rx, L.RUNWAY_Y + 0.01, zz, 0.3, 0.02, 2.0, 'line')
    for xx in (L.RUNWAY[0] + 0.4, L.RUNWAY[1] - 0.4):
        B.box(xx, L.RUNWAY_Y + 0.01, (L.RUNWAY[2] + L.RUNWAY[3]) / 2, 0.2, 0.02, L.RUNWAY[3] - L.RUNWAY[2] - 2, 'yellow')
    # the hangar (open to the north, over the spawn)
    hx, hz = L.HANGAR
    B = BP(hx, hz)
    y0 = L.RUNWAY_Y
    B.box2(hx - 4.2, y0, hz - 3.2, hx - 3.8, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx + 3.8, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz + 3.0, 'hangar', collide=True)
    B.box2(hx - 4.2, y0, hz - 3.2, hx + 4.2, y0 + 4.2, hz - 2.8, 'hangar', collide=True)
    for k in range(9):
        a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
        p = [(hx + math.cos(a) * 4.3, y0 + 4.2 + math.sin(a) * 1.8) for a in (a0, a1)]
        B.faces(B.a('roof'), [(p[0][0], p[0][1], hz - 3.3), (p[1][0], p[1][1], hz - 3.3), (p[1][0], p[1][1], hz + 3.1), (p[0][0], p[0][1], hz + 3.1)],
                [[0, 1, 2, 3], [3, 2, 1, 0]])
    B.box(hx, y0 + 4.6, hz + 3.05, 5.0, 0.8, 0.1, 'yellow')
    # control tower
    tx, tz = hx + 6.5, hz - 1.5
    B.box2(tx - 0.9, y0, tz - 0.9, tx + 0.9, y0 + 6, tz + 0.9, 'hangar', collide=True)
    B.box2(tx - 1.3, y0 + 6, tz - 1.3, tx + 1.3, y0 + 7.4, tz + 1.3, 'glass')
    B.box2(tx - 1.4, y0 + 7.4, tz - 1.4, tx + 1.4, y0 + 7.7, tz + 1.4, 'roof')
    for (cx, cz), b in BS.items():
        b.emit(f'isl_{cx}_{cz}')
    finish('islands')


def cloud_blob(B, x, y, z, r, seed, flat=0.55):
    rng = np.random.default_rng(seed)
    n = int(5 + r * 1.6)
    for k in range(n):
        a = rng.random() * 2 * math.pi
        d = rng.random() ** 0.7 * r
        s = (0.8 + rng.random() * 0.8) * (1.1 + r * 0.22) * (1 - 0.35 * d / r)
        cx, cz = x + math.cos(a) * d, z + math.sin(a) * d
        cy = y + (rng.random() - 0.3) * r * flat * 0.6
        B.box(cx, cy, cz, s, s * 0.8, s, 'cloud')
        B.box(cx, cy - s * 0.42, cz, s * 0.92, s * 0.12, s * 0.92, 'cloudsh')


def build_clouds():
    print('clouds')
    M = scene()
    M.add('cloud', '#FFFFFF', rough=1.0, emit='#FFFFFF', strength=0.25)
    M.add('cloudsh', '#C9D6E6', rough=1.0)
    for c in L.CLOUDS:
        B = Builder(M)
        cloud_blob(B, c['x'], c['y'], c['z'], c['r'], c['seed'])
        B.emit(f'cloud{c["seed"]}')
    # the wall: puffy columns along the estate edge (some gaps)
    BS = {}
    for k, (x, z, nx, nz) in enumerate(L.WALL):
        if k % 4:
            continue
        key = (math.floor((x + nx * 0.5) / 16), math.floor((z + nz * 0.5) / 16))
        B = BS.setdefault(key, Builder(M))
        y = 3.0 + h1(k, 51) * 4
        while y < L.CEIL - 2:
            s = 2.8 + h1(int(k * 13 + y), 52) * 1.2
            jx = (h1(int(k * 7 + y), 53) - 0.5) * 0.8
            cx_, cz_ = x + nx * (s / 2 - 1.2) + jx * abs(nz), z + nz * (s / 2 - 1.2) + jx * abs(nx)
            if all(L.owned(cx_ + dx * (s / 2 + 0.05), cz_ + dz * (s / 2 + 0.05)) for dx in (-1, 1) for dz in (-1, 1)):
                B.box(cx_, y, cz_, s, s * 0.85, s, 'cloud')
            y += 11.0 + h1(int(k * 3 + y), 54) * 8
    for (cx, cz), b in BS.items():
        b.emit(f'wall_{cx}_{cz}')
    finish('clouds')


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


PARTS = {'sea': build_sea, 'islands': build_islands, 'clouds': build_clouds, 'jets': build_jets, 'fx': build_fx,
         'planeicons': render_plane_icons, 'icons': draw_icons}

if __name__ == '__main__':
    L.write_ts()
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        PARTS[n]()
    print('done', REPORT)
