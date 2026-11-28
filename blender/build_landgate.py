"""
WOW - LAND OF THE GODS gate in the Sanctuary (where the reaper rift used to stand, x 6 z 14.4): a small golden
ring with sun rays, two obelisks and a sun crown, on marble steps; the swirl inside is models/god_portal_fx.glb
(scaled down in TS) and you walk into it like a wormhole. Centred on the origin, facing south (-z).
Run after build_godlounge.py (reuses its textures): python3 blender/build_landgate.py → models/land_gate.glb
"""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(__file__))
from fxlib import *  # noqa
from mythparts import torus, rays, disc, cone, tube  # noqa
T = os.path.join(os.path.dirname(__file__), 'textures')
M = scene()
MARBLE = M.add('lg_marble', '#FFFFFF', 0.02, 0.32, tex=os.path.join(T, 'gl_marble.jpg'), tile=2.0)
GOLD = M.add('lg_gold', '#D9A93E', 1.0, 0.2, '#5A3A00', 0.3)
GLOW = M.add('lg_goldglow', '#FFD86A', 0.0, 0.3, '#FFC13A', 6.0)
CRYS = M.add('lg_crys', '#FFE2A0', 0.1, 0.1, '#FFB52A', 4.5)
SUN = tmat(M, 'lg_sun', os.path.join(T, 'gl_sun.png'), 4.0)
B = Builder(M)
for i, r in enumerate((2.3, 1.95)):
    B.cyl(0, i * 0.16, 0, r, 0.16, MARBLE, seg=40)
    torus(B, (0, i * 0.16 + 0.16, 0), (0, 1, 0), r, 0.03, GOLD, 40, 4)
GT = 0.32
C = (0, GT + 1.85, 0)
torus(B, C, (0, 0, 1), 1.62, 0.17, GOLD, 48, 8)
torus(B, C, (0, 0, 1), 1.88, 0.05, GOLD, 48, 5)
torus(B, C, (0, 0, 1), 1.44, 0.035, GLOW, 48, 4)
rays(B, (0, C[1], 0.02), (0, 0, 1), 1.92, 2.55, 28, 0.06, GOLD, alt=0.35)
rays(B, (0, C[1], -0.02), (0, 0, -1), 1.92, 2.55, 28, 0.06, GOLD, alt=0.35)
for k in range(8):
    a = 2 * math.pi * k / 8
    B.octa(math.cos(a) * 1.62, C[1] + math.sin(a) * 1.62, -0.2, 0.06, 0.1, CRYS)
cc = (0, C[1] + 2.25, 0)
disc(B, cc, (0, 0, 1), 0.42, GOLD, 20)
rays(B, cc, (0, 0, 1), 0.42, 0.9, 14, 0.07, GOLD, alt=0.4)
rays(B, cc, (0, 0, -1), 0.42, 0.9, 14, 0.07, GOLD, alt=0.4)
B.octa(0, cc[1], -0.06, 0.2, 0.3, CRYS)
B.quad((-1.6, cc[1] - 1.6, 0.15), (1.6, cc[1] - 1.6, 0.15), (1.6, cc[1] + 1.6, 0.15), (-1.6, cc[1] + 1.6, 0.15), SUN)
for s in (-1, 1):
    tube(B, (s * 0.55, GT, 0), (s * 1.05, GT + 0.6, 0), 0.14, 0.1, GOLD, 8)
    ox = s * 2.55
    B.box(ox, GT + 0.15, 0, 0.8, 0.3, 0.8, MARBLE)
    B.cyl(ox, GT + 0.3, 0, 0.3, 4.2, MARBLE, seg=4, r_top=0.18)
    for h in (1.0, 2.4, 3.7):
        B.cyl(ox, GT + 0.3 + h, 0, 0.29 - h * 0.027, 0.07, GOLD, seg=4, r_top=0.285 - h * 0.027)
    cone(B, (ox, GT + 4.5, 0), (ox, GT + 5.2, 0), 0.2, GOLD, 4)
    B.octa(ox, GT + 5.65, 0, 0.15, 0.28, CRYS)
    tube(B, (ox - s * 0.2, GT + 3.2, 0), (s * 1.9, C[1] + 0.5, 0), 0.04, 0.03, GOLD, 5)
B.emit('land_gate')
finish('land_gate')
print('LANDGATE', json.dumps(REPORT))
