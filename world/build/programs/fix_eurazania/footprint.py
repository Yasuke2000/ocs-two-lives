"""Build footprints per area from the bridge snapshots of every receipt job (the exact cells each job changed) plus the
compact build boxes (fully kept). -> foot_<area>.npz: cells[z,x] (columns any receipt job changed), box[z,x]."""
import sys, json
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C
import nbt
HIST = 'C:/ttl/own-world/server/world-ttl/ttl-bridge/history/'
AREAS = {'eur': (400, 850, 1700, 2310), 'lub': (-3700, -490, -3480, 90), 'link': (480, 440, 620, 650)}
boxes = json.load(open(C.HERE + 'boxes.json'))
SPARSE = ('cleanup', 'trail', '_path', 'link', 'road')
for n, (a, b, c, d) in AREAS.items():
    cells = np.zeros((d - b + 1, c - a + 1), bool)
    box = np.zeros_like(cells)
    used = []
    for o in boxes:
        x1, z1, x2, z2 = o['box']
        if x2 < a or x1 > c or z2 < b or z1 > d:
            continue
        sparse = o['trail'] or o['label'].lower().endswith('_extra') or any(s in o['label'].lower() for s in SPARSE)
        if not sparse:
            box[max(z1, b) - b:min(z2, d) - b + 1, max(x1, a) - a:min(x2, c) - a + 1] = True
        if o['job']:
            try:
                t = nbt.read_gzip(HIST + o['job'] + '.snapshot.nbt')
            except FileNotFoundError:
                print('no snapshot', o['job']); continue
            w, h, l = t['size']; ox, oy, oz = t['origin']
            arr = np.array(t['cells'], np.int32).reshape(h, l, w)
            col = (arr >= 0).any(0)
            zz, xx = np.nonzero(col)
            X, Z = xx + ox, zz + oz
            k = (X >= a) & (X <= c) & (Z >= b) & (Z <= d)
            cells[Z[k] - b, X[k] - a] = True
            used.append((o['rid'], o['label'], int(col.sum()), 'sparse' if sparse else 'box'))
    np.savez_compressed(C.HERE + f'foot_{n}.npz', cells=cells, box=box, origin=np.array([a, b]))
    print(n, 'job columns', int(cells.sum()), 'box columns', int(box.sum()))
    for u in used:
        if u[3] == 'sparse':
            print('   ', u)
