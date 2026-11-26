"""sacred_mountain_v2 generator (25/11/2026): the Sacred Mountain of Lubelius reshaped into the anime look (owner request):
a solitary jagged rock peak (summit plateau y 263) with a white temple complex on top, in place of the y 174 mesa.

Inputs : before_blocks.npz (readall.py), site.pkl (analyse.py), terrain.pkl (terrain.py)
Output : plan.pkl {edits {(x,y,z): state}, structs [...], path [...], walk_targets, ...} + plan_top.png
Nothing is sent to the server (apply.py does that).          python world/build/programs/sacred_mountain_v2/gen.py

Parts (all our interpretation of the anime shot + LN 6 "a mountain path fitted with stone stairs" to the summit shrine):
  terrain   designed surface Hn (terrain.py) with the pilgrims' stair cut in as a bench, layered rock (stone, andesite,
            tuff, calcite / diorite streaks), scree, grass on the low gentle slopes, snow on ledges above y 238
  stair     3 wide, max step 1 (stairs blocks), landings; leg A up the east ridge from the trail end (-4213,-857),
            five switchbacks up the summit crag, the last flight through the east gate; kerbs + parapets, lanterns
  lodge     the handover pilgrim_lodge.nbt (unchanged) on a terrace beside leg A (the mid-mountain meeting house)
  temple    white complex on the summit plateau: perimeter wall, 4 corner towers, gate pylons, forecourt obelisks,
            the domed main temple, the sealed court with the handover Inner Sanctum (rotated 90, door east, as before)
            and the handover sealed_ceremonial_court.nbt (unchanged)
  removal   every block of the old sacred_mountain builds (stair tower, lodge, court, plateau path, kerb ring, summit
            stair + podium + Inner Sanctum) is overwritten by the new terrain (air above, rock below)
"""
import sys, math, json, collections
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
from sm import *
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_BUILT, CAT_GROUND, CAT_LOG, CAT_LEAF, CAT_VINE
import program as FP
import terrain as TD

HANDOVER = 'C:/ttl/r2-handover/05-canonlocaties/'
SANCTUM = HANDOVER + 'Lubelius-en-canonstudie/canon-additions-r2/model/inner-sanctum-architecture-UNPLACED.nbt'
LODGE = HANDOVER + 'Sacred-en-Ballachia/architecture/verified-structures/pilgrim_lodge.nbt'
COURT = HANDOVER + 'Sacred-en-Ballachia/architecture/verified-structures/sealed_ceremonial_court.nbt'
YMAX = 319
AIR = 'minecraft:air'

# ---------------------------------------------------------------- before capture -> working volume (y 30..319)
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A0, Y0, X0, Z0, PAL = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
NYB, NZ, NX = A0.shape
NY = YMAX - Y0 + 1
PIDX = {p: i for i, p in enumerate(PAL)}


def pid(state):
    i = PIDX.get(state)
    if i is None:
        i = PIDX[state] = len(PAL)
        PAL.append(state)
    return i


AIR_I = pid(AIR)
BEF = np.full((NY, NZ, NX), AIR_I, np.uint16)
BEF[:NYB] = A0
del A0
CAT = np.array([category(s) for s in PAL], np.uint8)
VOL = BEF.copy()
YS = np.arange(NY)[:, None, None] + Y0
XG, ZG = np.meshgrid(np.arange(NX) + X0, np.arange(NZ) + Z0)

S = load_pkl('site.pkl')
G = S['G'].astype(np.int32)          # top ground block y (before)
WS = S['WS']
T = load_pkl('terrain.pkl')
Hn = T['Hn'].astype(np.int32).copy()     # first air y (designed)
DOM = T['dom']
land_top1 = np.maximum(G + 1, np.where(WS > -999, WS + 1, -999))   # first air above ground / water (before)


def ix(x, z):
    return z - Z0, x - X0


# ---------------------------------------------------------------- noise / hash helpers (vectorised)
def h01(x, y, z, seed):
    x = np.asarray(x, np.int64); y = np.asarray(y, np.int64); z = np.asarray(z, np.int64)
    h = (x * 374761393 + y * 1103515245 + z * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 65535.0


ROCK = {k: pid('minecraft:' + k) for k in ('stone', 'andesite', 'tuff', 'calcite', 'diorite', 'cobblestone', 'gravel',
                                         'mossy_cobblestone', 'grass_block[snowy=false]', 'dirt', 'coarse_dirt',
                                         'snow_block', 'polished_andesite', 'stone_bricks', 'polished_diorite')}
ROCK['grass'] = ROCK['grass_block[snowy=false]']


def strata(x, y, z):
    """layered rock for faces and fills: stone with andesite bands, tuff beds, calcite (high) / diorite (low) streaks"""
    x = np.asarray(x); y = np.asarray(y); z = np.asarray(z)
    v = y + 0.12 * (x + 4374) - 0.07 * (z + 882) + 14 * vnoise(x, z, 90, 501) + 3 * vnoise(x, z, 19, 502)   # dipping, warped beds
    out = np.full(np.shape(y), ROCK['stone'], np.uint16)
    out[np.mod(v, 13) < 2.2] = ROCK['andesite']
    out[(np.mod(v, 41) >= 17) & (np.mod(v, 41) < 21.5)] = ROCK['tuff']
    streak = (np.mod(v, 29) >= 8) & (np.mod(v, 29) < 9.1) & (vnoise(x + y, z, 23, 503) > 0.45)
    out[streak & (y > 170)] = ROCK['calcite']
    out[streak & (y <= 170)] = ROCK['diorite']
    out[(y > 232) & (np.mod(v, 11) < 1.3) & (vnoise(x, z + y, 15, 504) > 0.4)] = ROCK['calcite']
    r = h01(x, y, z, 7)
    out[r < 0.035] = ROCK['cobblestone']
    out[(r >= 0.035) & (r < 0.08)] = ROCK['andesite']
    return out


# ---------------------------------------------------------------- the pilgrims' stair (centre line, floors)
WAY = [(-4213, -857), (-4314, -857), (-4314, -882), (-4319, -882), (-4319, -857), (-4324, -857), (-4324, -882),
       (-4329, -882), (-4329, -857), (-4334, -857), (-4334, -882), (-4347, -882)]
START_FLOOR, TOP_FLOOR = 112, 263        # trail floor at x -4212 / summit paving top block


def raster_way(way):
    cells, dirs, corner = [], [], []
    for k, (a, b) in enumerate(zip(way, way[1:])):
        dx, dz = np.sign(b[0] - a[0]), np.sign(b[1] - a[1])
        n = abs(b[0] - a[0]) + abs(b[1] - a[1])
        for i in range(0 if k == 0 else 1, n + 1):
            cells.append((a[0] + dx * i, a[1] + dz * i)); dirs.append((int(dx), int(dz)))
            corner.append(i == n and k < len(way) - 2)
    return cells, dirs, corner


PC, PD, PCORNER = raster_way(WAY)
NPC = len(PC)
flat = np.zeros(NPC, bool)
for i in range(NPC):
    if PCORNER[i]:
        flat[max(i - 1, 0):i + 2] = True
# short connectors between two corners are flat all along
cidx = [i for i in range(NPC) if PCORNER[i]]
for a, b in zip(cidx, cidx[1:]):
    if b - a <= 6:
        flat[a:b + 1] = True
flat[-4:] = True                         # the last cells on the plateau rim
# free runs between flats, with their stair budgets (sum = TOP_FLOOR - START_FLOOR)
runs, i = [], 0
while i < NPC:
    if flat[i]:
        i += 1; continue
    j = i
    while j < NPC and not flat[j]:
        j += 1
    runs.append((i, j)); i = j
TOTAL = TOP_FLOOR - START_FLOOR
budget = [None] * len(runs)
for k, (a, b) in enumerate(runs[1:-1], 1):
    budget[k] = 18                       # switchback legs: 9 + landing + 9
budget[-1] = 3                           # final flight into the gate
budget[0] = TOTAL - sum(x for x in budget[1:])


def layout(n, r, land=None):
    """n cells, r stairs: flights <= 12 split by landings of >= 2 cells, as even as possible; first cell a stair"""
    if r >= n:
        raise SystemExit(f'stair run too short: {n} cells for {r} steps')
    k = max(1, math.ceil(r / 12))
    if n - r >= 2 * (k - 1):
        k = max(k, min(r, (n - r) // 4 + 1)) if land is None else k
    gaps = k - 1
    out = []
    if gaps == 0:
        out = [True] * r + [False] * (n - r)
        return out
    fl = [r // k + (1 if q < r % k else 0) for q in range(k)]
    lg = [(n - r) // gaps + (1 if q < (n - r) % gaps else 0) for q in range(gaps)]
    for q in range(k):
        out += [True] * fl[q]
        if q < gaps:
            out += [False] * lg[q]
    return out


is_stair = np.zeros(NPC, bool)
for (a, b), r in zip(runs, budget):
    is_stair[a:b] = layout(b - a, r)
floor = np.zeros(NPC, np.int32)
f = START_FLOOR
for i in range(NPC):
    if is_stair[i]:
        f += 1
    floor[i] = f
assert floor[-1] == TOP_FLOOR, floor[-1]
FACING = {(-1, 0): 'west', (1, 0): 'east', (0, -1): 'north', (0, 1): 'south'}

# footprint cells (3 wide; corners 3 x 3), each with floor and kind
PATH = {}            # (x, z) -> (floor, kind, facing, order)
for i, ((x, z), (dx, dz)) in enumerate(zip(PC, PD)):
    if PCORNER[i] or (flat[i] and i > 0 and PCORNER[i - 1]) or (flat[i] and i + 1 < NPC and PCORNER[i + 1]):
        offs = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    else:
        offs = [(s, 0) for s in (-1, 0, 1)] if dx == 0 else [(0, s) for s in (-1, 0, 1)]
    kind = 'stair' if is_stair[i] else 'land'
    for a, b in offs:
        c = (x + a, z + b)
        old = PATH.get(c)
        if old is None or old[0] < floor[i] and old[1] != 'stair':
            PATH[c] = (int(floor[i]), kind, FACING[(dx, dz)], i)

# lodge terrace: the landing of leg A nearest x -4302 (lodge opens south onto it)
landA = [i for i in range(runs[0][0], runs[0][1]) if not is_stair[i]]
groups, cur = [], []
for i in landA:
    if cur and i != cur[-1] + 1:
        groups.append(cur); cur = []
    cur.append(i)
groups.append(cur)
gl = min(groups, key=lambda g_: abs(PC[g_[len(g_) // 2]][0] - (-4302)))
LODGE_FLOOR = int(floor[gl[0]])
LODGE_X = PC[gl[len(gl) // 2]][0]
print('stair cells', NPC, 'steps', int(is_stair.sum()), 'runs', [(b - a, r) for (a, b), r in zip(runs, budget)],
      'lodge landing x', LODGE_X, 'floor', LODGE_FLOOR)

# ---------------------------------------------------------------- terrain with the bench cut in
PXS = np.array([c[0] for c in PATH]); PZS = np.array([c[1] for c in PATH]); PF = np.array([v[0] for v in PATH.values()])
# embankment: the path holds the slope up 1.2 : 1 around it (max over all path cells within 26)
emb = np.full(Hn.shape, -999.0)
for x, z, fl_ in zip(PXS, PZS, PF):
    j, i = ix(x, z)
    j1, j2, i1, i2 = max(j - 26, 0), min(j + 27, NZ), max(i - 26, 0), min(i + 27, NX)
    d = np.hypot(XG[j1:j2, i1:i2] - x, ZG[j1:j2, i1:i2] - z)
    e = fl_ + 1 - 1.2 * np.maximum(d - 1, 0) * (0.85 + 0.3 * vnoise(XG[j1:j2, i1:i2], ZG[j1:j2, i1:i2], 7, 601))
    np.maximum(emb[j1:j2, i1:i2], e, out=emb[j1:j2, i1:i2])
emb[XG > -4214] = -999                    # the trail end (x >= -4213) keeps its ground
Hn = np.maximum(Hn, np.round(emb).astype(np.int32))
# lodge terrace (x -4306..-4298 + 2, z -872..-859) at the landing floor
LODGE_BOX = (LODGE_X - 5, -873, LODGE_X + 5, -859)
for x in range(LODGE_BOX[0], LODGE_BOX[2] + 1):
    for z in range(LODGE_BOX[1], LODGE_BOX[3] + 1):
        Hn[ix(x, z)] = LODGE_FLOOR + 1
# kerbs: columns next to the path (8-neighbour), not path themselves, at the adjacent floor
KERB = {}
for (x, z), (fl_, kind, fc, o) in PATH.items():
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            c = (x + a, z + b)
            if c in PATH or c[0] > -4213:
                continue
            KERB[c] = max(KERB.get(c, -999), fl_)
for (x, z), fl_ in KERB.items():
    if not (LODGE_BOX[0] <= x <= LODGE_BOX[2] and LODGE_BOX[1] <= z <= LODGE_BOX[3]):
        Hn[ix(x, z)] = fl_ + 1
for (x, z), v in PATH.items():
    Hn[ix(x, z)] = v[0] + 1

# the last columns before the east limit keep their ground (trees there would lose their trunk), except the stair
_keep = (XG >= -4216)
for c in list(PATH) + list(KERB):
    _keep[ix(*c)] = False
Hn = np.where(_keep, land_top1, Hn)
# ---------------------------------------------------------------- column classes, surface materials
gz_, gx_ = np.gradient(Hn.astype(float))
slope = np.hypot(gx_, gz_)
slope = np.maximum(slope, np.maximum.reduce([np.abs(np.roll(Hn, s, a) - Hn) for a in (0, 1) for s in (1, -1)]) * 0.7)
changed = DOM & (Hn != land_top1)
for (x, z) in list(PATH) + list(KERB):
    changed[ix(x, z)] = True
water_col = WS > -999
GRASS, SCREE, ROCKC = 0, 1, 2
cls = np.full(Hn.shape, ROCKC, np.uint8)
low = (Hn < 128 + 10 * (vnoise(XG, ZG, 40, 611) - 0.5)) & (slope < 0.95)
cls[low] = GRASS
cls[(~low) & (slope < 1.6) & (Hn < 175)] = SCREE
snowy = (Hn >= 238 + 8 * vnoise(XG, ZG, 20, 613)) & (slope < 1.7)

# neighbour minimum (the lowest first-air of the 4 neighbours): the face below Hn down to it is exposed
nmin = np.minimum.reduce([np.roll(Hn, s, a) for a in (0, 1) for s in (1, -1)])
_nz = VOL != AIR_I
old_top = np.where(_nz.any(0), NY - 1 - np.argmax(_nz[::-1], axis=0) + Y0, Y0)
del _nz

print('changed columns', int(changed.sum()))
jj, ii = np.nonzero(changed)
for j, i in zip(jj, ii):
    x, z = int(XG[j, i]), int(ZG[j, i])
    h = int(Hn[j, i]); g = int(G[j, i]); c = cls[j, i]
    col = VOL[:, j, i]
    top = max(int(old_top[j, i]), h)
    # 1. above the surface: air (trees, old builds, the mesa) -- except small fills keep their trees
    big = (h - (g + 1) > 3) or (h < g + 1) or water_col[j, i]
    if big:
        col[h - Y0:top - Y0 + 1] = AIR_I
    else:
        seg = col[h - Y0:top - Y0 + 1]
        kill = np.isin(CAT[seg], [CAT_PLANT, CAT_BUILT, CAT_VINE]) | (seg == AIR_I)
        seg[kill] = AIR_I
    # 2. the column below: surface, subsurface, exposed face, fill above the old ground
    lo = min(int(nmin[j, i]) - 1, h - 4, g)
    lo = max(lo, Y0 + 1)
    ys = np.arange(lo, h)
    if len(ys) == 0:
        continue
    mat = strata(np.full(len(ys), x), ys, np.full(len(ys), z))
    depth = h - 1 - ys                       # 0 = surface block
    old = col[lo - Y0:h - Y0]
    oldcat = CAT[old]
    keep_old = (ys <= g) & (ys < nmin[j, i] - 1) & (depth >= 4) & (oldcat != CAT_BUILT) \
        & ~np.isin(oldcat, [CAT_WATER, CAT_LAVA, CAT_AIR])
    if c == GRASS:
        r = h01(x, h, z, 21)
        surf = ROCK['grass'] if r > 0.1 else (ROCK['coarse_dirt'] if r > 0.03 else ROCK['gravel'])
        sub = np.where(depth <= 3, ROCK['dirt'], mat)
        sub[depth == 0] = surf
        mat = sub
    elif c == SCREE:
        r = h01(np.full(len(ys), x), ys, np.full(len(ys), z), 23)
        sc = np.where(r < 0.32, ROCK['gravel'], np.where(r < 0.52, ROCK['cobblestone'],
                      np.where(r < 0.72, ROCK['andesite'], np.where(r < 0.82, ROCK['tuff'], ROCK['stone']))))
        mat = np.where(depth <= 1, sc, mat)
    else:
        r = h01(np.full(len(ys), x), ys, np.full(len(ys), z), 25)
        top_mix = np.where(r < 0.12, ROCK['gravel'], np.where(r < 0.22, ROCK['cobblestone'], mat))
        mat = np.where(depth == 0, top_mix, mat)
        if snowy[j, i] and slope[j, i] < 0.7 and h >= 248:
            mat = np.where(depth == 0, ROCK['snow_block'], mat)
    old[:] = np.where(keep_old, old, mat)
    if c == ROCKC and snowy[j, i] and h <= YMAX:
        layers = 1 + int(h01(x, 0, z, 27) * 3)
        if h01(x, 1, z, 29) < 0.75:
            col[h - Y0] = pid(f'minecraft:snow[layers={layers}]')

# ---------------------------------------------------------------- old builds: every old block left below the new surface -> rock
RC = json.load(open('world/build/receipts/sacred_mountain.json', encoding='utf-8'))
OLD_BOXES = [(b['from'], b['to']) for b in RC['boxes_placed']]
removed_old = 0
for (xa, ya, za), (xb, yb, zb) in OLD_BOXES:
    sl = (slice(max(ya - Y0, 0), yb - Y0 + 1), slice(za - Z0, zb - Z0 + 1), slice(xa - X0, xb - X0 + 1))
    sub = VOL[sl]
    bs = BEF[sl]
    m = (CAT[sub] == CAT_BUILT) & (CAT[bs] == CAT_BUILT) & (sub == bs)
    ys_, zs_, xs_ = np.nonzero(m)
    if len(ys_):
        yy, zz, xx = ys_ + max(ya, Y0), zs_ + za, xs_ + xa
        sub[m] = strata(xx, yy, zz)
        removed_old += len(ys_)
print('old build cells turned to rock below the surface', removed_old)

# ---------------------------------------------------------------- structures (stair, kerbs, parapets, lodge, temple)
B = {}               # (x, y, z) -> state, overrides the terrain volume


def put(x, y, z, s):
    B[(int(x), int(y), int(z))] = s


def fill(a, b, s):
    for x in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
        for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
            for z in range(min(a[2], b[2]), max(a[2], b[2]) + 1):
                put(x, y, z, s)


def white(x, y, z):
    r = h01(x, y, z, 41)
    return 'minecraft:quartz_bricks' if r < 0.55 else ('minecraft:calcite' if r < 0.85 else 'minecraft:smooth_quartz')


# stair surface
for (x, z), (fl_, kind, fc, o) in PATH.items():
    hi = fl_ >= 255
    if kind == 'stair':
        put(x, fl_, z, f"minecraft:{'quartz' if hi else 'stone_brick'}_stairs[facing={fc},half=bottom,shape=straight,waterlogged=false]")
    else:
        put(x, fl_, z, 'minecraft:polished_diorite' if hi else ('minecraft:polished_andesite' if h01(x, fl_, z, 43) < 0.8 else 'minecraft:stone_bricks'))
    put(x, fl_ - 1, z, 'minecraft:stone_bricks')
# kerbs + parapets (wall block where the outside drops by 2 or more), lantern posts on landings
lantern_n = 0
for (x, z), fl_ in KERB.items():
    if LODGE_BOX[0] <= x <= LODGE_BOX[2] and LODGE_BOX[1] <= z <= LODGE_BOX[3]:
        continue
    hi = fl_ >= 255
    put(x, fl_, z, 'minecraft:quartz_bricks' if hi else 'minecraft:stone_bricks')
    drop = False
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c = (x + a, z + b)
        if c in PATH or c in KERB:
            continue
        j, i = ix(*c)
        if Hn[j, i] <= fl_:
            drop = True
    if drop:
        put(x, fl_ + 1, z, 'minecraft:diorite_wall' if hi else 'minecraft:stone_brick_wall')
# lanterns: on the parapet beside the middle of every landing run and on every turn platform
for i in range(1, NPC - 1):
    if flat[i] and not flat[i - 1] or (not is_stair[i] and is_stair[i - 1] and not flat[i]):
        x, z = PC[i]
        for c in ((x + 2, z), (x - 2, z), (x, z + 2), (x, z - 2)):
            if c in KERB:
                k = (c[0], KERB[c] + 1, c[1])
                if k in B and 'wall' in B[k] and h01(c[0], 0, c[1], 45) < 0.5:
                    put(c[0], KERB[c] + 2, c[1], 'minecraft:lantern[hanging=false,waterlogged=false]')
                    lantern_n += 1
                    break
# headroom over the path and kerbs: 4 cells of air (the terrain pass already left air above Hn)
for (x, z), (fl_, kind, fc, o) in PATH.items():
    for y in range(fl_ + 1, fl_ + 5):
        if (x, y, z) not in B:
            put(x, y, z, AIR)


def stamp(path, at, rotate=0, skip_air=True):
    bp = FP.load_structure(path)
    turns = (rotate // 90) % 4
    cells = {}
    for (x, y, z), st in bp.blocks.items():
        w, l = bp.size[0], bp.size[2]
        for _ in range(turns):
            x, z, w, l = l - 1 - z, x, l, w
        cells[(at[0] + x, at[1] + y, at[2] + z)] = FP.rotate_state(st, turns)
    sz = bp.size if turns % 2 == 0 else (bp.size[2], bp.size[1], bp.size[0])
    return cells, sz


STRUCTS = []
# lodge: unchanged handover model, its open side (south) on the landing; foundations replace the terrace top
lodge, lsz = stamp(LODGE, (LODGE_X - 4, LODGE_FLOOR, -870))
for (x, z) in [(x, z) for x in range(LODGE_BOX[0], LODGE_BOX[2] + 1) for z in range(LODGE_BOX[1], LODGE_BOX[3] + 1)]:
    put(x, LODGE_FLOOR, z, 'minecraft:grass_block[snowy=false]' if h01(x, 0, z, 47) < 0.7 else 'minecraft:coarse_dirt')
    for y in range(LODGE_FLOOR + 1, LODGE_FLOOR + 12):
        put(x, y, z, AIR)
for (x, z) in [(x, -859) for x in range(LODGE_X - 2, LODGE_X + 3)]:
    put(x, LODGE_FLOOR, z, 'minecraft:polished_andesite')
for k, v in lodge.items():
    put(*k, v)
STRUCTS.append({'name': 'pilgrim_lodge (handover, unchanged)', 'origin': [LODGE_X - 4, LODGE_FLOOR, -870], 'size': list(lsz),
                'cells': {k: v for k, v in lodge.items()}})

# ---------------------------------------------------------------- the summit temple complex
TY = TOP_FLOOR            # paving top block y 263, feet 264
PX1, PX2, PZ1, PZ2 = -4400, -4348, -901, -863      # inside the plateau rim (x -4401..-4347, z -902..-862)
temple_cells = {}


def tput(x, y, z, s):
    put(x, y, z, s)
    temple_cells[(int(x), int(y), int(z))] = s


def tfill(a, b, s):
    for x in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
        for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
            for z in range(min(a[2], b[2]), max(a[2], b[2]) + 1):
                tput(x, y, z, s(x, y, z) if callable(s) else s)


GOLD = 'minecraft:gold_block'
# paving over the whole plateau (rim included), clear the air above for the buildings
for x in range(PX1 - 1, PX2 + 2):
    for z in range(PZ1 - 1, PZ2 + 2):
        if TD.plateau_sdf(np.array(x, float), np.array(z, float)) > 0:
            continue
        axis = abs(z + 882) <= 2 and x > -4382
        r = h01(x, 0, z, 51)
        s = ('minecraft:polished_diorite' if abs(z + 882) == 2 else 'minecraft:smooth_quartz') if axis else \
            ('minecraft:calcite' if (x + z) % 2 == 0 else ('minecraft:polished_diorite' if r < 0.5 else 'minecraft:quartz_bricks'))
        tput(x, TY, z, s)
        tput(x, TY - 1, z, 'minecraft:stone_bricks')
# perimeter wall (calcite, quartz cap, merlons), gaps for the gate
for x in range(PX1, PX2 + 1):
    for z in range(PZ1, PZ2 + 1):
        if not (x in (PX1, PX2) or z in (PZ1, PZ2)):
            continue
        if x == PX2 and abs(z + 882) <= 2:
            continue
        tfill((x, TY + 1, z), (x, TY + 3, z), white)
        tput(x, TY + 4, z, 'minecraft:quartz_bricks')
        if (x + z) % 2 == 0:
            tput(x, TY + 5, z, 'minecraft:quartz_slab[type=bottom,waterlogged=false]')


def cyl(cx, cz, r, y1, y2, s, hollow=False):
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for z in range(int(cz - r - 1), int(cz + r + 2)):
            d = math.hypot(x - cx, z - cz)
            if d <= r + 0.01 and (not hollow or d > r - 1.01):
                for y in range(y1, y2 + 1):
                    tput(x, y, z, s(x, y, z) if callable(s) else s)


def cone(cx, cz, r, y1, s, step=1.0):
    y, rr = y1, r
    while rr > 0.5:
        cyl(cx, cz, rr, y, y, s)
        y += 1; rr -= step
    return y


# corner towers: round, from the rock below the rim to y 281, white cone roof, gold finial
for (cx, cz) in ((-4397, -897), (-4397, -867), (-4351, -897), (-4351, -867)):
    cyl(cx, cz, 3.6, TY - 8, TY + 18, white)
    cyl(cx, cz, 2.6, TY + 1, TY + 17, AIR)
    for y in (TY + 6, TY + 12):
        for (a, b) in ((3, 0), (-3, 0), (0, 3), (0, -3)):
            tput(cx + a, y, cz + b, 'minecraft:light_blue_stained_glass')
    cyl(cx, cz, 3.9, TY + 18, TY + 18, GOLD)
    ytop = cone(cx, cz, 3.6, TY + 19, 'minecraft:smooth_quartz', step=0.75)
    tput(math.floor(cx), ytop, math.floor(cz), GOLD)
    tput(math.floor(cx), ytop + 1, math.floor(cz), GOLD)
    tput(math.floor(cx), ytop + 2, math.floor(cz), 'minecraft:end_rod[facing=up]')
    tput(math.floor(cx), TY + 1, math.floor(cz), 'minecraft:lantern[hanging=false,waterlogged=false]')
# east gate: two pylons with a gold band and cap, lintel with gold, hanging lanterns
for z1, z2 in ((-888, -885), (-879, -876)):
    tfill((-4352, TY + 1, z1), (-4347, TY + 14, z2), white)
    tfill((-4352, TY + 13, z1), (-4347, TY + 13, z2), lambda x, y, z: GOLD)
    tfill((-4352, TY + 15, z1), (-4347, TY + 15, z2), lambda x, y, z: 'minecraft:quartz_bricks')
    tfill((-4351, TY + 16, z1 + 1), (-4348, TY + 16, z2 - 1), lambda x, y, z: GOLD)
tfill((-4352, TY + 9, -884), (-4347, TY + 12, -880), white)
tfill((-4347, TY + 10, -883), (-4347, TY + 11, -881), lambda x, y, z: GOLD)
tfill((-4352, TY + 9, -884), (-4352, TY + 9, -880), lambda x, y, z: 'minecraft:quartz_stairs[facing=east,half=top,shape=straight,waterlogged=false]')
for z in (-883, -881):
    tput(-4349, TY + 8, z, 'minecraft:chain[axis=y,waterlogged=false]')
    tput(-4349, TY + 7, z, 'minecraft:lantern[hanging=true,waterlogged=false]')
# forecourt obelisks (as the city plaza's), gold tips
for oz in (-892, -872):
    tfill((-4357, TY + 1, oz), (-4356, TY + 1, oz + 1), lambda x, y, z: 'minecraft:polished_diorite')
    tfill((-4357, TY + 2, oz), (-4356, TY + 9, oz + 1), lambda x, y, z: 'minecraft:calcite')
    tfill((-4357, TY + 10, oz), (-4356, TY + 10, oz + 1), lambda x, y, z: GOLD)
    tput(-4357, TY + 11, oz, 'minecraft:end_rod[facing=up]')
# main temple: podium, portico with gold capitals, hall, drum, dome, gold lantern + spire
TX1, TX2, TZ1, TZ2 = -4380, -4361, -892, -872
tfill((TX1, TY + 1, TZ1), (TX2, TY + 2, TZ2), lambda x, y, z: 'minecraft:polished_diorite')
for z in range(-886, -877):                            # east steps onto the podium (top TY + 2)
    tput(TX2 + 1, TY + 1, z, 'minecraft:polished_diorite')
    tput(TX2 + 1, TY + 2, z, 'minecraft:quartz_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]')
    tput(TX2 + 2, TY + 1, z, 'minecraft:quartz_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]')
HX1, HX2 = TX1 + 1, TX2 - 4                            # hall walls x -4379..-4365 (portico x -4364..-4361)
tfill((HX1, TY + 3, TZ1 + 1), (HX2, TY + 12, TZ2 - 1), white)
tfill((HX1 + 1, TY + 3, TZ1 + 2), (HX2 - 1, TY + 12, TZ2 - 2), lambda x, y, z: AIR)
tfill((HX1, TY + 13, TZ1 + 1), (HX2, TY + 13, TZ2 - 1), lambda x, y, z: GOLD if (x in (HX1, HX2) or z in (TZ1 + 1, TZ2 - 1)) else 'minecraft:smooth_quartz')
for x in range(HX1, HX2 + 1):                          # roof balustrade
    for z in (TZ1 + 1, TZ2 - 1):
        tput(x, TY + 14, z, 'minecraft:diorite_wall' if (x % 2) else 'minecraft:quartz_bricks')
for z in range(TZ1 + 1, TZ2):
    for x in (HX1, HX2):
        tput(x, TY + 14, z, 'minecraft:diorite_wall' if (z % 2) else 'minecraft:quartz_bricks')
for x in range(HX1 + 2, HX2 - 1, 3):                    # tall blue lancets on the long walls
    for z in (TZ1 + 1, TZ2 - 1):
        tfill((x, TY + 5, z), (x, TY + 10, z), lambda a, b, c: 'minecraft:light_blue_stained_glass')
for z in range(TZ1 + 4, TZ2 - 3, 3):
    tfill((HX1, TY + 5, z), (HX1, TY + 10, z), lambda a, b, c: 'minecraft:light_blue_stained_glass')
# portico: 6 columns with gold capitals, entablature, pediment
for z in (-890, -887, -884, -880, -877, -874):
    tfill((TX2 - 1, TY + 3, z), (TX2 - 1, TY + 11, z), lambda a, b, c: 'minecraft:quartz_pillar[axis=y]')
    tput(TX2 - 1, TY + 12, z, GOLD)
tfill((TX2 - 3, TY + 13, TZ1 + 1), (TX2, TY + 13, TZ2 - 1), lambda a, b, c: 'minecraft:smooth_quartz')
tfill((TX2, TY + 13, TZ1 + 1), (TX2, TY + 13, TZ2 - 1), lambda a, b, c: GOLD)
for k in range(9):                                     # stepped pediment over the portico
    tfill((TX2 - 3, TY + 14 + k, TZ1 + 2 + k), (TX2, TY + 14 + k, TZ2 - 2 - k),
          lambda a, b, c: 'minecraft:smooth_quartz' if a < TX2 else 'minecraft:quartz_bricks')
    if TZ2 - 2 - k <= TZ1 + 2 + k:
        break
tput(TX2, TY + 18, -882, GOLD); tput(TX2, TY + 17, -882, GOLD)
# door: 3 wide x 5 high opening in the east hall wall, blue carpet aisle, altar
tfill((HX2, TY + 3, -883), (HX2, TY + 7, -881), lambda a, b, c: AIR)
tfill((HX2 - 1, TY + 3, -883), (HX1 + 2, TY + 3, -881), lambda a, b, c: AIR)
for x in range(HX1 + 2, HX2):
    tput(x, TY + 3, -882, 'minecraft:blue_carpet')
tfill((HX1 + 3, TY + 3, -887), (HX1 + 3, TY + 4, -886), lambda a, b, c: 'minecraft:chiseled_quartz_block')
tfill((HX1 + 3, TY + 3, -878), (HX1 + 3, TY + 4, -877), lambda a, b, c: 'minecraft:chiseled_quartz_block')
tput(HX1 + 3, TY + 5, -887, GOLD); tput(HX1 + 3, TY + 5, -877, GOLD)
# back door (west) to the sealed court: 3 wide opening, steps down from the podium on the west
tfill((HX1, TY + 3, -883), (HX1, TY + 6, -881), lambda a, b, c: AIR)
for z in range(-883, -880):
    tput(TX1 - 1, TY + 1, z, 'minecraft:quartz_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]')
tfill((HX1 + 1, TY + 3, -884), (HX1 + 1, TY + 4, -884), lambda a, b, c: 'minecraft:chiseled_quartz_block')
# drum, dome, lantern, spire over the hall centre
DCX, DCZ = (HX1 + HX2) / 2, -882
cyl(DCX, DCZ, 6.5, TY + 14, TY + 21, white, hollow=True)
for k in range(8):
    a = k * math.pi / 4
    x, z = DCX + 6.3 * math.cos(a), DCZ + 6.3 * math.sin(a)
    tfill((round(x), TY + 16, round(z)), (round(x), TY + 19, round(z)), lambda p, q, r: 'minecraft:light_blue_stained_glass')
cyl(DCX, DCZ, 7.0, TY + 22, TY + 22, GOLD)
for dy in range(0, 8):
    rr = math.sqrt(max(6.8 ** 2 - (dy * 0.95) ** 2, 0))
    if rr < 0.6:
        break
    cyl(DCX, DCZ, rr, TY + 23 + dy, TY + 23 + dy, 'minecraft:smooth_quartz', hollow=True)
cyl(DCX, DCZ, 2.2, TY + 30, TY + 30, GOLD)
cyl(DCX, DCZ, 1.6, TY + 31, TY + 33, 'minecraft:light_blue_stained_glass')
cyl(DCX, DCZ, 2.0, TY + 34, TY + 34, GOLD)
sx_, sz_ = math.floor(DCX), DCZ
for y in range(TY + 35, TY + 41):
    tput(sx_, y, sz_, GOLD)
tput(sx_, TY + 41, sz_, 'minecraft:end_rod[facing=up]')
tput(sx_, TY + 42, sz_, 'minecraft:end_rod[facing=up]')
# small pinnacles with gold tips on the hall corners
for (x, z) in ((HX1, TZ1 + 1), (HX1, TZ2 - 1), (HX2, TZ1 + 1), (HX2, TZ2 - 1)):
    tfill((x, TY + 14, z), (x, TY + 17, z), lambda a, b, c: 'minecraft:quartz_pillar[axis=y]')
    tput(x, TY + 18, z, GOLD)
# sealed court: inner wall on x -4382 with a sealed gate, the Inner Sanctum and the ceremonial court building
for z in range(PZ1, PZ2 + 1):
    if abs(z + 882) <= 1:            # the seal: iron grilles either side of a 1-wide passage under a gold lintel
        if z != -882:
            tfill((-4382, TY + 1, z), (-4382, TY + 4, z), lambda a, b, c: 'minecraft:iron_bars')
        else:
            tfill((-4382, TY + 1, z), (-4382, TY + 4, z), lambda a, b, c: AIR)
        continue
    tfill((-4382, TY + 1, z), (-4382, TY + 5, z), white)
    tput(-4382, TY + 6, z, 'minecraft:quartz_slab[type=bottom,waterlogged=false]')
tfill((-4382, TY + 5, -883), (-4382, TY + 7, -881), lambda a, b, c: GOLD if b == TY + 6 else 'minecraft:quartz_bricks')
sanct, ssz = stamp(SANCTUM, (-4399, TY, -888), rotate=90)            # 16 x 12, door east (as the old summit)
court, csz = stamp(COURT, (-4391, TY, -900))                        # 9 x 10, open side south onto the court
for k, v in list(sanct.items()) + list(court.items()):
    tput(*k, v)
for z in range(-874, -864):                                         # a small white garden in the court's south part
    for x in range(-4398, -4385):
        if (x + z) % 3 == 0 and (x, TY + 1, z) not in B:
            tput(x, TY + 1, z, 'minecraft:potted_lily_of_the_valley')
for (x, z) in ((-4370, -896), (-4370, -868), (-4392, -868), (-4360, -898), (-4360, -866)):   # lantern posts on the paving
    tfill((x, TY + 1, z), (x, TY + 3, z), lambda a, b, c: 'minecraft:diorite_wall')
    tput(x, TY + 4, z, 'minecraft:lantern[hanging=false,waterlogged=false]')
STRUCTS.append({'name': 'inner_sanctum (handover model, rotated 90, door east)', 'origin': [-4399, TY, -888], 'size': list(ssz),
                'cells': dict(sanct)})
STRUCTS.append({'name': 'sealed_ceremonial_court (handover, unchanged)', 'origin': [-4391, TY, -900], 'size': list(csz),
                'cells': dict(court)})
STRUCTS.append({'name': 'summit temple complex (all parts)', 'origin': [PX1 - 1, TY - 8, PZ1 - 1],
                'size': [PX2 - PX1 + 3, 51, PZ2 - PZ1 + 3], 'cells': dict(temple_cells)})
# clear air in the temple's open spaces between buildings above the paving (terrain is already air above Hn)

# ---------------------------------------------------------------- write structures into the volume
for (x, y, z), s in B.items():
    if Y0 <= y <= YMAX and 0 <= x - X0 < NX and 0 <= z - Z0 < NZ:
        VOL[y - Y0, z - Z0, x - X0] = pid(s)
CAT = np.array([category(s) for s in PAL], np.uint8)

# ---------------------------------------------------------------- fluids: no water / lava may touch new air
fl_ = np.isin(CAT[VOL], [CAT_WATER, CAT_LAVA])
newair = (VOL == AIR_I) & (BEF != AIR_I)
nb = np.zeros_like(newair)
for ax in (0, 1, 2):
    for s in (1, -1):
        nb |= np.roll(newair, s, ax)
fix = fl_ & nb & DOM[None]
print('fluid cells beside new air -> stone', int(fix.sum()))
VOL[fix] = ROCK['stone']
# fluids in changed columns within 8 of the new surface
for j, i in zip(*np.nonzero(changed)):
    col = VOL[:, j, i]
    seg = col[max(Hn[j, i] - 9 - Y0, 0):Hn[j, i] - Y0]
    m = np.isin(CAT[seg], [CAT_WATER, CAT_LAVA])
    if m.any() and not water_col[j, i]:
        seg[m] = ROCK['stone']

# ---------------------------------------------------------------- leaf decay + floating natural bits near the change
zone = np.zeros((NZ, NX), bool)
zone |= changed
for _ in range(10):
    z2 = zone.copy(); z2[1:] |= zone[:-1]; z2[:-1] |= zone[1:]; z2[:, 1:] |= zone[:, :-1]; z2[:, :-1] |= zone[:, 1:]; zone = z2
YA, YB = 55 - Y0, 240 - Y0
SUBV = VOL[YA:YB]
CS = CAT[SUBV]
logs = CS == CAT_LOG
# a log is anchored when it stands on ground / a build, or touches an anchored log (6-neighbour)
anch = logs & np.roll(np.isin(CS, [CAT_GROUND, CAT_BUILT]), 1, 0)
for _ in range(40):
    a2 = anch | (logs & (np.roll(anch, 1, 0) | np.roll(anch, -1, 0) | np.roll(anch, 1, 1) | np.roll(anch, -1, 1) | np.roll(anch, 1, 2) | np.roll(anch, -1, 2)))
    if (a2 == anch).all():
        break
    anch = a2
leaves = CS == CAT_LEAF
dist = np.where(anch, 0, 99).astype(np.int16)
for k in range(1, 7):
    nbm = np.zeros_like(leaves)
    m = dist == k - 1
    for ax in (0, 1, 2):
        for s in (1, -1):
            nbm |= np.roll(m, s, ax)
    dist[leaves & nbm & (dist == 99)] = k
drop = ((leaves & (dist == 99)) | (logs & ~anch)) & zone[None]
# persistent leaves (placed by builds) stay
pers = np.array(['persistent=true' in s for s in PAL])
drop &= ~pers[SUBV]
print('decayed leaves / loose logs removed near the change', int(drop.sum()))
SUBV[drop] = AIR_I
del CS, logs, anch, leaves, dist

# ---------------------------------------------------------------- final pass: floating leaves / logs inside the domain
from floatfast import floating
_ya = 60 - Y0
_fl = floating(VOL[_ya:], PAL)
_cat = CAT[VOL[_ya:]]
_rm = _fl & np.isin(_cat, [CAT_LEAF, CAT_LOG, CAT_VINE]) & DOM[None]
print('floating leaves / logs removed inside the domain', int(_rm.sum()), '; other floating cells', int((_fl & ~_rm & DOM[None]).sum()))
VOL[_ya:][_rm] = AIR_I
del _fl, _cat, _rm

# ---------------------------------------------------------------- edits
diff = VOL != BEF
ys_, zs_, xs_ = np.nonzero(diff)
EDITS = {}
for y, z, x in zip(ys_, zs_, xs_):
    EDITS[(int(x + X0), int(y + Y0), int(z + Z0))] = PAL[VOL[y, z, x]]
print('edits', len(EDITS), 'air', sum(1 for v in EDITS.values() if v == AIR))
# nothing east of the east limit, nothing outside the capture
assert max(k[0] for k in EDITS) <= TD.EAST_LIMIT, max(k[0] for k in EDITS)

walk_targets = {
    'stair_start': [PC[0][0], START_FLOOR + 1, PC[0][1]],
    'lodge_landing': [LODGE_X, LODGE_FLOOR + 1, -857],
    'lodge_inside': [LODGE_X, LODGE_FLOOR + 2, -866],
    'switchback_1_top': [-4314, int(floor[PC.index((-4314, -882))]) + 1, -882],
    'switchback_5_top': [-4334, int(floor[PC.index((-4334, -882))]) + 1, -882],
    'east_gate': [-4350, TY + 1, -882],
    'forecourt': [-4356, TY + 1, -882],
    'temple_hall': [-4372, TY + 4, -882],
}
plan = dict(edits=EDITS, structs=STRUCTS, path=[[int(PC[i][0]), int(floor[i]), int(PC[i][1]), bool(is_stair[i])] for i in range(NPC)],
            path_cells={k: v for k, v in PATH.items()}, kerbs=KERB, walk_targets=walk_targets, Hn=Hn, changed=changed,
            lodge=dict(x=LODGE_X, floor=LODGE_FLOOR, box=LODGE_BOX), x0=X0, z0=Z0, lanterns=lantern_n,
            stair_steps=int(is_stair.sum()), stair_cells=NPC)
save_pkl(plan, 'plan.pkl')
np.save(HERE + 'vol_after.npy', VOL)
json.dump({'pal': PAL, 'y0': Y0, 'x0': X0, 'z0': Z0}, open(HERE + 'vol_after_pal.json', 'w'))
print('saved plan.pkl; stair steps', int(is_stair.sum()), 'cells', NPC, 'lanterns', lantern_n)
