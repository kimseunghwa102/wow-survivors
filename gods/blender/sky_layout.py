"""WOW SKY ACES — estate -29,130 (23 parcels). A MINIATURE archipelago: 1 m voxels, tiny towns, sea stacks, a volcano, a
great terraced mountain, all closed in by walls so nothing of the neighbours shows:
  * edges that face the open world (west, north, the far south/east) get a painted HORIZON wall (sea → haze → sky)
  * edges that face the neighbours' notch/corners become giant ROCK CLIFFS (a canyon of stone, with waterfalls)
Shared by Blender and the scene (writes src/layout.ts).
Local coords: x east, z north, metres from the SW corner of parcel -29,130 (parcels south of 130 have z < 0).

  dy\\dx  0  1  2  3  4
   4     ■  ■  ■  ■  ·
   3     ■  ■  ■  ■  ·
   2     ■  ·  ·  ·  ·      the notch: cliffs on both sides, you fly around it through the west column
   1     ■  ·  ■  ■  ·
   0     H  ■  ■  ■  ■      H pilot HQ (human scale) + the mini runway
  -1     ·  ■  ■  ■  ·
  -2     ·  ·  ■  ■  ■
"""
import json, math, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BASE = (-29, 130)
PARCELS = ['-29,130', '-29,131', '-29,132', '-29,133', '-29,134', '-28,129', '-28,130', '-28,133', '-28,134',
           '-27,128', '-27,129', '-27,130', '-27,131', '-27,133', '-27,134', '-26,128', '-26,129', '-26,130', '-26,131',
           '-26,133', '-26,134', '-25,128', '-25,130']
CELLS = sorted({(int(p.split(',')[0]) - BASE[0], int(p.split(',')[1]) - BASE[1]) for p in PARCELS})
CSET = set(CELLS)
MAX_H = 20 * math.log2(len(PARCELS) + 1)  # 91.7 m
WALL_TOP = 91.2                              # cliffs + horizon walls
CEIL = 84.0                                  # planes stay below this
X0, X1, Z0, Z1 = 0, 80, -32, 80
VOX = 1.0
WATER_Y = 0.2
BLOCK = 75                                   # grid code: cliff rock, never flyable
BBOX = (0, 4, -2, 4)


def owned(x, z):
    return (math.floor(x / 16), math.floor(z / 16)) in CSET


def _hash(i, j, s=0):
    h = (i * 374761393 + j * 668265263 + s * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, z, s=0):
    i, j = math.floor(x), math.floor(z)
    fx, fz = x - i, z - j
    u, v = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b, c, d = _hash(i, j, s), _hash(i + 1, j, s), _hash(i, j + 1, s), _hash(i + 1, j + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, z, s=0, o=4):
    t, amp, f, n = 0.0, 0.5, 1.0, 0.0
    for k in range(o):
        t += amp * vnoise(x * f, z * f, s + k * 17)
        n += amp
        amp *= 0.5
        f *= 2.0
    return t / n


# ───────────────────────── the edges ─────────────────────────
EDGES = []   # dict: x0 z0 x1 z1 (segment on the boundary), nx nz (inward normal), kind 'cliff' | 'sky'
for (cx, cz) in CELLS:
    for (dx, dz) in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        n = (cx + dx, cz + dz)
        if n in CSET:
            continue
        inbox = BBOX[0] <= n[0] <= BBOX[1] and BBOX[2] <= n[1] <= BBOX[3]
        if dz:
            zz = cz * 16 + (0 if dz < 0 else 16)
            seg = (cx * 16, zz, cx * 16 + 16, zz)
        else:
            xx = cx * 16 + (0 if dx < 0 else 16)
            seg = (xx, cz * 16, xx, cz * 16 + 16)
        EDGES.append({'x0': seg[0], 'z0': seg[1], 'x1': seg[2], 'z1': seg[3], 'nx': -dx, 'nz': -dz, 'kind': 'cliff' if inbox else 'sky'})


def seg_dist(x, z, e):
    if e['x0'] == e['x1']:
        zc = min(max(z, e['z0']), e['z1'])
        return math.hypot(x - e['x0'], z - zc)
    xc = min(max(x, e['x0']), e['x1'])
    return math.hypot(x - xc, z - e['z0'])


def dist_kind(x, z, kind):
    return min((seg_dist(x, z, e) for e in EDGES if e['kind'] == kind), default=99.0)


# the pilot HQ (human scale, west column) and the mini runway
HANGAR = (8.0, 7.0)
RUNWAY = (7.0, 10.0, 13.0, 45.0)      # x0, x1, z0, z1
RUNWAY_Y = 1.0
SPAWN = (11.0, 16.0)


def cliff_thick(x, z):
    if x < 16 and z < 16:                 # keep the HQ clear
        return 1.3
    return 1.3 + 3.6 * min(1.0, fbm(x * 0.11 + 3.1, z * 0.11 - 7.7, 5) ** 1.5 * 1.5)


def cliff_h(x, z):
    """height of the canyon rock at (x, z): mesas ~14..40 m with a stepped, jagged top"""
    v = fbm(x * 0.06 + 11.3, z * 0.06 - 4.1, 8)
    j = fbm(x * 0.35, z * 0.35, 19)
    return float(int((12 + 24 * v + 8 * j) / 2) * 2)


# islands: name, x, z, radius, peak, roughness, power
ISLES = [
    ('volcano', 48.0, -10.0, 12.5, 27.0, 1.0, 1.25),
    ('village', 24.0, 2.5, 7.5, 4.0, 0.7, 0.9),
    ('south', 26.0, -9.0, 4.0, 3.0, 0.6, 1.0),
    ('light', 72.5, 8.0, 3.2, 3.0, 0.4, 1.0),
    ('mountain', 40.0, 67.0, 13.5, 42.0, 0.8, 1.1),
    ('harbour', 17.0, 58.0, 6.5, 5.0, 0.8, 1.0),
    ('west', 6.0, 70.0, 4.0, 6.0, 0.7, 1.0),
    ('rocks', 58.0, 25.0, 3.6, 9.0, 1.0, 1.0),
    ('islet', 56.0, 9.0, 2.8, 2.0, 0.6, 1.0),
    ('north', 60.0, 75.0, 2.5, 2.0, 0.5, 1.0),
]
ATOLL = (40.0, 20.0, 6.5)
TOWNS = [  # houses go around these (x, z, r, n)
    (24.0, 2.5, 6.0, 16),
    (17.0, 58.0, 5.5, 12),
    (40.0, 59.0, 7.0, 10),
    (48.0, -1.5, 4.0, 5),
    (5.5, 70.0, 3.0, 4),
]

# sea stacks (Zhangjiajie in miniature): x, z, r, h
STACKS = []
_t = 0
while len(STACKS) < 20 and _t < 20000:
    _t += 1
    x = 16 + _hash(_t, 1, 77) * 64
    z = -32 + _hash(_t, 2, 77) * 112
    r = 1.0 + _hash(_t, 5, 77) * 1.4
    h = 12 + int(_hash(_t, 6, 77) * 36)
    if not owned(x, z) or dist_kind(x, z, 'cliff') < r + 6.0 or dist_kind(x, z, 'sky') < r + 3:
        continue
    if any(math.hypot(x - i[1], z - i[2]) < i[3] + r + 3.5 for i in ISLES) or math.hypot(x - ATOLL[0], z - ATOLL[1]) < ATOLL[2] + r + 3:
        continue
    if any(math.hypot(x - s[0], z - s[1]) < r + s[2] + 4.5 for s in STACKS):
        continue
    STACKS.append((round(x, 2), round(z, 2), round(r, 2), h))


def land(x, z):
    """(height in m, kind) of the miniature land at (x, z); 0 = water"""
    h, kind = 0, ''
    if 3 <= x <= 13.5 and 1 <= z <= 47:
        h, kind = RUNWAY_Y, 'hq'
        if z > 14 and (x < 4.5 or x > 12) and fbm(x * 0.3, z * 0.3, 9) > 0.55:
            h = 2
    for (nm, cx, cz, r, pk, rough, pw) in ISLES:
        d = math.hypot(x - cx, z - cz) / r
        d += (fbm(x * 0.17, z * 0.17, 7 + len(nm)) - 0.5) * 0.7 * rough
        if d >= 1:
            continue
        t = 1 - d
        hh = pk * (t ** pw) + 0.7
        if nm == 'volcano' and d < 0.2:
            hh -= (0.2 - d) * 40
        if nm == 'mountain' and hh > 6:
            hh = 6 + math.floor((hh - 6) / 3) * 3
        if round(hh) > h:
            h, kind = round(hh), nm
    ax, az, ar = ATOLL
    d = math.hypot(x - ax, z - az)
    ring = abs(d - ar) + (fbm(x * 0.3, z * 0.3, 31) - 0.5) * 2.2
    if ring < 1.3 and h == 0:
        h, kind = (2 if ring < 0.5 and _hash(int(x), int(z), 32) > 0.4 else 1), 'atoll'
    for (sx, sz, sr, sh) in STACKS:
        dd = math.hypot(x - sx, z - sz) + (fbm(x * 0.6, z * 0.6, 41) - 0.5) * 0.9
        if dd < sr:
            h, kind = max(h, sh), 'stack'
        elif dd < sr + 1.1 and h < 1:
            h, kind = 1, 'stackfoot'
    if h > 0 and kind not in ('hq', 'stack') and dist_kind(x, z, 'sky') < 3.0:
        return 0, ''
    return int(h), kind


GNX, GNZ = int((X1 - X0) / VOX), int((Z1 - Z0) / VOX)
GX0, GZ0 = X0, Z0
GRID, KIND = [], []
for j in range(GNZ):
    row, krow = [], []
    for i in range(GNX):
        x, z = GX0 + i + 0.5, GZ0 + j + 0.5
        if not owned(x, z):
            row.append(0)
            krow.append('')
            continue
        if dist_kind(x, z, 'cliff') < cliff_thick(x, z):
            row.append(BLOCK)
            krow.append('cliff')
            continue
        h, k = land(x, z)
        row.append(min(h, 70))
        krow.append(k)
    GRID.append(row)
    KIND.append(krow)


def cell_of(x, z):
    i, j = int(math.floor(x - GX0)), int(math.floor(z - GZ0))
    if 0 <= i < GNX and 0 <= j < GNZ:
        return i, j
    return None


def gh(x, z):
    c = cell_of(x, z)
    return GRID[c[1]][c[0]] if c else 0


def free(x, z, m=0.0):
    """open sky or sea (not cliff), m metres to spare"""
    pts = [(x, z)] + ([(x + math.cos(a) * m, z + math.sin(a) * m) for a in [k * math.pi / 4 for k in range(8)]] if m > 0 else [])
    return all(owned(px, pz) and gh(px, pz) < BLOCK for px, pz in pts)


# ───────────────────────── things the scene animates ─────────────────────────
def cliff_face(e, u):
    """walk in from the boundary at fraction u of edge e until the rock ends → (x, z) of the face"""
    bx = e['x0'] + (e['x1'] - e['x0']) * u
    bz = e['z0'] + (e['z1'] - e['z0']) * u
    for k in range(1, 30):
        x, z = bx + e['nx'] * (k - 0.5), bz + e['nz'] * (k - 0.5)
        if not owned(x, z):
            return None
        if gh(x, z) < BLOCK:
            return (round(x - e['nx'] * 0.45, 2), round(z - e['nz'] * 0.45, 2))
    return None


WATERFALLS = []    # x z (on the face) nx nz (facing) top width
for k, e in enumerate(EDGES):
    if e['kind'] != 'cliff':
        continue
    for u in (0.3, 0.7):
        f = cliff_face(e, u)
        if not f or any(gh(f[0] + e['nx'] * d, f[1] + e['nz'] * d) != 0 for d in (1.0, 2.5, 4.0)):
            continue
        if not free(f[0] + e['nx'] * 4, f[1] + e['nz'] * 4, 2):
            continue
        if any(math.hypot(f[0] - w['x'], f[1] - w['z']) < 22 for w in WATERFALLS):
            continue
        top = min(cliff_h(f[0] - e['nx'] * 1.0, f[1] - e['nz'] * 1.0), cliff_h(f[0] - e['nx'] * 1.0 + e['nz'] * 1.5, f[1] - e['nz'] * 1.0 + e['nx'] * 1.5),
                  cliff_h(f[0] - e['nx'] * 1.0 - e['nz'] * 1.5, f[1] - e['nz'] * 1.0 - e['nx'] * 1.5)) - 1.0
        WATERFALLS.append({'x': f[0], 'z': f[1], 'nx': e['nx'], 'nz': e['nz'], 'top': top, 'w': round(1.8 + _hash(k, 3, 61) * 1.4, 2)})

WINDMILLS = []
for (x, z) in ((47.0, 63.0), (34.0, 60.0), (44.5, 74.0), (21.5, 4.0), (12.0, 36.0)):
    WINDMILLS.append({'x': x, 'z': z, 'y': gh(x, z)})

LIGHTHOUSE = (72.5, 8.0, gh(72.5, 8.0))
CRATER = (48.0, -10.0)


def path_ok(a, b, y, m=2.5, water=False):
    for k in range(21):
        x = a[0] + (b[0] - a[0]) * k / 20
        z = a[1] + (b[1] - a[1]) * k / 20
        if not free(x, z, m):
            return False
        if water and any(gh(x + dx, z + dz) > 0 for dx in (-1.2, 0, 1.2) for dz in (-1.2, 0, 1.2)):
            return False
        if not water and gh(x, z) > y - 4:
            return False
    return True


BOATS = []
_t = 0
while len(BOATS) < 7 and _t < 8000:
    _t += 1
    a = (16 + _hash(_t, 1, 88) * 64, -32 + _hash(_t, 2, 88) * 112)
    ang = _hash(_t, 3, 88) * 2 * math.pi
    ln = 7 + _hash(_t, 4, 88) * 8
    b = (a[0] + math.cos(ang) * ln, a[1] + math.sin(ang) * ln)
    if not path_ok(a, b, 0, 1.5, water=True):
        continue
    if any(math.hypot(a[0] - o['a'][0], a[1] - o['a'][1]) < 14 for o in BOATS):
        continue
    BOATS.append({'a': (round(a[0], 2), round(a[1], 2)), 'b': (round(b[0], 2), round(b[1], 2))})

BALLOONS = []
_t = 0
while len(BALLOONS) < 5 and _t < 8000:
    _t += 1
    a = (_hash(_t, 1, 99) * 80, -32 + _hash(_t, 2, 99) * 112)
    y = round(22 + _hash(_t, 5, 99) * 44)
    ang = _hash(_t, 3, 99) * 2 * math.pi
    ln = 6 + _hash(_t, 4, 99) * 6
    b = (a[0] + math.cos(ang) * ln, a[1] + math.sin(ang) * ln)
    if not path_ok(a, b, y, 3.5):
        continue
    if any(math.hypot(a[0] - o['a'][0], a[1] - o['a'][1]) < 20 for o in BALLOONS):
        continue
    BALLOONS.append({'a': (round(a[0], 2), round(a[1], 2)), 'b': (round(b[0], 2), round(b[1], 2)), 'y': y})

# clouds: little puffy voxel clouds in open sky
CLOUDS = []
tries = 0
while len(CLOUDS) < 34 and tries < 6000:
    tries += 1
    x, z = X0 + _hash(tries, 1, 41) * (X1 - X0), Z0 + _hash(tries, 2, 41) * (Z1 - Z0)
    y = 18 + _hash(tries, 3, 41) * 58
    r = 1.2 + _hash(tries, 4, 41) * 2.4
    if not free(x, z, r + 3):
        continue
    if gh(x, z) > y - 6:
        continue
    if x < 16 and z < 50 and y < 26:
        continue
    if any(math.hypot(x - c['x'], z - c['z']) < c['r'] + r + 4 and abs(y - c['y']) < 8 for c in CLOUDS):
        continue
    CLOUDS.append({'x': round(x, 2), 'y': round(y, 2), 'z': round(z, 2), 'r': round(r, 2), 'seed': tries})

# enemies spawn high over open water, away from the hangar
SPAWNS = []
for (cx, cz) in CELLS:
    for (ox, oz) in ((4, 4), (12, 12), (4, 12), (12, 4)):
        x, z = cx * 16 + ox, cz * 16 + oz
        if math.hypot(x - HANGAR[0], z - HANGAR[1]) < 28:
            continue
        if not free(x, z, 5) or gh(x, z) > 20:
            continue
        SPAWNS.append((x, z))


# a flight graph so the AI can find its way around the notch (nodes on a lattice, edges = clear lines of flight)
NAV = []
for (cx, cz) in CELLS:
    for (ox, oz) in ((4, 4), (12, 4), (4, 12), (12, 12), (8, 8)):
        x, z = cx * 16 + ox, cz * 16 + oz
        if free(x, z, 2.0) and gh(x, z) < 30:
            NAV.append((x, z))


def clear_line(a, b, m=1.2):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5))
    return all(free(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, m) for k in range(n + 1))


NAV_E = [[j for j, b in enumerate(NAV) if j != i and math.hypot(b[0] - a[0], b[1] - a[1]) < 20 and clear_line(a, b)] for i, a in enumerate(NAV)]


def _components():
    seen, comps = set(), []
    for i in range(len(NAV)):
        if i in seen:
            continue
        st, comp = [i], []
        seen.add(i)
        while st:
            k = st.pop()
            comp.append(k)
            for j in NAV_E[k]:
                if j not in seen:
                    seen.add(j)
                    st.append(j)
        comps.append(comp)
    return comps


def write_ts():
    lay = {
        'cells': CELLS,
        'ceil': CEIL,
        'water': WATER_Y,
        'vox': VOX,
        'block': BLOCK,
        'grid': {'x0': GX0, 'z0': GZ0, 'nx': GNX, 'nz': GNZ, 'h': ''.join(chr(48 + int(v)) for row in GRID for v in row)},
        'hangar': HANGAR,
        'runway': RUNWAY,
        'runwayY': RUNWAY_Y,
        'spawn': SPAWN,
        'spawns': SPAWNS,
        'waterfalls': WATERFALLS,
        'windmills': WINDMILLS,
        'boats': BOATS,
        'balloons': BALLOONS,
        'crater': CRATER,
        'craterY': gh(*CRATER),
        'light': LIGHTHOUSE,
        'nav': NAV,
        'navE': NAV_E,
    }
    src = '// generated by gods/blender/sky_layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)


if __name__ == '__main__':
    write_ts()
    land_n = sum(1 for r in GRID for v in r if 0 < v < BLOCK)
    cliff_n = sum(1 for r in GRID for v in r if v == BLOCK)
    print('cells', len(CELLS), 'edges', len(EDGES), 'sky', sum(e['kind'] == 'sky' for e in EDGES), 'land', land_n, 'cliff', cliff_n,
          'stacks', len(STACKS), 'falls', len(WATERFALLS), 'boats', len(BOATS), 'balloons', len(BALLOONS), 'clouds', len(CLOUDS),
          'spawns', len(SPAWNS), 'nav', len(NAV), 'navParts', [len(c) for c in _components()], 'max', max(v for r in GRID for v in r if v < BLOCK))
