from matplotlib.colors import to_rgb
from PIL import Image
import numpy as np, trimesh
import build_penguin_enclosure as b
BG = '#e8eff8'
def shot(ms, deg, el, g=.65, w=1000, h=900):
    T = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]) @ trimesh.transformations.rotation_matrix(np.radians(deg), [0, 1, 0])
    im = b.rasterize_scene_zbuf([(t.copy().apply_transform(T), to_rgb(c), 0) for n, t, c in ms], el, -90, w, h, bg_rgb=to_rgb(BG))
    bg = np.all(abs(im - np.array(to_rgb(BG))) < 1e-5, axis=2)
    return Image.fromarray((np.where(bg[..., None], im, np.clip(im, 0, 1) ** g) * 255).clip(0, 255).astype('uint8'))
def sheet(ims, cols):
    w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
    out = Image.new('RGB', (w * cols, h * rows), BG)
    for i, im in enumerate(ims): out.paste(im, ((i % cols) * w, (i // cols) * h))
    return out
