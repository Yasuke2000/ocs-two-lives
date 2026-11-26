"""laura_v2 generator: the new capital on the sacred massif's flank (PLAN steps 2-6). Reads the live snapshot
(before_blocks.npz, before_site.pkl), places the palace program, gate stairs, pond, plaza, streets, warriors' hall,
training yard, houses and farm belt on graded pads, fells the trees it disturbs, and writes plan.pkl
({edits, structs, streets, ...}) + a plan render. Nothing is sent to the server here (apply.py does that).

    python world/build/programs/laura_v2/gen.py [render.png]
"""
import sys, math, json, random
import numpy as np
from lv import *  # noqa
from engine import *  # noqa
import engine as E
from kit import all_templates, rotate

S = Site('before_blocks.npz')
TP = all_templates()
X, Z = S.coords()
rng = random.Random(20261124)

PAL_O = (1287, 130, 1060)                # palace program origin (PLAN step 3)
PAL_BOX = (1287, 1060, 1383, 1169)       # footprint x1, z1, x2, z2
WALK = 140                               # palace rear terrace / deck top block (rel 10)
STAIR_FOOT = 134                         # top block of the program's lowest front step (z 1168)
LANDING_Y = 133


def inbox(x, z, b, m=0):
    return b[0] - m <= x <= b[2] + m and b[1] - m <= z <= b[3] + m


def M():
    return S.mask()


def rect(x1, z1, x2, z2):
    m = M()
    m[max(z1 - S.z0, 0):z2 - S.z0 + 1, max(x1 - S.x0, 0):x2 - S.x0 + 1] = True
    return m


# ------------------------------------------------------------------ eurazania_road (kept, locked)
ROADS = {r['id']: r for r in json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']}
RP = [(p[0], p[1]) for p in ROADS['eurazania_road']['points']]
ROADSURF = ('dirt_path', 'coarse_dirt', 'gravel', 'cobblestone', 'cobblestone_slab', 'mossy_cobblestone')


def seg_dist(px, pz, pts):
    best = np.full(np.shape(px), 1e9)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz or 1e-9
        t = np.clip(((px - ax) * dx + (pz - az) * dz) / L2, 0, 1)
        d = np.hypot(px - (ax + t * dx), pz - (az + t * dz))
        best = np.minimum(best, d)
    return best


road_d = seg_dist(X, Z, [p for p in RP if 1150 <= p[0] <= 1480 and 1040 <= p[1] <= 1470])
top_name = np.array([[S.pal[S.A[S.G[zi, xi] - S.y0, zi, xi]].split('[')[0].replace('minecraft:', '') for xi in range(S.NX)]
                     for zi in range(S.NZ)], dtype=object)
road_cells = (road_d <= 6) & np.isin(top_name, ROADSURF)
road_lock = (road_d <= 5.5) & ((road_d <= 3.5) | road_cells)
S.lock |= road_lock
S.reserved |= road_d <= 6.5
S.add_pad(np.where(road_lock, S.G, -999), 0, blend=True, R=4, kind='eurazania_road')

# ------------------------------------------------------------------ palace (step 3)
P = load_pkl('palace_cells.pkl')
pcells = {(PAL_O[0] + x, PAL_O[1] + y, PAL_O[2] + z): s for (x, y, z), s in P['blocks'].items()}
bot = {}
for (x, y, z), s in pcells.items():
    if not s.endswith('air'):
        bot[(x, z)] = min(bot.get((x, z), 999), y)
pal_build = M()
for (x, z), b in bot.items():
    pal_build[z - S.z0, x - S.x0] = True
S.reserved |= rect(PAL_BOX[0] - 3, PAL_BOX[1] - 3, PAL_BOX[2] + 3, PAL_BOX[3] + 6)
S.lock |= rect(*PAL_BOX)
# podium fit: under every podium column (lowest solid at y 131) masonry down to the live ground
pod = 0
for (x, z), b in bot.items():
    if b > PAL_O[1] + 1:
        continue                          # hanging upper parts (tower overhangs) stay as in the model
    g = S.g(x, z)
    for y in range(g + 1, b):
        if (x, y, z) not in pcells:
            S.edits[(x, y, z)] = masonry(x, y, z)
            pod += 1
# the program clears y 135..179 over its box; columns outside the building where the slope stood higher than the deck
# become the walkway round the palace at the deck level (top block y 140), not a trench
walk_fill = 0
for zi in range(PAL_BOX[1], PAL_BOX[3] + 1):
    for xi in range(PAL_BOX[0], PAL_BOX[2] + 1):
        if (xi, zi) in bot:
            continue
        g = S.g(xi, zi)
        if g >= WALK:
            for y in range(PAL_O[1] + 5, WALK):
                pcells[(xi, y, zi)] = 'minecraft:dirt'
            pcells[(xi, WALK, zi)] = 'minecraft:grass_block'
            walk_fill += 1
S.structs.append(dict(name='palace', template='laura_v2_palace (programs/laura_v2/palace.json)', origin=list(PAL_O),
                      size=list(P['size']), cells=pcells))
# terraces into the slope behind / beside the palace (rear and west), Chebyshev distance d from the footprint
dx_ = np.maximum(np.maximum(PAL_BOX[0] - X, X - PAL_BOX[2]), 0)
dz_ = np.maximum(np.maximum(PAL_BOX[1] - Z, Z - PAL_BOX[3]), 0)
dpal = np.maximum(dx_, dz_)
terr_U = np.full(X.shape, 10 ** 6)
# three masonry tiers of up to 16 blocks (walls 2 thick, terraces 3 deep), then a steep rocky slope (2:1) up to the
# live ground, so the cut never reaches the sacred summit (1268,235,996)
TIERS = [(1, 3, WALK), (4, 5, WALK + 16), (6, 8, WALK + 16), (9, 10, WALK + 32), (11, 13, WALK + 32), (14, 15, WALK + 48)]
for d1, d2, cap in TIERS:
    terr_U[(dpal >= d1) & (dpal <= d2)] = cap
far = dpal >= 16
terr_U[far] = WALK + 48 + 2 * (dpal[far] - 15)
wall1 = (dpal >= 4) & (dpal <= 5)
wall2 = (dpal >= 9) & (dpal <= 10)
wall3 = (dpal >= 14) & (dpal <= 15)
hi = (S.G > terr_U) & (dpal >= 1) & (dpal <= 90) & (Z <= PAL_BOX[3] - 20)   # only the uphill (rear / west) side
terr_Y = np.where(hi, terr_U, -999)
S.add_pad(terr_Y, 0, blend=False, kind='palace_terraces')
S.steep = hi & far
nwall = 0
for (wm, base) in ((wall1, WALK), (wall2, WALK + 16), (wall3, WALK + 32)):
    zz, xx = np.nonzero(wm & hi)
    for zi, xi in zip(zz, xx):
        x, z = xi + S.x0, zi + S.z0
        top = int(min(terr_U[zi, xi], S.G[zi, xi]))
        S.walls[(x, z)] = (base + 1, top, masonry)
        terr_Y[zi, xi] = top
        nwall += 1
        if dpal[zi, xi] in (4, 9, 14) and top - base >= 2:      # parapet on the outer wall row
            S.edits[(x, top + 1, z)] = 'minecraft:stone_brick_wall'
S.reserved |= hi
S.notes.append(f'palace: {len(pcells)} program cells, podium fit {pod} masonry cells, walkway fill {walk_fill} columns, '
               f'retaining walls {nwall} columns')

# ------------------------------------------------------------------ gate landing and the two flights (step 4)
GH = (1323, 1153, 1347, 1162)           # gatehouse
LAND = (1323, 1163, 1347, 1173)
flight = {}                              # (x, z) -> top y
for x in range(LAND[0], LAND[2] + 1):
    for z in range(LAND[1], LAND[3] + 1):
        if (x, z) not in bot:
            flight[(x, z)] = LANDING_Y


def med_ground(x, z1, z2):
    return float(np.median([S.g(x, z) for z in range(z1, z2 + 1)]))


ends = {}
for side, step in (('west', -1), ('east', 1)):
    x = LAND[0] - 1 if step < 0 else LAND[2] + 1
    y = LANDING_Y - 1
    while True:
        z1 = 1153 if not inbox(x, 1153, GH) else 1163
        gm = med_ground(x, 1166, 1173)
        if y <= gm + 1 or not (PAL_BOX[0] <= x <= PAL_BOX[2]):
            break
        for z in range(z1, 1174):
            if (x, z) not in bot:
                flight[(x, z)] = y
        x += step
        y -= 1
    ends[side] = (x - step, y + 1)
fl_cells = 0
for (x, z), y in flight.items():
    g = S.g(x, z)
    for yy in range(min(g + 1, y), y):
        S.edits[(x, yy, z)] = masonry(x, yy, z)
        fl_cells += 1
    stairs = z >= 1167 and (x < LAND[0] or x > LAND[2])
    if stairs:
        facing = 'east' if x < LAND[0] else 'west'
        S.edits[(x, y, z)] = f'minecraft:stone_brick_stairs[facing={facing},half=bottom,shape=straight,waterlogged=false]'
        S.edits[(x, y - 1, z)] = 'minecraft:stone_bricks'
    else:
        S.edits[(x, y, z)] = 'minecraft:polished_andesite' if inbox(x, z, LAND) else masonry(x, y, z)
    for yy in range(y + 1, y + 5):
        if (x, yy, z) not in pcells:
            S.edits[(x, yy, z)] = 'minecraft:air'
# balustrade on the outer (south) edge and posts with lanterns at the landing corners
for x in range(PAL_BOX[0], PAL_BOX[2] + 1):
    if (x, 1173) in flight and not (LAND[0] + 3 <= x <= LAND[2] - 3):
        y = flight[(x, 1173)]
        S.edits[(x, y + 1, 1174)] = 'minecraft:stone_brick_wall'
        for yy in range(S.g(x, 1174) + 1, y + 1):
            S.edits[(x, yy, 1174)] = masonry(x, yy, 1174)
for x in (LAND[0] + 2, LAND[2] - 2):
    S.edits[(x, LANDING_Y + 1, 1174)] = 'minecraft:stone_brick_wall'
    S.edits[(x, LANDING_Y + 2, 1174)] = 'minecraft:stone_brick_wall'
    S.edits[(x, LANDING_Y + 3, 1174)] = 'minecraft:lantern[hanging=false,waterlogged=false]'
    for yy in range(S.g(x, 1174) + 1, LANDING_Y + 1):
        S.edits[(x, yy, 1174)] = masonry(x, yy, 1174)
fm = M()
for (x, z) in flight:
    fm[z - S.z0, x - S.x0] = True
fm[1174 - S.z0, PAL_BOX[0] - S.x0:PAL_BOX[2] - S.x0 + 1] |= True
S.add_pad(np.where(fm, S.G, -999), 0, blend=False, kind='flights')   # masonry, the ground beside it stays
S.reserved |= fm
S.notes.append(f'gate stairs: landing y {LANDING_Y}, flights to west {ends["west"]} / east {ends["east"]}, {fl_cells} masonry')

# ------------------------------------------------------------------ pond (the sink hole in front of the gate)
POND_BOX = (1318, 1176, 1372, 1210)
PW = 82                                   # new water surface
pond = M()
for zi in range(POND_BOX[1], POND_BOX[3] + 1):
    for xi in range(POND_BOX[0], POND_BOX[2] + 1):
        a = S.ix(xi, zi)
        col = S.C3[:, a[0], a[1]]
        if (col[55 - S.y0] == CAT_WATER) and S.WS[a] >= 50:
            pond[a] = True
# fill every non-ground cell of the hole up to the new bed, keep a 1-block rim at PW + 1
nfill = 0
pz, px_ = np.nonzero(pond)
for zi, xi in zip(pz, px_):
    x, z = xi + S.x0, zi + S.z0
    col = S.C3[:, zi, xi]
    bed = max(y for y in range(S.y0, 56) if col[y - S.y0] == CAT_GROUND)
    for y in range(bed + 1, PW - 2):
        if col[y - S.y0] != CAT_GROUND:
            S.edits[(x, y, z)] = 'minecraft:stone' if y < PW - 5 else 'minecraft:dirt'
            nfill += 1
inner = pond & np.roll(pond, 1, 0) & np.roll(pond, -1, 0) & np.roll(pond, 1, 1) & np.roll(pond, -1, 1)
water = inner.copy()
for zi, xi in zip(*np.nonzero(pond)):
    x, z = xi + S.x0, zi + S.z0
    if water[zi, xi]:
        S.edits[(x, PW - 3, z)] = 'minecraft:sand' if hashf(x, 0, z, 9) < 0.6 else 'minecraft:gravel'
        for y in range(PW - 2, PW + 1):
            S.edits[(x, y, z)] = 'minecraft:water'
        # anything above the water surface in the old hole (overhang roofs stay if they are ground above PW + 4)
        for y in range(PW + 1, S.g(x, z) + 1):
            if S.C3[y - S.y0, zi, xi] != CAT_GROUND or y <= PW + 3:
                S.edits[(x, y, z)] = 'minecraft:air'
    else:
        for y in range(PW - 2, PW + 1):
            S.edits[(x, y, z)] = 'minecraft:dirt'
        S.edits[(x, PW + 1, z)] = 'minecraft:grass_block'
pondY = np.where(water, PW - 3, np.where(pond & ~water, PW + 1, -999))
S.add_pad(pondY, 0, blend=False, kind='pond')
rim = (np.roll(pond, 1, 0) | np.roll(pond, -1, 0) | np.roll(pond, 1, 1) | np.roll(pond, -1, 1)) & ~pond
S.add_pad(np.where(rim, np.maximum(S.G, PW + 1), -999), 0, slope=1.0, R=6, kind='pond_rim')
S.WS[pond] = -999                         # the pond is ours now (the terrain pass may grade its rim)
S.reserved |= pond | rim
S.notes.append(f'pond: {int(pond.sum())} columns, hole filled with {nfill} cells, water {int(water.sum())} columns at y {PW}')
water_cols = water

# ------------------------------------------------------------------ streets
STREETS = {}


def profile(pts, y_start=None, y_end=None, smooth=7):
    line = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, bz - az))))
        for k in range(n):
            line.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    line.append(pts[-1])
    h = np.array([S.g(int(round(x)), int(round(z))) for x, z in line], float)
    if smooth > 1:
        k = np.ones(smooth) / smooth
        hp = np.pad(h, smooth // 2, mode='edge')
        h = np.convolve(hp, k, mode='valid')
    h = np.round(h)
    if y_start is not None:
        h[0] = y_start
    if y_end is not None:
        h[-1] = y_end
    for _ in range(3):
        for i in range(1, len(h)):
            if i != len(h) - 1 or y_end is None:
                h[i] = min(max(h[i], h[i - 1] - 1), h[i - 1] + 1)
        for i in range(len(h) - 2, -1, -1):
            if i != 0 or y_start is None:
                h[i] = min(max(h[i], h[i + 1] - 1), h[i + 1] + 1)
    return line, h.astype(int)


def street(name, pts, width, surf, y_start=None, y_end=None, slab='minecraft:cobblestone_slab[type=bottom,waterlogged=false]',
           headroom=4, verge=1):
    line, h = profile(pts, y_start, y_end)
    half = width / 2.0
    P_ = np.array(line)
    xa, xb = int(P_[:, 0].min() - half - 2), int(P_[:, 0].max() + half + 2)
    za, zb = int(P_[:, 1].min() - half - 2), int(P_[:, 1].max() + half + 2)
    cells = {}
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            d = np.hypot(P_[:, 0] - x, P_[:, 1] - z)
            i = int(d.argmin())
            if d[i] <= half:
                cells[(x, z)] = int(h[i])
    Y = np.full((S.NZ, S.NX), -999)
    for (x, z), y in cells.items():
        a = S.ix(x, z)
        if road_lock[a]:
            continue
        Y[a] = y
        S.surface[(x, z)] = surf(x, y, z)
        for yy in range(y + 1, y + 1 + headroom):
            S.edits.setdefault((x, yy, z), 'minecraft:air')
    # half steps on 1-block rises
    for (x, z), y in cells.items():
        if road_lock[S.ix(x, z)]:
            continue
        if any(cells.get((x + dx, z + dz), -99) == y + 1 for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            S.surface[(x, z, 'slab')] = (slab, y + 1)
    S.add_pad(Y, 0, slope=1.0, R=6, kind='street ' + name)
    rm = Y > -999
    S.reserved |= rm | (np.roll(rm, 1, 0) | np.roll(rm, -1, 0) | np.roll(rm, 1, 1) | np.roll(rm, -1, 1)) if verge else rm
    STREETS[name] = dict(points=[list(p) for p in pts], width=width, line=[[round(a, 2), round(b, 2)] for a, b in line],
                         h=h.tolist(), cells=len(cells))
    STREETS[name]['_cells'] = cells; STREETS[name]['_line'] = line; STREETS[name]['_h'] = h
    return line, h, cells


# plaza (market square) east of the pond, y 85
PLAZA = (1357, 1191, 1398, 1227)
PLAZA_Y = 85
plz = rect(*PLAZA)
plz &= ~(S.reserved & ~plz)
S.add_pad(np.where(plz, PLAZA_Y, -999), 0, slope=1.0, R=10, kind='plaza')
for zi, xi in zip(*np.nonzero(plz)):
    x, z = xi + S.x0, zi + S.z0
    S.surface[(x, z)] = ('minecraft:polished_andesite' if (x + z) % 7 == 0 else paving(x, PLAZA_Y, z, 21))
    for yy in range(PLAZA_Y + 1, PLAZA_Y + 7):
        S.edits.setdefault((x, yy, z), 'minecraft:air')
S.reserved |= plz
wx, wy = ends['west']; ex_, ey = ends['east']
street('east_street', [(ex_ + 1, 1170), (1386, 1180), (1386, 1192)], 5, paving, y_start=ey, y_end=PLAZA_Y)
street('west_street', [(wx - 1, 1170), (1288, 1182), (1279, 1194), (1273, 1199)], 5, paving, y_start=wy,
       y_end=S.g(1273, 1199))
street('south_lane', [(1296, 1224), (1312, 1219), (1332, 1215), (1356, 1212)], 3, paving, y_start=S.g(1296, 1224),
       y_end=PLAZA_Y)
# the gate road: Laura -> eurazania_road, 3 wide, Tempest-style trail surface (owner rule)
GATE_PTS = [(1380, 1228), (1378, 1240), (1371, 1253), (1360, 1264), (1347, 1274), (1341, 1276)]
street('laura_gate_road', GATE_PTS, 3, trail_mix, y_start=PLAZA_Y, y_end=S.g(1341, 1276))
# farm lane from the main street into the farm belt
street('farm_lane', [(1323, 1255), (1309, 1272), (1296, 1292), (1288, 1320), (1284, 1360), (1282, 1400), (1282, 1432)], 3,
       trail_mix, y_start=S.g(1323, 1255))

# ------------------------------------------------------------------ warriors' hall + training yard (our interpretation)
YARD = (1338, 1234, 1367, 1253)          # 30 x 20
yard_y = int(np.median([S.g(x, z) for x in range(YARD[0], YARD[2] + 1, 3) for z in range(YARD[1], YARD[3] + 1, 3)]))
ym = rect(*YARD) & ~(S.reserved)
S.add_pad(np.where(rect(YARD[0] - 1, YARD[1] - 1, YARD[2] + 1, YARD[3] + 1) & ~S.reserved, yard_y, -999), 0, slope=1.0, R=8,
          kind='training_yard')
for zi, xi in zip(*np.nonzero(rect(YARD[0] - 1, YARD[1] - 1, YARD[2] + 1, YARD[3] + 1) & ~S.reserved)):
    x, z = xi + S.x0, zi + S.z0
    edge = x in (YARD[0] - 1, YARD[2] + 1) or z in (YARD[1] - 1, YARD[3] + 1)
    S.surface[(x, z)] = 'minecraft:stone_bricks' if edge else ('minecraft:coarse_dirt' if hashf(x, 1, z) < 0.5 else
                                                               'minecraft:packed_mud' if hashf(x, 2, z) < 0.6 else 'minecraft:sand')
    for yy in range(yard_y + 1, yard_y + 5):
        S.edits.setdefault((x, yy, z), 'minecraft:air')
    if edge and not ((x - YARD[0]) % 10 in (4, 5) or (z - YARD[1]) % 10 in (4, 5)):
        S.edits[(x, yard_y + 1, z)] = 'minecraft:stone_brick_wall'
# training posts: hay targets on fence posts, two rows
for k, x in enumerate(range(YARD[0] + 4, YARD[2] - 2, 6)):
    for z in (YARD[1] + 3, YARD[3] - 3):
        S.edits[(x, yard_y + 1, z)] = 'minecraft:oak_fence'
        S.edits[(x, yard_y + 2, z)] = 'minecraft:hay_block' if k % 2 else 'minecraft:target'
S.reserved |= rect(YARD[0] - 2, YARD[1] - 2, YARD[2] + 2, YARD[3] + 2)

# ------------------------------------------------------------------ templates on pads
FRONT = {'iberian': 'south', 'med': 'east', 'corner_med': 'north', 'leather': 'north', 'stall': 'west', 'field': 'west', 'hut': 'west'}
DIRS = ['north', 'east', 'south', 'west']
VEC = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}


def front_of(name):
    if name.startswith('iberian'):
        return 'south'
    if name.startswith('corner_med') or 'leatherworker' in name:
        return 'north'
    if name.startswith('regular_med'):
        return 'east'
    if 'stall' in name or 'field' in name or 'hut' in name:
        return 'west'
    if name.startswith('kit_'):
        return TP[name]['doors'][0][3]
    return 'south'


def oriented(name, want):
    """rotate template `name` so its front faces `want`"""
    t = TP[name]
    f = front_of(name)
    turns = (DIRS.index(want) - DIRS.index(f)) % 4
    r = rotate(t, turns) if turns else dict(t)
    r = dict(r, front=want)
    return r


def front_door(t):
    w, h, l = t['size']
    best = None
    fx, fz = VEC[t['front']]
    for (x, y, z, f) in t['doors']:
        if y != 1:
            continue
        score = x * fx + z * fz
        if best is None or score > best[0]:
            best = (score, (x, y, z))
    if best:
        return best[1]
    # no ground-floor door (stalls, fields): the middle of the front edge
    cx, cz = (w - 1) // 2, (l - 1) // 2
    return (cx + fx * (w // 2) if fx else cx, 1, cz + fz * (l // 2) if fz else cz)


PLACED = []
REJ = {}
PATHC = {}
SOLID = S.mask()


def footprint_ok(x1, z1, x2, z2, margin=1):
    if x1 - margin < S.x0 or z1 - margin < S.z0 or x2 + margin >= S.x0 + S.NX or z2 + margin >= S.z0 + S.NZ:
        return False
    sub = S.reserved[z1 - margin - S.z0:z2 + margin - S.z0 + 1, x1 - margin - S.x0:x2 + margin - S.x0 + 1]
    wet = S.WS[z1 - 2 - S.z0:z2 + 2 - S.z0 + 1, x1 - 2 - S.x0:x2 + 2 - S.x0 + 1] > -999
    return not sub.any() and not wet.any()


def place_template(name, x1, z1, want, pad_y, label=None, path_to=None, gap_ok=False):
    t = oriented(name, want)
    w, h, l = t['size']
    x2, z2 = x1 + w - 1, z1 + l - 1
    blocks = {k: v for k, v in t['blocks'].items() if not (k[1] == 0 and v.endswith(':air'))}
    t2 = dict(t, blocks=blocks)
    S.place(t2, (x1, pad_y, z1), label or name)
    m = rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    S.add_pad(np.where(m, pad_y, -999), 0, slope=1.0, R=8, kind='house ' + (label or name))
    S.reserved |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    SOLID[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1] = True
    d = front_door(t)
    door = (x1 + d[0], pad_y + 1, z1 + d[2])
    PLACED.append(dict(name=label or name, template=name, origin=[x1, pad_y, z1], size=[w, h, l], front=want, door=list(door)))
    return t, door


def door_path(door, front, street_cells, surf=paving):
    """1-wide path from the cell outside the door straight to the street"""
    fx, fz = VEC[front]
    x, z = door[0] + fx, door[2] + fz
    y = door[1] - 1
    pts = []
    for k in range(14):
        if (x, z) in street_cells:
            break
        pts.append((x, z))
        x += fx; z += fz
    else:
        return False
    sy = street_cells[(x, z)]
    n = len(pts)
    PY = np.full((S.NZ, S.NX), -999)
    for i, (px, pz) in enumerate(pts):
        yy = int(round(y + (sy - y) * (i + 1) / (n + 1))) if n else y
        a = S.ix(px, pz)
        PY[a] = yy
        S.surface[(px, pz)] = surf(px, yy, pz)
        for k2 in range(1, 4):
            S.edits.setdefault((px, yy + k2, pz), 'minecraft:air')
        S.reserved[a] = True
        PATHC[(px, pz)] = yy
    if n:
        S.add_pad(PY, 0, slope=1.0, R=3, kind='door path')
    return True


def houses_along(street_name, cells, line, h, side, queue, start=0, stop=None, setback=1, step_gap=2, max_dh=6):
    """walk along a street; put the next template of `queue` on `side` (+1 left / -1 right of the walking direction)"""
    n = len(line)
    stop = n - 1 if stop is None else stop
    i = start
    placed = 0
    width = STREETS[street_name]['width']
    tries = 0
    while i < stop and queue:
        name = queue[0]
        (ax, az) = line[max(i - 2, 0)]; (bx, bz) = line[min(i + 2, n - 1)]
        tx, tz = bx - ax, bz - az
        L_ = math.hypot(tx, tz) or 1
        tx, tz = tx / L_, tz / L_
        nx, nz = -tz * side, tx * side           # normal pointing away from the street, to the house
        # front faces back to the street: the axis direction closest to (-nx, -nz)
        want = max(DIRS, key=lambda d: VEC[d][0] * -nx + VEC[d][1] * -nz)
        t = oriented(name, want)
        w, hh, l = t['size']
        cx, cz = line[i]
        # house centre: half its depth plus half the street plus setback away from the centre line
        depth = l if want in ('north', 'south') else w
        off0 = width / 2 + setback + depth / 2 + 0.5
        ok = False
        for push in range(0, 7):
            off = off0 + push
            hx, hz = cx + nx * off, cz + nz * off
            x1, z1 = int(round(hx - (w - 1) / 2)), int(round(hz - (l - 1) / 2))
            x2, z2 = x1 + w - 1, z1 + l - 1
            if footprint_ok(x1, z1, x2, z2):
                ok = True
                break
        if not ok:
            REJ[street_name] = REJ.get(street_name, {}); REJ[street_name]['space'] = REJ[street_name].get('space', 0) + 1
        if ok:
            gsub = S.G[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1]
            d = front_door(t)
            # street height in front of the door
            fx, fz = VEC[want]
            ddx, ddz = x1 + d[0], z1 + d[2]
            near = min(cells, key=lambda c: (c[0] - ddx) ** 2 + (c[1] - ddz) ** 2)
            pad_y = cells[near]
            if abs(np.median(gsub) - pad_y) > max_dh or gsub.max() - gsub.min() > 12:
                ok = False
                REJ[street_name] = REJ.get(street_name, {}); REJ[street_name]['dh'] = REJ[street_name].get('dh', 0) + 1
        if ok:
            t, door = place_template(name, x1, z1, want, pad_y, label=f'{street_name}:{name}')
            if not door_path(door, want, cells):
                S.notes.append(f'no door path for {name} at {x1},{z1}')
            queue.pop(0)
            placed += 1
            adv = (w if want in ('north', 'south') else l)
            i += int(adv * 1.0) + step_gap
            tries = 0
        else:
            i += 2
            tries += 1
    return placed


# market: meeting point in the plaza middle, 4 stalls round it (Towns and Towers Iberian / Mediterranean)
mp = TP['iberian_meeting_point_1']
mx1, mz1 = (PLAZA[0] + PLAZA[2]) // 2 - 8, (PLAZA[1] + PLAZA[3]) // 2 - 8
S.place(dict(mp, blocks={k: v for k, v in mp['blocks'].items() if not (k[1] == 0 and v.endswith(':air'))}),
        (mx1, PLAZA_Y, mz1), 'market:iberian_meeting_point_1')
PLACED.append(dict(name='market:iberian_meeting_point_1', template='iberian_meeting_point_1', origin=[mx1, PLAZA_Y, mz1],
                   size=list(mp['size']), front='-', door=None))
stall_pos = [((mx1 - 7, mz1 + 1), 'east'), ((mx1 - 7, mz1 + 11), 'east'), ((mx1 + 19, mz1 + 1), 'west'), ((mx1 + 19, mz1 + 11), 'west')]
for (sx, sz), want in stall_pos:
    t = oriented('med_small_stall_1', want)
    # the stall's hanging lantern hangs from a chain (owner rule): lantern one lower, chain in its old cell
    b = dict(t['blocks'])
    for k, v in list(b.items()):
        if 'lantern' in v and 'hanging=true' in v:
            b[k] = 'minecraft:chain[axis=y,waterlogged=false]'
            b[(k[0], k[1] - 1, k[2])] = v
    b = {k: v for k, v in b.items() if not (k[1] == 0 and v.endswith(':air'))}
    S.place(dict(t, blocks=b), (sx, PLAZA_Y, sz), 'market:med_small_stall_1')
    PLACED.append(dict(name='market:med_small_stall_1', template='med_small_stall_1 (lantern on a chain)', origin=[sx, PLAZA_Y, sz],
                       size=list(t['size']), front=want, door=None))

# warriors' hall (Iberian temple), south of the yard, front to the gate road
hall_t = oriented('iberian_temple_1', 'east')
hw, hh_, hl = hall_t['size']
HX1, HZ1 = YARD[2] - hw + 1 - 2, YARD[3] + 4
hall_y = yard_y
place_template('iberian_temple_1', HX1, HZ1, 'east', hall_y, label="warriors_hall:iberian_temple_1")

# houses: queues per street (10 Iberian, 22 Mediterranean, 12 kit = 44 + the hall + 4 stalls; PLAN step 5)
IB = ['iberian_large_house_1', 'iberian_large_house_2', 'iberian_medium_house_1', 'iberian_medium_house_2',
      'iberian_medium_house_3', 'iberian_medium_house_4', 'iberian_medium_house_5', 'iberian_medium_house_6',
      'iberian_small_house_1', 'iberian_small_house_2']
MED_ALL = ['corner_med_small_house_1', 'corner_med_small_house_2', 'regular_med_armorer_and_weaponsmith_1',
           'regular_med_cartographer_1', 'regular_med_farmer_and_mason_1', 'regular_med_fisher_1',
           'regular_med_fletcher_and_toolsmith_1', 'regular_med_large_house_1', 'regular_med_large_house_2',
           'regular_med_large_house_3', 'regular_med_leatherworker_1', 'regular_med_library_1', 'regular_med_small_house_1',
           'regular_med_small_house_2', 'regular_med_small_house_3', 'regular_med_small_house_4', 'regular_med_small_house_5']
MED = MED_ALL + ['regular_med_large_house_1', 'regular_med_small_house_2', 'regular_med_library_1',
                 'regular_med_armorer_and_weaponsmith_1', 'regular_med_small_house_4']
KIT = [f'kit_house_{i:02d}' for i in (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14)]
HOUSES = {'iberian': list(IB), 'med': list(MED), 'kit': list(KIT)}

main_line = None
# main street = eurazania_road through the town: the road centre line between (1238,1164) and (1340,1272)
mpts = [p for p in RP if 1236 <= p[0] <= 1342 and 1160 <= p[1] <= 1274]
mline, mh = profile(mpts, smooth=1)
mcells = {}
for zi, xi in zip(*np.nonzero(road_lock)):
    mcells[(xi + S.x0, zi + S.z0)] = int(S.G[zi, xi])
STREETS['main_street'] = dict(points=[list(p) for p in mpts], width=9, line=[[round(a, 2), round(b, 2)] for a, b in mline],
                              h=mh.tolist(), cells=len(mcells), note='eurazania_road itself (kept as it is)')

# ------------------------------------------------------------------ part 2 + write
import gen2
extra = gen2.run(globals())
diff = S.diff()
plan = dict(edits=diff, structs=S.structs, placed=PLACED,
            streets={k: {kk: vv for kk, vv in v.items() if not kk.startswith('_')} for k, v in STREETS.items()},
            notes=S.notes, lamps=extra['lamps'], orchards=extra['orchards'], T=S.T, G=S.G, x0=S.x0, z0=S.z0, ends=ends,
            yard=[YARD, yard_y], plaza=[PLAZA, PLAZA_Y], pond_y=PW, water_cols=water_cols, reserved=S.reserved, road_lock=road_lock)
save_pkl(plan, 'plan.pkl')
print('\n'.join(S.notes))
print('rejections', REJ)
print('placed', len(PLACED), 'edits', len(S.edits), 'changed', len(diff))
