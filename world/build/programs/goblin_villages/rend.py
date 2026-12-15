"""render a W region: iso with real shapes. rot 0: seen from SE (+x,+z); rot 2: from NW; 1/3 the other corners"""
import importlib.util
from PIL import Image, ImageDraw
sp = importlib.util.spec_from_file_location('bpx', 'C:/ttl/scratch/wt-goblins/tools/blueprint.py'); bpx = importlib.util.module_from_spec(sp); sp.loader.exec_module(bpx)
EXTRA = {'thatch': (205, 172, 88), 'packed_mud': (142, 107, 80), 'mud': (62, 58, 62), 'mangrove_roots': (86, 66, 40), 'dark_oak_log': (60, 44, 26), 'dark_oak_wood': (60, 44, 26), 'dark_oak_leaves': (38, 82, 28), 'oak_leaves': (62, 115, 45), 'spruce_log': (84, 60, 36), 'stripped_oak': (178, 144, 88), 'stripped_spruce': (122, 92, 56), 'stripped_dark_oak': (98, 74, 48), 'cobweb': (230, 230, 235), 'campfire': (240, 130, 40), 'torch': (255, 210, 90), 'dead': (150, 130, 110), 'moss_block': (92, 112, 46), 'moss_carpet': (92, 112, 46), 'grass_block': (106, 158, 66), 'dirt_path': (162, 134, 76), 'potato': (90, 160, 60), 'beet': (130, 60, 50), 'wheat': (205, 180, 80), 'sweet_berry': (50, 110, 50), 'bone': (228, 222, 200), 'skull': (225, 222, 210), 'water': (62, 108, 205), 'mushroom': (190, 60, 50), 'brown_mushroom': (150, 115, 85), 'smoker': (95, 85, 75), 'composter': (130, 90, 50), 'barrel': (134, 98, 58), 'chest': (165, 115, 45), 'dripstone': (134, 107, 92), 'sugar_cane': (130, 190, 90), 'gravel': (135, 128, 125), 'coarse_dirt': (118, 84, 58), 'rooted_dirt': (142, 104, 76), 'fern': (80, 130, 60), 'tall_grass': (100, 155, 62), 'short_grass': (106, 160, 66), 'tuff': (108, 110, 102), 'podzol': (92, 64, 34), 'mycelium': (111, 99, 105)}
H = {'north': (0, 0, 16, 8), 'south': (0, 8, 16, 16), 'west': (0, 0, 8, 16), 'east': (8, 0, 16, 16)}


def color(s):
    n = s.split('[')[0].split(':')[-1]; b = None
    if n.endswith(('_banner', '_carpet', '_wool', '_terracotta')) and n != 'moss_carpet':
        return bpx._color('minecraft:' + n.replace('_wall_banner', '_wool').replace('_banner', '_wool'))
    for k, c in EXTRA.items():
        if k in n and (b is None or len(k) > len(b[0])): b = (k, c)
    return b[1] if b else bpx._color('minecraft:' + n)


def props(s): return dict(k.split('=') for k in s[s.index('[') + 1:-1].split(',')) if '[' in s else {}


CROSS = ('grass', 'fern', 'flower', 'poppy', 'dandelion', 'tulip', 'mushroom', 'bush', 'potatoes', 'beetroots', 'wheat', 'sugar_cane', 'daisy', 'bluet', 'sapling', 'orchid', 'allium', 'hipokute', 'baffledil', 'cobweb', 'carrots', 'petals')


def shape(s):
    """boxes (x1,y1,z1,x2,y2,z2) in 1/16"""
    n = s.split('[')[0].split(':')[-1]; p = props(s)
    if n.endswith('_stairs'):
        bot = p.get('half') == 'bottom'; h = H[p.get('facing', 'north')]
        return [(0, 0, 0, 16, 8, 16) if bot else (0, 8, 0, 16, 16, 16), (h[0], 8 if bot else 0, h[1], h[2], 16 if bot else 8, h[3])]
    if n.endswith('_slab'): return [(0, 0, 0, 16, 16, 16) if p.get('type') == 'double' else (0, 8, 0, 16, 16, 16) if p.get('type') == 'top' else (0, 0, 0, 16, 8, 16)]
    if n.endswith(('_fence', '_wall')) or n == 'iron_bars':
        t = 6 if n.endswith('_fence') else 4; o = [(t, 0, t, 16 - t, 16, 16 - t)]
        for d, b in (('north', (6, 0, 10, 8)), ('south', (6, 8, 10, 16)), ('west', (0, 6, 8, 10)), ('east', (8, 6, 16, 10))):
            if p.get(d) in ('true', 'low', 'tall'): o.append((b[0], 4 if t == 6 else 0, b[1], b[2], 14, b[3]))
        return o
    if n.endswith('_trapdoor'):
        if p.get('open') == 'true': return [{'north': (0, 0, 13, 16, 16, 16), 'south': (0, 0, 0, 16, 16, 3), 'west': (13, 0, 0, 16, 16, 16), 'east': (0, 0, 0, 3, 16, 16)}[p['facing']]]
        return [(0, 0, 0, 16, 3, 16) if p.get('half') == 'bottom' else (0, 13, 0, 16, 16, 16)]
    if n.endswith('_carpet') or n == 'snow': return [(0, 0, 0, 16, 2, 16)]
    if n.endswith('_bed'): return [(0, 0, 0, 16, 9, 16)]
    if n == 'campfire': return [(0, 0, 0, 16, 7, 16), (4, 7, 4, 12, 13, 12)]
    if n in ('torch', 'soul_torch', 'end_rod'): return [(7, 0, 7, 9, 10, 9)]
    if n == 'wall_torch': return [{'north': (7, 3, 12, 9, 13, 16), 'south': (7, 3, 0, 9, 13, 4), 'west': (12, 3, 7, 16, 13, 9), 'east': (0, 3, 7, 4, 13, 9)}[p['facing']]]
    if n == 'lantern': return [(5, 0, 5, 11, 9, 11)]
    if n == 'chain': return [(7, 0, 7, 9, 16, 9)]
    if n.endswith(('_wall_banner', '_wall_fan', 'wall_sign', 'wall_skull')): return [{'north': (1, 0, 14, 15, 15, 16), 'south': (1, 0, 0, 15, 15, 2), 'west': (14, 0, 1, 16, 15, 15), 'east': (0, 0, 1, 2, 15, 15)}[p['facing']]]
    if n.endswith(('_sign', '_banner')): return [(7, 0, 7, 9, 9, 9), (0, 8, 7, 16, 16, 9)]
    if n.endswith(('skull', 'flower_pot')): return [(4, 0, 4, 12, 8, 12)]
    if n == 'water': return [(0, 0, 0, 16, 14, 16)]
    if n in ('farmland', 'dirt_path'): return [(0, 0, 0, 16, 15, 16)]
    if n == 'pointed_dripstone': return [(5, 0, 5, 11, 12, 11)]
    if n == 'ladder': return [{'north': (0, 0, 14, 16, 16, 16), 'south': (0, 0, 0, 16, 16, 2), 'west': (14, 0, 0, 16, 16, 16), 'east': (0, 0, 0, 2, 16, 16)}[p['facing']]]
    if any(k in n for k in CROSS) and not n.endswith('_block') and n != 'mushroom_stem': return [(4, 0, 4, 12, 16 if 'sugar' in n or 'cobweb' in n else 9, 12)]
    return [(0, 0, 0, 16, 16, 16)]


def iso(w, box, out, rot=0, S=14, noleaves=False, cut=None):
    x1, y1, z1, x2, y2, z2 = box; nx, nz = x2 - x1 + 1, z2 - z1 + 1; B = {}

    def T(bx):
        a, b, c, d, e, f = bx
        for _ in range(rot): a, c, d, f = 16 - f, a, 16 - c, d
        return a, b, c, d, e, f

    def P(x, z):
        for k in range(rot): x, z = (nz, nx)[k % 2] - 1 - z, x
        return x, z
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(y1, y2 + 1):
                s = w.get(x, y, z); n = s.split('[')[0].split(':')[-1]
                if n in ('air', 'cave_air', 'light'): continue
                if noleaves and (n.endswith('_leaves') and 'persistent=true' not in s or n.endswith(('_log', 'mushroom_block', 'mushroom_stem')) and (x, y, z) not in w.ed): continue
                if cut and y > cut(x, z): continue
                X, Z = P(x - x1, z - z1); B[(X, y - y1, Z)] = s
    hx, hy, hv = S, S // 2, int(S * 1.15)
    mx, mz = (nx, nz) if rot % 2 == 0 else (nz, nx); ox = mz * hx + 4; oy = (y2 - y1 + 1) * hv + 4
    im = Image.new('RGB', ((mx + mz) * hx + 8, (mx + mz) * hy + (y2 - y1 + 1) * hv + 8), (196, 214, 232)); d = ImageDraw.Draw(im); cc = {}; sc = {}
    for s in set(B.values()): sc[s] = shape(s); cc[s] = color(s)
    full = {p for p, s in B.items() if sc[s] == [(0, 0, 0, 16, 16, 16)] and 'leaves' not in s}
    for p in sorted(B, key=lambda q: (q[0] + q[2], q[1])):
        x, y, z = p
        if (x + 1, y, z) in full and (x, y + 1, z) in full and (x, y, z + 1) in full: continue
        s = B[p]; base = cc[s]; j = .94 + .12 * ((x * 73856093 ^ y * 19349663 ^ z * 83492791) % 100) / 100
        for bx in sc[s]:
            a, b, c, dd, e, g = [v / 16 for v in T(bx)]
            q = lambda X, Y, Z: ((x + X - z - Z) * hx + ox, (x + X + z + Z) * hy - (y + Y) * hv + oy)
            for k, pl in ((1.0, (q(a, e, c), q(dd, e, c), q(dd, e, g), q(a, e, g))), (.80, (q(a, e, g), q(dd, e, g), q(dd, b, g), q(a, b, g))), (.62, (q(dd, e, g), q(dd, e, c), q(dd, b, c), q(dd, b, g)))):
                d.polygon(pl, fill=tuple(int(min(255, v * k * j)) for v in base))
    im.save(out); return im.size


def sheet(files, out, cols=2):
    ims = [Image.open(f) for f in files]; w = max(i.width for i in ims); h = max(i.height for i in ims); r = (len(ims) + cols - 1) // cols
    o = Image.new('RGB', (w * cols, h * r), (255, 255, 255))
    for k, i in enumerate(ims): o.paste(i, ((k % cols) * w, (k // cols) * h))
    o.save(out)
