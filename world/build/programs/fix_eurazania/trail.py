"""PLAN job 6: trail treyni_eurazania_link (roads.json centre line), 3 wide, terrain-following: dirt_path 70 % /
coarse_dirt 20 % / gravel 10 %, cobblestone_slab half steps on 1-block rises; 7-wide corridor cleared up to 4 above the
path (trees whose trunk stands in the corridor are felled whole: logs, their leaves, vines; mossy boulders in the path
cut down to ground level); oak junction sign at the north end.  python trail.py dry|place  -> trail_cells.json"""
import sys, json, math
from collections import deque
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C

mode = sys.argv[1]
dry = mode != 'place'
R = {r['id']: r for r in json.load(open(C.W_NEW + 'roads.json', encoding='utf-8'))['roads']}
P = R['treyni_eurazania_link']['points']
FT = np.load(C.HERE + 'foot_link.npz')
fx, fz = [int(v) for v in FT['origin']]
HARDm = FT['box'] | FT['cells']


def hard(x, z):
    zi, xi = z - fz, x - fx
    return 0 <= zi < HARDm.shape[0] and 0 <= xi < HARDm.shape[1] and HARDm[max(zi - 1, 0):zi + 2, max(xi - 1, 0):xi + 2].any()


def hard0(x, z):
    zi, xi = z - fz, x - fx
    return 0 <= zi < HARDm.shape[0] and 0 <= xi < HARDm.shape[1] and bool(HARDm[zi, xi])


dist = {}
for a, b in zip(P, P[1:]):
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 4))
    for t in range(n + 1):
        x = a[0] + (b[0] - a[0]) * t / n; z = a[1] + (b[1] - a[1]) * t / n
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                X, Z = int(math.floor(x + 0.5)) + dx, int(math.floor(z + 0.5)) + dz
                d = math.hypot(X - x, Z - z)
                if d < dist.get((X, Z), 99):
                    dist[(X, Z)] = d
path = {c for c, d in dist.items() if d <= 1.5}
corr = {c for c, d in dist.items() if d <= 3.5}
xs = [c[0] for c in corr]; zs = [c[1] for c in corr]
wx1, wx2, wz1, wz2 = min(xs) - 10, max(xs) + 10, min(zs) - 10, max(zs) + 10
y1, y2 = 62, 125
# read in z chunks (bridge cap 64^3 cells per read)
blk = np.empty((y2 - y1 + 1, wz2 - wz1 + 1, wx2 - wx1 + 1), dtype=object)
for za in range(wz1, wz2 + 1, 48):
    zb = min(za + 47, wz2)
    blk[:, za - wz1:zb - wz1 + 1, :] = C.read_blocks(wx1, za, wx2, zb, y1, y2)


def g(x, y, z):
    return blk[y - y1, z - wz1, x - wx1]


SOIL = {'minecraft:grass_block', 'minecraft:podzol', 'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:dirt_path',
        'minecraft:gravel', 'minecraft:rooted_dirt', 'minecraft:moss_block', 'minecraft:mud'}
GROUND = SOIL | {'minecraft:stone', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite', 'minecraft:mossy_cobblestone',
                 'minecraft:cobblestone'}
ny, nz, nx = blk.shape
names = blk.astype(str)
LOG = np.char.endswith(names, '_log')
LEAF = np.char.endswith(names, '_leaves')
GR = np.isin(blk, list(GROUND))
# ---- trees with a trunk base in the corridor
lab = np.zeros(blk.shape, np.int32)
comps = []
for start in zip(*np.nonzero(LOG)):
    if lab[start]:
        continue
    cid = len(comps) + 1
    lab[start] = cid
    q = [start]; vox = []; bases = []
    while q:
        c = q.pop(); vox.append(c)
        y, z, x = c
        if y > 0 and GR[y - 1, z, x]:
            bases.append(c)
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (y + dy, z + dz, x + dx)
                    if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LOG[n] and not lab[n]:
                        lab[n] = cid; q.append(n)
    inc = any((wx1 + b[2], wz1 + b[1]) in corr for b in bases)
    vx = [v[2] for v in vox]; vz = [v[1] for v in vox]
    edge = min(vx) == 0 or max(vx) == nx - 1 or min(vz) == 0 or max(vz) == nz - 1
    nearb = any(hard0(wx1 + v[2], wz1 + v[1]) for v in vox)
    comps.append(dict(fell=inc and not edge and not nearb, inc=inc, bases=bases, vox=vox, edge=edge, nearb=nearb))
    if inc and (edge or nearb):
        print('kept tree', 'edge' if edge else 'build', [(wx1 + b[2], y1 + b[0], wz1 + b[1]) for b in bases][:4])
dq = deque((c, 0) for c in zip(*np.nonzero(LOG)))
while dq:
    (y, z, x), d = dq.popleft()
    if d >= 6:
        continue
    cid = lab[y, z, x]
    for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        n = (y + dy, z + dz, x + dx)
        if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LEAF[n] and not lab[n]:
            lab[n] = cid; dq.append((n, d + 1))
kill = np.zeros(len(comps) + 1, bool)
for i, c in enumerate(comps):
    kill[i + 1] = c['fell']
edits = {}
AIR = 'minecraft:air'
M = kill[lab] & (LOG | LEAF)
for y, z, x in zip(*np.nonzero(M)):
    edits[(wx1 + x, y1 + y, wz1 + z)] = AIR
ATT = {'minecraft:vine', 'minecraft:cocoa', 'minecraft:glow_lichen'}
for (X, Y, Z) in list(edits):
    x, y, z = X - wx1, Y - y1, Z - wz1
    for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        n = (y + dy, z + dz, x + dx)
        if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and blk[n] in ATT:
            yy = n[0]
            while yy >= 0 and blk[yy, n[1], n[2]] in ATT:
                edits[(wx1 + n[2], y1 + yy, wz1 + n[1])] = AIR
                yy -= 1
felled = [c for c in comps if c['fell']]
kept = [c for c in comps if c['inc'] and not c['fell']]


# ---- ground per corridor column (top of natural soil, ignoring logs / boulders)
def top_soil(x, z):
    for y in range(y2 - 1, y1, -1):
        b = edits.get((x, y, z), g(x, y, z))
        if b in SOIL or b in ('minecraft:stone', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite'):
            return y, b
    return None, None


ground = {}
for (x, z) in corr:
    y, b = top_soil(x, z)
    if y is not None:
        ground[(x, z)] = y
# boulders (mossy cobblestone) in the path: cut down to the median ground of the soil round them
boulder = 0
for (x, z) in sorted(path):
    for y in range(y2 - 1, y1, -1):
        b = edits.get((x, y, z), g(x, y, z))
        if b in ('minecraft:mossy_cobblestone', 'minecraft:cobblestone'):
            nb = [ground[(x + a, z + c)] for a in range(-3, 4) for c in range(-3, 4) if (x + a, z + c) in ground]
            gy = int(np.median(nb)) if nb else y
            if y > gy:
                edits[(x, y, z)] = AIR; boulder += 1
            elif y == gy:
                ground[(x, z)] = gy
        elif b not in (AIR, 'minecraft:cave_air') and not b.endswith(('_leaves', '_log')) and b not in ATT:
            break
for (x, z) in path:
    ys = [y for y in range(y2 - 1, y1, -1) if edits.get((x, y, z), g(x, y, z)) in GROUND]
    if ys:
        ground[(x, z)] = ys[0]
# ---- surface
stats = {'path_cells': 0, 'dirt_path': 0, 'coarse_dirt': 0, 'gravel': 0, 'slabs': 0, 'cleared_above': 0,
         'skipped_build': 0, 'boulder_cells_cut': boulder, 'trees_felled': len(felled),
         'tree_log_cells': sum(len(c['vox']) for c in felled), 'tree_leaf_cells': int((M & LEAF).sum()),
         'trees_kept_edge_or_build': len(kept)}
PLANTS_OK = ('minecraft:short_grass', 'minecraft:tall_grass', 'minecraft:fern', 'minecraft:large_fern', 'minecraft:brown_mushroom',
             'minecraft:red_mushroom', 'minecraft:azure_bluet', 'minecraft:poppy', 'minecraft:dandelion', 'minecraft:sweet_berry_bush',
             'minecraft:lily_of_the_valley', 'minecraft:dead_bush', 'minecraft:moss_carpet', 'minecraft:pumpkin')
cells_out = []
for (x, z) in sorted(path):
    if hard(x, z):
        stats['skipped_build'] += 1; continue
    gy = ground.get((x, z))
    if gy is None:
        continue
    cur = edits.get((x, gy, z), g(x, gy, z))
    if cur == 'minecraft:dirt_path':
        pick = 'minecraft:dirt_path'
    else:
        r = float(C.lattice(np.array(x), np.array(z), 4711))
        below = g(x, gy - 1, z)
        pick = 'minecraft:dirt_path' if r < 0.7 else 'minecraft:coarse_dirt' if r < 0.9 else \
            ('minecraft:gravel' if below not in (AIR, 'minecraft:cave_air', 'minecraft:water') else 'minecraft:coarse_dirt')
        edits[(x, gy, z)] = pick
    stats['path_cells'] += 1
    stats[pick.split(':')[1]] += 1
    cells_out.append([int(x), int(z), int(gy) + 1])
for (x, z) in corr:
    gy = ground.get((x, z))
    if gy is None or hard(x, z):
        continue
    for y in range(gy + 1, gy + 5):
        b = edits.get((x, y, z), g(x, y, z))
        if b.endswith('_leaves') or b in PLANTS_OK or b in ATT:
            if edits.get((x, y, z)) != AIR:
                edits[(x, y, z)] = AIR; stats['cleared_above'] += 1
        elif b.endswith('_log') and (x, z) in path:
            print('log left in path at', x, y, z)
# half steps where the path rises one block
for (x, z) in path:
    gy = ground.get((x, z))
    if gy is None or hard(x, z):
        continue
    for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (x + a, z + c)
        if n in path and ground.get(n) == gy + 1 and edits.get((x, gy + 1, z), g(x, gy + 1, z)) in (AIR, 'minecraft:cave_air'):
            edits[(x, gy + 1, z)] = 'minecraft:cobblestone_slab[type=bottom]'
            edits[(x, gy, z)] = 'minecraft:dirt' if edits.get((x, gy, z)) == 'minecraft:dirt_path' else edits.get((x, gy, z), g(x, gy, z))
            stats['slabs'] += 1
            break
# junction sign east of the link mouth, south of treyni_marsh_trail; front faces west (eastbound walkers: Eurazania to the
# right = south, Tempest to the left), back faces east (westbound walkers)
sx, sz = 560, 477
sgy = int(ground.get((sx, sz)) or top_soil(sx, sz)[0])
front = "['{\"text\":\"\"}','{\"text\":\"Eurazania →\"}','{\"text\":\"Tempest ←\"}','{\"text\":\"\"}']"
back = "['{\"text\":\"\"}','{\"text\":\"← Eurazania\"}','{\"text\":\"Tempest →\"}','{\"text\":\"\"}']"
sign = ("minecraft:oak_sign[rotation=4,waterlogged=false]{front_text:{messages:%s},back_text:{messages:%s},is_waxed:1b}"
        % (front, back))
edits[(sx, sgy + 1, sz)] = sign
stats['sign'] = [sx, sgy + 1, sz]
print(json.dumps(stats))
json.dump(dict(cells=cells_out, stats=stats, felled=[[int(wx1 + c['bases'][0][2]), int(y1 + c['bases'][0][0]), int(wz1 + c['bases'][0][1])]
                                                      for c in felled if c['bases']]), open(C.HERE + 'trail_cells.json', 'w'))
st = C.load_state()
if not dry and st.get('trail'):
    print('trail already placed', st['trail']); sys.exit()
res, job = C.post_job(edits, 'fix_eurazania trail treyni_eurazania_link', dry)
print('job', res.get('id'), res.get('phase'), 'cells', len(edits), res if dry else '')
if not dry:
    st = C.load_state(); st['trail'] = {'job': res.get('id'), 'cells': len(edits), 'stats': stats}; C.save_state(st)
