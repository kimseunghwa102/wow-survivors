"""every static mesh must sit inside the estate's parcels and under the height limit"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import sky_layout as L
MODELS = os.path.join(HERE, '..', 'models')
bad = 0
n = 0
for name in ('plaza', 'walls', 'walls_hi', 'castle'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + '.glb'))
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        n += 1
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        x0, x1 = min(-p.x for p in pts), max(-p.x for p in pts)
        z0, z1 = min(-p.y for p in pts), max(-p.y for p in pts)
        y1 = max(p.z for p in pts)
        ok = all(L.owned(x, z) for x in (x0 + 0.01, x1 - 0.01) for z in (z0 + 0.01, z1 - 0.01)) and y1 <= L.MAX_H
        if not ok:
            bad += 1
            print('OUT', name, o.name, round(x0, 1), round(x1, 1), round(z0, 1), round(z1, 1), round(y1, 1))
print('meshes', n, 'out', bad)
