"""Preview renders of the assembled Land of the Gods (models placed like the scene does).
python3 gods/blender/render_preview.py [floors] [tier] → gods/blender/preview_*.png"""
import os, sys, math
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
import layout as L
from common import to_b

MODELS = os.path.join(HERE, '..', 'models')
FLOORS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
TIER = int(sys.argv[2]) if len(sys.argv) > 2 else 3

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def place(name, pos=(0, 0, 0), yaw=0.0, scale=(1, 1, 1)):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ('.gltf' if name.startswith('tower/') else '.glb')))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    for o in new:
        if 'collider' in o.name:
            o.hide_render = True
    root.location = to_b(pos)
    root.rotation_euler = (0, 0, math.radians(yaw))
    root.scale = (scale[0], scale[2], scale[1])
    return root


place('terrain')
place('crags')
for v in L.VEINS:
    place('vein', (v['x'], v['y'], v['z']), v['yaw'])
place('cliff')
place('holds')
place('trees')
place('fog')
for p in L.PLOTS:
    lv = (p['id'] * 3) % 8
    k = L.HOUSE_SCALE
    hp_ = (p['x'] + p['nx'] * L.HOUSE_Z, p['y'], p['z'] + p['nz'] * L.HOUSE_Z)
    if not p.get('summit'):
        place('plot', (p['x'], p['y'], p['z']), p['yaw'])
        if p['id'] % 3 == 1:
            place('sale_sign', (p['x'] + p['tx'] * 2.4 - p['nx'] * 1.9, p['y'], p['z'] + p['tz'] * 2.4 - p['nz'] * 1.9), p['yaw'])
            continue
        if p['id'] % 5 == 0:
            place(f'guard_{1 + p["id"] % 3}', (p['x'], p['y'], p['z']), p['yaw'])
    place(f'house_{lv}', hp_, p['yaw'], (k, k, k))
for st in (r[0] for r in L.ROUTES):
    place('lift', (st['x'] + st['nx'] * 2.5, 0.0, st['z'] + st['nz'] * 2.5), __import__('math').degrees(__import__('math').atan2(st['nx'], st['nz'])))
place('god_body')
neck = (L.GOD[0], 47.0, L.GOD[1] - 1.5)
place('god_head', neck, 8)
place('god_eyes', neck, 8)
for i in range(4):
    place(f'bag_{i * 3:02d}', (8 + i * 1.6, 1.2, 9), 0)

# world: dusk gradient
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(30)
    sky.sun_rotation = math.radians(250)
except Exception:
    pass
nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 0.6
sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = 3.5
sun.color = (1.0, 0.78, 0.55)
so = bpy.data.objects.new('sun', sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(65), 0, math.radians(200))

sc.render.engine = 'CYCLES'
sc.cycles.samples = 12
sc.cycles.use_denoising = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
cam = bpy.data.cameras.new('cam')
cam.lens = 22
co = bpy.data.objects.new('cam', cam)
sc.collection.objects.link(co)
sc.camera = co


def shot(name, eye, look):
    from mathutils import Vector
    e, l = Vector(to_b(eye)), Vector(to_b(look))
    co.location = e
    co.rotation_euler = (l - e).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(HERE, f'preview_{name}.png')
    bpy.ops.render.render(write_still=True)


views = sys.argv[3].split(',') if len(sys.argv) > 3 else ['spawn', 'tower', 'god', 'aerial']
V = {
    'spawn': ((8, 1.8, 7.5), (48, 22, 0)),
    'tower': ((27, 2.0, -9), (48, 32, 6)),
    'god': ((30, 7.0, 54), (32, 42, 72)),
    'godfar': ((7, 7, 24), (34, 44, 71)),
    'quarry': ((10, 3.5, 30), (40, 30, 70)),
    'hero': ((22, 9, -12), (40, 34, 44)),
    'mine': ((24, 1.8, 6), (19, 1.2, -2)),
    'aerial': ((40, 85, -60), (34, 10, 30)),
    'cliff': ((26, 3, -4), (48, 30, 7)),
    'over': ((8, 62, 40), (46, 30, 4)),
    'valley': ((12, 3, 8), (45, 30, 10)),
    'cliffn': ((12, 30, 40), (48, 35, 7)),
    'climb': ((38, 18, -24), (46, 20, -8)),
    'top': ((22, 88, -26), (48, 72, 7)),
}
for v in views:
    shot(v, *V[v])
