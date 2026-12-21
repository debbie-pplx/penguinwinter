import sys; sys.path.insert(0, '.')
import numpy as np
import manifold3d as m
import penguin14 as P
from penguin14 import *
import art14 as AR, shot13, overhang12 as O
from PIL import Image, ImageDraw, ImageFont

# Build 9-Port-lid-wire.stl: drop-in replacement for 9-Port-lid.stl that fits the already-printed 1-Tray
# Adds +14 mm smooth rounded hollow pocket over the DC barrel plug & wire loop (39+ mm total inside room),
# plus a wide internal wire channel up to the tray wire channel, and gentler slide-on friction ribs.

EXTRA_X = 14.0  # extra outward clearance for straight barrel plug + rubber strain relief + wire loop

# 1. Exact outer rim matching 1-Tray's lid_cut, plus smooth +14 mm rounded extension along the flipper
def lid_ext_cs(z):
    base = flip_cs(z, flipL) ^ lidCS
    if base.is_empty():
        return m.CrossSection()
    # Smoothly extend the lower/mid part of the lid (covering dc_tun & wire bend up toward usb_tun)
    ext_zone = base ^ rect(-100, -27.5, -56.0, 12.0)
    if ext_zone.is_empty():
        return base
    # Taper extension gently near the top (z > 21) to match the flipper's rounded top sweep
    t = max(0.0, (z - 20.0) / 8.0)
    dx = max(0.0, EXTRA_X * (1.0 - t * t))
    if dx < 0.3:
        return base
    shifted = ext_zone.translate((-dx, 0))
    return (base + shifted).hull() if z < 26.0 else base

zs_lid = steps(USB_SILL, 29.2, 0.5)
lid_outer = stackup(lid_ext_cs, zs_lid)

# Trim anything on the +X side of lidCS back to exact lidCS so it never interferes with 1-Tray
outer_band = prism(lidCS + rect(-95, -28.2, -62.0, 20.6), USB_SILL, 40)
lid_shell = lid_outer ^ outer_band

# 2. Clean 1-piece hollow cavity: straight walls from z=7.7 to z=18.0, then smooth 45-deg self-supporting roof
cav_base = lid_ext_cs(14.0).offset(-2.2, RND) ^ rect(-82.0, -24.5, -50.0, 4.2)
roof_slices = [solid(cav_base.offset(-d, RND), 0.04, 17.8 + d * 1.15)
               for d in np.linspace(0.0, 7.5, 16)
               if not cav_base.offset(-d, RND).is_empty()]
cavity = prism(cav_base, USB_SILL + 1.8, 17.84) + m.Manifold.batch_hull(roof_slices)
# Also clear the +X entrance so the cavity opens cleanly toward the UNO barrel jack and tray wire channel
open_base = rect(-66.0, -24.5, -50.0, 4.2) ^ lid_ext_cs(14.0).offset(-1.8, RND)
open_slices = [solid(open_base.offset(-d, RND), 0.04, 17.8 + d * 1.15)
               for d in np.linspace(0.0, 4.5, 12)
               if not open_base.offset(-d, RND).is_empty()]
cavity += prism(open_base, USB_SILL + 1.8, 17.84) + m.Manifold.batch_hull(open_slices)
lid_new = lid_shell - cavity

# 3. Easy-fit slide-in tongue: flat on the print bed (zero overhangs!) with 0.55 mm clearance on both sides
# and 0.8 mm vertical clearance on top, plus a tapered lead-in tip so it slides right into the printed wing
tongue_core = (m.Manifold.batch_boolean([usb_tun.translate((0, a, c)) for a in (-.55, .55) for c in (0, -.8)], m.OpType.Intersect)
               ^ prism(P._ring + lidCS.offset(.3, RND), USB_SILL, 40)
               ^ prism(flipL.offset(-1.2, RND), 0, 40))
# Taper the inner tip (+X end, x > -52.5) slightly in Y and top-Z (flat on bed) so it self-centers
tip_taper = m.Manifold.batch_boolean([usb_tun.translate((0, a, c)) for a in (-1.0, 1.0) for c in (0, -1.2)], m.OpType.Intersect)
tongue_new = (tongue_core ^ prism(rect(-100, -100, -52.5, 100), 0, 40)) + (tongue_core ^ tip_taper)
# Just two gentle retention bumps (zero hard interference)
gentle_ribs = [(-57.0, USB_Y - USB_W / 2 + .60), (-54.5, USB_Y + USB_W / 2 - .60)]
crush_new = munion(prism(circ(x, y, .28, 12), USB_SILL, USB_SILL + 10.5) for x, y in gentle_ribs)

# Also add 0.25 mm clearance along the lid's mating seam with 1-Tray so the outer rim never binds either
lid_new = (lid_new - tray.translate((0.25, 0, 0)) - tray.translate((0, 0.2, 0)) - tray.translate((0, -0.2, 0))) + tongue_new + crush_new

# Verify zero interference with printed 1-Tray!
ov = (lid_new ^ tray).volume()
print('lid_new x tray overlap:', round(ov, 3), 'mm^3 (orig was', round((P.lid ^ tray).volume(), 3), ')')
assert ov < 0.2, f'overlap too big: {ov}'

# Export print-ready STL (flat sill at z = 0)
lid_wire_print = lid_new.translate((0, 0, -USB_SILL))
parts_cnt = len(mesh(lid_wire_print).split(only_watertight=False))
print('watertight shells:', parts_cnt, 'extents:', [round(v, 2) for v in mesh(lid_wire_print).extents])
assert parts_cnt == 1

isl, spans = O.check('9-Port-lid-wire', lid_wire_print, 0.16)
print('Overhang check: islands =', len(isl), 'spans =', len(spans))
assert len(isl) == 0 and len(spans) == 0

mesh(lid_wire_print).export('/home/user/workspace/Winter-Penguin-v14/9-Port-lid-wire.stl')
print('Exported 9-Port-lid-wire.stl, bed area:', round(lid_wire_print.slice(0.05).area(), 1))

# Render clean 3-panel preview: assembled front, side/flipper view, and inside cavity view of the new lid
A1, A2, A3, A4 = '#f2a91d', '#969a9e', '#f5f5f2', '#232528'
pp = []
for n, p, c in AR.parts():
    if n == 'Port lid': p, c = lid_new, A4
    elif n in ('Tray', 'Face', 'Battery door', 'Eyes'): c = A4
    elif n in ('Belly', 'Mask'): c = A3
    elif n in ('Beak', 'Cheeks', 'SELECT', 'Foot -1', 'Foot 1'): c = A1
    elif n in ('LEFT', 'UP', 'DOWN', 'RIGHT'): c = A2
    elif n == 'RST': c = A4
    elif n.endswith(' label'): c = A3 if n.startswith('RST') else A4
    pp.append((n, p, c))

F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
def lbl(im, t, s):
    out = Image.new('RGB', (im.size[0], im.size[1] + 84), shot13.BG)
    out.paste(im, (0, 84))
    d = ImageDraw.Draw(out)
    d.text((24, 14), t, fill='#0f172a', font=ImageFont.truetype(F + '-Bold.ttf', 26))
    d.text((24, 48), s, fill='#475569', font=ImageFont.truetype(F + '.ttf', 18))
    return out

ms = AR.meshes(pp)
im1 = lbl(shot13.shot(ms, -28, 12, w=820, h=720),
          'New Wire-Fit Port Lid Installed',
          'Slides straight onto your existing 1-Tray')
im2 = lbl(shot13.shot(AR.meshes([('Port lid', lid_new, '#334155')]), -65, 16, w=820, h=720),
          'Inside View — Hollow Plug & Wire Pocket',
          '+14 mm depth (39 mm total) + open wire channel')
im3 = lbl(shot13.shot(AR.meshes([('Port lid', lid_new, '#334155')]), 120, 18, w=820, h=720),
          'Outside View — Smooth Flipper Profile',
          'Gentler friction ribs; prints flat with zero supports')
shot13.sheet([im1, im2, im3], 3).save('/home/user/workspace/Winter-Penguin-v14-Wire-Lid.png')
print('ALL OK')
