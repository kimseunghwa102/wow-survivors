"""WOW BUILDING BREAKER — estate -29,130 (23 parcels). A sealed temple-town plaza: buildings drop out of the sky onto the
arena in the middle of the south block; jump, slash them apart floor by floor before they land.
The whole estate is a closed box: painted walls (a far city + a snowy mountain) on every edge and a sky ceiling.
Shared by Blender and the scene (writes src/layout.ts).
Local coords: x east, z north, metres from the SW corner of parcel -29,130.

  dy\\dx  0  1  2  3  4
   4     ■  ■  ■  ■  ·      the north garden (sakura, pond, shrine houses)
   3     ■  ■  ■  ■  ·
   2     ■  ·  ·  ·  ·
   1     ■  ·  ■  ■  ·
   0     G  ■  A  A  ■      A the arena (centre 48,0)   G the gate street (spawn)
  -1     ·  ■  A  A  ·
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
MAX_H = 330.0                                  # the scene height limit (flat 330 m)
WALL_TOP = 91.2
X0, X1, Z0, Z1 = 0, 80, -32, 80

ARENA = (48.0, 0.0)        # where the buildings fall
ARENA_R = 11.0             # the stone ring
DROP_Y = 52.0              # a new building appears with its bottom this high
SPAWN = (48.0, -14.0)      # facing north, at the arena's edge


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


# ───────────────────────── what stands where ─────────────────────────
def arena_d(x, z):
    return math.hypot(x - ARENA[0], z - ARENA[1])


# rows of machiya (town houses) along the walls: x0, z0, x1, z1 of the row's footprint, the side the shop fronts face
ROWS = [
    (2.2, 2.0, 8.0, 46.5, 'e'),       # the west street, fronts face east onto the road
    (2.0, 72.0, 62.0, 78.0, 's'),     # the north row, fronts face south onto the garden
    (49.0, -30.0, 78.0, -24.0, 'n'),  # the south-east row
    (72.0, 2.0, 78.0, 14.0, 'w'),     # the east corner
    (18.2, -14.0, 24.0, 14.0, 'e'),   # the south-west block
]
RESTO = (1, 12.0, 14.0)   # the Korean BBQ restaurant: row index, start along the row, width
ROAD = (9.2, 13.9, 0.3, 47.0)          # the west street's asphalt: x0, x1, z0, z1
POLES = [(13.5, z) for z in (4.0, 14.0, 24.0, 34.0, 44.0)] + [(x, 70.6) for x in (10.0, 26.0, 42.0, 58.0)]

# the castle wall (ishigaki stone + white dobei + tile roof) along every edge, D deep; yagura towers on the outer corners
CASTLE_D = 1.9
CASTLE_H = 8.0          # the stone
TOWER = 6.4             # tower footprint (square) at convex corners
H_MIN, H_MAX, H_STEP = 12.0, 66.0, 6.0     # the wall's height varies along the perimeter, in 8 m pieces


def wall_h(x, z):
    """the wall height at a point on the boundary: a stepped skyline of low and towering stretches"""
    f = fbm(x / 34.0, z / 34.0, 44, 3)
    f = min(1.0, max(0.0, (f - 0.3) / 0.45))
    h = H_MIN + (H_MAX - H_MIN) * f
    return min(H_MAX, max(H_MIN, H_MIN + round((h - H_MIN) / H_STEP) * H_STEP))

_pts = {}
for e in EDGES:
    for p in ((e['x0'], e['z0']), (e['x1'], e['z1'])):
        _pts.setdefault(p, []).append(e)
TOWERS = []
for (vx, vz), es in sorted(_pts.items()):
    if len(es) != 2 or es[0]['nx'] == es[1]['nx']:
        continue
    nx = es[0]['nx'] + es[1]['nx']
    nz = es[0]['nz'] + es[1]['nz']
    # a convex corner: the inward quadrant is owned, and the opposite three are not all owned
    if owned(vx + nx * 0.5, vz + nz * 0.5) and not owned(vx + nx * 0.5, vz - nz * 0.5) and not owned(vx - nx * 0.5, vz + nz * 0.5):
        x0, x1 = sorted((vx, vx + nx * TOWER))
        z0, z1 = sorted((vz, vz + nz * TOWER))
        if all(owned(x, z) for x in (x0 + 0.1, x1 - 0.1) for z in (z0 + 0.1, z1 - 0.1)) and arena_d((x0 + x1) / 2, (z0 + z1) / 2) > ARENA_R + 6:
            TOWERS.append((x0, z0, x1, z1))
HOUSES = [(0.5 * (r[0] + r[2]), 0.5 * (r[1] + r[3]), r[2] - r[0], r[3] - r[1], 0, 0) for r in ROWS]   # footprints (for keeping trees out)
HOUSES0 = HOUSES

# sakura trees, each one inside its own parcel
SAKURA = []
_t = 0
while len(SAKURA) < 34 and _t < 40000:
    _t += 1
    x, z = X0 + _hash(_t, 1, 3) * (X1 - X0), Z0 + _hash(_t, 2, 3) * (Z1 - Z0)
    if not owned(x, z):
        continue
    sc = round(0.8 + _hash(_t, 3, 3) * 0.4, 2)
    R = 3.9 * sc                                     # how far the blossom reaches from the trunk
    cx, cz = math.floor(x / 16) * 16, math.floor(z / 16) * 16
    if not (cx + R < x < cx + 16 - R and cz + R < z < cz + 16 - R):
        continue                                     # the whole tree stays inside its own parcel
    if arena_d(x, z) < ARENA_R + 4:
        continue
    if abs(x - SPAWN[0]) < 3 and z < SPAWN[1] + 2:
        continue
    if any(math.hypot(x - a, z - b) < 5.0 for (a, b, _s) in SAKURA):
        continue
    if any(abs(x - hx) < hw / 2 + R and abs(z - hz) < hd / 2 + R for (hx, hz, hw, hd, _y, _f) in HOUSES0):
        continue
    SAKURA.append((round(x, 2), round(z, 2), sc))

# stone lanterns ringing the arena
LANTERNS = [(round(ARENA[0] + math.cos(a) * (ARENA_R + 1.6), 2), round(ARENA[1] + math.sin(a) * (ARENA_R + 1.6), 2))
            for a in [k * math.pi / 6 + math.pi / 12 for k in range(12)]]

# a shrine + pond in the north garden, a big gate on the way into the arena
SHRINE = (34.0, 66.0)
POND = (46.0, 60.0, 5.0)
GATE = (48.0, -19.5)


SAKURA = [t for t in SAKURA if not (ROAD[0] - 4.5 < t[0] < ROAD[1] + 2.5 and t[1] < ROAD[3] + 2) and edge_dist(t[0], t[1]) > CASTLE_D + 1.2 * t[2]]


def write_ts():
    lay = {
        'cells': CELLS,
        'arena': ARENA,
        'arenaR': ARENA_R,
        'dropY': DROP_Y,
        'spawn': SPAWN,
        'wallTop': WALL_TOP,
    }
    src = '// generated by gods/blender/sky_layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)


if __name__ == '__main__':
    write_ts()
    print('cells', len(CELLS), 'edges', len(EDGES), 'sakura', len(SAKURA), 'houses', len(HOUSES))
