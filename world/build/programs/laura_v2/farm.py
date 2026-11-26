"""PLAN step 7: the old Laura site becomes laura_farm_village. Only the palace part goes: every cell the palace job
j20261124-001741-1 changed is put back to what its own undo snapshot holds (the live state before the palace), except the
cells the later town job j20261124-002047-5 set (the town stays); worldgen tree parts in that snapshot are not put back
(they would float) and its lava pool (1517,1577) comes back as water. The town's rear stair up to the palace terrace goes
too (its own snapshot). Then a small centrepiece on the freed ground: a village green with the town kit's well, two
Tensura dwarf-village field plots, the dwarf farm hut with hay as a barn, and a 3-wide lane from the eurazania_road end.
Writes farm_plan.pkl.   python farm.py"""
import sys, json, math
import numpy as np
from lv import *
from engine import Site, category, CAT_GROUND, CAT_AIR, CAT_LOG, CAT_LEAF, CAT_VINE, CAT_PLANT, CAT_LAVA, CAT_WATER, hashf, trail_mix
from kit import all_templates, rotate
sys.path.insert(0, 'C:/ttl/r2-src/tools')
import nbt

HIST = 'C:/ttl/own-world/server/world-ttl/ttl-bridge/history/'
S = Site('old_before.npz')
TP = all_templates()


def snap(job):
    r = nbt.read_gzip(HIST + job + '.snapshot.nbt')
    sx, sy, sz = r['size']; ox, oy, oz = r['origin']
    c = np.array(r['cells'], np.int32).reshape(sy, sz, sx)
    return r, c, (ox, oy, oz)


rp, cp, op = snap('j20261124-001741-1')      # palace
rt, ct, ot = snap('j20261124-002047-5')      # town
town_set = set()
for y, z, x in np.argwhere(ct >= 0):
    town_set.add((x + ot[0], y + ot[1], z + ot[2]))


def keep_back(state):
    """what goes back from a snapshot: tree parts -> air, lava -> water"""
    c = category(state)
    if c in (CAT_LOG, CAT_LEAF, CAT_VINE):
        return 'minecraft:air'
    if c == CAT_LAVA:
        return 'minecraft:water'
    return state


E = {}
stats = {'palace_cells': 0, 'kept_town': 0, 'tree_parts_dropped': 0, 'lava_to_water': 0}
for y, z, x in np.argwhere(cp >= 0):
    w = (x + op[0], y + op[1], z + op[2])
    if w in town_set:
        stats['kept_town'] += 1
        continue
    s0 = rp['palette'][cp[y, z, x]]
    s = keep_back(s0)
    if s != s0:
        stats['tree_parts_dropped' if 'water' not in s else 'lava_to_water'] += 1
    E[w] = s
    stats['palace_cells'] += 1
# the town's rear stair and its fill (x 1504..1514, z 1504..1508) led up to the palace terrace: back to before the town
rear = 0
for y, z, x in np.argwhere(ct >= 0):
    w = (x + ot[0], y + ot[1], z + ot[2])
    if 1504 <= w[0] <= 1514 and 1504 <= w[2] <= 1508:
        E[w] = keep_back(rt['palette'][ct[y, z, x]])
        rear += 1
stats['rear_stair_cells'] = rear
# a lava cell next to the restored area that the palace did not touch would stay lava: none expected, checked below
S.edits.update(E)


# ground after the restore, per column of the palace box
def top_ground(x, z):
    for y in range(110, 40, -1):
        s = S.state(x, y, z)
        if category(s) == CAT_GROUND:
            return y
    return None


# ---------------- centrepiece on the freed footprint (village green) ----------------
PLACED = []
GREEN_C = (1505, 1548)
gy = top_ground(*GREEN_C)
# well from programs/laura/town.json ops 34..42 (3 x 3 shaft, water, wall ring, posts, slab roof), lantern on a chain
well = {}
for dx in range(3):
    for dz in range(3):
        for dy in range(-4, 1):
            well[(dx, dy, dz)] = 'minecraft:stone_bricks'
        if (dx, dz) == (1, 1):
            for dy in range(-3, 1):
                well[(dx, dy, dz)] = 'minecraft:water'
        else:
            well[(dx, 1, dz)] = 'minecraft:stone_brick_wall'
        well[(dx, 4, dz)] = 'minecraft:spruce_slab[type=bottom,waterlogged=false]'
    for dz in range(3):
        pass
for (dx, dz) in ((0, 0), (2, 0), (0, 2), (2, 2)):
    well[(dx, 2, dz)] = 'minecraft:spruce_fence'
    well[(dx, 3, dz)] = 'minecraft:spruce_fence'
well[(1, 1, 1)] = 'minecraft:air'
well[(1, 2, 1)] = 'minecraft:air'
well[(1, 3, 1)] = 'minecraft:chain[axis=y,waterlogged=false]'
well[(1, 2, 1)] = 'minecraft:lantern[hanging=true,waterlogged=false]'
wx, wz = GREEN_C[0] - 1, GREEN_C[1] - 1
wcells = {(wx + dx, gy + dy, wz + dz): s for (dx, dy, dz), s in well.items()}
S.structs.append(dict(name='farm_village:well (town.json kit)', template='well', origin=[wx, gy, wz], size=[3, 9, 3], cells=wcells))
PLACED.append(dict(name='farm_village:well', template='programs/laura/town.json well (ops 34-42)', origin=[wx, gy - 4, wz], size=[3, 9, 3]))
# green: a ring of gravel path round the well (r 4) on grass
for dx in range(-6, 7):
    for dz in range(-6, 7):
        d = math.hypot(dx, dz)
        x, z = GREEN_C[0] + dx, GREEN_C[1] + dz
        if 3.5 <= d <= 5.0:
            E[(x, gy, z)] = trail_mix(x, gy, z)
            for k in range(1, 4):
                E.setdefault((x, gy + k, z), 'minecraft:air')
for (dx, dz) in ((-6, -6), (6, -6), (-6, 6), (6, 6)):
    x, z = GREEN_C[0] + dx, GREEN_C[1] + dz
    g_ = top_ground(x, z)
    E[(x, g_ + 1, z)] = 'minecraft:andesite_wall'
    E[(x, g_ + 2, z)] = 'minecraft:andesite_wall'
    E[(x, g_ + 3, z)] = 'minecraft:lantern[hanging=false,waterlogged=false]'


def place_flat(name, x1, z1, want_turns, label):
    t = rotate(TP[name], want_turns) if want_turns else TP[name]
    w, h, l = t['size']
    ys = [top_ground(x, z) for x in range(x1, x1 + w) for z in range(z1, z1 + l)]
    py = int(np.median(ys))
    for x in range(x1 - 1, x1 + w + 1):
        for z in range(z1 - 1, z1 + l + 1):
            g_ = top_ground(x, z)
            for y in range(py + 1, g_ + 1):
                E[(x, y, z)] = 'minecraft:air'
            for y in range(g_ + 1, py):
                E[(x, y, z)] = 'minecraft:dirt'
            if g_ != py:
                E[(x, py, z)] = 'minecraft:grass_block'
            for k in range(1, 6):
                E.setdefault((x, py + k, z), 'minecraft:air')
    cells = {(x1 + x, py + y, z1 + z): s for (x, y, z), s in t['blocks'].items() if not (y == 0 and s.endswith(':air'))}
    S.structs.append(dict(name=label, template=name, origin=[x1, py, z1], size=[w, h, l], cells=cells))
    PLACED.append(dict(name=label, template=name, origin=[x1, py, z1], size=[w, h, l]))
    return py


# two field plots west of the green and the farm hut with hay (barn) east of it (fields open to the west = the lane)
fy1 = place_flat('dwarf_field_potato_2', 1478, 1530, 0, 'farm_village:dwarf_field_potato_2')
fy2 = place_flat('dwarf_field_beetroot_2', 1478, 1544, 0, 'farm_village:dwarf_field_beetroot_2')
hy = place_flat('dwarf_village_farm_hut', 1520, 1546, 2, 'farm_village:dwarf_village_farm_hut (hay barn)')
for k, (dx, dz, dy) in enumerate(((3, 0, 1), (3, 1, 1), (3, 2, 1), (3, 0, 2), (3, 1, 2), (4, 0, 1))):
    E[(1520 + dx, hy + dy, 1546 + dz)] = 'minecraft:hay_block[axis=y]'
# lane from the eurazania_road end (apron at z 1497..1503) south to the green, 3 wide, Tempest-style surface
lane = []
for z in range(1504, GREEN_C[1] - 5):
    for x in (1504, 1505, 1506):
        g_ = top_ground(x, z)
        E[(x, g_, z)] = trail_mix(x, g_, z)
        for k in range(1, 4):
            if category(S.state(x, g_ + k, z)) != CAT_AIR:
                E[(x, g_ + k, z)] = 'minecraft:air'
        lane.append((x, g_, z))
S.edits = E
S.write_structs()
sp = S.support_pass()
diff = S.diff()
# lava check on the restored model in the old pool box
lava = [(x, y, z) for x in range(1500, 1536) for z in range(1560, 1596) for y in range(50, 71)
        if 'lava' in S.state(x, y, z)]
stats.update({'support_pass': sp, 'lava_left_in_pool_box': len(lava), 'green': [GREEN_C[0], gy, GREEN_C[1]],
              'lane_cells': len(lane)})
save_pkl(dict(edits=diff, structs=S.structs, placed=PLACED, stats=stats), 'farm_plan.pkl')
print(stats)
print('edits', len(E), 'changed', len(diff))
