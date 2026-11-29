"""Building kit for the terraces. Mods first (owner rule):
  * Towns and Towers 1.13.11 (kaisyn) birch_forest_romanian + flower_forest_japanese houses, extracted by templates.py into
    templates/ (gitignored, third-party), jigsaws -> final_state, entities dropped; elven material swap (our
    interpretation): dark wood/spruce -> birch, deepslate/cobble -> stone bricks, deepslate tile/brick roofs and the
    Romanian birch roofs -> prismarine bricks (Sarion's teal caps, as the old Elmine pavilions).
  * our own kit: the four white quartz pavilions with prismarine caps of programs/elmine/precinct.json (re-placed).
Each template: size, blocks {(x,y,z): state} (air kept), doors [(x,y,z,facing)], gy = door layer y."""
import sys, re
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import program
from blueprint import from_structure
from pathlib import Path

TPL = Path('C:/ttl/r2-src/world/build/programs/elmine_world_tree/templates')
SWAP_RO = [('cobbled_deepslate_stairs', 'stone_brick_stairs'), ('cobbled_deepslate_slab', 'stone_brick_slab'),
           ('cobbled_deepslate_wall', 'stone_brick_wall'), ('cobbled_deepslate', 'stone_bricks'),
           ('stripped_dark_oak_', 'stripped_birch_'), ('dark_oak_log', 'stripped_birch_log'), ('dark_oak_wood', 'stripped_birch_wood'),
           ('dark_oak_', 'birch_'),
           ('birch_stairs', 'prismarine_brick_stairs'), ('birch_slab', 'prismarine_brick_slab')]
SWAP_JP = [('stripped_spruce_log', 'stripped_birch_log'), ('stripped_mangrove_log', 'stripped_birch_log'),
           ('spruce_log', 'birch_log'), ('spruce_', 'birch_'), ('mangrove_', 'birch_'),
           ('deepslate_tile_stairs', 'prismarine_brick_stairs'), ('deepslate_tile_slab', 'prismarine_brick_slab'),
           ('deepslate_tile_wall', 'prismarine_wall'), ('deepslate_tiles', 'dark_prismarine'),
           ('deepslate_brick_stairs', 'prismarine_brick_stairs'), ('deepslate_brick_slab', 'prismarine_brick_slab'),
           ('deepslate_brick_wall', 'prismarine_wall'), ('deepslate_bricks', 'prismarine_bricks'),
           ('cobblestone_stairs', 'stone_brick_stairs'), ('cobblestone_slab', 'stone_brick_slab'),
           ('cobblestone_wall', 'stone_brick_wall'), ('mossy_cobblestone', 'mossy_stone_bricks'), ('cobblestone', 'stone_bricks')]
FACES = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}


def props(s):
    m = re.match(r'([^\[]+)(?:\[(.*)\])?', s)
    return m.group(1), dict(p.split('=') for p in m.group(2).split(',')) if m.group(2) else {}


def doors(blocks):
    out = []
    for (x, y, z), s in blocks.items():
        n, p = props(s)
        if n.endswith('_door') and p.get('half') == 'lower':
            out.append((x, y, z, p['facing']))
    return out


def swap(s, table):
    n = s.split('[')[0]
    for a, b in table:
        if a in n:
            return s.replace(a, b, 1)
    return s


def load_tt(key, table):
    bp = from_structure(key, TPL / f'{key}.nbt')
    blocks = {}
    for k, s in bp.blocks.items():
        s = s.split('{')[0]
        blocks[k] = swap(s, table)
    return dict(name=key, size=tuple(bp.size), blocks=blocks, doors=doors(blocks))


def rotate(t, turns):
    """clockwise quarter turns seen from above, as program.op_stamp"""
    w, h, l = t['size']
    out = {}
    for (x, y, z), s in t['blocks'].items():
        X, Z, W, L = x, z, w, l
        for _ in range(turns):
            X, Z, W, L = L - 1 - Z, X, L, W
        out[(X, y, Z)] = program.rotate_state(s, turns)
    size = (l, h, w) if turns % 2 else (w, h, l)
    r = dict(t, size=size, blocks=out)
    r['doors'] = doors(out) if t['doors'] else [(d[0], d[1], d[2], d[3]) for d in _rot_open(t, turns)]
    return r


def _rot_open(t, turns):
    """pavilions have no door: their 'open side' is stored as a pseudo door and rotated with the template"""
    w, h, l = t['size']
    res = []
    for (x, y, z, f) in t.get('open', []):
        X, Z, W, L = x, z, w, l
        dx, dz = FACES[f]
        for _ in range(turns):
            X, Z, W, L = L - 1 - Z, X, L, W
            dx, dz = -dz, dx
        res.append((X, y, Z, next(k for k, v in FACES.items() if v == (dx, dz))))
    return res


def pavilion(i):
    """the old Elmine pavilion (precinct.json): 5x5 smooth-quartz base, 4 quartz pillars, 7x7 slab roof, prismarine cap,
    hanging lantern; lectern (3) or enchanting table (1) in the middle. Box 7 x 8 x 7, floor layer y 0, door layer y 1."""
    b = {}
    for x in range(7):
        for z in range(7):
            for y in range(1, 8):
                b[(x, y, z)] = 'minecraft:air'
    for x in range(1, 6):
        for z in range(1, 6):
            b[(x, 0, z)] = 'minecraft:smooth_quartz'
    for x, z in ((1, 1), (5, 1), (1, 5), (5, 5)):
        for y in range(1, 5):
            b[(x, y, z)] = 'minecraft:quartz_pillar[axis=y]'
    for x in range(7):
        for z in range(7):
            b[(x, 5, z)] = 'minecraft:smooth_quartz_slab[type=bottom,waterlogged=false]'
    for x in range(2, 5):
        for z in range(2, 5):
            b[(x, 6, z)] = 'minecraft:prismarine_brick_slab[type=bottom,waterlogged=false]'
    b[(3, 4, 3)] = 'minecraft:lantern[hanging=true,waterlogged=false]'
    b[(3, 1, 3)] = 'minecraft:enchanting_table' if i == 3 else 'minecraft:lectern[facing=north,has_book=false,powered=false]'
    return dict(name=f'elmine_pavilion_{i + 1}', size=(7, 8, 7), blocks=b, doors=[], open=[(3, 1, 6, 'south')])


RO = ['small_house_1', 'small_house_3', 'small_house_4', 'medium_house_1', 'medium_house_2', 'large_house_1',
      'cartographer_and_library_1']
JP = ['small_house_2', 'small_house_6', 'small_house_5', 'library_1', 'temple_1', 'medium_house_1']


def all_templates():
    T = {}
    for k in RO:
        T['ro_' + k] = load_tt('tt_birch_forest_romanian_houses_birch_forest_' + k, SWAP_RO)
    for k in JP:
        T['jp_' + k] = load_tt('tt_flower_forest_japanese_houses_flower_forest_' + k, SWAP_JP)
    T['jp_lamp_1'] = load_tt('tt_flower_forest_japanese_flower_forest_lamp_1', SWAP_JP)
    for i in range(4):
        t = pavilion(i)
        T[t['name']] = t
    return T


if __name__ == '__main__':
    T = all_templates()
    for k, t in T.items():
        ys = sorted({y for (x, y, z), s in t['blocks'].items() if not s.endswith('air')})
        print(f"{k:32s} {str(t['size']):14s} doors {t['doors'] or t.get('open')} ymin {ys[0] if ys else None}")
