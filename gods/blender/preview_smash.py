import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender')); sys.path.insert(0, HERE)
import bpy
import common as C
import sky_layout as L
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
import json
B = json.loads(open(os.path.join(HERE, '..', 'src', 'buildings.ts')).read().split('= ', 1)[1].rsplit(' as const', 1)[0])
M = os.path.join(HERE, '..', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def place(name, pos=(0, 0, 0), yaw=0, s=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(M, name + '.glb'))
    root = bpy.data.objects.new('r_' + name, None); sc.collection.objects.link(root)
    for o in bpy.data.objects:
        if o not in before and o.parent is None and o is not root: o.parent = root
        if o not in before and 'collider' in o.name: o.hide_render = True
    root.location = C.to_b(pos); root.rotation_euler = (0, 0, math.radians(yaw)); root.scale = (s, s, s)
for n in ('plaza', 'walls', 'walls_hi', 'castle'): place(n)
for o in bpy.data.objects:
    if o.name.startswith('wall'):
        o.visible_shadow = False
if os.environ.get('PORTAL'):
    px, pz = L.SPAWN[0] - 6, L.SPAWN[1] - 4
    yaw = math.degrees(math.atan2(L.SPAWN[0] - px, L.SPAWN[1] - pz)) + 180
    place('worm_a', (px, 0, pz), -yaw); place('worm_swirl', (px, 0.2 + 1.75, pz), -yaw)
t = int(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else 0
y = float(sys.argv[sys.argv.index('--') + 2]) if '--' in sys.argv else 6.0
for k, h in enumerate(B[t]['floors']):
    place(f'b{t}_{k}', (L.ARENA[0], y, L.ARENA[1])); y += h
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = tuple(map(float, os.environ.get('SKYC', '0.5,0.7,1.0').split(','))) + (1,); w.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ.get('SKY', '0.8'))
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = float(os.environ.get('SUNE', '4')); sc.collection.objects.link(sun); sun.rotation_euler = (0.6, 0.2, 2.2)
for i, p in enumerate(filter(None, os.environ.get('PLIGHTS', '').split(';'))):
    x, y, z, e = map(float, p.split(','))
    lo = bpy.data.objects.new(f'pl{i}', bpy.data.lights.new(f'pl{i}', 'POINT')); lo.data.energy = e; lo.data.color = (1.0, 0.82, 0.6); lo.data.shadow_soft_size = 0.5
    sc.collection.objects.link(lo); lo.location = C.to_b((x, y, z))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 18
from mathutils import Vector
eye, look = tuple(map(float, os.environ.get('EYE','48,2,-16').split(','))), tuple(map(float, os.environ.get('LOOK','48,16,0').split(',')))
cam.location = Vector(C.to_b(eye)); cam.rotation_euler = (Vector(C.to_b(look)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '24')); sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ.get('RES', '900x560').split('x'))
cam.data.lens = float(os.environ.get('LENS', '18'))
sc.render.filepath = os.environ.get('OUT') or os.path.join(HERE, f'smash_{t}.png'); bpy.ops.render.render(write_still=True)
