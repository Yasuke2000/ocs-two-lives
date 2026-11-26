"""Surface / tree plan per area from the before snapshots (before_<area>.pkl) and the rasters -> surf_<area>.pkl.
Masks are 2D [z, x] over the area box. Deterministic (hashed noise, seeded RNG).  python plan_surface.py eur|lub

eur: E3 ground (sand -> grass + 3 dirt, ~10 % coarse-dirt patches) in the old barren quarts + 12 blocks, trees (acacia
     60 / oak 40, clumps of 2-5, ~2 per 1000 m2 of the E3 savanna quarts), 4 orchards; E6 snow columns (massif box);
     E5 savanna quarts (mega jungle felling) + acacia candidates (~1 per 1000 m2).
lub: ground in the patch (green score > 0.5, an organic edge toward the Coleus desert), tufts 15 %, oak 55 / birch 45
     trees (~3 per 1000 m2 forest, ~1 per 1000 m2 plains), Mirror Catchment clearing r 40.
Surface exclusions follow lore_west pass 3 (no sand squares): exact build cells (bridge snapshots) + 1, compact build
boxes + 2..5 (noise fade), protect boxes + 4, water + 3 (natural shore sand stays), road/path surfaces themselves.
Tree exclusions: build cells / boxes / protect + 4, path or built surfaces + 3, roads.json centre line half + 4, water + 2.
"""
import sys, json, pickle, math, random
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania'); sys.path.insert(1, 'world/build/programs/source_sync')
import common as C
import f1

area = sys.argv[1]
D = pickle.load(open(C.HERE + f'before_{area}.pkl', 'rb'))
T, Wd = D['T'], D['W']
ax, az = T['x0'], T['z0']
Hh, Tb, Wb, Wh = T['h'], T['b'], Wd['b'], Wd['h']
L, WD = Hh.shape
ZZ, XX = np.mgrid[az:az + L, ax:ax + WD]
FT = np.load(C.HERE + f'foot_{area}.npz')
cells, box = FT['cells'], FT['box']
newr, pn = C.biome_raster(C.W_NEW)
oldr, po = C.biome_raster(C.W_OLD)
PN, PO = np.array(pn, object), np.array(po, object)
J, I = (ZZ - C.Z0) // 4, (XX - C.X0) // 4
NEWB, OLDB = PN[newr[J, I]], PO[oldr[J, I]]
cfg = json.load(open('C:/ttl/own-world/server/config/ttl/bridge.json'))
prot = np.zeros((L, WD), bool)
for p in cfg['protect']:
    x1, z1, x2, z2 = p['from'][0], p['from'][2], p['to'][0], p['to'][2]
    prot[max(z1 - az, 0):max(min(z2 - az + 1, L), 0), max(x1 - ax, 0):max(min(x2 - ax + 1, WD), 0)] = True


def dil(m, r):
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:] |= out[:-1]; n[:-1] |= out[1:]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]
        n[1:, 1:] |= out[:-1, :-1]; n[:-1, :-1] |= out[1:, 1:]; n[1:, :-1] |= out[:-1, 1:]; n[:-1, 1:] |= out[1:, :-1]
        out = n
    return out


def dist(m, cap):
    d = np.full(m.shape, cap + 1, np.int32)
    cur = m.copy()
    d[cur] = 0
    for k in range(1, cap + 1):
        cur = dil(cur, 1)
        d[cur & (d > k)] = k
    return d


def blur(a, r):
    """box mean, radius r (integral image)"""
    p = np.pad(a.astype(np.float64), r + 1, mode='edge')
    s = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    out = s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]
    return out[:a.shape[0], :a.shape[1]] / (k * k)


NATURAL = {'minecraft:' + b for b in (
    'cactus grass_block dirt coarse_dirt podzol rooted_dirt mycelium sand red_sand sandstone gravel stone andesite diorite granite '
    'tuff calcite clay mud moss_block snow_block powder_snow water ice packed_ice blue_ice deepslate terracotta coal_ore '
    'iron_ore copper_ore gold_ore lapis_ore redstone_ore emerald_ore diamond_ore lava magma_block obsidian smooth_basalt '
    'jungle_log oak_log birch_log spruce_log acacia_log dark_oak_log mangrove_log cherry_log bamboo melon pumpkin '
    'dripstone_block cobweb tall_seagrass seagrass kelp kelp_plant').split()} | {'create:limestone', 'create:zinc_ore',
                                                                               'create:asurine', 'create:veridium'}
water = Tb == 'minecraft:water'
built = ~np.isin(Tb.astype(str), list(NATURAL)) & (Tb != None)  # noqa: E711  (path, slabs, planks, farmland ...)
SANDY = np.isin(Tb.astype(str), ['minecraft:sand', 'minecraft:sandstone', 'minecraft:red_sand', 'minecraft:cactus'])
GRASS = Tb == 'minecraft:grass_block'
# terrain 3x3 relief for tree trunks
Hp = np.pad(Hh, 1, mode='edge')
relief = np.max([Hp[1 + a:1 + a + L, 1 + b:1 + b + WD] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0) - \
    np.min([Hp[1 + a:1 + a + L, 1 + b:1 + b + WD] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
# roads.json centre lines (half + 4) for the tree exclusion
roads = json.load(open(C.W_NEW + 'roads.json', encoding='utf-8'))['roads']
roadm = np.zeros((L, WD), bool)
for r in roads:
    hw = r.get('half', 1) + 4
    pts = r['points']
    for a_, b_ in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(b_[0] - a_[0], b_[1] - a_[1])))
        for t in range(n + 1):
            x = a_[0] + (b_[0] - a_[0]) * t / n; z = a_[1] + (b_[1] - a_[1]) * t / n
            zi, xi = int(round(z)) - az, int(round(x)) - ax
            if -hw <= zi < L + hw and -hw <= xi < WD + hw:
                roadm[max(zi - hw, 0):max(min(zi + hw + 1, L), 0), max(xi - hw, 0):max(min(xi + hw + 1, WD), 0)] = True

# surface exclusion with an organic fade round compact boxes (no sand squares)
fade = 2 + np.round(3 * C.vnoise(XX, ZZ, 5, 11)).astype(int)
ex_surf = (dist(box, 6) <= fade) | dil(cells, 1) | (dist(prot, 6) <= fade) | dil(water, 3) | built
ex_tree = dil(box | cells | prot, 4) | dil(built, 3) | roadm | dil(water, 2) | (relief > 2) | \
    np.isin(Wb.astype(str), ['minecraft:oak_leaves', 'minecraft:jungle_leaves', 'minecraft:birch_leaves', 'minecraft:spruce_leaves',
                             'minecraft:acacia_leaves', 'minecraft:azalea_leaves', 'minecraft:flowering_azalea_leaves']) | \
    (Wh > Hh + 2)
out = dict(area=area, ax=ax, az=az, shape=(L, WD))
rng = random.Random(20261124 + (0 if area == 'eur' else 7))


def place_trees(ok, n_target, clump, spacing, species, occ=None):
    """clump centres uniformly over `ok`, trunks within 8 of the centre, >= spacing apart."""
    occ = np.zeros((L, WD), bool) if occ is None else occ
    idx = np.flatnonzero(ok)
    trees = []
    if len(idx) == 0:
        return trees
    tries = 0
    while len(trees) < n_target and tries < n_target * 40:
        tries += 1
        c = idx[rng.randrange(len(idx))]
        cz, cx = divmod(int(c), WD)
        k = rng.randint(*clump)
        for _ in range(k * 6):
            if k <= 0 or len(trees) >= n_target:
                break
            z, x = cz + rng.randint(-8, 8), cx + rng.randint(-8, 8)
            if not (0 <= z < L and 0 <= x < WD) or not ok[z, x]:
                continue
            if occ[max(z - spacing + 1, 0):z + spacing, max(x - spacing + 1, 0):x + spacing].any():
                continue
            occ[z, x] = True
            trees.append((int(x + ax), int(z + az), species(), int(Hh[z, x]) + 1, rng.randrange(1 << 30)))
            k -= 1
    return trees


if area == 'eur':
    # ---- E3 ground
    zone = dil(OLDB == 'tensura:barren_land', 12) & (XX < 1290) & (ZZ < 1420)
    conv = zone & SANDY & ~ex_surf & ~np.isin(T['bi'].astype(str), ['minecraft:beach', 'minecraft:river'])
    cn = C.vnoise(XX, ZZ, 9, 31) * 0.7 + C.vnoise(XX, ZZ, 4, 32) * 0.3
    thr = np.quantile(cn[conv], 0.90) if conv.any() else 1
    coarse = conv & (cn >= thr)
    h2 = C.lattice(XX, ZZ, 77)
    tuft = conv & ~coarse & (h2 < 0.10)
    # ---- orchards (pads from F1)
    ep = next(r for r in roads if r['id'] == 'eurazania_road')['points']
    pads = []
    # F1 pads 2 and 4 lie in a 45-block ravine (1039,938) and on a 32-block jungle slope (1157,1026): moved to the nearest
    # flat (relief <= 3), dry, build-free spots 36 off the road: arc 580 north side and arc 760 south side
    ARCS = [(560, 1), (580, -1), (690, 1), (760, 1)]   # pad 3 at arc 690 (not 700): keeps 5+ blocks off a worldgen warp pad (1050..1055, 1041..1046)
    for arc, side in ARCS:
        x, z, dx, dz = f1.road_point_at(ep, arc)
        cx, cz = round(x - dz * f1.ORCHARD_OFF * side), round(z + dx * f1.ORCHARD_OFF * side)
        pads.append(dict(c=[cx, cz], to_road=[round(x), round(z)], side=side, dir=[dx, dz], arc=arc))
    orch_m = np.zeros((L, WD), bool)
    for p in pads:
        cx, cz = p['c']
        orch_m[cz - 12 - 3 - az:cz + 12 + 4 - az, cx - 12 - 3 - ax:cx + 12 + 4 - ax] = True
        p['clash'] = int((box | cells | prot)[cz - 14 - az:cz + 15 - az, cx - 14 - ax:cx + 15 - ax].sum())
        p['relief'] = int(Hh[cz - 12 - az:cz + 13 - az, cx - 12 - ax:cx + 13 - ax].max() - Hh[cz - 12 - az:cz + 13 - az, cx - 12 - ax:cx + 13 - ax].min())
    # ---- E3 trees: savanna quarts of job e3 (new raster savanna/plateau, old barren or warped-in)
    e3q = np.zeros((L, WD), bool)
    for x, z, o, n in json.load(open(C.HERE + 'plan.json'))['e3']:
        if n in ('minecraft:savanna', 'minecraft:savanna_plateau') and 0 <= z - az < L and 0 <= x - ax < WD:
            e3q[z - az:z - az + 4, x - ax:x - ax + 4] = True
    ground_ok = (conv & ~coarse) | GRASS
    ok3 = e3q & ground_ok & ~ex_tree & ~orch_m
    n3 = round(e3q.sum() * 2 / 1000)
    trees3 = place_trees(ok3, n3, (2, 5), 7, lambda: 'acacia' if rng.random() < 0.6 else 'oak')
    # ---- E6 snow (massif box)
    mx1, mz1, mx2, mz2 = f1.MASSIF_BOX
    snowy = np.isin(Wb.astype(str), ['minecraft:snow', 'minecraft:snow_block', 'minecraft:powder_snow']) | \
        np.isin(Tb.astype(str), ['minecraft:snow_block', 'minecraft:powder_snow'])
    inmas = (XX >= mx1 - 20) & (XX <= mx2 + 20) & (ZZ >= mz1 - 20) & (ZZ <= mz2 + 20)
    snow_cols = snowy & inmas & ~dil(water, 2) & ~dil(box | cells | prot, 2)
    out['snow_outside_box'] = int((snowy & ~inmas).sum())
    # ---- E5 savanna quarts: mega jungle felling + acacia (~1 per 1000 m2)
    sav5 = np.zeros((L, WD), bool)
    P = json.load(open(C.HERE + 'plan.json'))
    for job in ('e5', 'e6'):
        for x, z, o, n in P[job]:
            if n in ('minecraft:savanna', 'minecraft:savanna_plateau') and 0 <= z - az < L and 0 <= x - ax < WD:
                sav5[z - az:z - az + 4, x - ax:x - ax + 4] = True
    fell_ok = sav5 & ~dil(box | cells | prot, 4) & ~roadm
    n5 = round(sav5.sum() / 1000)
    # singles or pairs on open ground (no canopy overhead now); the tile step re-checks every cell is clear
    ok5 = sav5 & GRASS & ~dil(box | cells | prot, 4) & ~dil(built, 3) & ~roadm & ~dil(water, 2) & (relief <= 2)
    open_ = ~np.isin(Wb.astype(str), ['minecraft:jungle_leaves', 'minecraft:oak_leaves', 'minecraft:jungle_log', 'minecraft:oak_log']) & (Wh <= Hh + 2)
    cand5 = place_trees(ok5 & open_, n5, (1, 2), 9, lambda: 'acacia')
    out.update(conv=conv, coarse=coarse, tuft=tuft, trees=trees3, pads=pads, orch=orch_m, snow=snow_cols, fell=fell_ok,
               cand5=cand5, n5=n5)
    print('E3 conv', int(conv.sum()), 'coarse', int(coarse.sum()), f'({coarse.sum() / max(conv.sum(), 1):.1%})', 'tufts', int(tuft.sum()),
          'sand left in zone', int((zone & SANDY & ~conv).sum()))
    print('E3 trees', len(trees3), 'target', n3, {s: sum(1 for t in trees3 if t[2] == s) for s in ('acacia', 'oak')})
    print('pads', [(p['c'], p['clash'], p['relief']) for p in pads])
    print('E6 snow columns', int(snow_cols.sum()), 'outside box', out['snow_outside_box'])
    print('E5 savanna m2', int(sav5.sum()), 'fell area', int(fell_ok.sum()), 'acacia target', n5, 'candidates', len(cand5))
else:
    lx1, lz1, lx2, lz2 = f1.LUB_BOX
    inb = (XX >= lx1 - 10) & (XX <= lx2 + 10) & (ZZ >= lz1 - 10) & (ZZ <= lz2 + 10)
    DRYB = ['minecraft:desert', 'tensura:barren_land', 'tensura:desert_of_death', 'minecraft:badlands', 'minecraft:beach',
            'minecraft:river', '#ocean']
    green = ~np.isin(NEWB.astype(str), DRYB)
    score = blur(green, 5) + 0.25 * (C.vnoise(XX, ZZ, 7, 41) - 0.5)
    conv = inb & SANDY & ~ex_surf & (score > 0.5)
    h2 = C.lattice(XX, ZZ, 78)
    tuft = conv & (h2 < 0.15)
    mirror = np.hypot(XX - f1.MIRROR[0], ZZ - f1.MIRROR[1]) <= f1.MIRROR[2]
    lubq = np.zeros((L, WD), bool)
    newq = np.full((L, WD), None, object)
    for x, z, o, n in json.load(open(C.HERE + 'plan.json'))['lub']:
        lubq[z - az:z - az + 4, x - ax:x - ax + 4] = True
        newq[z - az:z - az + 4, x - ax:x - ax + 4] = n
    ground_ok = conv | GRASS
    okf = lubq & (newq == 'minecraft:forest') & ground_ok & ~ex_tree & ~mirror
    okp = lubq & (newq == 'minecraft:plains') & ground_ok & ~ex_tree & ~mirror
    nf, npl = round((newq == 'minecraft:forest').sum() * 3 / 1000), round((newq == 'minecraft:plains').sum() / 1000)
    occ = np.zeros((L, WD), bool)
    sp = lambda: 'oak' if rng.random() < 0.55 else 'birch'  # noqa: E731
    trees = place_trees(okf, nf, (3, 6), 5, sp, occ) + place_trees(okp, npl, (1, 3), 6, sp, occ)
    out.update(conv=conv, coarse=np.zeros_like(conv), tuft=tuft, trees=trees, mirror=mirror)
    print('LUB conv', int(conv.sum()), 'tufts', int(tuft.sum()), 'sand left in F1 box',
          int((SANDY & (XX >= lx1) & (XX <= lx2) & (ZZ >= lz1) & (ZZ <= lz2) & green & ~conv).sum()))
    print('LUB trees', len(trees), 'target', nf, '+', npl, {s: sum(1 for t in trees if t[2] == s) for s in ('oak', 'birch')})
pickle.dump(out, open(C.HERE + f'surf_{area}.pkl', 'wb'))
