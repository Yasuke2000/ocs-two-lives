"""Job quarts from the rasters: every pixel where pack biome.png differs from the pre-F1 copy, minus laura_v2's palace /
town / fields blobs. -> plan.json {job: [[x, z, old, new], ...]}.  python plan.py"""
import sys, json
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania'); sys.path.insert(1, 'world/build/programs/source_sync')
import common as C
import f1

new, pn = C.biome_raster(C.W_NEW)
old, po = C.biome_raster(C.W_OLD)
NN, NO = np.array(pn, object), np.array(po, object)
nn, on = NN[new], NO[old]
diff = nn != on
J, I = np.nonzero(diff)
X, Z = C.X0 + I * 4, C.Z0 + J * 4
print('diff px total', len(X))

# laura_v2's quarts (f1 "Laura v2" step): town + fields blobs (plains), palace blob (savanna_plateau)
laura = np.zeros(new.shape, bool)
for k, box in enumerate((f1.TOWN_BOX, f1.FIELDS_BOX)):
    sl, XX, ZZ = f1.window(box)
    x1, z1, x2, z2 = box
    laura[sl] |= f1.blob(XX, ZZ, (x1 + x2) / 2, (z1 + z2) / 2, (x2 - x1) / 2, (z2 - z1) / 2, 18, f1.SEED + 10 + 2 * k)
cx, cz, r = f1.PALACE
sl, XX, ZZ = f1.window((cx - r - 64, cz - r - 64, cx + r + 64, cz + r + 64))
laura[sl] |= f1.blob(XX, ZZ, cx, cz, r, r, 15, f1.SEED + 14)
# E3 step alone (which pixels the ellipse rule changed) -> job 1 vs job 4
e3 = np.zeros(new.shape, bool)
sl, XX, ZZ = f1.window(f1.ELLIPSE_BOX)
e3[sl] = True
jobs = {'e3': [], 'e6': [], 'e5': [], 'lub': [], 'laura_v2_excluded': [], 'other': []}
for j, i, x, z in zip(J, I, X, Z):
    rec = [int(x), int(z), on[j, i], nn[j, i]]
    if laura[j, i]:
        jobs['laura_v2_excluded'].append(rec)
    elif x < -3000:
        jobs['lub'].append(rec)
    elif f1.MASSIF_BOX[0] <= x + 2 <= f1.MASSIF_BOX[2] and f1.MASSIF_BOX[1] <= z + 2 <= f1.MASSIF_BOX[3]:
        jobs['e6'].append(rec)
    elif e3[j, i] and (on[j, i] == 'tensura:barren_land' or z + 2 < 1092 or nn[j, i] in ('minecraft:savanna_plateau',) and on[j, i] == 'tensura:barren_land'):
        jobs['e3'].append(rec)
    elif 600 <= x <= 1700:
        jobs['e5'].append(rec)
    else:
        jobs['other'].append(rec)
for k, v in jobs.items():
    if not v:
        print(k, 0); continue
    xs = [r[0] for r in v]; zs = [r[1] for r in v]
    cn, co = {}, {}
    for r in v:
        co[r[2]] = co.get(r[2], 0) + 1; cn[r[3]] = cn.get(r[3], 0) + 1
    print(k, len(v), 'bbox x', min(xs), max(xs) + 3, 'z', min(zs), max(zs) + 3, '\n  from', co, '\n  to', cn)
json.dump(jobs, open(C.HERE + 'plan.json', 'w'))
