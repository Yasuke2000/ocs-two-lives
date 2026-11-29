"""House templates for the new town: Towns and Towers (kaisyn) Iberian + Mediterranean houses from templates/*.nbt and
our own stone-house kit cut out of programs/laura/town.json. Each template: size, blocks {(x,y,z): state} (air kept),
door(s) (x, y, z, facing) and the ground level gy (the y of the layer the door stands on, minus 1)."""
import sys, json, re
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import program
from blueprint import from_structure
from pathlib import Path
from lv import HERE

TPL = Path('C:/ttl/r2-src/world/build/programs/laura_v2/templates')
# stone roof swap for the Iberian set (owner rule: reject mostly-wood houses; our interpretation keeps the T&T geometry)
ROOF_SWAP = {'minecraft:spruce_slab': 'minecraft:brick_slab', 'minecraft:spruce_stairs': 'minecraft:brick_stairs'}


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


def load_tt(key, swap=False):
    bp = from_structure(key, TPL / f'{key}.nbt')
    blocks = {}
    for k, s in bp.blocks.items():
        n, p = props(s)
        if swap and n in ROOF_SWAP:
            s = s.replace(n, ROOF_SWAP[n], 1)
        blocks[k] = s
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
    r = dict(t, size=size, blocks=out, doors=doors(out))
    return r


def kit_houses():
    """our stone-house kit: the 15 houses of programs/laura/town.json (walls + roof + door groups), cut from its compile"""
    prog = json.load(open('C:/ttl/r2-src/world/build/programs/laura/town.json'))
    bp, _ = program.compile_program(prog)
    res = []
    ops = prog['ops']
    for i, o in enumerate(ops):
        if o['op'] == 'roof':
            (x1, y, z1), (x2, _, z2) = o['from'], o['to']
            # house box: roof extent, from the floor layer (y 4 = foundation) to roof top (+ (width/2) + 1)
            top = y + (min(x2 - x1, z2 - z1) // 2) + 2
            blocks = {}
            for (x, yy, z), s in bp.blocks.items():
                if x1 <= x <= x2 and z1 <= z <= z2 and 4 <= yy <= top:
                    blocks[(x - x1, yy - 4, z - z1)] = s
            # fill unset cells of the box with air so the stamp clears the site inside the box
            for x in range(x2 - x1 + 1):
                for z in range(z2 - z1 + 1):
                    for yy in range(1, top - 4 + 1):
                        blocks.setdefault((x, yy, z), 'minecraft:air')
            res.append(dict(name=f'kit_house_{len(res) + 1:02d}', size=(x2 - x1 + 1, top - 4 + 1, z2 - z1 + 1), blocks=blocks,
                            doors=doors(blocks)))
    return res


TT_IBERIAN = ['iberian_large_house_1', 'iberian_large_house_2'] + [f'iberian_medium_house_{i}' for i in (1, 2, 3, 4, 5, 6)] + \
             ['iberian_small_house_1', 'iberian_small_house_2']
TT_MED = ['corner_med_small_house_1', 'corner_med_small_house_2'] + [f'regular_med_{n}' for n in (
    'armorer_and_weaponsmith_1', 'butcher_1', 'cartographer_1', 'farmer_and_mason_1', 'fisher_1', 'fletcher_and_toolsmith_1',
    'large_house_1', 'large_house_2', 'large_house_3', 'leatherworker_1', 'library_1', 'medium_house_1', 'medium_house_2',
    'shepherd_1', 'small_house_1', 'small_house_2', 'small_house_3', 'small_house_4', 'small_house_5')]


def all_templates():
    T = {}
    for k in TT_IBERIAN:
        T[k] = load_tt('tt_iberian_houses_' + k, swap=True)
    T['iberian_temple_1'] = load_tt('tt_iberian_houses_iberian_temple_1', swap=True)
    T['iberian_meeting_point_1'] = load_tt('tt_iberian_town_centers_iberian_meeting_point_1')
    T['iberian_lamp_post_1'] = load_tt('tt_iberian_iberian_lamp_post_1')
    for k in TT_MED:
        T[k] = load_tt('tt_mediterranean_houses_' + k)
    T['med_small_stall_1'] = load_tt('tt_mediterranean_houses_corner_med_small_stall_1')
    for k in ['wheat_1', 'carrot_1', 'potato_1', 'beetroot_1', 'wheat_2', 'carrot_2', 'potato_2', 'beetroot_2']:
        T['dwarf_field_' + k] = load_tt('tensura_dwarf_field_' + k)
    T['dwarf_village_farm_hut'] = load_tt('tensura_dwarf_village_farm_hut')
    for t in kit_houses():
        T[t['name']] = t
    return T


if __name__ == '__main__':
    T = all_templates()
    for k, t in T.items():
        ys = sorted({y for (x, y, z), s in t['blocks'].items() if not s.endswith('air')})
        print(f"{k:40s} {str(t['size']):14s} doors {t['doors']} ymin {ys[0] if ys else None}")
