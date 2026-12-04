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
for n in ('terrain', 'nature', 'walls'):
    place(n)
mw = bpy.data.materials.new('water'); mw.use_nodes = True
bs = mw.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (0.03, 0.22, 0.4, 1)
bs.inputs['Roughness'].default_value = 0.05
bs.inputs['Alpha'].default_value = 0.8
for (cx, cz) in L.CELLS:
    bpy.ops.mesh.primitive_plane_add(size=16, location=C.to_b((cx * 16 + 8, L.WATER_Y, cz * 16 + 8)))
    bpy.context.object.data.materials.append(mw)
for k, (x, y, z, yw) in enumerate([(40, 16, 6, 180), (44, 18, -2, 200), (8, 14, 40, 0), (10, 15, 56, 30), (30, 22, 60, 90), (36, 24, 62, 120), (66, 14, -24, 270)]):
    place('jet_%d' % (k % 5) if k not in (1, 3, 5) else 'drone', (x, y, z), yw, 0.55 if k not in (1, 3, 5) else 0.72)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.45, 0.7, 1.0, 1); bg.inputs['Strength'].default_value = 1.6
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 5; sc.collection.objects.link(sun); sun.rotation_euler = (0.6, 0.15, 2.4)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 22
from mathutils import Vector
VIEWS = {'ov': ((-20, 120, -70), (40, 0, 22)), 'v1': ((34, 9, -26), (48, 14, -6)), 'v2': ((10, 10, 54), (44, 12, 72)), 'v3': ((8, 7, 14), (8, 5, 50)), 'v4': ((56, 10, 6), (22, 8, 12)), 'v5': ((40, 22, 40), (40, 10, 70)), 'c1': ((40, 17.1, 9.4), (40, 15.5, 1)), 'c2': ((8, 15.1, 36.6), (8, 13.5, 45)), 'c3': ((26.6, 23.1, 60), (35, 21.5, 60)), 'c4': ((69.4, 15.1, -24), (61, 13.5, -24)), 'o': ((8, 30, 76), (40, 14, 44)), 'i': ((60, 20, -30), (30, 10, 4)), 'h': ((60, 66, 70), (30, 20, -10)), 'e': ((6, 40, 44), (40, 10, 70)), 'f': ((40, 30, -28), (56, 16, 10)), 'g': ((70, 24, -24), (40, 14, -4)), 'a': ((26, 34, -2), (60, 18, -24)), 'b': ((8, 22, 30), (36, 14, 68)), 'c': ((60, 30, 76), (30, 20, 52)), 'd': ((22, 12, 4), (60, 8, 26))}
for name in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else VIEWS):
    eye, look = VIEWS[name]
    cam.data.lens = 12 if name == 'o' else 22
    cam.location = Vector(C.to_b(eye))
    d = Vector(C.to_b(look)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12
    sc.render.resolution_x, sc.render.resolution_y = 880, 500
    sc.render.filepath = os.path.join(HERE, f'sky_{name}.png')
    bpy.ops.render.render(write_still=True)
