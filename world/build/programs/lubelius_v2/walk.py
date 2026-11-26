"""Walk test on a live capture: 3D flood over standable cells (passable cell with 2 of head room on a solid block),
moving to a side neighbour at most 1 block up (stairs/slabs/1-block steps) or up to 3 down. Starts on eurazania_road and
reports which targets (gate, palace hall, every placed door, plaza, yard, farm plots) are reached and the path length.
python walk.py <plan.pkl> <capture.npz> x1 z1 x2 z2 y1 y2 sx sy sz"""
import sys, json
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import *

plan = load_pkl(sys.argv[1])
D = np.load(HERE + sys.argv[2], allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
bx1, bz1, bx2, bz2, by1, by2 = [int(v) for v in sys.argv[3:9]]
start = tuple(int(v) for v in sys.argv[9:12])
PASS = ('air', 'short_grass', 'tall_grass', 'fern', 'dandelion', 'poppy', 'orchid', 'allium', 'bluet', 'tulip', 'daisy',
        'cornflower', 'lily_of_the_valley', 'rose_bush', 'peony', 'lilac', 'sunflower', '_door', 'carpet', 'torch', 'sign',
        'button', 'pressure_plate', 'rail', 'ladder', 'fence_gate', 'vine', 'flower_pot', 'lantern', 'chain', 'sapling',
        'snow[', 'dead_bush', 'sweet_berry_bush', 'wheat', 'carrots', 'potatoes', 'beetroots', 'pink_petals', 'leaf_litter',
        'mushroom', 'cobweb', 'light', 'banner', 'bell', 'skull', 'candle', 'redstone_wire', 'tripwire')
passable = np.array([any(k in p.split('{')[0] for k in PASS) and 'mushroom_block' not in p for p in pal])
fluid = np.array([p.startswith(('minecraft:water', 'minecraft:lava')) for p in pal])
ys, ye = by1 - y0, by2 - y0 + 1
sub = A[ys:ye, bz1 - z0:bz2 - z0 + 1, bx1 - x0:bx2 - x0 + 1]
P = passable[sub]; F = fluid[sub]
solid = ~P & ~F
stand = np.zeros_like(P)
stand[1:-1] = P[1:-1] & P[2:] & solid[:-2]
R = np.zeros_like(stand)
s = (start[1] - by1, start[2] - bz1, start[0] - bx1)
if not stand[s]:
    # nearest standable cell in the start column
    col = stand[:, s[1], s[2]]
    k = int(np.argmin(np.where(col, np.abs(np.arange(len(col)) - s[0]), 999)))
    s = (k, s[1], s[2])
R[s] = True
dist = np.full(stand.shape, -1, np.int32); dist[s] = 0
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
        for dy in (-1, 0, 1, 2, 3):      # target is dy lower (+) or higher (-1) than the source
            M = np.roll(Rs, -dy, 0)
            if dy > 0:
                M[-dy:] = False
            elif dy < 0:
                M[:1] = False
            N |= M
    N &= stand & ~R
    if not N.any() or it > 2000:
        break
    dist[N] = it
    R |= N


def reach(x, y, z):
    p = (y - by1, z - bz1, x - bx1)
    for dy in (0, -1, 1):
        q = (p[0] + dy, p[1], p[2])
        if 0 <= q[0] < R.shape[0] and 0 <= q[1] < R.shape[1] and 0 <= q[2] < R.shape[2] and R[q]:
            return int(dist[q])
    return None


out = {'start': list(start), 'reached_cells': int(R.sum()), 'iterations': it, 'targets': {}}
for name, c in plan.get('walk_targets', {}).items():
    out['targets'][name] = reach(*c)
doors = [q for q in plan['placed'] if q.get('door')]
nd = [(q['name'], reach(*q['door'])) for q in doors]
out['doors'] = len(nd); out['doors_reached'] = sum(1 for _, d in nd if d is not None)
out['doors_not_reached'] = [n for n, d in nd if d is None]
print(json.dumps(out, indent=0)[:1500])
json.dump(out, open(HERE + 'walk_' + sys.argv[1].replace('.pkl', '') + '.json', 'w'), indent=1)
