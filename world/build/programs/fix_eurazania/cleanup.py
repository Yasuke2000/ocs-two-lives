"""Post-pass: ground flood fill (review/scan.py) over every tile where trees were felled (E5 mega jungle, the trail
corridor, orchard 1) and remove clusters made only of tree material (leaves, logs, vines, cocoa) that no longer touch the
ground. Resumable (state.json 'cleanup').  python cleanup.py dry|place"""
import sys, json
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania'); sys.path.insert(1, 'world/build/review')
import common as C
import scan

mode = sys.argv[1]
dry = mode != 'place'
st = C.load_state()
boxes = []
for k, v in st['surf:eur'].items():
    if v['stats'].get('mega_felled', 0) > 0:
        x, z = map(int, k.split(','))
        boxes.append((f'eur {k}', x - 12, z - 12, x + 51, z + 51))
boxes += [('trail a', 506, 462, 569, 525), ('trail b', 500, 520, 563, 583), ('trail c', 495, 570, 558, 625),
          ('orchard 932,948', 900, 916, 963, 979)]
FT = {n: np.load(C.HERE + f'foot_{n}.npz') for n in ('eur', 'link')}


def hard(x, z):
    for f in FT.values():
        ox, oz = [int(v) for v in f['origin']]
        m = f['box'] | f['cells']
        if 0 <= z - oz < m.shape[0] and 0 <= x - ox < m.shape[1] and m[z - oz, x - ox]:
            return True
    return False


TREEY = ('_leaves', '_log', 'vine', 'cocoa', 'glow_lichen')
done = st.get('cleanup', {})
tot = {'clusters_removed': 0, 'cells_removed': 0, 'clusters_kept': 0}
for tag, x1, z1, x2, z2 in boxes:
    if tag in done and not dry:
        continue
    tm = C.heightmap(x1, z1, x2, z2, 'terrain'); wm = C.heightmap(x1, z1, x2, z2, 'world')
    y1 = int(tm['h'][tm['h'] > -9000].min()) - 3; y2 = int(wm['h'].max()) + 1
    v = scan.Vol(x1, y1, z1, x2, y2, z2)
    fl = scan.floating(v)
    edits, kept = {}, 0
    for c in fl:
        if not all(k.endswith(TREEY) for k in c['blocks']) or c['cells'] is None:
            kept += 1; continue
        if any(hard(p[0], p[2]) for p in c['cells']):
            kept += 1; continue
        for p in c['cells']:
            edits[tuple(p)] = 'minecraft:air'
        tot['clusters_removed'] += 1
    tot['clusters_kept'] += kept
    tot['cells_removed'] += len(edits)
    jid = None
    if edits:
        res, job = C.post_job(edits, f'fix_eurazania cleanup {tag}', dry)
        jid = res.get('id')
    if not dry:
        st = C.load_state(); st.setdefault('cleanup', {})[tag] = {'job': jid, 'cells': len(edits), 'kept': kept}; C.save_state(st)
print(mode, 'boxes', len(boxes), tot)
