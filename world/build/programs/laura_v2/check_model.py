"""Pre-apply check of plan.pkl on the snapshot model (and, with --live <npz>, of a live re-read):
floating components (26-connected solids not connected to the ground), terrain cliffs made by grading, doors with both
sides blocked, hanging lanterns without a chain, lava. python check_model.py [plan.pkl] [--live after.npz]"""
import sys
import numpy as np
from lv import *
from engine import Site, category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_LEAF, CAT_VINE

plan_name = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'plan.pkl'
live = sys.argv[sys.argv.index('--live') + 1] if '--live' in sys.argv else None
base = live or 'before_blocks.npz'
S = Site(base)
p = load_pkl(plan_name)
E = {} if live else p['edits']
# model array of names (palette indices extended by the edit states)
A = S.A.copy()
pal = list(S.pal)
pidx = {s: i for i, s in enumerate(pal)}
for (x, y, z), s in E.items():
    if s not in pidx:
        pidx[s] = len(pal); pal.append(s)
    zi, xi, yi = z - S.z0, x - S.x0, y - S.y0
    if 0 <= zi < S.NZ and 0 <= xi < S.NX and 0 <= yi < S.NY:
        A[yi, zi, xi] = pidx[s]
cat = np.array([category(s) for s in pal], np.uint8)
C3 = cat[A]
solid = (C3 != CAT_AIR) & (C3 != CAT_WATER) & (C3 != CAT_LAVA)
# edited bbox (columns touched), + margin 4
ks = np.array(list(p['edits'].keys()))
bx1, by1, bz1 = ks.min(0) - [S.x0, S.y0, S.z0] - 4
bx2, by2, bz2 = ks.max(0) - [S.x0, S.y0, S.z0] + 4
bx1, bz1, by1 = max(bx1, 0), max(bz1, 0), max(by1, 0)
sl = (slice(0, min(by2 + 1, S.NY)), slice(bz1, bz2 + 1), slice(bx1, bx2 + 1))
sol = solid[sl]
con = np.zeros_like(sol)
con[0] = sol[0]
# also everything touching the box sides counts as grounded (the world continues outside)
con[:, 0, :] |= sol[:, 0, :]; con[:, -1, :] |= sol[:, -1, :]; con[:, :, 0] |= sol[:, :, 0]; con[:, :, -1] |= sol[:, :, -1]
it = 0
while True:
    it += 1
    n = con.copy()
    n[1:] |= con[:-1]; n[:-1] |= con[1:]
    n[:, 1:] |= con[:, :-1]; n[:, :-1] |= con[:, 1:]
    n[:, :, 1:] |= con[:, :, :-1]; n[:, :, :-1] |= con[:, :, 1:]
    # 26-connectivity: also the 12 edge diagonals in the horizontal plane and vertical-diagonals
    for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        n |= np.roll(np.roll(con, a, 1), b, 2)
        n |= np.roll(np.roll(con, a, 0), b, 1)
        n |= np.roll(np.roll(con, a, 0), b, 2)
    n &= sol
    if (n == con).all() or it > 600:
        break
    con = n
flo = sol & ~con
ys, zs, xs = np.nonzero(flo)
fl_cells = [(int(x + bx1 + S.x0), int(y + S.y0), int(z + bz1 + S.z0)) for y, z, x in zip(ys, zs, xs)]
edited = set(p['edits'].keys())
fl_ours = [c for c in fl_cells if c in edited or any((c[0] + dx, c[1] + dy, c[2] + dz) in edited
                                                       for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1))]
from collections import Counter
print('floating cells', len(fl_cells), 'near our edits', len(fl_ours),
      Counter(pal[A[c[1] - S.y0, c[2] - S.z0, c[0] - S.x0]].split('[')[0] for c in fl_ours).most_common(8))
print('  samples', fl_ours[:12])
# doors
bad = []
for q in p['placed']:
    if not q.get('door') or q['template'].startswith(('dwarf_field', 'dwarf_village')):
        continue
    x, y, z = q['door']
    st = pal[A[y - S.y0, z - S.z0, x - S.x0]]
    if '_door' not in st:
        bad.append((q['name'], 'no door at', (x, y, z), st)); continue
    f = st.split('facing=')[1].split(',')[0].rstrip(']')
    dx, dz = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}[f]
    sides = []
    for sgn in (1, -1):
        c1 = C3[y - S.y0, z + sgn * dz - S.z0, x + sgn * dx - S.x0]
        c2 = C3[y + 1 - S.y0, z + sgn * dz - S.z0, x + sgn * dx - S.x0]
        sides.append(c1 in (CAT_AIR, CAT_PLANT) and c2 in (CAT_AIR, CAT_PLANT))
    if not any(sides):
        bad.append((q['name'], 'blocked', (x, y, z)))
print('doors', sum(1 for q in p['placed'] if q.get('door')), 'bad', len(bad), bad[:8])
# all doors in edits (any template door, interior included) with both sides blocked
nb = 0
for (x, y, z), s in p['edits'].items():
    if '_door' in s and 'half=lower' in s:
        f = s.split('facing=')[1].split(',')[0].rstrip(']')
        dx, dz = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}[f]
        ok = any(C3[y - S.y0, z + sg * dz - S.z0, x + sg * dx - S.x0] in (CAT_AIR, CAT_PLANT) for sg in (1, -1))
        nb += not ok
print('all placed door blocks with both sides blocked:', nb)
# hanging lanterns
hl = [(k, pal[A[k[1] + 1 - S.y0, k[2] - S.z0, k[0] - S.x0]].split('[')[0]) for k, s in p['edits'].items()
      if 'lantern' in s and 'hanging=true' in s]
print('hanging lanterns', len(hl), 'without chain above', [h for h in hl if 'chain' not in h[1]][:10])
sl_ = [(k) for k, s in p['edits'].items() if 'lantern' in s and 'hanging=false' in s and
       C3[k[1] - 1 - S.y0, k[2] - S.z0, k[0] - S.x0] in (CAT_AIR, CAT_WATER)]
print('standing lanterns on air', len(sl_), sl_[:5])
lava = int((C3[sl] == CAT_LAVA).sum())
print('lava cells in the box', lava)
# cliffs made by grading (natural terrain columns only)
T, G = p['T'], p['G']
graded = T != G
dT = np.maximum(np.abs(np.diff(T, axis=0, prepend=T[:1])), np.abs(np.diff(T, axis=1, prepend=T[:, :1])))
cl = graded & (dT >= 3)
print('graded columns', int(graded.sum()), 'with a >= 3 step to a neighbour', int(cl.sum()))
zz, xx = np.nonzero(cl)
print('  samples', [(int(x + S.x0), int(z + S.z0), int(T[z, x])) for z, x in list(zip(zz, xx))[:10]])
save_pkl(dict(floating=fl_ours, cliffs=[(int(x + S.x0), int(z + S.z0)) for z, x in zip(zz, xx)], doors_bad=bad), 'check_model.pkl')
