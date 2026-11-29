"""lubelius_v2 generator (25/11/2026): the Holy Capital of Lubelius (神聖法皇国ルベリオス) as a walled great-power city
at the foot of the Sacred Mountain, around the existing church precinct (receipt lubelius, kept unchanged).

Our interpretation of the anime establishing shot (owner reference) + LN vol. 6: an oval outer ring wall (calcite /
diorite, stone-brick footing, round towers with orange-terracotta cone roofs) whose east front is the existing Church
HQ + Holy Gate; an inner ring wall round the central plaza (Towns and Towers Iberian meeting point = fountain); a 5-wide
central avenue on the precinct axis (z -790) from the Holy Temple's west gate to the West Gate, which faces the Sacred
Mountain; a 5-wide cross street to the South Gate; ring streets inside both walls; houses with terracotta roofs packed
along every street (Towns and Towers Mediterranean + Iberian, laura_v2 templates); the north postern where the
precinct's road meets sacred_mountain_trail; gate roads (3 wide) to sacred_mountain_trail and blumund_englassia_lubelius;
Tensura dwarf-village field plots south of the walls. Lanterns on posts / chains only.

Reads before_blocks.npz (readall.py), writes plan.pkl {edits, structs, placed, streets, ...} and plan_top.png.
Nothing is sent to the server (apply.py does that).   python world/build/programs/lubelius_v2/gen.py
"""
import sys, math, json, random
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
import numpy as np
import engine as E
from engine import Site, hashf, masonry, paving, trail_mix, CAT_GROUND, CAT_BUILT
from kit import all_templates, rotate
import gen2 as LG2
import lb
from lb import save_pkl
from PIL import Image, ImageDraw

S = Site('../lubelius_v2/before_blocks.npz')
TP = all_templates()
X, Z = S.coords()
rng = random.Random(20261125)
AIR = 'minecraft:air'


def M():
    return S.mask()


def rect(x1, z1, x2, z2):
    m = M()
    m[max(z1 - S.z0, 0):max(z2 - S.z0 + 1, 0), max(x1 - S.x0, 0):max(x2 - S.x0 + 1, 0)] = True
    return m


def inb(x, z):
    return S.x0 <= x < S.x0 + S.NX and S.z0 <= z < S.z0 + S.NZ


# ------------------------------------------------------------------ the existing precinct (kept, locked)
C3 = S.C3
built3 = (C3 == CAT_BUILT)
builtcol = built3.any(0)
PREC_BOX = (-3818, -860, -3660, -715)
prec = builtcol & rect(*PREC_BOX)
# the precinct's own paved links (road_west, east road): surface cells that are not natural ground
topn = np.array([[S.pal[S.A[S.G[zi, xi] - S.y0, zi, xi]].split('[')[0] for xi in range(S.NX)] for zi in range(S.NZ)], dtype=object)
ROADB = ('minecraft:dirt_path', 'minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:cobblestone', 'minecraft:stone_bricks',
         'minecraft:polished_andesite', 'minecraft:andesite', 'minecraft:smooth_stone', 'minecraft:cobblestone_slab', 'minecraft:calcite',
         'minecraft:quartz_block', 'minecraft:smooth_quartz', 'minecraft:polished_diorite', 'minecraft:stone_brick_slab')
pathy = np.isin(topn, ROADB)
# the precinct's paved links (road_west, east road): the top solid block of the column is paving and nothing stands on it
ys_ = np.arange(S.NY)[:, None, None]
solid3 = ~np.isin(C3, [E.CAT_AIR, E.CAT_PLANT, E.CAT_VINE, E.CAT_WATER])
topy = np.where(solid3.any(0), np.where(solid3, ys_, -1).max(0), 0)
topb = np.array([[S.pal[S.A[topy[zi, xi], zi, xi]].split('[')[0] for xi in range(S.NX)] for zi in range(S.NZ)], dtype=object)
road_top = np.isin(topb, ROADB) & (np.abs(topy + S.y0 - S.G) <= 1)
prec_roads = road_top & rect(*PREC_BOX)
prec = prec & ~prec_roads
prec_lock = E.np.zeros_like(prec)
pz, px_ = np.nonzero(prec)
for dz in range(-2, 3):
    for dx in range(-2, 3):
        prec_lock[np.clip(pz + dz, 0, S.NZ - 1), np.clip(px_ + dx, 0, S.NX - 1)] = True
S.lock |= prec_lock | prec_roads
S.reserved |= prec_lock | prec_roads
# sacred_mountain_trail and blumund_englassia_lubelius stay as they are (locked where their surface is)
ROADS = {r['id']: r for r in json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']}


def seg_dist(px, pz, pts):
    best = np.full(np.shape(px), 1e9)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz or 1e-9
        t = np.clip(((px - ax) * dx + (pz - az) * dz) / L2, 0, 1)
        best = np.minimum(best, np.hypot(px - (ax + t * dx), pz - (az + t * dz)))
    return best


net_lock = M()
for rid in ('sacred_mountain_trail', 'blumund_englassia_lubelius'):
    pts = [(p[0], p[1]) for p in ROADS[rid]['points'] if S.x0 - 5 <= p[0] <= S.x0 + S.NX + 5 and S.z0 - 5 <= p[1] <= S.z0 + S.NZ + 5]
    if len(pts) > 1:
        d = seg_dist(X, Z, pts)
        net_lock |= (d <= 2.5) | ((d <= 4) & pathy)
S.lock |= net_lock
S.reserved |= net_lock

# ------------------------------------------------------------------ outer ring wall (closed Catmull-Rom loop)
OUTER = [(-3702, -817), (-3740, -836), (-3800, -845), (-3870, -847), (-3940, -840), (-3990, -822), (-4020, -795),
         (-4024, -760), (-4005, -710), (-3965, -670), (-3905, -645), (-3850, -638), (-3790, -645), (-3740, -668),
         (-3708, -700), (-3693, -735), (-3688, -765)]
OPEN_LAST = True            # the closing segment (-3688,-765) -> (-3702,-817) is the precinct front (not built)
INNER_C, INNER_R = (-3900, -772), (68, 44)


def catmull_loop(ctrl, step=0.25, closed=True):
    P = list(ctrl)
    n = len(P)
    out, seg = [], []
    rng_ = range(n) if closed else range(n - 1)
    for k in rng_:
        p0, p1, p2, p3 = (np.array(P[(k + d) % n], float) for d in (-1, 0, 1, 2))
        L_ = np.hypot(*(p2 - p1))
        m = max(2, int(math.ceil(L_ / step)))
        for j in range(m):
            t = j / m
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append(q); seg.append(k)
    return np.array(out), np.array(seg)


def ellipse_loop(c, r, step=0.25):
    n = int(2 * math.pi * max(r) / step)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([c[0] + r[0] * np.cos(th), c[1] + r[1] * np.sin(th)], 1), np.zeros(n, int)


def poly_mask(pts):
    im = Image.new('L', (S.NX, S.NZ), 0)
    ImageDraw.Draw(im).polygon([(float(x - S.x0), float(z - S.z0)) for x, z in pts], fill=1, outline=1)
    return np.array(im, bool)


OP, OSEG = catmull_loop(OUTER)
INSIDE = poly_mask(OP[::8])
IP, ISEG = ellipse_loop(INNER_C, INNER_R)
INSIDE_IN = poly_mask(IP[::8])
# gates: centre point + road axis ('x' = passage runs east-west, 'z' = north-south) + passage half width
GATES = {'west_gate': ((-4021, -791), 'x', 2, 'outer'), 'south_gate': ((-3851, -638), 'z', 2, 'outer'),
         'north_postern': ((-3800, -845), 'z', 3, 'outer'),
         'inner_east': ((INNER_C[0] + 63, -791), 'x', 2, 'inner'), 'inner_west': ((INNER_C[0] - 63, -791), 'x', 2, 'inner'),
         'inner_south': ((INNER_C[0], INNER_C[1] + INNER_R[1]), 'z', 2, 'inner'),
         'inner_north': ((INNER_C[0], INNER_C[1] - INNER_R[1]), 'z', 1, 'inner')}
GATE_HALF_ALONG, GATE_HALF_ACROSS = 5, 8


def gate_box(g):
    (gx, gz), ax, hw, which = GATES[g]
    a, c = (GATE_HALF_ALONG, GATE_HALF_ACROSS) if which == 'outer' else (3, 5)
    if ax == 'x':
        return (gx - a, gz - c, gx + a, gz + c)
    return (gx - c, gz - a, gx + c, gz + a)


def wall_cells(P, SEG, half, skip_seg=None):
    """cells of a wall band round the loop: {(x, z): (arc index, offset)}; offset > 0 = outside the ring"""
    n = len(P)
    T_ = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T_ /= np.linalg.norm(T_, axis=1)[:, None]
    N_ = np.stack([T_[:, 1], -T_[:, 0]], 1)
    # make N point outward: test one sample
    tst = P[0] + N_[0] * 4
    xi, zi = int(round(tst[0])) - S.x0, int(round(tst[1])) - S.z0
    inside_test = poly_mask(P[::8])[zi, xi] if 0 <= xi < S.NX and 0 <= zi < S.NZ else False
    if inside_test:
        N_ = -N_
    cells = {}
    for i in range(n):
        if skip_seg is not None and SEG[i] == skip_seg:
            continue
        for o in np.arange(-half, half + 0.01, 0.25):
            q = P[i] + N_[i] * o
            k = (int(math.floor(q[0] + 0.5)), int(math.floor(q[1] + 0.5)))
            if k not in cells or abs(o) < abs(cells[k][1]):
                cells[k] = (i, float(o))
    return cells, N_


OW, ON = wall_cells(OP, OSEG, 1.6, skip_seg=len(OUTER) - 1 if OPEN_LAST else None)
IW, IN_ = wall_cells(IP, ISEG, 1.1)
GBOX = {g: gate_box(g) for g in GATES}


def in_box(x, z, b, m=0):
    return b[0] - m <= x <= b[2] + m and b[1] - m <= z <= b[3] + m


def in_gate(x, z, m=0):
    return any(in_box(x, z, b, m) for b in GBOX.values())


for W_ in (OW, IW):
    for k in list(W_):
        x, z = k
        if not inb(x, z) or in_gate(x, z) or prec_lock[z - S.z0, x - S.x0] or net_lock[z - S.z0, x - S.x0]:
            del W_[k]


def smooth_heights(P, cells, add, win=31):
    """walkway height per arc index: live ground under the band, running median, + add; at most 1 block per 3 samples"""
    n = len(P)
    g = np.full(n, np.nan)
    for (x, z), (i, o) in cells.items():
        gy = S.g(x, z)
        if np.isnan(g[i]) or gy < g[i]:
            g[i] = gy
    idx = np.arange(n)
    ok = ~np.isnan(g)
    g = np.interp(idx, idx[ok], g[ok], period=n)
    k = win * 4
    gp = np.concatenate([g[-k:], g, g[:k]])
    med = np.array([np.median(gp[i:i + 2 * k + 1]) for i in range(0, n, 4)])
    med = np.interp(idx, np.arange(0, n, 4), med, period=n)
    return np.round(med).astype(int) + add


OY = smooth_heights(OP, OW, 10)
IY = smooth_heights(IP, IW, 7)

WALL_MAT = lambda x, y, z: ('minecraft:calcite' if hashf(x, y, z, 31) < 0.62 else 'minecraft:diorite' if hashf(x, y, z, 32) < 0.7
                            else 'minecraft:polished_diorite')
FOOT_MAT = lambda x, y, z: masonry(x, y, z, 33)
SOLIDW = {}          # (x, y, z) -> block for the walls / towers / gates (struct cells)
wall_cols = M()


def build_wall(cells, Y, outer_half, name, merlon_side=True):
    for (x, z), (i, o) in cells.items():
        top = int(Y[i])
        g = S.g(x, z)
        if S.WS[z - S.z0, x - S.x0] > -999:
            g = min(g, int(S.WS[z - S.z0, x - S.x0]))
        for y in range(g - 1, top + 1):
            if y <= g + 1:
                SOLIDW[(x, y, z)] = FOOT_MAT(x, y, z)
            elif y == top:
                SOLIDW[(x, y, z)] = 'minecraft:polished_diorite' if abs(o) > outer_half - 0.6 else 'minecraft:smooth_stone'
            else:
                SOLIDW[(x, y, z)] = WALL_MAT(x, y, z)
        wall_cols[z - S.z0, x - S.x0] = True
        # parapet: outside edge solid + merlons, inside edge a low wall
        if o > outer_half - 0.6:
            SOLIDW[(x, top + 1, z)] = WALL_MAT(x, top + 1, z)
            if (x + z) % 2 == 0:
                SOLIDW[(x, top + 2, z)] = 'minecraft:diorite_wall'
        elif o < -(outer_half - 0.6):
            SOLIDW[(x, top + 1, z)] = 'minecraft:diorite_wall'
        else:
            for y in range(top + 1, top + 4):
                SOLIDW.setdefault((x, y, z), AIR)


build_wall(OW, OY, 1.6, 'outer')
build_wall(IW, IY, 1.1, 'inner')

# towers on the outer wall: every ~42 blocks of arc, not near gates or the precinct
TOWERS = []
arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(OP, axis=0).T))])
last = -99
for i in range(0, len(OP), 4):
    if OSEG[i] == len(OUTER) - 1:
        continue
    if arc[i] - last < 42:
        continue
    x, z = int(round(OP[i][0] + ON[i][0] * 1.5)), int(round(OP[i][1] + ON[i][1] * 1.5))
    if in_gate(x, z, 8) or not inb(x, z) or prec_lock[max(0, min(S.NZ - 1, z - S.z0)), max(0, min(S.NX - 1, x - S.x0))]:
        continue
    if np.hypot(x - OUTER[0][0], z - OUTER[0][1]) < 14 or np.hypot(x - OUTER[-1][0], z - OUTER[-1][1]) < 14:
        continue
    TOWERS.append((x, z, int(OY[i])))
    last = arc[i]


def round_tower(cx, cz, top, r=3.6, roof=True):
    """round tower: masonry shell from the ground to top + 5, hollow room at the walkway (doorways along the wall),
    crenellated platform, orange terracotta cone roof"""
    R2 = r * r
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for z in range(int(cz - r - 1), int(cz + r + 2)):
            d2 = (x - cx) ** 2 + (z - cz) ** 2
            if d2 > R2 or not inb(x, z):
                continue
            g = S.g(x, z)
            shell = d2 > (r - 1.2) ** 2
            for y in range(g - 1, top + 6):
                if y <= g + 1:
                    SOLIDW[(x, y, z)] = FOOT_MAT(x, y, z)
                elif top + 1 <= y <= top + 4 and not shell:
                    SOLIDW[(x, y, z)] = AIR
                elif y == top + 5:
                    SOLIDW[(x, y, z)] = 'minecraft:polished_diorite'
                else:
                    SOLIDW[(x, y, z)] = WALL_MAT(x, y, z)
            wall_cols[z - S.z0, x - S.x0] = True
    # doorways where the walkway enters (cells of the wall band next to the shell, 3 high)
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for z in range(int(cz - r - 1), int(cz + r + 2)):
            d2 = (x - cx) ** 2 + (z - cz) ** 2
            if d2 <= R2 and d2 > (r - 1.2) ** 2 and (x, z) in OW and abs(OW[(x, z)][1]) < 0.8:
                for y in range(top + 1, top + 4):
                    SOLIDW[(x, y, z)] = AIR
    # roof cone above the platform
    if roof:
        for k, rr in enumerate([r + 0.9, r + 0.2, r - 0.7, r - 1.6, r - 2.5, 0.6]):
            y = top + 6 + k
            for x in range(int(cx - rr - 1), int(cx + rr + 2)):
                for z in range(int(cz - rr - 1), int(cz + rr + 2)):
                    if (x - cx) ** 2 + (z - cz) ** 2 <= rr * rr:
                        SOLIDW[(x, y, z)] = 'minecraft:orange_terracotta' if k < 5 else 'minecraft:gold_block'


for (x, z, t) in TOWERS:
    round_tower(x, z, t)


# ------------------------------------------------------------------ gatehouses
GATE_INFO = {}


def gatehouse(name):
    (gx, gz), ax, hw, which = GATES[name]
    x1, z1, x2, z2 = GBOX[name]
    top = (OY if which == 'outer' else IY)[int(np.argmin(np.hypot(*(OP if which == 'outer' else IP).T - np.array([[gx], [gz]]))))]
    floor = S.g(gx, gz)
    if name == 'north_postern':        # the precinct road's surface is the floor here
        floor = int(np.median([int(topy[z - S.z0, x - S.x0]) + S.y0 for x in range(x1, x2 + 1) for z in range(z1, z2 + 1) if prec_roads[z - S.z0, x - S.x0]] or [floor]))
    top = max(top, floor + (10 if which == 'outer' else 7))
    arch = 6 if which == 'outer' else 5
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            u = (z - gz) if ax == 'x' else (x - gx)        # across the road
            g = S.g(x, z)
            passage = abs(u) <= hw
            if name == 'north_postern':
                passage = prec_roads[z - S.z0, x - S.x0] or (abs(u) <= 1) or any(
                    prec_roads[min(max(z - S.z0 + dz, 0), S.NZ - 1), min(max(x - S.x0 + dx, 0), S.NX - 1)] for dz in (-1, 0, 1) for dx in (-1, 0, 1))
            for y in range(min(g, floor) - 1, top + 1):
                if passage and floor + 1 <= y <= floor + arch - (1 if abs(u) == hw else 0):
                    SOLIDW[(x, y, z)] = AIR
                elif passage and y <= floor:
                    if y == floor and name != 'north_postern':
                        SOLIDW[(x, y, z)] = 'minecraft:stone_bricks' if hashf(x, y, z, 41) < 0.6 else 'minecraft:polished_andesite'
                    elif y < floor:
                        SOLIDW.setdefault((x, y, z), 'minecraft:stone')
                elif y <= min(g, floor) + 1:
                    SOLIDW[(x, y, z)] = FOOT_MAT(x, y, z)
                elif y == top:
                    SOLIDW[(x, y, z)] = 'minecraft:polished_diorite'
                else:
                    SOLIDW[(x, y, z)] = WALL_MAT(x, y, z)
            if (x in (x1, x2) or z in (z1, z2)) and (x + z) % 2 == 0:
                SOLIDW[(x, top + 1, z)] = 'minecraft:diorite_wall'
            wall_cols[z - S.z0, x - S.x0] = True
    # gold lintel band over the arch (as the precinct's Holy Gate) on both faces
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            u = (z - gz) if ax == 'x' else (x - gx)
            along = (x - gx) if ax == 'x' else (z - gz)
            if abs(u) <= hw + 1 and abs(along) == (GATE_HALF_ALONG if which == 'outer' else 3):
                SOLIDW[(x, floor + arch + 1, z)] = 'minecraft:gold_block' if abs(u) <= hw else 'minecraft:chiseled_quartz_block'
    if which == 'outer':
        # flanking towers with cone roofs at both ends across the road
        for s in (-1, 1):
            if ax == 'x':
                round_tower(gx, gz + s * (GATE_HALF_ACROSS + 1), top, r=3.8)
            else:
                round_tower(gx + s * (GATE_HALF_ACROSS + 1), gz, top, r=3.8)
    # lanterns hanging from chains under the arch
    for s in (-1, 1):
        lx, lz = (gx + s * 2, gz) if ax == 'x' else (gx, gz + s * 2)
        SOLIDW[(lx, floor + arch, lz)] = 'minecraft:chain[axis=y,waterlogged=false]'
        SOLIDW[(lx, floor + arch - 1, lz)] = 'minecraft:lantern[hanging=true,waterlogged=false]'
    GATE_INFO[name] = dict(centre=[gx, gz], axis=ax, floor=floor, top=int(top), box=[x1, z1, x2, z2])
    S.add_pad(np.where(rect(x1, z1, x2, z2), floor, -999), 0, slope=1.0, R=6, kind='gate ' + name)
    S.lock |= rect(x1, z1, x2, z2)
    S.reserved |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)


for gname in GATES:
    gatehouse(gname)
S.reserved |= wall_cols
for W_ in (OW, IW):
    for (x, z) in W_:
        S.reserved[z - S.z0, x - S.x0] = True
for (x, z, t) in TOWERS:
    S.reserved |= rect(x - 5, z - 5, x + 5, z + 5)
# the wall stands on the live ground: no grading under it, its bands are pads at their own ground
S.lock |= wall_cols

# ------------------------------------------------------------------ streets (laura_v2 street engine)
STREETS = {}


def profile(pts, y_start=None, y_end=None, smooth=9):
    line = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, bz - az))))
        for k in range(n):
            line.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    line.append(pts[-1])
    h = np.array([S.g(int(round(x)), int(round(z))) for x, z in line], float)
    if smooth > 1:
        kk = np.ones(smooth) / smooth
        h = np.convolve(np.pad(h, smooth // 2, mode='edge'), kk, mode='valid')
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


def city_paving(x, y, z, seed=5):
    r = hashf(x, y, z, seed)
    if r < 0.45:
        return 'minecraft:stone_bricks'
    if r < 0.70:
        return 'minecraft:polished_andesite'
    if r < 0.85:
        return 'minecraft:andesite'
    if r < 0.95:
        return 'minecraft:cobblestone'
    return 'minecraft:cracked_stone_bricks'


def avenue_paving(x, y, z, seed=6):
    r = hashf(x, y, z, seed)
    return 'minecraft:polished_diorite' if r < 0.35 else 'minecraft:smooth_stone' if r < 0.6 else 'minecraft:stone_bricks' if r < 0.9 else 'minecraft:calcite'


def street(name, pts, width, surf, y_start=None, y_end=None, headroom=4, verge=1, allow_lock=False):
    line, h = profile(pts, y_start, y_end)
    half = width / 2.0
    P_ = np.array(line)
    xa, xb = int(P_[:, 0].min() - half - 2), int(P_[:, 0].max() + half + 2)
    za, zb = int(P_[:, 1].min() - half - 2), int(P_[:, 1].max() + half + 2)
    cells = {}
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            if not inb(x, z):
                continue
            d = np.hypot(P_[:, 0] - x, P_[:, 1] - z)
            i = int(d.argmin())
            if d[i] <= half:
                cells[(x, z)] = int(h[i])
    Y = np.full((S.NZ, S.NX), -999)
    for (x, z), y in list(cells.items()):
        a = S.ix(x, z)
        if (wall_cols[a] and not in_gate(x, z)) or prec_lock[a] or net_lock[a]:
            del cells[(x, z)]
            continue
        if in_gate(x, z):
            continue
        Y[a] = y
        S.surface[(x, z)] = surf(x, y, z)
        for yy in range(y + 1, y + 1 + headroom):
            S.edits.setdefault((x, yy, z), AIR)
    for (x, z), y in cells.items():
        if in_gate(x, z):
            continue
        if any(cells.get((x + dx, z + dz), -99) == y + 1 for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            S.surface[(x, z, 'slab')] = ('minecraft:stone_brick_slab[type=bottom,waterlogged=false]', y + 1)
    S.add_pad(Y, 0, slope=1.0, R=6, kind='street ' + name)
    rm = Y > -999
    S.reserved |= (rm | np.roll(rm, 1, 0) | np.roll(rm, -1, 0) | np.roll(rm, 1, 1) | np.roll(rm, -1, 1)) if verge else rm
    STREETS[name] = dict(points=[list(map(float, p)) for p in pts], width=width, cells=len(cells),
                         _cells=cells, _line=line, _h=h)
    return line, h, cells


GF = {g: GATE_INFO[g]['floor'] for g in GATE_INFO}
WG, SG, NP = GATES['west_gate'][0], GATES['south_gate'][0], GATES['north_postern'][0]
IE, IWG, IS, INN = GATES['inner_east'][0], GATES['inner_west'][0], GATES['inner_south'][0], GATES['inner_north'][0]
# central plaza in the inner ring, on the avenue
PLAZA = (-3924, -806, -3876, -776)
PLAZA_Y = int(np.median([S.g(x, z) for x in range(PLAZA[0], PLAZA[2] + 1, 3) for z in range(PLAZA[1], PLAZA[3] + 1, 3)]))
plz = rect(*PLAZA)
# rounded corners
for (cx, cz) in ((PLAZA[0], PLAZA[1]), (PLAZA[2], PLAZA[1]), (PLAZA[0], PLAZA[3]), (PLAZA[2], PLAZA[3])):
    for dx in range(-6, 7):
        for dz in range(-6, 7):
            x, z = cx + dx, cz + dz
            ix_ = (x - (PLAZA[0] + 6 if cx == PLAZA[0] else PLAZA[2] - 6))
            iz_ = (z - (PLAZA[1] + 6 if cz == PLAZA[1] else PLAZA[3] - 6))
            if inb(x, z) and ix_ * (1 if cx == PLAZA[2] else -1) > 0 and iz_ * (1 if cz == PLAZA[3] else -1) > 0 and ix_ * ix_ + iz_ * iz_ > 36:
                plz[z - S.z0, x - S.x0] = False
S.add_pad(np.where(plz, PLAZA_Y, -999), 0, slope=1.0, R=10, kind='plaza')
for zi, xi in zip(*np.nonzero(plz)):
    x, z = xi + S.x0, zi + S.z0
    ring = (x - (PLAZA[0] + PLAZA[2]) / 2) ** 2 / 26 ** 2 + (z - (PLAZA[1] + PLAZA[3]) / 2) ** 2 / 18 ** 2
    S.surface[(x, z)] = ('minecraft:calcite' if 0.55 < ring < 0.62 else 'minecraft:polished_diorite' if (x + z) % 6 == 0 else city_paving(x, PLAZA_Y, z, 21))
    for yy in range(PLAZA_Y + 1, PLAZA_Y + 8):
        S.edits.setdefault((x, yy, z), AIR)
S.reserved |= plz
PCX, PCZ = (PLAZA[0] + PLAZA[2]) // 2, (PLAZA[1] + PLAZA[3]) // 2
# Holy Temple's west gate (start of the avenue): the precinct's road cell nearest (-3806,-790)
TW = (-3807, -790)
TWY = S.g(*TW)
street('avenue_east', [(TW[0] - 1, -790), (IE[0] + 3, -791)], 5, avenue_paving, y_start=TWY, y_end=GF['inner_east'])
street('avenue_inner_e', [(IE[0] - 3, -791), (PLAZA[2] + 1, -791)], 5, avenue_paving, y_start=GF['inner_east'], y_end=PLAZA_Y)
street('avenue_inner_w', [(PLAZA[0] - 1, -791), (IWG[0] + 3, -791)], 5, avenue_paving, y_start=PLAZA_Y, y_end=GF['inner_west'])
street('avenue_west', [(IWG[0] - 3, -791), (WG[0] + 6, -791)], 5, avenue_paving, y_start=GF['inner_west'], y_end=GF['west_gate'])
street('cross_south_inner', [(PCX, PLAZA[3] + 1), (IS[0], IS[1] - 3)], 5, avenue_paving, y_start=PLAZA_Y, y_end=GF['inner_south'])
street('cross_south', [(IS[0], IS[1] + 3), (-3893, -705), (-3874, -680), (-3858, -658), (SG[0], SG[1] - 6)], 5, avenue_paving,
       y_start=GF['inner_south'], y_end=GF['south_gate'])
street('cross_north_inner', [(PCX, PLAZA[1] - 1), (INN[0], INN[1] + 3)], 3, city_paving, y_start=PLAZA_Y, y_end=GF['inner_north'])
# ring street round the inner wall (outside it, 3 wide) and inside the outer wall (3 wide, ~9 blocks in)
ring_in = [(INNER_C[0] + (INNER_R[0] + 7) * math.cos(t), INNER_C[1] + (INNER_R[1] + 7) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 61)]
street('ring_inner', ring_in, 3, city_paving)
# outer ring street: the wall loop moved inward by 9 blocks, only on the built arcs
inward = []
for i in range(0, len(OP), 24):
    if OSEG[i] == len(OUTER) - 1:
        continue
    q = OP[i] - ON[i] * 10
    # not where the inner ring street runs close by (the narrow north band): houses there face the inner ring street
    if ((q[0] - INNER_C[0]) / (INNER_R[0] + 7)) ** 2 + ((q[1] - INNER_C[1]) / (INNER_R[1] + 7)) ** 2 < 1.75 and q[1] < INNER_C[1]:
        if inward and inward[-1] is not None:
            inward.append(None)
        continue
    inward.append((float(q[0]), float(q[1])))
runs, cur_ = [], []
for q in inward + [None]:
    if q is None:
        if len(cur_) > 2:
            runs.append(cur_)
        cur_ = []
    else:
        cur_.append(q)
for k, run in enumerate(runs):
    street('ring_outer' if k == 0 else f'ring_outer_{k}', run, 3, city_paving)
RING_OUTER_NAMES = ['ring_outer' if k == 0 else f'ring_outer_{k}' for k in range(len(runs))]
ring_il = [(INNER_C[0] + (INNER_R[0] - 15) * math.cos(t), INNER_C[1] + (INNER_R[1] - 13) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 49)]
street('ring_inner_lane', ring_il, 3, city_paving)
street('cross_north', [(INN[0], INN[1] - 3), (INN[0], -836)], 3, city_paving, y_start=GF['inner_north'])
# radials (3 wide) between the rings
for k, (a, b) in enumerate([((-3950, -810), (-3995, -830)), ((-3952, -748), (-3995, -705)), ((-3850, -745), (-3790, -690)),
                            ((-3850, -810), (-3830, -838)), ((-3930, -730), (-3950, -680))]):
    street(f'radial_{k}', [a, b], 3, city_paving)
street('ring_mid', [(-3996, -800), (-3990, -748), (-3962, -706), (-3905, -688), (-3850, -690), (-3800, -704), (-3760, -724),
                    (-3730, -748)], 3, city_paving)
# north postern -> inside: a lane from the postern's inner side to the outer ring street
street('postern_lane', [(NP[0] - 1, NP[1] + 7), (-3812, -830)], 3, city_paving, y_start=GF['north_postern'])
# gate roads outside (3 wide, Tempest-style trail surface, joining the network)
WGR = [(WG[0] - 6, -791), (-4040, -797), (-4055, -812), (-4066, -830), (-4074, -846), (-4080, -855)]
street('lubelius_west_gate_road', WGR, 3, trail_mix, y_start=GF['west_gate'])
SGR = [(SG[0], SG[1] + 6), (-3846, -622), (-3826, -611), (-3796, -606), (-3760, -607), (-3730, -613), (-3705, -622), (-3690, -629)]
street('lubelius_south_gate_road', SGR, 3, trail_mix, y_start=GF['south_gate'])
# farm lanes off the south gate road
street('farm_lane_w', [(-3846, -620), (-3880, -600), (-3930, -585), (-3990, -575), (-4040, -560)], 3, trail_mix)
street('farm_lane_s', [(-3796, -606), (-3800, -570), (-3804, -530)], 3, trail_mix)

# ------------------------------------------------------------------ templates (laura_v2 helpers, terracotta-roof sets)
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
    return 'south'


def oriented(name, want):
    t = TP[name]
    turns = (DIRS.index(want) - DIRS.index(front_of(name))) % 4
    r = rotate(t, turns) if turns else dict(t)
    return dict(r, front=want)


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
    cx, cz = (w - 1) // 2, (l - 1) // 2
    return (cx + fx * (w // 2) if fx else cx, 1, cz + fz * (l // 2) if fz else cz)


PLACED, REJ, PATHC = [], {}, {}
SOLID = S.mask()
CITY = INSIDE.copy()
for gname, b in GBOX.items():
    CITY |= rect(*b)


def footprint_ok(x1, z1, x2, z2, margin=1, zone=None):
    if x1 - margin < S.x0 or z1 - margin < S.z0 or x2 + margin >= S.x0 + S.NX or z2 + margin >= S.z0 + S.NZ:
        return False
    sl = np.s_[z1 - margin - S.z0:z2 + margin - S.z0 + 1, x1 - margin - S.x0:x2 + margin - S.x0 + 1]
    wet = S.WS[z1 - 2 - S.z0:z2 + 2 - S.z0 + 1, x1 - 2 - S.x0:x2 + 2 - S.x0 + 1] > -999
    if zone is not None and not zone[sl].all():
        return False
    return not S.reserved[sl].any() and not wet.any()


ZONE = None       # set per placement pass (inside the city / farm belt)


def place_template(name, x1, z1, want, pad_y, label=None):
    t = oriented(name, want)
    w, h, l = t['size']
    x2, z2 = x1 + w - 1, z1 + l - 1
    blocks = {k: v for k, v in t['blocks'].items() if not (k[1] == 0 and v.endswith(':air'))}
    # template lanterns hanging straight under a block: lantern one lower on a chain when there is room (owner rule)
    for k, v in list(blocks.items()):
        if 'lantern' in v and 'hanging=true' in v:
            below = blocks.get((k[0], k[1] - 1, k[2]), AIR)
            if below.endswith(':air') and k[1] - 1 >= 1:
                blocks[k] = 'minecraft:chain[axis=y,waterlogged=false]'
                blocks[(k[0], k[1] - 1, k[2])] = v
    S.place(dict(t, blocks=blocks), (x1, pad_y, z1), label or name)
    S.add_pad(np.where(rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1), pad_y, -999), 0, slope=1.0, R=8, kind='house ' + (label or name))
    S.reserved |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    SOLID[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1] = True
    d = front_door(t)
    door = (x1 + d[0], pad_y + 1, z1 + d[2])
    PLACED.append(dict(name=label or name, template=name, origin=[x1, pad_y, z1], size=[w, h, l], front=want,
                       door=list(door) if t['doors'] else None))
    return t, door


def door_path(door, front, street_cells, surf=city_paving):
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
            S.edits.setdefault((px, yy + k2, pz), AIR)
        S.reserved[a] = True
        PATHC[(px, pz)] = yy
    if n:
        S.add_pad(PY, 0, slope=1.0, R=3, kind='door path')
    return True


def houses_along(street_name, side, queue, setback=1, step_gap=1, max_dh=5, zone=None):
    st = STREETS[street_name]
    cells, line = st['_cells'], st['_line']
    n = len(line)
    i, placed = 0, 0
    width = st['width']
    while i < n - 1 and queue:
        name = queue[0]
        (ax, az) = line[max(i - 2, 0)]; (bx, bz) = line[min(i + 2, n - 1)]
        tx, tz = bx - ax, bz - az
        L_ = math.hypot(tx, tz) or 1
        tx, tz = tx / L_, tz / L_
        nx, nz = -tz * side, tx * side
        want = max(DIRS, key=lambda d: VEC[d][0] * -nx + VEC[d][1] * -nz)
        t = oriented(name, want)
        w, hh, l = t['size']
        cx, cz = line[i]
        depth = l if want in ('north', 'south') else w
        off0 = width / 2 + setback + depth / 2 + 0.5
        ok = False
        for push in range(0, 6):
            off = off0 + push
            hx, hz = cx + nx * off, cz + nz * off
            x1, z1 = int(round(hx - (w - 1) / 2)), int(round(hz - (l - 1) / 2))
            x2, z2 = x1 + w - 1, z1 + l - 1
            if footprint_ok(x1, z1, x2, z2, 1, zone):
                ok = True
                break
        if ok:
            gsub = S.G[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1]
            d = front_door(t)
            ddx, ddz = x1 + d[0], z1 + d[2]
            near = min(cells, key=lambda c: (c[0] - ddx) ** 2 + (c[1] - ddz) ** 2)
            pad_y = cells[near]
            if abs(np.median(gsub) - pad_y) > max_dh or gsub.max() - gsub.min() > 10:
                ok = False
        if ok:
            t, door = place_template(name, x1, z1, want, pad_y, label=f'{street_name}:{name}')
            if t['doors'] and not door_path(door, want, cells):
                S.notes.append(f'no door path for {name} at {x1},{z1}')
            queue.pop(0)
            placed += 1
            i += int(w if want in ('north', 'south') else l) + step_gap
        else:
            i += 2
            REJ[street_name] = REJ.get(street_name, 0) + 1
    return placed


# the market fountain (Towns and Towers Iberian meeting point) in the plaza centre
mp = TP['iberian_meeting_point_1']
mx1, mz1 = PCX - 8, PCZ - 8
S.place(dict(mp, blocks={k: v for k, v in mp['blocks'].items() if not (k[1] == 0 and v.endswith(':air'))}), (mx1, PLAZA_Y, mz1),
        'plaza:iberian_meeting_point_1')
PLACED.append(dict(name='plaza:iberian_meeting_point_1', template='iberian_meeting_point_1', origin=[mx1, PLAZA_Y, mz1],
                   size=list(mp['size']), front='-', door=None))
# white obelisks with gold caps at the four plaza corners (the precinct's HQ-square motif)
for (ox, oz) in ((PLAZA[0] + 7, PLAZA[1] + 5), (PLAZA[2] - 7, PLAZA[1] + 5), (PLAZA[0] + 7, PLAZA[3] - 5), (PLAZA[2] - 7, PLAZA[3] - 5)):
    for y in range(PLAZA_Y + 1, PLAZA_Y + 8):
        S.edits[(ox, y, oz)] = 'minecraft:quartz_pillar[axis=y]' if y > PLAZA_Y + 1 else 'minecraft:chiseled_quartz_block'
    S.edits[(ox, PLAZA_Y + 8, oz)] = 'minecraft:gold_block'
    S.edits[(ox, PLAZA_Y + 9, oz)] = 'minecraft:lantern[hanging=false,waterlogged=false]'

IB = ['iberian_large_house_1', 'iberian_large_house_2', 'iberian_medium_house_1', 'iberian_medium_house_2', 'iberian_medium_house_3',
      'iberian_medium_house_4', 'iberian_medium_house_5', 'iberian_medium_house_6', 'iberian_small_house_1', 'iberian_small_house_2']
MED = ['corner_med_small_house_1', 'corner_med_small_house_2', 'regular_med_armorer_and_weaponsmith_1', 'regular_med_cartographer_1',
       'regular_med_farmer_and_mason_1', 'regular_med_fisher_1', 'regular_med_fletcher_and_toolsmith_1', 'regular_med_large_house_1',
       'regular_med_large_house_2', 'regular_med_large_house_3', 'regular_med_leatherworker_1', 'regular_med_library_1',
       'regular_med_small_house_1', 'regular_med_small_house_2', 'regular_med_small_house_3', 'regular_med_small_house_4',
       'regular_med_small_house_5']


def queue(n, seed):
    r = random.Random(seed)
    out = []
    while len(out) < n:
        pool = MED * 2 + IB
        r.shuffle(pool)
        out += pool
    return out[:n]


counts = {}
# inner (holy) district first: the Iberian temple as a chapel and the larger houses on the inner ring street
INNER_ZONE = INSIDE_IN & ~rect(PLAZA[0] - 2, PLAZA[1] - 2, PLAZA[2] + 2, PLAZA[3] + 2)
OUTER_ZONE = INSIDE & ~INSIDE_IN
qi = ['iberian_temple_1'] + queue(60, 1)
for nm in ('ring_inner_lane', 'avenue_inner_e', 'avenue_inner_w', 'cross_south_inner', 'cross_north_inner'):
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}'] = houses_along(nm, sd, qi, zone=INSIDE_IN)
counts['ring_inner_in'] = houses_along('ring_inner', 1, qi, zone=INSIDE_IN) + houses_along('ring_inner', -1, qi, zone=INSIDE_IN)
qo = queue(400, 2)
OUT_STREETS = ('avenue_east', 'avenue_west', 'cross_south', 'ring_inner', 'ring_mid') + tuple(RING_OUTER_NAMES) +     ('cross_north', 'postern_lane') + tuple(f'radial_{k}' for k in range(5))
for nm in OUT_STREETS:
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}'] = houses_along(nm, sd, qo, zone=OUTER_ZONE)
print('houses after pass 1', len(PLACED), flush=True)
# second pass: small houses into the gaps left along every street
qs = [n for n in queue(300, 3) if TP[n]['size'][0] * TP[n]['size'][2] <= 60]
for nm in OUT_STREETS:
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}b'] = houses_along(nm, sd, qs, zone=OUTER_ZONE, step_gap=0)
for nm in ('ring_inner_lane', 'avenue_inner_e', 'avenue_inner_w', 'cross_south_inner', 'cross_north_inner', 'ring_inner'):
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}b'] = houses_along(nm, sd, qs, zone=INSIDE_IN, step_gap=0)
# third pass: any size, every street, both zones
q3 = queue(300, 4)
for nm in OUT_STREETS:
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}c'] = houses_along(nm, sd, q3, zone=OUTER_ZONE, step_gap=0)
for nm in ('ring_inner_lane', 'ring_inner'):
    for sd in (1, -1):
        counts[f'{nm}{sd:+d}c'] = houses_along(nm, sd, q3, zone=INSIDE_IN, step_gap=0)
print('houses after pass 2', len(PLACED), flush=True)
# the rest of the blocks: scattered, each facing and joined to its nearest street (laura_v2 gen2.scatter)
mcells = dict(prec_roads_cells := {(int(xi + S.x0), int(zi + S.z0)): int(S.G[zi, xi]) for zi, xi in zip(*np.nonzero(prec_roads))})
_fo = footprint_ok


def footprint_ok(x1, z1, x2, z2, margin=1, zone=None):      # scatter calls it without a zone: keep houses inside the walls
    return _fo(x1, z1, x2, z2, margin, ZONE if zone is None else zone)


ZONE = OUTER_ZONE | INNER_ZONE
zz, xx = np.nonzero(ZONE)
zones = [(int(xx.min() + S.x0), int(zz.min() + S.z0), int(xx.max() + S.x0), int(zz.max() + S.z0))]
small = [n for n in qo if TP[n]['size'][0] * TP[n]['size'][2] <= 110][:120]
counts['scatter'] = 0      # gen2.scatter is too slow on a 340 x 210 zone; the second pass fills the gaps instead
ZONE = None
# farm belt south of the walls: Tensura dwarf-village plots and farm huts along the farm lanes (outside the city)
FARM_ZONE = ~INSIDE & ~rect(-4120, -880, -3630, -640) | (~INSIDE & (Z > -625))
fields = [f'dwarf_field_{c}_{k}' for k in (1, 2) for c in ('wheat', 'carrot', 'potato', 'beetroot')] * 3 + ['dwarf_village_farm_hut'] * 3
nf = 0
for nm in ('farm_lane_w', 'farm_lane_s', 'lubelius_south_gate_road'):
    for sd in (1, -1):
        nf += houses_along(nm, sd, fields, setback=1, step_gap=2, max_dh=3, zone=FARM_ZONE)
counts['fields'] = nf
S.notes.append(f'houses per street {counts}; rejections {REJ}; fields left {len(fields)}')

# ------------------------------------------------------------------ lantern posts along the avenue, cross streets, gate roads
LAMPS = []


def lamp(x, z, y):
    S.edits[(x, y + 1, z)] = 'minecraft:polished_diorite_wall' if False else 'minecraft:diorite_wall'
    S.edits[(x, y + 2, z)] = 'minecraft:diorite_wall'
    S.edits[(x, y + 3, z)] = 'minecraft:lantern[hanging=false,waterlogged=false]'
    LAMPS.append([x, y + 1, z])


for name in ('avenue_east', 'avenue_inner_e', 'avenue_inner_w', 'avenue_west', 'cross_south', 'cross_south_inner',
             'lubelius_west_gate_road', 'lubelius_south_gate_road', 'ring_inner'):
    st = STREETS[name]
    line, h, cells = st['_line'], st['_h'], st['_cells']
    half = st['width'] / 2
    for i in range(4, len(line) - 2, 12):
        (ax, az) = line[max(i - 1, 0)]; (bx, bz) = line[min(i + 1, len(line) - 1)]
        tx, tz = bx - ax, bz - az; L_ = math.hypot(tx, tz) or 1
        for side in ((1, -1) if (i // 12) % 2 else (-1, 1)):
            nx, nz = -tz / L_ * side, tx / L_ * side
            x, z = int(round(line[i][0] + nx * (half + 1))), int(round(line[i][1] + nz * (half + 1)))
            if not inb(x, z):
                continue
            a = S.ix(x, z)
            if (x, z) in cells or S.reserved[a] or S.WS[a] > -999 or in_gate(x, z, 1):
                continue
            lamp(x, z, int(h[i]))
            S.add_pad(np.where(rect(x, z, x, z), int(h[i]), -999), 0, slope=1.0, R=2, kind='lamp')
            S.reserved[a] = True
            break
for (x, z) in ((PLAZA[0] + 1, PCZ - 12), (PLAZA[2] - 1, PCZ - 12), (PLAZA[0] + 1, PCZ + 12), (PLAZA[2] - 1, PCZ + 12)):
    lamp(x, z, PLAZA_Y)

# ------------------------------------------------------------------ terrain, trees, write
print('solving terrain', len(S.pads), 'pads', flush=True)
S.solve_terrain()
print('graded', flush=True)
n_cut, n_fill = S.grade()
# fell every tree inside the walls (a dense city) and wherever the plan grades or builds outside
dist = (S.T != S.G) | S.reserved | INSIDE | wall_cols
dist = dist | np.roll(dist, 1, 0) | np.roll(dist, -1, 0) | np.roll(dist, 1, 1) | np.roll(dist, -1, 1)
dist &= ~prec_lock
nlog, nleaf = S.fell(dist)
S.write_surface()
S.write_structs()
for k, v in SOLIDW.items():
    S.edits[k] = v
for (x, y, z) in LAMPS:
    S.edits[(x, y, z)] = 'minecraft:diorite_wall'
    S.edits[(x, y + 1, z)] = 'minecraft:diorite_wall'
    S.edits[(x, y + 2, z)] = 'minecraft:lantern[hanging=false,waterlogged=false]'
# plants on cells that became paving, inside the walls: short grass on the bare graded ground between houses
sp = S.support_pass()
# never touch the precinct's own cells
for k in [k for k in S.edits if prec_lock[k[2] - S.z0, k[0] - S.x0] and not (k in SOLIDW)]:
    del S.edits[k]
S.notes.append(f'support pass {sp}; terrain cut {n_cut} fill {n_fill} retaining {S.n_retain} conflicts {S.conflicts}; felled {nlog} log + {nleaf} leaf')
# structure records for the 1:1 check: walls + gates + towers as one struct, the plaza obelisks/lamps in edits
S.structs.append(dict(name='walls_gates_towers', template='lubelius_v2 walls', origin=[S.x0, 0, S.z0], size=[S.NX, 0, S.NZ],
                      cells={k: v for k, v in SOLIDW.items()}))
diff = S.diff()
# never overwrite an existing non-natural block (other builds, worldgen structures, the precinct's kerbs)
_cat = np.array([E.category(q) for q in S.pal])
kept_built = 0
for k in list(diff):
    x, y, z = k
    yi, zi, xi = y - S.y0, z - S.z0, x - S.x0
    if 0 <= yi < S.NY and 0 <= zi < S.NZ and 0 <= xi < S.NX and _cat[S.A[yi, zi, xi]] == CAT_BUILT:
        del diff[k]; kept_built += 1
        S.structs[-1]['cells'].pop(k, None)
        for st_ in S.structs[:-1]:
            if k in st_['cells']:
                st_['cells'][k] = S.pal[S.A[yi, zi, xi]]
S.notes.append(f'edits dropped because the cell holds an existing build block: {kept_built}')
walk_targets = {g: [GATE_INFO[g]['centre'][0], GATE_INFO[g]['floor'] + 1, GATE_INFO[g]['centre'][1]] for g in GATE_INFO}
walk_targets['plaza'] = [PCX, PLAZA_Y + 1, PCZ - 12]
walk_targets['holy_temple_west_gate'] = [TW[0], TWY + 1, TW[1]]
plan = dict(edits=diff, structs=S.structs, placed=PLACED,
            streets={k: {kk: vv for kk, vv in v.items() if not kk.startswith('_')} for k, v in STREETS.items()},
            street_lines={k: [[round(a, 2), round(b, 2), int(c)] for (a, b), c in zip(v['_line'], v['_h'])] for k, v in STREETS.items()},
            gates=GATE_INFO, towers=TOWERS, lamps=LAMPS, plaza=[PLAZA, PLAZA_Y], notes=S.notes, walk_targets=walk_targets,
            outer=OUTER, inner=[INNER_C, INNER_R], x0=S.x0, z0=S.z0, inside=INSIDE, wall_cols=wall_cols, prec_lock=prec_lock)
save_pkl(plan, 'plan.pkl')
print('\n'.join(S.notes))
print('placed', len(PLACED), 'towers', len(TOWERS), 'edits', len(S.edits), 'changed', len(diff))
# top render of the plan
img = np.zeros((S.NZ, S.NX, 3), np.uint8)
img[:] = (90, 140, 60)
img[S.WS > -999] = (50, 90, 190)
img[S.T != S.G] = (120, 160, 80)
for (x, y, z), s in sorted(S.edits.items(), key=lambda kv: kv[0][1]):
    if not inb(x, z) or s.endswith(':air'):
        continue
    c = (200, 110, 70) if 'terracotta' in s or 'brick' in s and 'stone' not in s else (235, 235, 230) if any(k in s for k in ('calcite', 'diorite', 'quartz')) else \
        (150, 150, 150) if 'stone' in s or 'andesite' in s or 'cobble' in s else (170, 140, 90) if 'path' in s or 'coarse' in s else \
        (60, 120, 50) if 'leaves' in s else (200, 180, 60) if any(k in s for k in ('wheat', 'carrot', 'potato', 'beetroot', 'farmland')) else (180, 160, 120)
    img[z - S.z0, x - S.x0] = c
img[prec] = (255, 255, 255)
Image.fromarray(img).resize((S.NX * 2, S.NZ * 2), Image.NEAREST).save(lb.HERE + 'plan_top.png')
