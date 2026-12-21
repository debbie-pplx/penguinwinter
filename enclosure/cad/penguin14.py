"""Winter Penguin enclosure v14: v13 with no screws on the front (four M3 x 30 from the back), softer edges and round blush.

Reuses the board numbers, the face openings and the trims of v12.
Tray frame as before: origin board centre, z = 0 on the outside of the back, +z toward the face.
The tray prints back-down; every surface that faces the bed leans at most 45 degrees.
"""
from penguin12 import *
import art12_parts as A

OUT = Path('Winter-Penguin-v14'); OUT.mkdir(exist_ok=True)
RND = m.JoinType.Round
def save(name, solid_, count=1):
    t = mesh(solid_)
    parts = len(t.split(only_watertight=False))
    assert t.is_volume and parts == count, (name, t.is_volume, parts)
    t.export(OUT / (name + '.stl'))
    v = trimesh.load(OUT / (name + '.stl')); assert v.is_volume, name
    print(f'{name:28s} {np.round(v.extents, 2)}  {v.volume / 1000:.1f} cm3')
    return t
def pts(cs): return np.vstack(cs.to_polygons())
def morph(a, c, t, n=300):
    """Minkowski blend of two convex outlines: t = 0 gives a, t = 1 gives c."""
    pa, pc = pts(a), pts(c); out = []
    for th in np.linspace(0, 2 * np.pi, n, endpoint=False):
        d = np.array([np.cos(th), np.sin(th)]); out.append((1 - t) * pa[np.argmax(pa @ d)] + t * pc[np.argmax(pc @ d)])
    return m.CrossSection.hull_points(out)
def stackup(fn, zs):
    return munion(solid(fn((a + c) / 2), c - a + (.002 if c < zs[-1] else 0), a) for a, c in zip(zs, zs[1:]))
def steps(z0, z1, h=.2): return list(np.arange(z0, z1 - 1e-6, h)) + [z1]
def prism(cs, z0, z1): return solid(cs, z1 - z0, z0)

# ---- round blush: a circle on the flat top of each eye patch (the v12 oval ran over the rolled edge of the patch)
BLUSH_R, BLUSH_H, BLUSH_X, BLUSH_Y = 3.4, 1.2, 21.5, 30.8
_old_blush = A.cheeks.slice(.1)
_patch = A.pair(lambda i: A.roll(E(16, 14, 14 * i, 35), 3.2, 3.15))
cheeks13 = A.pair(lambda i: A.bean(BLUSH_R, BLUSH_R, BLUSH_H, i * BLUSH_X, BLUSH_Y))
_blush = cheeks13.slice(.1).offset(.14, RND)
assert (_blush - (E(16, 14, -14, 35) + E(16, 14, 14, 35)).offset(-3.15, RND)).area() < 1e-6, 'blush leaves the flat of the eye patch'
assert (_blush.offset(.8, RND) ^ (A.eyes.slice(.1) + A.beakCS.translate((0, 33)))).area() < 1e-6, 'blush too close to an eye or the beak'
mask13 = A.mask + (_patch ^ prism(_old_blush.offset(.3, RND), 2.7, 3.3)) - prism(_blush, 2.8, 4.8)      # old seats filled, round seats 0.4 deep
assert abs(mask13.bounding_box()[5] - 3.2) < .02 and len(mesh(mask13).split(only_watertight=False)) == 1
A.mask, A.cheeks = mask13, cheeks13

# ---- battery pocket in the head ------------------------------------------------------------
BAT = (48.5, 17.5, 26.5)            # Duracell MN1604 maximum
CLR, SNAP, SNAP_TOP = .3, 7.0, 2.25
PY0 = SHIELD['h'] / 2 + WELL_CLR    # 30.5: the pocket starts where the board pocket ends
PART = .8                           # wall between the board pocket and the battery, on the board side of PY0
BX0 = -22.5                         # left end of the battery; the snap and its wires sit to the left of it
BX1, PY1 = BX0 + BAT[0] + 2 * CLR, PY0 + BAT[1] + 2 * CLR
batCS = rect(BX0, PY0, BX1, PY1)
snapCS = rect(BX0 - SNAP, PY0, BX0 + .01, PY1 - SNAP_TOP)       # open to the front: the snap drops in from there
pocketCS0 = batCS + snapCS          # the outer form follows the uncut pocket
snapCS -= m.CrossSection([[(BX0 - SNAP - 1, PY1 - SNAP_TOP - 3.0), (BX0 - SNAP + 3.0, PY1 - SNAP_TOP + 1), (BX0 - SNAP - 1, PY1 - SNAP_TOP + 1)]])   # corner cut: keeps the wall whole where the head rounds off
pocketCS = batCS + snapCS
WALL_B = 1.7
assert (pocketCS.offset(WALL_B, RND) - core).area() < 1e-6
ZB = 5.5                            # back of the battery; the door fills the pocket below this
ROOF_CH = 2.0                       # the ceiling leans in at 45 degrees on both long sides: a 14 mm bridge instead of 18
ZR = ZB + BAT[2] + .4 + ROOF_CH               # roof of the battery pocket (32.4)

# ---- outer form ----------------------------------------------------------------------------
# Four M3 x 30 socket cap screws, all from the back. Each one threads into a post that hangs from the front panel,
# so nothing shows on the front. The upper two also pass through the ears of the battery door.
SCREW_Y = 35.4
LOW = [(-28.0, -36.0), (28.0, -36.0)]
UP = [(BX0 - SNAP - 3.1, SCREW_Y), (BX1 + 4.7, SCREW_Y)]        # as far out as the rounded back lets a screw head sit
BOLTS13 = LOW + UP
BOLT_D = 3.4
HEAD_D, HEAD_H = 6.2, 3.0           # head 5.5 across and 3 tall: recess 3.0 deep, then a 45 degree seat (prints without a bridge)
SEAT = HEAD_H + (HEAD_D - BOLT_D) / 2
POST_Z = 22.0                       # the posts reach from the front panel down to here
POST_R = {p: 3.5 for p in LOW} | {UP[0]: 3.3, UP[1]: 3.0}
POST_C = {p: p for p in BOLTS13} | {UP[0]: (UP[0][0] - .5, SCREW_Y)}      # the left post is set off-centre: it stands at the edge of the snap slot
POST_F = {p: 1.0 for p in LOW} | {p: .5 for p in UP}        # foot of each post
SCREW_L, SCREW_L2 = 30.0, 25.0
CAV = Z_UNO_BOT - TAILS             # 4.3: below this only the support pads stand in the board pocket
G, ZW, D1 = 22.0, CAV, 7.0          # the back rounds off behind G by D1; below ZW the edge is chamfered at 45 degrees
CB, CBH = 1.0, 2.2                  # bevel round the battery: 1.0 in over 2.2 of height, which leaves a 0.7 mm land of its 1.7 mm wall on the bed
Kw, Kb, Kf = well.offset(2.2, RND), pocketCS0.offset(WALL_B, RND), rect(-31, -39.5, 31, -30)
EAR_R, EAR_W = HEAD_D / 2 + .45, .45                        # rim of the door ear round the head; tray wall outside the ear on the first layer
Kp = union(circ(x, y, EAR_R + .2 + EAR_W + ZW) for x, y in UP)   # room for the two upper screw heads, with the full 45 degree chamfer below them
K0 = (Kw + Kb + Kf + Kp + core.offset(-D1, RND)).hull()          # outline at ZW
assert (K0 - core).area() < 1e-6
_dirs = np.array([[np.cos(a), np.sin(a)] for a in np.linspace(0, 2 * np.pi, 720, endpoint=False)])
_gap = (pts(core) @ _dirs.T).max(0) - (pts(K0) @ _dirs.T).max(0)
DMAX = float(_gap.max()); GH = G - ZW
if DMAX <= GH * (np.sqrt(2) - 1):   # one arc, at most 45 degrees at its lower end
    RBK = (GH * GH + DMAX * DMAX) / (2 * DMAX)
    def back_inset(z): s = min(GH, max(0., G - z)); return RBK - np.sqrt(RBK * RBK - s * s)
else:                               # arc to the 45 degree point, then a straight run
    RBK = (GH - DMAX) / (np.sqrt(2) - 1)
    def back_inset(z):
        s = min(GH, max(0., G - z)); a = RBK * np.sqrt(.5)
        return RBK - np.sqrt(RBK * RBK - s * s) if s <= a else RBK * (1 - np.sqrt(.5)) + (s - a)
assert abs(back_inset(0) - DMAX) < 1e-6
def K_cs(z):
    c = max(0., ZW - z)
    return K0 if c == 0 else (Kw.offset(-c, RND) + Kb.offset(-CB * max(0., 1 - z / CBH), RND) + Kp.offset(-c, RND) + Kf.offset(-c, RND) + core.offset(-D1 - c, RND)).hull()
RF = 7.5; ZF = Z_IN - RF * np.sqrt(.5)          # front edge: arc on the tray, 45 degree bevel on the face panel
def front_inset(z):
    return 0. if z <= ZF else (RF - np.sqrt(RF * RF - (z - ZF) ** 2) if z <= Z_IN else RF * (1 - np.sqrt(.5)) + (z - Z_IN))
base = outline ^ rect(-34, -57, 34, -30)
def body_cs(z):
    if z >= G: return core.offset(-front_inset(z), RND) if z > ZF else core
    return morph(core, K_cs(z), back_inset(z) / DMAX)
SEAT_CH = 2.4
def base_cs(z): return base.offset(-max(0., SEAT_CH - z), RND)
# flippers: the tip is 2.4 mm higher and joins the shoulder in a straight line, so that a USB plug stays inside
TIP = 2.4
_f = b.flipper_cs(-1)
_up = (_f ^ rect(-100, 6, 0, 100)).translate((0, TIP))
_ce = (core ^ rect(-100, 18, 0, 24)).bounds()[0]
flipL = _f + _up + ((_up ^ rect(-100, 17.4 + TIP - 4.5, 0, 100)) + circ(_ce + 1.5, 18 + TIP - 1.0, 1.5)).hull()
flipR = flipL.mirror((1, 0)); flips = flipL + flipR
ZFA, RB, ZFT, RT, FTOP = 7.5, 6.0, 21.0, 9.0, 30.0
def flip_inset(z):
    if z > ZFT: return RT - np.sqrt(max(0., RT * RT - (z - ZFT) ** 2))
    if z >= ZFA: return 0.
    s = ZFA - z; a = RB * np.sqrt(.5)
    return RB - np.sqrt(RB * RB - s * s) if s <= a else RB * (1 - np.sqrt(.5)) + (s - a)
def flip_cs(z, side=flips, extra=0.): return side.offset(-flip_inset(z) - extra, RND)
def shell_cs(z): return body_cs(z) + base_cs(z) + (flip_cs(z) if z < FTOP else m.CrossSection())
ZS = steps(0, G) + steps(ZF, Z_IN)
ZFL = steps(0, ZFA) + steps(ZFT, FTOP)
body_solid = stackup(lambda z: body_cs(z) + base_cs(z), ZS)
def flipper_solid(side, extra=0.): return stackup(lambda z: flip_cs(z, side, extra), ZFL)
flipL_solid, flipR_solid = flipper_solid(flipL), flipper_solid(flipR)
shell = body_solid + flipL_solid + flipR_solid

# ---- tray ----------------------------------------------------------------------------------
def dots(pp, r): return union(circ(x, y, r) for x, y in pp)
def recess(pp):
    return prism(dots(pp, HEAD_D / 2), -1, HEAD_H + .01) + munion(m.Manifold.batch_hull([solid(circ(x, y, HEAD_D / 2), .01, HEAD_H), solid(circ(x, y, BOLT_D / 2), .01, SEAT)]) for x, y in pp)
def post_pocket(p):
    (x, y), r, f = POST_C[p], POST_R[p] + .3, POST_F[p]
    return prism(circ(x, y, r), POST_Z - .4, Z_IN + 1) + m.Manifold.batch_hull([solid(circ(x, y, r), .01, Z_IN - f - .2), solid(circ(x, y, r + f + .2), .01, Z_IN)])
def post(p):                        # in the print frame of the front panel: z = 0 is the outside
    (x, y), r, f = POST_C[p], POST_R[p], POST_F[p]
    return prism(circ(x, y, r), FACE_T - .01, Z_OUT - POST_Z) + m.Manifold.batch_hull([solid(circ(x, y, r + f), .01, FACE_T - .01), solid(circ(x, y, r), .01, FACE_T + f)])
def well_cs(z): return well.offset(-max(0., CAV - z), RND)
well_void = stackup(well_cs, steps(FLOOR, CAV)) + prism(well, CAV - .001, Z_IN + 1)
pocket_void = prism(batCS, -1, ZR - ROOF_CH) + m.Manifold.batch_hull([solid(batCS, .02, ZR - ROOF_CH - .01), solid(rect(BX0, PY0 + ROOF_CH, BX1, PY1 - ROOF_CH), .02, ZR - .02)]) + prism(snapCS, -1, Z_IN + 1)
NOTCH = rect(-28.0, PY0 - PART - .1, -24.6, PY0 + .1)        # battery lead: between the trimmer and the ICSP header
partition = prism(rect(-41.5, PY0 - PART, 41.5, PY0 + .01), FLOOR, Z_IN) - prism(NOTCH, 24.0, Z_IN + 1)
ribs13 = union(ribs_xy[:3] + ribs_xy[5:])
rib_lead13 = ribs13 - R(W + 2 * WELL_CLR - 0.6, H + 2 * WELL_CLR - 0.6, 1.0)
rib_solid13 = prism(ribs13, FLOOR, Z_IN - 2.5) + prism(rib_lead13, Z_IN - 2.5, Z_IN)
# plug channel beside the boards (open to the front) and two arched tunnels through the left flipper
chan = rect(-60, S(0, CH_Y[0])[1], -WELL_CLR - W / 2 + .01, S(0, CH_Y[1])[1])
def strip_cs(z): return chan ^ core.offset(-2.0 - front_inset(z), RND) ^ shell_cs(z).offset(-2.0, RND)
strip = stackup(strip_cs, steps(USB_SILL, Z_IN + .2))
USB_W = 14.5
def side_window13(yc, wy, z0, env_top, env_half, rc):
    """v12 arched opening with a tighter sill radius, so that a square 14 x 13 plug boot clears the corners"""
    r = wy / 2; spring = env_top - np.sqrt(r * r - (env_half + .5) ** 2)
    pp = [(spring + r * np.sin(t), yc + sgn * r * np.cos(t)) for sgn in (-1, 1) for t in np.linspace(0, np.pi / 4, 9)]
    pp += [(spring + r * np.sqrt(2) - 2.5, yc - 2.5), (spring + r * np.sqrt(2) - 2.5, yc + 2.5)]
    for poly in R(spring - z0, wy, rc, (z0 + spring) / 2, yc).to_polygons(): pp += [tuple(p) for p in poly]
    return solid(m.CrossSection.hull_points(pp), 34).rotate((0, -90, 0)).translate((-40, 0, 0))
usb_tun = side_window13(USB_Y, USB_W, USB_SILL, USB_ROOF, 6.5, 1.0)
dc_tun = side_window(DC_Y, 14.0, Z_UNO_TOP + 6.5 - 7.0, Z_UNO_TOP + 6.5 + 6.0, 6.0)
# port lid: the rim of the left flipper above the sill, lifts off sideways
LT, XT, YA = 5.5, -55.0, -28.2
_kin = flipL.offset(-LT, RND) + rect(XT, -200, 0, 200)
lidCS = (flipL - _kin - core.offset(1.5, RND)) ^ rect(-100, YA, 0, 100)
assert len(lidCS.decompose()) == 1
lid_cut = prism(lidCS.offset(.15, RND), USB_SILL, 40)
# battery door
EAR_Y = (SCREW_Y - EAR_R, SCREW_Y + EAR_R)
DOOR_SCREWS = UP
ears = rect(UP[0][0], EAR_Y[0], BX0 - SNAP + .5, EAR_Y[1]) + rect(BX1 - .5, EAR_Y[0], UP[1][0], EAR_Y[1]) + dots(UP, EAR_R)      # round ends: the tray keeps a wall outside them from the bed up
DOOR_T = 5.2
EAR_G = 1.4                         # the ears narrow by this much toward the top: their pockets get a sloped roof and a 4.7 mm bridge instead of 7.5 mm
def ear_solid(g=0.):
    lo, hi = ears.offset(g, RND), ears.offset(g - EAR_G, RND)
    key = lambda c: c.bounds()[0]
    return munion(m.Manifold.batch_hull([solid(a, DOOR_T - EAR_G + 1, -1), solid(b_, .02, DOOR_T + g - .02)]) for a, b_ in zip(sorted(lo.decompose(), key=key), sorted(hi.decompose(), key=key)))
doorCS = pocketCS.offset(-.25, RND) + ears
door = ((prism(pocketCS.offset(-.25, RND), 0, DOOR_T) + ear_solid()) ^ shell) - prism(dots(UP, BOLT_D / 2), -1, 9) - recess(UP)
finger13 = srect(W + WELL_CLR - 0.01, 16.0, W + WELL_CLR + 6.0, 38.0)
tray = shell - well_void - pocket_void - strip - usb_tun - dc_tun - lid_cut
tray -= ear_solid(.2)
assert all(c.bounds()[1] < 35 for c in tray.slice(.1).decompose()), 'the wall round the battery must be joined to the body on the first layer'
tray -= prism(finger13, Z_SH_BOT - 1.2, Z_IN + 1)
tray += partition + rib_solid13 + pads
tray -= prism(NOTCH, 24.0, Z_IN + 1)
tray -= recess(LOW) + prism(dots(BOLTS13, BOLT_D / 2), 0, POST_Z) + munion(post_pocket(p) for p in BOLTS13)
tray -= prism(rect(UP[0][0], SCREW_Y - 2.0, BX0 - SNAP + .1, SCREW_Y + 2.0), POST_Z - .4, Z_IN + 1)      # the left post stands at the edge of the snap slot: no 0.1 mm fin between them
for i in (-1, 1):
    cut = from_front(socket, i)
    assert (cut.trim_by_plane((0, 0, -1), -Z_IN) - tray).volume() < 1e-5
    tray -= cut
lid = (flipL_solid ^ prism(lidCS, USB_SILL, 40))
_ring = (_kin - _kin.offset(-6.0, RND)) ^ rect(-100, -100, -50.5, 100)
def shrink_x(s, d):   # prism along x, moved in by d on all sides (y and z)
    return m.Manifold.batch_boolean([s.translate((0, a, c)) for a in (-d, d) for c in (-d, d)], m.OpType.Intersect)
tongue = m.Manifold.batch_boolean([usb_tun.translate((0, a, c)) for a in (-.2, .2) for c in (0, -.2)], m.OpType.Intersect) ^ prism(_ring + lidCS.offset(.3, RND), USB_SILL, 40) ^ prism(flipL.offset(-1.2, RND), 0, 40)
RIBS = [(-58.4, USB_Y - USB_W / 2 + .3), (-56.1, USB_Y - USB_W / 2 + .3), (-53.9, USB_Y + USB_W / 2 - .3), (-51.7, USB_Y + USB_W / 2 - .3)]
crush = munion(prism(circ(x, y, .45, 12), USB_SILL, USB_SILL + 11.5) for x, y in RIBS)
for x, y in RIBS: assert (prism(circ(x, 2 * USB_Y - y if False else y + (.5 if y < USB_Y else -.5), .3, 12), USB_SILL + 1, USB_SILL + 10) - tongue).volume() < 1e-6, ('rib not on the tongue', x, y)
lid += tongue + crush
lid -= shrink_x(dc_tun, -.01) ^ flipper_solid(flipL, 1.5)       # room for the end of a barrel plug that stays inside
lid_print = lid.translate((0, 0, -USB_SILL))

# ---- face (built exterior-down: z = 0 is the outside surface, as printed) --------------------
def face_cs(zt): return core.offset(-front_inset(zt), RND) + base.offset(-max(0., zt - (Z_OUT - 1.2)), RND)
plate13 = stackup(lambda zp: face_cs(Z_OUT - zp), steps(0, FACE_T))
face_print = plate13 - prism(openings.offset(.4, RND), -1, .4) - prism(openings, -1, FACE_T + 1)
face_print += prism(boss_cs - holes, FACE_T - .01, FACE_T + COLLAR) + munion(post(p) for p in BOLTS13)
face_print -= prism(dots(BOLTS13, PILOT_D / 2), FACE_T + 1.1, 60)                 # blind: the outside of the panel stays whole
face_print -= prism(mask_keys + belly_keys, -.5, 3.5) + prism(foot_windows, -1, 4) + prism(slots, -.1, 2.9) + prism(slots.offset(.62), .65, 2.85)
face = to_tray(face_print)


# ---- belly (z = 0 is the face exterior) ------------------------------------------------------
def q(u): return 1 - np.sqrt(max(0.0, 1 - min(1.0, max(0.0, u)) ** 2))
BH, RM = 7.0, 19.0
foot_b = R(84, 48, 10, 0, -6) + E(35, 18, 0, -20)
assert (foot_b - face_cs(Z_OUT)).area() < 1e-6 and (A.mask.slice(.1) - face_cs(Z_OUT)).area() < 1e-6
_zz = np.linspace(0, BH, 36)
pillow = munion(solid(foot_b.offset(-RM * q((a + c) / 2 / BH), RND), c - a + .01, a) for a, c in zip(_zz, _zz[1:])).refine_to_length(1.5)
def _tummy(p):
    out = p.copy(); out[:, 2] *= 1 + .55 * np.exp(-((p[:, 1] + 21) / 17) ** 2) * np.exp(-(p[:, 0] / 34) ** 2); return out
pillow = pillow.warp_batch(_tummy)
win = window.offset(.65, RND)
belly = pillow - prism(A.clear + win, -1, 16) - m.Manifold.batch_hull([solid(win, .1, 1.5), solid(win.offset(6.5, RND), .1, 13)]) - prism(belly_keys, -.1, 1.2)
def belly_h(x, y):
    c = pillow ^ prism(circ(x, y, .12, 8), -1, 30); return 0. if c.is_empty() else c.bounding_box()[5]

# ---- buttons: tops follow the belly, legends engraved ----------------------------------------
PR, RST_DOWN, ENGRAVE, CLAMP = 1.8, 1.0, .6, 2.6
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
def glyph(ch, height):
    tp = TextPath((0, 0), ch, size=10, prop=FontProperties(fname='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
    from shapely.geometry import Polygon as _P
    from shapely.geometry.polygon import orient
    g = _P()
    for p in tp.to_polygons():
        if len(p) >= 4: g = g.symmetric_difference(_P(p).buffer(0))      # even-odd: counters become holes
    rings = []
    for part in (g.geoms if hasattr(g, 'geoms') else [g]):
        part = orient(part, 1.0); rings.append(np.asarray(part.exterior.coords)[:-1]); rings += [np.asarray(i.coords)[:-1] for i in part.interiors]
    cs = m.CrossSection(rings)
    x0, y0, x1, y1 = cs.bounds(); k = height / (y1 - y0)
    return cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k, k))
def legend13(name):
    if name == 'SELECT': return glyph('S', 4.6)
    if name == 'RST': return glyph('R', 3.1)
    return m.CrossSection([[(-1.86, -1.06), (1.86, -1.06), (0, 1.27)]]).offset(.12, RND).rotate(dict(UP=0, DOWN=180, LEFT=90, RIGHT=-90)[name])
BUTTON_COLOR = dict(SELECT='#ff8a32', LEFT='#8fd3f4', UP='#8fd3f4', DOWN='#8fd3f4', RIGHT='#8fd3f4', RST='#273448')
def cap_heights(name):
    cx, cy = S(*SW[name]); hs = [belly_h(x, y) for x, y in pts(cap_cs(name, HOLE_CLR + .5))[::4]] + [belly_h(cx, cy)]
    return min(hs), max(hs)
CAP_H = {k: cap_heights(k) for k in ALL}
def under(name, lift):
    """everything below the top surface of a button, in the tray frame"""
    cx, cy = S(*SW[name]); big = circ(cx, cy, 9)
    if name == 'RST': return prism(big, 0, Z_OUT + CAP_H[name][0] - RST_DOWN + lift)
    return (pillow.translate((0, 0, Z_OUT + PR + lift)) ^ prism(big, 0, 80)) + prism(big, 0, Z_OUT + PR + lift + .01) + prism(big, 0, Z_OUT + CAP_H[name][1] + PR - CLAMP + lift)
def plunger13(name, dl=0.):
    """in the tray frame, resting on the switch; dl lengthens or shortens the stem"""
    cx, cy = S(*SW[name])
    col = munion(prism(cap_cs(name, -e), Z_SW, 80) ^ under(name, dl - d) for e, d in ((0, .5), (.17, .33), (.34, .16), (.5, 0)))
    p = col + prism(flange_cs(name), Z_SW, Z_SW + FLANGE_T)
    return p - (prism(legend13(name).translate((cx, cy)), 0, 80) ^ (under(name, dl + .5) - under(name, dl - ENGRAVE)))
def plunger_set13(dl=0.): return {k: plunger13(k, dl) for k in ALL}
def plate13_of(parts, names):
    out = []
    for i, k in enumerate(names):
        cx, cy = S(*SW[k]); out.append(parts[k].translate((-cx + 14 * i - 7 * (len(names) - 1), -cy, -Z_SW)))
    return munion(out)

# ---- beak: same footprint and clips as before, twice as tall so that it shows from the side --
BEAK_SC = 2.2
_old = A.plain.translate((0, 0, -5.4)).scale((1, 1, BEAK_SC))
BEAK_H = _old.bounding_box()[5]
# v14: the tip is a round dome (2.2 mm radius or more in every direction) instead of a narrow ridge
_tip = m.Manifold.sphere(1, 64).scale((3.2, 2.2, 2.2)).translate((0, -1.25, BEAK_H - 2.2))
beak_body = ((_old ^ prism(rect(-12, -12, 12, 12), -1, 6.2)) + _tip).hull()
assert abs(beak_body.bounding_box()[5] - BEAK_H) < .02 and (beak_body.slice(.05) - _old.slice(.05)).area() < .02
beak13 = beak_body.translate((0, 0, 5.4)) + A.pair(A.clip)
trim13 = [('Belly', belly, A.ice, 0), ('Mask', A.mask, A.ice, 0), ('Eyes', A.eyes, A.navy, 2.8), ('Cheeks', A.cheeks, A.rose, 2.8), ('Beak', beak13.translate((0, 33, 0)), A.peach, -2.6)]

if __name__ == '__main__':
    print('DMAX', round(DMAX, 2), 'RBK', round(RBK, 2), 'ZF', round(ZF, 2), 'front bevel at face', round(front_inset(Z_OUT), 2))
    print('back rounding by direction (deg: mm):', {int(a): round(float(_gap[int(a * 2)]), 1) for a in range(0, 360, 15)})
    print('tray', round(tray.volume()/1000,1), 'face', round(face.volume()/1000,1), 'door', round(door.volume()/1000,1), 'lid', round(lid.volume()/1000,1), [len(mesh(p).split(only_watertight=False)) for p in (tray, face, door, lid)])
    print('belly', [round(v,1) for v in belly.bounding_box()], 'caps', {k:(round(a,1),round(c,1)) for k,(a,c) in CAP_H.items()}, 'beak', [round(v,1) for v in beak13.bounding_box()])
    print('flipper', [round(v, 1) for v in flipL.bounds()], 'shell', [round(v, 1) for v in shell.bounding_box()], 'volume', round(shell.volume() / 1000, 1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(16, 9))
    def draw(a, cs, **k):
        for p in cs.to_polygons(): p = np.vstack([p, p[:1]]); a.plot(p[:, 0], p[:, 1], **k)
    draw(ax[0], outline, color='k', lw=1); draw(ax[0], core + base + flips, color='r', lw=1); draw(ax[0], K0, color='b', lw=1); draw(ax[0], pocketCS, color='g'); draw(ax[0], well, color='g')
    for z in (0, 2, 4, 6, 9, 12, 16): draw(ax[1], shell_cs(z), color='gray', lw=.6)
    draw(ax[1], shell_cs(22), color='k'); draw(ax[1], pocketCS, color='g'); draw(ax[1], well, color='g')
    for a in ax: a.set_aspect('equal'); a.grid(alpha=.3)
    fig.savefig('v13_outline.png', dpi=70, bbox_inches='tight')
