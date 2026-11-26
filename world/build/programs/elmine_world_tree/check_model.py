"""Model checks before placement (and on a live capture after): water held by banks, walk BFS from the road hub to the
shrine, every house door, both side links; doors with a free side.  python check_model.py [after_blocks.npz]"""
import sys, pickle, json
from collections import deque
import numpy as np
from lv import *

p = pickle.load(open(HERE + 'plan.pkl', 'rb'))
info = p['info']
src = sys.argv[1] if len(sys.argv) > 1 else None
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A = D['arr'].astype(np.int32); Y0, X0, Z0 = int(D['y0']), int(D['x0']), int(D['z0']); pal = [str(s) for s in D['pal']]
IDX = {s: i for i, s in enumerate(pal)}
if src:
    L = np.load(HERE + src, allow_pickle=True)
    A2, ly0, lx0, lz0, lpal = L['arr'], int(L['y0']), int(L['x0']), int(L['z0']), [str(s) for s in L['pal']]
    for s in lpal:
        if s not in IDX:
            IDX[s] = len(pal); pal.append(s)
    m = np.array([IDX[s] for s in lpal])
    sl = A[ly0 - Y0:ly0 - Y0 + A2.shape[0], lz0 - Z0:lz0 - Z0 + A2.shape[1], lx0 - X0:lx0 - X0 + A2.shape[2]]
    sl[...] = m[A2]
else:
    for (x, y, z), s in p['edits'].items():
        if s not in IDX:
            IDX[s] = len(pal); pal.append(s)
        A[y - Y0, z - Z0, x - X0] = IDX[s]
NY, NZ, NX = A.shape
names = [s.split('[')[0] for s in pal]
water = np.array(['water' == n.split(':')[1] for n in names])[A]
air = np.array([n in ('minecraft:air', 'minecraft:cave_air') for n in names])[A]
# 1. water: no horizontal air/flowing neighbour at the same y
leak = 0
k, j, i = np.nonzero(water)
for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    jj, ii = np.clip(j + a, 0, NZ - 1), np.clip(i + b, 0, NX - 1)
    leak += int(air[k, jj, ii].sum())
below_air = int(air[np.clip(k - 1, 0, NY - 1), j, i].sum())
print('water cells', len(k), 'side air', leak, 'air below', below_air)
# 2. walk BFS
PASS = ('air', 'short_grass', 'carpet', 'vine', 'door', 'flower', 'daisy', 'bluet', 'cornflower', 'lily_of', 'tall_grass',
        'fern', 'poppy', 'dandelion', 'azure', 'oxeye', 'torch', 'pressure_plate', 'sign', 'button', 'rail', 'peony',
        'lilac', 'rose_bush', 'light', 'tulip', 'potted')
passable = np.array([any(t in n.split(':')[1] for t in PASS) and 'trapdoor' not in n for n in names])[A]
floor = ~passable & ~water & ~np.array(['lantern' in n or 'chain' in n for n in names])[A]
stand = np.zeros(A.shape, bool)
stand[1:-1] = floor[:-2] & passable[1:-1] & passable[2:]
hx, hz = -1456, 1489
start = None
for y in range(70, 90):
    if stand[y - Y0, hz - Z0, hx - X0]:
        start = (y, hz, hx); break
seen = {start: 0}
dq = deque([start])
jumps = 0
while dq:
    y, z, x = dq.popleft()
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, nz = x + dx, z + dz
        if not (X0 <= nx < X0 + NX and Z0 <= nz < Z0 + NZ):
            continue
        for dy in (0, 1, -1, -2, -3):
            ny = y + dy
            if not (Y0 + 1 <= ny < Y0 + NY - 2):
                continue
            if stand[ny - Y0, nz - Z0, nx - X0]:
                if dy == 1 and not passable[y + 2 - Y0, z - Z0, x - X0]:
                    continue
                q = (ny, nz, nx)
                if q not in seen:
                    seen[q] = seen[(y, z, x)] + 1
                    dq.append(q)
                break
print('walkable cells reached', len(seen))
cx, cz = info['centre']
targets = {'shrine': (cx, info['tops'][3] + 1, cz + 3)}
for name, pts in info['paths'].items():
    e = pts[-1] if name != 'elmine_tree_path' else pts[0]
    targets[name + ' end'] = (int(e[0]), None, int(e[1]))
doors = []
for s in p['structs']:
    for (x, y, z), st in s['cells'].items():
        if st.split('[')[0].endswith('_door') and 'half=lower' in st:
            doors.append((s['name'], x, y, z, st))
    if s['name'].startswith('elmine_pavilion'):
        ox, oy, oz = s['origin']
        targets[s['name']] = (ox + 3, oy + 1, oz + 3)
for (n, x, y, z, st) in doors:
    targets[f'{n} door {x},{y},{z}'] = (x, y, z)
res = {}
for t, (x, y, z) in targets.items():
    hit = [d for (yy, zz, xx), d in seen.items() if abs(xx - x) <= (1 if y else 2) and abs(zz - z) <= (1 if y else 2)
           and (y is None or abs(yy - y) <= 1)]
    res[t] = min(hit) if hit else None
bad = {t: v for t, v in res.items() if v is None}
print('targets', len(res), 'unreached', bad)
print(json.dumps(res)[:1500])
