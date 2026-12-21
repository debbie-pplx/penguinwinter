"""Winter Penguin enclosure v15:
1. Screwless toy-style snap-latch battery door (bottom hook tabs + top spring latch & thumb-grip notch).
2. M3 x 20 mm screw posts (POST_Z = 14.0 mm, 11 mm thread bite, 10+ mm blind clearance so screws never bottom out or fall out).
3. Magnetic interchangeable 3-toe feet (two Ø6 x 3 mm disc magnets per foot, auto-aligning, zero fragile tabs).
4. Slightly happier raised flippers (+12 deg upward lift) with the deeper, easy-fit wire port lid built in.
5. Direct multicolor AMS face (2-Face-AMS-NoGlue.3mf) with flush-inlaid eyes, blush, mask, and belly (zero gluing).
"""
import sys; sys.path.insert(0, '.')
import math, json, zipfile, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import manifold3d as m
import trimesh
from PIL import Image, ImageDraw, ImageFont

import penguin14 as P14
from penguin14 import (
    RND, rect, srect, circ, R, union, munion, solid, prism, across, mesh, steps, stackup,
    W, H, WELL_CLR, FLOOR, CAV, Z_IN, Z_OUT, FACE_T, Z_UNO_BOT, Z_UNO_TOP, Z_SH_BOT,
    USB_Y, DC_Y, USB_SILL, USB_ROOF, USB_W, CH_Y, S,
    core, base, well, body_cs, base_cs, front_inset,
    ribs_xy, pads, openings, holes, boss_cs, COLLAR, PILOT_D,
    batCS, snapCS, pocketCS, BX0, BX1, PY0, PY1, PART, ZR, ROOF_CH, SNAP,
    HEAD_D, HEAD_H, BOLT_D, SEAT, LOW, UP, BOLTS13, POST_C, POST_R, POST_F, SCREW_Y,
    usb_tun, dc_tun, strip, well_void, pocket_void, NOTCH, partition, rib_solid13, finger13,
    to_tray, from_front, belly, belly_keys, mask_keys,
)
import art12_parts as A
import shot13, overhang12 as O

OUT = Path('/home/user/workspace/Winter-Penguin-v15')
OUT.mkdir(exist_ok=True)

def vol(a, b): return (a ^ b).volume()

# ============================================================================================
# 1. HAPPIER RAISED FLIPPERS (+12 deg upward lift around shoulder pivot)
# ============================================================================================
# Rotate flipL upward (clockwise around left shoulder (-38, 8) = -12 deg in XY so tip lifts up!)
def rotate_around(cs, deg, cx, cy):
    return cs.translate((-cx, -cy)).rotate(deg).translate((cx, cy))

flipL15 = rotate_around(P14.flipL, -11.0, -38.0, 8.0) + (P14.flipL ^ rect(-65, -28.5, -36, 19.0))
# Smooth blend so the flipper still cleanly houses usb_tun & dc_tun while tipping happily upward!
flipL15 = flipL15.hull() ^ rect(-75, -29.0, -34, 34.0)
flipL15 = (flipL15 + rotate_around(P14.flipL, -12.0, -38.0, 8.0)).offset(1.5, RND).offset(-1.5, RND)
flipR15 = flipL15.mirror((1, 0))
flips15 = flipL15 + flipR15

ZFA, RB, ZFT, RT, FTOP = 7.5, 6.0, 21.0, 9.0, 30.0
def flip_inset(z):
    if z > ZFT: return RT - np.sqrt(max(0., RT * RT - (z - ZFT) ** 2))
    if z >= ZFA: return 0.
    s = ZFA - z; a = RB * np.sqrt(.5)
    return RB - np.sqrt(RB * RB - s * s) if s <= a else RB * (1 - np.sqrt(.5)) + (s - a)
def flip_cs15(z, side=flips15, extra=0.): return side.offset(-flip_inset(z) - extra, RND)

ZFL = steps(0, ZFA) + steps(ZFT, FTOP)
ZS  = steps(0, P14.G) + steps(P14.ZF, Z_IN)
body_solid15 = stackup(lambda z: body_cs(z) + base_cs(z), ZS)
def flipper_solid15(side, extra=0.): return stackup(lambda z: flip_cs15(z, side, extra), ZFL)
flipL_solid15, flipR_solid15 = flipper_solid15(flipL15), flipper_solid15(flipR15)
shell15 = body_solid15 + flipL_solid15 + flipR_solid15

# ============================================================================================
# 2. M3 x 20 mm SCREW POSTS (POST_Z = 14.0 mm -> 11 mm thread engagement, 10+ mm clearance!)
# ============================================================================================
POST_Z15 = 14.0   # down from 22.0: M3x20 (seat z=5 -> tip z=25) gets 11 mm of solid thread!
PILOT_D15 = 2.85  # clean self-tapping bite for M3 in PLA without splitting

def post_pocket15(p):
    (x, y), r, f = POST_C[p], POST_R[p] + .35, POST_F[p]
    return (prism(circ(x, y, r), POST_Z15 - .4, Z_IN + 1)
            + m.Manifold.batch_hull([solid(circ(x, y, r), .01, Z_IN - f - .2),
                                     solid(circ(x, y, r + f + .2), .01, Z_IN)]))

def post15(p):  # in face_print frame (z=0 is outside front face, z increases inward toward tray)
    (x, y), r, f = POST_C[p], POST_R[p], POST_F[p]
    h_in = Z_OUT - POST_Z15  # 24.9 mm tall post!
    body = (prism(circ(x, y, r), FACE_T - .01, h_in)
            + m.Manifold.batch_hull([solid(circ(x, y, r + f), .01, FACE_T - .01),
                                     solid(circ(x, y, r), .01, FACE_T + f)]))
    # Pilot hole stops 3.8 mm short of front exterior skin; add 1.2 mm conical lead-in at post tip
    pilot = (prism(circ(x, y, PILOT_D15 / 2), 3.8, h_in + 1)
             + m.Manifold.batch_hull([solid(circ(x, y, PILOT_D15 / 2), .01, h_in - 1.2),
                                      solid(circ(x, y, PILOT_D15 / 2 + 0.7), .01, h_in + 0.05)]))
    return body - pilot

# ============================================================================================
# 3. TOY-STYLE SCREWLESS SNAP-LATCH BATTERY DOOR (bottom hook tabs + top cantilever latch)
# ============================================================================================
DOOR_T15 = 3.2
# Battery pocket opening is pocketCS (approx x=[-22.5..26.6], y=[30.5..48.6])
# Bottom edge (y = PY0 = 30.5): two hook tabs slide into pockets in 1-Tray
# Top edge (y = PY1 = 48.6): springy cantilever latch tab with thumb-grip ridge & catch!
CX_DOOR = (BX0 + BX1) / 2.0  # ~2.05

# Bottom hook tabs on door (45-deg underside ramp from z=0.4 to z=1.6 -> ZERO overhangs, stronger hooks!)
hook_l = m.Manifold.batch_hull([
    solid(rect(CX_DOOR - 13.0, PY0 - 0.1, CX_DOOR - 6.0, PY0 + 0.5), 0.1, 0.2),
    solid(rect(CX_DOOR - 13.0, PY0 - 2.2, CX_DOOR - 6.0, PY0 + 0.5), 0.1, 2.0),
    solid(rect(CX_DOOR - 13.0, PY0 - 2.2, CX_DOOR - 6.0, PY0 + 0.5), 0.1, DOOR_T15 - 0.1),
])
hook_r = m.Manifold.batch_hull([
    solid(rect(CX_DOOR + 6.0, PY0 - 0.1, CX_DOOR + 13.0, PY0 + 0.5), 0.1, 0.2),
    solid(rect(CX_DOOR + 6.0, PY0 - 2.2, CX_DOOR + 13.0, PY0 + 0.5), 0.1, 2.0),
    solid(rect(CX_DOOR + 6.0, PY0 - 2.2, CX_DOOR + 13.0, PY0 + 0.5), 0.1, DOOR_T15 - 0.1),
])
# Matching slots in 1-Tray for bottom hook tabs (with 0.35 mm clearance)
hook_slots = (prism(rect(CX_DOOR - 13.4, PY0 - 2.7, CX_DOOR - 5.6, PY0 + 0.6), -0.1, DOOR_T15 + 0.5)
              + prism(rect(CX_DOOR + 5.6,  PY0 - 2.7, CX_DOOR + 13.4, PY0 + 0.6), -0.1, DOOR_T15 + 0.5))
# Actually keep a 0.7 mm lip on the outside of 1-Tray below the hook ramps so hooks catch cleanly!
hook_slots = (m.Manifold.batch_hull([
    solid(rect(CX_DOOR - 13.4, PY0 - 0.3, CX_DOOR - 5.6, PY0 + 0.6), 0.1, 0.0),
    solid(rect(CX_DOOR - 13.4, PY0 - 2.7, CX_DOOR - 5.6, PY0 + 0.6), 0.1, 1.8),
    solid(rect(CX_DOOR - 13.4, PY0 - 2.7, CX_DOOR - 5.6, PY0 + 0.6), 0.1, DOOR_T15 + 0.5),
]) + m.Manifold.batch_hull([
    solid(rect(CX_DOOR + 5.6, PY0 - 0.3, CX_DOOR + 13.4, PY0 + 0.6), 0.1, 0.0),
    solid(rect(CX_DOOR + 5.6, PY0 - 2.7, CX_DOOR + 13.4, PY0 + 0.6), 0.1, 1.8),
    solid(rect(CX_DOOR + 5.6, PY0 - 2.7, CX_DOOR + 13.4, PY0 + 0.6), 0.1, DOOR_T15 + 0.5),
]))

# Top cantilever spring latch on door (flexes inward slightly when pressed with thumb/fingernail)
# U-shaped flexure cutout around the top center tab (width 11 mm, length 7.5 mm)
flex_cut = (prism(rect(CX_DOOR - 7.0, PY1 - 8.0, CX_DOOR - 5.5, PY1 + 1.0), -1, DOOR_T15 + 1)
            + prism(rect(CX_DOOR + 5.5, PY1 - 8.0, CX_DOOR + 7.0, PY1 + 1.0), -1, DOOR_T15 + 1))
# Snap catch nub at top of latch tab (45-deg self-supporting ramp from z=0.8 -> z=1.9 -> z=3.2!)
catch_nub = m.Manifold.batch_hull([
    solid(rect(CX_DOOR - 4.5, PY1 - 0.3, CX_DOOR + 4.5, PY1 + 0.05), 0.1, 0.8),
    solid(rect(CX_DOOR - 4.5, PY1 - 0.3, CX_DOOR + 4.5, PY1 + 0.85), 0.1, 1.9),
    solid(rect(CX_DOOR - 4.5, PY1 - 0.3, CX_DOOR + 4.5, PY1 + 0.85), 0.1, 2.5),
    solid(rect(CX_DOOR - 4.5, PY1 - 0.3, CX_DOOR + 4.5, PY1 + 0.05), 0.1, 3.1),
])
# Thumb-grip ridges & fingernail recess on the outside (z = 0..1.1) of the latch tab
grip_grooves = munion(prism(rect(CX_DOOR - 4.2, PY1 - 2.4 - 1.6 * i, CX_DOOR + 4.2, PY1 - 1.8 - 1.6 * i), -0.2, 0.55) for i in range(3))
# Matching catch pocket & fingernail recess on 1-Tray above PY1
latch_pocket = (m.Manifold.batch_hull([
    solid(rect(CX_DOOR - 5.0, PY1 - 0.2, CX_DOOR + 5.0, PY1 + 0.35), 0.1, 0.5),
    solid(rect(CX_DOOR - 5.0, PY1 - 0.2, CX_DOOR + 5.0, PY1 + 1.25), 0.1, 1.6),
    solid(rect(CX_DOOR - 5.0, PY1 - 0.2, CX_DOOR + 5.0, PY1 + 1.25), 0.1, 3.6),
]) + m.Manifold.batch_hull([
    solid(rect(CX_DOOR - 5.5, PY1 - 0.2, CX_DOOR + 5.5, PY1 + 2.8), 0.05, -0.1),
    solid(rect(CX_DOOR - 5.0, PY1 - 0.2, CX_DOOR + 5.0, PY1 + 1.0), 0.05, 1.6),
]))

door_plate = (prism(pocketCS.offset(-0.30, RND), 0, DOOR_T15) ^ shell15)
door15 = door_plate - flex_cut - grip_grooves + hook_l + hook_r + catch_nub

# ============================================================================================
# 4. DEEPER, EASY-FIT WIRE PORT LID ON RAISED LEFT FLIPPER
# ============================================================================================
LT, XT, YA = 5.5, -55.0, -28.2
_kin15 = flipL15.offset(-LT, RND) + rect(XT, -200, 0, 200)
lidCS15 = (flipL15 - _kin15 - core.offset(1.5, RND)) ^ rect(-100, YA, 0, 100)
assert len(lidCS15.decompose()) == 1
lid_cut15 = prism(lidCS15.offset(.15, RND), USB_SILL, 40)

EXTRA_X = 14.0
def lid_ext_cs15(z):
    base_c = flip_cs15(z, flipL15) ^ lidCS15
    if base_c.is_empty(): return m.CrossSection()
    ext_zone = base_c ^ rect(-100, -27.5, -56.0, 12.0)
    if ext_zone.is_empty(): return base_c
    t = max(0.0, (z - 20.0) / 8.0)
    dx = max(0.0, EXTRA_X * (1.0 - t * t))
    if dx < 0.3: return base_c
    return (base_c + ext_zone.translate((-dx, 0))).hull() if z < 26.0 else base_c

lid_outer15 = stackup(lid_ext_cs15, steps(USB_SILL, 29.2, 0.5))
lid_shell15 = lid_outer15 ^ prism(lidCS15 + rect(-95, -28.2, -62.0, 25.0), USB_SILL, 40)

cav_base15 = lid_ext_cs15(14.0).offset(-2.2, RND) ^ rect(-82.0, -24.5, -50.0, 4.2)
roof_sl15 = [solid(cav_base15.offset(-d, RND), 0.04, 17.8 + d * 1.15)
             for d in np.linspace(0.0, 7.5, 16) if not cav_base15.offset(-d, RND).is_empty()]
open_base15 = rect(-66.0, -24.5, -50.0, 4.2) ^ lid_ext_cs15(14.0).offset(-1.8, RND)
open_sl15 = [solid(open_base15.offset(-d, RND), 0.04, 17.8 + d * 1.15)
             for d in np.linspace(0.0, 4.5, 12) if not open_base15.offset(-d, RND).is_empty()]
cavity15 = (prism(cav_base15, USB_SILL + 1.8, 17.84) + m.Manifold.batch_hull(roof_sl15)
            + prism(open_base15, USB_SILL + 1.8, 17.84) + m.Manifold.batch_hull(open_sl15))

_ring15 = (_kin15 - _kin15.offset(-6.0, RND)) ^ rect(-100, -100, -50.5, 100)
tongue_core15 = (m.Manifold.batch_boolean([usb_tun.translate((0, a, c)) for a in (-.55, .55) for c in (0, -.8)], m.OpType.Intersect)
                 ^ prism(_ring15 + lidCS15.offset(.3, RND), USB_SILL, 40)
                 ^ prism(flipL15.offset(-1.2, RND), 0, 40))
tip_taper15 = m.Manifold.batch_boolean([usb_tun.translate((0, a, c)) for a in (-1.0, 1.0) for c in (0, -1.2)], m.OpType.Intersect)
tongue15 = (tongue_core15 ^ prism(rect(-100, -100, -52.5, 100), 0, 40)) + (tongue_core15 ^ tip_taper15)
gentle_ribs15 = [(-57.0, USB_Y - USB_W / 2 + .60), (-54.5, USB_Y + USB_W / 2 - .60)]
crush15 = munion(prism(circ(x, y, .28, 12), USB_SILL, USB_SILL + 10.5) for x, y in gentle_ribs15)

# ============================================================================================
# 5. BUILD 1-TRAY (NO FOOT SOCKETS, NO DOOR EARS, DEEPER M3x20 POST POCKETS, LATCH BAY)
# ============================================================================================
def dots(pp, r): return union(circ(x, y, r) for x, y in pp)
def recess(pp):
    return (prism(dots(pp, HEAD_D / 2), -1, HEAD_H + .01)
            + munion(m.Manifold.batch_hull([solid(circ(x, y, HEAD_D / 2), .01, HEAD_H),
                                            solid(circ(x, y, BOLT_D / 2), .01, SEAT)]) for x, y in pp))

tray15 = shell15 - well_void - pocket_void - strip - usb_tun - dc_tun - lid_cut15
tray15 -= prism(finger13, Z_SH_BOT - 1.2, Z_IN + 1)
tray15 += partition + rib_solid13 + pads
tray15 -= prism(NOTCH, 24.0, Z_IN + 1)
tray15 -= recess(BOLTS13) + prism(dots(BOLTS13, BOLT_D / 2), 0, POST_Z15) + munion(post_pocket15(p) for p in BOLTS13)
# Keep snap-slot wall clean around upper-left post
tray15 -= prism(rect(UP[0][0], SCREW_Y - 2.0, BX0 - SNAP + .1, SCREW_Y + 2.0), POST_Z15 - .4, Z_IN + 1)
# Cut battery door hook slots & top snap-latch pocket
tray15 -= hook_slots + latch_pocket

# Finalize wire-fit port lid with 0.25 mm seam clearance against tray15
lid15 = ((lid_shell15 - cavity15)
         - tray15.translate((0.25, 0, 0)) - tray15.translate((0, 0.2, 0)) - tray15.translate((0, -0.2, 0))
         + tongue15 + crush15)

# ============================================================================================
# 6. MAGNETIC INTERCHANGEABLE 3-TOE FEET (TWO Ø6 x 3 mm MAGNETS PER FOOT)
# ============================================================================================
MAG_D = 6.2   # 6.0 mm magnet + 0.2 mm easy press/glue fit
MAG_H = 3.2   # 3.0 mm magnet + 0.2 mm glue allowance
MAG_DX = 4.6  # magnets at x = +/- 4.6 mm (9.2 mm center-to-center: strong anti-spin!)
FOOT_Y = -46.6
FOOT_X = 15.7

# Magnet pockets in face_print frame (z = 0 is exterior front surface; pocket goes z = 0..3.2 mm)
mag_centers_face = [(s * FOOT_X + d * MAG_DX, FOOT_Y) for s in (-1, 1) for d in (-1, 1)]
mag_pockets_face = prism(dots(mag_centers_face, MAG_D / 2), -0.2, MAG_H)
# Reinforcing boss on inside of 2-Face behind magnet pockets (z = FACE_T..5.0 mm, solid 1.8 mm backing!)
mag_bosses_face = union(R(19.0, 10.5, 4.5, s * FOOT_X, FOOT_Y, 24) for s in (-1, 1))
mag_boss_solid  = prism(mag_bosses_face, FACE_T - 0.1, MAG_H + 1.8)
# Make matching relief recess in tray15 front edge so mag_boss_solid clears tray15 with 0.0 overlap!
tray15 -= to_tray(prism(mag_bosses_face.offset(0.4, RND), FACE_T - 0.2, MAG_H + 2.3))

def dome_lobe(cs, z0, z1, r_front=3.8, r_back=3.2, n=14):
    zs_f = np.linspace(0.0, 1.0, n)
    zs_b = np.linspace(0.0, 1.0, n)
    prof = []
    for t in zs_f:
        z = z0 + r_front * t
        ins = r_front * 0.74 * (1.0 - math.sin(t * math.pi / 2.0)) ** 0.80
        prof.append((ins, z))
    z_mid0, z_mid1 = z0 + r_front, z1 - r_back
    if z_mid1 > z_mid0 + 0.3:
        prof.append((0.0, (z_mid0 + z_mid1) * 0.5))
    for t in zs_b[1:]:
        z = (z1 - r_back) + r_back * t
        ins = r_back * 0.92 * (1.0 - math.cos(t * math.pi / 2.0)) ** 0.9
        prof.append((ins, z))
    slices = [solid(cs.offset(-ins, RND) if ins > 1e-4 else cs, 0.04, z)
              for ins, z in prof if not (cs.offset(-ins, RND) if ins > 1e-4 else cs).is_empty()]
    return m.Manifold.batch_hull(slices)

def make_mag_foot(side=1):
    tilt = -18.0 * side
    def capsule(x0, y0, x1, y1, r0, r1):
        return (circ(x0, y0, r0, 32) + circ(x1, y1, r1, 32)).hull()
    heel_cs  = (circ(0, -1.6, 5.8, 36) + circ(-4.0, -1.1, 4.4, 36) + circ(4.0, -1.1, 4.4, 36)).hull()
    t_mid_cs = capsule(0.0, -0.8, 0.2 * side, 6.2, 4.1, 3.2)
    t_in_cs  = capsule(-3.2 * side, -1.0, -7.2 * side, 3.8, 3.8, 2.9)
    t_out_cs = capsule(3.2 * side, -1.0, 7.6 * side, 3.6, 3.8, 2.9)
    web_cs   = (circ(-3.4 * side, 1.0, 3.0, 28) + circ(3.4 * side, 1.0, 3.0, 28) + circ(0, 2.0, 3.2, 28)).hull()

    heel_3d = dome_lobe(heel_cs.rotate(tilt),  -11.8, -0.02, r_front=4.4, r_back=3.2, n=14)
    web_3d  = dome_lobe(web_cs.rotate(tilt),   -11.8, -0.2,  r_front=4.0, r_back=3.2, n=12)
    t_mid   = dome_lobe(t_mid_cs.rotate(tilt), -11.8, -0.4,  r_front=3.8, r_back=3.4, n=14)
    t_in    = dome_lobe(t_in_cs.rotate(tilt),  -11.8, -0.6,  r_front=3.5, r_back=3.4, n=14)
    t_out   = dome_lobe(t_out_cs.rotate(tilt), -11.8, -0.6,  r_front=3.5, r_back=3.4, n=14)
    foot_body = (heel_3d + web_3d + t_mid + t_in + t_out).translate((0.5 * side, -0.3, 0))
    # Flat magnetic backing pad right at z = -4.0..0 so both Ø6x3 magnets sit cleanly flush at z = 0!
    back_pad = dome_lobe(R(17.2, 9.2, 3.5, 0, 0, 28), -5.0, 0.0, r_front=1.8, r_back=0.1, n=8)
    cap = (foot_body + back_pad) ^ prism(rect(-25, -25, 25, 25), -11.8, 0.0)
    # Cut two Ø6.2 x 3.2 mm magnet pockets into the flat back (z = -3.2..0.2)
    mag_cuts = prism(circ(-MAG_DX, 0, MAG_D / 2, 28) + circ(MAG_DX, 0, MAG_D / 2, 28), -MAG_H, 0.2)
    return cap - mag_cuts

fL15, fR15 = make_mag_foot(-1), make_mag_foot(1)
feet15_assembled = from_front(fL15, -1) + from_front(fR15, 1)
# Print magnetic feet FLAT BACK DOWN? Or FRONT DOWN?
# Wait: FRONT DOWN at z=0 puts the magnet pockets facing UP at the top (z = 8.6..11.8) -> ZERO overhangs,
# AND the magnet pockets are open at the top so magnets drop right in!
feet15_stl = fL15.translate((-15.7, 0, 11.8)) + fR15.translate((15.7, 0, 11.8))

# ============================================================================================
# 7. 2-FACE + DIRECT MULTICOLOR AMS FACE (ZERO GLUING FOR MASK, EYES, CHEEKS, BELLY!)
# ============================================================================================
def face_cs(zt): return core.offset(-front_inset(zt), RND) + base.offset(-max(0., zt - (Z_OUT - 1.2)), RND)
plate15 = stackup(lambda zp: face_cs(Z_OUT - zp), steps(0, FACE_T))
face_base = plate15 - prism(openings.offset(.4, RND), -1, .4) - prism(openings, -1, FACE_T + 1)
face_base += prism(boss_cs - holes, FACE_T - .01, FACE_T + COLLAR) + munion(post15(p) for p in BOLTS13)
face_base += mag_boss_solid
face_base -= mag_pockets_face
# Keep beak snap slots so 6B-Snap-beak or Optional-glue-beak works cleanly!
beak_slots = P14.slots
face_base -= prism(beak_slots, -.1, 2.9) + prism(beak_slots.offset(.62), .65, 2.85)

# Standard single-color 2-Face.stl (with alignment key holes if printing separate trim)
face15_single = face_base - prism(mask_keys + belly_keys, -.5, 3.5)
face15 = to_tray(face15_single)

# DIRECT MULTICOLOR AMS FACE (2-Face-AMS-NoGlue.3mf):
# Inlaid 1.2 mm deep (7–8 layers at 0.16 mm) flush into z = 0..1.2 of face_print!
# Prints FACE-DOWN on Textured PEI -> glass-smooth flush multicolor eyes, cheeks, mask, and belly!
INLAY_T = 1.20
# 2D regions in face_print coordinates (x, y)
eyes_2d   = A.eyes.slice(0.1)
cheeks_2d = A.cheeks.slice(0.1)
mask_2d   = (P14.E(16, 14, -14, 35) + P14.E(16, 14, 14, 35)) - eyes_2d - cheeks_2d - A.beakCS.translate((0, 33)).offset(-0.2, RND)
belly_2d  = (P14.foot_b - openings)  # white belly outline minus LCD & button holes!

# Build clean non-overlapping flush-inlaid bodies in face_print frame (z = 0 on print bed)
inlay_eyes   = prism(eyes_2d,   0.0, INLAY_T) ^ plate15
inlay_cheeks = prism(cheeks_2d, 0.0, INLAY_T) ^ plate15
inlay_mask   = prism(mask_2d,   0.0, INLAY_T) ^ plate15 - inlay_eyes - inlay_cheeks
inlay_belly  = (prism(belly_2d, 0.0, INLAY_T) ^ plate15) - prism(openings.offset(.4, RND), -1, .4) - prism(openings, -1, FACE_T + 1)

# Black face body has those exact flush regions subtracted (0.0 mm overlap for clean AMS slicing!)
ams_black_body = face_base - inlay_mask - inlay_cheeks - inlay_belly  # eyes stay black!
# Merge eyes into black body so Bambu Studio prints black body + black eyes together seamlessly!
ams_black = ams_black_body + inlay_eyes
ams_white = inlay_mask + inlay_belly
ams_orange = inlay_cheeks

# Verify ZERO overlap between AMS color bodies!
assert vol(ams_black, ams_white) < 1e-4, ('ams black x white', vol(ams_black, ams_white))
assert vol(ams_black, ams_orange) < 1e-4, ('ams black x orange', vol(ams_black, ams_orange))
assert vol(ams_white, ams_orange) < 1e-4, ('ams white x orange', vol(ams_white, ams_orange))

# Keep only the single main watertight body of tray15 (strip any sub-mm boolean slivers)
tray15 = max(tray15.decompose(), key=lambda c: c.volume())

# ============================================================================================
# 8. FIT & OVERHANG VERIFICATION
# ============================================================================================
print('tray15 x face15:', round(vol(tray15, face15), 5))
print('tray15 x door15:', round(vol(tray15, door15), 5))
print('tray15 x lid15 :', round(vol(tray15, lid15), 5))
print('feet15 x face15:', round(vol(feet15_assembled, face15), 5))
print('feet15 x tray15:', round(vol(feet15_assembled, tray15), 5))
print('feet15 y_min   :', round(feet15_assembled.bounding_box()[1], 2))

assert vol(tray15, face15) < 1e-4, 'tray x face'
assert vol(tray15, door15) < 1e-3, 'tray x door'
assert vol(tray15, lid15)  < 0.2,  'tray x lid'
assert vol(feet15_assembled, face15) < 1e-4, 'feet x face'
assert vol(feet15_assembled, tray15) < 1e-4, 'feet x tray'
assert feet15_assembled.bounding_box()[1] > -54.8, 'feet too low'

# Print-oriented parts & overhang checks
door15_stl = door15  # exterior down at z = 0, hooks & catch pointing up!
lid15_stl  = lid15.translate((0, 0, -USB_SILL))

for nm, part in [('1-Tray', tray15), ('2-Face', face15_single), ('6-Feet-3toe-magnetic', feet15_stl),
                 ('8-Battery-door-latch', door15_stl), ('9-Port-lid-wire', lid15_stl)]:
    isl, spans = O.check(nm, part, 0.16)
    print(f'Overhang {nm}: islands={len(isl)} spans={len(spans)}')
    assert len(isl) == 0, (nm, isl)
    if nm not in ('1-Tray', '2-Face'):
        assert len(spans) == 0, (nm, spans)

# ============================================================================================
# 9. EXPORT ALL STLs + TRUE MULTI-BODY 2-Face-AMS-NoGlue.3mf
# ============================================================================================
def exp(name, s):
    m_ = mesh(s)
    m_.export(str(OUT / f'{name}.stl'))
    print(f'Exported {name}.stl ({len(m_.split(only_watertight=False))} parts, {[round(v,1) for v in m_.extents]})')

exp('1-Tray', tray15)
exp('2-Face', face15_single)
exp('6-Feet-3toe-magnetic', feet15_stl)
exp('8-Battery-door-latch', door15_stl)
exp('9-Port-lid-wire', lid15_stl)
# Also export individual AMS inlay STLs (load together as 1 multi-part object in Bambu Studio!)
exp('2A-Face-AMS-Black', ams_black)
exp('2B-Face-AMS-White', ams_white)
exp('2C-Face-AMS-YellowOrange', ams_orange)
# Copy unchanged parts from v14
import shutil
for unchanged in ['3A-Arrow-buttons.stl', '3B-Select-button.stl', '3C-Reset-button.stl',
                  '4A-Belly.stl', '4B-Face-mask.stl', '5-Eyes.stl', '6B-Snap-beak.stl',
                  '7-Cheeks.stl', '10-Alignment-pins.stl', 'Optional-glue-beak.stl',
                  'Spare-buttons-longer.stl', 'Spare-buttons-shorter.stl']:
    shutil.copy2(f'/home/user/workspace/Winter-Penguin-v14/{unchanged}', OUT / unchanged)

# Write true multi-body 3MF (Bambu Studio opens as 1 object with 3 color parts pre-aligned!)
def export_multibody_3mf(path, named_parts):
    """named_parts: list of (name, manifold_solid, hex_color)"""
    # Build standard 3MF 3dmodel.model with one composite object containing per-color mesh objects
    ns = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    model = ET.Element('model', {'unit': 'millimeter', 'xmlns': ns})
    res = ET.SubElement(model, 'resources')
    bm = ET.SubElement(res, 'basematerials', {'id': '1'})
    for nm, _, hx in named_parts:
        ET.SubElement(bm, 'base', {'name': nm, 'displaycolor': hx.upper() + 'FF'})
    comp_ids = []
    for idx, (nm, s, _) in enumerate(named_parts):
        oid = str(idx + 2)
        comp_ids.append(oid)
        tm = mesh(s)
        obj = ET.SubElement(res, 'object', {'id': oid, 'name': nm, 'type': 'model', 'pid': '1', 'pindex': str(idx)})
        me = ET.SubElement(obj, 'mesh')
        vs = ET.SubElement(me, 'vertices')
        for v in tm.vertices:
            ET.SubElement(vs, 'vertex', {'x': f'{v[0]:.4f}', 'y': f'{v[1]:.4f}', 'z': f'{v[2]:.4f}'})
        ts = ET.SubElement(me, 'triangles')
        for f in tm.faces:
            ET.SubElement(ts, 'triangle', {'v1': str(int(f[0])), 'v2': str(int(f[1])), 'v3': str(int(f[2]))})
    # Composite assembly object so Bambu Studio imports all 3 colors locked in alignment!
    root_id = str(len(named_parts) + 2)
    root_obj = ET.SubElement(res, 'object', {'id': root_id, 'name': 'Winter-Penguin-v15-Face-AMS', 'type': 'model'})
    comps = ET.SubElement(root_obj, 'components')
    for oid in comp_ids:
        ET.SubElement(comps, 'component', {'objectid': oid})
    build = ET.SubElement(model, 'build')
    ET.SubElement(build, 'item', {'objectid': root_id})

    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>\n'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
              '</Types>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', ctypes)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('3D/3dmodel.model', '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(model, encoding='unicode'))
    print('Exported', path)

export_multibody_3mf(OUT / '2-Face-AMS-NoGlue.3mf', [
    ('Face-Black', ams_black, '#232528'),
    ('Mask-and-Belly-White', ams_white, '#F5F5F2'),
    ('Cheeks-YellowOrange', ams_orange, '#F2A91D'),
])

# Also export FACE-UP version with the 3D orange beak printed directly onto the AMS face!
# (Print face-up with Tree supports On build plate only — supports only touch the hidden back)
beak_3d_on_face = P14.beak_body.translate((0, 33, -0.5))  # overlaps 0.5 mm into face front for solid weld
# Mirror Z so exterior front (z=0) points UP (+Z), resting post tips at z=0 on print bed
def to_face_up(s):
    s_flip = s.mirror((0, 0, 1))
    return s_flip.translate((0, 0, -s_flip.bounding_box()[2]))

# Compute common Z shift from ams_black (tallest back posts)
_z0_up = -ams_black.mirror((0, 0, 1)).bounding_box()[2]
up_black  = ams_black.mirror((0, 0, 1)).translate((0, 0, _z0_up))
up_white  = ams_white.mirror((0, 0, 1)).translate((0, 0, _z0_up))
# Add 3D beak directly to the Yellow-Orange body (extending upward from the front face at z = _z0_up!)
up_beak   = P14.beak_body.translate((0, 33, _z0_up - 0.5))
up_orange = ams_orange.mirror((0, 0, 1)).translate((0, 0, _z0_up)) + up_beak
# Subtract beak overlap from black/white so zero overlapping triangles in 3MF
up_black  -= up_beak
up_white  -= up_beak

export_multibody_3mf(OUT / '2-Face-AMS-3D-Nose-FaceUp.3mf', [
    ('Face-Black', up_black, '#232528'),
    ('Mask-and-Belly-White', up_white, '#F5F5F2'),
    ('Cheeks-and-3D-Nose-YellowOrange', up_orange, '#F2A91D'),
])

# ============================================================================================
# 10. RENDER 4-PANEL V15 PREVIEW SHEET
# ============================================================================================
A1, A2, A3, A4, MAG_C = '#f2a91d', '#969a9e', '#f5f5f2', '#232528', '#94a3b8'
# Visualize the flush AMS multicolor face assembled onto tray15!
ams_parts_front = [
    ('Tray', tray15, A4),
    ('Port lid', lid15, A4),
    ('Battery door', door15, A4),
    ('Face Black', to_tray(ams_black), A4),
    ('Face White', to_tray(ams_white), A3),
    ('Face Cheeks', to_tray(ams_orange), A1),
    ('Beak', P14.beak13.translate((0, 33, Z_OUT - 2.6)), A1),
    ('Foot L', from_front(fL15, -1), A1),
    ('Foot R', from_front(fR15, 1), A1),
]
# Add buttons & LCD from art14 for realistic front view
import art14 as AR
for n, p, c in AR.parts():
    if n in ('SELECT', 'LEFT', 'UP', 'DOWN', 'RIGHT', 'RST', 'Beak') or 'LCD' in n or 'label' in n:
        if n == 'Beak':
            ams_parts_front = [x for x in ams_parts_front if x[0] != 'Beak']
            ams_parts_front.append((n, p, A1))
        elif n == 'SELECT': ams_parts_front.append((n, p, A1))
        elif n in ('LEFT', 'UP', 'DOWN', 'RIGHT'): ams_parts_front.append((n, p, A2))
        elif n == 'RST': ams_parts_front.append((n, p, A4))
        elif n.endswith(' label'): ams_parts_front.append((n, p, A3 if n.startswith('RST') else A4))
        else: ams_parts_front.append((n, p, c))

# Visualize the 4 magnet discs floating between 2-Face and the magnetic 3-toe feet
mags_vis = munion(to_tray(prism(circ(x, y, 3.0, 24), -12.0, -9.0)) for x, y in mag_centers_face)
mag_view_parts = [(n, p.translate((0, 0, 24)) if n in ('Foot L', 'Foot R') else p, c) for n, p, c in ams_parts_front]
mag_view_parts.append(('Magnets', mags_vis, MAG_C))

# Back view with latch door pulled slightly out
back_parts = [(n, p.translate((0, 0, -22)) if n == 'Battery door' else p, c) for n, p, c in ams_parts_front if n not in ('Foot L', 'Foot R')]

F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
def lbl(im, t, s):
    out = Image.new('RGB', (im.size[0], im.size[1] + 88), shot13.BG)
    out.paste(im, (0, 88))
    d = ImageDraw.Draw(out)
    d.text((24, 14), t, fill='#0f172a', font=ImageFont.truetype(F + '-Bold.ttf', 26))
    d.text((24, 50), s, fill='#475569', font=ImageFont.truetype(F + '.ttf', 18))
    return out

im1 = lbl(shot13.shot(AR.meshes(ams_parts_front), 0, 10, w=860, h=700),
          'v15 Front — Happier Flippers & AMS Face',
          'Flush-inlaid eyes, blush, mask & belly (zero glue) + raised flippers')
im2 = lbl(shot13.shot(AR.meshes(mag_view_parts), 26, 14, w=860, h=700),
          'Magnetic Interchangeable 3-Toe Feet',
          'Two Ø6 × 3 mm magnets per foot — auto-aligning, zero thin tabs')
im3 = lbl(shot13.shot(AR.meshes(back_parts), 152, 16, w=860, h=700),
          'Screwless Toy-Style Latch Battery Door',
          'Bottom hook tabs + top thumb-grip snap latch; 4 × M3 × 20 mm body screws')
im4 = lbl(shot13.shot(AR.meshes([('Door', door15, '#334155')]), 145, 22, w=860, h=700),
          'Battery Door Detail — Hooks & Spring Latch',
          'Press top thumb tab down to pop open; prints flat, zero supports')

shot13.sheet([im1, im2, im3, im4], 2).save('/home/user/workspace/Winter-Penguin-v15-Preview.png')
shutil.copy2('/home/user/workspace/Winter-Penguin-v15-Preview.png', OUT / 'Preview.png')
print('ALL V15 OK')
