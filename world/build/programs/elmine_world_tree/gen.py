"""elmine_world_tree: the Divine Tree of Elmine (Sarion's capital), our interpretation of the owner's reference image.
Live block snapshot (before_blocks.npz) -> model array -> terraces, lake, paths, stairs, roots, trunk, branches, canopy,
buildings, lights -> edits {(x, y, z): state} in plan.pkl (+ structs for the 1:1 check).

    python world/build/programs/elmine_world_tree/gen.py        (deterministic; writes plan.pkl and preview pngs)

Geometry (all ours): trunk centre (CX, CZ); ground (plate) top y 75; four stacked rock terraces T1..T4 (tops y 83, 91,
99, 106) with organic outlines, flared cliff feet, moss/calcite faces; twisting fluted trunk (11 root ribs) from T4 to
y ~206; 9 main boughs + forks + 4 leaders; a lumpy column canopy (leaves only between a top and a capped underside, so
no sealed voids); 13 roots that leave the trunk foot and drape over the terrace cliffs, arching over the paths; a lake
in front (north-east, real water, banks checked); 3-wide paths to the road hub, ulgracia_south_road and the Sainte trail."""
import sys, math, json, random, pickle
from collections import deque
import numpy as np
from lv import *  # noqa
import common as C
from kit import all_templates, rotate, FACES

R = random.Random(20261125)
CX, CZ = -1478, 1618
G0 = 75                                  # plate top block
TOPS = [85, 95, 104, 112]
BASE_R = [77, 57, 39, 25]
FRONT = [4, 3, 1, 0]                     # extra ledge towards the north (the lake / approach side)
HUB = (-1456, 1489)

# ---------------------------------------------------------------- snapshot -> model
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A0 = D['arr'].astype(np.int32)
Y0, X0, Z0 = int(D['y0']), int(D['x0']), int(D['z0'])
pal = [str(s) for s in D['pal']]
NY, NZ, NX = A0.shape
M = A0.copy()
IDX = {s: i for i, s in enumerate(pal)}


def P(s):
    i = IDX.get(s)
    if i is None:
        i = IDX[s] = len(pal)
        pal.append(s)
    return i


AIR = P('minecraft:air')
AIRS = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
GROUND_KEYS = ('stone', 'dirt', 'grass_block', 'podzol', 'mud', 'clay', 'sand', 'gravel', 'andesite', 'diorite', 'granite',
               'tuff', 'deepslate', 'calcite', '_ore', 'moss_block', 'dirt_path', 'farmland', 'mycelium', 'cobblestone',
               'terracotta', 'sandstone', 'bedrock', 'smooth_quartz')
NOT_GROUND = ('_slab', '_stairs', '_wall', 'button', 'pressure_plate', 'stone_bricks', 'brick', 'polished', 'chiseled',
              'cut_')


def is_ground(s):
    n = s.split('[')[0]
    return any(k in n for k in GROUND_KEYS) and not any(k in n for k in NOT_GROUND)


def yi(y):
    return y - Y0


XX, ZZ = np.meshgrid(np.arange(NX) + X0, np.arange(NZ) + Z0)
gmask = np.array([is_ground(s) for s in pal])[A0]
ys_ = np.arange(NY)[:, None, None]
GTOP = np.where(gmask.any(0), np.where(gmask, ys_, -1).max(0) + Y0, Y0)        # top ground y per column
del gmask
DX, DZ = XX - CX, ZZ - CZ
DIST = np.hypot(DX, DZ)
TH = np.arctan2(DZ, DX)


def col(x, z):
    return z - Z0, x - X0


def setc(x, y, z, s):
    M[y - Y0, z - Z0, x - X0] = P(s) if isinstance(s, str) else s


def getc(x, y, z):
    return pal[M[y - Y0, z - Z0, x - X0]]


def hsh(x, y, z, seed=0):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


# ---------------------------------------------------------------- roads (keep clear)
ROADS = {r['id']: r for r in json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']}
KEEP_ROADS = ['ulgracia_south_road', 'sainte_malukshure_trail', 'fulbrosia_stair', 'southern_royal_road']


def seg_dist(X, Z, pts):
    d = np.full(X.shape, 1e9)
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        L2 = vx * vx + vz * vz or 1e-9
        t = np.clip(((X - ax) * vx + (Z - az) * vz) / L2, 0, 1)
        d = np.minimum(d, np.hypot(X - ax - t * vx, Z - az - t * vz))
    return d


ROADD = np.full(XX.shape, 1e9)
for rid in KEEP_ROADS:
    pts = [(p[0] + 0.5 * 0, p[1]) for p in ROADS[rid]['points'] if X0 - 20 < p[0] < X0 + NX + 20 and Z0 - 20 < p[1] < Z0 + NZ + 20]
    if len(pts) > 1:
        ROADD = np.minimum(ROADD, seg_dist(XX + 0.5, ZZ + 0.5, pts))


# ---------------------------------------------------------------- terraces
def radius(k, th):
    b = BASE_R[k]
    s = 1 + 0.055 * np.sin(3 * th + 0.7 + k) + 0.04 * np.sin(5 * th + 2.1 * k) + 0.025 * np.sin(9 * th + 1.3 + k * 0.6)
    return b * s + FRONT[k] * np.maximum(0, -np.sin(th)) ** 2


RK = []
for k in range(4):
    r = radius(k, TH)
    if k:
        r = np.minimum(r, RK[k - 1] - 11)
    RK.append(r)
TOPM = []
for k in range(4):
    m = DIST < RK[k]
    if k == 0:
        m &= ROADD >= 9
    else:
        m &= TOPM[k - 1]
    TOPM.append(m)
ROCK = np.zeros(M.shape, bool)                      # terrace rock cells (texture pass)
FOOT = []                                           # per terrace: columns with rock at its lowest layer
for k in range(4):
    yk = TOPS[k]
    yb = G0 if k == 0 else TOPS[k - 1]
    foot = np.zeros(XX.shape, bool)
    for y in range(yb + 1 - (4 if k == 0 else 0), yk + 1):
        f = (yk - y) / (yk - yb)
        fl = 2.0 * max(f, 0) ** 1.5
        nz = (vnoise(XX * 1.0 + y * 7.0, ZZ * 1.0 - y * 5.0, 5.0, 31 + k) - 0.5) * 2.0 if y <= yk - 2 else 0.0
        m = DIST < RK[k] + fl + nz
        if k == 0:
            m &= ROADD >= 7
            m &= (GTOP < y) | (y > G0)            # only build above the live ground
        else:
            m &= DIST < RK[k - 1] - 3
        if y == yk:
            m = TOPM[k].copy()
        if y == yb + 1:
            foot |= m
        ROCK[yi(y)] |= m
        M[yi(y)][m] = P('minecraft:stone')
    FOOT.append(foot)
FOOT1 = ROCK[yi(G0 + 1)].copy()                     # T1 footprint at the plate level
# fill under T1 down to the live ground (plate 75; forest edge 72..75)
for y in range(G0 - 4, G0 + 1):
    m = FOOT1 & (GTOP < y)
    M[yi(y)][m] = P('minecraft:stone')
    ROCK[yi(y)] |= m
SURF = np.where(TOPM[3], TOPS[3], np.where(TOPM[2], TOPS[2], np.where(TOPM[1], TOPS[1], np.where(TOPM[0], TOPS[0], -999))))


def level_of(x, z):
    """terrace index (0..3) whose flat top holds column (x, z), or -1 (plate/ground)"""
    j, i = col(x, z)
    for k in (3, 2, 1, 0):
        if TOPM[k][j, i]:
            return k
    return -1


def surf_y(x, z):
    k = level_of(x, z)
    return TOPS[k] if k >= 0 else int(GTOP[col(x, z)])


# ---------------------------------------------------------------- clear zone (old precinct, trees, plants)
def dilate2(m, r):
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:] |= out[:-1]; n[:-1] |= out[1:]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]
        out = n
    return out


# ---------------------------------------------------------------- lake (north-east, in front of the tree)
LX, LZ = -1437, 1531
lq = np.full(XX.shape, 9.0)
for (bx, bz, ra, rb, rot) in ((-1474, 1518, 22, 10, 0.05), (-1449, 1522, 15, 10, 0.6), (-1431, 1534, 12, 9, 0.8),
                              (-1497, 1524, 10, 7, -0.5)):
    u = (XX - bx) * math.cos(rot) + (ZZ - bz) * math.sin(rot)
    v = -(XX - bx) * math.sin(rot) + (ZZ - bz) * math.cos(rot)
    lq = np.minimum(lq, (u / ra) ** 2 + (v / rb) ** 2)
lq = lq + (vnoise(XX, ZZ, 8.0, 77) - 0.5) * 0.7 + (vnoise(XX, ZZ, 3.5, 78) - 0.5) * 0.25
PATH_N = [HUB, (-1462, 1506), (-1471, 1523), (CX, 1537)]
PATHD_N = seg_dist(XX + 0.5, ZZ + 0.5, PATH_N)
lq = lq + np.maximum(0, (14 - ROADD) / 6.0) * 0.8
LAKE = (lq < 1.0) & (ROADD >= 8) & ~dilate2(FOOT1, 5)
LAKE &= np.abs(GTOP - G0) <= 1
CLEAR = dilate2(FOOT1, 7) | dilate2(LAKE, 3) | (PATHD_N <= 3.5)
CLEAR |= (XX >= -1512) & (XX <= -1428) & (ZZ >= 1486) & (ZZ <= 1642)      # old precinct + old quartz path boxes
CLEAR &= ROADD >= 3.5
nat_clear = 0
for y in range(G0 - 3, NY + Y0):
    lay = M[yi(y)]
    gm = (np.array([is_ground(s) for s in pal])[lay])
    above = y > GTOP
    roadlike = np.array([any(t in s_ for t in ('dirt_path', 'coarse_dirt', 'cobblestone', 'gravel')) for s_ in pal])[lay]
    m = CLEAR & above & ~gm & (lay != AIR) & ~ROCK[yi(y)] & ~roadlike
    nat_clear += int(m.sum())
    lay[m] = AIR
    # old precinct ground pieces (quartz floor, calcite ring, moss lawn) on the plate -> grass (outside new work)
    if y in (G0, G0 + 1):
        oldm = CLEAR & ~ROCK[yi(y)] & np.isin(lay, [P('minecraft:smooth_quartz'), P('minecraft:calcite'), P('minecraft:moss_block'),
                                                   P('minecraft:quartz_pillar[axis=y]')])
        lay[oldm] = P('minecraft:grass_block[snowy=false]') if y == G0 else AIR
# lake water
lake_cells = 0
LD = np.clip(1.0 - lq, 0, 1)
for j, i in zip(*np.nonzero(LAKE)):
    x, z = int(i + X0), int(j + Z0)
    depth = 1 + int(round(4.0 * min(1.0, LD[j, i] * 2.2)))
    bed = G0 - depth
    for y in range(bed + 1, G0 + 1):
        setc(x, y, z, 'minecraft:water[level=0]'); lake_cells += 1
    h = hsh(x, 0, z, 5)
    setc(x, bed, z, 'minecraft:sand' if h < 0.45 else 'minecraft:gravel' if h < 0.75 else 'minecraft:clay')
    setc(x, bed - 1, z, 'minecraft:dirt')
    for y in range(G0 + 1, G0 + 6):
        setc(x, y, z, 'minecraft:air')
# banks: every dry neighbour of the lake holds solid ground up to the water level
bank_fix = 0
for j, i in zip(*np.nonzero(dilate2(LAKE, 1) & ~LAKE)):
    x, z = int(i + X0), int(j + Z0)
    for y in range(G0 - 5, G0 + 1):
        s = getc(x, y, z)
        if s.split('[')[0] in AIRS or not (is_ground(s) or ROCK[yi(y), j, i]):
            setc(x, y, z, 'minecraft:grass_block[snowy=false]' if y == G0 else 'minecraft:dirt'); bank_fix += 1

# ---------------------------------------------------------------- stairs and paths
RES = np.zeros(XX.shape, bool)       # reserved columns (paths, stairs, houses): no roots/decor on their walk cells
WALK = {}                            # (x, z) -> walk y (first air) of path / stair cells
STAIRS = []


BRIDGE = []
NEARLAKE = dilate2(LAKE, 1) & ~LAKE


def paving(x, z, seed=3):
    h = hsh(x, 0, z, seed)
    return 'minecraft:smooth_quartz' if h < 0.62 else 'minecraft:calcite' if h < 0.86 else 'minecraft:polished_diorite'


def edge_along(k, lat, axis, sign):
    """first column of terrace k's flat top when walking along the line (axis 'z' -> x = lat) from outside towards
    the centre; sign = +1 when that walk goes towards +z/+x"""
    if axis == 'z':
        i = lat - X0
        rng = range(0, NZ) if sign > 0 else range(NZ - 1, -1, -1)
        for j in rng:
            if TOPM[k][j, i] and abs(j + Z0 - CZ) < 90:
                return j + Z0
    else:
        j = lat - Z0
        rng = range(0, NX) if sign > 0 else range(NX - 1, -1, -1)
        for i in rng:
            if TOPM[k][j, i]:
                return i + X0
    raise SystemExit(f'no edge for terrace {k}')


def stair(k, lat, axis, sign, half):
    """stair from below up onto terrace k: climbs in direction sign along axis, centre line lat, width 2*half+1"""
    yh = TOPS[k]
    yl = G0 if k == 0 else TOPS[k - 1]
    e = edge_along(k, lat, axis, sign)
    face = {('z', 1): 'south', ('z', -1): 'north', ('x', 1): 'east', ('x', -1): 'west'}[(axis, sign)]
    h = yh - yl
    cells = []
    for jstep in range(h):
        a = e - sign * (1 + jstep)
        ys = yh - jstep
        for o in range(-half - 1, half + 2):
            x, z = (lat + o, a) if axis == 'z' else (a, lat + o)
            side = abs(o) == half + 1
            for y in range(yl - 2, ys):
                setc(x, y, z, 'minecraft:stone_bricks')
            if side:
                setc(x, ys, z, 'minecraft:stone_bricks')
                setc(x, ys + 1, z, 'minecraft:diorite_wall')
                for y in range(ys + 2, yh + 6):
                    if ROCK[yi(y), z - Z0, x - X0] or getc(x, y, z) != 'minecraft:air':
                        setc(x, y, z, 'minecraft:air')
            else:
                setc(x, ys, z, f'minecraft:stone_brick_stairs[facing={face},half=bottom,shape=straight,waterlogged=false]')
                for y in range(ys + 1, yh + 6):
                    setc(x, y, z, 'minecraft:air')
                WALK[(x, z)] = ys + 1
            RES[z - Z0, x - X0] = True
            cells.append((x, z))
    foot = e - sign * (h + 1)
    STAIRS.append(dict(k=k, lat=lat, axis=axis, sign=sign, half=half, edge=e, foot=foot, face=face))
    return foot, e


def lay_path(cells_xz, seed=3, clear_h=4):
    for (x, z) in cells_xz:
        j, i = z - Z0, x - X0
        if not (0 <= j < NZ and 0 <= i < NX) or (x, z) in WALK and RES[j, i] and WALK[(x, z)] != surf_y(x, z) + 1:
            continue
        if ROADD[j, i] < 4.0:                # never repave the existing road / trail surface
            continue
        y = surf_y(x, z)
        if LAKE[j, i]:                       # bridge deck over the lake (walk one higher)
            setc(x, G0 + 1, z, paving(x, z, seed))
            for yy in range(G0 + 2, G0 + 6):
                setc(x, yy, z, 'minecraft:air')
            WALK[(x, z)] = G0 + 2
            RES[j, i] = True
            BRIDGE.append((x, z))
            continue
        if NEARLAKE[j, i] and level_of(x, z) < 0:   # ramp half step onto the deck
            setc(x, y, z, paving(x, z, seed))
            setc(x, y + 1, z, 'minecraft:smooth_quartz_slab[type=bottom,waterlogged=false]')
            for yy in range(y + 2, y + 1 + clear_h):
                setc(x, yy, z, 'minecraft:air')
            WALK[(x, z)] = y + 2
            RES[j, i] = True
            continue
        setc(x, y, z, paving(x, z, seed))
        for yy in range(y + 1, y + 1 + clear_h):
            setc(x, yy, z, 'minecraft:air')
        WALK[(x, z)] = y + 1
        RES[j, i] = True


def band(pts, half):
    d = seg_dist(XX + 0.5, ZZ + 0.5, pts)
    return [(int(i + X0), int(j + Z0)) for j, i in zip(*np.nonzero(d <= half))]


# main axis north (5 wide) G->T1->T2->T3->T4, south (3 wide) T1->T2->T3, east and west (3 wide) G->T1
foot_n, _ = stair(0, CX, 'z', 1, 2)
for k in (1, 2, 3):
    stair(k, CX, 'z', 1, 2)
for k in (1, 2):
    stair(k, CX, 'z', -1, 1)
EZ, WZ = CZ - 22, CZ - 12
foot_e, _ = stair(0, EZ, 'x', -1, 1)
foot_w, _ = stair(0, WZ, 'x', 1, 1)
# ground paths (3 wide): hub -> north stair, east stair -> ulgracia_south_road, west stair -> Sainte trail
PATH_N[-1] = (CX + 0.5, foot_n + 0.5)
ul = [p[:2] for p in ROADS['ulgracia_south_road']['points']]
st = [p[:2] for p in ROADS['sainte_malukshure_trail']['points']]


def nearest(pts, q):
    return min(pts, key=lambda p: math.hypot(p[0] - q[0], p[1] - q[1]))


E_END = nearest(ul, (foot_e + 30, EZ))
W_END = nearest(st, (foot_w - 10, WZ))
PATHS = {
    'elmine_tree_path': [HUB, (-1462.5, 1506.5), (-1471.5, 1523.5), (CX + 0.5, foot_n + 0.5)],
    'elmine_east_path': [(foot_e + 0.5, EZ + 0.5), (foot_e + 14.5, EZ + 0.5), (E_END[0], E_END[1])],
    'elmine_west_path': [(foot_w + 0.5, WZ + 0.5), (W_END[0], W_END[1])],
}
for name, pts in PATHS.items():
    lay_path(band(pts, 1.5))
# bridge railings (diorite walls, lantern on every 6th) and quartz piers under the deck centre line
bset = set(BRIDGE)
LIGHTS_EARLY = []
rail = 0
for (x, z) in BRIDGE:
    for (a, b) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = (x + a, z + b)
        j, i = q[1] - Z0, q[0] - X0
        if q in bset or (q in WALK) or not (LAKE[j, i] or NEARLAKE[j, i]):
            continue
        setc(q[0], G0 + 1, q[1], 'minecraft:diorite_wall'); rail += 1
        if (q[0] + q[1]) % 6 == 0:
            setc(q[0], G0 + 2, q[1], 'minecraft:lantern[hanging=false,waterlogged=false]')
            LIGHTS_EARLY.append(('rail', q[0], G0 + 2, q[1]))
        RES[j, i] = True
for n, (x, z) in enumerate(sorted(BRIDGE, key=lambda c: (c[1], c[0]))):
    d = PATHD_N[z - Z0, x - X0]
    if d < 0.5 and (z % 7 == 0):
        y = G0
        while getc(x, y, z).startswith('minecraft:water'):
            setc(x, y, z, 'minecraft:quartz_pillar[axis=y]'); y -= 1

# terrace ring paths (3 wide, 2 blocks in from the cliff edge) + spokes along the stair axes
for k in (0, 1, 2):
    ring = TOPM[k] & ~FOOT[k + 1] & (DIST >= RK[k] - 5.2) & (DIST < RK[k] - 2.0)
    ring &= ~dilate2(FOOT[k + 1], 1)
    lay_path([(int(i + X0), int(j + Z0)) for j, i in zip(*np.nonzero(ring))], seed=11 + k)
for s in STAIRS:
    k = s['k']
    # spoke on the terrace the stair arrives on: from the edge inwards to the next stair foot / upper cliff
    for o in range(-s['half'], s['half'] + 1):
        a = s['edge']
        for step in range(40):
            x, z = (s['lat'] + o, a) if s['axis'] == 'z' else (a, s['lat'] + o)
            j, i = z - Z0, x - X0
            if level_of(x, z) != k or (k < 3 and FOOT[k + 1][j, i]) or (k == 3 and DIST[j, i] < 23):
                break
            lay_path([(x, z)], seed=21)
            a += s['sign']
# T4 forecourt in front of the trunk door
lay_path([(x, z) for x in range(CX - 3, CX + 4) for z in range(CZ - 27, CZ - 22) if level_of(x, z) == 3], seed=23)

# ---------------------------------------------------------------- wood: trunk, roots, boughs
WOOD = np.zeros(M.shape, bool)
RIB = np.full(M.shape, -1, np.int8)
AXIS = np.zeros(M.shape, np.int8)       # 0 y, 1 x, 2 z


def trunk_r(y):
    y = y - (TOPS[3] - 106)              # profile written for a T4 top at y 106
    if y <= 106:
        return 22.0
    if y <= 118:
        return 16 + 6 * ((118 - y) / 12) ** 2
    if y <= 165:
        return 16 - 5 * (y - 118) / 47
    if y <= 185:
        return 11 - 2.5 * (y - 165) / 20
    return max(2.5, 8.5 - 6 * (y - 185) / 21)


NRIB = 11
RIB0 = [2 * math.pi * i / NRIB + R.uniform(-0.15, 0.15) for i in range(NRIB)]
RIBW = [R.uniform(0.88, 1.12) for _ in range(NRIB)]
TW = 0.0105
for y in range(TOPS[3] - 6, TOPS[3] + 101):
    r = trunk_r(y)
    w = int(r + 3)
    j1, j2, i1, i2 = CZ - w - Z0, CZ + w - Z0 + 1, CX - w - X0, CX + w - X0 + 1
    sx, sz = XX[j1:j2, i1:i2] + 0.5 - (CX + 0.5), ZZ[j1:j2, i1:i2] + 0.5 - (CZ + 0.5)
    inside = np.hypot(sx, sz) < r * 0.6
    rib = np.full(sx.shape, -1, np.int8)
    best = np.full(sx.shape, 9e9)
    for n in range(NRIB):
        a = RIB0[n] + TW * (y - TOPS[3]) + 0.12 * math.sin(y / 13.0 + n)
        rr = 0.43 * r * RIBW[n] * (0.92 + 0.16 * math.sin(y / 9.0 + 2 * n))
        dc = r - rr * 0.78
        d = np.hypot(sx - dc * math.cos(a), sz - dc * math.sin(a)) / rr
        m = (d < 1.0) & (d < best)
        rib[m] = n
        best = np.minimum(best, np.where(d < 1.0, d, 9e9))
    m = inside | (rib >= 0)
    WOOD[yi(y), j1:j2, i1:i2] |= m
    RIB[yi(y), j1:j2, i1:i2] = np.where(m, rib, RIB[yi(y), j1:j2, i1:i2])


def stamp(cx, cy, cz, r, rib=-1, axis=0, only_air=False):
    ri = int(math.ceil(r))
    for x in range(int(cx) - ri, int(cx) + ri + 1):
        for z in range(int(cz) - ri, int(cz) + ri + 1):
            for y in range(int(cy) - ri, int(cy) + ri + 1):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 + (z + 0.5 - cz) ** 2 <= r * r:
                    j, i, k = z - Z0, x - X0, y - Y0
                    if 0 <= j < NZ and 0 <= i < NX and 0 <= k < NY and not WOOD[k, j, i]:
                        WOOD[k, j, i] = True
                        RIB[k, j, i] = rib
                        AXIS[k, j, i] = axis


def axis_of(dx, dy, dz):
    a = (abs(dy), abs(dx), abs(dz))
    return a.index(max(a))


def tube(pts, rads, rib=-1, step=0.5):
    """sphere sweep along a polyline [(x, y, z)] with radii per point"""
    for (a, ra), (b, rb) in zip(zip(pts[:-1], rads[:-1]), zip(pts[1:], rads[1:])):
        L = math.dist(a, b)
        n = max(1, int(L / step))
        ax_ = axis_of(b[0] - a[0], b[1] - a[1], b[2] - a[2])
        for t in range(n + 1):
            f = t / n
            stamp(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, ra + (rb - ra) * f, rib, ax_)


def bez(p0, p1, p2, n):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(tuple((1 - t) ** 2 * p0[c] + 2 * (1 - t) * t * p1[c] + t * t * p2[c] for c in range(3)))
    return out


# roots: leave the trunk foot, run over T4 and drape over the cliffs; arch over walk cells
AVOID = [-math.pi / 2, math.pi / 2, math.atan2(EZ - CZ, 60), math.atan2(WZ - CZ, -60)]
ROOTS = []
ang = []
a_base = R.uniform(0, 0.5)
for n in range(13):
    aa = a_base + 2 * math.pi * n / 13 + R.uniform(-0.1, 0.1)
    aa = (aa + math.pi) % (2 * math.pi) - math.pi
    for b in AVOID:                     # keep 0.26 rad (~15 deg) off the stair axes
        dd = (aa - b + math.pi) % (2 * math.pi) - math.pi
        if abs(dd) < 0.26:
            aa = b + (0.26 if dd >= 0 else -0.26)
    ang.append(aa)
ends = [1, 0, 2, 0, 1, -1, 0, 1, 0, 2, -1, 0, 1]          # terrace index where the root ends (-1 = on the plate)


def top_at(x, z):
    j, i = col(int(math.floor(x)), int(math.floor(z)))
    if not (0 <= j < NZ and 0 <= i < NX):
        return G0
    for y in range(TOPS[3] + 1, G0 - 6, -1):
        if ROCK[yi(y), j, i]:
            return y
    return int(GTOP[j, i])


for n, a0 in enumerate(ang):
    e = ends[n % len(ends)]
    th0 = a0
    rend_base = (float(RK[e][col(int(CX + 60 * math.cos(th0)), int(CZ + 60 * math.sin(th0)))]) if e >= 0 else 0)
    if e >= 0:
        rho_end = max(28.0, min(rend_base - 3.0, (RK[e + 1][col(int(CX + 40 * math.cos(th0)), int(CZ + 40 * math.sin(th0)))]
                                                   if e < 3 else 22) + 6 + R.uniform(0, 5)))
    else:
        rho_end = float(radius(0, np.array(th0))) + R.uniform(7, 13)
    r0 = R.uniform(4.6, 6.0)
    pts, rads, surf = [], [], []
    rho = 13.0
    wob = R.uniform(0, 6.28)
    while rho <= rho_end:
        th = th0 + 0.13 * math.sin(rho / 8.0 + wob)
        x, z = CX + 0.5 + rho * math.cos(th), CZ + 0.5 + rho * math.sin(th)
        surf.append(top_at(x, z))
        t = (rho - 13) / max(1, rho_end - 13)
        rads.append(1.3 + (r0 - 1.3) * (1 - t) ** 1.2)
        pts.append([x, 0.0, z])
        rho += 0.5
    # centre height: hug the surface (max over the last 2.5 blocks -> drape over the cliff edges)
    for q in range(len(pts)):
        s = max(surf[max(0, q - 5):q + 1])
        c = s + 1 + 0.25 * rads[q]
        if q < 10:                          # rise into the trunk foot
            c = max(c, TOPS[3] + 1 + rads[q] * 0.6)
        pts[q][1] = c
    # arch over walk cells: lift so that the tube bottom clears walk y + 3
    lift = [0.0] * len(pts)
    for q, p in enumerate(pts):
        x, z = int(math.floor(p[0])), int(math.floor(p[2]))
        need = 0.0
        rr = int(rads[q]) + 2
        for ox in range(-rr, rr + 1):
            for oz in range(-rr, rr + 1):
                w = WALK.get((x + ox, z + oz))
                if w is not None and math.hypot(ox, oz) <= rads[q] + 1.2 and abs(w - 1 - surf[q]) <= 1:
                    need = max(need, w + 3 + rads[q] - p[1])
        lift[q] = need
    sm = [max(lift[max(0, q - 8):q + 9]) for q in range(len(lift))]
    for q in range(len(pts)):
        pts[q][1] += sm[q]
    tube([tuple(p) for p in pts], rads, rib=n % NRIB)
    ROOTS.append(dict(angle=round(a0, 3), end_terrace=e + 1, length=round(rho_end - 13, 1), r0=round(r0, 2)))

# boughs: 9 main + 2 forks each + 4 leaders
BRANCH_TIPS, BLOBS, HANG = [], [], []
for b in range(9):
    al = 2 * math.pi * b / 9 + R.uniform(-0.2, 0.2) + 0.3
    ys = TOPS[3] + 44 + (b % 3) * 9 + R.uniform(0, 4)
    L = R.uniform(44, 60) - (b % 3) * 3
    H = R.uniform(18, 28)
    dx, dz = math.cos(al), math.sin(al)
    p0 = (CX + 0.5 + 2 * dx, ys, CZ + 0.5 + 2 * dz)
    p1 = (CX + 0.5 + dx * L * 0.5, ys + H * 0.12, CZ + 0.5 + dz * L * 0.5)
    p2 = (CX + 0.5 + dx * L, ys + H, CZ + 0.5 + dz * L)
    pts = bez(p0, p1, p2, 28)
    rads = [6.0 - 3.6 * (i / 28) for i in range(29)]
    tube(pts, rads, rib=b % NRIB)
    BLOBS.append((p2, R.uniform(16, 19), R.uniform(10, 12)))
    pm = pts[20]
    BLOBS.append(((pm[0], pm[1] + 5, pm[2]), 15, 9))
    for q in (9, 15):
        HANG.append(pts[q] + (rads[q],))
    for sgn in (-1, 1):
        fa = al + sgn * R.uniform(0.5, 0.7)
        fs = pts[17]
        fl, fh = R.uniform(16, 24), R.uniform(8, 14)
        f2 = (fs[0] + math.cos(fa) * fl, fs[1] + fh, fs[2] + math.sin(fa) * fl)
        f1 = (fs[0] + math.cos(fa) * fl * 0.5, fs[1] + fh * 0.2, fs[2] + math.sin(fa) * fl * 0.5)
        fp = bez(fs, f1, f2, 14)
        tube(fp, [2.6 - 1.2 * (i / 14) for i in range(15)], rib=(b + 3) % NRIB)
        BLOBS.append((f2, R.uniform(13, 16), R.uniform(9, 10)))
for b in range(4):
    al = math.pi / 4 + b * math.pi / 2 + R.uniform(-0.2, 0.2)
    ys = TOPS[3] + R.uniform(88, 94)
    o, u_ = R.uniform(14, 20), R.uniform(18, 24)
    p0 = (CX + 0.5, ys, CZ + 0.5)
    p2 = (CX + 0.5 + math.cos(al) * o, ys + u_, CZ + 0.5 + math.sin(al) * o)
    p1 = (CX + 0.5 + math.cos(al) * o * 0.3, ys + u_ * 0.6, CZ + 0.5 + math.sin(al) * o * 0.3)
    tube(bez(p0, p1, p2, 16), [3.2 - 1.4 * (i / 16) for i in range(17)], rib=b)
    BLOBS.append((p2, R.uniform(20, 24), R.uniform(11, 13)))
BLOBS.append(((CX + 0.5, TOPS[3] + 116, CZ + 0.5), 26, 13))
for b in range(9):
    al = 2 * math.pi * (b + 0.5) / 9 + 0.3
    rr = R.uniform(34, 40)
    BLOBS.append(((CX + 0.5 + math.cos(al) * rr, TOPS[3] + R.uniform(94, 102), CZ + 0.5 + math.sin(al) * rr), 18, 11))

# trunk door + shrine chamber (inside the trunk at T4 level)
for y in range(TOPS[3] + 1, TOPS[3] + 6):
    for z in range(CZ - 30, CZ - 4):
        for x in range(CX - 1, CX + 2):
            if y == TOPS[3] + 5 and x != CX:
                continue
            WOOD[yi(y), z - Z0, x - X0] = False
for y in range(TOPS[3] + 1, TOPS[3] + 10):
    rr = 6.5 if y <= TOPS[3] + 7 else (4.5 if y == TOPS[3] + 8 else 2.5)
    m = DIST < rr
    WOOD[yi(y)][m] = False
# walk cells stay free: 3 high above every path / stair cell (roots that could not arch high enough are cut)
for (x, z), w in WALK.items():
    for y in range(w, w + 3):
        WOOD[yi(y), z - Z0, x - X0] = False
CHAMBER = dict(centre=[CX, TOPS[3] + 1, CZ], radius=6.5, height=9)

# ---------------------------------------------------------------- write wood (textured)
WOODP = {
    'sb': 'minecraft:stripped_birch_wood[axis={a}]', 'bw': 'minecraft:birch_wood[axis={a}]',
    'bo': 'minecraft:bone_block[axis={a}]',
    'ms': 'minecraft:mushroom_stem[down=true,east=true,north=true,south=true,up=true,west=true]',
    'ca': 'minecraft:calcite'}
RIBMAT = ['sb', 'ms', 'sb', 'bo', 'ms', 'sb', 'ms', 'bo', 'sb', 'ms', 'sb']
AX = 'yxz'
ks, js, is_ = np.nonzero(WOOD)
surfw = np.zeros(len(ks), bool)
for (dk, dj, di) in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
    k2, j2, i2 = np.clip(ks + dk, 0, NY - 1), np.clip(js + dj, 0, NZ - 1), np.clip(is_ + di, 0, NX - 1)
    surfw |= ~WOOD[k2, j2, i2]
wood_n = len(ks)
for n in range(len(ks)):
    k, j, i = int(ks[n]), int(js[n]), int(is_[n])
    x, y, z = i + X0, k + Y0, j + Z0
    a = AX[AXIS[k, j, i]]
    if not surfw[n]:
        M[k, j, i] = P(WOODP['sb'].format(a=a))
        continue
    rb = int(RIB[k, j, i])
    nz = vnoise(np.array(x * 1.0 + y * 0.35), np.array(z * 1.0 - y * 0.35), 4.0, 50 + max(rb, 0))
    h = hsh(x, y, z, 9)
    if rb < 0:
        key = 'bw' if h < 0.5 else 'sb' if h < 0.78 else 'ms'
    else:
        key = RIBMAT[rb]
        if nz < 0.25:
            key = 'bw'
        elif nz > 0.8 and h < 0.5:
            key = 'ca'
        elif h < 0.16:
            key = 'ms' if key != 'ms' else 'sb'
    M[k, j, i] = P(WOODP[key].format(a=a))

# ---------------------------------------------------------------- canopy (columns: top .. capped underside)
cx_ = [b[0][0] for b in BLOBS]; cz_ = [b[0][2] for b in BLOBS]
pad = 26
bx1, bx2 = int(min(cx_) - pad), int(max(cx_) + pad)
bz1, bz2 = int(min(cz_) - pad), int(max(cz_) + pad)
sx, sz = np.meshgrid(np.arange(bx1, bx2 + 1) + 0.5, np.arange(bz1, bz2 + 1) + 0.5)
TOPC = np.full(sx.shape, -1e9); BOTC = np.full(sx.shape, 1e9)
for (c, rx, ry) in BLOBS:
    q = ((sx - c[0]) ** 2 + (sz - c[2]) ** 2) / (rx * rx)
    inn = q < 1
    s = np.sqrt(np.clip(1 - q, 0, 1))
    TOPC = np.where(inn, np.maximum(TOPC, c[1] + ry * s), TOPC)
    BOTC = np.where(inn, np.minimum(BOTC, c[1] - ry * 0.72 * s), BOTC)
TOPC = TOPC + (vnoise(sx, sz, 5.0, 91) - 0.5) * 3.0
BOTC = np.maximum(BOTC + (vnoise(sx, sz, 4.0, 92) - 0.5) * 3.0, TOPC - 12)
leaf_n = 0
LEAF = {'oak': 'minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]',
        'jungle': 'minecraft:jungle_leaves[distance=1,persistent=true,waterlogged=false]',
        'birch': 'minecraft:birch_leaves[distance=1,persistent=true,waterlogged=false]',
        'azalea': 'minecraft:azalea_leaves[distance=1,persistent=true,waterlogged=false]'}
LEAFI = {k: P(v) for k, v in LEAF.items()}
LEAFSET = set(LEAFI.values())
for jj, ii in zip(*np.nonzero(TOPC > BOTC)):
    x, z = int(bx1 + ii), int(bz1 + jj)
    t, b = int(math.floor(TOPC[jj, ii])), int(math.ceil(BOTC[jj, ii]))
    j, i = z - Z0, x - X0
    if not (0 <= j < NZ and 0 <= i < NX):
        continue
    for y in range(b, t + 1):
        k = y - Y0
        if k >= NY or M[k, j, i] != AIR:
            continue
        h = hsh(x, y, z, 13)
        dt = t - y
        if dt < 2:
            key = 'birch' if h < 0.42 else 'oak' if h < 0.85 else 'jungle'
        else:
            key = 'oak' if h < 0.5 else 'jungle' if h < 0.7 else 'azalea' if h < 0.9 else 'birch'
        M[k, j, i] = LEAFI[key]
        leaf_n += 1

# ---------------------------------------------------------------- buildings on the terraces
T = all_templates()
STRUCTS = []
QUEUE = {0: ['ro_large_house_1', 'jp_temple_1', 'ro_small_house_1', 'jp_small_house_5', 'ro_medium_house_1',
             'jp_small_house_2', 'ro_small_house_3', 'jp_library_1', 'ro_small_house_4', 'jp_small_house_6',
             'ro_medium_house_2', 'jp_medium_house_1'],
         1: ['elmine_pavilion_1', 'elmine_pavilion_2', 'jp_small_house_2', 'ro_small_house_3', 'jp_small_house_6'],
         2: ['elmine_pavilion_3', 'elmine_pavilion_4']}
TURN_FOR = {}   # (template door facing, wanted facing) -> clockwise quarter turns
ORDER = ['north', 'east', 'south', 'west']
for f in ORDER:
    for w in ORDER:
        TURN_FOR[(f, w)] = (ORDER.index(w) - ORDER.index(f)) % 4


def solid_state(s):
    n = s.split('[')[0]
    return n not in AIRS and 'water' not in n


def try_place(name, k, th, off=0.0):
    t0 = T[name]
    dd = sorted(t0['doors'] or t0.get('open', []), key=lambda d: d[1])
    if not dd:
        return None
    # wanted door facing: the cardinal nearest to "outwards"
    ox, oz = math.cos(th), math.sin(th)
    want = ('east' if ox > 0 else 'west') if abs(ox) > abs(oz) else ('south' if oz > 0 else 'north')
    t = rotate(t0, TURN_FOR[(dd[0][3], want)])
    cand = [q for q in t['doors'] if q[3] == want] or t['doors']
    d = sorted(cand, key=lambda q: q[1])[0]
    w, h, l = t['size']
    gy = d[1]
    yk = TOPS[k]
    # door front cell must land on the inner edge of the ring path: radius RK - 5.5
    rr = float(RK[k][col(int(CX + 50 * ox), int(CZ + 50 * oz))]) if k == 0 else None
    rpath = (float(RK[k][col(int(CX + (BASE_R[k] - 4) * ox), int(CZ + (BASE_R[k] - 4) * oz))]) - 5.6 - off)
    fx, fz = CX + 0.5 + rpath * ox, CZ + 0.5 + rpath * oz          # door front target
    ddx, ddz = FACES[d[3]]
    x0 = int(round(fx - ddx - d[0] - 0.5))
    z0 = int(round(fz - ddz - d[2] - 0.5))
    y0 = yk + 1 - gy
    # footprint check: flat top of terrace k, off the walk cells (except the door front), not on wood, not on another house
    cells = []
    for x in range(x0 - 1, x0 + w + 1):
        for z in range(z0 - 1, z0 + l + 1):
            j, i = z - Z0, x - X0
            if level_of(x, z) != k:
                WHY['level'] += 1; return None
            if k < 3 and FOOT[k + 1][j, i]:
                WHY['foot'] += 1; return None
            if RES[j, i] and not (x0 <= x < x0 + w and z0 <= z < z0 + l and False):
                inner = x0 <= x < x0 + w and z0 <= z < z0 + l
                if inner:
                    WHY['res'] += 1; return None
            for y in range(yk - 1, yk + h + 1):
                if WOOD[yi(y), j, i]:
                    WHY['wood'] += 1; return None
    return t, (x0, y0, z0), d


placed_houses = []
from collections import Counter as _C
WHY = _C()
for k, names in QUEUE.items():
    ths = [-math.pi / 2 + (q + 0.5) * 2 * math.pi / 144 for q in range(144)]
    used = []
    for name in names:
        ok = None
        for th in sorted(ths, key=lambda a: -min([abs((a - u + math.pi) % (2 * math.pi) - math.pi) for u in used] + [9])):
            for off in (0.0, 1.0, 2.0):
                ok = try_place(name, k, th, off)
                if ok:
                    break
            if ok:
                break
        if not ok:
            print('no site for', name, 'on T', k + 1)
            continue
        t, (x0, y0, z0), d = ok
        used.append(th)
        w, h, l = t['size']
        cells = {}
        for (x, y, z), s in t['blocks'].items():
            cells[(x0 + x, y0 + y, z0 + z)] = s
        # clear the box above the terrace, fill holes under the floor with the terrace stone
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + l):
                for y in range(y0, y0 + h):
                    s = cells.get((x, y, z))
                    if s is not None:
                        setc(x, y, z, s)
                    elif y > TOPS[k]:
                        setc(x, y, z, 'minecraft:air')
                for y in range(TOPS[k] - 3, y0):
                    if getc(x, y, z) in ('minecraft:air',):
                        setc(x, y, z, 'minecraft:stone_bricks')
                RES[z - Z0, x - X0] = True
        # door path: from the door front outwards to the ring path
        dx_, dz_ = FACES[d[3]]
        px, pz = x0 + d[0] + dx_, z0 + d[2] + dz_
        spur = []
        for step in range(14):
            if (px, pz) in WALK and step > 0:
                break
            spur.append((px, pz)); spur.append((px + dz_, pz + dx_)); spur.append((px - dz_, pz - dx_))
            px += dx_; pz += dz_
        spur = [c for c in spur if level_of(*c) == k and not (x0 <= c[0] < x0 + w and z0 <= c[1] < z0 + l)]
        lay_path(spur, seed=31)
        STRUCTS.append(dict(name=t['name'], origin=[x0, y0, z0], size=[w, h, l], terrace=k + 1,
                            cells={c: s for c, s in cells.items()}))
        placed_houses.append((t['name'], k + 1, (x0, y0, z0)))

print('house rejects', dict(WHY))
# ---------------------------------------------------------------- terrace texture, decor, vines
ROCKFACE = ['minecraft:stone', 'minecraft:stone', 'minecraft:andesite', 'minecraft:calcite', 'minecraft:calcite',
            'minecraft:diorite', 'minecraft:tuff', 'minecraft:stone']
kk, jj, ii = np.nonzero(ROCK)
stone_i = P('minecraft:stone')
tex_n = 0
for n in range(len(kk)):
    k, j, i = int(kk[n]), int(jj[n]), int(ii[n])
    if M[k, j, i] != stone_i:
        continue
    x, y, z = i + X0, k + Y0, j + Z0
    up_air = k + 1 < NY and pal[M[k + 1, j, i]].split('[')[0] in AIRS
    side_air = any(0 <= j + a < NZ and 0 <= i + b < NX and pal[M[k, j + a, i + b]].split('[')[0] in AIRS
                   for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    h = hsh(x, y, z, 17)
    if up_air:
        s = 'minecraft:grass_block[snowy=false]' if h < 0.74 else 'minecraft:moss_block' if h < 0.92 else \
            'minecraft:rooted_dirt' if h < 0.97 else 'minecraft:coarse_dirt'
        if side_air and h < 0.5:
            s = 'minecraft:moss_block'
    elif side_air:
        band_ = (y + int(3 * vnoise(np.array(float(x)), np.array(float(z)), 11.0, 3))) % 7
        top_d = min([TOPS[q] - y for q in range(4) if TOPS[q] >= y] + [9])
        mossy = vnoise(np.array(x + y * 0.5), np.array(z - y * 0.5), 4.0, 41) + (0.35 if top_d <= 2 else 0)
        if mossy > 0.78:
            s = 'minecraft:moss_block' if h < 0.7 else 'minecraft:mossy_cobblestone'
        elif band_ in (0, 1):
            s = 'minecraft:calcite' if h < 0.8 else 'minecraft:diorite'
        else:
            s = ROCKFACE[int(h * len(ROCKFACE)) % len(ROCKFACE)]
    else:
        above = pal[M[min(k + 1, NY - 1), j, i]]
        s = 'minecraft:dirt' if ('grass' in above or 'moss' in above or 'rooted' in above) else None
        if s is None:
            continue
    M[k, j, i] = P(s)
    tex_n += 1
# decor on the terrace tops (not on walk cells): grass, white/blue flowers, moss carpet, azalea bushes
FLOWERS = ['minecraft:oxeye_daisy', 'minecraft:azure_bluet', 'minecraft:cornflower', 'minecraft:lily_of_the_valley']
decor = 0
for k in range(4):
    for j, i in zip(*np.nonzero(TOPM[k] & ~RES)):
        x, z = int(i + X0), int(j + Z0)
        y = TOPS[k]
        below = pal[M[yi(y), j, i]]
        if pal[M[yi(y + 1), j, i]] != 'minecraft:air' or pal[M[yi(y + 2), j, i]] != 'minecraft:air':
            continue
        h = hsh(x, y, z, 23)
        if 'grass_block' in below:
            s = ('minecraft:short_grass' if h < 0.3 else FLOWERS[int(h * 1000) % 4] if h < 0.345 else
                 'minecraft:azalea' if h < 0.36 else 'minecraft:flowering_azalea' if h < 0.368 else None)
        elif 'moss_block' in below:
            s = 'minecraft:moss_carpet' if h < 0.45 else None
        else:
            s = None
        if s:
            M[yi(y + 1), j, i] = P(s); decor += 1
# vines down the cliff faces (in the air cell beside the face, attached to it)
vines = 0
VDIR = {(0, -1): 'north', (0, 1): 'south', (1, 0): 'east', (-1, 0): 'west'}
for k in range(4):
    yk = TOPS[k]
    ring = dilate2(TOPM[k], 1) & ~TOPM[k]
    for j, i in zip(*np.nonzero(ring)):
        x, z = int(i + X0), int(j + Z0)
        if vnoise(np.array(float(x)), np.array(float(z)), 3.0, 61 + k) < 0.72 or RES[j, i]:
            continue
        for (a, b), f in VDIR.items():
            jn, in_ = j + b, i + a
            if 0 <= jn < NZ and 0 <= in_ < NX and TOPM[k][jn, in_]:
                L = 2 + int(hsh(x, k, z, 71) * 5)
                for y in range(yk - 1, yk - 1 - L, -1):
                    if pal[M[yi(y), j, i]] != 'minecraft:air' or not ROCK[yi(y), jn, in_] or M[yi(y), jn, in_] == AIR:
                        break
                    M[yi(y), j, i] = P(f'minecraft:vine[east={str(f == "east").lower()},north={str(f == "north").lower()},'
                                       f'south={str(f == "south").lower()},up=false,west={str(f == "west").lower()}]')
                    vines += 1
                break

# ---------------------------------------------------------------- lights
LIGHTS = list(LIGHTS_EARLY)


def post(x, z):
    y = surf_y(x, z)
    PLANT = ('short_grass', 'tall_grass', 'fern', 'dandelion', 'poppy', 'bluet', 'tulip', 'daisy', 'cornflower', 'lily',
             'peony', 'lilac', 'rose_bush', 'moss_carpet')
    if any(getc(x, y + q, z) != 'minecraft:air' and not any(p in getc(x, y + q, z) for p in PLANT) for q in (1, 2, 3)):
        return False
    s = getc(x, y, z)
    if not solid_state(s) or 'leaves' in s:
        return False
    setc(x, y + 1, z, 'minecraft:diorite_wall'); setc(x, y + 2, z, 'minecraft:diorite_wall')
    setc(x, y + 3, z, 'minecraft:lantern[hanging=false,waterlogged=false]')
    LIGHTS.append(('post', x, y + 3, z))
    return True


# posts beside the ground paths every 10 blocks, alternating sides
for name, pts in PATHS.items():
    S = []
    for (a, b) in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        for q in range(int(L)):
            S.append((a[0] + (b[0] - a[0]) * q / L, a[1] + (b[1] - a[1]) * q / L, (b[0] - a[0]) / L, (b[1] - a[1]) / L))
    for q in range(4, len(S), 10):
        x, z, ux, uz = S[q]
        sd = 3 if (q // 10) % 2 else -3
        px_, pz_ = int(math.floor(x - uz * sd)), int(math.floor(z + ux * sd))
        j, i = col(px_, pz_)
        if 0 <= j < NZ and 0 <= i < NX and not RES[j, i] and not LAKE[j, i] and ROADD[j, i] > 3:
            post(px_, pz_)
# posts on the inner side of the ring paths every ~12 blocks
for k in (0, 1, 2):
    rp = RK[k] - 6.3
    n = int(2 * math.pi * BASE_R[k] / 12)
    for q in range(n):
        th = 2 * math.pi * q / n
        r_ = float(rp[col(int(CX + (BASE_R[k] - 6) * math.cos(th)), int(CZ + (BASE_R[k] - 6) * math.sin(th)))])
        x, z = int(math.floor(CX + 0.5 + r_ * math.cos(th))), int(math.floor(CZ + 0.5 + r_ * math.sin(th)))
        j, i = col(x, z)
        if level_of(x, z) == k and not RES[j, i] and not FOOT[k + 1][j, i]:
            post(x, z)
# hanging lanterns on chains under the boughs
for (x, y, z, r) in HANG:
    x, z = int(math.floor(x)), int(math.floor(z))
    yb = int(y)
    while yb > 0 and not WOOD[yi(yb), z - Z0, x - X0]:
        yb -= 1
    while WOOD[yi(yb), z - Z0, x - X0]:
        yb -= 1
    L = 3 + int(hsh(x, 0, z, 81) * 4)
    if all(getc(x, yb - q, z) == 'minecraft:air' for q in range(L + 2)):
        for q in range(L):
            setc(x, yb - q, z, 'minecraft:chain[axis=y,waterlogged=false]')
        setc(x, yb - L, z, 'minecraft:lantern[hanging=true,waterlogged=false]')
        LIGHTS.append(('hanging', x, yb - L, z))
# shrine chamber: floor, lanterns, enchanting table, lecterns, hanging lantern
for j, i in zip(*np.nonzero(DIST < 7)):
    x, z = int(i + X0), int(j + Z0)
    setc(x, TOPS[3], z, paving(x, z, 41))
for x in range(CX - 1, CX + 2):
    for z in range(CZ - 30, CZ - 4):
        if WALK.get((x, z)) is None and level_of(x, z) == 3:
            setc(x, TOPS[3], z, paving(x, z, 41))
setc(CX, TOPS[3] + 1, CZ, 'minecraft:enchanting_table')
setc(CX - 2, TOPS[3] + 1, CZ + 2, 'minecraft:lectern[facing=north,has_book=false,powered=false]')
setc(CX + 2, TOPS[3] + 1, CZ + 2, 'minecraft:lectern[facing=north,has_book=false,powered=false]')
for (a, b) in ((-4, -3), (4, -3), (-4, 3), (4, 3)):
    setc(CX + a, TOPS[3] + 1, CZ + b, 'minecraft:lantern[hanging=false,waterlogged=false]')
    LIGHTS.append(('chamber', CX + a, TOPS[3] + 1, CZ + b))
top_ch = TOPS[3] + 9
while getc(CX, top_ch, CZ) == 'minecraft:air':
    top_ch += 1
for y in range(top_ch - 1, TOPS[3] + 5, -1):
    setc(CX, y, CZ, 'minecraft:chain[axis=y,waterlogged=false]')
setc(CX, TOPS[3] + 5, CZ, 'minecraft:lantern[hanging=true,waterlogged=false]')
LIGHTS.append(('chamber', CX, TOPS[3] + 5, CZ))
# door frame: a calcite arch around the trunk door is the trunk itself; two lantern posts beside it
post(CX - 3, CZ - 24); post(CX + 3, CZ - 24)

# ---------------------------------------------------------------- floating pass (model): natural strays go, ours are reported
NONSOLID = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:water', 'minecraft:lava'}
solid_lut = np.array([s.split('[')[0] not in NONSOLID for s in pal])


def floating_mask():
    solid = solid_lut[np.clip(M, 0, len(solid_lut) - 1)] if len(solid_lut) == len(pal) else \
        np.array([s.split('[')[0] not in NONSOLID for s in pal])[M]
    g = np.zeros_like(solid)
    g[0] = solid[0]; g[:, 0] |= solid[:, 0]; g[:, -1] |= solid[:, -1]; g[:, :, 0] |= solid[:, :, 0]; g[:, :, -1] |= solid[:, :, -1]
    while True:
        n = g.copy()
        n[1:] |= g[:-1]; n[:-1] |= g[1:]
        m = n.copy(); n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        m = n.copy(); n[:, :, 1:] |= m[:, :, :-1]; n[:, :, :-1] |= m[:, :, 1:]
        n &= solid
        if (n == g).all():
            break
        g = n
    return solid & ~g


solid_lut = np.array([s.split('[')[0] not in NONSOLID for s in pal])
fl = floating_mask()
fk, fj, fi = np.nonzero(fl)
stray_nat = stray_ours = 0
ours_left = []
for k, j, i in zip(fk, fj, fi):
    if M[k, j, i] == A0[k, j, i]:
        M[k, j, i] = AIR; stray_nat += 1           # a leftover piece of a cut forest tree
    else:
        ours_left.append((int(i + X0), int(k + Y0), int(j + Z0), pal[M[k, j, i]]))
for (x, y, z, s) in ours_left:                      # our own strays (should be none): leaves get dropped, others reported
    if 'leaves' in s:
        setc(x, y, z, 'minecraft:air'); stray_ours += 1
print('floating: removed', stray_nat, 'natural strays,', stray_ours, 'of our leaves;', len(ours_left) - stray_ours,
      'other own cells floating', ours_left[:5] if len(ours_left) - stray_ours else '')

# ---------------------------------------------------------------- light check (block light under the canopy)
solid_lut = np.array([s.split('[')[0] not in NONSOLID for s in pal])
TRANS_KEYS = ('air', 'lantern', 'chain', 'short_grass', 'carpet', 'vine', 'flower', 'daisy', 'bluet', 'lily', 'azalea',
              'water', '_wall', 'slab', 'stairs', 'door', 'lectern', 'enchanting', 'leaves', 'fence', 'torch', 'trapdoor',
              'pane', 'glass', 'sign', 'potted', 'flower_pot', 'lilac', 'peony', 'rose', 'tall_grass', 'poppy', 'dandelion')
EMIT_KEYS = {'minecraft:lantern': 15, 'minecraft:shroomlight': 15, 'minecraft:torch': 14, 'minecraft:wall_torch': 14,
             'minecraft:glowstone': 15, 'minecraft:sea_lantern': 15, 'minecraft:campfire': 15, 'minecraft:jack_o_lantern': 15,
             'minecraft:soul_lantern': 10, 'minecraft:end_rod': 14}
SPAWN_FLOOR_BAD = ('leaves', 'slab', 'stairs', '_wall', 'fence', 'glass', 'lantern', 'chain', 'carpet', 'door', 'water',
                   'lectern', 'enchanting', 'pane', '_bed', 'farmland', 'dirt_path', 'trapdoor', 'air', 'vine',
                   'short_grass', 'tall_grass', 'fern', 'flower', 'lily', 'bluet', 'daisy', 'snow', 'sign',
                   'poppy', 'dandelion', 'cornflower', 'tulip', 'peony', 'lilac', 'rose_bush', 'torch', 'potted', 'button')


def light_map():
    trans = np.array([any(t in s for t in TRANS_KEYS) for s in pal])[M]
    leafy = np.array(['leaves' in s or 'water' in s for s in pal])[M]
    emit = np.array([EMIT_KEYS.get(s.split('[')[0], 0) for s in pal], np.int16)[M]
    Lm = emit.copy()
    for _ in range(15):
        n = Lm.copy()
        for ax in (0, 1, 2):
            for sh in (1, -1):
                r = np.roll(Lm, sh, axis=ax) - 1
                n = np.maximum(n, r)
        n = np.where(trans, n - leafy, 0)
        n = np.maximum(n, emit)
        Lm = np.maximum(n, 0)
    return Lm


cover = np.array([('leaves' in s) or s.startswith('minecraft:stripped_birch') or 'mushroom_stem' in s or 'bone_block' in s
                  or 'birch_wood' in s for s in pal])[M]
CANOPY_COL = cover[yi(TOPS[3] + 34):].any(0)              # columns under the canopy / boughs
floor_ok = np.array([solid_lut[q] and not any(b in s for b in SPAWN_FLOOR_BAD) and s not in ('minecraft:azalea', 'minecraft:flowering_azalea') for q, s in enumerate(pal)])
airlike = np.array([s.split('[')[0] in AIRS or any(t in s for t in ('short_grass', 'carpet', 'vine')) for s in pal])
added_lights = 0
for rnd in range(16):
    solid_lut = np.array([s.split('[')[0] not in NONSOLID for s in pal])
    floor_ok = np.array([solid_lut[q] and not any(b in s for b in SPAWN_FLOOR_BAD) and s not in ('minecraft:azalea', 'minecraft:flowering_azalea') for q, s in enumerate(pal)])
    airlike = np.array([s.split('[')[0] in AIRS or any(t in s for t in ('short_grass', 'carpet', 'vine')) for s in pal])
    Lm = light_map()
    F = floor_ok[M[:-2]] & airlike[M[1:-1]] & airlike[M[2:]] & (Lm[1:-1] == 0) & CANOPY_COL[None]
    F[: yi(G0)] = False
    dk, dj, di = np.nonzero(F)
    if not len(dk):
        break
    seen = set()
    for k, j, i in zip(dk, dj, di):
        b = (k // 12, j // 12, i // 12)
        if b in seen:
            continue
        seen.add(b)
        x, y, z = int(i + X0), int(k + Y0), int(j + Z0)     # y = floor block
        fs = pal[M[k, j, i]]
        if WOOD[k, j, i]:
            M[k, j, i] = P('minecraft:shroomlight'); LIGHTS.append(('shroomlight', x, y, z))
        elif not RES[j, i] or (x, z) not in WALK:
            M[k + 1, j, i] = P('minecraft:lantern[hanging=false,waterlogged=false]'); LIGHTS.append(('lantern', x, y + 1, z))
        else:
            M[k, j, i] = P('minecraft:shroomlight'); LIGHTS.append(('shroomlight', x, y, z))
        added_lights += 1
Lm = light_map()
solid_lut = np.array([s.split('[')[0] not in NONSOLID for s in pal])
floor_ok = np.array([solid_lut[q] and not any(b in s for b in SPAWN_FLOOR_BAD) and s not in ('minecraft:azalea', 'minecraft:flowering_azalea') for q, s in enumerate(pal)])
airlike = np.array([s.split('[')[0] in AIRS or any(t in s for t in ('short_grass', 'carpet', 'vine')) for s in pal])
F = floor_ok[M[:-2]] & airlike[M[1:-1]] & airlike[M[2:]] & (Lm[1:-1] == 0) & CANOPY_COL[None]
F[: yi(G0)] = False
dark_left = int(F.sum())

# ---------------------------------------------------------------- edits
diff = M != A0
EK, EJ, EI = np.nonzero(diff)
edits = {(int(i + X0), int(k + Y0), int(j + Z0)): pal[M[k, j, i]] for k, j, i in zip(EK, EJ, EI)}
from collections import Counter
cnt = Counter(s.split('[')[0].replace('minecraft:', '') for s in edits.values())
leaves_final = sum(v for kk_, v in cnt.items() if kk_.endswith('_leaves'))
woodish = int(WOOD.sum())
ys_leaf = [k + Y0 for k in np.nonzero(np.isin(M, list(LEAFSET)).any((1, 2)))[0]]
info = dict(centre=[CX, CZ], tops=TOPS, terrace_radius_base=BASE_R, trunk_base_width=round(2 * trunk_r(107), 1),
            trunk_width_y118=round(2 * trunk_r(118)), canopy_top=int(max(ys_leaf)), canopy_bottom=int(min(ys_leaf)),
            canopy_extent=[int(bx1), int(bz1), int(bx2), int(bz2)], wood_cells=woodish, leaves=leaves_final,
            lake_water=lake_cells, bank_fix=bank_fix, cleared=nat_clear, textured=tex_n, decor=decor, vines=vines,
            lights=len(LIGHTS), lights_added_by_check=added_lights, dark_spawnable_left=dark_left,
            houses=placed_houses, roots=ROOTS, stairs=STAIRS, paths={k: [list(map(float, p)) for p in v] for k, v in PATHS.items()},
            chamber=CHAMBER, edits=len(edits), top_blocks=cnt.most_common(25))
# canopy diameter actually built
lk = np.isin(M, list(LEAFSET)).any(0)
jx = np.nonzero(lk.any(0))[0]; jz = np.nonzero(lk.any(1))[0]
info['canopy_span_x'] = int(jx.max() - jx.min() + 1); info['canopy_span_z'] = int(jz.max() - jz.min() + 1)
pickle.dump(dict(edits=edits, structs=STRUCTS, info=info), open(HERE + 'plan.pkl', 'wb'))
json.dump({k: v for k, v in info.items() if k not in ('top_blocks',)}, open(HERE + 'plan_info.json', 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in info.items() if k not in ('roots', 'stairs', 'paths', 'houses')}, default=str)[:2500])
print('houses', placed_houses)

# ---------------------------------------------------------------- previews (top + side from the north-east)
from PIL import Image
COL = {'leaves': (70, 150, 40), 'birch_leaves': (130, 175, 70), 'water': (50, 90, 210), 'grass': (90, 160, 60),
       'moss': (80, 130, 40), 'calcite': (225, 225, 220), 'stone': (130, 130, 130), 'andesite': (140, 140, 135),
       'diorite': (200, 200, 200), 'tuff': (110, 110, 100), 'stripped_birch': (220, 200, 160), 'birch_wood': (215, 215, 205),
       'bone': (230, 225, 205), 'mushroom_stem': (210, 205, 195), 'quartz': (240, 238, 232), 'prismarine': (80, 160, 150),
       'path': (190, 170, 110), 'lantern': (255, 210, 80), 'shroomlight': (255, 150, 60), 'dirt': (130, 90, 60),
       'log': (120, 100, 70), 'brick': (150, 140, 130), 'sand': (220, 210, 160)}


def colour(s):
    for k_, c in COL.items():
        if k_ in s:
            return c
    return (170, 120, 170)


def render_top():
    img = np.zeros((NZ, NX, 3), np.uint8)
    for j in range(NZ):
        for i in range(NX):
            col_ = M[:, j, i]
            nz_ = np.nonzero(col_ != AIR)[0]
            if len(nz_):
                k = nz_[-1]
                c = np.array(colour(pal[col_[k]]), float) * (0.55 + 0.45 * min(1, max(0, (k + Y0 - 70) / 170)))
                img[j, i] = np.clip(c, 0, 255)
    Image.fromarray(img).resize((NX * 3, NZ * 3), Image.NEAREST).save(HERE + 'preview_top.png')


def render_side():
    # orthographic view looking south-west (from the lake side): project cells on u = x - z, v = y
    H_ = 230
    W_ = NX + NZ
    img = np.full((H_, W_, 3), (150, 200, 240), np.uint8)
    depth = np.full((H_, W_), 1e9)
    nzk, nzj, nzi = np.nonzero(M != AIR)
    for k, j, i in zip(nzk, nzj, nzi):
        if k + Y0 < 60:
            continue
        u_ = i - j + NZ
        v_ = H_ - 1 - (k + Y0 - 40)
        d = -(i + j)
        if 0 <= v_ < H_ and d < depth[v_, u_]:
            depth[v_, u_] = d
            img[v_, u_] = colour(pal[M[k, j, i]])
    Image.fromarray(img).resize((W_ * 2, H_ * 2 * 1), Image.NEAREST).save(HERE + 'preview_side.png')


def render_base():
    from PIL import Image as _I
    im = _I.open(HERE + 'preview_side.png')
    w, h = im.size
    im.crop((int(w * 0.18), int(h * 0.45), int(w * 0.72), int(h * 0.92))).resize((int(w * 0.54) * 2, int(h * 0.47) * 2), _I.NEAREST).save(HERE + 'preview_base.png')


if '--nopreview' not in sys.argv:
    render_top()
    render_side()
    render_base()
