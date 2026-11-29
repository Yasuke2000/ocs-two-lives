"""laura_quarter generator: Laura's city quarter on the gate road below the palace (owner request 25/11/2026).
Reads the live capture before_blocks.npz (readall.py 1286 1268 1400 1484), grades the terraces, places the market
plaza (fountain, 6 stalls), the warriors' hall, the training arena, 11 houses (Towns and Towers Iberian / Mediterranean
in the palace's sandstone palette), streets, lanterns and greenery, fells the trees it disturbs and writes plan.pkl
({edits, structs, doors, npc, boxes, ...}) + vol_after.npy (the planned volume) for the checks. Nothing is sent here.

    python world/build/programs/laura_quarter/gen.py
"""
import sys, json, math
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *  # noqa
import engine as E2
from engine import hashf, CAT_AIR, CAT_GROUND, CAT_WATER, CAT_LOG, CAT_LEAF, CAT_PLANT, CAT_BUILT
from kit import all_templates, rotate

S = E2.Site('../laura_quarter/before_blocks.npz')
X0, Z0, Y0, NX, NZ, NY = S.x0, S.z0, S.y0, S.NX, S.NZ, S.NY
G = S.G
AIR = 'minecraft:air'
NOTES = []


def M():
    return np.zeros((NZ, NX), bool)


def rect(x1, z1, x2, z2):
    m = M()
    m[max(z1 - Z0, 0):z2 - Z0 + 1, max(x1 - X0, 0):x2 - X0 + 1] = True
    return m


def g(x, z):
    return int(G[z - Z0, x - X0])


# ------------------------------------------------------------------ materials
def sm(st, **p):
    if not p:
        return 'minecraft:' + st
    return 'minecraft:' + st + '[' + ','.join(f'{k}={v}' for k, v in sorted(p.items())) + ']'


def stairs(mat, facing, half='bottom'):
    return sm(mat + '_stairs', facing=facing, half=half, shape='straight', waterlogged='false')


def slab(mat, t='bottom'):
    return sm(mat + '_slab', type=t, waterlogged='false')


LANTERN = sm('lantern', hanging='false', waterlogged='false')
LANTERN_H = sm('lantern', hanging='true', waterlogged='false')
CHAIN = sm('chain', axis='y', waterlogged='false')
DLOG = sm('dark_oak_log', axis='y')
GRASS = sm('grass_block', snowy='false')
WATER = sm('water', level='0')
SWALL = 'minecraft:sandstone_wall'


def masonry(x, y, z):
    """terrace walls: cut sandstone courses every 4th row, sandstone / smooth sandstone between, rare terracotta"""
    if y % 4 == 0:
        return 'minecraft:cut_sandstone'
    r = hashf(x, y, z, 41)
    return 'minecraft:sandstone' if r < 0.62 else 'minecraft:smooth_sandstone' if r < 0.97 else 'minecraft:terracotta'


def paving(x, y, z):
    r = hashf(x, y, z, 43)
    return ('minecraft:smooth_sandstone' if r < 0.5 else 'minecraft:sandstone' if r < 0.74 else
            'minecraft:cut_sandstone' if r < 0.95 else 'minecraft:terracotta')


def lane_mix(x, y, z):
    r = hashf(x, y, z, 47)
    return ('minecraft:sandstone' if r < 0.34 else 'minecraft:smooth_sandstone' if r < 0.56 else
            'minecraft:packed_mud' if r < 0.76 else 'minecraft:coarse_dirt' if r < 0.88 else 'minecraft:mud_bricks')


# ------------------------------------------------------------------ cells we build (override terrain), named groups
B = {}
GROUP = {}          # (x,y,z) -> group name (structure the cell belongs to, for the per-structure 1:1)
CUR = ['misc']


def put(x, y, z, s, force=True):
    k = (int(x), int(y), int(z))
    if force or k not in B:
        B[k] = s
        GROUP[k] = CUR[0]


def fill(x1, y1, z1, x2, y2, z2, s):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                put(x, y, z, s(x, y, z) if callable(s) else s)


def door(x, y, z, facing, hinge='left', mat='dark_oak'):
    put(x, y, z, sm(mat + '_door', facing=facing, half='lower', hinge=hinge, open='false', powered='false'))
    put(x, y + 1, z, sm(mat + '_door', facing=facing, half='upper', hinge=hinge, open='false', powered='false'))


def lamp_post(x, y, z, h=2, mat=SWALL):
    """y = top block of the ground; post of h walls + lantern on top"""
    for k in range(1, h + 1):
        put(x, y + k, z, mat)
    put(x, y + h + 1, z, LANTERN)


def banner_pole(x, y, z, rot=0, colour='yellow', h=3):
    for k in range(1, h + 1):
        put(x, y + k, z, 'minecraft:dark_oak_fence')
    put(x, y + h + 1, z, sm(colour + '_banner', rotation=str(rot)))


def acacia(x, y, z, seed=0, h=5, kink=None):
    """small savanna acacia on a grass block at y (ground top): trunk, one kink, flat canopy"""
    put(x, y, z, GRASS)
    dx, dz = kink or [(1, 0), (-1, 0), (0, 1), (0, -1)][int(hashf(x, 0, z, seed) * 4) % 4]
    cx, cz = x, z
    for k in range(1, h + 1):
        if k == h - 1:
            cx, cz = cx + dx, cz + dz
        put(cx, y + k, cz, sm('acacia_log', axis='y'))
    top = y + h
    leaf = sm('acacia_leaves', distance='1', persistent='true', waterlogged='false')
    for ax in range(-2, 3):
        for az in range(-2, 3):
            if abs(ax) == 2 and abs(az) == 2:
                continue
            if (ax, az) != (0, 0):
                put(cx + ax, top, cz + az, leaf, force=False)
            if abs(ax) <= 1 and abs(az) <= 1:
                put(cx + ax, top + 1, cz + az, leaf, force=False)
    return (cx, top, cz)


def planter(x, y, z, plant='minecraft:flowering_azalea'):
    """1 x 1 cut sandstone box (top at y+1) holding grass and a bush: y = ground top"""
    put(x, y + 1, z, GRASS)
    for ax, az, f in ((1, 0, 'east'), (-1, 0, 'west'), (0, 1, 'south'), (0, -1, 'north')):
        pass
    put(x, y + 2, z, plant)


# ------------------------------------------------------------------ layout constants
PLAZA_Y = 70
HALL = (1308, 1324, 1334, 1342)        # x1, z1, x2, z2 (walls)
HALL_FLOOR = 71
PORCH = (1312, 1320, 1330, 1323)
YARD = (1307, 1343, 1334, 1345)
ARENA = (1308, 1346, 1334, 1367)
ARENA_FLOOR = 70
TOP = 75                               # upper level: arena rim, East Street south part, Arena Street east, Middle Walk, Row B
FX = (1314, 1328)                      # arena floor x range
FZ = (1347, 1361)                      # arena floor z range
WL = (1304, 1306)                      # West Lane x
ROWA = (1308, 1318)
MW = (1319, 1321)                      # Middle Walk (x 1319 = parapet column)
ROWB = (1322, 1333)                    # Row B, alley x 1334, retaining wall x 1335
RB_ALLEY = 1334
RB_WALL = 1335
ES = (1335, 1340)                      # East Street x
AS_Z = (1368, 1370)                    # Arena Street z
S_END = 1452                           # last row z
SL_Z = (1454, 1456)                    # south stair lane z
ROAD_X = (1336, 1344)

# ------------------------------------------------------------------ explicit targets (top block y per column)
TE = np.full((NZ, NX), -999, int)
SURF = {}            # (x, z) -> block for the top cell (paving etc.)
LOCK = M()
# never touch: the gate road, the yellow field, the v2 / v3 houses round the plaza, the v2 farm plots west of the lane
LOCK |= rect(ROAD_X[0], 1268, ROAD_X[1], 1336)
LOCK |= rect(1345, 1300, 1360, 1340)
for b in [(1299, 1295, 1307, 1304), (1296, 1308, 1303, 1316), (1294, 1319, 1303, 1328), (1291, 1332, 1298, 1341),
          (1289, 1346, 1297, 1355), (1309, 1287, 1319, 1296), (1324, 1286, 1333, 1295)]:
    LOCK |= rect(b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1)
LOCK |= rect(X0, 1356, 1300, Z0 + NZ - 1)
LOCK |= rect(X0, Z0, X0 + NX - 1, 1297)
# east: the ridge with the perched river (x >= 1344 from z 1372) is never graded: no blend past the wall columns
LOCK |= rect(RB_WALL + 1, 1371, X0 + NX - 1, Z0 + NZ - 1)
LOCK |= rect(1342, Z0, X0 + NX - 1, 1372)
S.lock = LOCK.copy()


def setT(x, z, y, surf=None):
    zi, xi = z - Z0, x - X0
    TE[zi, xi] = y
    if surf is not None:
        SURF[(x, z)] = surf


def setrect(x1, z1, x2, z2, y, surf=None):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            setT(x, z, y, surf(x, y, z) if callable(surf) else surf)


# plaza (with the porch margin): two rectangles
setrect(1309, 1299, 1335, 1323, PLAZA_Y, paving)
setrect(1305, 1306, 1308, 1323, PLAZA_Y, paving)
# strip between hall / road (x 1335, z 1324..1336) follows the road's live level
for z in range(1324, 1337):
    setT(1335, z, max(PLAZA_Y, min(g(1336, z), 74)), None)
# hall footprint
setrect(HALL[0], HALL[1], HALL[2], HALL[3], HALL_FLOOR)
# yard
setrect(YARD[0], YARD[1], YARD[2], YARD[3], PLAZA_Y, paving)
# arena box (the stands are built; the floor level under them)
setrect(ARENA[0], ARENA[1], ARENA[2], ARENA[3], ARENA_FLOOR)


# West Lane: x 1304..1306 from z 1306 to SL end; profile from the ground (smoothed), never above 70
def lane_profile():
    zs = list(range(1306, SL_Z[1] + 1))
    raw = []
    for z in zs:
        v = np.median([g(x, z) for x in range(WL[0], WL[1] + 2)])
        raw.append(v)
    raw = np.array(raw, float)
    k = 5
    sm_ = np.array([raw[max(0, i - k):i + k + 1].mean() for i in range(len(raw))])
    prof = {}
    for z, v in zip(zs, sm_):
        y = int(round(v))
        if z <= 1366:
            y = PLAZA_Y
        prof[z] = min(y, PLAZA_Y)
    # limit to 1 per 3 blocks (slab steps) and monotone non-increasing going south
    last = PLAZA_Y
    for z in zs:
        prof[z] = min(prof[z], last)
        last = prof[z]
    for z in zs[::-1]:
        pass
    # spread drops: at most 1 every 3 blocks
    out = {}
    cur = PLAZA_Y
    run = 99
    for z in zs:
        want = prof[z]
        if want < cur and run >= 3:
            cur -= 1
            run = 0
        run += 1
        out[z] = cur
    return out


LY = lane_profile()
for z, y in LY.items():
    for x in range(WL[0], WL[1] + 1):
        if TE[z - Z0, x - X0] == -999:
            setT(x, z, y, lane_mix(x, y, z))
    # the front strip x 1307 (door paths of Row A, beside the hall / arena it is lane too)
    if TE[z - Z0, 1307 - X0] == -999:
        setT(1307, z, y, lane_mix(1307, y, z))

# East Street x 1335..1340, z 1337..1370: 74 (the road end) up to TOP at z 1346
ES_Y = {}
for z in range(1337, AS_Z[1] + 1):
    ES_Y[z] = 74 if z < 1346 else TOP
    for x in range(ES[0], ES[1] + 1):
        setT(x, z, ES_Y[z], paving(x, ES_Y[z], z))
# its east wall column x 1341 (keeps the live ground level: a masonry face down to the street)
for z in range(1337, AS_Z[1] + 2):
    gy = g(1341, z)
    setT(1341, z, max(gy, ES_Y.get(z, TOP) + 1))
for x in range(1336, 1342):
    setT(x, AS_Z[1] + 1, max(g(x, AS_Z[1] + 1), TOP))     # south face of the street end

# Arena Street z 1368..1370: x 1307 (lane level) stepping east up to TOP, flat from MW to the East Street
AS_Y = {}
y_w = LY[1369]
for x in range(1307, ES[0]):
    AS_Y[x] = min(TOP, y_w + max(0, x - 1307))
for x, y in AS_Y.items():
    for z in range(AS_Z[0], AS_Z[1] + 1):
        setT(x, z, y, lane_mix(x, y, z))

# Middle Walk x 1319..1321, Row B x 1322..1334 (alley 1334), wall column x 1335: TOP from z 1371 to S_END
setrect(MW[0], 1371, MW[1], SL_Z[1], TOP, lambda x, y, z: lane_mix(x, y, z) if x > MW[0] else 'minecraft:cut_sandstone')
setrect(ROWB[0], 1371, RB_ALLEY, S_END, TOP, lambda x, y, z: GRASS)
for z in range(1371, S_END + 2):
    setT(RB_WALL, z, max(g(RB_WALL, z), TOP + 1))
for x in range(ROWB[0], RB_WALL + 1):
    setT(x, S_END + 1, max(g(x, S_END + 1), TOP))

# south stair lane z 1454..1456: from the West Lane level up to TOP at x 1319
SLY = {}
y_s = LY[SL_Z[0]]
for x in range(1307, MW[0]):
    SLY[x] = min(TOP, y_s + max(0, x - (MW[0] - 1 - (TOP - y_s))))
for x, y in SLY.items():
    for z in range(SL_Z[0], SL_Z[1] + 1):
        setT(x, z, y, lane_mix(x, y, z))
    for z in (SL_Z[0] - 1, SL_Z[1] + 1):
        if y - g(x, z) >= 2 and TE[z - Z0, x - X0] == -999:
            setT(x, z, y, 'minecraft:cut_sandstone')

# ------------------------------------------------------------------ houses (Towns and Towers, palette swap)
TP = all_templates()
DIRS = ['north', 'east', 'south', 'west']
VEC = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
SWAP = {
    'minecraft:bricks': 'minecraft:smooth_sandstone',
    'minecraft:quartz_bricks': 'minecraft:smooth_sandstone',
    'minecraft:andesite': 'minecraft:terracotta',
    'minecraft:polished_andesite': 'minecraft:cut_sandstone',
    'minecraft:andesite_stairs': 'minecraft:sandstone_stairs',
    'minecraft:andesite_slab': 'minecraft:sandstone_slab',
    'minecraft:andesite_wall': 'minecraft:sandstone_wall',
    'minecraft:quartz_stairs': 'minecraft:smooth_sandstone_stairs',
    'minecraft:quartz_slab': 'minecraft:smooth_sandstone_slab',
    'minecraft:cyan_stained_glass_pane': 'minecraft:orange_stained_glass_pane',
}
for w in ('planks', 'trapdoor', 'door', 'fence', 'fence_gate', 'slab', 'stairs', 'pressure_plate', 'wall_sign', 'button'):
    for src in ('spruce', 'birch', 'jungle', 'oak'):
        SWAP[f'minecraft:{src}_{w}'] = f'minecraft:dark_oak_{w}'
SWAP['minecraft:stripped_spruce_log'] = 'minecraft:stripped_dark_oak_log'
SWAP['minecraft:stripped_birch_log'] = 'minecraft:stripped_dark_oak_log'


def swap_state(s):
    n = s.split('[')[0]
    if n in SWAP:
        return SWAP[n] + s[len(n):]
    return s


def front_of(name):
    if name.startswith('iberian'):
        return 'south'
    if name.startswith('corner_med') or 'leatherworker' in name:
        return 'north'
    if name.startswith('regular_med'):
        return 'east'
    return 'south'


def oriented(name, want):
    t = TP[name]
    turns = (DIRS.index(want) - DIRS.index(front_of(name))) % 4
    r = rotate(t, turns) if turns else dict(t)
    blocks = {}
    for (x, y, z), v in r['blocks'].items():
        if v.split('[')[0] == 'minecraft:bricks':
            up = r['blocks'].get((x, y + 1, z), AIR)
            if up.endswith(':air') or 'brick_slab' in up or 'brick_stairs' in up or 'leaves' in up:
                blocks[(x, y, z)] = v          # roof / eave bricks stay terracotta red
                continue
        blocks[(x, y, z)] = swap_state(v)
    return dict(r, blocks=blocks, front=want, doors=[(d[0], d[1], d[2], d[3]) for d in r['doors']])


ROW_A = ['iberian_medium_house_1', 'iberian_medium_house_3', 'iberian_small_house_1', 'iberian_medium_house_2',
         'iberian_small_house_2', 'iberian_medium_house_5']
ROW_B = ['iberian_medium_house_4', 'regular_med_large_house_1', 'iberian_medium_house_6', 'regular_med_library_1',
         'regular_med_leatherworker_1']
HOUSES = []
STRUCTS = []


def stamp(t, ox, oy, oz, name):
    CUR[0] = name
    cells = {}
    for (x, y, z), s in t['blocks'].items():
        if y == 0 and s.endswith(':air'):
            continue
        k = (ox + x, oy + y, oz + z)
        cells[k] = s
        put(*k, s)
    STRUCTS.append(dict(name=name, origin=[ox, oy, oz], size=list(t['size']), cells=cells))
    return cells


def place_row(names, x_front, pad_fn, z_start, gap):
    z = z_start
    for name in names:
        t = oriented(name, 'west')
        ww, hh, ll = t['size']
        x1 = x_front
        pad = pad_fn(z, z + ll - 1)
        stamp(t, x1, pad, z, 'house:' + name)
        # the plot is graded to the pad (and its front path)
        for x in range(x1, x1 + ww):
            for zz in range(z, z + ll):
                setT(x, zz, pad)
        doors = [(x1 + d[0], pad + d[1], z + d[2], d[3]) for d in t['doors']]
        HOUSES.append(dict(name=name, origin=[x1, pad, z], size=[ww, hh, ll], front='west', pad=pad, doors=doors,
                           box=[x1, z, x1 + ww - 1, z + ll - 1]))
        z += ll + gap
    return z


def rowA_pad(z1, z2):
    return int(round(np.mean([LY[z] for z in range(z1, z2 + 1)])))


endA = place_row(ROW_A, ROWA[0], rowA_pad, 1373, 3)
endB = place_row(ROW_B, ROWB[0], lambda a, b: TOP, 1373, 3)
NOTES.append(f'row A ends z {endA - 3}, row B ends z {endB - 3}')
# Row A plot ground between / behind houses: the house pads continue to the wall (backyards) and the gaps
for z in range(1371, S_END + 1):
    for x in range(ROWA[0], ROWA[1] + 1):
        if TE[z - Z0, x - X0] == -999:
            near = [h['pad'] for h in HOUSES if h['box'][0] <= ROWA[1] and h['box'][1] - 4 <= z <= h['box'][3] + 4]
            setT(x, z, near[0] if near else LY[z], GRASS)

# ------------------------------------------------------------------ terrain solve + grade
Ypad = TE.copy()
S.add_pad(Ypad, 0, slope=0.9, R=6, blend=True, kind='quarter')
T = S.solve_terrain()
EXPL = TE > -999
n_cut, n_fill = S.grade(top_block=GRASS)
# retaining walls of the grade pass -> sandstone masonry
COB = ('minecraft:mossy_cobblestone', 'minecraft:cobblestone', 'minecraft:stone_bricks', 'minecraft:mossy_stone_bricks')
nre = 0
for k, v in list(S.edits.items()):
    if v in COB:
        S.edits[k] = masonry(*k)
        nre += 1
NOTES.append(f'grade: cut {n_cut}, fill {n_fill}, retaining cells {nre}')
# clear everything above the explicit columns (crops, hedges, orchard trees, plants) up to 40 above
for zi, xi in zip(*np.nonzero(EXPL)):
    x, z = xi + X0, zi + Z0
    t = int(T[zi, xi])
    for y in range(t + 1, min(t + 40, Y0 + NY)):
        if S.cat[S.A[y - Y0, zi, xi]] != CAT_AIR:
            S.edits[(x, y, z)] = AIR
# explicit surfaces
for (x, z), s in SURF.items():
    t = int(T[z - Z0, x - X0])
    S.edits[(x, t, z)] = s
    # never leave a fluid under a paved / built top
    for y in (t - 1, t - 2):
        if S.cat[S.A[y - Y0, z - Z0, x - X0]] == CAT_WATER:
            S.edits[(x, y, z)] = 'minecraft:dirt'


def TY(x, z):
    return int(T[z - Z0, x - X0])


# ------------------------------------------------------------------ plaza: fountain, stalls, lamps, trees
CUR[0] = 'plaza'
FC = (1321, 1309)
# paving pattern: rays and a ring round the fountain, a cut sandstone border
for x in range(1305, 1336):
    for z in range(1299, 1324):
        if TE[z - Z0, x - X0] != PLAZA_Y:
            continue
        dx, dz = x - FC[0], z - FC[1]
        r = math.hypot(dx, dz)
        s = None
        if 5.5 <= r < 6.5:
            s = 'minecraft:cut_sandstone'
        elif 6.5 <= r < 10.5 and (dx == 0 or dz == 0 or abs(dx) == abs(dz)):
            s = 'minecraft:orange_terracotta'
        elif r >= 10.5 and (x in (1305, 1309) and z >= 1306 or z == 1299):
            s = 'minecraft:cut_sandstone'
        if s:
            put(x, PLAZA_Y, z, s)
# fountain: octagonal basin (rim y 71 chiseled / cut sandstone), water y 71, central column with a gold-capped lantern
for dx in range(-4, 5):
    for dz in range(-4, 5):
        if abs(dx) + abs(dz) > 6:
            continue
        x, z = FC[0] + dx, FC[1] + dz
        edge = abs(dx) == 4 or abs(dz) == 4 or abs(dx) + abs(dz) == 6
        put(x, PLAZA_Y, z, 'minecraft:smooth_sandstone')
        put(x, PLAZA_Y - 1, z, 'minecraft:sandstone')
        if edge:
            put(x, PLAZA_Y + 1, z, 'minecraft:chiseled_sandstone' if (dx == 0 or dz == 0) else 'minecraft:cut_sandstone')
        elif abs(dx) <= 0 and abs(dz) <= 0:
            pass
        else:
            put(x, PLAZA_Y + 1, z, WATER)
x, z = FC
for y in range(PLAZA_Y + 1, PLAZA_Y + 4):
    put(x, y, z, 'minecraft:chiseled_sandstone' if y != PLAZA_Y + 2 else 'minecraft:smooth_sandstone')
put(x, PLAZA_Y + 4, z, 'minecraft:cut_sandstone')
for f, (ax, az) in (('east', (-1, 0)), ('west', (1, 0)), ('south', (0, -1)), ('north', (0, 1))):
    put(x + ax, PLAZA_Y + 4, z + az, stairs('smooth_sandstone', f, 'top'))
put(x, PLAZA_Y + 5, z, 'minecraft:gold_block')
put(x, PLAZA_Y + 6, z, LANTERN)
# the four cells round the column under the capital stairs are water
STALL_COLS = ['yellow', 'orange', 'red', 'lime', 'light_blue', 'magenta']
STALLS = []


def stall(x0, z0, facing, col, goods_seed, name):
    """5 x 4 market stall: dark oak posts, striped wool awning y 74, counter on the customer side, goods behind,
    a lantern under the awning. facing = customer side (south or east)."""
    CUR[0] = name
    if facing == 'south':
        xs, zs = range(x0, x0 + 5), range(z0, z0 + 4)
        front = lambda x, z: z == z0 + 3
        back = lambda x, z: z == z0
        corner = lambda x, z: x in (x0, x0 + 4) and z in (z0, z0 + 3)
        keeper = (x0 + 2, z0 + 1)
        cust = (x0 + 2, z0 + 4)
        stripe = lambda x, z: (x - x0) % 2
    else:      # east
        xs, zs = range(x0, x0 + 4), range(z0, z0 + 5)
        front = lambda x, z: x == x0 + 3
        back = lambda x, z: x == x0
        corner = lambda x, z: x in (x0, x0 + 3) and z in (z0, z0 + 4)
        keeper = (x0 + 1, z0 + 2)
        cust = (x0 + 4, z0 + 2)
        stripe = lambda x, z: (z - z0) % 2
    y = PLAZA_Y
    goods = ['minecraft:melon', 'minecraft:pumpkin', sm('hay_block', axis='y'), sm('barrel', facing='up', open='false'),
             'minecraft:composter[level=0]', sm('chest', facing='south' if facing == 'south' else 'east', type='single', waterlogged='false')]
    tops = ['minecraft:potted_red_tulip', 'minecraft:potted_poppy', 'minecraft:potted_dandelion', 'minecraft:flower_pot',
            sm('candle', candles='3', lit='false', waterlogged='false'), 'minecraft:potted_flowering_azalea_bush']
    k = 0
    for x in xs:
        for z in zs:
            put(x, y, z, 'minecraft:smooth_sandstone')
            if corner(x, z):
                for yy in range(y + 1, y + 4):
                    put(x, yy, z, DLOG)
            elif front(x, z):
                put(x, y + 1, z, slab('dark_oak', 'top'))
                put(x, y + 2, z, tops[int(hashf(x, goods_seed, z, 3) * len(tops)) % len(tops)])
            elif back(x, z):
                put(x, y + 1, z, goods[(k + goods_seed) % len(goods)])
                k += 1
            put(x, y + 4, z, sm(col + '_wool') if stripe(x, z) == 0 else 'minecraft:white_wool')
    put(keeper[0], y + 3, keeper[1], LANTERN_H)
    STALLS.append(dict(name=name, box=[min(xs), min(zs), max(xs), max(zs)], facing=facing, keeper=[keeper[0], y + 1, keeper[1]],
                       customer=[cust[0], y + 1, cust[1]], awning=col))


for i, x0 in enumerate((1309, 1315, 1323, 1329)):
    stall(x0, 1300, 'south', STALL_COLS[i], i, f'stall {i + 1}')
for i, z0 in enumerate((1307, 1314)):
    stall(1305, z0, 'east', STALL_COLS[4 + i], 4 + i, f'stall {5 + i}')
CUR[0] = 'plaza'
for (x, z) in ((1312, 1306), (1330, 1306), (1312, 1316), (1330, 1316), (1334, 1311), (1310, 1321), (1332, 1321)):
    lamp_post(x, PLAZA_Y, z, 2)
for (x, z, r) in ((1315, 1310, 4), (1327, 1310, 12)):
    banner_pole(x, PLAZA_Y, z, r)
TREES = []
for (x, z, sd) in ((1333, 1306, 1), (1333, 1316, 2), (1308, 1322, 3)):
    TREES.append(acacia(x, PLAZA_Y, z, sd, 5, kink=(-1, 0) if x > 1320 else (0, -1)))
for (x, z) in ((1316, 1305), (1326, 1305), (1316, 1314), (1326, 1314)):
    planter(x, PLAZA_Y, z)


# ------------------------------------------------------------------ warriors' hall
def hall():
    CUR[0] = 'warriors hall'
    x1, z1, x2, z2 = HALL
    cx = (x1 + x2) // 2                # 1321
    fl = HALL_FLOOR
    # plinth + floor
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            put(x, fl - 1, z, 'minecraft:sandstone')
            edge = x in (x1, x2) or z in (z1, z2)
            inner_edge = x in (x1 + 1, x2 - 1) or z in (z1 + 1, z2 - 1)
            put(x, fl, z, 'minecraft:cut_sandstone' if edge else 'minecraft:smooth_sandstone' if inner_edge else
                sm('dark_oak_planks'))
    WALL_TOP = 82
    pil_z = (z1, 1327, 1331, 1335, 1339, z2)
    pil_x = (x1, 1313, 1317, cx, 1325, 1329, x2)
    for y in range(fl + 1, WALL_TOP + 1):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if not (x in (x1, x2) or z in (z1, z2)):
                    put(x, y, z, AIR)
                    continue
                if (x in (x1, x2) and z in pil_z) or (z in (z1, z2) and x in pil_x):
                    s = DLOG
                elif y in (fl + 1,):
                    s = 'minecraft:cut_sandstone'
                elif y in (77, WALL_TOP):
                    s = sm('dark_oak_log', axis='x' if z in (z1, z2) else 'z')
                else:
                    s = 'minecraft:smooth_sandstone'
                put(x, y, z, s)
    # windows: long walls between the posts, y 73..76 and 79..81; front/back flanking the portal
    for x in (x1, x2):
        for (za, zb) in ((1325, 1326), (1328, 1330), (1336, 1338), (1340, 1341)):
            for z in range(za, zb + 1):
                for y in list(range(73, 77)) + list(range(78, 81)):
                    if x == x2 and z >= 1335 and y < 76:
                        continue
                    put(x, y, z, 'minecraft:brown_stained_glass_pane')
        for z in range(1332, 1335):
            for y in range(78, 81):
                put(x, y, z, 'minecraft:brown_stained_glass_pane')
    for z in (z1, z2):
        for (xa, xb) in ((1310, 1312), (1314, 1316), (1326, 1328), (1330, 1332)):
            for x in range(xa, xb + 1):
                for y in range(74, 77):
                    put(x, y, z, 'minecraft:brown_stained_glass_pane')
    # great portal (open, 3 wide x 6 tall) north, with a chiseled lintel and banners
    for x in range(cx - 1, cx + 2):
        for y in range(fl + 1, fl + 7):
            put(x, y, z1, AIR)
        put(x, fl + 7, z1, 'minecraft:chiseled_sandstone')
    put(cx - 2, fl + 7, z1, 'minecraft:chiseled_sandstone')
    put(cx + 2, fl + 7, z1, 'minecraft:chiseled_sandstone')
    # side doors (x1 / x2 at z 1326) and back doors (z2 at x 1311 / 1331)
    door(x1, fl + 1, 1326, 'west', 'left')
    door(x2, fl + 1, 1326, 'east', 'right')
    door(1311, fl + 1, z2, 'south', 'left')
    door(1331, fl + 1, z2, 'south', 'right')
    # roof: gable along z, brick stairs, ridge y 97, overhang 1 on every side
    half = (x2 - x1) // 2 + 1          # 14
    for x in range(x1 - 1, x2 + 2):
        d = abs(x - cx)
        ry = WALL_TOP + 1 + (half - d)
        for z in range(z1 - 1, z2 + 2):
            if d == 0:
                put(x, ry, z, slab('brick', 'bottom'))
                put(x, ry - 1, z, 'minecraft:bricks')
            else:
                put(x, ry, z, stairs('brick', 'east' if x < cx else 'west'))
                if d < half:
                    put(x, ry - 1, z, 'minecraft:bricks')
        # gable walls (front and back): fill up to the brick under-layer
        for z in (z1, z2):
            for y in range(WALL_TOP + 1, ry - 1):
                if x1 <= x <= x2:
                    put(x, y, z, 'minecraft:smooth_sandstone' if (y + x) % 7 else 'minecraft:cut_sandstone')
    # gable decoration: a dark oak frame triangle line and a round window of trapdoors, banners
    for z, f in ((z1, 'north'), (z2, 'south')):
        oz = z - 1 if f == 'north' else z + 1
        for y in range(86, 90):
            put(cx, y, z, 'minecraft:brown_stained_glass_pane')
        for x in (cx - 1, cx + 1):
            for y in range(87, 89):
                put(x, y, z, 'minecraft:brown_stained_glass_pane')
        for x in (cx - 5, cx + 5):
            put(x, 86, oz, sm('yellow_wall_banner', facing=f))
    # tie beams + plates under the roof, chandeliers
    for z in pil_z[1:-1]:
        for x in range(x1 + 1, x2):
            put(x, WALL_TOP + 1, z, sm('dark_oak_log', axis='x'))
    for x in (1314, 1328):
        for z in range(z1 + 1, z2):
            put(x, WALL_TOP + 1, z, sm('dark_oak_log', axis='z'))
    # interior columns
    for x in (1314, 1328):
        for z in pil_z[1:-1]:
            put(x, fl, z, 'minecraft:chiseled_sandstone')
            for y in range(fl + 1, WALL_TOP + 1):
                put(x, y, z, DLOG)
    for z in pil_z[1:-1]:
        for y in range(79, WALL_TOP + 1):
            put(cx, y, z, CHAIN)
        put(cx, 78, z, LANTERN_H)
        for x in (1314, 1328):
            for y in range(80, WALL_TOP + 1):
                put(x + (3 if x < cx else -3), y, z, CHAIN)
            put(x + (3 if x < cx else -3), 79, z, LANTERN_H)
    # runner carpet, braziers, tables and benches
    for z in range(z1 + 1, 1338):
        for x in range(cx - 1, cx + 2):
            put(x, fl + 1, z, sm('yellow_carpet') if x == cx else sm('orange_carpet'))
    for z in (1329, 1333):
        put(cx, fl + 1, z, sm('campfire', facing='north', lit='true', signal_fire='false', waterlogged='false'))
    for tx, bx1, bx2 in ((1311, 1310, 1312), (1331, 1330, 1332)):
        for z in list(range(1328, 1332)) + list(range(1335, 1338)):
            put(tx, fl + 1, z, slab('dark_oak', 'top'))
            if z in (1329, 1336):
                put(tx, fl + 2, z, sm('candle', candles='3', lit='false', waterlogged='false'))
            put(bx1, fl + 1, z, stairs('dark_oak', 'west'))
            put(bx2, fl + 1, z, stairs('dark_oak', 'east'))
    # dais + throne of the hall master (south end)
    for x in range(1316, 1327):
        for z in range(1338, z2):
            put(x, fl + 1, z, slab('smooth_sandstone', 'bottom') if z == 1338 else 'minecraft:smooth_sandstone')
    for x in range(1319, 1324):
        for z in range(1340, z2):
            put(x, fl + 2, z, slab('smooth_sandstone', 'bottom') if z == 1340 else 'minecraft:cut_sandstone')
    put(cx, fl + 3, 1341, stairs('dark_oak', 'south'))
    put(cx - 1, fl + 3, 1341, sm('dark_oak_trapdoor', facing='west', half='bottom', open='true', powered='false', waterlogged='false'))
    put(cx + 1, fl + 3, 1341, sm('dark_oak_trapdoor', facing='east', half='bottom', open='true', powered='false', waterlogged='false'))
    for x in (cx - 2, cx + 2, cx - 5, cx + 5):
        put(x, 77, z2 - 1, sm('yellow_wall_banner', facing='north'))
    for x in (1317, 1325):
        put(x, fl + 2, 1339, LANTERN)
    # weapon racks and smithy corner along the long walls
    for z in (1325, 1341):
        put(x1 + 1, fl + 1, z, 'minecraft:smithing_table' if z == 1325 else sm('grindstone', face='floor', facing='east'))
        put(x2 - 1, fl + 1, z, sm('anvil', facing='north') if z == 1325 else sm('barrel', facing='up', open='false'))
    for z in (1329, 1336):
        put(x1 + 1, 77, z, sm('yellow_wall_banner', facing='east'))
        put(x2 - 1, 77, z, sm('yellow_wall_banner', facing='west'))
    # porch: steps from the plaza, 4 dark oak columns, a flat sandstone roof with a cornice
    px1, pz1, px2, pz2 = PORCH
    for x in range(px1, px2 + 1):
        put(x, fl, pz1, stairs('smooth_sandstone', 'south'))
        for z in range(pz1 + 1, pz2 + 1):
            put(x, fl - 1, z, 'minecraft:sandstone')
            put(x, fl, z, 'minecraft:cut_sandstone' if z == pz1 + 1 else 'minecraft:smooth_sandstone')
            put(x, 81, z, 'minecraft:smooth_sandstone')
        put(x, 81, pz1, stairs('smooth_sandstone', 'north', 'top') if x not in (px1, px2) else 'minecraft:cut_sandstone')
        put(x, 82, pz1 + 1, SWALL)
    for z in range(pz1, pz2 + 1):
        put(px1, 81, z, 'minecraft:cut_sandstone'); put(px2, 81, z, 'minecraft:cut_sandstone')
        put(px1, 82, z, SWALL); put(px2, 82, z, SWALL)
    for x in (1313, 1317, 1325, 1329):
        put(x, fl + 1, 1321, 'minecraft:chiseled_sandstone')
        for y in range(fl + 2, 80):
            put(x, y, 1321, DLOG)
        put(x, 80, 1321, 'minecraft:chiseled_sandstone')
    for x in (1315, 1327):
        for y in range(78, 81):
            put(x, y, 1322, CHAIN if y > 78 else LANTERN_H)
    put(px1, 83, pz1 + 1, LANTERN); put(px2, 83, pz1 + 1, LANTERN)
    for x in (1316, 1326):
        put(x, 79, 1323, sm('yellow_wall_banner', facing='north'))
    # threshold stairs outside the side and back doors (lane / yard at 70, hall floor 71)
    put(x1 - 1, fl, 1326, stairs('smooth_sandstone', 'east'))
    put(1311, fl, z2 + 1, stairs('smooth_sandstone', 'north'))
    put(1331, fl, z2 + 1, stairs('smooth_sandstone', 'north'))
    STRUCTS.append(dict(name='warriors hall', origin=[x1 - 1, fl - 1, pz1], size=[x2 - x1 + 3, 99 - fl, z2 - pz1 + 2],
                        cells={k: v for k, v in B.items() if GROUP.get(k) == 'warriors hall'}))


hall()


# ------------------------------------------------------------------ training arena
def arena():
    CUR[0] = 'training arena'
    ax1, az1, ax2, az2 = ARENA
    fx1, fx2 = FX
    fz1, fz2 = FZ
    for x in range(ax1, ax2 + 1):
        for z in range(az1, az2 + 1):
            # distance outward from the floor rectangle (north side open: only the barrier)
            dx = max(fx1 - x, x - fx2, 0)
            dz = max(z - fz2, 0)
            dn = fz1 - z
            for y in range(ARENA_FLOOR + 1, TOP + 3):
                put(x, y, z, AIR)
            if dn > 0 and fx1 - 1 <= x <= fx2 + 1:     # north barrier row (z 1346)
                put(x, ARENA_FLOOR, z, paving(x, ARENA_FLOOR, z))
                if not (1320 <= x <= 1322):
                    put(x, ARENA_FLOOR + 1, z, 'minecraft:cut_sandstone')
                    put(x, ARENA_FLOOR + 2, z, SWALL)
                continue
            d = max(dx, dz, 0)
            if dn > 0:
                d = max(d, 1)
            if d == 0:
                r = hashf(x, 0, z, 51)
                put(x, ARENA_FLOOR, z, 'minecraft:sand' if r < 0.45 else 'minecraft:coarse_dirt' if r < 0.75 else
                    'minecraft:packed_mud' if r < 0.92 else 'minecraft:gravel')
                put(x, ARENA_FLOOR - 1, z, 'minecraft:dirt')
                continue
            top = {1: ARENA_FLOOR + 1, 2: ARENA_FLOOR + 2, 3: ARENA_FLOOR + 3, 4: ARENA_FLOOR + 4}.get(d, TOP)
            if d >= 5:
                top = TOP
            for y in range(ARENA_FLOOR, top + 1):
                put(x, y, z, 'minecraft:sandstone')
            if d == 1:
                put(x, top, z, 'minecraft:cut_sandstone')
                put(x, top + 1, z, SWALL)
            elif d <= 4:
                put(x, top, z, 'minecraft:smooth_sandstone')
            elif d == 5:
                put(x, top, z, paving(x, top, z))
            else:                     # outer wall: parapet on the low (west) side only
                put(x, top, z, 'minecraft:cut_sandstone')
                if x == ax1:
                    put(x, top + 1, z, SWALL)
    # north gate gap already open (x 1320..1322); west gate: tunnel from the West Lane; east gate: stairs from East Street
    gz = (1353, 1355)
    for z in range(gz[0], gz[1] + 1):
        for x in range(ax1, fx1):
            put(x, ARENA_FLOOR, z, paving(x, ARENA_FLOOR, z))
            for y in range(ARENA_FLOOR + 1, ARENA_FLOOR + 4):
                put(x, y, z, AIR)
            if x >= ax1 + 3:
                for y in range(ARENA_FLOOR + 4, TOP + 2):
                    put(x, y, z, AIR)
        for x in range(fx2 + 1, ax2 + 1):
            d = x - fx2
            y = ARENA_FLOOR + d - 1 if d >= 2 else ARENA_FLOOR
            for yy in range(ARENA_FLOOR, TOP + 3):
                put(x, yy, z, AIR if yy > y else 'minecraft:sandstone')
            if 2 <= d <= 6:
                put(x, y, z, stairs('smooth_sandstone', 'east'))
            elif d == 1:
                put(x, y, z, paving(x, y, z))
    # tunnel lintel over the west gate (x ax1..ax1+2 at y 74/75 are the walkway / wall)
    for z in (gz[0] - 1, gz[1] + 1):
        for x in range(ax1 + 3, fx1):
            pass
    # dummies, targets, weapon racks, banners, lanterns
    for (x, z, f) in ((1317, 1350, 'south'), (1321, 1350, 'south'), (1325, 1350, 'south'), (1317, 1355, 'east'),
                      (1325, 1355, 'west')):
        put(x, ARENA_FLOOR + 1, z, sm('dark_oak_fence'))
        put(x, ARENA_FLOOR + 2, z, sm('hay_block', axis='y'))
        put(x, ARENA_FLOOR + 3, z, sm('carved_pumpkin', facing=f))
    for x in (1317, 1321, 1325):
        put(x, ARENA_FLOOR + 1, fz2, sm('hay_block', axis='y'))
        put(x, ARENA_FLOOR + 2, fz2, sm('target', power='0'))
    for x in (1315, 1316, 1326, 1327):
        put(x, ARENA_FLOOR + 1, fz1, sm('dark_oak_fence'))
        put(x, ARENA_FLOOR + 2, fz1, sm('dark_oak_trapdoor', facing='south', half='top', open='true', powered='false', waterlogged='false'))
    for (x, z, r) in ((ax1 + 1, az1, 8), (ax2 - 1, az1, 8), (ax1 + 1, az2 - 1, 2), (ax2 - 1, az2 - 1, 14)):
        banner_pole(x, TOP, z, r)
    for (x, z) in ((ax1 + 1, 1351), (ax1 + 1, 1361), (ax2 - 1, 1351), (ax2 - 1, 1361), (1316, az2 - 1), (1326, az2 - 1)):
        lamp_post(x, TOP, z, 1)
    for x in (1319, 1323):
        lamp_post(x, ARENA_FLOOR, az1, 2, mat='minecraft:cut_sandstone')
    STRUCTS.append(dict(name='training arena', origin=[ax1, ARENA_FLOOR - 1, az1], size=[ax2 - ax1 + 1, TOP - ARENA_FLOOR + 7, az2 - az1 + 1],
                        cells={k: v for k, v in B.items() if GROUP.get(k) == 'training arena'}))


arena()

# ------------------------------------------------------------------ streets: yard stairs, East Street wall/parapet, lamps
CUR[0] = 'streets'
for i, x in enumerate(range(1331, 1335)):
    for z in range(YARD[1], YARD[3] + 1):
        y = PLAZA_Y + 1 + i
        for yy in range(PLAZA_Y + 1, y):
            put(x, yy, z, 'minecraft:sandstone')
        put(x, y, z, stairs('smooth_sandstone', 'east'))
        for yy in range(y + 1, y + 5):
            put(x, yy, z, AIR)
# half step at the East Street rise (z 1345: 74 -> 75)
for x in range(ES[0], ES[1] + 1):
    put(x, 75, 1345, slab('smooth_sandstone', 'bottom'))
# lamp posts
for z in (1340, 1350, 1360):
    lamp_post(ES[1], ES_Y[z], z, 2)
for z in range(1330, SL_Z[1], 12):
    if z in LY and TE[z - Z0, 1307 - X0] == LY[z]:
        lamp_post(1307 if z < 1371 else WL[0], LY[z], z, 2)
for z in range(1375, S_END, 9):
    put(MW[0], TOP + 1, z, SWALL)
    put(MW[0], TOP + 2, z, LANTERN)
for z in range(1371, SL_Z[1] + 1):
    if (MW[0], TOP + 1, z) not in B:
        put(MW[0], TOP + 1, z, SWALL)
# parapet along the Arena Street south edge (above Row A) and lamps on the street
for x in range(1309, MW[0]):
    if AS_Y[x] - TY(x, AS_Z[1] + 1) >= 2:
        put(x, AS_Y[x] + 1, AS_Z[1], SWALL)
lamp_post(1330, TOP, AS_Z[1], 2)
for x, y in SLY.items():
    for z in (SL_Z[0] - 1, SL_Z[1] + 1):
        if TE[z - Z0, x - X0] == y:
            put(x, y + 1, z, SWALL)
# Middle Walk: openings in the parapet where the Arena Street and the south stair lane meet it
for z in range(AS_Z[0], AS_Z[1] + 1):
    B.pop((MW[0], TOP + 1, z), None)
for z in range(SL_Z[0], SL_Z[1] + 1):
    B.pop((MW[0], TOP + 1, z), None)
# stair blocks on the stepped streets (Arena Street west part, south stair lane, West Lane drops)
for x in range(1308, MW[0] + 1):
    for z in range(AS_Z[0], AS_Z[1] + 1):
        y = AS_Y.get(x)
        if y is not None and y > AS_Y.get(x - 1, y):
            put(x, y, z, stairs('sandstone', 'east'))
    for z in range(SL_Z[0], SL_Z[1] + 1):
        y = SLY.get(x)
        if y is not None and y > SLY.get(x - 1, y):
            put(x, y, z, stairs('sandstone', 'east'))
LANE_SLABS = []
for z in range(1307, SL_Z[1] + 1):
    if z in LY and z - 1 in LY and LY[z] < LY[z - 1]:
        for x in range(WL[0], 1308):
            if TE[z - Z0, x - X0] == LY[z] and (x, LY[z] + 1, z) not in B:
                put(x, LY[z] + 1, z, slab('sandstone', 'bottom'))
                LANE_SLABS.append((x, LY[z] + 1, z))
# Row B alley + gaps paved, small greenery in the Row A backyards
for z in range(1371, S_END + 1):
    put(RB_ALLEY, TOP, z, lane_mix(RB_ALLEY, TOP, z))
CUR[0] = 'greenery'
occ = M()
for h in HOUSES:
    x1, z1, x2, z2 = h['box']
    occ[z1 - Z0 - 1:z2 - Z0 + 2, x1 - X0 - 1:x2 - X0 + 2] = True
for z in range(1373, S_END - 1, 6):
    for x in (1316, 1317):
        if not occ[z - Z0 - 2:z - Z0 + 3, x - X0 - 2:x - X0 + 2].any():
            TREES.append(acacia(x, TY(x, z), z, z, 5))
            occ[z - Z0 - 3:z - Z0 + 4, x - X0 - 3:x - X0 + 3] = True
            break
FLOWERS = ['minecraft:poppy', 'minecraft:dandelion', 'minecraft:cornflower', 'minecraft:oxeye_daisy', 'minecraft:azure_bluet',
           'minecraft:orange_tulip', 'minecraft:short_grass', 'minecraft:short_grass', 'minecraft:short_grass']
nfl = 0
for z in range(1371, S_END + 1):
    for x in list(range(ROWA[0], ROWA[1] + 1)) + list(range(ROWB[0], RB_ALLEY)):
        if occ[z - Z0, x - X0] and not any(h['box'][0] <= x <= h['box'][2] and h['box'][1] <= z <= h['box'][3] for h in HOUSES):
            pass
        if any(h['box'][0] - 1 <= x <= h['box'][2] + 1 and h['box'][1] - 1 <= z <= h['box'][3] + 1 for h in HOUSES):
            continue
        t = int(TE[z - Z0, x - X0])
        if t < 0 or (x, t + 1, z) in B or (x, t, z) in B:
            continue
        r = hashf(x, 7, z, 61)
        if r < 0.22:
            put(x, t + 1, z, FLOWERS[int(r * 1000) % len(FLOWERS)])
            nfl += 1
NOTES.append(f'flowers {nfl}')

# ------------------------------------------------------------------ door paths of the houses
CUR[0] = 'streets'
for h in HOUSES:
    for (x, y, z, f) in h['doors']:
        if y != h['pad'] + 1:
            continue
        # cell outside the door: the template's own opening side
        fx, fz = VEC[f] if f in VEC else (0, 0)
        for sgn in (1, -1):
            ox, oz = x + sgn * fx, z + sgn * fz
            if not (h['box'][0] <= ox <= h['box'][2] and h['box'][1] <= oz <= h['box'][3]):
                # outside the house box: walkable top at the pad
                if TE[oz - Z0, ox - X0] in (-999,):
                    setT(ox, oz, h['pad'])
                for yy in range(h['pad'] + 1, h['pad'] + 4):
                    if (ox, yy, oz) in B and B[(ox, yy, oz)] != AIR and GROUP.get((ox, yy, oz)) in ('greenery',):
                        B[(ox, yy, oz)] = AIR

# ------------------------------------------------------------------ pilasters on the tall terrace walls (Middle Walk, Row B back)
CUR[0] = 'streets'
for z in range(1373, SL_Z[0] - 1, 6):
    lo = TY(MW[0] - 1, z)
    if TOP - lo >= 3:
        for y in range(lo + 1, TOP):
            put(MW[0], y, z, 'minecraft:cut_sandstone' if y < TOP - 1 else 'minecraft:chiseled_sandstone')
    hi = TY(RB_WALL, z)
    if hi - TOP >= 3:
        for y in range(TOP + 1, hi):
            put(RB_WALL, y, z, 'minecraft:cut_sandstone' if y < hi - 1 else 'minecraft:chiseled_sandstone')

# ------------------------------------------------------------------ write structures over the terrain
for k, s in B.items():
    S.edits[k] = s
nlog, nlf = S.fell(EXPL | (T != G))
NOTES.append(f'felled logs {nlog}, decayed leaves {nlf}')
sp = S.support_pass()
NOTES.append(f'support pass {sp}')
# the support pass also decays old orphan leaves / vines far outside the quarter: keep only those inside it
nk = 0
for k in list(S.edits):
    x, y, z = k
    if (x > 1346 or z < 1298 or x < 1301) and S.edits[k] == AIR and S.cat[S.A[y - Y0, z - Z0, x - X0]] in (E2.CAT_LEAF, E2.CAT_VINE):
        del S.edits[k]; nk += 1
NOTES.append(f'orphan leaves outside the quarter left alone: {nk}')
D = S.diff()
NOTES.append(f'edits {len(D)}')
# structure records carry the final state of their cells (a later street / stair overlapping a structure cell wins)
for st in STRUCTS:
    st['cells'] = {k: S.edits.get(k, v) for k, v in st['cells'].items()}

# ------------------------------------------------------------------ NPC / quest spots (feet y = ground top + 1)
NPC = {
    'market_stall_keepers': [dict(stall=s['name'], awning=s['awning'], keeper_feet=s['keeper'], customer_feet=s['customer'])
                             for s in STALLS],
    'plaza_fountain': [FC[0], PLAZA_Y + 1, FC[1] - 6],
    'plaza_centre_south': [FC[0], PLAZA_Y + 1, FC[1] + 7],
    'warriors_hall_master': [1321, HALL_FLOOR + 3, 1339],
    'warriors_hall_entrance': [1321, HALL_FLOOR + 1, 1325],
    'warriors_hall_table': [1312, HALL_FLOOR + 1, 1333],
    'training_yard_instructor': [1321, ARENA_FLOOR + 1, 1348],
    'training_yard_centre': [1321, ARENA_FLOOR + 1, 1356],
    'training_yard_stands': [1310, ARENA_FLOOR + 4, 1358],
    'east_street_lookout': [1338, TOP + 1, 1360],
}
plan = dict(edits=D, structs=STRUCTS, houses=HOUSES, stalls=STALLS, trees=TREES, npc=NPC, notes=NOTES,
            T=T, TE=TE, x0=X0, z0=Z0, lane=LY, es=ES_Y, as_y=AS_Y, sl=SLY,
            boxes=dict(plaza=[1305, 1299, 1335, 1323], hall=[HALL[0] - 1, PORCH[1], HALL[2] + 1, HALL[3] + 1],
                       arena=list(ARENA), east_street=[ES[0], 1337, 1341, AS_Z[1] + 1],
                       residential=[WL[0], 1368, RB_WALL, SL_Z[1]], west_lane=[WL[0], 1306, 1307, SL_Z[1]]))
save_pkl(plan, 'plan.pkl')
# planned volume over the capture box (for the checks and the renders)
V = S.A.copy()
pal = list(S.pal)
pidx = {s: i for i, s in enumerate(pal)}
for (x, y, z), s in D.items():
    i = pidx.get(s)
    if i is None:
        i = pidx[s] = len(pal); pal.append(s)
    yi = y - Y0
    if 0 <= yi < NY:
        V[yi, z - Z0, x - X0] = i
np.save(HERE + 'vol_after.npy', V)
json.dump({'pal': pal, 'y0': Y0, 'x0': X0, 'z0': Z0}, open(HERE + 'vol_after_pal.json', 'w'))
print('\n'.join(NOTES))
print('houses', [(h['name'], h['origin'], h['size']) for h in HOUSES])
