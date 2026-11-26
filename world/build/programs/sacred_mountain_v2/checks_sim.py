"""checks on a volume (the planned vol_after.npy, or a live capture npz): stair step check, 3D walk, floating blocks.
python checks_sim.py [vol_after.npy | after_blocks.npz]  -> checks_<name>.json"""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2'); sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_BUILT, CAT_GROUND, CAT_LOG, CAT_LEAF, CAT_VINE
src = sys.argv[1] if len(sys.argv) > 1 else 'vol_after.npy'
if src.endswith('.npy'):
    V = np.load(HERE + src); M = json.load(open(HERE + 'vol_after_pal.json')); pal = M['pal']; y0, x0, z0 = M['y0'], M['x0'], M['z0']
else:
    D = np.load(HERE + src, allow_pickle=True); V, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
plan = load_pkl('plan.pkl')
NY, NZ, NX = V.shape
PASS = ('air', 'short_grass', 'tall_grass', 'fern', 'dandelion', 'poppy', 'orchid', 'allium', 'bluet', 'tulip', 'daisy',
        'cornflower', 'lily_of_the_valley', 'rose_bush', 'peony', 'lilac', 'sunflower', '_door', 'carpet', 'torch', 'sign',
        'button', 'pressure_plate', 'rail', 'ladder', 'fence_gate', 'vine', 'lantern', 'chain', 'sapling',
        'snow[layers=1', 'snow[layers=2', 'dead_bush', 'sweet_berry_bush', 'pink_petals', 'leaf_litter', 'cobweb', 'light', 'banner', 'candle')
def _pass(p):
    n = p.split('{')[0]
    if n.split('[')[0] in ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'):
        return True
    return any(k in n for k in PASS if k != 'air') and 'mushroom_block' not in n and 'potted' not in n and 'stairs' not in n


passable = np.array([_pass(p) for p in pal])
fluid = np.array([p.startswith(('minecraft:water', 'minecraft:lava')) for p in pal])
res = {'source': src}
# 1. step check along the stair centre line and its 3-wide footprint
bad = []
P = plan['path']
for a, b in zip(P, P[1:]):
    if b[1] - a[1] > 1 or b[1] - a[1] < 0:
        bad.append(('step', a, b))
for (x, z), (fl, kind, fc, o) in plan['path_cells'].items():
    yi, zi, xi = fl - y0, z - z0, x - x0
    s = pal[V[yi, zi, xi]]
    if passable[V[yi, zi, xi]] or fluid[V[yi, zi, xi]]:
        bad.append(('no floor', [x, fl, z], s))
    for dy in (1, 2, 3):
        if not passable[V[yi + dy, zi, xi]]:
            bad.append(('headroom', [x, fl + dy, z], pal[V[yi + dy, zi, xi]]))
            break
res['stair'] = {'centre_cells': len(P), 'steps': sum(1 for p in P if p[3]), 'rise': P[-1][1] - P[0][1] + 1,
                'max_step': max(b[1] - a[1] for a, b in zip(P, P[1:])), 'footprint_cells': len(plan['path_cells']),
                'problems': len(bad), 'sample': bad[:12]}
print('stair', res['stair'])
# 2. walk (feet cells): stand = passable + passable above + solid (non-fluid) below; side moves up 1 / down 3
ya, yb = 100, min(y0 + NY - 2, 312)
sub = V[ya - y0:yb - y0 + 1]
Pm = passable[sub]; Fm = fluid[sub]
solid = ~Pm & ~Fm
stand = np.zeros_like(Pm)
stand[1:-1] = Pm[1:-1] & Pm[2:] & solid[:-2]
st = plan['walk_targets']['stair_start']
s = (st[1] - ya, st[2] - z0, st[0] - x0)
col = stand[:, s[1], s[2]]
k = int(np.argmin(np.where(col, np.abs(np.arange(len(col)) - s[0]), 999)))
R = np.zeros_like(stand); R[k, s[1], s[2]] = True
dist = np.full(stand.shape, -1, np.int32); dist[k, s[1], s[2]] = 0
it = 0
while True:
    it += 1
    N = np.zeros_like(R)
    for ax, sh in ((1, 1), (1, -1), (2, 1), (2, -1)):
        Rs = np.roll(R, sh, ax)
        if sh == 1:
            Rs[(slice(None),) * ax + (0,)] = False
        else:
            Rs[(slice(None),) * ax + (-1,)] = False
        for dy in (-1, 0, 1, 2, 3):
            M_ = np.roll(Rs, -dy, 0)
            if dy > 0:
                M_[-dy:] = False
            elif dy < 0:
                M_[:1] = False
            N |= M_
    N &= stand & ~R
    if not N.any() or it > 3000:
        break
    dist[N] = it
    R |= N


def reach(x, y, z):
    for dy in (0, -1, 1, 2):
        q = (y + dy - ya, z - z0, x - x0)
        if 0 <= q[0] < R.shape[0] and R[q]:
            return int(dist[q])
    return None


res['walk'] = {'start': st, 'targets': {n: reach(*c) for n, c in plan['walk_targets'].items()}}
# up-only check: every centre cell of the stair reached
miss = [p for p in P if reach(p[0], p[1] + 1, p[2]) is None]
res['walk']['stair_centre_cells_reached'] = len(P) - len(miss)
res['walk']['missed_sample'] = miss[:8]
print('walk', res['walk'])
# 3. floating: solid blocks not 26-connected to natural ground, after vs before (only the new ones count)
from floatfast import floating
ya2 = 60
fl = floating(V[ya2 - y0:], pal)
Db = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
Ab, by0, bpal = Db['arr'], int(Db['y0']), list(Db['pal'])
flb = np.zeros_like(fl)
fb = floating(Ab[ya2 - by0:], bpal)
flb[:fb.shape[0]] = fb
new = fl & ~flb
import collections
ys, zs, xs = np.nonzero(new)
res['floating'] = {'new_cells': int(new.sum()), 'before_cells': int(fb.sum()), 'after_cells': int(fl.sum()),
                   'by_block': collections.Counter(pal[V[y + ya2 - y0, z, x]].split('[')[0] for y, z, x in zip(ys, zs, xs)).most_common(10),
                   'sample': [[int(x + x0), int(y + ya2), int(z + z0), pal[V[y + ya2 - y0, z, x]]] for y, z, x in list(zip(ys, zs, xs))[:15]]}
print('floating', res['floating'])
json.dump(res, open(HERE + 'checks_' + src.split('.')[0] + '.json', 'w'), indent=1, default=str)
