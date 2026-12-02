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

# ── THE GODS' CLIFF: a giant rock massif in the middle of the valley; two spiral routes of jump holds wrap around it,
# and floating rock ledges (house plots) hang off its faces. Rounded rectangle, tapering towards the summit.
CLIFF_C = (48.0, 7.0)
CLIFF_A = 11.0                # half size along x at the foot
CLIFF_B = 13.0                # half size along z at the foot
CLIFF_RC = 2.5                # corner radius
CLIFF_H = 76.0                # summit height
CLIFF_TAPER = 3.0             # how much each half size shrinks by the summit
HOLD_OFF = 1.1                # hold centre: this far out from the face
HOLD_ALONG, HOLD_OUT = 1.35, 1.5
RISE = 0.75                   # each hold is this much higher than the last
PITCH = 1.85                  # centre-to-centre along the face
REST_EVERY = 8               # a rest ledge after this many holds
REST_ALONG = 3.4
PLOT_IN, PLOT_OUT = 2.4, 7.6  # plot slab spans this band out from the face
PLOT_ALONG = 6.6
HOUSE_SCALE = 0.7             # homes are modelled for a 7 m plot and shown at 70 %
HOUSE_Z = 0.25                # pushed this far out (local +z) to leave the entry strip free


def cliff_half(y):
    k = max(0.0, min(1.0, y / CLIFF_H))
    return CLIFF_A - CLIFF_TAPER * k, CLIFF_B - CLIFF_TAPER * k


def cliff_sd(x, z, y=0.0):
    """signed distance (plan) from the cliff face at height y: <0 inside the rock"""
    a, b = cliff_half(y)
    qx, qz = abs(x - CLIFF_C[0]) - (a - CLIFF_RC), abs(z - CLIFF_C[1]) - (b - CLIFF_RC)
    return math.hypot(max(qx, 0), max(qz, 0)) + min(max(qx, qz), 0) - CLIFF_RC


def rr_len(a, b, off):
    R = CLIFF_RC + off
    return 2 * (2 * (a - CLIFF_RC)) + 2 * (2 * (b - CLIFF_RC)) + 2 * math.pi * R


def rr_point(s, a, b, off):
    """walk s metres counter-clockwise (east along the south face first) around the face offset by off.
    returns x, z, outward normal (nx, nz), tangent (tx, tz), straight (bool), margin to the nearest corner (m)"""
    cx, cz = CLIFF_C
    R = CLIFF_RC + off
    Lx, Lz = 2 * (a - CLIFF_RC), 2 * (b - CLIFF_RC)
    arc = math.pi / 2 * R
    segs = [('s', Lx), ('c', arc, (cx + (a - CLIFF_RC), cz - (b - CLIFF_RC)), -90), ('s', Lz), ('c', arc, (cx + (a - CLIFF_RC), cz + (b - CLIFF_RC)), 0),
            ('s', Lx), ('c', arc, (cx - (a - CLIFF_RC), cz + (b - CLIFF_RC)), 90), ('s', Lz), ('c', arc, (cx - (a - CLIFF_RC), cz - (b - CLIFF_RC)), 180)]
    starts = [((cx - (a - CLIFF_RC), cz - b - off), (1, 0), (0, -1)), None, ((cx + a + off, cz - (b - CLIFF_RC)), (0, 1), (1, 0)), None,
              ((cx + (a - CLIFF_RC), cz + b + off), (-1, 0), (0, 1)), None, ((cx - a - off, cz + (b - CLIFF_RC)), (0, -1), (-1, 0)), None]
    P = rr_len(a, b, off)
    s = s % P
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
    tp = cliff_sd(x, z, 0.0) + OFFER_R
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
    avoid = [(SPAWN, 9)] + [((mx, mz), r * 0.8) for (mx, mz, r, h) in MOUNTS]
    for (x, z) in cands:
        if any(math.hypot(x - a[0], z - a[1]) < r for a, r in avoid) or z > 64 or cliff_sd(x, z, 0.0) < 11:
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
    """two spiral climbing routes (half a lap apart) of jump holds with a rest ledge every REST_EVERY holds"""
    routes = []
    P0 = rr_len(CLIFF_A, CLIFF_B, HOLD_OFF)
    # route A starts on the west face (near the spawn), route B half a lap later on the east face
    starts = [P0 * 0.86, P0 * 0.19, P0 * 0.53]
    for r, s0 in enumerate(starts):
        steps = []
        s, y, k, i = s0, ground(*rr_point(s0, CLIFF_A, CLIFF_B, HOLD_OFF)[:2]) + RISE, 0, 0
        while True:
            a, b = cliff_half(y)
            P = rr_len(a, b, HOLD_OFF)
            x, z, nx, nz, tx, tz, straight, margin = rr_point(s * P / P0, a, b, HOLD_OFF)
            kind = 'rest' if (k == REST_EVERY and y < CLIFF_H - 4) else 'hold'
            steps.append({'kind': kind, 'x': round(x, 3), 'z': round(z, 3), 'y': round(y, 3), 'nx': round(nx, 4), 'nz': round(nz, 4),
                          'tx': round(tx, 4), 'tz': round(tz, 4), 'straight': straight, 'seg': [round(margin[0], 3), round(margin[1], 3)], 'i': i, 's': s})
            if y >= CLIFF_H - RISE * 0.6:
                break
            if kind == 'rest':
                s += REST_ALONG / 2 + HOLD_ALONG / 2 + (PITCH - HOLD_ALONG)
                k = 0
            else:
                jit = (_hash1(i, 300 + r) - 0.5) * 0.4
                s += PITCH + jit if k + 1 < REST_EVERY else REST_ALONG / 2 + HOLD_ALONG / 2 + (PITCH - HOLD_ALONG)
                k += 1
            y = min(CLIFF_H - 0.2, y + RISE)
            i += 1
        routes.append(steps)
    return routes


ROUTES = _routes()


def plot_price(y, summit=False):
    if summit:
        return 1_000_000
    for lim, p in ((14, 0), (26, 5_000), (38, 20_000), (50, 60_000), (62, 150_000)):
        if y < lim:
            return p
    return 400_000


def _plots():
    """house plots: floating rock ledges off the straight faces, each joined to one step of a route by a stone bridge"""
    out = []
    cands = [(st['y'], r, st) for r, steps in enumerate(ROUTES) for st in steps if st['straight'] and 4.0 < st['y'] < CLIFF_H - 6]
    cands.sort(key=lambda c: (c[0], c[1]))
    last = {}
    for y, r, st in cands:
        if st['i'] - last.get(r, -99) < 4:
            continue
        u0, L = st['seg']
        lo, hi = -CLIFF_RC + 0.3 + PLOT_ALONG / 2, L + CLIFF_RC - 0.3 - PLOT_ALONG / 2
        if lo > hi:
            continue
        uc = min(hi, max(lo, u0))
        if abs(uc - u0) > 3.0:
            continue
        d = (PLOT_IN + PLOT_OUT) / 2 - HOLD_OFF
        cx, cz = st['x'] + st['nx'] * d + st['tx'] * (uc - u0), st['z'] + st['nz'] * d + st['tz'] * (uc - u0)
        corners = []
        for u in (-PLOT_ALONG / 2 - 0.3, PLOT_ALONG / 2 + 0.3):
            for v in (-(PLOT_OUT - PLOT_IN) / 2 - 0.3, (PLOT_OUT - PLOT_IN) / 2 + 0.3):
                corners.append((cx + st['tx'] * u + st['nx'] * v, cz + st['tz'] * u + st['nz'] * v))
        if not all(owned(px, pz) for px, pz in corners):
            continue
        if y < 16 and math.hypot(cx - 25, cz - 7) < 9:
            continue
        if any(math.hypot(o['x'] - cx, o['z'] - cz) < PLOT_ALONG + 0.5 and abs(o['y'] - y) < 12.0 for o in out):
            continue
        last[r] = st['i']
        st['plot'] = len(out)
        yaw = math.degrees(math.atan2(st['nx'], st['nz']))
        out.append({'x': round(cx, 2), 'z': round(cz, 2), 'y': round(y, 2), 'yaw': round(yaw, 1), 'route': r, 'step': st['i'],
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
    # the summit: four crown plots
    for dx, dz in ((-4.2, -4.6), (4.2, -4.6), (-4.2, 4.6), (4.2, 4.6)):
        yaw = 180.0 if dz < 0 else 0.0
        out.append({'id': len(out), 'x': CLIFF_C[0] + dx, 'z': CLIFF_C[1] + dz, 'y': CLIFF_H, 'yaw': yaw, 'route': -1, 'step': -1,
                    'nx': 0, 'nz': -1 if dz < 0 else 1, 'tx': 1, 'tz': 0, 'rx': CLIFF_C[0], 'rz': CLIFF_C[1], 'price': plot_price(CLIFF_H, True), 'summit': True})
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
        'cliff': {'x': CLIFF_C[0], 'z': CLIFF_C[1], 'a': CLIFF_A, 'b': CLIFF_B, 'h': CLIFF_H, 'taper': CLIFF_TAPER, 'rc': CLIFF_RC,
                  'plotIn': PLOT_IN, 'plotOut': PLOT_OUT, 'plotAlong': PLOT_ALONG,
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
