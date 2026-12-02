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
SHOP = (11.5, 19.0)           # the Miner's Shop (faces the arrival)

# ── THE STONE FOREST (Zhangjiajie): tall sandstone pillars rising out of a green, misty valley. Each climbable pillar is a
# rounded square tapering to its summit; spiral routes of jump holds wrap around it and floating ledges (house plots) hang
# off its faces; every summit carries one crown plot.
PILLARS = [
    dict(c=(45.0, -11.0), a=6.5, b=6.5, rc=2.2, h=72.0, taper=1.5, routes=[0.0, 0.5]),
    dict(c=(55.5, 8.0), a=5.5, b=5.5, rc=2.2, h=80.0, taper=1.2, routes=[0.25, 0.75]),
    dict(c=(41.0, 22.0), a=5.5, b=5.5, rc=2.0, h=62.0, taper=1.2, routes=[0.6]),
    dict(c=(25.0, -3.0), a=5.0, b=5.0, rc=1.8, h=54.0, taper=1.0, routes=[0.4]),
    dict(c=(14.0, 60.0), a=4.5, b=4.5, rc=1.8, h=58.0, taper=1.0, routes=[0.3]),
    dict(c=(55.0, 59.0), a=5.0, b=5.0, rc=1.8, h=68.0, taper=1.0, routes=[0.1]),
]
# keep old names for the bits that still read them
CLIFF_C = PILLARS[0]['c']
CLIFF_H = max(P['h'] for P in PILLARS)
HOLD_OFF = 1.1                # hold centre: this far out from the face
HOLD_ALONG, HOLD_OUT = 1.35, 1.5
RISE = 0.75                   # each hold is this much higher than the last
PITCH = 1.85                  # centre-to-centre along the face
REST_EVERY = 8                # a rest ledge after this many holds
REST_ALONG = 3.4
PLOT_IN, PLOT_OUT = 2.4, 7.6  # plot slab spans this band out from the face
PLOT_ALONG = 6.6
HOUSE_SCALE = 0.7             # homes are modelled for a 7 m plot and shown at 70 %
HOUSE_Z = 0.25                # pushed this far out (local +z) to leave the entry strip free


def pil_half(P, y):
    k = max(0.0, min(1.0, y / P['h']))
    return P['a'] - P['taper'] * k, P['b'] - P['taper'] * k


def pil_sd(P, x, z, y=0.0):
    """signed distance (plan) from a pillar face at height y: <0 inside the rock"""
    a, b = pil_half(P, y)
    rc = P['rc']
    qx, qz = abs(x - P['c'][0]) - (a - rc), abs(z - P['c'][1]) - (b - rc)
    return math.hypot(max(qx, 0), max(qz, 0)) + min(max(qx, qz), 0) - rc


def pillars_sd(x, z, y=0.0, skip=None):
    """distance to the nearest pillar (above its top counts as far away)"""
    d = 1e9
    for P in PILLARS:
        if P is skip or y > P['h'] + 0.5:
            continue
        d = min(d, pil_sd(P, x, z, max(0.0, y)))
    return d


def cliff_sd(x, z, y=0.0):
    return pillars_sd(x, z, y)


def rr_len(a, b, off, rc):
    R = rc + off
    return 2 * (2 * (a - rc)) + 2 * (2 * (b - rc)) + 2 * math.pi * R


def rr_point(s, a, b, off, P):
    """walk s metres counter-clockwise (east along the south face first) around a pillar's face offset by off.
    returns x, z, outward normal (nx, nz), tangent (tx, tz), straight (bool), (s on the segment, segment length)"""
    cx, cz = P['c']
    rc = P['rc']
    R = rc + off
    Lx, Lz = 2 * (a - rc), 2 * (b - rc)
    arc = math.pi / 2 * R
    segs = [('s', Lx), ('c', arc, (cx + (a - rc), cz - (b - rc)), -90), ('s', Lz), ('c', arc, (cx + (a - rc), cz + (b - rc)), 0),
            ('s', Lx), ('c', arc, (cx - (a - rc), cz + (b - rc)), 90), ('s', Lz), ('c', arc, (cx - (a - rc), cz - (b - rc)), 180)]
    starts = [((cx - (a - rc), cz - b - off), (1, 0), (0, -1)), None, ((cx + a + off, cz - (b - rc)), (0, 1), (1, 0)), None,
              ((cx + (a - rc), cz + b + off), (-1, 0), (0, 1)), None, ((cx - a - off, cz + (b - rc)), (0, -1), (-1, 0)), None]
    Ptot = rr_len(a, b, off, rc)
    s = s % Ptot
    for i, sg in enumerate(segs):
        L = sg[1]
        if s <= L or i == 7:
            if sg[0] == 's':
                (px, pz), (tx, tz), (nx, nz) = starts[i]
                return px + tx * s, pz + tz * s, nx, nz, tx, tz, True, (s, L)
            c, a0 = sg[2], sg[3]
            th = math.radians(a0 + 90 * s / L)
            nx, nz = math.cos(th), math.sin(th)
            return c[0] + R * nx, c[1] + R * nz, nx, nz, -nz, nx, False, (0.0, 0.0)
        s -= L
    raise ValueError


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ground(x, z):
    """walkable valley floor before cliffs"""
    # the western column climbs from the lower land (z<16) to the plateau (z≥44)
    up = smooth(18, 44, z) if x < 16 else (1.0 if z >= 48 else 0.0)
    y = PLATEAU_Y * up
    # the tower plaza and the arrival are perfectly flat
    tp = pillars_sd(x, z, 0.0) + OFFER_R
    sp = math.hypot(x - SPAWN[0], z - SPAWN[1])
    rough = (fbm(x * 0.09, z * 0.09, 3) - 0.5) * 1.6 + (fbm(x * 0.4, z * 0.4, 9) - 0.5) * 0.35
    rough *= smooth(OFFER_R + 4, OFFER_R + 10, tp) * smooth(SANCTUARY_R, SANCTUARY_R + 5, sp)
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


OUTER_H = 70.0   # towering outer walls (scene limit 91.7 m)
OUTER_CW = 6.5


def columns(x, z, cell=5.0):
    """Worley columns: each cell a stone pillar of its own height, sunk gaps along the cell borders"""
    i0, j0 = math.floor(x / cell), math.floor(z / cell)
    best = [(1e9, 0), (1e9, 0)]
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = i0 + di, j0 + dj
            px = (i + 0.15 + 0.7 * _hash(i, j, 901)) * cell
            pz = (j + 0.15 + 0.7 * _hash(i, j, 902)) * cell
            d = math.hypot(x - px, z - pz)
            if d < best[0][0]:
                best = [(d, i * 7919 + j), best[0]]
            elif d < best[1][0]:
                best[1] = (d, i * 7919 + j)
    hcol = 0.42 + 0.58 * _hash(best[0][1], 3, 903)
    edge = smooth(0.0, 1.1, best[1][0] - best[0][0])
    return hcol * (0.35 + 0.65 * edge)


def _height(x, z):
    d = dist_out(x, z)
    g = ground(x, z)
    do = dist_outer(x, z)
    tall = 0.0
    if do < OUTER_CW:
        # a wall of stone columns (Zhangjiajie): steep sides, flat green tops, gaps between the columns
        ko = 1.0 - smooth(OUTER_CW * 0.45, OUTER_CW, do)
        tall = g + (OUTER_H + 14 * (fbm(x * 0.05, z * 0.05, 77) - 0.5)) * ko * columns(x, z)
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
    avoid = [(SPAWN, 9)] + [((mx, mz), r * 0.8) for (mx, mz, r, h) in MOUNTS]
    for (x, z) in cands:
        if any(math.hypot(x - a[0], z - a[1]) < r for a, r in avoid) or z > 64 or pillars_sd(x, z, 0.0) < 9 or math.hypot(x - SHOP[0], z - SHOP[1]) < 6:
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


CHESTS = []


def _hash1(i, s):
    return _hash(i, 0, s)


def _routes():
    """spiral climbing routes of jump holds (a rest ledge every REST_EVERY holds) around every pillar"""
    routes = []
    for pi, P in enumerate(PILLARS):
        P0 = rr_len(P['a'], P['b'], HOLD_OFF, P['rc'])
        for f0 in P['routes']:
            r = len(routes)
            steps = []
            s0 = P0 * f0
            s, k, i = s0, 0, 0
            y = ground(*rr_point(s0, P['a'], P['b'], HOLD_OFF, P)[:2]) + RISE
            while True:
                a, b = pil_half(P, y)
                Pn = rr_len(a, b, HOLD_OFF, P['rc'])
                x, z, nx, nz, tx, tz, straight, seg = rr_point(s * Pn / P0, a, b, HOLD_OFF, P)
                kind = 'rest' if (k == REST_EVERY and y < P['h'] - 4) else 'hold'
                steps.append({'kind': kind, 'x': round(x, 3), 'z': round(z, 3), 'y': round(y, 3), 'nx': round(nx, 4), 'nz': round(nz, 4),
                              'tx': round(tx, 4), 'tz': round(tz, 4), 'straight': straight, 'seg': [round(seg[0], 3), round(seg[1], 3)],
                              'i': i, 's': s, 'pillar': pi})
                if y >= P['h'] - RISE * 0.6:
                    break
                if kind == 'rest':
                    s += REST_ALONG / 2 + HOLD_ALONG / 2 + (PITCH - HOLD_ALONG)
                    k = 0
                else:
                    jit = (_hash1(i, 300 + r) - 0.5) * 0.4
                    s += PITCH + jit if k + 1 < REST_EVERY else REST_ALONG / 2 + HOLD_ALONG / 2 + (PITCH - HOLD_ALONG)
                    k += 1
                y = min(P['h'] - 0.2, y + RISE)
                i += 1
            routes.append(steps)
    return routes


CHESTS = []


def _hash1(i, s):
    return _hash(i, 0, s)


ROUTES = _routes()


def plot_price(y, summit=False):
    if summit:
        return 1_000_000 if y >= 75 else 400_000 if y >= 65 else 150_000
    for lim, p in ((14, 0), (26, 5_000), (38, 20_000), (50, 60_000), (62, 150_000)):
        if y < lim:
            return p
    return 400_000


def _plots():
    """house plots: floating ledges off the straight faces, each joined to one step of a route by a stone bridge"""
    out = []
    cands = [(st['y'], r, st) for r, steps in enumerate(ROUTES) for st in steps if st['straight'] and 4.0 < st['y'] < PILLARS[st['pillar']]['h'] - 6]
    cands.sort(key=lambda c: (c[0], c[1]))
    last = {}
    for y, r, st in cands:
        P = PILLARS[st['pillar']]
        if st['i'] - last.get(r, -99) < 4:
            continue
        u0, L = st['seg']
        lo, hi = -P['rc'] + 0.3 + PLOT_ALONG / 2, L + P['rc'] - 0.3 - PLOT_ALONG / 2
        if lo > hi:
            continue
        uc = min(hi, max(lo, u0))
        if abs(uc - u0) > 3.0:
            continue
        d = (PLOT_IN + PLOT_OUT) / 2 - HOLD_OFF
        cx, cz = st['x'] + st['nx'] * d + st['tx'] * (uc - u0), st['z'] + st['nz'] * d + st['tz'] * (uc - u0)
        corners = []
        for u in (-PLOT_ALONG / 2 - 0.3, 0, PLOT_ALONG / 2 + 0.3):
            for v in (-(PLOT_OUT - PLOT_IN) / 2 - 0.3, 0, (PLOT_OUT - PLOT_IN) / 2 + 0.3):
                corners.append((cx + st['tx'] * u + st['nx'] * v, cz + st['tz'] * u + st['nz'] * v))
        if not all(owned(px, pz) for px, pz in corners):
            continue
        # clear of the valley walls (and of every OTHER pillar and its climbing corridor, plot height to roof)
        if any(dist_outer(px, pz) < OUTER_CW + 0.5 and height(px, pz) > y - 3.5 for px, pz in corners):
            continue
        if any(pillars_sd(px, pz, yy, skip=P) < 3.2 for px, pz in corners for yy in (y - 3, y, y + 5, y + 9)):
            continue
        if y < 16 and math.hypot(cx - SHOP[0], cz - SHOP[1]) < 9:
            continue
        if any(math.hypot(o['x'] - cx, o['z'] - cz) < PLOT_ALONG + 0.5 and abs(o['y'] - y) < 12.0 for o in out):
            continue
        last[r] = st['i']
        st['plot'] = len(out)
        yaw = math.degrees(math.atan2(st['nx'], st['nz']))
        out.append({'x': round(cx, 2), 'z': round(cz, 2), 'y': round(y, 2), 'yaw': round(yaw, 1), 'route': r, 'step': st['i'], 'pillar': st['pillar'],
                    'nx': st['nx'], 'nz': st['nz'], 'tx': st['tx'], 'tz': st['tz'], 'rx': st['x'], 'rz': st['z'], 'price': plot_price(y)})
    order = sorted(range(len(out)), key=lambda i: (out[i]['y'], out[i]['route']))
    remap = {old: new for new, old in enumerate(order)}
    out = [out[i] for i in order]
    for i, p in enumerate(out):
        p['id'] = i
    for steps in ROUTES:
        for st in steps:
            if 'plot' in st:
                st['plot'] = remap[st['plot']]
    # every summit: one crown plot
    for pi, P in enumerate(PILLARS):
        out.append({'id': len(out), 'x': P['c'][0], 'z': P['c'][1], 'y': P['h'], 'yaw': 180.0, 'route': -1, 'step': -1, 'pillar': pi,
                    'nx': 0, 'nz': -1, 'tx': -1, 'tz': 0, 'rx': P['c'][0], 'rz': P['c'][1], 'price': plot_price(P['h'], True), 'summit': True})
    return out


PLOTS = _plots()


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
        'shop': SHOP,
        'pillars': [{'x': P['c'][0], 'z': P['c'][1], 'a': P['a'], 'h': P['h']} for P in PILLARS],
        'cliff': {'plotIn': PLOT_IN, 'plotOut': PLOT_OUT, 'plotAlong': PLOT_ALONG,
                  'starts': [{'x': rt[0]['x'], 'z': rt[0]['z'], 'y': rt[0]['y'], 'nx': rt[0]['nx'], 'nz': rt[0]['nz']} for rt in ROUTES]},
        'plots': PLOTS,
        'cells': sorted(CELLS)
    }
    src = '// generated by blender/layout.py — do not edit by hand\nexport const LAYOUT = ' + json.dumps(lay) + ' as const\n'
    open(os.path.join(ROOT, 'src', 'layout.ts'), 'w').write(src)
    sv = [{'id': p['id'], 'y': p['y'], 'price': p['price'], 'summit': bool(p.get('summit'))} for p in PLOTS]
    open(os.path.join(ROOT, '..', 'server', 'src', 'cliff_plots.ts'), 'w').write('// generated by gods/blender/layout.py — do not edit by hand\nexport const CLIFF_PLOTS: { id: number; y: number; price: number; summit: boolean }[] = ' + json.dumps(sv) + '\n')
    return lay


if __name__ == '__main__':
    lay = write_ts()
    print(len(VEINS), 'veins; max', MAX_H)
    for r in ROUTES:
        print('route', len(r), 'steps', sum(1 for s in r if s['kind'] == 'rest'), 'rests, top', r[-1]['y'])
    for p in PLOTS:
        print(p['id'], p['route'], p['y'], p['price'], (p['x'], p['z']))
