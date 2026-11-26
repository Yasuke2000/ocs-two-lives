"""Lore west pass 3 bonus: a few wheat field patches near Lubelius ("vast wheat-producing regions").
Flat, treeless, grass-only plots away from builds/roads; farmland[moisture=7] + wheat of mixed ages, two water rows per field.
python farms3.py find|dry|place"""
import sys, json, pickle
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
import plan2 as P2
import plan3 as P

HERE = 'world/build/programs/lore_west/'
FW, FL = 17, 11          # field size (x, z); water rows at z offsets 3 and 7
mode = sys.argv[1]
PL = pickle.load(open(HERE + 'plan3.pkl', 'rb'))
X1, Z1 = P.X1, P.Z1
H, WH, B, built, ch = PL['H'], PL['WH'], PL['B'], PL['built'], PL['change']
grass = (B == 'minecraft:grass_block') & ~ch & (WH <= H + 1)
ok = grass & ~P2.dilate(built, 8) & ~PL['treecol_near'] & ~P2.dilate(PL['water'], 3) & ~PL['EX']


def find():
    picks = []
    taken = np.zeros(ok.shape, bool)
    # two farming districts west/south-west of the holy city, inside the temperate core
    for (xa, xb, za, zb, want) in ((-4300, -3900, -760, -400, 5), (-4680, -4300, -760, -380, 4), (-4250, -3850, -1080, -800, 3)):
        cands = []
        for z in range(za, zb - FL, 3):
            for x in range(xa, xb - FW, 3):
                zi, xi = z - Z1, x - X1
                sl = np.s_[zi - 1:zi + FL + 1, xi - 1:xi + FW + 1]
                if not ok[sl].all() or taken[sl].any():
                    continue
                hh = H[sl]
                if hh.max() != hh.min() or hh.max() > 100:
                    continue
                cands.append((x, z, int(hh[0, 0])))
        # grow a patchwork: start at the first candidate, then neighbours within 60 blocks
        chosen = []
        rng = np.random.default_rng(len(picks) + 7)
        order = rng.permutation(len(cands)) if cands else []
        for i in order:
            x, z, y = cands[i]
            zi, xi = z - Z1, x - X1
            sl = np.s_[zi - 2:zi + FL + 2, xi - 2:xi + FW + 2]
            if taken[sl].any():
                continue
            if chosen and min(abs(x - c[0]) + abs(z - c[1]) for c in chosen) > 90:
                continue
            chosen.append((x, z, y))
            taken[sl] = True
            if len(chosen) >= want:
                break
        picks += chosen
    return picks


def field_edits(x0, z0, y, k):
    ed = {}
    for dz in range(FL):
        for dx in range(FW):
            x, z = x0 + dx, z0 + dz
            ed[(x, y + 1, z)] = 'minecraft:air'
            if dz in (3, 7):
                ed[(x, y, z)] = 'minecraft:water'
            else:
                ed[(x, y, z)] = 'minecraft:farmland[moisture=7]'
                age = (3 + k * 2 + (dx // 7)) % 5 + 3          # ages 3..7, varies per field and per strip
                ed[(x, y + 1, z)] = f'minecraft:wheat[age={age}]'
    return ed


if __name__ == '__main__':
    picks = find()
    print('fields', len(picks), picks)
    if mode == 'find':
        sys.exit()
    ids = []
    for k, (x, z, y) in enumerate(picks):
        ed = field_edits(x, z, y, k)
        xs = [c[0] for c in ed]; zs = [c[2] for c in ed]; ys = [c[1] for c in ed]
        ox, oy, oz = min(xs), min(ys), min(zs)
        w, h, l = max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1
        pal = sorted(set(ed.values()))
        arr = np.full((h, l, w), -1, np.int32)
        for (cx, cy, cz), b in ed.items():
            arr[cy - oy, cz - oz, cx - ox] = pal.index(b)
        flat = arr.ravel()
        starts = np.concatenate([[0], np.flatnonzero(np.diff(flat)) + 1])
        lens = np.diff(np.concatenate([starts, [len(flat)]]))
        job = {"dim": "minecraft:overworld", "origin": [ox, oy, oz], "size": [w, h, l], "palette": pal,
               "rle": [[int(a), int(flat[s])] for a, s in zip(lens, starts)], "dry_run": mode != 'place',
               "label": f'lore_west pass3 wheat field {x},{z}', "updates": "quiet", "fix_shapes": False}
        res = mcp_server._bridge().post("jobs", job)
        ids.append({"field": [x, z, y], "id": res.get("id"), "res": res if mode != 'place' else res.get('phase')})
    json.dump(ids, open(HERE + f'farms3_{mode}.json', 'w'), indent=1)
    print(ids[:2])
