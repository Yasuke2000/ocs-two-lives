"""vol_after.npy -> plan_top.png (top block colours with hillshade) + plan_side.png (east elevation of the summit) +
terrain heights with the buildings for view.py (plan_view.pkl)"""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from PIL import Image
V = np.load(HERE + sys.argv[1] if len(sys.argv) > 1 else HERE + 'vol_after.npy')
M = json.load(open(HERE + 'vol_after_pal.json')); pal = M['pal']; y0, x0, z0 = M['y0'], M['x0'], M['z0']
air = np.array([p.split('[')[0] in ('minecraft:air', 'minecraft:cave_air') for p in pal])
NY, NZ, NX = V.shape
nz = ~air[V]
top = NY - 1 - np.argmax(nz[::-1], axis=0)
tb = np.take_along_axis(V, top[None], 0)[0]
COL = {'stone': (125, 125, 125), 'andesite': (136, 136, 137), 'tuff': (108, 109, 102), 'calcite': (223, 224, 220),
       'diorite': (188, 188, 188), 'cobblestone': (110, 110, 110), 'gravel': (131, 127, 126), 'grass_block': (95, 140, 60),
       'dirt': (134, 96, 67), 'coarse_dirt': (119, 85, 59), 'snow': (240, 245, 250), 'snow_block': (240, 245, 250),
       'quartz': (235, 230, 222), 'gold': (246, 208, 61), 'leaves': (60, 100, 40), 'water': (50, 80, 170), 'stone_brick': (122, 121, 122),
       'polished_andesite': (132, 134, 133), 'sand': (219, 207, 163), 'log': (100, 80, 50), 'glass': (140, 200, 230), 'lantern': (255, 200, 80)}
def col(p):
    n = p.split('[')[0].replace('minecraft:', '')
    for k in ('gold', 'quartz', 'snow', 'leaves', 'water', 'glass', 'lantern', 'stone_brick', 'grass_block', 'coarse_dirt', 'polished_andesite',
              'calcite', 'diorite', 'andesite', 'tuff', 'cobblestone', 'gravel', 'dirt', 'sand', 'log'):
        if k in n:
            return COL[k]
    return COL.get(n, (150, 120, 150))
pc = np.array([col(p) for p in pal], float)
rgb = pc[tb]
h = (top + y0).astype(float)
gz, gx = np.gradient(h)
shade = np.clip(0.8 + (-gx - gz) * 0.05, 0.4, 1.3)
im = Image.fromarray(np.clip(rgb * shade[..., None], 0, 255).astype(np.uint8))
im.save(HERE + 'plan_top.png')
# crop around the summit, scaled x3
c = im.crop((-4420 - x0, -915 - z0, -4200 - x0, -840 - z0)).resize((660, 225), Image.NEAREST)
c.save(HERE + 'plan_top_summit.png')
# east elevation (looking west): for each (y, z) the first non-air block from the east
sub = nz[:, :, :]
first = np.argmax(sub[:, :, ::-1], axis=2)            # index from the east
has = sub.any(2)
blk = np.take_along_axis(V[:, :, ::-1], first[..., None], 2)[..., 0]
el = pc[blk] * (0.55 + 0.45 * np.clip(1 - first / 260, 0, 1))[..., None]
el[~has] = (190, 210, 235)
el = el[::-1]
Image.fromarray(np.clip(el, 0, 255).astype(np.uint8)).save(HERE + 'plan_side.png')
save_pkl(dict(Hn=top + y0 + 1, x0=x0, z0=z0, dom=np.ones_like(top, bool)), 'plan_view.pkl')
