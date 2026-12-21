import sys; sys.path.insert(0, '.')
import math
import numpy as np
import manifold3d as m
from penguin14 import *
import art14 as AR, shot13, overhang12 as O
from PIL import Image, ImageDraw, ImageFont

def vol(a, b): return (a ^ b).volume()
bellyT = belly.translate((0, 0, Z_OUT))

def dome_lobe(cs, z0, z1, r_front=3.8, r_back=3.2, n=10):
    """Smoothly rounded 3D pillow from z0 (bed-facing front) to z1 (body-facing back).
    Front taper stays <= ~50 deg for clean support-free printing front-down."""
    zs_f = np.linspace(0.0, 1.0, n)
    zs_b = np.linspace(0.0, 1.0, n)
    prof = []
    # Front dome: z0 -> z0 + r_front (gently expanding, flat contact pad at z0)
    # Use a smooth curve with max overhang ~48 deg and solid bed-contact pad
    for t in zs_f:
        z = z0 + r_front * t
        ins = r_front * 0.74 * (1.0 - math.sin(t * math.pi / 2.0)) ** 0.80
        prof.append((ins, z))
    # Mid slight bulge / transition
    z_mid0 = z0 + r_front
    z_mid1 = z1 - r_back
    if z_mid1 > z_mid0 + 0.3:
        prof.append((0.0, (z_mid0 + z_mid1) * 0.5))
    # Back dome: z1 - r_back -> z1 (tapers inward—zero overhang when printing front-down)
    for t in zs_b[1:]:
        z = (z1 - r_back) + r_back * t
        ins = r_back * 0.92 * (1.0 - math.cos(t * math.pi / 2.0)) ** 0.9
        prof.append((ins, z))
    slices = []
    for ins, z in prof:
        c = cs.offset(-ins, RND) if ins > 1e-4 else cs
        if not c.is_empty():
            slices.append(solid(c, 0.04, z))
    return m.Manifold.batch_hull(slices)

def make_3toe_cap(side=1):
    # Build foot in its own local frame, then tilt outward by 18 deg (left tilts left, right tilts right)
    tilt = -18.0 * side

    def capsule(x0, y0, x1, y1, r0, r1):
        return (circ(x0, y0, r0, 32) + circ(x1, y1, r1, 32)).hull()

    # Plump rounded heel pad
    heel_cs = (circ(0, -1.6, 5.8, 36) + circ(-4.0, -1.1, 4.4, 36) + circ(4.0, -1.1, 4.4, 36)).hull()
    # Three plush fanning toes (slightly curved/tapered tips)
    t_mid_cs = capsule(0.0, -0.8, 0.2 * side, 6.2, 4.1, 3.2)
    t_in_cs  = capsule(-3.2 * side, -1.0, -7.2 * side, 3.8, 3.8, 2.9)
    t_out_cs = capsule(3.2 * side, -1.0, 7.6 * side, 3.6, 3.8, 2.9)
    # Soft webbing between heel and toes
    web_cs = (circ(-3.4 * side, 1.0, 3.0, 28) + circ(3.4 * side, 1.0, 3.0, 28) + circ(0, 2.0, 3.2, 28)).hull()

    # Each lobe gets a deep 3D rounded dome (front z=-11.8 on bed, curving smoothly back to z=-0.04)
    heel_3d = dome_lobe(heel_cs.rotate(tilt),  -11.8, -0.04, r_front=4.4, r_back=4.0, n=16)
    web_3d  = dome_lobe(web_cs.rotate(tilt),   -11.8, -0.2,  r_front=4.0, r_back=3.8, n=14)
    t_mid   = dome_lobe(t_mid_cs.rotate(tilt), -11.8, -0.4,  r_front=3.8, r_back=3.8, n=16)
    t_in    = dome_lobe(t_in_cs.rotate(tilt),  -11.8, -0.6,  r_front=3.5, r_back=3.6, n=16)
    t_out   = dome_lobe(t_out_cs.rotate(tilt), -11.8, -0.6,  r_front=3.5, r_back=3.6, n=16)

    foot_body = (heel_3d + web_3d + t_mid + t_in + t_out).translate((0.5 * side, -0.3, 0))

    # Slim hidden back collar centered on the 14 x 7.3 mm socket window so it seals cleanly at the face
    collar_cs = R(15.6, 8.8, 1.8, 0, 0, 28)
    collar_3d = dome_lobe(collar_cs, -5.5, -0.04, r_front=2.4, r_back=0.45, n=8)

    cap = foot_body + collar_3d
    return cap ^ prism(rect(-25, -25, 25, 25), -11.8, 0.0)

def push_foot3(lip, side=1):
    arm = across([(3.5, -.4), (6.15, -.4), (5.75, 1.1), (5.75, 10.7), (lip, 11.7), (lip, 12.1), (5.28, 13.8), (4.1, 13.8), (4.1, 1.1)], 6)
    return make_3toe_cap(side) + arm + arm.mirror((1, 0, 0))

fL, fR = push_foot3(6.38, -1), push_foot3(6.38, 1)
gL, gR = push_foot3(6.20, -1), push_foot3(6.20, 1)
boots3 = from_front(fL, -1) + from_front(fR, 1)

# Full fit & clearance checks
print('boots x face:', vol(boots3, face))
print('boots x tray:', vol(boots3, tray))
print('boots x belly:', vol(boots3, bellyT))
print('detent engage:', vol(boots3.translate((0, 0, 1.5)), tray))
print('y_min:', boots3.bounding_box()[1], 'y_max:', boots3.bounding_box()[4])
win = prism(foot_windows, Z_OUT + 0.15, Z_OUT + 0.6)
print('uncovered socket:', (win - boots3).volume())

assert vol(boots3, face) < 1e-5, 'boots x face'
assert vol(boots3, tray) < 1e-5, 'boots x tray'
assert vol(boots3, bellyT) < 1e-5, 'boots x belly'
assert vol(boots3.translate((0, 0, 1.5)), tray) > 0.2, 'detent engage'
assert boots3.bounding_box()[1] > -54.8, ('too low', boots3.bounding_box()[1])
assert (win - boots3).volume() < 1e-4, ('uncovered socket', (win - boots3).volume())

# Export print-ready STLs (flat front down at z=0, tabs pointing up)
feet_stl = fL.translate((-15.7, 0, 11.8)) + fR.translate((15.7, 0, 11.8))
gentle_stl = gL.translate((-15.7, 0, 11.8)) + gR.translate((15.7, 0, 11.8))
assert len(mesh(feet_stl).split(only_watertight=False)) == 2
isl, spans = O.check('6-Feet-3toe', feet_stl, 0.16)
print('Overhang check: islands =', len(isl), 'spans =', len(spans))
assert len(isl) == 0 and len(spans) == 0

mesh(feet_stl).export('/home/user/workspace/Winter-Penguin-v14/6-Feet-3toe.stl')
mesh(gentle_stl).export('/home/user/workspace/Winter-Penguin-v14/Optional-gentle-feet-3toe.stl')
print('Exported 6-Feet-3toe.stl:', [round(v, 2) for v in mesh(feet_stl).extents], 'bed area:', round(feet_stl.slice(0.05).area(), 1))

# Render clean preview (front, three-quarter, side)
A1, A2, A3, A4 = '#f2a91d', '#969a9e', '#f5f5f2', '#232528'
pp = []
for n, p, c in AR.parts():
    if n == 'Foot -1': p, c = from_front(fL, -1), A1
    elif n == 'Foot 1': p, c = from_front(fR, 1), A1
    elif n in ('Tray', 'Face', 'Battery door', 'Port lid', 'Eyes'): c = A4
    elif n in ('Belly', 'Mask'): c = A3
    elif n in ('Beak', 'Cheeks', 'SELECT'): c = A1
    elif n in ('LEFT', 'UP', 'DOWN', 'RIGHT'): c = A2
    elif n == 'RST': c = A4
    elif n.endswith(' label'): c = A3 if n.startswith('RST') else A4
    pp.append((n, p, c))

ms = AR.meshes(pp)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
def lbl(im, t, s):
    out = Image.new('RGB', (im.size[0], im.size[1] + 80), shot13.BG)
    out.paste(im, (0, 80))
    d = ImageDraw.Draw(out)
    d.text((24, 14), t, fill='#1e293b', font=ImageFont.truetype(F + '-Bold.ttf', 28))
    d.text((24, 50), s, fill='#475569', font=ImageFont.truetype(F + '.ttf', 19))
    return out

im1 = lbl(shot13.shot(ms, 0, 10, w=850, h=800), 'Front — Tilted 3-Toe Feet', '18° outward tilt, rounded 3D toes')
im2 = lbl(shot13.shot(ms, 30, 14, w=850, h=800), 'Three-Quarter View', 'Pillowy 3D rounding; same Plate 1 sockets')
im3 = lbl(shot13.shot(ms, 90, 6, w=850, h=800), 'Side Profile', 'Smoothly domed front & back; zero supports')
shot13.sheet([im1, im2, im3], 3).save('/home/user/workspace/Winter-Penguin-v14-3Toe-Feet.png')
print('ALL OK')
