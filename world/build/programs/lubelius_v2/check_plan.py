"""plan sanity: edits that overwrite existing built (non-natural) blocks, by area; edits outside the snapshot"""
import sys, collections
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2'); sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import load_pkl
import numpy as np
from engine import category, CAT_BUILT
D = np.load('world/build/programs/lubelius_v2/before_blocks.npz', allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
cat = np.array([category(s) for s in pal])
p = load_pkl('plan.pkl')
hit = collections.Counter(); ex = []
for (x, y, z), s in p['edits'].items():
    yi, zi, xi = y - y0, z - z0, x - x0
    if not (0 <= yi < A.shape[0] and 0 <= zi < A.shape[1] and 0 <= xi < A.shape[2]):
        hit['outside_snapshot'] += 1; continue
    o = pal[A[yi, zi, xi]]
    if cat[A[yi, zi, xi]] == CAT_BUILT:
        hit[(o.split('[')[0], s.split('[')[0])] += 1
        if len(ex) < 15: ex.append(((x, y, z), o[:40], s[:40]))
print(sum(v for k, v in hit.items() if k != 'outside_snapshot'), 'built cells overwritten;', hit.most_common(12))
print(ex)
