"""LAND OF THE GODS — estate 6534, base -29,130, 23 parcels. Shared layout for Blender + the scene (writes src/layout.ts).
Local coords: x east, z north, metres from the SW corner of the base parcel (-29,130). Parcels south of 130 have z < 0.

  y\\x  -29 -28 -27 -26 -25        dy\\dx  0  1  2  3  4
  134   ■   ■   ■   ■   ·           4     ■  ■  ■  ■  ·     ← THE GOD (colossus) rises at the back
  133   ■   ■   ■   ■   ·           3     ■  ■  ■  ■  ·     ← the God's Quarry
  132   ■   ·   ·   ·   ·           2     ■  ·  ·  ·  ·
  131   ■   ·   ■   ■   ·           1     ■  ·  ■  ■  ·
  130   S   ■   ■   ■   ■           0     S  ■  T  T  ■     S spawn  T Tower of Babel (48,0)
  129   ·   ■   ■   ■   ·          -1     ·  ■  T  T  ·
  128   ·   ·   ■   ■   ■          -2     ·  ·  ■  ■  ▲     ▲ the Peak
"""
import json, math, os
import numpy as np
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BASE = (-29, 130)
PARCELS = ['-29,130', '-29,131', '-29,132', '-29,133', '-29,134', '-28,129', '-28,130', '-28,133', '-28,134',
           '-27,128', '-27,129', '-27,130', '-27,131', '-27,133', '-27,134', '-26,128', '-26,129', '-26,130', '-26,131',
           '-26,133', '-26,134', '-25,128', '-25,130']
CELLS = set()
for p in PARCELS:
    x, y = map(int, p.split(','))
    CELLS.add((x - BASE[0], y - BASE[1]))
MAX_H = 20 * math.log2(len(PARCELS) + 1)  # 91.7 m

X0, X1, Z0, Z1 = 0, 80, -32, 80  # bounding box
RES = 0.5
NX, NZ = int((X1 - X0) / RES) + 1, int((Z1 - Z0) / RES) + 1


def owned(x, z):
    return (math.floor(x / 16), math.floor(z / 16)) in CELLS


# ── distance (m) to the nearest point outside the estate, on a 0.5 m grid ──
_xs = X0 + np.arange(NX) * RES
_zs = Z0 + np.arange(NZ) * RES
_mask_in = np.zeros((NZ, NX), bool)
for j, z in enumerate(_zs):
    for i, x in enumerate(_xs):
        _mask_in[j, i] = all(owned(x + dx, z + dz) for dx in (-0.01, 0.01) for dz in (-0.01, 0.01))
_dist = ndimage.distance_transform_edt(_mask_in) * RES
# the pocket between the two halves (other people's parcels the estate wraps around): its walls stay low so the god
# stays visible from the tower; every OUTER edge gets a towering wall that hides the rest of Genesis City
POCKET = {(1, 1), (1, 2), (2, 2), (3, 2)}
_mask_out = np.zeros((NZ, NX), bool)
for j, z in enumerate(_zs):
    for i, x in enumerate(_xs):
        _mask_out[j, i] = all(owned(x + dx, z + dz) or (math.floor((x + dx) / 16), math.floor((z + dz) / 16)) in POCKET for dx in (-0.01, 0.01) for dz in (-0.01, 0.01))
_dist_out = ndimage.distance_transform_edt(_mask_out) * RES


def dist_outer(x, z):
    return dist_out(x, z, _dist_out)


def dist_out(x, z, field=None):
    i = (x - X0) / RES
    j = (z - Z0) / RES
    i0, j0 = int(np.clip(math.floor(i), 0, NX - 2)), int(np.clip(math.floor(j), 0, NZ - 2))
    fx, fz = i - i0, j - j0
    d = _dist if field is None else field
    return float((d[j0, i0] * (1 - fx) + d[j0, i0 + 1] * fx) * (1 - fz) + (d[j0 + 1, i0] * (1 - fx) + d[j0 + 1, i0 + 1] * fx) * fz)


def grad_out(x, z, e=0.6):
    gx = dist_out(x + e, z) - dist_out(x - e, z)
    gz = dist_out(x, z + e) - dist_out(x, z - e)
    l = math.hypot(gx, gz) or 1
    return gx / l, gz / l  # points INTO the estate (away from the edge)


# ── value noise ──
def _hash(i, j, s):
    h = (i * 374761393 + j * 668265263 + s * 2147483647) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, z, s=0):
    i, j = math.floor(x), math.floor(z)
    fx, fz = x - i, z - j
    ux, uz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b, c, d = _hash(i, j, s), _hash(i + 1, j, s), _hash(i, j + 1, s), _hash(i + 1, j + 1, s)
    return (a * (1 - ux) + b * ux) * (1 - uz) + (c * (1 - ux) + d * ux) * uz


def fbm(x, z, s=0, o=4):
    v, amp, tot, f = 0.0, 1.0, 0.0, 1.0
    for k in range(o):
        v += amp * vnoise(x * f, z * f, s + k * 17)
        tot += amp
        amp *= 0.5
        f *= 2.03
    return v / tot


# ── key places ──
SPAWN = (11.0, 10.5)          # arrival point (base parcel)
PORTAL = (7.4, 7.4)           # the rift back to WOW Nightswarm (faces north-east)
SANCTUARY_R = 5.5             # around SPAWN: the god does not count your idle time here
TOWER = (48.0, 0.0)           # Tower of Babel centre
TOWER_R0 = 11.0               # base radius (floor 0)
TOWER_R1 = 3.0                # top radius (floor 110)
FLOOR_H = 0.74
PODIUM_H = 1.6
FLOORS = 110
STOREYS = 11                  # 10 floors each; storey s has radius STOREY_R[s]
STOREY_R = [round(TOWER_R0 - s * (TOWER_R0 - TOWER_R1) / (STOREYS - 1), 3) for s in range(STOREYS)]
OFFER_R = TOWER_R0 + 3.2      # stand within this radius of the tower to offer your bag
GOD = (32.0, 71.0)            # the colossus (faces south)
GOD_HEAD_Y = 57.0
PLATEAU_Y = 5.0               # the God's Quarry floor (upper block)
PEAK = (73.0, -24.0)          # a tall crag on the SE parcel


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ground(x, z):
    """walkable valley floor before cliffs"""
    # the western column climbs from the lower land (z<16) to the plateau (z≥44)
    up = smooth(18, 44, z) if x < 16 else (1.0 if z >= 48 else 0.0)
    y = PLATEAU_Y * up
    # the tower plaza and the arrival are perfectly flat
    tp = math.hypot(x - TOWER[0], z - TOWER[1])
    sp = math.hypot(x - SPAWN[0], z - SPAWN[1])
    rough = (fbm(x * 0.09, z * 0.09, 3) - 0.5) * 1.6 + (fbm(x * 0.4, z * 0.4, 9) - 0.5) * 0.35
    rough *= smooth(OFFER_R + 1, OFFER_R + 7, tp) * smooth(SANCTUARY_R, SANCTUARY_R + 5, sp)
    return y + rough


def cliff_height(x, z):
    """how tall the rock wall is at this spot of the rim (varies along the rim)"""
    base = 13 + 16 * fbm(x * 0.045, z * 0.045, 21)
    # the god's backdrop gets a towering wall
    if z > 60:
        base += 10 * smooth(60, 76, z)
    # the Peak
    pk = math.hypot(x - PEAK[0], z - PEAK[1])
    base += 22 * (1 - smooth(0, 11, pk))
    return base


CW = 5.5  # cliff band width
# free-standing mountains (x, z, radius, height)
MOUNTS = [(PEAK[0], PEAK[1], 10.5, 52.0), (3.0, 77.0, 9.0, 44.0), (62.0, 77.0, 8.0, 40.0)]


def mounts(x, z):
    m = 0.0
    for (mx, mz, r, h) in MOUNTS:
        dd = math.hypot(x - mx, z - mz) / r
        if dd < 1:
            m = max(m, h * (1 - dd) ** 1.6 * (0.8 + 0.4 * fbm(x * 0.2, z * 0.2, 61)))
    return m


def height(x, z):
    return max(_height(x, z), ground(x, z) + mounts(x, z))


OUTER_H = 62.0   # towering outer walls (scene limit 91.7 m)
OUTER_CW = 6.5


def _height(x, z):
    d = dist_out(x, z)
    g = ground(x, z)
    do = dist_outer(x, z)
    tall = 0.0
    if do < OUTER_CW:
        ko = (1 - do / OUTER_CW) ** 1.15
        tall = g + (OUTER_H + 16 * (fbm(x * 0.05, z * 0.05, 77) - 0.5)) * ko + (fbm(x * 0.25, z * 0.25, 79) - 0.5) * 7 * ko
    if d >= CW:
        return max(g, tall)
    k = (1 - d / CW)
    k = k ** 1.25
    h = cliff_height(x, z)
    jag = (fbm(x * 0.3, z * 0.3, 41) - 0.5) * 5 * k + (fbm(x * 0.9, z * 0.9, 43) - 0.5) * 1.4 * k
    return max(g + h * k + jag, tall)


# ── bitcoin veins: at the foot of the cliffs, facing inwards ──
def _wall(x, z):
    """how far the rock has risen above the valley floor here"""
    return height(x, z) - ground(x, z)


def _veins():
    """at the foot of the walls (where the rock starts to rise), facing into the valley"""
    rng = np.random.default_rng(7)
    cands = []
    for j in range(0, NZ, 2):
        for i in range(0, NX, 2):
            x, z = _xs[i], _zs[j]
            if not owned(x, z) or _dist[j, i] < 1.5:
                continue
            w = _wall(x, z)
            if 0.35 < w < 1.3:
                cands.append((x, z))
    rng.shuffle(cands)
    out = []
    avoid = [(SPAWN, 9), (TOWER, OFFER_R + 4)] + [((mx, mz), r * 0.8) for (mx, mz, r, h) in MOUNTS]
    for (x, z) in cands:
        if any(math.hypot(x - a[0], z - a[1]) < r for a, r in avoid) or z > 64:
            continue
        if any(math.hypot(x - v[0], z - v[1]) < 8.5 for v in out):
            continue
        # the valley side must be open (not a narrow notch)
        e = 0.7
        gx, gz = _wall(x - e, z) - _wall(x + e, z), _wall(x, z - e) - _wall(x, z + e)
        l = math.hypot(gx, gz)
        if l < 1e-3:
            continue
        nx, nz = gx / l, gz / l  # away from the wall
        if _wall(x + nx * 3, z + nz * 3) > 0.4:
            continue
        out.append((x, z, nx, nz))
    vs = []
    for (x, z, nx, nz) in out:
        yaw = math.degrees(math.atan2(nx, nz))
        vx, vz = x + nx * 0.3, z + nz * 0.3
        vs.append({'x': round(vx, 2), 'z': round(vz, 2), 'y': round(ground(vx, vz) - 0.15, 2), 'yaw': round(yaw, 1),
                   'sx': round(x + nx * 2.6, 2), 'sz': round(z + nz * 2.6, 2)})
    return vs


VEINS = _veins()


def _chests():
    """where treasure lands during THE JUDGMENT: open valley floor, away from veins and the tower"""
    rng = np.random.default_rng(1111)
    out = []
    tries = 0
    while len(out) < 24 and tries < 20000:
        tries += 1
        x, z = rng.uniform(X0, X1), rng.uniform(Z0, 62)
        if not owned(x, z) or _wall(x, z) > 0.25 or dist_out(x, z) < 3:
            continue
        if math.hypot(x - TOWER[0], z - TOWER[1]) < OFFER_R + 1.5 or math.hypot(x - SPAWN[0], z - SPAWN[1]) < 4:
            continue
        if any(math.hypot(x - v['x'], z - v['z']) < 3 for v in VEINS) or any(math.hypot(x - c[0], z - c[1]) < 5 for c in out):
            continue
        out.append((round(x, 2), round(ground(x, z), 2), round(z, 2)))
    return out


CHESTS = _chests()


def write_ts():
    tower_h = PODIUM_H + FLOORS * FLOOR_H
    lay = {
        'parcels': PARCELS, 'base': BASE, 'maxH': MAX_H,
        'spawn': SPAWN, 'portal': PORTAL, 'sanctuaryR': SANCTUARY_R,
        'tower': {'x': TOWER[0], 'z': TOWER[1], 'r0': TOWER_R0, 'r1': TOWER_R1, 'floorH': FLOOR_H, 'podium': PODIUM_H, 'floors': FLOORS, 'storeyR': STOREY_R, 'offerR': OFFER_R, 'top': tower_h},
        'god': {'x': GOD[0], 'z': GOD[1], 'headY': GOD_HEAD_Y},
        'plateauY': PLATEAU_Y,
        'veins': VEINS,
        'chests': CHESTS,
        'cells': sorted(CELLS)
    }
    src = '// generated by blender/layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)
    return lay


if __name__ == '__main__':
    lay = write_ts()
    print(len(VEINS), 'veins; tower top', lay['tower']['top'], 'max', MAX_H)
