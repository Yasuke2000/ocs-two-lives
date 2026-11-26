"""laura_v3 generator: Laura as the anime shows it. Reads before3.npz (live capture) through base3.World (laura_v2 parts
that no longer fit put back to pre-v2), then designs:
  1. the sacred massif's south face as needle spires (heightfield, natural stone mix, forested lower slopes) with the
     central cleft, a spring basin at the top and a straight waterfall into a plunge pool behind the palace;
  2. the palace at the cliff foot: 4 cream sandstone terraces with colonnades, a central stair, a temple hall on top
     (Carrion's great hall) and a slender tower on the left (west);
  3. a straight wide sandy road from the south to the stair, the v2 houses moved to line it, fields, orchards,
     hedgerows; the pool drains by a stream round the palace's east side to a village pond.
Writes plan3.pkl {edits (diff vs live), structs, notes, ...}. Nothing is sent to the server here (apply3.py does that).
    python world/build/programs/laura_v3/gen3.py
"""
import sys, math, json, random
import numpy as np
from lv3 import *
from base3 import World, in_zone3
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
import engine as E2
from engine import hashf, CAT_AIR, CAT_GROUND, CAT_WATER, CAT_LAVA, CAT_LOG, CAT_LEAF, CAT_VINE, CAT_PLANT, CAT_BUILT
import common as C

w = World()
w.revert_v2()
w.heights()
G0, WS0, TOP0 = w.G.copy(), w.WS.copy(), w.TOP.copy()
NX, NZ, NY, X0, Z0, Y0 = w.NX, w.NZ, w.NY, w.X0, w.Z0, w.Y0
X, Z = np.meshgrid(np.arange(NX) + X0, np.arange(NZ) + Z0)
rng = random.Random(20261125)
NOTES = w.notes
F, WL, AX = 68, 67, 1340          # ground at the palace foot, water surface, palace axis
P = w.pid
AIRI = P('minecraft:air')


def ix(x, z):
    return z - Z0, x - X0


def rect(x1, z1, x2, z2):
    m = np.zeros((NZ, NX), bool)
    m[max(z1 - Z0, 0):max(z2 - Z0 + 1, 0), max(x1 - X0, 0):max(x2 - X0 + 1, 0)] = True
    return m


def box_blur(a, r):
    a = a.astype(float)
    k = 2 * r + 1
    p = np.pad(a, r, mode='edge')
    c = p.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def dist_to(mask, maxd=40):
    """chamfer-ish euclidean distance (blocks) from mask, capped"""
    d = np.where(mask, 0.0, 1e9)
    for _ in range(2):
        for (dz, dx, c) in ((1, 0, 1), (0, 1, 1), (1, 1, 1.4142), (1, -1, 1.4142)):
            for sgn in (1, -1):
                sh = np.roll(np.roll(d, sgn * dz, 0), sgn * dx, 1) + c
                d = np.minimum(d, sh)
    # refine with exact distance in a window for small distances
    zz, xx = np.nonzero(mask)
    return np.minimum(d, 1e9)


def exact_dist(mask, maxd=45):
    """exact euclidean distance to mask, capped at maxd (mask boundary sampling)"""
    zz, xx = np.nonzero(mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)))
    out = np.full((NZ, NX), float(maxd))
    out[mask] = 0
    for k in range(0, len(zz), 400):
        bz, bx = zz[k:k + 400], xx[k:k + 400]
        za, zb = max(bz.min() - maxd, 0), min(bz.max() + maxd + 1, NZ)
        xa, xb = max(bx.min() - maxd, 0), min(bx.max() + maxd + 1, NX)
        WZ, WX = np.mgrid[za:zb, xa:xb]
        dd = np.full(WZ.shape, float(maxd))
        for j in range(0, len(bz), 64):
            d = np.sqrt((WZ[..., None] - bz[j:j + 64]) ** 2 + (WX[..., None] - bx[j:j + 64]) ** 2).min(-1)
            dd = np.minimum(dd, d)
        out[za:zb, xa:xb] = np.minimum(out[za:zb, xa:xb], dd)
    out[mask] = 0
    return out


# ============================================================== roads and locks
ROADS = {r['id']: r for r in json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']}
EUR = [(p[0], p[1], p[2]) for p in ROADS['eurazania_road']['points']]


def seg_dist(px, pz, pts):
    best = np.full(np.shape(px), 1e9)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz or 1e-9
        t = np.clip(((px - ax) * dx + (pz - az) * dz) / L2, 0, 1)
        best = np.minimum(best, np.hypot(px - (ax + t * dx), pz - (az + t * dz)))
    return best


eur_pts = [(a, b) for a, b, c in EUR if 1150 <= a <= 1500 and 1080 <= b <= 1400]
road_d = seg_dist(X, Z, eur_pts)
EUR_LOCK = road_d <= 4.5
LOCK = EUR_LOCK.copy()               # columns whose live surface stays (road, kept houses)
for s in w.v2_kept:
    ox, oy, oz = s['origin']; ww, hh, ll = s['size']
    LOCK |= rect(ox - 2, oz - 2, ox + ww + 1, oz + ll + 1)
KEPT_HOUSES = rect(0, 0, -1, -1)
for s in w.v2_kept:
    ox, oy, oz = s['origin']; ww, hh, ll = s['size']
    KEPT_HOUSES |= rect(ox - 1, oz - 1, ox + ww, oz + ll)
WET0 = WS0 > -999
NEAR_WET = exact_dist(WET0, 8) <= 4

# ============================================================== 2D plan
PALACE_TIERS = []                     # (x1, z1, x2, z2, top)
for k in range(4):
    PALACE_TIERS.append((1295 + 8 * k, 1150, 1385 - 8 * k, 1212 - 10 * k, F + 10 * (k + 1)))
STAIR_X = (1335, 1345)
STAIR_Z = (1183, 1221)                # step top y = F + (1222 - z)
TOWER = (1285, 1157, 1291, 1163)      # 7 x 7, west of tier 1 (the "slender tower on the left")
HALL = (1325, 1155, 1355, 1177)
BASIN = rect(1284, 1127, 1394, 1222)  # flat foot at F
# pool in front of the cliff + the cleft floor
POOL = rect(1318, 1129, 1362, 1146) | rect(1334, 1102, 1346, 1128)
FALL_X, FALL_Z, LIP_Y = (1337, 1343), 1102, 206
CLEFT = rect(1334, 1102, 1346, 1128)
# drain: pool east edge -> east along z 1131..1133 -> south along x 1389..1391 -> SW to x 1369..1371 -> village pond
STREAM_PTS = [(1362, 1132), (1390, 1132), (1390, 1218), (1367, 1218), (1367, 1253)]
VPOND = rect(1363, 1253, 1378, 1266)
ROAD_AX = (1336, 1344)                # 9 wide
ROAD_Z = (1222, 1336)

# ============================================================== 1. massif heightfield
def foot_z(x):
    dx = np.abs(np.asarray(x, float) - AX)
    return np.where(dx <= 44, 1126.0, 1126.0 - 0.010 * (dx - 44) ** 2)


FZ = foot_z(X)
MZONE = (X >= 1206) & (X <= 1478) & (Z >= 932) & (Z <= FZ + 0.5) & ~BASIN
G0s = box_blur(G0, 3)
Bm = G0.astype(float)

spires = []
water_z, water_x = np.nonzero(WET0)
wpts = np.stack([water_x + X0, water_z + Z0], 1) if len(water_x) else np.zeros((0, 2))
wpts = wpts[(wpts[:, 0] > 1190) & (wpts[:, 1] < 1180)]
tries = 0
while tries < 9000 and len(spires) < 140:
    tries += 1
    x = rng.uniform(1214, 1470); z = rng.uniform(938, 1126)
    fz = float(foot_z(x))
    if z > fz - 2:
        continue
    depth = fz - z
    if depth > 175:
        continue
    r = rng.uniform(5.0, 11.0) * (0.9 if depth < 30 else 1.0)
    if x < 1206 + r + 4 or x > 1478 - r - 4 or z < 932 + r + 4:
        continue
    if abs(x - AX) < 12 + r and z > 1076:          # the cleft and the spring basin stay free (walls are explicit)
        continue
    if 1305 <= x <= 1375 and z > 1088:              # explicit cleft wall blocks there
        continue
    if len(wpts) and np.hypot(wpts[:, 0] - x, wpts[:, 1] - z).min() < r + 8:
        continue
    if any(math.hypot(x - s['x'], z - s['z']) < 0.95 * (r + s['r']) + 2 for s in spires):
        continue
    dxa = abs(x - AX)
    top = 200 + 48 * math.exp(-(dxa / 130) ** 2) + min(depth, 120) * 0.22 + rng.uniform(-24, 24)
    top = max(min(top, 291), float(G0[int(z) - Z0, int(x) - X0]) + 40)
    flat = rng.random() < 0.5
    spires.append(dict(x=x, z=z, r=r, top=top, tip=rng.uniform(0, 3) if flat else rng.uniform(8, 20), flat=flat,
                       sh=rng.random() < 0.45, p=[rng.uniform(0, 6.283) for _ in range(3)], k=rng.choice((3, 4, 5))))
# a few landmark needles flanking the cleft (the two central peak groups)
for (x, z, r, top) in ((1318, 1084, 9.5, 262), (1362, 1083, 9.5, 266), (1300, 1062, 11, 280), (1381, 1060, 11, 284),
                       (1326, 1050, 8, 272), (1356, 1048, 8, 276)):
    spires.append(dict(x=x, z=z, r=r, top=top, tip=rng.uniform(8, 16), flat=False, sh=True,
                       p=[rng.uniform(0, 6.283) for _ in range(3)], k=4))
NOTES.append(f'spires: {len(spires)} (tries {tries})')

S = np.full((NZ, NX), -1e9)
SPID = np.full((NZ, NX), -1, np.int32)
SPFRAC = np.zeros((NZ, NX))
for i, s in enumerate(spires):
    R = int(s['r'] * 1.45) + 2
    za, zb = max(int(s['z']) - R - Z0, 0), min(int(s['z']) + R - Z0 + 1, NZ)
    xa, xb = max(int(s['x']) - R - X0, 0), min(int(s['x']) + R - X0 + 1, NX)
    WX, WZ = X[za:zb, xa:xb], Z[za:zb, xa:xb]
    dx, dz = WX - s['x'], WZ - s['z']
    d = np.hypot(dx, dz)
    a = np.arctan2(dz, dx)
    p1, p2, p3 = s['p']
    hn = np.vectorize(lambda xx, zz: hashf(int(xx), 0, int(zz), 31))(WX, WZ)
    rr = s['r'] * (1 + 0.20 * np.sin(s['k'] * a + p1) + 0.12 * np.sin(7 * a + p2) + 0.08 * np.sin(11 * a + p3)) * (0.9 + 0.2 * hn)
    u = d / rr
    base = float(Bm[int(s['z']) - Z0, int(s['x']) - X0]) - 12
    frac = np.sqrt(np.clip((1 - u) / 0.5, 0, 1))
    plateau = s['top'] - s['tip']
    h = base + frac * (plateau - base)
    h = h + np.where(u < 0.5, (0.5 - u) / 0.5 * s['tip'], 0) + (hn - 0.5) * 3 * (u < 0.6)
    h = np.where(u < 1, h, -1e9)
    if s.get('sh'):            # a lower shoulder round the needle (Dolomite look)
        u2 = d / (rr * 1.45)
        h2 = base + np.sqrt(np.clip((1 - u2) / 0.5, 0, 1)) * (0.42 + 0.2 * p1 / 6.283) * (plateau - base)
        h = np.maximum(h, np.where(u2 < 1, h2, -1e9))
    sub = S[za:zb, xa:xb]
    better = h > sub
    sub[better] = h[better]
    SPID[za:zb, xa:xb][better] = i
    SPFRAC[za:zb, xa:xb][better] = frac[better]

# cleft walls (the two central groups' fronts, vertical faces on the cleft and the pool) and the saddle with the spring
def jag(x1, z1, x2, z2, top, amp, seed, front_z=None):
    m = rect(x1, z1, x2, z2)
    n1 = C.vnoise(X, Z, 5.0, seed); n2 = C.vnoise(X, Z, 2.0, seed + 1)
    H = top + amp * (n1 - 0.5) * 2 + 6 * (n2 - 0.5)
    if front_z is not None:      # jagged front face in plan: a few blocks of variation
        fz = front_z - np.floor(3 * C.vnoise(X, Z * 0 + 7, 3.0, seed + 2))
        m &= Z <= fz
    return np.where(m, H, -1e9)


CWW = jag(1306, 1086, 1333, 1128, 226, 14, 41, front_z=1128)
CWE = jag(1347, 1086, 1374, 1128, 230, 14, 43, front_z=1128)
SADDLE = jag(1334, 1076, 1346, 1101, 214, 3, 47)
S = np.maximum(S, np.maximum(CWW, CWE))
S = np.where(SADDLE > -1e8, np.maximum(S, SADDLE), S)
# the slot itself and the pool stay open
S[CLEFT] = -1e9
T = np.where(MZONE | (CWW > -1e8) | (CWE > -1e8) | (SADDLE > -1e8), np.maximum(Bm, S), G0.astype(float))
SPIRE = (S > Bm + 5) & ~CLEFT
T = np.round(T).astype(int)
# spring basin behind the lip
BASIN_SPRING = rect(FALL_X[0], 1093, FALL_X[1], 1101)
T[BASIN_SPRING] = LIP_Y - 3
T[rect(FALL_X[0] - 1, 1092, FALL_X[1] + 1, 1101) & ~BASIN_SPRING] = np.maximum(
    T[rect(FALL_X[0] - 1, 1092, FALL_X[1] + 1, 1101) & ~BASIN_SPRING], LIP_Y + 2)
T[CLEFT] = WL - 4
NOTES.append(f'massif: T max {int(T[MZONE].max())}, spire columns {int(SPIRE.sum())}')

# ============================================================== 2. basin, corridor, pads
PAD = np.full((NZ, NX), -999)         # explicit target heights
PAD[BASIN] = F
POOL_BED = WL - 4
PAD[POOL] = POOL_BED
T[POOL] = POOL_BED
# road + village corridor at F (flat up to the junction), road south of it follows a smoothed live profile
CORR = rect(1300, 1223, 1392, 1268) & ~EUR_LOCK
# village pond and stream area
PAD[CORR & ~KEPT_HOUSES] = F
road_s = rect(ROAD_AX[0] - 1, 1269, ROAD_AX[1] + 1, ROAD_Z[1])
prof = {}
zs = np.arange(1269, ROAD_Z[1] + 1)
g_line = np.array([np.median(G0[z - Z0, ROAD_AX[0] - X0:ROAD_AX[1] - X0 + 1]) for z in zs], float)
k = np.ones(9) / 9
g_s = np.convolve(np.pad(g_line, 4, mode='edge'), k, mode='valid')
g_s[0] = F
for i in range(1, len(g_s)):
    g_s[i] = min(max(g_s[i], g_s[i - 1] - 0.34), g_s[i - 1] + 0.34)
for z, y in zip(zs, g_s):
    prof[int(z)] = int(round(y))
    PAD[z - Z0, ROAD_AX[0] - 1 - X0:ROAD_AX[1] + 2 - X0] = int(round(y))
PAD[EUR_LOCK] = -999
# blend: steep rock faces round the basin's west / east / north sides, 1:1 grass elsewhere
has = (PAD > -999) & ~POOL
dpad = exact_dist(has, 45)
# nearest pad height (dilate)
near_y = np.where(has, PAD, -999).astype(float)
for it in range(46):
    m = near_y <= -999
    if not m.any():
        break
    cand = np.full((NZ, NX), -999.0)
    for ax_, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        cand = np.maximum(cand, np.roll(near_y, sh, ax_))
    near_y[m] = cand[m]
WALLS_PRE = (CWW > -1e8) | (CWE > -1e8) | (SADDLE > -1e8)
rocky_side = (X < 1290) | (X > 1388) | (Z < 1140)
slope = np.where(rocky_side, 2.6, 1.0) * (1 + 0.3 * (C.vnoise(X, Z, 7.0, 51) - 0.5))
Tb = G0.astype(float).copy()
inb = ~has & (dpad < 45) & (near_y > -999)
lo = near_y - slope * dpad
hi = near_y + slope * dpad
Tb[inb] = np.clip(G0[inb], lo[inb], hi[inb])
Tb[has] = PAD[has]
blend_zone = inb & (np.abs(Tb - G0) >= 1)
OWN_B = has | blend_zone
T = np.where(OWN_B & ~MZONE & ~WALLS_PRE, np.round(Tb), T)
T = np.where(has, PAD, T)
# massif columns that the basin blend wants lower (the cut face behind the pool) take the lower value
WALLS = (CWW > -1e8) | (CWE > -1e8) | (SADDLE > -1e8)
cut_m = MZONE & inb & (Tb < T) & ~WALLS
T[cut_m] = np.round(Tb[cut_m]).astype(int)
T[CLEFT] = POOL_BED
T[POOL] = POOL_BED
# never regrade locked columns (road, kept houses) and never touch water columns outside our pool
T[LOCK] = G0[LOCK]
keep_wet = NEAR_WET & ~POOL & ~has
T[keep_wet] = G0[keep_wet]
T = T.astype(int)
OWN = (MZONE & ((T != G0) | SPIRE)) | OWN_B | (CWW > -1e8) | (CWE > -1e8) | (SADDLE > -1e8) | POOL | CLEFT
OWN &= ~LOCK & ~keep_wet
CUT_FACE = OWN & ((T - np.minimum.reduce([np.roll(T, 1, 0), np.roll(T, -1, 0), np.roll(T, 1, 1), np.roll(T, -1, 1)])) >= 3)
NOTES.append(f'own columns {int(OWN.sum())}, basin {int(BASIN.sum())}, steep {int(CUT_FACE.sum())}')

# ============================================================== 3. write the terrain columns
ROCK = {k: P('minecraft:' + k) for k in ('stone', 'andesite', 'tuff', 'calcite', 'moss_block', 'cobblestone', 'dirt',
                                         'grass_block[snowy=false]', 'coarse_dirt', 'diorite', 'mossy_cobblestone',
                                         'polished_andesite', 'stone_bricks', 'gravel', 'sand', 'sandstone')}
nbr_min = np.minimum.reduce([np.roll(T, 1, 0), np.roll(T, -1, 0), np.roll(T, 1, 1), np.roll(T, -1, 1)])
nbr_max = np.maximum.reduce([np.roll(T, 1, 0), np.roll(T, -1, 0), np.roll(T, 1, 1), np.roll(T, -1, 1)])
steep = (T - nbr_min) >= 3
flat_top = (nbr_max - T <= 1) & (T - nbr_min <= 2)
streak = C.vnoise(X * 1.0, Z * 1.0, 2.5, 61)
strat_off = np.floor(8 * C.vnoise(X, Z, 23.0, 62)).astype(int)
GRASSY = OWN & ~steep & ~CLEFT & ~POOL
_wm = POOL | CLEFT | rect(FALL_X[0] - 2, 1090, FALL_X[1] + 2, 1103) | (seg_dist(X, Z, STREAM_PTS) <= 1.5) | VPOND
WET_RING = _wm.copy()
for _ in range(3):
    WET_RING = WET_RING | np.roll(WET_RING, 1, 0) | np.roll(WET_RING, -1, 0) | np.roll(WET_RING, 1, 1) | np.roll(WET_RING, -1, 1)
cols = np.argwhere(OWN)
grass_i = ROCK['grass_block[snowy=false]']
for (zi, xi) in cols:
    t = int(T[zi, xi]); g = int(G0[zi, xi]); top_old = int(TOP0[zi, xi])
    x, z = xi + X0, zi + Z0
    ylo = min(min(t, g) - (16 if BASIN[zi, xi] else 3), WL - 8 if WET_RING[zi, xi] else 999)
    yhi = max(top_old, t)
    yi0, yi1 = ylo - Y0, yhi - Y0
    if yi0 < 0:
        yi0 = 0
    ys = np.arange(yi0, min(yi1, NY - 1) + 1) + Y0
    col = w.W[yi0:yi0 + len(ys), zi, xi]
    below = ys <= t
    spire_col = SPIRE[zi, xi]
    # rock mix
    h = np.array([hashf(x, int(y), z, 71) for y in ys])
    mat = np.full(len(ys), ROCK['stone'], np.int32)
    band = ((ys + strat_off[zi, xi]) % 9 == 0) | ((ys + strat_off[zi, xi]) % 23 == 5)
    mat[band & (h < 0.8)] = ROCK['tuff']
    if streak[zi, xi] > 0.62:
        mat[(h < 0.75) & ~band] = ROCK['andesite']
    elif streak[zi, xi] < 0.2:
        mat[(h < 0.35) & ~band] = ROCK['andesite']
    if spire_col:      # pale calcite strata high on the needles
        mat[((ys + strat_off[zi, xi]) % 17 == 3) & (ys > 195) & (h < 0.55)] = ROCK['calcite']
    # surface dressing
    surf = ys == t
    if GRASSY[zi, xi]:
        mat[surf] = grass_i
        mat[(ys < t) & (ys >= t - 3)] = ROCK['dirt']
    elif steep[zi, xi]:
        # moss on some exposed faces of the lower half, more on north-facing ones
        mf = (h < (0.22 if t < 170 else 0.08)) & (ys > t - 14) & (ys <= t) & ((ys % 5) != 0)
        mat[mf] = ROCK['moss_block']
    if POOL[zi, xi] or CLEFT[zi, xi]:
        mat[surf] = ROCK['gravel'] if hashf(x, 0, z, 9) < 0.5 else ROCK['sand']
        mat[(ys < t) & (ys >= t - 2)] = ROCK['stone']
    # cells to change: below/at t -> mat where the old cell is not ground in the dressing band or above the old ground;
    old_cat = w.cat_table()[col]
    newcol = col.copy()
    hollow = (old_cat == CAT_AIR) | (old_cat == CAT_WATER) | (old_cat == CAT_LAVA)
    fill = below & ((ys > g) | (ys >= t - 3) | ((old_cat != CAT_GROUND) & (ys >= t - 14)) | (hollow & WET_RING[zi, xi]))
    newcol[fill] = mat[fill]
    newcol[~below] = AIRI
    w.W[yi0:yi0 + len(ys), zi, xi] = newcol
NOTES.append(f'terrain columns written: {len(cols)}')

# ============================================================== 4. water: pool, fall, spring, stream, village pond
WATER = P('minecraft:water[level=0]')
FALLING = P('minecraft:water[level=8]')
LIPW = P('minecraft:water[level=1]')
for (zi, xi) in np.argwhere(POOL):
    for y in range(POOL_BED + 1, WL + 1):
        w.W[y - Y0, zi, xi] = WATER
    w.W[WL + 1 - Y0:, zi, xi] = AIRI
# spring basin (3 deep) and the lip; the fall column
for (zi, xi) in np.argwhere(BASIN_SPRING):
    for y in range(LIP_Y - 2, LIP_Y + 1):
        w.W[y - Y0, zi, xi] = WATER
    w.W[LIP_Y + 1 - Y0:, zi, xi] = AIRI
for x in range(FALL_X[0], FALL_X[1] + 1):
    w.set(x, LIP_Y, FALL_Z, 'minecraft:water[level=1]')
    for y in range(WL + 1, LIP_Y):
        w.set(x, y, FALL_Z, 'minecraft:water[level=8]')
# stream: 3 wide, water 2 deep (bed WL-2), banks at F; and the village pond
def poly_cells(pts, half):
    m = np.zeros((NZ, NX), bool)
    d = seg_dist(X, Z, pts)
    return d <= half


STREAM = poly_cells(STREAM_PTS, 1.5) & ~POOL
STREAM_ALL = STREAM | VPOND
for (zi, xi) in np.argwhere(STREAM_ALL):
    x, z = xi + X0, zi + Z0
    bed = WL - 2 if not VPOND[zi, xi] else WL - 3
    w.W[bed - Y0, zi, xi] = ROCK['gravel'] if hashf(x, 1, z, 3) < 0.5 else ROCK['sand']
    w.W[bed - 1 - Y0, zi, xi] = ROCK['stone']
    for y in range(bed + 1, WL + 1):
        w.W[y - Y0, zi, xi] = WATER
    w.W[WL + 1 - Y0:F + 6 - Y0, zi, xi] = AIRI
T[STREAM_ALL] = WL - 2
# banks: every neighbour of water at y WL must be solid (no flooding): enforce ground at F next to the stream
WATERM = POOL | STREAM_ALL | BASIN_SPRING
ring = (np.roll(WATERM, 1, 0) | np.roll(WATERM, -1, 0) | np.roll(WATERM, 1, 1) | np.roll(WATERM, -1, 1)) & ~WATERM
NOTES.append(f'water: pool {int(POOL.sum())} cols, fall x {FALL_X} z {FALL_Z} y {WL + 1}..{LIP_Y} ({LIP_Y - WL} high), '
             f'stream {int(STREAM.sum())} cols, village pond {int(VPOND.sum())}')

# ============================================================== 5. structures (palace, tower, houses ...)
STRUCTS = []
SS, CS, SA, CH = ('minecraft:smooth_sandstone', 'minecraft:cut_sandstone', 'minecraft:sandstone', 'minecraft:chiseled_sandstone')
QP = 'minecraft:quartz_pillar[axis=y]'
SW = 'minecraft:sandstone_wall'
LANT = 'minecraft:lantern[hanging=false,waterlogged=false]'
LANTH = 'minecraft:lantern[hanging=true,waterlogged=false]'
CHAIN = 'minecraft:chain[axis=y,waterlogged=false]'


def stair(facing, half='bottom', mat='smooth_sandstone'):
    return f'minecraft:{mat}_stairs[facing={facing},half={half},shape=straight,waterlogged=false]'


def slab(t='bottom', mat='smooth_sandstone'):
    return f'minecraft:{mat}_slab[type={t},waterlogged=false]'


def palace():
    c = {}
    t0 = PALACE_TIERS
    sx1, sx2 = STAIR_X
    for k, (x1, z1, x2, z2, top) in enumerate(t0):
        yf = top - 10                       # floor (deck of the tier below / ground)
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for y in range(yf + 1, top + 1):
                    c[(x, y, z)] = SA
                c[(x, top, z)] = SS
        # facades: front (z2) and sides (x1, x2): 2-deep loggia with a column row on the outer line
        def face(cells_line, outward):
            for i, (x, z) in enumerate(cells_line):
                ox, oz = outward
                inner = [(x - ox * d, z - oz * d) for d in (1, 2)]
                corner = i < 2 or i >= len(cells_line) - 2
                stair_zone = sx1 - 3 <= x <= sx2 + 3 and oz == 1
                if stair_zone:
                    continue
                rel = i
                col = (rel % 4 == 2) or corner
                for y in range(yf + 1, top - 1):
                    if col:
                        if corner:
                            c[(x, y, z)] = SS
                        elif y == yf + 1:
                            c[(x, y, z)] = CH
                        elif y == top - 2:
                            c[(x, y, z)] = CH
                        else:
                            c[(x, y, z)] = QP
                    else:
                        c[(x, y, z)] = 'minecraft:air'
                    if not corner:
                        c[inner[0][0], y, inner[0][1]] = 'minecraft:air'
                        # back wall: cut sandstone, alcoves every 8
                        bw = inner[1]
                        alc = (rel % 8 == 4) and y <= yf + 4
                        c[(bw[0], y, bw[1])] = 'minecraft:air' if alc else CS
                        if alc:
                            c[(bw[0] - ox, y, bw[1] - oz)] = CS
                c[(x, top - 1, z)] = CH if rel % 4 == 2 else CS          # frieze
                c[(x, top, z)] = SS
                if not corner:
                    c[(inner[0][0], top - 1, inner[0][1])] = CS
                    c[(x, yf, z)] = SS if k > 0 or True else SS        # loggia floor
                    c[(inner[0][0], yf, inner[0][1])] = SS
                    if rel % 8 == 4:
                        c[(inner[1][0], yf, inner[1][1])] = SS
                        # hanging lantern on a chain in the alcove
                        c[(inner[1][0], yf + 4, inner[1][1])] = CHAIN
                        c[(inner[1][0], yf + 3, inner[1][1])] = LANTH
        face([(x, z2) for x in range(x1, x2 + 1)], (0, 1))
        face([(x1, z) for z in range(z2, z1 - 1, -1)], (-1, 0))
        face([(x2, z) for z in range(z2, z1 - 1, -1)], (1, 0))
        # balustrade on the exposed deck edge (front and sides) with lantern posts every 8
        if k < 3:
            nx1, nz1, nx2, nz2, _ = t0[k + 1]
        edge = [(x, z2) for x in range(x1, x2 + 1)] + [(x1, z) for z in range(z1, z2)] + [(x2, z) for z in range(z1, z2)]
        for i, (x, z) in enumerate(edge):
            if sx1 - 2 <= x <= sx2 + 2 and z == z2:
                continue
            c[(x, top + 1, z)] = SW
            if (x - x1) % 8 == 0 and z == z2 or (z - z1) % 10 == 0 and z != z2:
                c[(x, top + 2, z)] = LANT
        # rear wall (faces the pool): plain with a band
        for x in range(x1, x2 + 1):
            c[(x, top - 1, z1)] = CS
    # central stair with flanking parapets and lantern posts
    for z in range(STAIR_Z[0], STAIR_Z[1] + 1):
        y = F + (1222 - z)
        for x in range(sx1 - 2, sx2 + 3):
            for yy in range(F + 1, y):
                c[(x, yy, z)] = SA
            for yy in range(y + 1, y + 5):
                if sx1 <= x <= sx2:
                    c[(x, yy, z)] = 'minecraft:air'
            if sx1 <= x <= sx2:
                c[(x, y, z)] = stair('north')
            else:
                c[(x, y, z)] = CS
                if x in (sx1 - 1, sx2 + 1):
                    c[(x, y + 1, z)] = SW
                    if (1222 - z) % 8 == 1:
                        c[(x, y + 2, z)] = SW
                        c[(x, y + 3, z)] = LANT
                else:
                    c[(x, y + 1, z)] = SS
    # the stair foot: a 3-step apron and two lantern posts
    for x in range(sx1 - 2, sx2 + 3):
        c[(x, F, 1222)] = SS
        c[(x, F, 1223)] = SS
    for x in (sx1 - 3, sx2 + 3):
        c[(x, F + 1, 1222)] = SW; c[(x, F + 2, 1222)] = SW; c[(x, F + 3, 1222)] = LANT
    # top hall (Carrion's great hall)
    hx1, hz1, hx2, hz2 = HALL
    yb = PALACE_TIERS[3][4]                  # deck top 108
    for x in range(hx1, hx2 + 1):
        for z in range(hz1, hz2 + 1):
            c[(x, yb + 1, z)] = SS          # stylobate
            for y in range(yb + 2, yb + 11):
                c[(x, y, z)] = 'minecraft:air'
            c[(x, yb + 11, z)] = CS          # architrave / ceiling
            c[(x, yb + 12, z)] = SS
    for x in range(hx1, hx2 + 1):
        c[(x, yb + 1, hz2 + 1)] = stair('north')
    # peristyle columns every 3
    for x in range(hx1, hx2 + 1, 3):
        for z in (hz1, hz2):
            c[(x, yb + 2, z)] = CH; c[(x, yb + 10, z)] = CH
            for y in range(yb + 3, yb + 10):
                c[(x, y, z)] = QP
    for z in range(hz1, hz2 + 1, 3):
        for x in (hx1, hx2):
            c[(x, yb + 2, z)] = CH; c[(x, yb + 10, z)] = CH
            for y in range(yb + 3, yb + 10):
                c[(x, y, z)] = QP
    # cella walls inset 3, front portal 7 wide x 6 high, slit windows
    cx1, cz1, cx2, cz2 = hx1 + 3, hz1 + 3, hx2 - 3, hz2 - 3
    for x in range(cx1, cx2 + 1):
        for z in (cz1, cz2):
            for y in range(yb + 2, yb + 11):
                c[(x, y, z)] = CS
    for z in range(cz1, cz2 + 1):
        for x in (cx1, cx2):
            for y in range(yb + 2, yb + 11):
                c[(x, y, z)] = CS
            if (z - cz1) % 4 == 2:
                for y in (yb + 5, yb + 6, yb + 7):
                    c[(x, y, z)] = 'minecraft:air'
    for x in range(AX - 3, AX + 4):
        for y in range(yb + 2, yb + 8):
            c[(x, y, cz2)] = 'minecraft:air'
    for x in (AX - 4, AX + 4):
        for y in range(yb + 2, yb + 9):
            c[(x, y, cz2)] = CH
    for x in range(AX - 4, AX + 5):
        c[(x, yb + 8, cz2)] = CH
    # interior: carpet aisle, dais and throne, banners, lanterns on chains
    for z in range(cz1 + 1, cz2):
        for x in (AX - 1, AX, AX + 1):
            c[(x, yb + 2, z)] = 'minecraft:yellow_carpet'
    for x in range(AX - 4, AX + 5):
        for z in (cz1 + 1, cz1 + 2):
            c[(x, yb + 2, z)] = SS
            if z == cz1 + 2:
                c[(x, yb + 2, z)] = stair('north', mat='smooth_sandstone') if abs(x - AX) <= 1 else SS
    c[(AX, yb + 3, cz1 + 1)] = stair('north', mat='quartz')
    c[(AX - 1, yb + 3, cz1 + 1)] = 'minecraft:gold_block'
    c[(AX + 1, yb + 3, cz1 + 1)] = 'minecraft:gold_block'
    for x in (AX - 6, AX + 6):
        c[(x, yb + 7, cz1 + 1)] = 'minecraft:yellow_wall_banner[facing=south]'
    for (x, z) in ((AX - 5, cz1 + 5), (AX + 5, cz1 + 5), (AX - 5, cz2 - 4), (AX + 5, cz2 - 4)):
        c[(x, yb + 10, z)] = CHAIN; c[(x, yb + 9, z)] = CHAIN; c[(x, yb + 8, z)] = LANTH
    # stepped roof: 3 terraces over the hall + crown
    for k in range(3):
        y = yb + 13 + 2 * k
        for x in range(hx1 + 3 * (k + 1), hx2 - 3 * (k + 1) + 1):
            for z in range(hz1 + 3 * (k + 1), hz2 - 3 * (k + 1) + 1):
                c[(x, y, z)] = CS
                c[(x, y + 1, z)] = SS
    for x in range(hx1, hx2 + 1):
        for z in (hz1, hz2):
            c[(x, yb + 13, z)] = SW if (x - hx1) % 3 else SW
    for z in range(hz1, hz2 + 1):
        for x in (hx1, hx2):
            c[(x, yb + 13, z)] = SW
    yt = yb + 19
    c[(AX, yt, (hz1 + hz2) // 2)] = CH
    c[(AX, yt + 1, (hz1 + hz2) // 2)] = CH
    c[(AX, yt + 2, (hz1 + hz2) // 2)] = LANT
    for (x, z) in ((hx1, hz2), (hx2, hz2), (hx1, hz1), (hx2, hz1)):
        c[(x, yb + 14, z)] = LANT
    return c


def tower():
    c = {}
    x1, z1, x2, z2 = TOWER
    ytop = 146
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    for y in range(F + 1, ytop + 1):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = x in (x1, x2) or z in (z1, z2)
                corner = x in (x1, x2) and z in (z1, z2)
                if edge:
                    c[(x, y, z)] = SS if corner else (CH if (y - F) % 12 == 0 else CS)
                else:
                    c[(x, y, z)] = 'minecraft:air'
        # slit windows every 12 on each face
        if (y - F) % 12 in (6, 7) and y < ytop - 4:
            for (x, z) in ((cx, z1), (cx, z2), (x1, cz), (x2, cz)):
                c[(x, y, z)] = 'minecraft:air'
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            c[(x, F, z)] = SS
    # floors every 12 with a ladder hole; ladder on the north inner wall; a lantern on each floor
    for fy in range(F + 12, ytop, 12):
        for x in range(x1 + 1, x2):
            for z in range(z1 + 1, z2):
                c[(x, fy, z)] = SS
        c[(cx, fy, z1 + 1)] = 'minecraft:air'
        c[(x2 - 1, fy + 1, z2 - 1)] = LANT
    for y in range(F + 1, ytop + 2):
        c[(cx, y, z1 + 1)] = 'minecraft:ladder[facing=south,waterlogged=false]'
    c[(x1 + 1, F + 1, z2 - 1)] = LANT
    # door (south face)
    c[(cx, F + 1, z2)] = 'minecraft:birch_door[facing=north,half=lower,hinge=left,open=false,powered=false]'
    c[(cx, F + 2, z2)] = 'minecraft:birch_door[facing=north,half=upper,hinge=left,open=false,powered=false]'
    c[(cx, F + 3, z2)] = CH
    # top: floor, open belvedere with corner piers, railing, stepped cap and a lantern on top
    yb = ytop + 1
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            c[(x, yb, z)] = SS
    c[(cx, yb, z1 + 1)] = 'minecraft:air'
    c[(cx, yb + 1, z1 + 1)] = 'minecraft:air'
    for y in range(yb + 1, yb + 5):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                corner = x in (x1, x2) and z in (z1, z2)
                c[(x, y, z)] = QP if corner else 'minecraft:air'
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x in (x1, x2) or z in (z1, z2)) and not (x in (x1, x2) and z in (z1, z2)):
                c[(x, yb + 1, z)] = SW
    c[(cx, yb + 1, z1 + 1)] = 'minecraft:air'
    for k in range(4):
        y = yb + 5 + k
        for x in range(x1 + k, x2 - k + 1):
            for z in range(z1 + k, z2 - k + 1):
                c[(x, y, z)] = SS if k < 3 else CH
    c[(cx, yb + 9, cz)] = CH
    c[(cx, yb + 10, cz)] = LANT
    c[(cx, yb + 4, cz)] = CHAIN
    c[(cx, yb + 3, cz)] = LANTH
    return c


PALC = palace()
TOWC = tower()
STRUCTS.append(dict(name='palace (laura_v3 terraces + great hall)', origin=[1295, F, 1150], cells=PALC))
STRUCTS.append(dict(name='west tower', origin=[TOWER[0], F, TOWER[1]], cells=TOWC))
RESERVED = rect(1284, 1127, 1394, 1222).copy()     # basin (palace + forecourt)
RESERVED |= STREAM_ALL | POOL | EUR_LOCK | KEPT_HOUSES
RESERVED |= rect(ROAD_AX[0] - 1, ROAD_Z[0], ROAD_AX[1] + 1, ROAD_Z[1])

# forecourt paving (sandstone) between the stair foot and tier 1, around the stair apron
PAVE = {}
for x in range(1296, 1385):
    for z in range(1213, 1222):
        r = hashf(x, 0, z, 81)
        if WATERM[z - Z0, x - X0] or STREAM_ALL[z - Z0, x - X0]:
            continue
        if abs(x - AX) <= 14 or r < 0.25:
            PAVE[(x, F, z)] = SS if r < 0.45 else (CS if r < 0.7 else ('minecraft:sandstone' if r < 0.9 else 'minecraft:smooth_sandstone'))
# walkway round the palace (2 wide, sandstone) along the pool and the stream
for x in range(1293, 1388):
    for z in (1147, 1148, 1149):
        if not WATERM[z - Z0, x - X0]:
            PAVE[(x, F, z)] = SS if hashf(x, 0, z, 82) < 0.6 else CS
for z in range(1147, 1213):
    for x in (1386, 1387, 1293, 1294):
        if not WATERM[z - Z0, x - X0]:
            PAVE[(x, F, z)] = SS if hashf(x, 0, z, 83) < 0.6 else CS

# ============================================================== 6. the road
ROADC = {}


def road_mix(x, y, z):
    r = hashf(x, y, z, 91)
    if r < 0.42:
        return 'minecraft:sand'
    if r < 0.70:
        return 'minecraft:dirt_path'
    if r < 0.84:
        return 'minecraft:gravel'
    if r < 0.94:
        return 'minecraft:coarse_dirt'
    return 'minecraft:smooth_sandstone'


for z in range(ROAD_Z[0], ROAD_Z[1] + 1):
    y = F if z <= 1268 else prof.get(z, F)
    for x in range(ROAD_AX[0] - 1, ROAD_AX[1] + 2):
        if EUR_LOCK[z - Z0, x - X0] and z > 1262:
            continue
        edge = x in (ROAD_AX[0] - 1, ROAD_AX[1] + 1)
        if edge and hashf(x, 1, z, 92) < 0.5:
            continue
        ROADC[(x, y, z)] = road_mix(x, y, z)
        ROADC[(x, y - 1, z)] = 'minecraft:dirt'
        T[z - Z0, x - X0] = y
# lantern posts every 14 blocks along both sides (sandstone wall post + lantern)
LAMPS = []
for z in range(1228, ROAD_Z[1] + 1, 14):
    for x in (ROAD_AX[0] - 2, ROAD_AX[1] + 2):
        y = F if z <= 1268 else prof.get(z, F)
        if EUR_LOCK[z - Z0, x - X0] or STREAM_ALL[z - Z0, x - X0]:
            continue
        LAMPS.append((x, y + 1, z))
        ROADC[(x, y + 1, z)] = SW; ROADC[(x, y + 2, z)] = SW; ROADC[(x, y + 3, z)] = LANT
NOTES.append(f'road x {ROAD_AX} z {ROAD_Z}: {len([k for k in ROADC if k[1] <= F + 6])} surface cells, {len(LAMPS)} lantern posts')

# ============================================================== 7. houses along the road (moved v2 templates)
from kit import all_templates, rotate
TP = all_templates()
DIRS = ['north', 'east', 'south', 'west']
VEC = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}


def front_of(name):
    if name.startswith('iberian'):
        return 'south'
    if name.startswith('corner_med') or 'leatherworker' in name:
        return 'north'
    if name.startswith('regular_med'):
        return 'east'
    if name.startswith('kit_'):
        return TP[name]['doors'][0][3]
    return 'south'


def oriented(name, want):
    t = TP[name]
    turns = (DIRS.index(want) - DIRS.index(front_of(name))) % 4
    r = rotate(t, turns) if turns else dict(t)
    return dict(r, front=want)


def front_door(t):
    ww, hh, ll = t['size']
    fx, fz = VEC[t['front']]
    best = None
    for (x, y, z, f) in t['doors']:
        if y != 1:
            continue
        sc = x * fx + z * fz
        if best is None or sc > best[0]:
            best = (sc, (x, y, z))
    if best:
        return best[1]
    cx, cz = (ww - 1) // 2, (ll - 1) // 2
    return (cx + fx * (ww // 2) if fx else cx, 1, cz + fz * (ll // 2) if fz else cz)


moved = [s for s in w.v2_moved if not s['name'].startswith('market')]
queue = []
for s in moved:
    tname = s['name'].split(':', 1)[1]
    if tname in TP:
        queue.append(tname)
# the warriors' hall first (east side near the stair), then larger houses first
queue.sort(key=lambda n: (n != 'iberian_temple_1', -max(TP[n]['size'][0], TP[n]['size'][2])))
HOUSES = []
PLACED = []
HOUSE_PADS = []


def free(x1, z1, x2, z2, m=1):
    if x1 - m < X0 or z1 - m < Z0 or x2 + m >= X0 + NX or z2 + m >= Z0 + NZ:
        return False
    sub = RESERVED[z1 - m - Z0:z2 + m - Z0 + 1, x1 - m - X0:x2 + m - X0 + 1]
    lk = LOCK[z1 - m - Z0:z2 + m - Z0 + 1, x1 - m - X0:x2 + m - X0 + 1]
    wet = NEAR_WET[z1 - Z0:z2 - Z0 + 1, x1 - X0:x2 - X0 + 1]
    return not sub.any() and not lk.any() and not wet.any()


def place_house(name, x1, z1, want, pad_y):
    t = oriented(name, want)
    ww, hh, ll = t['size']
    x2, z2 = x1 + ww - 1, z1 + ll - 1
    cells = {}
    for (x, y, z), s in t['blocks'].items():
        if y == 0 and s.endswith(':air'):
            continue
        cells[(x1 + x, pad_y + y, z1 + z)] = s
    d = front_door(t)
    door = (x1 + d[0], pad_y + 1, z1 + d[2])
    RESERVED[z1 - 1 - Z0:z2 + 2 - Z0, x1 - 1 - X0:x2 + 2 - X0] = True
    HOUSE_PADS.append((x1 - 1, z1 - 1, x2 + 1, z2 + 1, pad_y))
    STRUCTS.append(dict(name='house:' + name, origin=[x1, pad_y, z1], size=[ww, hh, ll], cells=cells, door=list(door),
                        front=want))
    PLACED.append(dict(name=name, origin=[x1, pad_y, z1], size=[ww, hh, ll], front=want, door=list(door)))
    return door


def road_y(z):
    return F if z <= 1268 else prof.get(z, F)


DOORPATH = {}
# road cells a door path may end on: our road, eurazania_road (its locked centre band)
ROADM = rect(ROAD_AX[0] - 1, ROAD_Z[0], ROAD_AX[1] + 1, ROAD_Z[1]) | (road_d <= 2.5)
HOUSE_AREA = rect(1298, 1224, 1398, 1304)
# fields and orchards claim their rectangles before the houses
FIELD_RECTS = [(1311, 1302, 1332, 1336, 'field', 1), (1347, 1304, 1357, 1336, 'field', 0), (1310, 1339, 1334, 1360, 'orchard', 0),
               (1347, 1338, 1356, 1352, 'field', 2), (1371, 1225, 1393, 1250, 'orchard', 0)]
for (x1, z1, x2, z2, kind, sd) in FIELD_RECTS:
    RESERVED_F = rect(x1, z1, x2, z2)
CLAIM = np.zeros((NZ, NX), bool)
for (x1, z1, x2, z2, kind, sd) in FIELD_RECTS:
    CLAIM |= rect(x1, z1, x2, z2)


def surface_y(x, z):
    if ROAD_AX[0] - 1 <= x <= ROAD_AX[1] + 1 and ROAD_Z[0] <= z <= ROAD_Z[1]:
        return road_y(z)
    return int(G0[z - Z0, x - X0])


OCC = {}


def occ_build():
    bl = RESERVED | LOCK | CLAIM | NEAR_WET | ~HOUSE_AREA
    g = bl | np.roll(bl, 1, 0) | np.roll(bl, -1, 0) | np.roll(bl, 1, 1) | np.roll(bl, -1, 1)
    g = g | np.roll(np.roll(bl, 1, 0), 1, 1) | np.roll(np.roll(bl, -1, 0), -1, 1) | np.roll(np.roll(bl, 1, 0), -1, 1) | np.roll(np.roll(bl, -1, 0), 1, 1)
    OCC['I'] = np.pad(g.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def blocked(x1, z1, x2, z2):
    I = OCC['I']
    a, b, c, d = z1 - Z0, z2 - Z0 + 1, x1 - X0, x2 - X0 + 1
    return I[b, d] - I[a, d] - I[b, c] + I[a, c] > 0


def try_house(name, x1, z1, want):
    t = OTS[(name, want)]
    ww, hh, ll = t['size']
    x2, z2 = x1 + ww - 1, z1 + ll - 1
    if blocked(x1, z1, x2, z2):
        return None
    d = front_door(t)
    fx, fz = VEC[want]
    door = (x1 + d[0], z1 + d[2])
    x, z = door[0] + fx, door[1] + fz
    path = []
    for k in range(14):
        if not (X0 <= x < X0 + NX and Z0 <= z < Z0 + NZ):
            return None
        if ROADM[z - Z0, x - X0]:
            break
        if RESERVED[z - Z0, x - X0] or LOCK[z - Z0, x - X0] or CLAIM[z - Z0, x - X0]:
            return None
        path.append((x, z))
        x += fx; z += fz
    else:
        return None
    ry = surface_y(x, z)
    gy = [int(G0[zz - Z0, xx - X0]) for xx in range(x1, x2 + 1) for zz in range(z1, z2 + 1)]
    pad = int(round((np.median(gy) + ry) / 2)) if abs(np.median(gy) - ry) > 2 else ry
    if abs(pad - ry) > max(2, len(path) - 1) or abs(pad - np.median(gy)) > 4:
        return None
    # score: near our road and the palace
    sc = abs(x1 + ww / 2 - AX) + 0.5 * abs(z1 - 1230) + 2 * len(path)
    return sc, t, pad, path, (x, z)


OTS = {}


def place_houses():
    for name in set(queue):
        for want in DIRS:
            OTS[(name, want)] = oriented(name, want)
    while queue:
        occ_build()
        best = None
        for name in list(dict.fromkeys(queue)):
            for want in DIRS:
                t = OTS[(name, want)]
                ww, hh, ll = t['size']
                for z1 in range(1224, 1302 - ll + 1, 2):
                    for x1 in range(1298, 1395 - ww + 1, 2):
                        r = try_house(name, x1, z1, want)
                        if r and (best is None or r[0] < best[0]):
                            best = (r[0], name, x1, z1, want, r)
        if best is None:
            break
        _, name, x1, z1, want, (sc, t, pad, path, end) = best
        door = place_house(name, x1, z1, want, pad)
        # door path: 1 wide, ramps from the door threshold level to the road
        n = len(path)
        ry = surface_y(*end)
        for i, (x, z) in enumerate(path):
            y = int(round(pad + (ry - pad) * (i + 1) / (n + 1)))
            DOORPATH[(x, y, z)] = E2.trail_mix(x, y, z)
            for yy in range(y + 1, y + 4):
                DOORPATH.setdefault((x, yy, z), 'minecraft:air')
            HOUSE_PADS.append((x, z, x, z, y))
            RESERVED[z - Z0, x - X0] = True
        queue.remove(name)


place_houses()
NOTES.append(f'houses placed: {len(PLACED)}; not placed: {queue}')
UNPLACED = list(queue)

# ============================================================== 8. fields, orchards, hedgerows, training yard
FIELDC = {}
CROPS = ['minecraft:wheat[age=7]', 'minecraft:carrots[age=7]', 'minecraft:potatoes[age=7]', 'minecraft:beetroots[age=3]']
FIELDS = []


def field(x1, z1, x2, z2, crop_seed):
    """crop plots 9 wide with a water row in the middle, hedgerow round it (oak leaves, an oak every ~12)"""
    if not free(x1, z1, x2, z2, 0):
        return False
    yv = []
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            yv.append(int(T[z - Z0, x - X0]))
    y = int(round(np.median(yv)))
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            if edge:
                FIELDC[(x, y, z)] = 'minecraft:grass_block[snowy=false]'
                if hashf(x, 0, z, 101) < 0.8:
                    FIELDC[(x, y + 1, z)] = 'minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]'
                continue
            plot = (x - x1 - 1) // 9
            col = (x - x1 - 1) % 9
            crop = CROPS[(plot + crop_seed) % 4]
            if col == 4:
                FIELDC[(x, y, z)] = 'minecraft:water[level=0]'
                FIELDC[(x, y - 1, z)] = 'minecraft:dirt'
                FIELDC[(x, y + 1, z)] = 'minecraft:air'
            else:
                FIELDC[(x, y, z)] = 'minecraft:farmland[moisture=7]'
                FIELDC[(x, y + 1, z)] = crop
            FIELDC[(x, y - 1, z)] = 'minecraft:dirt'
    # gates in the hedge on the road side
    RESERVED[z1 - Z0:z2 - Z0 + 1, x1 - X0:x2 - X0 + 1] = True
    HOUSE_PADS.append((x1, z1, x2, z2, y))
    FIELDS.append((x1, z1, x2, z2, y))
    return True


def orchard(x1, z1, x2, z2):
    if not free(x1, z1, x2, z2, 0):
        return False
    ys = [int(T[z - Z0, x - X0]) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
    y = int(round(np.median(ys)))
    HOUSE_PADS.append((x1, z1, x2, z2, y))
    RESERVED[z1 - Z0:z2 - Z0 + 1, x1 - X0:x2 - X0 + 1] = True
    n = 0
    for x in range(x1 + 2, x2 - 1, 5):
        for z in range(z1 + 2, z2 - 1, 5):
            fruit_tree(x, y, z, FIELDC)
            n += 1
    for x in range(x1, x2 + 1):
        for z in (z1, z2):
            if hashf(x, 3, z, 7) < 0.75:
                FIELDC[(x, y + 1, z)] = 'minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]'
    FIELDS.append((x1, z1, x2, z2, y))
    return n


def fruit_tree(x, y, z, out):
    out[(x, y, z)] = 'minecraft:grass_block[snowy=false]'
    for k in range(1, 4):
        out[(x, y + k, z)] = 'minecraft:oak_log[axis=y]'
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in (3, 4, 5):
                if abs(dx) + abs(dz) + (dy == 5) * 2 <= 3 and (dx, dz) != (0, 0) or (dx, dz) == (0, 0) and dy >= 4:
                    leaf = 'minecraft:flowering_azalea_leaves' if hashf(x + dx, y + dy, z + dz, 5) < 0.35 else 'minecraft:oak_leaves'
                    out.setdefault((x + dx, y + dy, z + dz), leaf + '[distance=1,persistent=true,waterlogged=false]')


for (x1, z1, x2, z2, kind, sd) in FIELD_RECTS:
    ok = field(x1, z1, x2, z2, sd) if kind == 'field' else orchard(x1, z1, x2, z2)
    if not ok:
        NOTES.append(f'{kind} {(x1, z1, x2, z2)} not free')
NOTES.append(f'fields/orchards placed: {FIELDS}')

# ============================================================== 9. pads for houses / fields; terrain around them
for (x1, z1, x2, z2, y) in HOUSE_PADS:
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            zi, xi = z - Z0, x - X0
            if LOCK[zi, xi] or WATERM[zi, xi] or STREAM_ALL[zi, xi]:
                continue
            g = int(T[zi, xi])
            # column to y: grass top, dirt under, air above
            for yy in range(min(g, y) - 2, y):
                w.set(x, yy, z, 'minecraft:dirt')
            w.set(x, y, z, 'minecraft:grass_block[snowy=false]')
            for yy in range(y + 1, max(g, int(TOP0[zi, xi])) + 1):
                w.set(x, yy, z, 'minecraft:air')
            T[zi, xi] = y

# ============================================================== 10. trees: fell the disturbed ones, plant forest
def fell_trees(disturbed):
    """fell every tree with a log in a disturbed column (26-connected logs), decay leaves left > 6 from a log"""
    cat = w.cat_table()
    Cw = cat[w.W]
    logs = Cw == CAT_LOG
    seeds = logs & disturbed[None]
    fel = seeds.copy()
    for it in range(60):
        g = fel.copy()
        g[1:] |= fel[:-1]; g[:-1] |= fel[1:]
        g2 = g.copy()
        g2[:, 1:] |= g[:, :-1]; g2[:, :-1] |= g[:, 1:]
        g3 = g2.copy()
        g3[:, :, 1:] |= g2[:, :, :-1]; g3[:, :, :-1] |= g2[:, :, 1:]
        new = g3 & logs
        if (new == fel).all():
            break
        fel = new
    pers = np.array(['persistent=true' in s for s in w.pal])
    leaves = (Cw == CAT_LEAF) & ~pers[w.W]
    remaining = logs & ~fel

    def ldist(src):
        d = np.where(src, 0, 99).astype(np.int8)
        cur = src.copy()
        reach = src.copy()
        for k in range(1, 7):
            n = np.zeros_like(cur)
            n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]
            n[:, :, 1:] |= cur[:, :, :-1]; n[:, :, :-1] |= cur[:, :, 1:]
            cur = n & leaves & ~reach
            reach |= cur
        return reach
    before = ldist(logs)
    after = ldist(remaining)
    decay = leaves & before & ~after
    w.W[fel] = AIRI
    w.W[decay] = AIRI
    # vines / cocoa next to removed blocks
    vines = Cw == CAT_VINE
    rem = fel | decay
    nb = np.zeros_like(rem)
    nb[:, 1:] |= rem[:, :-1]; nb[:, :-1] |= rem[:, 1:]; nb[:, :, 1:] |= rem[:, :, :-1]; nb[:, :, :-1] |= rem[:, :, 1:]
    nb[:-1] |= rem[1:]
    hit = nb & vines
    for k in range(40):
        down = np.zeros_like(hit); down[:-1] = hit[1:]
        new = hit | (down & vines)
        if (new == hit).all():
            break
        hit = new
    w.W[hit] = AIRI
    return int(fel.sum()), int(decay.sum()), int(hit.sum())


changed_cols = np.zeros((NZ, NX), bool)
changed_cols |= OWN & ((T != G0) | SPIRE)
for (x1, z1, x2, z2, y) in HOUSE_PADS:
    changed_cols |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
changed_cols |= rect(1280, 1125, 1398, 1226) | rect(ROAD_AX[0] - 3, ROAD_Z[0], ROAD_AX[1] + 3, ROAD_Z[1])
grow = changed_cols.copy()
for _ in range(2):
    grow = grow | np.roll(grow, 1, 0) | np.roll(grow, -1, 0) | np.roll(grow, 1, 1) | np.roll(grow, -1, 1)
nlog, nleaf, nvine = fell_trees(grow & ~KEPT_HOUSES)
NOTES.append(f'felled: {nlog} log + {nleaf} leaf + {nvine} vine cells')

TREEC = {}
LEAFP = '[distance=1,persistent=true,waterlogged=false]'


def tree_cells(kind, x, y, z, hgt, rnd):
    c = {}
    if kind == 'spruce':
        for k in range(1, hgt + 1):
            c[(x, y + k, z)] = 'minecraft:spruce_log[axis=y]'
        top = y + hgt
        c[(x, top + 1, z)] = 'minecraft:spruce_leaves' + LEAFP
        rad = 0
        for k in range(0, hgt - 2):
            yy = top - k
            rad = min(3, 1 + k // 2) if k % 2 == 0 else max(1, min(3, 1 + k // 2) - 1)
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if (dx, dz) != (0, 0) and abs(dx) + abs(dz) <= rad + (rad > 1):
                        c.setdefault((x + dx, yy, z + dz), 'minecraft:spruce_leaves' + LEAFP)
    elif kind == 'jungle':
        for k in range(1, hgt + 1):
            c[(x, y + k, z)] = 'minecraft:jungle_log[axis=y]'
        top = y + hgt
        for dy, rad in ((-1, 3), (0, 3), (1, 2), (2, 1)):
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if dx * dx + dz * dz <= rad * rad + 1 and (dx, dz, dy) not in ((0, 0, -1), (0, 0, 0)):
                        c.setdefault((x + dx, top + dy, z + dz), 'minecraft:jungle_leaves' + LEAFP)
    else:   # oak
        for k in range(1, hgt + 1):
            c[(x, y + k, z)] = 'minecraft:oak_log[axis=y]'
        top = y + hgt
        for dy, rad in ((-2, 2), (-1, 2), (0, 2), (1, 1)):
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if abs(dx) == rad and abs(dz) == rad and (rnd < 0.5 or dy >= 0):
                        continue
                    if (dx, dz) == (0, 0) and dy <= 0:
                        continue
                    c.setdefault((x + dx, top + dy, z + dz), 'minecraft:oak_leaves' + LEAFP)
    return c


def can_place(c):
    for (x, y, z), s in c.items():
        if not w.inside(x, y, z):
            return False
        zi, xi = z - Z0, x - X0
        if RESERVED[zi, xi] and not MZONE[zi, xi]:
            return False
        if w.W[y - Y0, zi, xi] != AIRI:
            return False
        if (x, y, z) in PALC or (x, y, z) in TOWC or (x, y, z) in TREEC:
            return False
    return True


cand = np.argwhere(GRASSY | (OWN & flat_top & (T > 150)) | (grow & MZONE & ~OWN))
order = np.array([hashf(int(xi), 7, int(zi), 111) for zi, xi in cand])
cand = cand[np.argsort(order)]
taken = np.zeros((NZ, NX), bool)
ntree = {'oak': 0, 'spruce': 0, 'jungle': 0}
for zi, xi in cand:
    x, z = xi + X0, zi + Z0
    t = int(T[zi, xi])
    if RESERVED[zi, xi] and not MZONE[zi, xi]:
        continue
    if BASIN[zi, xi] or CORR[zi, xi] or STREAM_ALL[zi, xi]:
        continue
    if not (OWN[zi, xi] or (grow[zi, xi] and MZONE[zi, xi])):
        continue
    if not w.pal[w.W[t - Y0, zi, xi]].startswith('minecraft:grass_block'):
        continue
    if w.W[t + 1 - Y0, zi, xi] != AIRI:
        continue
    r = hashf(x, 5, z, 113)
    dens = 0.16 if t < 150 else (0.10 if t < 200 else 0.06)
    if r > dens:
        continue
    if taken[max(zi - 2, 0):zi + 3, max(xi - 2, 0):xi + 3].any():
        continue
    r2 = hashf(x, 6, z, 114)
    if t < 120:
        kind = 'jungle' if r2 < 0.35 else ('oak' if r2 < 0.8 else 'spruce')
    elif t < 175:
        kind = 'oak' if r2 < 0.35 else ('spruce' if r2 < 0.8 else 'jungle')
    else:
        kind = 'spruce' if r2 < 0.8 else 'oak'
    hgt = {'oak': 4 + int(r2 * 3), 'spruce': 6 + int(r2 * 6), 'jungle': 7 + int(r2 * 6)}[kind]
    c = tree_cells(kind, x, t, z, hgt, r2)
    if not can_place(c):
        continue
    TREEC.update(c)
    w.set(x, t, z, 'minecraft:dirt')
    taken[zi, xi] = True
    ntree[kind] += 1
NOTES.append(f'trees planted: {ntree}')

# ============================================================== 11. compose everything into W
def put(cells, only_air=False):
    for (x, y, z), s in cells.items():
        if not w.inside(x, y, z):
            continue
        if only_air and w.W[y - Y0, z - Z0, x - X0] != AIRI:
            continue
        w.set(x, y, z, s)


# clear the palace / tower volume above the basin floor first (the terrain pass left air, trees are felled)
put(PAVE)
put(ROADC)
put(DOORPATH)
put(FIELDC)
for s in STRUCTS:
    put(s['cells'])
put(TREEC, only_air=True)

# ============================================================== 12. support pass: plants on nothing, lava exposure
cat = w.cat_table()
Cw = cat[w.W]
nplant = 0
pl = np.argwhere(Cw[1:] == CAT_PLANT)
for (yi, zi, xi) in pl:
    yi += 1
    below = Cw[yi - 1, zi, xi]
    nm = w.pal[w.W[yi, zi, xi]]
    if below in (CAT_AIR, CAT_WATER, CAT_LAVA, CAT_VINE) and 'lily_pad' not in nm:
        if below == CAT_PLANT and ('upper' in nm or 'bamboo' in nm or 'sugar_cane' in nm):
            continue
        w.W[yi, zi, xi] = AIRI
        nplant += 1
# lava next to air or water inside the worked columns -> stone
lav = Cw == CAT_LAVA
nl = 0
if lav.any():
    open_ = (Cw == CAT_AIR) | (Cw == CAT_WATER)
    nb = np.zeros_like(lav)
    nb[1:] |= open_[:-1]; nb[:-1] |= open_[1:]; nb[:, 1:] |= open_[:, :-1]; nb[:, :-1] |= open_[:, 1:]
    nb[:, :, 1:] |= open_[:, :, :-1]; nb[:, :, :-1] |= open_[:, :, 1:]
    fix = lav & nb & grow[None]
    w.W[fix] = ROCK['stone']
    nl = int(fix.sum())
NOTES.append(f'support pass: {nplant} plants removed, {nl} exposed lava cells -> stone')

# floating vegetation (leaves / vines / plants cut loose by the works): flood fill from the ground, drop what is loose
def drop_floating():
    cat = w.cat_table()
    Cw = cat[w.W]
    solid = (Cw != CAT_AIR) & (Cw != CAT_WATER) & (Cw != CAT_LAVA)
    reach = np.zeros_like(solid)
    reach[:6] = solid[:6]
    for it in range(900):
        g = reach.copy()
        g[1:] |= reach[:-1]; g[:-1] |= reach[1:]
        h = g.copy()
        h[:, 1:] |= g[:, :-1]; h[:, :-1] |= g[:, 1:]
        k = h.copy()
        k[:, :, 1:] |= h[:, :, :-1]; k[:, :, :-1] |= h[:, :, 1:]
        new = k & solid
        if (new == reach).all():
            break
        reach = new
    flo = solid & ~reach
    soft = np.isin(Cw, [CAT_LEAF, CAT_VINE, CAT_PLANT, CAT_LOG])
    near = grow.copy()
    for _ in range(6):
        near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
    kill = flo & soft & near[None]
    w.W[kill] = AIRI
    rest = np.argwhere(flo & ~soft & near[None])
    return int(kill.sum()), [(int(x) + X0, int(y) + Y0, int(z) + Z0, w.pal[w.W[y, z, x]]) for y, z, x in rest[:20]]


nk, rest = drop_floating()
NOTES.append(f'floating vegetation dropped: {nk}; other loose cells near the works: {len(rest)} {rest[:6]}')

# ============================================================== 13. diff vs live
diff = np.argwhere(w.W != w.LIVE)
edits = {}
for (yi, zi, xi) in diff:
    s = w.pal[w.W[yi, zi, xi]]
    o = w.pal[w.LIVE[yi, zi, xi]]
    if s.split('[')[0] == o.split('[')[0] and s.split('[')[0] in E2.AIRS:
        continue
    edits[(int(xi) + X0, int(yi) + Y0, int(zi) + Z0)] = s
NOTES.append(f'edits: {len(edits)} cells')
for n in NOTES:
    print(n)
save_pkl(dict(edits=edits, structs=[dict(s) for s in STRUCTS], notes=NOTES, placed=PLACED, unplaced=UNPLACED,
              fields=FIELDS, lamps=LAMPS, T=T, G0=G0, x0=X0, z0=Z0, spires=spires, prof=prof,
              road=dict(x=ROAD_AX, z=ROAD_Z), stream=STREAM_PTS, fall=dict(x=FALL_X, z=FALL_Z, top=LIP_Y, bottom=WL + 1)),
         'plan3.pkl')
np.save(HERE + 'W3.npy', w.W)
json.dump(w.pal, open(HERE + 'W3_pal.json', 'w'))
