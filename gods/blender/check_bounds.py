import math
"""Every mesh, placed as the scene places it, must sit inside the estate: its bounding box corners inside owned parcels
(strict: all four xz corners) and below the height limit. python3 gods/blender/check_bounds.py"""
import os, sys, math
import bpy
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
import layout as L
from common import to_b

MODELS = os.path.join(HERE, '..', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True)
cache = {}
bad = []
checked = 0


def load(name):
    if name in cache:
        return cache[name]
    before = set(bpy.data.objects)
    path = os.path.join(MODELS, name + ('.gltf' if name.startswith('tower/') else '.glb'))
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    pts = []
    for o in objs:
        mw = o.matrix_world
        pts.append([tuple(mw @ v.co) for v in o.data.vertices])
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o)
    cache[name] = pts
    return pts


def dcl(p):  # blender → DCL
    return (-p[0], p[2], -p[1])


def check(name, pos=(0, 0, 0), yaw=0.0, pitch=0.0, scale=(1, 1, 1), tag=''):
    global checked
    rot = Euler((math.radians(pitch), math.radians(yaw), 0), 'YXZ')  # DCL: yaw about y, then pitch about local x
    R = rot.to_matrix()
    for mesh in load(name):
        xs, ys, zs = [], [], []
        for p in mesh:
            x, y, z = dcl(p)
            v = R @ Vector((x * scale[0], y * scale[1], z * scale[2]))
            xs.append(v.x + pos[0])
            ys.append(v.y + pos[1])
            zs.append(v.z + pos[2])
        x0, x1, y1, z0, z1 = min(xs), max(xs), max(ys), min(zs), max(zs)
        checked += 1
        ok = all(L.owned(x, z) for x in (x0 + 1e-4, x1 - 1e-4) for z in (z0 + 1e-4, z1 - 1e-4)) and y1 <= L.MAX_H and min(ys) > -60
        if not ok:
            bad.append(f'{name}{tag}: x {x0:.2f}..{x1:.2f} z {z0:.2f}..{z1:.2f} top {y1:.1f}')


check('terrain')
check('crags')
check('podium')
check('god_body')
neck = (L.GOD[0], 47.0, L.GOD[1] - 1.5)
for yw in (-50, 0, 50):
    for pt in (-40 * 0.85, 0, 6 * 0.85, -6):
        for m in ('god_head', 'god_eyes'):
            check(m, neck, yw, pt, tag=f'@{yw},{pt:.0f}')
for v in L.VEINS:
    check('vein', (v['x'], v['y'], v['z']), v['yaw'], tag=f"@{v['x']},{v['z']}")
    check('vein_glow', (v['x'], v['y'] + 1.3, v['z']), 0, scale=(1.25, 1.25, 1.25), tag=f"@{v['x']},{v['z']}")
check('cliff')
for r in range(len(L.ROUTES)):
    check(f'holds_{r}')
for p in L.PLOTS:
    pos = (p['x'], p['y'], p['z'])
    if not p.get('summit'):
        check('plot', pos, p['yaw'], tag=f"@{p['id']}")
        for g in (1, 2, 3):
            check(f'guard_{g}', pos, p['yaw'], tag=f"@{p['id']}")
        check('rubble', pos, p['yaw'], tag=f"@{p['id']}")
        check('sale_sign', (p['x'] + p['tx'] * 2.4 - p['nx'] * 1.9, p['y'], p['z'] + p['tz'] * 2.4 - p['nz'] * 1.9), p['yaw'], tag=f"@{p['id']}")
    for lv in (0, 5, 6, 7):
        k = L.HOUSE_SCALE
        hp_ = (p['x'] + p['nx'] * L.HOUSE_Z, p['y'], p['z'] + p['nz'] * L.HOUSE_Z)
        check(f'house_{lv}', hp_, p['yaw'], scale=(k, k, k), tag=f"@{p['id']}")
for st in (r[0] for r in L.ROUTES):
    check('lift', (st['x'] + st['nx'] * 2.5, 0.0, st['z'] + st['nz'] * 2.5), math.degrees(math.atan2(st['nx'], st['nz'])))
check('shop', (25.0, 0, 7.0), 90)
print(f'checked {checked} meshes')
if bad:
    print('OUT OF BOUNDS:')
    print('\n'.join(bad[:60]))
    sys.exit(1)
print('ALL INSIDE')
