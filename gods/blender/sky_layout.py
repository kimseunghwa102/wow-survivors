"""WOW SKY ACES — estate -29,130 (23 parcels). An ALPINE LAKE in miniature: snowy mountain ranges rise from every edge of
the estate, a turquoise lake fills the valleys, an airstrip runs through the meadow of the west valley. Painted walls of
far peaks and sky stand on every edge up to the height limit, so nothing outside the estate shows.
Shared by Blender and the scene (writes src/layout.ts).
Local coords: x east, z north, metres from the SW corner of parcel -29,130 (parcels south of 130 have z < 0).

  dy\\dx  0  1  2  3  4
   4     ■  ■  ■  ■  ·
   3     ■  ■  ■  ■  ·
   2     ■  ·  ·  ·  ·      the notch belongs to the neighbours: a mountain range on both sides of it
   1     ■  ·  ■  ■  ·
   0     H  ■  ■  ■  ■      H pilot HQ + the airstrip up the west valley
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
WALL_TOP = 91.2
CEIL = 82.0                                  # planes stay below this
X0, X1, Z0, Z1 = 0, 80, -32, 80
VOX = 1.0
WATER_Y = 2.0
PEAK = 88.0
BLOCK = 110                                  # grid code: the very edge of the estate, never flyable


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


def ridged(x, z, s=0, o=5):
    t, amp, f, n = 0.0, 0.5, 1.0, 0.0
    for k in range(o):
        v = 1 - abs(2 * vnoise(x * f, z * f, s + k * 31) - 1)
        t += amp * v * v
        n += amp
        amp *= 0.5
        f *= 2.1
    return t / n


# ───────────────────────── the edges ─────────────────────────
EDGES = []   # x0 z0 x1 z1 (segment on the boundary), nx nz (inward normal)
for (cx, cz) in CELLS:
    for (dx, dz) in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        if (cx + dx, cz + dz) in CSET:
            continue
        if dz:
            zz = cz * 16 + (0 if dz < 0 else 16)
            seg = (cx * 16, zz, cx * 16 + 16, zz)
        else:
            xx = cx * 16 + (0 if dx < 0 else 16)
            seg = (xx, cz * 16, xx, cz * 16 + 16)
        EDGES.append({'x0': seg[0], 'z0': seg[1], 'x1': seg[2], 'z1': seg[3], 'nx': -dx, 'nz': -dz})


def seg_dist(x, z, e):
    if e['x0'] == e['x1']:
        zc = min(max(z, e['z0']), e['z1'])
        return math.hypot(x - e['x0'], z - zc)
    xc = min(max(x, e['x0']), e['x1'])
    return math.hypot(x - xc, z - e['z0'])


def edge_dist(x, z):
    return min(seg_dist(x, z, e) for e in EDGES)


# the pilot HQ (human scale) and the airstrip up the west valley
HANGAR = (8.0, 7.0)
RUNWAY = (7.0, 10.0, 13.0, 44.0)      # x0, x1, z0, z1
RUNWAY_Y = 2.6
SPAWN = (11.0, 16.0)
MEADOW = (2.0, 14.0, 1.0, 46.0)


def x_hq(x, z):
    """inside the human-scale HQ yard (hangar, tower, apron)"""
    return 3.0 <= x <= 15.6 and 2.0 <= z <= 12.8

# mountains standing in the lake: x, z, radius, height
PEAKS = [
    (46.0, -8.0, 10.0, 34.0),     # the rocky horn in the south lake
    (35.0, 66.0, 8.0, 18.0),      # a forested island in the north lake
    (60.0, 20.0, 4.0, 9.0),
    (70.0, 6.0, 2.6, 5.0),
    (24.0, -6.0, 3.5, 6.0),
    (54.0, 60.0, 3.0, 5.0),
]


def mountain(x, z):
    """the terrain height (m) at any point: ranges on the edges, peaks in the lake, the meadow, the lake floor"""
    d = edge_dist(x, z)
    hq = x < 17 and z < 17
    reach = (3.5 if hq else 6.0 + 6.0 * fbm(x * 0.05 + 5.0, z * 0.05 - 3.0, 3))
    if x < 16 and 16 <= z < 50:        # the narrow west valley: keep its floor open
        reach = min(reach, 5.5)
    amp = (9.0 if hq else 11.0) + 12.0 * ridged(x * 0.045, z * 0.045, 9, 3)
    h = 0.0
    if d < reach:
        t = 1 - d / reach
        h = amp * t ** 1.5 - 3.0 * (1 - t) + WATER_Y * 0.5
        h += (ridged(x * 0.12, z * 0.12, 12, 3) - 0.5) * 4 * t * t
    for (px, pz, r, ph) in PEAKS:
        dd = math.hypot(x - px, z - pz) / r
        dd += (fbm(x * 0.2, z * 0.2, 21) - 0.5) * 0.35
        if dd < 1:
            hh = ph * (1 - dd) ** 1.8 + (ridged(x * 0.2, z * 0.2, 23, 3) - 0.5) * 2.5 * (1 - dd) ** 2
            h = max(h, hh + WATER_Y * (1 - dd) ** 0.3)
    m0, m1, m2, m3 = MEADOW
    if m0 <= x <= m1 and m2 <= z <= m3:
        e = min(x - m0, m1 - x, z - m2, m3 - z)
        base = RUNWAY_Y + (0 if RUNWAY[0] - 1 <= x <= RUNWAY[1] + 1 else 0.6 * fbm(x * 0.4, z * 0.4, 31))
        h = max(h, base if e > 1.2 else WATER_Y - 0.6 + (base - WATER_Y + 0.6) * e / 1.2)
    # the lake floor: shallow along the shores, 0 in the deep
    h = max(h, 0.0)
    if h < WATER_Y:
        h = min(h + max(0.0, 1.6 - d * 0.15), WATER_Y - 0.2) if d > 0.5 else h
    return min(h, PEAK)


# heights on the grid CORNERS (the smooth terrain mesh)
GNX, GNZ = int((X1 - X0) / VOX), int((Z1 - Z0) / VOX)
GX0, GZ0 = X0, Z0
CORNER = [[mountain(GX0 + i, GZ0 + j) for i in range(GNX + 1)] for j in range(GNZ + 1)]
# per 1 m cell: the highest corner (what a plane can hit); the outermost metre of the estate is BLOCK
GRID = []
for j in range(GNZ):
    row = []
    for i in range(GNX):
        x, z = GX0 + i + 0.5, GZ0 + j + 0.5
        if not owned(x, z):
            row.append(0)
            continue
        h = max(CORNER[j][i], CORNER[j][i + 1], CORNER[j + 1][i], CORNER[j + 1][i + 1])
        row.append(BLOCK if edge_dist(x, z) < 1.2 else min(BLOCK - 1, int(math.ceil(h))))
    GRID.append(row)


def cell_of(x, z):
    i, j = int(math.floor(x - GX0)), int(math.floor(z - GZ0))
    if 0 <= i < GNX and 0 <= j < GNZ:
        return i, j
    return None


def gh(x, z):
    c = cell_of(x, z)
    return GRID[c[1]][c[0]] if c else 0


def free(x, z, m=0.0):
    pts = [(x, z)] + ([(x + math.cos(a) * m, z + math.sin(a) * m) for a in [k * math.pi / 4 for k in range(8)]] if m > 0 else [])
    return all(owned(px, pz) and gh(px, pz) < BLOCK for px, pz in pts)


# enemies spawn over open water, away from the hangar
SPAWNS = []
for (cx, cz) in CELLS:
    for (ox, oz) in ((4, 4), (12, 12), (4, 12), (12, 4)):
        x, z = cx * 16 + ox, cz * 16 + oz
        if math.hypot(x - HANGAR[0], z - HANGAR[1]) < 28:
            continue
        if not free(x, z, 5) or gh(x, z) > 24:
            continue
        SPAWNS.append((x, z))

# a flight graph so the AI can find its way around the notch
NAV = []
for (cx, cz) in CELLS:
    for (ox, oz) in ((4, 4), (12, 4), (4, 12), (12, 12), (8, 8)):
        x, z = cx * 16 + ox, cz * 16 + oz
        if free(x, z, 2.0) and gh(x, z) < 40:
            NAV.append((x, z))


def clear_line(a, b, m=1.2):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5))
    pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
    return all(free(x, z, m) and gh(x, z) < 55 for x, z in pts)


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
        'nav': NAV,
        'navE': NAV_E,
    }
    src = '// generated by gods/blender/sky_layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)


if __name__ == '__main__':
    write_ts()
    lake = sum(1 for r in GRID for v in r if 0 < v <= WATER_Y + 0.5)
    print('cells', len(CELLS), 'edges', len(EDGES), 'spawns', len(SPAWNS), 'nav', len(NAV), 'navParts', [len(c) for c in _components()],
          'max', max(v for r in GRID for v in r if v < BLOCK), 'lowcells', lake)
