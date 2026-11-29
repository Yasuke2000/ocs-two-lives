"""PLAN job 2 orchards: on each pad a 24 x 24 oak-fence plot (gate on the side facing eurazania_road, a 1-wide dirt_path lane
to the nearest road cell), 4 x 4 fruit trees (oak trunk, oak leaves mixed with flowering azalea leaves). A small tree
already standing in a plot is felled first. One job per pad (fix_shapes on so fences connect); resumable via state.json.
python orchard.py dry|place"""
import sys, json, pickle, random
from collections import deque
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C

mode = sys.argv[1]
dry = mode != 'place'
S = pickle.load(open(C.HERE + 'surf_eur.pkl', 'rb'))
FT = np.load(C.HERE + 'foot_eur.npz')
fx, fz = [int(v) for v in FT['origin']]
HARD = FT['box'] | FT['cells']
AIR = 'minecraft:air'
AIRS = {AIR, 'minecraft:cave_air', None}
SOFT = {'minecraft:short_grass', 'minecraft:tall_grass', 'minecraft:fern', 'minecraft:dandelion', 'minecraft:poppy',
        'minecraft:dead_bush', 'minecraft:vine', 'minecraft:azure_bluet', 'minecraft:oxeye_daisy', 'minecraft:cornflower'}
GROUND = {'minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:podzol', 'minecraft:sand',
          'minecraft:gravel', 'minecraft:stone', 'minecraft:dirt_path', 'minecraft:sandstone'}
st = C.load_state()
out = []
for k, p in enumerate(S['pads']):
    cx, cz = p['c']
    tag = f'{cx},{cz}'
    if not dry and tag in st.get('orchards', {}):
        continue
    x1, z1, x2, z2 = cx - 12, cz - 12, cx + 11, cz + 11
    wx1, wz1, wx2, wz2 = cx - 31, cz - 31, cx + 31, cz + 31
    T = C.heightmap(wx1, wz1, wx2, wz2, 'terrain')
    Hh, Tb = T['h'], T['b']
    y1 = int(Hh[(Tb != None)].min()) - 3  # noqa: E711
    blk = C.read_blocks(wx1, wz1, wx2, wz2, y1, y1 + 40)

    def g(x, y, z):
        yy = y - y1
        return blk[yy, z - wz1, x - wx1] if 0 <= yy < blk.shape[0] else AIR
    edits = {}
    stats = {'felled_trees': 0, 'fence': 0, 'gate': 0, 'lane': 0, 'fruit_trees': 0}
    # fell small trees whose trunk stands in the plot (+2)
    names = blk.astype(str)
    LOG = np.char.endswith(names, '_log'); LEAF = np.char.endswith(names, '_leaves')
    ny, nz, nx = blk.shape
    lab = np.zeros(blk.shape, np.int32); kill = [False]
    for s in zip(*np.nonzero(LOG)):
        if lab[s]:
            continue
        cid = len(kill); lab[s] = cid; q = [s]; vox = []
        while q:
            c = q.pop(); vox.append(c)
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        n = (c[0] + dy, c[1] + dz, c[2] + dx)
                        if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LOG[n] and not lab[n]:
                            lab[n] = cid; q.append(n)
        base = min(vox)
        bx, bz = wx1 + base[2], wz1 + base[1]
        kill.append(x1 - 2 <= bx <= x2 + 2 and z1 - 2 <= bz <= z2 + 2)
    dq = deque((c, 0) for c in zip(*np.nonzero(LOG)))
    while dq:
        (y, z, x), d = dq.popleft()
        if d >= 6:
            continue
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (y + dy, z + dz, x + dx)
            if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LEAF[n] and not lab[n]:
                lab[n] = lab[y, z, x]; dq.append((n, d + 1))
    K = np.array(kill)[lab] & (LOG | LEAF)
    for y, z, x in zip(*np.nonzero(K)):
        edits[(wx1 + x, y1 + y, wz1 + z)] = AIR
    for (X, Y, Z) in list(edits):
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            yy, zz, xx = Y - y1 + dy, Z - wz1 + dz, X - wx1 + dx
            while 0 <= yy < ny and 0 <= zz < nz and 0 <= xx < nx and blk[yy, zz, xx] in ('minecraft:vine', 'minecraft:cocoa'):
                edits[(wx1 + xx, y1 + yy, wz1 + zz)] = AIR; yy -= 1
    stats['felled_trees'] = int(sum(kill))

    def ground(x, z):
        for y in range(y1 + 39, y1, -1):
            b = edits.get((x, y, z), g(x, y, z))
            if b in GROUND:
                return y
        return None
    # nearest road cell (dirt_path outside the plot) and the gate on the facing side
    best = None
    for z in range(wz1, wz2 + 1):
        for x in range(wx1, wx2 + 1):
            if Tb[z - wz1, x - wx1] == 'minecraft:dirt_path' and not (x1 - 1 <= x <= x2 + 1 and z1 - 1 <= z <= z2 + 1):
                d = (x - cx) ** 2 + (z - cz) ** 2
                if best is None or d < best[0]:
                    best = (d, x, z)
    _, rx, rz = best
    if abs(rx - cx) >= abs(rz - cz):
        gx, gz = (x2 if rx > cx else x1), int(np.clip(rz, z1 + 3, z2 - 3))
        facing = 'east' if rx > cx else 'west'
    else:
        gx, gz = int(np.clip(rx, x1 + 3, x2 - 3)), (z2 if rz > cz else z1)
        facing = 'south' if rz > cz else 'north'
    # fence ring
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x not in (x1, x2) and z not in (z1, z2):
                continue
            if HARD[z - fz, x - fx]:
                continue
            gy = ground(x, z)
            if gy is None or g(x, gy, z) == 'minecraft:dirt_path':
                continue
            if (x, z) == (gx, gz):
                edits[(x, gy + 1, z)] = f'minecraft:oak_fence_gate[facing={facing},open=false,in_wall=false,powered=false]'
                edits[(x, gy, z)] = 'minecraft:dirt_path'
                stats['gate'] += 1
            else:
                edits[(x, gy + 1, z)] = 'minecraft:oak_fence'
                stats['fence'] += 1
    # lane: 4-connected steps from the cell outside the gate to the road cell
    ox, oz = gx + (1 if facing == 'east' else -1 if facing == 'west' else 0), gz + (1 if facing == 'south' else -1 if facing == 'north' else 0)
    x, z = ox, oz
    for _ in range(80):
        if Tb[z - wz1, x - wx1] == 'minecraft:dirt_path':
            break
        gy = ground(x, z)
        if gy is not None and not HARD[z - fz, x - fx]:
            edits[(x, gy, z)] = 'minecraft:dirt_path'
            if edits.get((x, gy + 1, z), g(x, gy + 1, z)) in SOFT:
                edits[(x, gy + 1, z)] = AIR
            stats['lane'] += 1
        if abs(rx - x) >= abs(rz - z) and rx != x:
            x += 1 if rx > x else -1
        elif rz != z:
            z += 1 if rz > z else -1
        else:
            break
    # 4 x 4 fruit trees
    rng = random.Random(cx * 7919 + cz)
    for a in (-9, -3, 3, 9):
        for b in (-9, -3, 3, 9):
            tx, tz = cx + a, cz + b
            gy = ground(tx, tz)
            if gy is None or edits.get((tx, gy, tz), g(tx, gy, tz)) not in ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt'):
                continue
            edits[(tx, gy, tz)] = 'minecraft:grass_block'
            h = rng.randint(4, 5)
            cells = {}
            for k_ in range(h):
                cells[(tx, gy + 1 + k_, tz)] = 'minecraft:oak_log'
            for dy, r in ((h - 1, 2), (h, 2), (h + 1, 1), (h + 2, 0)):
                for u in range(-r, r + 1):
                    for v in range(-r, r + 1):
                        if r == 2 and abs(u) == 2 and abs(v) == 2:
                            continue
                        if r == 1 and abs(u) == 1 and abs(v) == 1 and rng.random() < 0.5:
                            continue
                        c = (tx + u, gy + dy, tz + v)
                        if c not in cells:
                            cells[c] = ('minecraft:flowering_azalea_leaves[persistent=true]' if rng.random() < 0.35
                                        else 'minecraft:oak_leaves[persistent=true]')
            ok = all(edits.get(c, g(*c)) in AIRS | SOFT for c, bl in cells.items() if bl.endswith('_log'))
            if not ok:
                continue
            for c, bl in cells.items():
                if edits.get(c, g(*c)) in AIRS | SOFT:
                    edits[c] = bl
            stats['fruit_trees'] += 1
    res, job = C.post_job(edits, f'fix_eurazania orchard {tag}', dry, fix_shapes=True)
    print(tag, 'gate', (gx, gz, facing), 'road', (rx, rz), stats, 'cells', len(edits), res.get('id') if not dry else res.get('cells_changed'))
    if not dry:
        st = C.load_state(); st.setdefault('orchards', {})[tag] = {'job': res.get('id'), 'gate': [gx, gz, facing], 'stats': stats}
        C.save_state(st)
