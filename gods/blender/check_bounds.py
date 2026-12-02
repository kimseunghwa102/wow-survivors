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
tx, tz = L.TOWER
for f in range(L.FLOORS):
    r = L.STOREY_R[f // 10]
    check(f'tower/t10_{f % 10}', (tx, L.PODIUM_H + f * L.FLOOR_H, tz), (f // 10) * 11.25, scale=(r, L.FLOOR_H, r), tag=f'@{f}')
    check('scaffold', (tx, L.PODIUM_H + f * L.FLOOR_H, tz), 0, scale=(r, L.FLOOR_H * 1.15, r), tag=f'@{f}')
r = L.STOREY_R[10] * 0.9
check('crown', (tx, L.PODIUM_H + 110 * L.FLOOR_H, tz), 0, scale=(r, r, r))
for (x, y, z) in L.CHESTS:
    check('chest', (x, y, z), (x * 37) % 360, tag=f'@{x},{z}')
check('shop', (25.0, 0, 7.0), 90)
for f in range(L.FLOORS):
    check(f'ramp_{f // 10:02d}', (tx, L.PODIUM_H + f * L.FLOOR_H, tz), f * 36, tag=f'@{f}')
for fl in (0, 55, 109, 110):
    r = L.STOREY_R[min(10, fl // 10)]
    y = L.PODIUM_H + fl * L.FLOOR_H
    check('altar', (tx, y + 0.02, tz), 0, scale=(r, 1, r), tag=f'@{fl}')
    check('fx_ring', (tx, y + 0.08, tz), 0, scale=(1.4, 1, 1.4), tag=f'@{fl}')
    for yw in (0, 45, 90):
        check('arrow', (tx, min(y + 5, 84) + 0.4, tz), yw, scale=(2.2, 2.2, 2.2), tag=f'@{fl}')
for v in L.VEINS:
    for yw in (0, 45):
        check('arrow', (v['x'], v['y'] + 4.6, v['z']), yw, scale=(1.2, 1.2, 1.2), tag=f"@{v['x']},{v['z']}")
print(f'checked {checked} meshes')
if bad:
    print('OUT OF BOUNDS:')
    print('\n'.join(bad[:60]))
    sys.exit(1)
print('ALL INSIDE')
