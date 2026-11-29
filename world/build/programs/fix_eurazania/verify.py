"""PLAN §7 verification on the after_<area>.pkl reads (+ a road heightmap for the BFS). -> verify.json
python verify.py"""
import sys, json, pickle, math
from collections import deque, Counter
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania'); sys.path.insert(1, 'world/build/programs/source_sync')
import common as C
import f1

out = {}
P = json.load(open(C.HERE + 'plan.json'))
new, pn = C.biome_raster(C.W_NEW)
PN = np.array(pn, object)
cfg = json.load(open('C:/ttl/own-world/server/config/ttl/bridge.json'))
PROT = [(p['from'][0], p['from'][2], p['to'][0], p['to'][2]) for p in cfg['protect']]
A = {n: pickle.load(open(C.HERE + f'after_{n}.pkl', 'rb')) for n in ('eur', 'lub', 'link')}
Bf = {n: pickle.load(open(C.HERE + f'before_{n}.pkl', 'rb')) for n in ('eur', 'lub')}


def touches_prot(x, z):
    return any(not (x + 3 < p[0] or x > p[2] or z + 3 < p[1] or z > p[3]) for p in PROT)


# 1. biome per quart = biome.png (all changed quarts of this package)
bio = {}
for job in ('e3', 'e6', 'e5', 'lub'):
    T = A['lub' if job == 'lub' else 'eur']['T']
    x0, z0 = T['x0'], T['z0']
    maj = pres = prot = 0
    miss = []
    for x, z, o, n in P[job]:
        if touches_prot(x, z):
            prot += 1; continue
        q = T['bi'][z - z0:z - z0 + 4, x - x0:x - x0 + 4].ravel().astype(str)
        v, c = np.unique(q, return_counts=True)
        if v[c.argmax()] == n:
            maj += 1
        if (q == n).sum() >= 2:
            pres += 1
        else:
            miss.append([x, z, n, dict(zip(v.tolist(), c.tolist()))])
    oldq = json.load(open(C.HERE + f'{job}_old_quarts.json'))
    bio[job] = dict(quarts=len(P[job]), old_quarts_file=len(oldq), protect_skipped=prot, majority_ok=maj, target_present=pres,
                    mismatches=len(miss), examples=miss[:5])
out['biomes'] = bio
# 2. surface
S = {n: pickle.load(open(C.HERE + f'surf_{n}.pkl', 'rb')) for n in ('eur', 'lub')}
Te, Tl = A['eur']['T'], A['lub']['T']
oldr, po = C.biome_raster(C.W_OLD)
PO = np.array(po, object)
L, WD = Te['h'].shape
ZZ, XX = np.mgrid[Te['z0']:Te['z0'] + L, Te['x0']:Te['x0'] + WD]
OLDB = PO[oldr[(ZZ - C.Z0) // 4, (XX - C.X0) // 4]]
ell = (OLDB == 'tensura:barren_land')
FTe = np.load(C.HERE + 'foot_eur.npz')
sb = Te['b'].astype(str)
sand_b = np.isin(sb, ['minecraft:sand', 'minecraft:sandstone', 'minecraft:red_sand'])
sand_before = np.isin(Bf['eur']['T']['b'].astype(str), ['minecraft:sand', 'minecraft:sandstone', 'minecraft:red_sand'])
excl = ~S['eur']['conv'] & sand_before & ell          # sand the plan deliberately kept (water edge, builds, protect, paths)
land = ell & (sb != 'minecraft:water')
out['ellipse'] = dict(columns=int(land.sum()), sand_before=int((sand_before & ell).sum()), sand_now=int((sand_b & ell).sum()),
                      sand_now_outside_exclusions=int((sand_b & ell & ~excl).sum()),
                      sand_pct_outside_exclusions=round(100 * (sand_b & ell & ~excl).sum() / max(land.sum(), 1), 2),
                      sand_kept_by_exclusions=int((sand_b & excl).sum()),
                      coarse_dirt_pct=round(100 * ((sb == 'minecraft:coarse_dirt') & land).sum() / max(land.sum(), 1), 1),
                      grass_pct=round(100 * ((sb == 'minecraft:grass_block') & land).sum() / max(land.sum(), 1), 1))
Wb = A['eur']['W']['b'].astype(str)
mx1, mz1, mx2, mz2 = f1.MASSIF_BOX
mas = (XX >= mx1) & (XX <= mx2) & (ZZ >= mz1) & (ZZ <= mz2)
out['massif'] = dict(snow_surface_before=int((np.isin(Bf['eur']['W']['b'].astype(str), ['minecraft:snow', 'minecraft:snow_block', 'minecraft:powder_snow']) & mas).sum()),
                     snow_surface_now=int((np.isin(Wb, ['minecraft:snow', 'minecraft:snow_block']) & mas).sum()),
                     powder_snow_now=int(((Wb == 'minecraft:powder_snow') | (sb == 'minecraft:powder_snow')).sum()),
                     surface_now=dict(Counter(Wb[mas & (Te['h'] >= 200)].tolist()).most_common(5)))
Ll, LW = Tl['h'].shape
LZ, LX = np.mgrid[Tl['z0']:Tl['z0'] + Ll, Tl['x0']:Tl['x0'] + LW]
lx1, lz1, lx2, lz2 = f1.LUB_BOX
lubq = np.zeros((Ll, LW), bool)
for x, z, o, n in P['lub']:
    lubq[z - Tl['z0']:z - Tl['z0'] + 4, x - Tl['x0']:x - Tl['x0'] + 4] = True
lsb = Tl['b'].astype(str)
lsand = np.isin(lsb, ['minecraft:sand', 'minecraft:sandstone'])
lsand_before = np.isin(Bf['lub']['T']['b'].astype(str), ['minecraft:sand', 'minecraft:sandstone'])
lex = ~S['lub']['conv'] & lsand_before & lubq
lland = lubq & (lsb != 'minecraft:water')
out['lubelius_patch'] = dict(columns=int(lland.sum()), sand_before=int((lsand_before & lubq).sum()), sand_now=int((lsand & lubq).sum()),
                             sand_pct_outside_exclusions=round(100 * (lsand & lubq & ~lex).sum() / max(lland.sum(), 1), 2),
                             sand_kept_by_exclusions=int((lsand & lex).sum()),
                             grass_pct=round(100 * ((lsb == 'minecraft:grass_block') & lland).sum() / max(lland.sum(), 1), 1))
# 3. trees: planned vs placed, none in a road corridor / Mirror clearing / build box
st = C.load_state()
tc = Counter()
for area in ('eur', 'lub'):
    for t, v in st.get('surf:' + area, {}).items():
        for k, n in v['stats'].items():
            if k.startswith('trees_') or k.startswith('mega_') or k in ('tree_blocked', 'tree_no_ground'):
                tc[f'{area}:{k}'] += n
out['trees'] = dict(tc)
viol = []
for area in ('eur', 'lub'):
    Ta = A[area]['T']; x0, z0 = Ta['x0'], Ta['z0']
    FT = np.load(C.HERE + f'foot_{area}.npz')
    for t in S[area]['trees'] + list(S[area].get('cand5', [])):
        x, z = t[0], t[1]
        b = str(Ta['b'][z - z0, x - x0])
        if not b.endswith('_log'):
            continue
        win = Ta['b'][z - z0 - 2:z - z0 + 3, x - x0 - 2:x - x0 + 3].astype(str)
        if (win == 'minecraft:dirt_path').any():
            viol.append(['path<=2', x, z])
        if FT['box'][z - z0 - 3:z - z0 + 4, x - x0 - 3:x - x0 + 4].any():
            viol.append(['box<=3', x, z])
        if area == 'lub' and math.hypot(x - f1.MIRROR[0], z - f1.MIRROR[1]) <= f1.MIRROR[2]:
            viol.append(['mirror', x, z])
out['tree_violations'] = viol
# 4. roads: BFS over path cells marsh trail (540,470) -> eurazania_road start (500,600) -> (1500,1500)
X1, Z1, X2, Z2 = 420, 380, 1530, 1530
R = C.heightmap(X1, Z1, X2, Z2, 'terrain')
rb = R['b'].astype(str)
lk = json.load(open(C.HERE + 'trail_cells.json'))
lkset = {(c[0], c[1]) for c in lk['cells']}
PATHB = ['minecraft:dirt_path', 'minecraft:gravel', 'minecraft:cobblestone_slab', 'minecraft:cobblestone', 'minecraft:mossy_cobblestone',
         'minecraft:stone_brick_slab', 'minecraft:spruce_planks', 'minecraft:oak_planks', 'minecraft:spruce_slab', 'minecraft:oak_slab']
walk = np.isin(rb, PATHB)
for (x, z) in lkset:
    walk[z - Z1, x - X1] |= rb[z - Z1, x - X1] in ('minecraft:coarse_dirt',)

# the last ~24 blocks of eurazania_road into Laura (1494..1500, 1476..1500) are a natural stone surface: stone within 1 of
# the road's centre line counts as road surface
for r in json.load(open(C.W_NEW + 'roads.json', encoding='utf-8'))['roads']:
    if r['id'] != 'eurazania_road':
        continue
    for a_, b_ in zip(r['points'], r['points'][1:]):
        n_ = max(1, int(math.hypot(b_[0] - a_[0], b_[1] - a_[1])))
        for t_ in range(n_ + 1):
            X_ = int(round(a_[0] + (b_[0] - a_[0]) * t_ / n_)); Z_ = int(round(a_[1] + (b_[1] - a_[1]) * t_ / n_))
            for dx_ in (-1, 0, 1):
                for dz_ in (-1, 0, 1):
                    if rb[Z_ - Z1 + dz_, X_ - X1 + dx_] == 'minecraft:stone':
                        walk[Z_ - Z1 + dz_, X_ - X1 + dx_] = True


def bfs(start, goals, ok):
    sz, sx = start[1] - Z1, start[0] - X1
    seen = np.zeros(ok.shape, bool)
    # snap the start to the nearest walkable cell
    best = min(((abs(a) + abs(b), sz + a, sx + b) for a in range(-4, 5) for b in range(-4, 5) if ok[sz + a, sx + b]), default=None)
    if best is None:
        return {g: None for g in goals}
    q = deque([(best[1], best[2])]); seen[best[1], best[2]] = True
    while q:
        z, x = q.popleft()
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                n = (z + a, x + b)
                if 0 <= n[0] < ok.shape[0] and 0 <= n[1] < ok.shape[1] and ok[n] and not seen[n]:
                    seen[n] = True; q.append(n)
    res = {}
    for g in goals:
        gz, gx = g[1] - Z1, g[0] - X1
        res[g] = bool(seen[max(gz - 4, 0):gz + 5, max(gx - 4, 0):gx + 5].any())
    return res


r1 = bfs((540, 470), [(500, 600), (516, 612), (1500, 1500)], walk)
out['roads_bfs'] = {f'{k[0]},{k[1]}': v for k, v in r1.items()}
cl = json.load(open(C.W_NEW + 'roads.json', encoding='utf-8'))['roads']
pts = next(r for r in cl if r['id'] == 'treyni_eurazania_link')['points']
samp, okc = 0, 0
s_acc = 0.0
for a, b in zip(pts, pts[1:]):
    seg = math.hypot(b[0] - a[0], b[1] - a[1])
    t = 0.0
    while t < seg:
        if s_acc <= 0:
            x, z = a[0] + (b[0] - a[0]) * t / seg, a[1] + (b[1] - a[1]) * t / seg
            X, Z = int(math.floor(x + 0.5)), int(math.floor(z + 0.5))
            blk = rb[Z - Z1, X - X1]
            samp += 1; okc += blk in ('minecraft:dirt_path', 'minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:cobblestone_slab')
            s_acc = 8.0
        step = min(1.0, seg - t); t += step; s_acc -= step
out['trail_samples_every_8'] = f'{okc}/{samp}'
json.dump(out, open(C.HERE + 'verify.json', 'w'), indent=1, default=str)
print(json.dumps(out, default=str)[:3000])
