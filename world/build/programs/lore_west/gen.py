"""Lore west: per-tile surface edits (read real blocks, compute cell edits, post as bridge jobs).
python gen.py dry|place <area: lub|waste|all> [limit_tiles]    -> jobs_<area>.json
"""
import os, sys, json, pickle, random, time, math
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
import plan as P  # loads before.pkl, defines grid helpers

HERE = 'world/build/programs/lore_west/'
PL = pickle.load(open(HERE + 'plan.pkl', 'rb'))
H, B, WH, WB = P.H, P.B, P.W['h'], P.W['b']
X0, Z0, L, WD = P.X0, P.Z0, P.L, P.WD
kind, rnd, badl, gravel, bio, E, E6 = PL['kind'], PL['rnd'], PL['badl'], PL['gravel'], PL['bio'], PL['E'], PL['E6']
protect = PL['protect']
AIR = 'minecraft:air'
FLOWERS = ['minecraft:dandelion', 'minecraft:poppy', 'minecraft:cornflower', 'minecraft:azure_bluet', 'minecraft:oxeye_daisy']
TERRA = [(0.45, 'minecraft:terracotta'), (0.65, 'minecraft:red_terracotta'), (0.80, 'minecraft:orange_terracotta'), (0.90, 'minecraft:brown_terracotta'),
         (0.96, 'minecraft:light_gray_terracotta'), (1.01, 'minecraft:yellow_terracotta')]
rngh = lambda x, z, s: ((((x * 2654435761) ^ (z * 40503) ^ (s * 97)) * 2246822519) & 0xFFFFFFFF) / 4294967295.0


def get(x, z):
    return z - Z0, x - X0


# ---------------- trees (global pass, temperate only) ----------------
def make_trees():
    rng = random.Random(2026)
    water_near = P.dilate(B == 'minecraft:water', 2)
    cells = {}  # (x, y, z) -> block
    trunks = []
    ok_col = (kind == 1) & ~E6 & ~water_near & (B != 'minecraft:cactus') & (WH == H)
    S = 24
    for cz in range(-1100, -150, S):
        for cx in range(-4700, -3640, S):
            zi, xi = get(cx + S // 2, cz + S // 2)
            b = bio[zi, xi]
            pr = {'minecraft:taiga': 0.6, 'minecraft:forest': 0.6, 'minecraft:meadow': 0.15, 'minecraft:plains': 0.07}.get(b, 0.05)
            if rng.random() > pr:
                continue
            ccx, ccz = cx + rng.randrange(S), cz + rng.randrange(S)
            n = rng.randint(3, 7) if b in ('minecraft:taiga', 'minecraft:forest') else rng.randint(2, 4)
            for _ in range(n * 4):
                if n <= 0:
                    break
                x, z = ccx + rng.randint(-8, 8), ccz + rng.randint(-8, 8)
                if not (X0 <= x < X0 + WD and Z0 <= z < Z0 + L):
                    continue
                zi, xi = get(x, z)
                if not ok_col[zi, xi] or any((x - tx) ** 2 + (z - tz) ** 2 < 11 for tx, tz in trunks):
                    continue
                nb = H[max(0, zi - 1):zi + 2, max(0, xi - 1):xi + 2]
                if nb.max() - nb.min() > 2:
                    continue
                n -= 1
                trunks.append((x, z))
                r = rng.random()
                bb = bio[zi, xi]
                if bb == 'minecraft:taiga':
                    sp = 'spruce' if r < 0.8 else ('oak' if r < 0.9 else 'birch')
                elif bb == 'minecraft:forest':
                    sp = 'oak' if r < 0.55 else 'birch'
                elif bb == 'minecraft:meadow':
                    sp = 'birch' if r < 0.6 else 'oak'
                else:
                    sp = 'oak'
                add_tree(cells, rng, sp, x, int(H[zi, xi]) + 1, z)
    return cells, trunks


def add_tree(cells, rng, sp, bx, by, bz):
    log = f'minecraft:{sp}_log'
    leaf = f'minecraft:{sp}_leaves[persistent=true]'

    def leaves(x, y, z):
        if not (X0 <= x < X0 + WD and Z0 <= z < Z0 + L):
            return
        zi, xi = get(x, z)
        if E[zi, xi] or y <= WH[zi, xi] or (x, y, z) in cells:
            return
        cells[(x, y, z)] = leaf
    if sp == 'spruce':
        h = rng.randint(6, 9)
        for y in range(by, by + h):
            cells[(bx, y, bz)] = log
        rings = [0, 1, 2, 1, 2, 3, 2, 3]
        for k in range(h - 1):
            r = rings[k % len(rings)] if k < len(rings) else 2
            y = by + h - k
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= r * r + 1 and not (dx == 0 and dz == 0 and y < by + h):
                        leaves(bx + dx, y, bz + dz)
        leaves(bx, by + h + 1, bz)
    else:
        h = rng.randint(4, 6) if sp == 'oak' else rng.randint(5, 7)
        for y in range(by, by + h):
            cells[(bx, y, bz)] = log
        for dy, r in ((h - 3, 2), (h - 2, 2), (h - 1, 1), (h, 1)):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if abs(dx) == r and abs(dz) == r and (r == 2 and rng.random() < 0.5 or dy == h):
                        continue
                    if dx == 0 and dz == 0 and dy < h:
                        continue
                    leaves(bx + dx, by + dy, bz + dz)
        leaves(bx, by + h, bz)


# ---------------- per-tile ----------------
def read_blocks(x1, z1, x2, z2, y1, y2):
    """-> dict y -> 2D object array [z,x] of block ids (y chunks of 64)."""
    w, l = x2 - x1 + 1, z2 - z1 + 1
    out = {}
    for ya in range(y1, y2 + 1, 64):
        yb = min(ya + 63, y2)
        d = mcp_server._bridge().get("region", dim="minecraft:overworld", x1=x1, y1=ya, z1=z1, x2=x2, y2=yb, z2=z2, mode="blocks", load="true")
        pal = np.array(d['palette'] + [None], dtype=object)
        flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
        arr = pal[flat].reshape(yb - ya + 1, l, w)
        for i in range(yb - ya + 1):
            out[ya + i] = arr[i]
    return out


def tile_edits(tx, tz, size, tree_cells, only=(1, 2, 3)):
    x1, z1 = tx, tz
    x2, z2 = min(tx + size - 1, X0 + WD - 1), min(tz + size - 1, Z0 + L - 1)
    zi1, xi1 = get(x1, z1)
    zi2, xi2 = get(x2, z2)
    k = np.where(np.isin(kind[zi1:zi2 + 1, xi1:xi2 + 1], only), kind[zi1:zi2 + 1, xi1:xi2 + 1], 0)
    edits = {}
    stats = {'grass': 0, 'dirt': 0, 'coarse': 0, 'gravel': 0, 'terracotta': 0, 'skipped': 0, 'plants': 0, 'cleared': 0}
    if k.any():
        hh = H[zi1:zi2 + 1, xi1:xi2 + 1]
        ys = hh[k > 0]
        blk = read_blocks(x1, z1, x2, z2, int(ys.min()) - 6, int(ys.max()) + 3)
        g = lambda x, y, z: blk[y][z - z1, x - x1] if y in blk else None
        for dz, dx in zip(*np.nonzero(k)):
            x, z = int(x1 + dx), int(z1 + dz)
            zi, xi = zi1 + dz, xi1 + dx
            kk = int(k[dz, dx])
            h = int(hh[dz, dx])
            gy = h
            n = 0
            while g(x, gy, z) == 'minecraft:cactus' and n < 5:
                gy -= 1
                n += 1
            if g(x, gy, z) not in ('minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone'):
                stats['skipped'] += 1
                continue
            r = float(rnd[zi, xi])
            r2 = rngh(x, z, 7)
            above = g(x, gy + 1, z)
            for y in range(gy + 1, gy + 5):
                if g(x, y, z) in ('minecraft:cactus', 'minecraft:dead_bush'):
                    edits[(x, y, z)] = AIR
                    stats['cleared'] += 1
                else:
                    break
            if kk == 1:
                edits[(x, gy, z)] = 'minecraft:grass_block'
                stats['grass'] += 1
                for y in range(gy - 1, gy - 4, -1):
                    if g(x, y, z) in ('minecraft:sand', 'minecraft:red_sand'):
                        edits[(x, y, z)] = 'minecraft:dirt'
                        stats['dirt'] += 1
                if above in (None, AIR, 'minecraft:cave_air', 'minecraft:dead_bush', 'minecraft:cactus'):
                    b = bio[zi, xi]
                    if r2 < 0.15:
                        edits[(x, gy + 1, z)] = 'minecraft:fern' if (b in ('minecraft:taiga',) and r2 < 0.05) else 'minecraft:short_grass'
                        stats['plants'] += 1
                    elif r2 < 0.175:
                        edits[(x, gy + 1, z)] = FLOWERS[int(r * 5) % 5]
                        stats['plants'] += 1
            elif kk == 3:
                edits[(x, gy, z)] = 'minecraft:coarse_dirt'
                stats['coarse'] += 1
            else:
                had_bush = (above == 'minecraft:dead_bush')
                if badl[zi, xi]:
                    surf = next(b for lim, b in TERRA if r < lim)
                    under = 'minecraft:terracotta'
                    stats['terracotta'] += 1
                elif gravel[zi, xi] and not had_bush:
                    surf, under = 'minecraft:gravel', 'minecraft:coarse_dirt'
                    stats['gravel'] += 1
                else:
                    surf = 'minecraft:coarse_dirt' if r < 0.88 else 'minecraft:dirt'
                    under = 'minecraft:coarse_dirt'
                    stats['coarse'] += 1
                edits[(x, gy, z)] = surf
                for y in range(gy - 1, gy - 4, -1):
                    if g(x, y, z) in ('minecraft:sand', 'minecraft:red_sand'):
                        edits[(x, y, z)] = under
                if had_bush:
                    edits.pop((x, gy + 1, z), None)  # keep the bush: coarse dirt / terracotta / dirt carry it
                elif surf != 'minecraft:gravel' and above in (None, AIR, 'minecraft:cave_air') and r2 < 0.035:
                    edits[(x, gy + 1, z)] = 'minecraft:dead_bush'
                    stats['plants'] += 1
    for (x, y, z), b in tree_cells.items():
        if x1 <= x <= x2 and z1 <= z <= z2:
            edits[(x, y, z)] = b
            stats['trees'] = stats.get('trees', 0) + (1 if 'log' in b else 0)
    return edits, stats


def hits_protect(bx1, bz1, bx2, bz2):
    return any(not (bx2 < p[0] or bx1 > p[2] or bz2 < p[1] or bz1 > p[3]) for p in protect)


def split_jobs(edits):
    """Edits -> list of edit dicts whose tight bbox avoids every protect box."""
    if not edits:
        return []
    xs = [c[0] for c in edits]; zs = [c[2] for c in edits]
    bx1, bx2, bz1, bz2 = min(xs), max(xs), min(zs), max(zs)
    if not hits_protect(bx1, bz1, bx2, bz2):
        return [edits]
    if bx2 - bx1 >= bz2 - bz1:
        m = (bx1 + bx2) // 2
        a = {c: b for c, b in edits.items() if c[0] <= m}
        bdict = {c: b for c, b in edits.items() if c[0] > m}
    else:
        m = (bz1 + bz2) // 2
        a = {c: b for c, b in edits.items() if c[2] <= m}
        bdict = {c: b for c, b in edits.items() if c[2] > m}
    return split_jobs(a) + split_jobs(bdict)


def encode(edits, label, dry):
    xs = [c[0] for c in edits]; ys = [c[1] for c in edits]; zs = [c[2] for c in edits]
    ox, oy, oz = min(xs), min(ys), min(zs)
    w, h, l = max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1
    pal, idx = [], {}
    arr = np.full((h, l, w), -1, np.int32)
    for (x, y, z), b in edits.items():
        i = idx.get(b)
        if i is None:
            i = idx[b] = len(pal)
            pal.append(b)
        arr[y - oy, z - oz, x - ox] = i
    flat = arr.ravel()
    chg = np.flatnonzero(np.diff(flat)) + 1
    starts = np.concatenate([[0], chg])
    lens = np.diff(np.concatenate([starts, [len(flat)]]))
    rle = [[int(a), int(flat[s])] for a, s in zip(lens, starts)]
    return {"dim": "minecraft:overworld", "origin": [ox, oy, oz], "size": [w, h, l], "palette": pal, "rle": rle, "dry_run": dry,
            "label": label, "updates": "quiet", "fix_shapes": False}


def run(mode, area, limit=None, size=64, xmin=None, xmax=None):
    dry = mode != 'place'
    tree_cells = make_trees()[0] if area in ('lub', 'all') else {}
    xr = {'lub': (-4700, -3640), 'waste': (-6000, -3950), 'all': (-6000, -3640)}[area]
    zr = {'lub': (-1100, -150), 'waste': (-1200, 400), 'all': (-1200, 400)}[area]
    jobs, tot = [], {}
    n = 0
    t0 = time.time()
    for tz in range(zr[0], zr[1] + 1, size):
        for tx in range(xr[0], xr[1] + 1, size):
            if (xmin is not None and tx + size - 1 < xmin) or (xmax is not None and tx > xmax):
                continue
            zi1, xi1 = get(tx, tz)
            sub = kind[zi1:zi1 + size, xi1:xi1 + size]
            sub = sub[np.isin(sub, (1, 3) if area == 'lub' else (2,) if area == 'waste' else (1, 2, 3))]
            has_tree = any(tx <= c[0] < tx + size and tz <= c[2] < tz + size for c in tree_cells) if tree_cells else False
            if not (np.size(sub) and (sub > 0).any()) and not has_tree:
                continue
            edits, st = tile_edits(tx, tz, size, tree_cells, (1, 3) if area == 'lub' else (2,) if area == 'waste' else (1, 2, 3))
            if area == 'waste':
                pass
            for part in split_jobs(edits):
                job = encode(part, f'lore_west {area} tile {tx},{tz}', dry)
                res = mcp_server._bridge().post("jobs", job)
                rec = {"tile": [tx, tz], "id": res.get("id") or res.get("job"), "origin": job["origin"], "size": job["size"], "cells": len(part),
                       "res": {k: v for k, v in res.items() if k in ('id', 'cells_set', 'changed', 'error', 'phase', 'zone_ok', 'dry_run', 'cells', 'state')}}
                jobs.append(rec)
                if not dry:
                    while mcp_server._bridge().get("health")["queued_jobs"] > 12:
                        time.sleep(0.5)
            for kx, v in st.items():
                tot[kx] = tot.get(kx, 0) + v
            n += 1
            if n % 20 == 0:
                print(n, 'tiles', len(jobs), 'jobs', round(time.time() - t0), 's', flush=True)
            if limit and n >= limit:
                break
        if limit and n >= limit:
            break
    json.dump(dict(mode=mode, area=area, stats=tot, jobs=jobs), open(HERE + f'jobs_{area}_{mode}{os.environ.get("JOBTAG", "")}.json', 'w'), indent=1)
    print(area, mode, 'tiles', n, 'jobs', len(jobs), tot)
    print(jobs[:2])


if __name__ == '__main__':
    import os
    run(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != '0' else None, xmin=int(os.environ['XMIN']) if 'XMIN' in os.environ else None, xmax=int(os.environ['XMAX']) if 'XMAX' in os.environ else None)
