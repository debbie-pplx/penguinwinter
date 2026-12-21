"""Layer-by-layer printability check: floating islands and unsupported areas, in print orientation."""
import sys
from penguin12 import *
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.validation import make_valid
def layer(part, z):
    cs = part.slice(z)
    if cs.is_empty(): return Polygon()
    out = []
    for p in cs.decompose():
        rings = sorted(p.to_polygons(), key=lambda r: -abs(Polygon(r).area))
        out.append(make_valid(Polygon(rings[0], rings[1:])))
    return unary_union(out)
def check(name, part, h, max_island=0.3, reach=0.45, report=4.0):
    z0, z1 = part.bounding_box()[2], part.bounding_box()[5]
    prev = None; worst = []; islands = []
    for z in np.arange(z0 + h / 2, z1, h):
        cur = layer(part, z)
        if prev is not None and not cur.is_empty:
            for g in (cur.geoms if hasattr(cur, 'geoms') else [cur]):
                if g.area > max_island and g.intersection(prev).area < 1e-4:
                    islands.append((round(z, 2), round(g.area, 1), [round(v, 1) for v in g.bounds]))
            un = cur.difference(prev.buffer(reach))
            for g in (un.geoms if hasattr(un, 'geoms') else [un]):
                if g.area > report: worst.append((round(z, 2), round(g.area, 1), [round(v, 1) for v in g.bounds]))
        prev = cur
    print(f'{name}: {len(islands)} floating islands, {len(worst)} unsupported spans over {report} mm2')
    for w in islands: print('   ISLAND', w)
    for w in worst: print('   span', w)
    return islands, worst
if __name__ == '__main__':
    bad = 0
    for name, part, h in (('1-Tray', tray, .2), ('2-Face', face_print, .2), ('8-Rear-shell', frame_print, .16), ('9-Back-cover', door_print, .2)):
        isl, _ = check(name, part, h); bad += len(isl)
    assert bad == 0
