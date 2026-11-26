"""checks on a volume (the planned vol_after.npy, or a live capture npz) over the capture box:
  walk   3D walk from the gate road (feet cells: passable + passable above + solid below; side moves up 1 / down 3):
         every door (lower half) in the quarter boxes reached, plus the plaza / hall / arena / NPC spots
  float  solid blocks not 26-connected to natural ground: new ones against before_blocks.npz
  water  water cells with an open side (air / passable non-fluid beside or below): new ones against before
python checks.py [vol_after.npy | after_blocks.npz]  -> checks_<name>.json"""
import sys, json, collections
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from lq import *
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT
from floatfast import floating
src = sys.argv[1] if len(sys.argv) > 1 else 'vol_after.npy'
if src.endswith('.npy'):
    V = np.load(HERE + src); m = json.load(open(HERE + 'vol_after_pal.json')); pal, y0, x0, z0 = m['pal'], m['y0'], m['x0'], m['z0']
else:
    D = np.load(HERE + src, allow_pickle=True); V, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(p) for p in D['pal']]
plan = load_pkl('plan.pkl')
NY, NZ, NX = V.shape
PASS = ('short_grass', 'tall_grass', 'fern', 'dandelion', 'poppy', 'orchid', 'allium', 'bluet', 'tulip', 'daisy',
        'cornflower', 'lily_of_the_valley', 'rose_bush', 'peony', 'lilac', 'sunflower', '_door', 'carpet', 'torch', 'sign',
        'button', 'pressure_plate', 'rail', 'ladder', 'fence_gate', 'vine', 'lantern', 'chain', 'sapling',
        'snow[layers=1', 'dead_bush', 'pink_petals', 'leaf_litter', 'light', 'banner', 'candle', 'flower_pot', 'potted_')


def _pass(p):
    n = p.split('{')[0]
    if n.split('[')[0] in ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'):
        return True
    if 'trapdoor' in n:
        return 'open=true' in n
    return any(k in n for k in PASS) and 'mushroom_block' not in n and 'stairs' not in n


passable = np.array([_pass(p) for p in pal])
fluid = np.array([p.split('[')[0] in ('minecraft:water', 'minecraft:lava', 'minecraft:bubble_column') for p in pal])
ladder = np.array(['minecraft:ladder' in p for p in pal])
isdoor = np.array(['_door[' in p and 'trapdoor' not in p and 'half=lower' in p for p in pal])
res = {'source': src}
# ---------------- walk
ya, yb = 55, min(y0 + NY - 2, 120)
sub = V[ya - y0:yb - y0 + 1]
Pm = passable[sub]; Fm = fluid[sub]
solid = ~Pm & ~Fm
stand = np.zeros_like(Pm)
stand[1:-1] = Pm[1:-1] & Pm[2:] & solid[:-2]
Ld = ladder[sub]
stand[1:-1] |= Ld[1:-1] & Pm[2:]
start = (1340, 71, 1310)
col = stand[:, start[2] - z0, start[0] - x0]
k = int(np.argmin(np.where(col, np.abs(np.arange(len(col)) - (start[1] - ya)), 999)))
R = np.zeros_like(stand); R[k, start[2] - z0, start[0] - x0] = True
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
    # climbing: up / down inside ladder columns
    up = np.zeros_like(R); up[1:] = R[:-1] & (Ld[1:] | Ld[:-1])
    dn = np.zeros_like(R); dn[:-1] = R[1:] & (Ld[:-1] | Ld[1:])
    N |= up | dn
    N &= stand & ~R
    if not N.any() or it > 4000:
        break
    R |= N


def reach(x, y, z, tol=(0, -1, 1)):
    for dy in tol:
        q = (y + dy - ya, z - z0, x - x0)
        if 0 <= q[0] < R.shape[0] and 0 <= q[1] < NZ and 0 <= q[2] < NX and R[q]:
            return True
    return False


boxes = plan['boxes']
qx1 = min(b[0] for b in boxes.values()) - 2; qx2 = max(b[2] for b in boxes.values()) + 2
qz1 = min(b[1] for b in boxes.values()) - 2; qz2 = max(b[3] for b in boxes.values()) + 2
doors = []
ys_, zs_, xs_ = np.nonzero(isdoor[V])
for y, z, x in zip(ys_, zs_, xs_):
    X, Y, Z = int(x + x0), int(y + y0), int(z + z0)
    if qx1 <= X <= qx2 and qz1 <= Z <= qz2:
        doors.append((X, Y, Z, reach(X, Y, Z, (0,))))
bad = [d[:3] for d in doors if not d[3]]
res['doors'] = {'total': len(doors), 'reached': len(doors) - len(bad), 'unreached': bad}
spots = {}
for kk, v in plan['npc'].items():
    if isinstance(v, list) and v and isinstance(v[0], dict):
        for s in v:
            spots[s['stall'] + ' keeper'] = s['keeper_feet']; spots[s['stall'] + ' customer'] = s['customer_feet']
    else:
        spots[kk] = v
res['spots'] = {kk: reach(*v) for kk, v in spots.items()}
print('doors', res['doors']['total'], 'unreached', bad)
print('spots unreached', [kk for kk, v in res['spots'].items() if not v])
# ---------------- floating
ya2 = 50
fl = floating(V[ya2 - y0:], pal)
Db = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
Ab, by0, bpal = Db['arr'], int(Db['y0']), [str(p) for p in Db['pal']]
fb = floating(Ab[ya2 - by0:], bpal)
new = fl & ~fb
ys, zs, xs = np.nonzero(new)
res['floating'] = {'new_cells': int(new.sum()), 'before_cells': int(fb.sum()), 'after_cells': int(fl.sum()),
                   'by_block': collections.Counter(pal[V[y + ya2 - y0, z, x]].split('[')[0] for y, z, x in zip(ys, zs, xs)).most_common(10),
                   'sample': [[int(x + x0), int(y + ya2), int(z + z0), pal[V[y + ya2 - y0, z, x]]] for y, z, x in list(zip(ys, zs, xs))[:15]]}
print('floating', res['floating']['new_cells'], res['floating']['by_block'][:5], res['floating']['sample'][:6])


# ---------------- water open sides
def open_water(Vv, pp):
    wat = np.array([q.split('[')[0] == 'minecraft:water' for q in pp])[Vv]
    opn = np.array([category(q) in (CAT_AIR, CAT_PLANT) and q.split('[')[0] != 'minecraft:water' for q in pp])[Vv]
    o = np.zeros_like(wat)
    o[:, 1:] |= opn[:, :-1]; o[:, :-1] |= opn[:, 1:]; o[:, :, 1:] |= opn[:, :, :-1]; o[:, :, :-1] |= opn[:, :, 1:]
    o[1:] |= opn[:-1]
    return wat & o


ow = open_water(V[ya2 - y0:], pal)
owb = open_water(Ab[ya2 - by0:], bpal)
hh = min(ow.shape[0], owb.shape[0])
neww = ow[:hh] & ~owb[:hh]
ys, zs, xs = np.nonzero(neww)
res['water'] = {'new_open': int(neww.sum()), 'before_open': int(owb.sum()),
                'sample': [[int(x + x0), int(y + ya2), int(z + z0)] for y, z, x in list(zip(ys, zs, xs))[:15]]}
print('water new open', res['water'])
lava = np.array([q.startswith('minecraft:lava') for q in pal])[V]
res['lava_cells'] = int(lava.sum())
json.dump(res, open(HERE + 'checks_' + src.split('.')[0] + '.json', 'w'), indent=1, default=str)
