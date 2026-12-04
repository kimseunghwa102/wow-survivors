"""WOW SKY ACES — estate -29,130 (23 parcels). A miniature pixel-art archipelago: water, voxel islands, voxel clouds,
a runway island with the hangar. Shared by Blender and the scene (writes src/layout.ts).
Local coords: x east, z north, metres from the SW corner of parcel -29,130 (parcels south of 130 have z < 0).

  dy\\dx  0  1  2  3  4
   4     ■  ■  ■  ■  ·
   3     ■  ■  ■  ■  ·
   2     ■  ·  ·  ·  ·      the notch (cells 1..3 of rows 1..2) belongs to the neighbours: the planes fly around it
   1     ■  ·  ■  ■  ·
   0     H  ■  ■  ■  ■      H hangar + runway (the west column)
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
CEIL = 84.0                                  # planes stay below this
X0, X1, Z0, Z1 = 0, 80, -32, 80
VOX = 2.0                                    # island voxel size (plan)
WATER_Y = 0.2


def owned(x, z):
    return (math.floor(x / 16), math.floor(z / 16)) in CSET


def edge_dist(x, z, lim=12.0):
    """distance (m, capped) from (x,z) to the nearest point outside the estate"""
    if not owned(x, z):
        return 0.0
    best = lim
    for k in range(48):
        a = 2 * math.pi * k / 48
        for r in (1, 2, 3, 4, 6, 8, 10, 12):
            if r >= best:
                break
            if not owned(x + math.cos(a) * r, z + math.sin(a) * r):
                best = r
                break
    return best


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


# hangar + runway on the west column
HANGAR = (8.0, 7.0)
RUNWAY = (4.0, 12.0, 3.0, 46.0)      # x0, x1, z0, z1
RUNWAY_Y = 1.0
SPAWN = (11.0, 16.0)
# islands: (x, z, radius, peak height, roughness)
ISLES = [
    (48.0, -14.0, 13.0, 22.0, 1.0),   # the volcano
    (70.0, -24.0, 5.0, 5.0, 0.6),
    (26.0, -7.0, 6.0, 6.0, 0.7),
    (41.0, 11.0, 4.5, 3.0, 0.5),
    (58.0, 24.0, 5.5, 8.0, 0.8),
    (20.0, 64.0, 9.0, 11.0, 0.9),
    (50.0, 66.0, 10.0, 16.0, 1.0),
    (8.0, 66.0, 5.0, 4.0, 0.6),
    (72.0, 6.0, 4.5, 4.0, 0.6),
]


def island_h(x, z):
    """voxel island height (m above the water) at the centre of a voxel; 0 = water"""
    h = 0.0
    if RUNWAY[0] - 2 <= x <= RUNWAY[1] + 2 and RUNWAY[2] - 3 <= z <= RUNWAY[3] + 2:
        h = RUNWAY_Y
    for (cx, cz, r, pk, rough) in ISLES:
        d = math.hypot(x - cx, z - cz) / r
        d += (fbm(x * 0.15, z * 0.15, 7) - 0.5) * 0.6 * rough
        if d < 1:
            t = 1 - d
            hh = pk * (t ** 1.6) + 0.8
            if pk > 15 and d < 0.18:          # the crater
                hh -= (0.18 - d) * 30
            h = max(h, hh)
    if h <= 0 or edge_dist(x, z, 3) < 2.5:
        return 0.0
    return int(round(h))


GRID = []
GX0, GZ0 = X0, Z0
GNX, GNZ = int((X1 - X0) / VOX), int((Z1 - Z0) / VOX)
for j in range(GNZ):
    row = []
    for i in range(GNX):
        x, z = GX0 + (i + 0.5) * VOX, GZ0 + (j + 0.5) * VOX
        row.append(island_h(x, z) if owned(x, z) else 0)
    GRID.append(row)

# clouds: puffy voxel clusters in the sky + a wall of cloud along the outer edge that hides the neighbours
CLOUDS = []
k = 0
tries = 0
while len(CLOUDS) < 18 and tries < 4000:
    tries += 1
    x, z = X0 + _hash(tries, 1, 41) * (X1 - X0), Z0 + _hash(tries, 2, 41) * (Z1 - Z0)
    y = 30 + _hash(tries, 3, 41) * 46
    r = 2.0 + _hash(tries, 4, 41) * 2.2
    if edge_dist(x, z, 10) < r + 3:
        continue
    if RUNWAY[0] - 6 < x < RUNWAY[1] + 6 and z < RUNWAY[3] + 6 and y < 30:
        continue
    if any(math.hypot(x - c['x'], z - c['z']) < c['r'] + r + 5 and abs(y - c['y']) < 10 for c in CLOUDS):
        continue
    CLOUDS.append({'x': round(x, 2), 'y': round(y, 2), 'z': round(z, 2), 'r': round(r, 2), 'seed': tries})

WALL = []    # (x, z, nx, nz): points 1.6 m inside the estate edge, facing in
step = 3.0
for (cx, cz) in CELLS:
    for side, (dx, dz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        if (cx + dx, cz + dz) in CSET:
            continue
        for t in range(int(16 / step)):
            u = (t + 0.5) * step
            if dz:
                x, z = cx * 16 + u, cz * 16 + (0 if dz < 0 else 16)
            else:
                x, z = cx * 16 + (0 if dx < 0 else 16), cz * 16 + u
            x -= dx * 1.6
            z -= dz * 1.6
            WALL.append((round(x, 2), round(z, 2), -dx, -dz))

# enemies spawn high over open water, away from the hangar
SPAWNS = []
for (cx, cz) in CELLS:
    x, z = cx * 16 + 8, cz * 16 + 8
    if math.hypot(x - HANGAR[0], z - HANGAR[1]) < 30:
        continue
    if edge_dist(x, z, 8) < 6:
        continue
    SPAWNS.append((x, z))


def write_ts():
    lay = {
        'cells': CELLS,
        'ceil': CEIL,
        'water': WATER_Y,
        'vox': VOX,
        'grid': {'x0': GX0, 'z0': GZ0, 'nx': GNX, 'nz': GNZ, 'h': ''.join(chr(48 + int(min(40, v))) for row in GRID for v in row)},
        'hangar': HANGAR,
        'runway': RUNWAY,
        'runwayY': RUNWAY_Y,
        'spawn': SPAWN,
        'spawns': SPAWNS,
        'clouds': [{'x': c['x'], 'y': c['y'], 'z': c['z'], 'r': c['r']} for c in CLOUDS],
    }
    src = '// generated by gods/blender/sky_layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)


if __name__ == '__main__':
    write_ts()
    print('cells', len(CELLS), 'clouds', len(CLOUDS), 'wall', len(WALL), 'spawns', len(SPAWNS), 'max island', max(max(r) for r in GRID))
