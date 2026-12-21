"""Pictures and 3D models of Winter Penguin v14."""
import sys
from penguin14 import *
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals
from matplotlib.colors import to_rgb
from PIL import Image, ImageDraw, ImageFont
import shot13
NAVY, TANG, IVORY, PINK, BLUE = '#273448', '#ff8a32', '#fff9ee', '#ff91ad', '#8fd3f4'
st = stack(); P = plunger_set13()
col = dict(uno='#1f7a8c', usb='#b9c0c8', jack='#30343a', headers='#22252a', shield='#20242b', switch_bodies='#b9c0c8', actuators='#15171a', lcd_pcb='#2e8b57',
           bezel='#15171a', glass='#377bea', lcd_pins='#c9b037', pot='#2f7ced', icsp='#c9b037')
cell = prism(rect(BX0 + CLR, PY0 + CLR, BX0 + CLR + BAT[0], PY0 + CLR + BAT[1]), ZB, ZB + BAT[2])
snap = prism(rect(BX0 - 6.0, PY0 + 2.0, BX0 + CLR, PY1 - SNAP_TOP - 1.2), ZB + 1.0, ZB + BAT[2] - 1.0)
def paint(k):
    cx, cy = S(*SW[k])
    return prism(legend13(k).translate((cx, cy)), 0, 80) ^ (under(k, -ENGRAVE + .12) - under(k, -ENGRAVE - .05))
def screw(x, y, z_head, length, up):
    s = prism(circ(x, y, 2.75, 24), 0, 3.0) - prism(circ(x, y, 1.45, 6), 1.2, 3.1) + prism(circ(x, y, 1.5, 16), -length, 0.01)
    return (s if up else s.mirror((0, 0, 1))).translate((0, 0, z_head))
def parts(ex=0., door_open=0., lid_open=0., boards=True, battery=True, front=True, buttons=True, screws=True):
    out = [('Tray', tray, NAVY)]
    out.append(('Battery door', door.translate((0, 0, -30 * ex - door_open)), NAVY))
    out.append(('Port lid', lid.translate((-22 * ex - lid_open, 0, 0)), NAVY))
    for i, (x, y) in enumerate(BOLTS13):
        if screws: out.append((f'Screw {i}', screw(x, y, HEAD_H + (HEAD_D - 5.5) / 2, SCREW_L, False).translate((0, 0, -62 * ex - (door_open * 1.9 if (x, y) in UP else 0))), '#aeb6c2'))
    if battery:
        out.append(('9V battery', cell.translate((0, 0, -14 * ex - door_open * .45)), '#b8862c')); out.append(('Battery snap', snap.translate((0, 0, -14 * ex - door_open * .45)), '#171e29'))
    if boards:
        for k, c in col.items(): out.append((k, st[k].translate((0, 0, 30 * ex)), c))
    if buttons:
        for k, v in P.items():
            out.append((k, v.translate((0, 0, 55 * ex)), BUTTON_COLOR[k])); out.append((k + ' label', paint(k).translate((0, 0, 55 * ex)), IVORY if k == 'RST' else NAVY))
    if front:
        out.append(('Face', face.translate((0, 0, 78 * ex)), NAVY))
        for n, p, c, z in trim13:
            c = {A.ice: IVORY, A.navy: NAVY, A.rose: PINK, A.peach: TANG}[c]
            out.append((n, p.translate((0, 0, Z_OUT + z + ex * (98 if n in ('Belly', 'Mask') else 114))), c))
        for i in (-1, 1): out.append((f'Foot {i}', from_front(A.foot, i).translate((0, 0, 112 * ex)), TANG))
    return out
def meshes(pp): return [(n, mesh(p), c) for n, p, c in pp]
def glb(pp, name):
    sc = trimesh.Scene()
    for n, p, c in pp:
        t = mesh(p); t.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])); t.apply_scale(.001); t.unmerge_vertices()
        t.visual = TextureVisuals(material=PBRMaterial(name=n, baseColorFactor=list(to_rgb(c)) + [1.], roughnessFactor=.55, metallicFactor=0.))
        sc.add_geometry(t, node_name=n, geom_name=n)
    sc.export(str(OUT / name), include_normals=True)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans'
def label(im, text, sub=None):
    out = Image.new('RGB', (im.size[0], im.size[1] + 96), shot13.BG); out.paste(im, (0, 96))
    d = ImageDraw.Draw(out); d.text((30, 18), text, fill='#273448', font=ImageFont.truetype(F + '-Bold.ttf', 34))
    if sub: d.text((30, 60), sub, fill='#4b5a70', font=ImageFont.truetype(F + '.ttf', 23))
    return out
def cut(pp, x0):
    half = prism(rect(-200, -200, x0, 200), -100, 200)
    return [(n, p ^ half, c) for n, p, c in pp if not (p ^ half).is_empty()]
def cg():
    """rough balance: printed parts as 45 % dense PLA (3 walls, 12 % infill), boards 65 g, battery 45 g"""
    tot, mom = 0., np.zeros(3)
    for n, p, c in parts(boards=False, battery=False):
        if 'screw' in n or 'label' in n: continue
        t = mesh(p); mass = t.volume / 1000 * 1.24 * .45; tot += mass; mom += mass * t.center_mass
    printed = tot
    for mass, p in ((65., munion(st.values())), (45., cell)):
        t = mesh(p); tot += mass; mom += mass * t.center_mass
    c = mom / tot; seat = (base ^ rect(-100, -100, 100, -55.5)).bounds()
    zs = [z for z in np.arange(.1, Z_OUT, .2) if not (tray + face).slice(z).is_empty() and (tray + face).slice(z).bounds()[1] < -55.9]
    back_edge, front_edge = min(zs), max(zs)
    F_tip = tot / 1000 * 9.81 * (c[2] - back_edge) / (S(*SW['UP'])[1] + 56.0)
    print(f'printed parts about {printed:.0f} g, with boards and battery {tot:.0f} g; centre of mass x {c[0]:.1f}, {c[1] + 56:.1f} above the seat, {c[2]:.1f} from the back')
    print(f'seat reaches from {back_edge:.1f} to {front_edge:.1f}; a push of about {F_tip:.1f} N on a button tips it backward when it stands unheld (a 6 mm switch needs 1.6 to 2.6 N)')
    assert back_edge + 6 < c[2] < front_edge - 6 and abs(c[0]) < 12
    return tot, c, F_tip
if __name__ == '__main__':
    closed = meshes(parts()); W_, H_ = 1000, 900
    if 'quick' in sys.argv:
        ims = [shot13.shot(closed, d, e, w=700, h=640) for d, e in ((26, 14), (90, 8), (142, 14), (180, 10), (0, 88), (60, 14))]
        shot13.sheet(ims, 3).save('v14_quick.png'); sys.exit()
    cg()
    glb(parts(), 'Closed.glb'); glb(parts(ex=1.), 'Exploded.glb')
    views = [label(shot13.shot(closed, 26, 14, w=W_, h=H_), 'Front', 'no screws on the front; round blush, rounder beak tip'),
             label(shot13.shot(closed, 90, 6, w=W_, h=H_), 'Side', '38.9 mm body; belly and beak stand out in profile'),
             label(shot13.shot(closed, 142, 14, w=W_, h=H_), 'Back, three-quarter', 'every outside edge is rounded or bevelled'),
             label(shot13.shot(closed, 180, 8, w=W_, h=H_), 'Back', 'four M3 x 30 screws; the upper two also hold the battery door'),
             label(shot13.shot(closed, 0, 80, w=W_, h=H_), 'From above', 'how it sits in two hands'),
             label(shot13.shot(closed, -64, 12, w=W_, h=H_), 'Right side, three-quarter')]
    shot13.sheet(views, 3).save(OUT / 'Views.png')
    opened = meshes(parts(door_open=34., lid_open=24.))
    inside = [label(shot13.shot(opened, 150, 16, w=W_, h=H_), 'Door and lid off', 'two upper screws out: the 9V slides out of the head'),
              label(shot13.shot(meshes([q_ for q_ in parts() if q_[0] != 'Port lid']), 84, 6, w=W_, h=H_), 'Left side, port lid removed', 'USB above, battery plug below'),
              label(shot13.shot(meshes(cut(parts(), 2.0)), -90, 0, w=W_, h=H_), 'Cut through the middle', 'battery in the head, boards below'),
              label(shot13.shot(meshes(parts(front=False, buttons=False)), 0, 2, w=W_, h=H_), 'Front panel off', 'board pocket, battery lead slot, plug channel'),
              label(shot13.shot(meshes([q_ for q_ in parts() if q_[0] == 'Face' or q_[0].startswith('Screw')]), 152, 24, w=W_, h=H_), 'Front panel from behind', 'four posts take the screws; the outside skin stays whole'),
              label(shot13.shot(meshes(parts(ex=1.)), 40, 22, w=W_, h=H_), 'Exploded')]
    shot13.sheet(inside, 3).save(OUT / 'Inside.png')
