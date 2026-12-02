"""no mesh (god, terrain, crags, trees, other pillars, holds of other routes) may poke into a house volume"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
import bpy
import layout as L
from common import to_b
MODELS = os.path.join(HERE, '..', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True)
pts = {}
for name in ('god_body', 'terrain', 'crags', 'trees', 'cliff', 'holds'):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + '.glb'))
    for o in bpy.data.objects:
        if o in before or o.type != 'MESH':
            continue
        mw = o.matrix_world
        P = []
        for v in o.data.vertices:
            w = mw @ v.co
            P.append((w.x, w.z, -w.y))  # blender → DCL (x, y, z)
        pts.setdefault(name, []).append((o.name, P))
bad = []
for p in L.PLOTS:
    hu, hv = (3.9, 4.3) if p.get('summit') else (L.PLOT_ALONG / 2, (L.PLOT_OUT - L.PLOT_IN) / 2)
    y0, y1 = p['y'] + 0.25, p['y'] + 8.5
    for name, objs in pts.items():
        for oname, P in objs:
            if name == 'cliff' and oname.startswith(f"pillar{p['pillar']}"):
                continue
            n = 0
            for (x, y, z) in P:
                if not (y0 < y < y1):
                    continue
                dx, dz = x - p['x'], z - p['z']
                u = dx * p['tx'] + dz * p['tz']
                v = dx * p['nx'] + dz * p['nz']
                if abs(u) < hu - 0.2 and abs(v) < hv - 0.2:
                    n += 1
            if n:
                bad.append((p['id'], name, oname, n))
for b in bad:
    print('CLASH', b)
print('plots checked', len(L.PLOTS), 'clashes', len(bad))
