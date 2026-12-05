"""The ninja puppet that stands in for every avatar at WOW Building Breaker: a low-poly shinobi (1.75 m, faces +z)
made of rigid parts on pivots, with clips Idle / Run (the Naruto run: leaning forward, arms swept back) / Jump / Slash.
One file per sword tier (the sword is in the right hand): models/ninja_{k}.glb.
Run: python3 gods/blender/build_ninja.py"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_smash as S  # noqa: E402  (sets up paths, materials, sword models)
import bpy  # noqa: E402
from common import Builder, Mats, export, tri_count, to_b  # noqa: E402

OUT = os.path.join(S.GODS, 'models')


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24
    return Mats()


def pivot(name, at, objs, par=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = to_b(at)
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = e
        o.matrix_parent_inverse = e.matrix_world.inverted()
    if par is not None:
        e.parent = par
        e.matrix_parent_inverse = par.matrix_world.inverted()
    bpy.context.view_layer.update()
    e['rest'] = list(e.location)
    return e


def krot(o, frames):
    o.rotation_mode = 'XYZ'
    for f, (x, y, z) in frames:
        o.rotation_euler = (math.radians(x), -math.radians(z), math.radians(y))
        o.keyframe_insert('rotation_euler', frame=f)


def kloc(o, frames):
    base = o['rest']
    for f, (dx, dy, dz) in frames:
        o.location = (base[0] - dx, base[1] - dz, base[2] + dy)
        o.keyframe_insert('location', frame=f)


def bake(name, objs):
    for o in objs:
        ad = o.animation_data
        if ad and ad.action:
            tr = ad.nla_tracks.new()
            tr.name = name
            st = tr.strips.new(name, int(ad.action.frame_range[0]), ad.action)
            st.name = name
            ad.action = None
        o.rotation_euler = (0, 0, 0)
        o.location = o['rest']


def limb(B, p0, p1, r0, r1, m, seg=7):
    S.limb(B, p0, p1, r0, r1, m, seg)


def build(k):
    M = fresh()
    M.add('gi', '#1E2438', rough=0.85)
    M.add('gi2', '#2C3550', rough=0.85)
    M.add('wrapg', '#3A3A40', rough=0.9)
    M.add('skin', '#E8B996', rough=0.7)
    M.add('plate', '#B8C0CC', metal=0.9, rough=0.3)
    M.add('band', '#C8202A', rough=0.7)
    M.add('belt', '#8A1A22', rough=0.7)
    M.add('eye', '#141418', rough=0.4)
    M.add('sole', '#141418', rough=0.9)
    name, col, glow, ln, wd, curve, guard, style = S.SWORDS[k]
    metal = style not in ('wood',)
    M.add('blade', col, metal=0.9 if metal and not glow else 0.3, rough=0.22 if metal else 0.7, emit=glow, strength=3.5 if glow else 0)
    M.add('guard', guard, metal=0.8, rough=0.35)
    M.add('wrap', '#2A1E3A' if k else '#6A4A2A', rough=0.85)
    M.add('glowgem', '#FFF4C0', emit='#FFD040', strength=8)

    HIP = 0.95
    SHO = 1.42
    # torso (from the hips up), belt, a short skirt of the gi
    b = Builder(M)
    limb(b, (0, HIP - 0.05, 0), (0, SHO + 0.02, 0), 0.17, 0.2, 'gi', 8)
    b.box(0, SHO - 0.02, 0, 0.46, 0.14, 0.24, 'gi')
    b.box(0, HIP + 0.04, 0, 0.36, 0.1, 0.24, 'belt')
    b.box(0, HIP - 0.08, 0.0, 0.38, 0.18, 0.26, 'gi2')
    b.box(0, SHO - 0.2, 0.12, 0.05, 0.3, 0.02, 'gi2')        # the gi's crossed lapel
    torso_o = b.emit('torso')
    # head: hood, face band with eyes, a steel forehead plate on a red band with two trailing tails
    b = Builder(M)
    hy = SHO + 0.27
    b.sphere(0, hy, 0, 0.13, 'gi', lon=10, lat=7, ry=0.15)
    b.box(0, hy + 0.01, 0.105, 0.2, 0.07, 0.05, 'skin')
    for sx in (-0.045, 0.045):
        b.box(sx, hy + 0.015, 0.132, 0.035, 0.018, 0.01, 'eye')
    b.box(0, hy + 0.085, 0.0, 0.27, 0.05, 0.28, 'band')
    b.box(0, hy + 0.085, 0.135, 0.13, 0.055, 0.02, 'plate')
    for sx, tz in ((-0.03, -0.42), (0.04, -0.36)):
        limb(b, (sx, hy + 0.08, -0.13), (sx * 3, hy - 0.05, tz), 0.025, 0.015, 'band', 4)
    b.box(0, SHO + 0.1, 0, 0.12, 0.08, 0.12, 'gi2')            # neck
    head_o = b.emit('head')

    def arm(side):
        sx = 0.25 * side
        bu = Builder(M)
        limb(bu, (sx, SHO, 0), (sx * 1.04, SHO - 0.28, 0), 0.06, 0.052, 'gi', 6)
        up = bu.emit(f'upper_{side}')
        bf = Builder(M)
        limb(bf, (sx * 1.04, SHO - 0.28, 0), (sx * 1.04, SHO - 0.52, 0.02), 0.05, 0.042, 'wrapg', 6)
        bf.sphere(sx * 1.04, SHO - 0.57, 0.03, 0.05, 'wrapg', lon=6, lat=4)
        fo = bf.emit(f'fore_{side}')
        return up, fo
    up_r, fo_r = arm(-1)        # the sword arm (DCL +x is the avatar's left, -x its right)
    up_l, fo_l = arm(1)

    def leg(side):
        sx = 0.1 * side
        bt = Builder(M)
        limb(bt, (sx, HIP, 0), (sx, HIP - 0.45, 0.01), 0.085, 0.065, 'gi2', 7)
        th = bt.emit(f'thigh_{side}')
        bs = Builder(M)
        limb(bs, (sx, HIP - 0.45, 0.01), (sx, 0.08, 0), 0.06, 0.05, 'wrapg', 7)
        bs.box(sx, 0.04, 0.05, 0.1, 0.08, 0.24, 'sole')
        sh = bs.emit(f'shin_{side}')
        return th, sh
    th_r, sh_r = leg(-1)
    th_l, sh_l = leg(1)

    # the sword, pointing forward out of the right fist
    bw = Builder(M)
    S.sword_model(bw, k)
    sword_o = bw.emit('sword')

    root = pivot('ninja', (0, 0, 0), [])
    hips = pivot('hips', (0, HIP, 0), torso_o, root)
    head = pivot('neck', (0, SHO + 0.1, 0), head_o, hips)
    sh_rp = pivot('shoulder_r', (-0.25, SHO, 0), up_r, hips)
    el_r = pivot('elbow_r', (-0.26, SHO - 0.28, 0), fo_r, sh_rp)
    sh_lp = pivot('shoulder_l', (0.25, SHO, 0), up_l, hips)
    el_l = pivot('elbow_l', (0.26, SHO - 0.28, 0), fo_l, sh_lp)
    hip_r = pivot('hip_r', (-0.1, HIP, 0), th_r, root)
    kn_r = pivot('knee_r', (-0.1, HIP - 0.45, 0.01), sh_r, hip_r)
    hip_l = pivot('hip_l', (0.1, HIP, 0), th_l, root)
    kn_l = pivot('knee_l', (0.1, HIP - 0.45, 0.01), sh_l, hip_l)
    # the sword mount at the right fist: blade +y turned to point forward (+z)
    mount = bpy.data.objects.new('grip', None)
    bpy.context.scene.collection.objects.link(mount)
    mount.parent = el_r
    mount.location = to_b((-0.26 - (-0.26), (SHO - 0.57) - (SHO - 0.28), 0.03))
    mount.rotation_mode = 'XYZ'
    mount.rotation_euler = (math.radians(80), 0, 0)
    sc = 1.0 if ln < 1.3 else 0.85
    mount.scale = (sc, sc, sc)
    for o in sword_o:
        o.parent = mount
        o.matrix_parent_inverse.identity()
    bpy.context.view_layer.update()

    anim = [hips, head, sh_rp, el_r, sh_lp, el_l, hip_r, kn_r, hip_l, kn_l]

    def clip(nm, fn):
        fn()
        if os.environ.get('NJDEBUG'):
            for f in (1, 9):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                def d(o):
                    w = o.matrix_world.translation
                    return (round(-w.x, 2), round(w.z, 2), round(-w.y, 2))
                print(nm, f, 'grip', d(mount), 'head', d(head), 'knee_r', d(kn_r), 'elbow_l', d(el_l))
        bake(nm, anim)

    def idle():
        kloc(hips, [(1, (0, 0, 0)), (24, (0, -0.02, 0)), (48, (0, 0, 0))])
        krot(hips, [(1, (4, 0, 0)), (24, (5, 0, 0)), (48, (4, 0, 0))])
        krot(head, [(1, (-4, 0, 0)), (24, (-2, 6, 0)), (48, (-4, 0, 0))])
        krot(sh_rp, [(1, (-10, 0, -8)), (24, (-12, 0, -9)), (48, (-10, 0, -8))])
        krot(el_r, [(1, (-30, 0, 0)), (48, (-30, 0, 0))])
        krot(sh_lp, [(1, (5, 0, 10)), (24, (7, 0, 11)), (48, (5, 0, 10))])
        krot(el_l, [(1, (-15, 0, 0)), (48, (-15, 0, 0))])
        krot(hip_r, [(1, (-6, 0, -4)), (48, (-6, 0, -4))])
        krot(kn_r, [(1, (10, 0, 0)), (48, (10, 0, 0))])
        krot(hip_l, [(1, (4, 0, 4)), (48, (4, 0, 4))])
        krot(kn_l, [(1, (8, 0, 0)), (48, (8, 0, 0))])

    def run():
        # the ninja run: body pitched far forward, head up, both arms swept straight back, long fast strides
        n = 16
        kloc(hips, [(1, (0, -0.06, 0)), (5, (0, 0.02, 0)), (9, (0, -0.06, 0)), (13, (0, 0.02, 0)), (17, (0, -0.06, 0))])
        krot(hips, [(1, (38, 0, 0)), (9, (40, 0, 0)), (17, (38, 0, 0))])
        krot(head, [(1, (-34, 0, 0)), (9, (-36, 0, 0)), (17, (-34, 0, 0))])
        krot(sh_rp, [(1, (48, 0, -12)), (9, (52, 0, -10)), (17, (48, 0, -12))])
        krot(el_r, [(1, (8, 0, 0)), (17, (8, 0, 0))])
        krot(sh_lp, [(1, (52, 0, 12)), (9, (48, 0, 10)), (17, (52, 0, 12))])
        krot(el_l, [(1, (8, 0, 0)), (17, (8, 0, 0))])
        krot(hip_r, [(1, (-65, 0, 0)), (9, (40, 0, 0)), (17, (-65, 0, 0))])
        krot(kn_r, [(1, (25, 0, 0)), (5, (15, 0, 0)), (9, (35, 0, 0)), (13, (100, 0, 0)), (17, (25, 0, 0))])
        krot(hip_l, [(1, (40, 0, 0)), (9, (-65, 0, 0)), (17, (40, 0, 0))])
        krot(kn_l, [(1, (35, 0, 0)), (5, (100, 0, 0)), (9, (25, 0, 0)), (13, (15, 0, 0)), (17, (35, 0, 0))])

    def jump():
        krot(hips, [(1, (10, 0, 0)), (8, (20, 0, 0)), (20, (10, 0, 0))])
        krot(head, [(1, (-10, 0, 0)), (8, (-20, 0, 0)), (20, (-10, 0, 0))])
        krot(sh_rp, [(1, (60, 0, -30)), (8, (80, 0, -35)), (20, (60, 0, -30))])
        krot(el_r, [(1, (-20, 0, 0)), (20, (-20, 0, 0))])
        krot(sh_lp, [(1, (60, 0, 30)), (8, (80, 0, 35)), (20, (60, 0, 30))])
        krot(el_l, [(1, (-20, 0, 0)), (20, (-20, 0, 0))])
        krot(hip_r, [(1, (-70, 0, 0)), (8, (-85, 0, 0)), (20, (-70, 0, 0))])
        krot(kn_r, [(1, (110, 0, 0)), (8, (125, 0, 0)), (20, (110, 0, 0))])
        krot(hip_l, [(1, (-40, 0, 0)), (8, (-55, 0, 0)), (20, (-40, 0, 0))])
        krot(kn_l, [(1, (90, 0, 0)), (8, (110, 0, 0)), (20, (90, 0, 0))])

    def slash():
        # an upward cut: the blade from low-back sweeps up over the head
        krot(hips, [(1, (5, 0, 0)), (4, (0, 30, 0)), (8, (-8, -25, 0)), (12, (5, 0, 0))])
        krot(sh_rp, [(1, (60, 0, -20)), (4, (70, 0, -40)), (7, (-150, 0, -20)), (9, (-160, 0, -10)), (12, (-10, 0, -8))])
        krot(el_r, [(1, (-10, 0, 0)), (7, (-5, 0, 0)), (12, (-30, 0, 0))])
        krot(sh_lp, [(1, (5, 0, 10)), (6, (-40, 0, 40)), (12, (5, 0, 10))])
        krot(el_l, [(1, (-15, 0, 0)), (12, (-15, 0, 0))])
        krot(head, [(1, (-5, 0, 0)), (6, (-25, 0, 0)), (12, (-5, 0, 0))])
        krot(hip_r, [(1, (-6, 0, -4)), (6, (-20, 0, -4)), (12, (-6, 0, -4))])
        krot(kn_r, [(1, (10, 0, 0)), (6, (30, 0, 0)), (12, (10, 0, 0))])
        krot(hip_l, [(1, (4, 0, 4)), (6, (15, 0, 4)), (12, (4, 0, 4))])
        krot(kn_l, [(1, (8, 0, 0)), (6, (20, 0, 0)), (12, (8, 0, 0))])

    for nm, fn in (('Idle', idle), ('Run', run), ('Jump', jump), ('Slash', slash)):
        clip(nm, fn)
    out = os.path.join(OUT, f'ninja_{k}.glb')
    export(out, animation=True)
    print(f'  ninja_{k}: tris {tri_count()} kb {os.path.getsize(out) // 1024}')


if __name__ == '__main__':
    ks = [int(a) for a in sys.argv[1:]] or list(range(len(S.SWORDS)))
    for k in ks:
        build(k)
