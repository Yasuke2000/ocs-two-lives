"""Ground flood fill (review/scan.py method) over boxes: floating clusters of logs/leaves and trunk gaps.
python float_check.py x1 z1 x2 z2 [y1 y2]  (boxes larger than 96 x 96 are split)"""
import os, sys, json
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
sys.path.insert(0, 'world/build/review'); sys.path.insert(1, 'world/build/programs/fix_eurazania')
import common as C  # noqa
import scan


def check(x1, z1, x2, z2, y1=None, y2=None):
    if y1 is None:
        hm = C.heightmap(x1, z1, x2, z2, 'world')
        hh = hm['h'][hm['h'] > -9000]
        tm = C.heightmap(x1, z1, x2, z2, 'terrain')
        y1, y2 = int(tm['h'][tm['h'] > -9000].min()) - 3, int(hh.max()) + 1
    v = scan.Vol(x1, y1, z1, x2, y2, z2)
    fl = scan.floating(v)
    tg = scan.trunk_gaps(v)
    treeish = [c for c in fl if any(k.endswith(('_log', '_leaves', 'vine', 'cocoa')) for k in c['blocks'])]
    return dict(box=[x1, z1, x2, z2, y1, y2], floating=len(fl), floating_tree=len(treeish),
                examples=[(c['from'], c['n'], c['blocks']) for c in treeish[:4]], trunk_gaps=len(tg) if isinstance(tg, list) else tg)


if __name__ == '__main__':
    a = [int(v) for v in sys.argv[1:]]
    x1, z1, x2, z2 = a[:4]
    out = []
    for bx in range(x1, x2 + 1, 96):
        for bz in range(z1, z2 + 1, 96):
            out.append(check(bx, bz, min(bx + 95, x2), min(bz + 95, z2), *a[4:]))
    for o in out:
        print(json.dumps(o)[:400])
