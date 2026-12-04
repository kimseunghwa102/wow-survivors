import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
sys.path.insert(0, HERE)
import bpy
import common as C
import sky_layout as L
M = os.path.join(HERE, '..', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def place(name, pos=(0, 0, 0), yaw=0, s=1.0, pitch=0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(M, name + '.glb'))
    root = bpy.data.objects.new('r_' + name, None)
    sc.collection.objects.link(root)
    for o in bpy.data.objects:
        if o not in before and o.parent is None and o is not root:
            o.parent = root
        if o not in before and 'collider' in o.name:
            o.hide_render = True
    root.location = C.to_b(pos)
    root.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    root.scale = (s, s, s)
for n in ('sea', 'islands', 'clouds'):
    place(n)
for k, (x, y, z, yw) in enumerate([(30, 30, 30, 40), (34, 31, 26, 60), (40, 34, 14, 200), (20, 12, 40, 0)]):
    place('jet_%d' % (k % 5) if k != 2 else 'drone', (x, y, z), yw, 1.6)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.45, 0.7, 1.0, 1); bg.inputs['Strength'].default_value = 1.0
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4; sc.collection.objects.link(sun); sun.rotation_euler = (0.7, 0.2, 0.8)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 22
from mathutils import Vector
for name, eye, look in (('a', (10, 60, -40), (40, 10, 20)),):
    cam.location = Vector(C.to_b(eye))
    d = Vector(C.to_b(look)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12
    sc.render.resolution_x, sc.render.resolution_y = 1100, 640
    sc.render.filepath = os.path.join(HERE, f'sky_{name}.png')
    bpy.ops.render.render(write_still=True)
