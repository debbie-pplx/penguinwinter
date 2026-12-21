"""Winter Penguin enclosure v4.

Built from published dimensions of the Inland LCD & Keypad Shield (Keyestudio
KS0256, a layout clone of DFRobot DFR0009) on an UNO R3.  All board numbers are
in the SHIELD FRAME: front view, LCD text upright, origin at the bottom-left
corner of the shield PCB, X right, Y up, millimetres.  Heights in the STACK
table are measured from the top surface of the shield PCB.

Tray frame: X/Y = shield frame minus (40, 29) so the board centre is the origin,
Z = 0 on the print bed (outside of the tray floor).
"""
import json
import zipfile
from itertools import combinations
from pathlib import Path

import manifold3d as m
import numpy as np
import trimesh

import build_penguin_enclosure as b
from build_penguin_enclosure import ellipse_2d as E, rounded_rect_2d as R, manifold_to_trimesh as mesh

OUT = Path('Winter-Penguin-v12')
OUT.mkdir(exist_ok=True)

# --------------------------------------------------------------------------
# 1. Researched board numbers
# --------------------------------------------------------------------------
SHIELD = dict(w=80.0, h=58.0, t=1.6)
# Switch centres: mean of three independent measurements, all taken relative to the board centre:
# the DFR0009 layout drawing, Keyestudio's dimensioned photo of KS0256, and header-calibrated
# rectified photos of the Inland and Keyestudio boards.  They agree within 0.3 mm.
SW = dict(SELECT=(5.40, 6.10), LEFT=(13.42, 6.20), UP=(22.62, 10.85),
          DOWN=(22.48, 3.75), RIGHT=(31.75, 6.20), RST=(39.68, 6.18))
SW_BODY = 6.2          # square tactile-switch body
SW_ACT_D = 3.7         # round actuator
LCD_CENTRE = (39.5, 32.1)       # centre of the visible glass (sources span X 38.7-40.0, Y 31.3-33.0)
LCD_VIEW = (64.5, 14.5)         # visible glass of a standard 1602 module
LCD_BEZEL = (71.2, 24.5)
LCD_PCB_Y = (14.55, 50.55)
POT = dict(c=(7.0, 54.3), size=(9.53, 4.83), screw=(2.9, 55.0))
ICSP = dict(x=(15.6, 23.3), y=(51.9, 57.1))
UNO0 = (11.40, 2.32)            # UNO PCB origin in the shield frame (from the header rows)
UNO_HOLES = [(13.97, 2.54), (15.24, 50.80), (66.04, 7.62), (66.04, 35.56)]
# (x, y, radius) in the UNO frame; the top-left pad is smaller and nudged 1 mm away from the SCL header joint
PADS = [(13.97, 2.54, 2.25), (14.24, 50.80, 2.0), (66.04, 7.62, 2.25), (66.04, 35.56, 2.25)]
USB = dict(y=38.10, w=12.0, over=6.34, h=10.8, len=16.3)
JACK = dict(y=7.80, w=9.0, over=1.80, h=11.0, len=14.2)

# Heights above the top of the shield PCB (nominal, with planning range in comments)
H_SWITCH = 5.5         # resting actuator top          4.8 .. 6.3
H_SW_BODY = 3.46
H_BEZEL = 12.0         # LCD metal bezel               11 .. 14
H_LCD_PCB = (3.3, 4.9)
H_POT = 11.55          # trimmer screw                 11 .. 12.3
H_ICSP = 8.54
# Heights below
GAP_UNO_SHIELD = 11.2  # UNO top to shield underside   10.8 .. 12.2
T_UNO = 1.6
TAILS = 2.1            # solder tails under the UNO    1.6 .. 3.2

# --------------------------------------------------------------------------
# 2. Enclosure parameters
# --------------------------------------------------------------------------
FLOOR = 2.4
PAD_H = 4.0            # support pads under the UNO
FACE_T = 2.6
FACE_GAP = 15.5        # face inside surface above the shield PCB top (bezel 12 nominal, 14 at most)
COLLAR = 6.0           # guide sleeve below the face inside surface
HOLE_CLR = 0.30        # radial sliding clearance, cap in sleeve
FLANGE = 0.90          # flange beyond the cap outline
FLANGE_T = 1.2
FLANGE_YMAX = 13.45    # shield-frame Y limit for flanges (LCD PCB edge is at 14.55 to 14.8)
PROUD = 4.5
RST_RECESS = -0.5
WELL_CLR = 1.5         # pocket wall to board edge
RIB_CLR = 0.5          # locating rib to the left/right board edges
RIB_CLR_Y = 0.65       # ... and to the top/bottom edges (the board fits up to 81 x 59.3)
BOLT_D = 3.4           # clearance for M3 in the face and the lower part of the tray
PILOT_D = 2.8          # top 15 mm of each tray hole: an M3 screw cuts its own thread here
PILOT_DEPTH = 15.0
ALIGN = [(0.0, 36.5), (0.0, -36.5)]   # two alignment pins on the face, sockets in the tray rim
ALIGN_D, ALIGN_H = 4.0, 2.4
BOLTS = [(-28.0, -36.0), (28.0, -36.0), (-34.0, 37.5), (34.0, 37.5)]   # upper pair sits out on the dark shoulders, clear of the face art

Z_UNO_BOT = FLOOR + PAD_H
Z_UNO_TOP = Z_UNO_BOT + T_UNO
Z_SH_BOT = Z_UNO_TOP + GAP_UNO_SHIELD
Z_SH = Z_SH_BOT + SHIELD['t']            # shield PCB top
Z_SW = Z_SH + H_SWITCH
Z_IN = Z_SH + FACE_GAP                   # face inside surface = top of tray
Z_OUT = Z_IN + FACE_T
Z_COLLAR = Z_IN - COLLAR
PLUNGER_L = Z_OUT + PROUD - Z_SW
FREE = Z_COLLAR - (Z_SW + FLANGE_T)      # how far the switch may sit high before the flange touches

# Cap outlines (w, h) -- as large as the switch pitch allows
CAPS = dict(SELECT=(6.0, 9.0), LEFT=(6.0, 9.0), UP=(8.4, 5.2), DOWN=(8.4, 5.2), RIGHT=(7.0, 9.0))
RST_D = 5.0
KEYS = ['SELECT', 'LEFT', 'UP', 'DOWN', 'RIGHT']
ALL = KEYS + ['RST']


def S(x, y):
    """shield frame -> tray frame"""
    return (x - SHIELD['w'] / 2, y - SHIELD['h'] / 2)


def union(xs):
    return m.CrossSection.batch_boolean(list(xs), m.OpType.Add)


def munion(xs):
    return m.Manifold.batch_boolean(list(xs), m.OpType.Add)


def circ(x, y, r, n=64):
    return E(r, r, x, y, n)


def rect(x0, y0, x1, y1):
    return m.CrossSection([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])


def srect(x0, y0, x1, y1):
    (a, c), (d, e) = S(x0, y0), S(x1, y1)
    return rect(a, c, d, e)


def solid(cs, h, z=0.0):
    return cs.extrude(h).translate((0, 0, z))


def cap_cs(name, grow=0.0):
    x, y = S(*SW[name])
    if name == 'RST':
        return circ(x, y, RST_D / 2 + grow)
    w, h = CAPS[name]
    return E(w / 2 + grow, h / 2 + grow, x, y, 72)


def save(name, solid_, count=1):
    t = mesh(solid_)
    parts = len(t.split(only_watertight=False))
    assert t.is_volume and parts == count, (name, t.is_volume, parts)
    t.export(OUT / (name + '.stl'))
    v = trimesh.load(OUT / (name + '.stl'))
    assert v.is_volume, name
    print(f'{name:28s} {np.round(v.extents, 2)}  {v.volume / 1000:.1f} cm3')
    return t


# --------------------------------------------------------------------------
# 3. Outline
# --------------------------------------------------------------------------
body = (b.penguin_body_cs() + R(96, 82, 12)).hull() + b.flipper_cs(-1) + b.flipper_cs(1)
feet = union(b.foot_cs(i).translate((0, 3)) for i in (-1, 1)) - body
outline = body + rect(-22,-45,22,-42).offset(11,m.JoinType.Round,quality=96)
bolt_holes = union(circ(x, y, BOLT_D / 2) for x, y in BOLTS)
relief_holes = union(circ(x, y, 1.8) for x, y in BOLTS)
pilot_holes = union(circ(x, y, PILOT_D / 2) for x, y in BOLTS)
align_pins = union(circ(x, y, ALIGN_D / 2) for x, y in ALIGN)
align_sockets = union(circ(x, y, ALIGN_D / 2 + 0.35) for x, y in ALIGN)

# --------------------------------------------------------------------------
# 4. Tray
# --------------------------------------------------------------------------
W, H = SHIELD['w'], SHIELD['h']
well = R(W + 2 * WELL_CLR, H + 2 * WELL_CLR, 1.0)
# Plug channel through the left flank: USB-B and barrel plug bodies pass through it.
CH_Y = (1.5, 50.5)
channel = rect(-100, S(0, CH_Y[0])[1], S(-WELL_CLR + 0.01, 0)[0], S(0, CH_Y[1])[1])
SKIN = 2.4               # the flipper keeps an outer wall; plugs pass through two windows in it
channel = channel ^ outline.offset(-SKIN)
# Locating ribs: stand 1.0 proud of the pocket wall, leaving RIB_CLR to the shield edge.
RIB_W = 3.0
ribs_xy = []
for xs in (9.,52.0,72.0):
    ribs_xy.append(srect(xs - RIB_W / 2, -WELL_CLR - 0.2, xs + RIB_W / 2, -RIB_CLR_Y))
for xs in (20.0, 66.0):                                   # top edge
    ribs_xy.append(srect(xs - RIB_W / 2, H + RIB_CLR_Y, xs + RIB_W / 2, H + WELL_CLR + 0.2))
ribs_xy.append(srect(-WELL_CLR - 0.2, 52.2, -RIB_CLR - 0.1, 56.8))          # left edge, above the channel
ribs_xy.append(srect(W + RIB_CLR + 0.1, 51.3, W + WELL_CLR + 0.2, 53.8))    # right edge, above the LCD module, below the corner chamfer
ribs = union(ribs_xy)
rib_lead = ribs - (R(W + 2 * WELL_CLR - 0.6, H + 2 * WELL_CLR - 0.6, 1.0))  # top 2.5 mm: only 0.3 proud

# Finger pocket in the right-hand wall, open at the top, so the shield edge can be hooked and lifted out
finger = srect(W + WELL_CLR - 0.01, 16.0, W + WELL_CLR + 8.5, 38.0)
Z_PILOT = Z_IN - PILOT_DEPTH
lead_port=R(11.5,13.5,3,-31.25,-3.25)   # battery lead: straight through the floor, inside the battery bay
floor = solid(outline - relief_holes - lead_port, FLOOR)
walls = solid(outline - well - channel - relief_holes, Z_PILOT - FLOOR, FLOOR)
walls += solid(outline - well - channel - pilot_holes, PILOT_DEPTH, Z_PILOT)
walls -= solid(finger, Z_IN - (Z_SH_BOT - 1.2) + 1, Z_SH_BOT - 1.2)
walls -= solid(align_sockets, ALIGN_H + 0.8 + 1, Z_IN - ALIGN_H - 0.8)
rib_solid = solid(ribs, Z_IN - FLOOR - 2.5, FLOOR) + solid(rib_lead, 2.5, Z_IN - 2.5)
pads = munion(solid(circ(*S(UNO0[0] + x, UNO0[1] + y), r), PAD_H, FLOOR) for x, y, r in PADS)
tray = floor + walls + rib_solid + pads
USB_SILL = Z_UNO_TOP + 5.4 - 7.5
tray += solid(channel, USB_SILL - FLOOR, FLOOR)   # solid flipper floor up to the USB sill: no thin lip left at the notch

# Plug windows through the flipper wall (prisms along -x)
def side_window(yc, wy, z0, env_top, env_half, square_top=False):
    """Arched opening drawn as one convex outline: rounded sill, straight sides, a round shoulder
    to 45 degrees, then a short 5 mm bridge. The arch prints without supports.
    A plug env_half * 2 wide clears up to env_top. square_top squares the corner on the +y side."""
    r = wy / 2
    spring = env_top - np.sqrt(r * r - (env_half + .5) ** 2)
    pts = [(spring + r * np.sin(t), yc + sgn * r * np.cos(t)) for sgn in (-1, 1) for t in np.linspace(0, np.pi / 4, 9)]
    pts += [(spring + r * np.sqrt(2) - 2.5, yc - 2.5), (spring + r * np.sqrt(2) - 2.5, yc + 2.5)]   # 5 mm flat bridge instead of a sharp point
    base = R(spring - z0, wy, 3, (z0 + spring) / 2, yc)
    if square_top: base += rect(z0, yc, spring, yc + r)
    for poly in base.to_polygons(): pts += [tuple(p) for p in poly]
    cs = m.CrossSection.hull_points(pts)
    return solid(cs, 34).rotate((0, -90, 0)).translate((-40, 0, 0))
USB_Y = UNO0[1] + USB['y'] - SHIELD['h'] / 2
DC_Y = UNO0[1] + 8.1 - SHIELD['h'] / 2
dc_window = side_window(DC_Y, 14.0, Z_UNO_TOP + 6.5 - 7.0, Z_UNO_TOP + 6.5 + 6.0, 6.0)
# USB opening: the plug crosses the flipper's shoulder, so an arch there would start in mid-air.
# The tray gets a plain slot that is open toward the face; a block on the face panel closes it
# down to USB_ROOF. Neither part has an overhang there.
USB_ROOF = Z_UNO_TOP + 5.4 + 6.5 + 0.7
SLOT_Y = (USB_Y + 1.25 - 9.25, USB_Y + 1.25 + 9.25)
_sill = R(10, SLOT_Y[1] - SLOT_Y[0], 3, USB_SILL + 5, sum(SLOT_Y) / 2) + rect(USB_SILL, sum(SLOT_Y) / 2, USB_SILL + 5, SLOT_Y[1])
usb_slot = solid(_sill + rect(USB_SILL + 4, SLOT_Y[0], Z_IN + 1, SLOT_Y[1]), 34).rotate((0, -90, 0)).translate((-40, 0, 0))
roof_block_cs = outline ^ rect(-70, SLOT_Y[0] + .3, -41.2, SLOT_Y[1] - .3)
tray -= usb_slot + dc_window
assert (solid(lead_port, 30, -1) ^ tray).volume() < 1e-6

# Rear shell, printed bond-side down. Assembly: z=0 tray back, negative z toward the desk.
D, RX, RZ, LID = 20.4, 11.0, 19.6, 4.4
core = (b.penguin_body_cs() + R(96, 82, 12)).hull()
rear0 = core + rect(-22,-45,22,-42).offset(11,m.JoinType.Round,quality=96)      # footprint against the tray
ext = core + rect(-33, -61, 33, -31)   # bottom edge 5 below the table plane: flat seat, rounded only at the very back
#                                          # the bottom stays flat for sitting
def inset(z):
    if z < .6: return .6 - z
    u = z - (D - RZ)
    return 0. if u <= 0 else RX * (1 - np.sqrt(max(0., 1 - (u / RZ) ** 2)))
levels = [0, .2, .4, .6, D - RZ] + list(np.arange(D - RZ + .16, D - .05, .16)) + [D]
blank = munion(solid(ext.offset(-inset((z0 + z1) / 2), m.JoinType.Round), z1 - z0 + (.001 if z1 < D else 0), z0)
               for z0, z1 in zip(levels, levels[1:])) ^ solid(rear0, D)
flat = (ext.offset(-RX - 1.0, m.JoinType.Round) ^ rect(-100, -50, 100, 100))
coverCS = flat.offset(-6, m.JoinType.Round).offset(6, m.JoinType.Round)
holes_xy = [(-18, 33), (18, 33), (-13, -41), (13, -41)]
def drill(r): return union(circ(x, y, r) for x, y in holes_xy)
assert (drill(5.2) - coverCS).area() < 1e-6
cellCS = rect(-16.5, -25.25, 32.0, 1.25)            # Duracell MN1604 maximum, 48.5 x 26.5 x 17.5
snapCS = rect(-25.5, -24, -16.5, 0)               # estimated snap connector
bay = R(62, 29, 2.5, 3.5, -12) + R(12.5, 14.5, 3, -31.25, -3.25)
cord = rect(-70, 7, 70, 16)
CORD_Z = 7.6
assert (bay.offset(1.5) - coverCS).area() < 1e-6 and ((cellCS + snapCS) - bay.offset(-.4)).area() < 1e-6
assert (lead_port - bay).area() < 1e-6
frame_print = blank - solid(bay, D, -1) - solid(cord, D, CORD_Z) - solid(coverCS.offset(.3, m.JoinType.Round), LID + 1, D - LID)
frame_print -= solid(drill(1.4), 10.5, D - LID - 10.5)
YB = coverCS.bounds()[1]
frame_print -= solid(rect(-7, YB - 3.5, 7, YB + .1), 2.4, D - 2.2)                    # fingernail notch below the cover
door_print = solid(coverCS - drill(3.6), 2.8) + solid(coverCS - drill(1.75), LID - 2.8, 2.8)
door_print -= solid((cellCS + snapCS).offset(.8, m.JoinType.Round), 5, 1.6)     # the cell nests 2.8 mm into the cover
rear_keys = union(circ(x, 24, 1.95) for x in [-38, 38])
assert (rear_keys.offset(1.5) - rear0).area() < 1e-6 and (rear_keys.offset(1.2) ^ (bay + cord)).area() < 1e-6
frame_print -= solid(rear_keys, 2.05, -.2)
tray -= solid(rear_keys, 2.05, -.2)
frame = frame_print.mirror((0, 0, 1))
door = door_print.translate((0, 0, -D))
assert (frame ^ tray).volume() < 1e-6 and (door ^ frame).volume() < 1e-6 and (door ^ tray).volume() < 1e-6
cell = solid(cellCS, 17.5, -18.2)
snap = solid(snapCS, 17.5, -18.2)
route = solid(rect(-60, 7.5, 60, 15.5), 7.9, -(D - LID) + .05)
thread = solid(circ(-31.25, -3.25, 5.25), 60, -D - 1)                          # barrel plug passed in from behind, cover off
for item in (cell, snap, route):
    assert (item ^ (frame + door + tray)).volume() < 1e-6
assert (thread ^ (frame + tray)).volume() < 1e-6
SEAT_BACK = D - 4.5
assert (frame ^ solid(rect(-21, -56, 21, -55.9), SEAT_BACK - .7, -SEAT_BACK)).volume() > .98 * 42 * .1 * (SEAT_BACK - .7)   # flat seat

# --------------------------------------------------------------------------
# 5. Face (built exterior-down: z = 0 is the outside surface, as printed)
# --------------------------------------------------------------------------
window = R(67.5, 19.0, 1.4, *S(LCD_CENTRE[0] + 0.25, LCD_CENTRE[1]))    # X 6.0 to 73.5, Y 22.6 to 41.6
holes = union(cap_cs(k, HOLE_CLR) for k in ALL)
openings = window + holes
relief = openings.offset(0.4, m.JoinType.Round) + bolt_holes.offset(0.4, m.JoinType.Round)
plate = solid(outline - relief, 0.4) + solid(outline - openings - bolt_holes, FACE_T - 0.4, 0.4)
boss_cs = union(cap_cs(k, HOLE_CLR + 1.8) for k in ALL)
boss_cs = boss_cs.offset(1.2, m.JoinType.Round).offset(-1.2, m.JoinType.Round)   # fill the slivers between sleeves
boss = solid(boss_cs - holes, COLLAR, FACE_T)
mask_keys=union(circ(x,35,1.95) for x in [-14,14])
belly_keys=union(circ(x,2,1.95) for x in [-38,38])
face_print = (plate + boss + solid(align_pins, ALIGN_H, FACE_T))-solid(mask_keys+belly_keys,4,-.5)
def dowel(x,y):
    return solid(circ(x,y,1.7),3.4)
dowels=munion(dowel(x,y) for x in [-10,0,10] for y in [-5,5])

def foot_pad(i): return R(26,12.8,6.35,i*15.7,-46.6,24)
foot_windows=union(rect(i*15.7-7,-50.25,i*15.7+7,-42.95) for i in [-1,1])
assert (foot_windows.offset(1.9)-outline).area()<.001
assert (foot_windows.offset(1.5)^(bolt_holes+align_pins)).area()<.001
face_print-=solid(foot_windows,5,-1)
face_print+=solid(roof_block_cs,Z_IN-USB_ROOF,FACE_T-.01)     # roof of the USB opening, drops into the tray slot
slots=union(rect(i*4-.77,31.3,i*4+.77,34.7) for i in [-1,1])
face_print-=solid(slots,3,-.1)+solid(slots.offset(.62),2.2,.65)
def across(profile,width):
    return solid(m.CrossSection([profile]),width).rotate((90,0,0)).translate((0,width/2,0))
def from_front(s,i):
    return s.mirror((0,0,1)).translate((15.7*i,-46.6,Z_OUT))
side_profile=[(6.85,2.5),(6,3.5),(6,10.3),(6.85,11.3),(6.85,14.4)]
socket=across(side_profile+[(-x,d) for x,d in reversed(side_profile)],6.6)
for i in [-1,1]:
    cut=from_front(socket,i)
    assert (cut-solid(outline,40)).volume()<1e-6
    assert (cut.trim_by_plane((0,0,-1),-Z_IN)-tray).volume()<1e-5
    tray-=cut
test_block=solid(R(22,13,2,0,0),16.6)-socket-solid(rect(-7,-3.65,7,3.65),2.7,-.05)
test_block=test_block.mirror((0,0,1)).translate((0,0,16.6))


def to_tray(part):
    """print orientation of a face-side part -> assembled position in the tray frame"""
    return part.mirror((0, 0, 1)).translate((0, 0, Z_OUT))


face = to_tray(face_print)

# --------------------------------------------------------------------------
# 6. Plungers (built flange-down, as printed)
# --------------------------------------------------------------------------
def flange_cs(name):
    """Cap outline + FLANGE, trimmed half-way to each neighbour so flanges keep >= 1.2 mm apart."""
    f = cap_cs(name, FLANGE)
    cx, cy = S(*SW[name])
    for other in ALL:
        if other == name:
            continue
        ox, oy = S(*SW[other])
        d = np.array([ox - cx, oy - cy]); dist = np.linalg.norm(d); d /= dist

        def support(n, direction):
            if n == 'RST':
                return RST_D / 2
            w, h = CAPS[n]
            return float(np.hypot(w / 2 * direction[0], h / 2 * direction[1]))
        a, c = support(name, d), support(other, d)
        mid = (a + dist - c) / 2                 # half-way between the two cap edges
        cut = max(mid - 0.6, a)                  # never cut into the cap itself
        if cut >= a + FLANGE:
            continue
        n = np.array([-d[1], d[0]])
        p0 = np.array([cx, cy]) + d * cut
        far = 40
        pts = [p0 + n * far, p0 - n * far, p0 - n * far + d * far, p0 + n * far + d * far]
        x, y = np.array(pts).T
        if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
            pts = pts[::-1]
        half = m.CrossSection([[tuple(p) for p in pts]])
        f = f - half
    f = f - srect(-20, FLANGE_YMAX, 100, 100)      # nothing may reach over the LCD module's lower edge
    return f + cap_cs(name)


def legend(name):
    if name=='SELECT': return circ(0,0,1.75)-circ(0,0,.82)
    if name=='RST': return circ(0,0,.8)
    return m.CrossSection([[(-1.86,-1.06),(1.86,-1.06),(0,1.27)]]).offset(.12,m.JoinType.Round).rotate(dict(UP=0,DOWN=180,LEFT=90,RIGHT=-90)[name])

def plunger(name, length):
    cx, cy = S(*SW[name])
    if name == 'RST':
        length = length - PROUD - RST_RECESS
        w = h = RST_D
    else:
        w, h = CAPS[name]
    cap = cap_cs(name).translate((-cx, -cy))
    crown = 0.8
    p = solid(cap, length - crown)
    p += cap.extrude(crown, scale_top=((w - 1.0) / w, (h - 1.0) / h)).translate((0, 0, length - crown))
    p += solid(flange_cs(name).translate((-cx, -cy)), FLANGE_T)
    return (p-solid(legend(name),.95,length-.6)).translate((cx, cy, 0))


def plunger_set(length):
    return {k: plunger(k, length) for k in ALL}


def plate_of(parts):
    """lay a plunger set out in a row for printing"""
    out = []
    for i, k in enumerate(ALL):
        cx, cy = S(*SW[k])
        out.append(parts[k].translate((-cx + 14 * i - 35, -cy, 0)))
    return munion(out)


def seated(parts, z_switch=None):
    """plungers resting on the switches, in the tray frame (not mirrored: flange is at the bottom)"""
    z = Z_SW if z_switch is None else z_switch
    return {k: p.translate((0, 0, z)) for k, p in parts.items()}


# --------------------------------------------------------------------------
# 7. Stand-in for the board stack (for interference checks and the picture)
# --------------------------------------------------------------------------
def box(x0, y0, x1, y1, z0, z1):
    return solid(srect(x0, y0, x1, y1), z1 - z0, z0)


def stack():
    ux, uy = UNO0
    uno_cs = srect(ux, uy, ux + 66.04, uy + 53.34) + srect(ux + 66.0, uy + 5.08, ux + 68.58, uy + 37.85)
    uno_cs -= union(circ(*S(ux + x, uy + y), 1.6) for x, y in UNO_HOLES)
    p = {}
    p['uno'] = solid(uno_cs, T_UNO, Z_UNO_BOT)
    p['tails'] = solid(uno_cs - union(circ(*S(ux + x, uy + y), 3.3) for x, y, r in PADS), TAILS, Z_UNO_BOT - TAILS)
    p['usb'] = box(ux - USB['over'], uy + USB['y'] - USB['w'] / 2, ux - USB['over'] + USB['len'],
                   uy + USB['y'] + USB['w'] / 2, Z_UNO_TOP, Z_UNO_TOP + USB['h'])
    p['jack'] = box(ux - JACK['over'], uy + JACK['y'] - JACK['w'] / 2, ux - JACK['over'] + JACK['len'],
                    uy + JACK['y'] + JACK['w'] / 2, Z_UNO_TOP, Z_UNO_TOP + JACK['h'])
    hdr = [(44.5 - 1.3 - 5.08, 3.5, 57.2 + 1.3, 6.2), (62.2 - 1.3, 3.5, 74.9 + 1.3, 6.2),
           (35.36 - 1.3 - 5.08, 51.6, 53.14 + 1.3, 54.3), (57.16 - 1.3, 51.6, 74.94 + 1.3, 54.3)]
    p['headers'] = munion(box(a, c, d, e, Z_UNO_TOP, Z_SH_BOT) for a, c, d, e in hdr)
    p['shield'] = box(0, 0, W, H, Z_SH_BOT, Z_SH)
    p['switch_bodies'] = munion(box(x - SW_BODY / 2, y - SW_BODY / 2, x + SW_BODY / 2, y + SW_BODY / 2, Z_SH, Z_SH + H_SW_BODY)
                                for x, y in SW.values())
    p['actuators'] = munion(solid(circ(*S(x, y), SW_ACT_D / 2), H_SWITCH - H_SW_BODY, Z_SH + H_SW_BODY) for x, y in SW.values())
    p['lcd_pcb'] = box(0, LCD_PCB_Y[0], W, LCD_PCB_Y[1], Z_SH + H_LCD_PCB[0], Z_SH + H_LCD_PCB[1])
    bx, by = 39.0, 32.0
    p['bezel'] = box(bx - LCD_BEZEL[0] / 2, by - LCD_BEZEL[1] / 2, bx + LCD_BEZEL[0] / 2, by + LCD_BEZEL[1] / 2,
                     Z_SH + H_LCD_PCB[1], Z_SH + H_BEZEL)
    p['glass'] = box(LCD_CENTRE[0] - LCD_VIEW[0] / 2, LCD_CENTRE[1] - LCD_VIEW[1] / 2, LCD_CENTRE[0] + LCD_VIEW[0] / 2,
                     LCD_CENTRE[1] + LCD_VIEW[1] / 2, Z_SH + H_BEZEL, Z_SH + H_BEZEL + 0.05)
    p['lcd_pins'] = box(6.7, 46.6, 47.4, 49.3, Z_SH, Z_SH + 7.0)
    (px, py), (pw, ph) = POT['c'], POT['size']
    p['pot'] = box(px - pw / 2, py - ph / 2, px + pw / 2, py + ph / 2, Z_SH, Z_SH + 10.03) + \
        solid(circ(*S(*POT['screw']), 1.2), H_POT, Z_SH)
    p['icsp'] = box(ICSP['x'][0], ICSP['y'][0], ICSP['x'][1], ICSP['y'][1], Z_SH, Z_SH + H_ICSP)
    return p


if __name__ == '__main__':
    print(f'Z: UNO underside {Z_UNO_BOT:.2f}  shield top {Z_SH:.2f}  switch top {Z_SW:.2f}  '
          f'sleeve end {Z_COLLAR:.2f}  face inside {Z_IN:.2f}  outside {Z_OUT:.2f}')
    print(f'plunger length {PLUNGER_L:.2f}  proud {PROUD}  free rise before flange stop {FREE:.2f}')
    json.dump(dict(Z_UNO_BOT=Z_UNO_BOT, Z_SH=Z_SH, Z_SW=Z_SW, Z_COLLAR=Z_COLLAR, Z_IN=Z_IN, Z_OUT=Z_OUT,
                   PLUNGER_L=PLUNGER_L, PROUD=PROUD, FREE=FREE, SW=SW, CAPS=CAPS, UNO0=UNO0),
              open(OUT / 'dimensions.json', 'w'), indent=1)
