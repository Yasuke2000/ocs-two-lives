"""Lore west pass 2: apply plan2 (organic borders). python gen2.py dry|place [limit]   -> jobs2_<mode>.json"""
import os, sys, json, pickle, time
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
import plan2 as P

HERE = 'world/build/programs/lore_west/'
PL = pickle.load(open(HERE + 'plan2.pkl', 'rb'))
X1, Z1, L, WD = P.X1, P.Z1, P.L, P.WD
tgt, cur, change0, badl, gravel, rnd, H, protect = PL['tgt'], PL['cur'], PL['change'], PL['badl'], PL['gravel'], PL['rnd'], PL['H'], PL['protect']
change = change0 & (cur == 1) if os.environ.get('ONLY_GREEN') else change0
AIR = 'minecraft:air'
AIRS = (None, AIR, 'minecraft:cave_air')
FLOWERS = ['minecraft:dandelion', 'minecraft:poppy', 'minecraft:cornflower', 'minecraft:azure_bluet', 'minecraft:oxeye_daisy']
PLANTS = {'minecraft:short_grass', 'minecraft:fern', 'minecraft:tall_grass', 'minecraft:dead_bush', 'minecraft:cactus'} | set(FLOWERS)
TOPS = {0: ('minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone'), 1: ('minecraft:grass_block',), 2: tuple(P.BN_TOP)}
TERRA_PICK = [(0.45, 'minecraft:terracotta'), (0.65, 'minecraft:red_terracotta'), (0.80, 'minecraft:orange_terracotta'), (0.90, 'minecraft:brown_terracotta'),
              (0.96, 'minecraft:light_gray_terracotta'), (1.01, 'minecraft:yellow_terracotta')]
ANY_BELOW = set(P.SAND) | {'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:gravel'} | set(P.TERRA)


def read_blocks(x1, z1, x2, z2, y1, y2):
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


def tile_edits(tx, tz, size):
    x2, z2 = min(tx + size - 1, P.X2), min(tz + size - 1, P.Z2)
    zi1, xi1, zi2, xi2 = tz - Z1, tx - X1, z2 - Z1, x2 - X1
    ch = change[zi1:zi2 + 1, xi1:xi2 + 1]
    edits, st = {}, {}
    if not ch.any():
        return edits, st
    hh = H[zi1:zi2 + 1, xi1:xi2 + 1]
    ys = hh[ch]
    blk = read_blocks(tx, tz, x2, z2, int(ys.min()) - 6, int(ys.max()) + 3)
    g = lambda x, y, z: (blk[y][z - tz, x - tx].split('[')[0] if blk[y][z - tz, x - tx] else None) if y in blk else None
    for dz, dx in zip(*np.nonzero(ch)):
        x, z = int(tx + dx), int(tz + dz)
        zi, xi = int(zi1 + dz), int(xi1 + dx)
        t, c = int(tgt[zi, xi]), int(cur[zi, xi])
        gy = int(hh[dz, dx])
        n = 0
        while g(x, gy, z) == 'minecraft:cactus' and n < 5:
            gy -= 1
            n += 1
        if g(x, gy, z) not in TOPS[c]:
            st['skipped'] = st.get('skipped', 0) + 1
            continue
        r = float(rnd[zi, xi])
        r2 = P.coordhash(np.array([x]), np.array([z]), 7)[0]
        above = g(x, gy + 1, z)
        keep_bush = False
        if t == 2 and above == 'minecraft:dead_bush':
            keep_bush = True
        if t == 0 and above == 'minecraft:dead_bush':
            keep_bush = True
        for y in range(gy + 1, gy + 5):
            b = g(x, y, z)
            if b in PLANTS and not (keep_bush and y == gy + 1):
                edits[(x, y, z)] = AIR
            else:
                break
        key = {0: 'to_sand', 1: 'to_green', 2: 'to_barren'}[t]
        st[key] = st.get(key, 0) + 1
        if t == 1:
            surf, under = 'minecraft:grass_block', 'minecraft:dirt'
        elif t == 0:
            surf, under = 'minecraft:sand', 'minecraft:sand'
        else:
            if badl[zi, xi]:
                surf, under = next(b for lim, b in TERRA_PICK if r < lim), 'minecraft:terracotta'
            elif gravel[zi, xi] and not keep_bush:
                surf, under = 'minecraft:gravel', 'minecraft:coarse_dirt'
            else:
                surf, under = ('minecraft:coarse_dirt' if r < 0.88 else 'minecraft:dirt'), 'minecraft:coarse_dirt'
        edits[(x, gy, z)] = surf
        for y in range(gy - 1, gy - 4, -1):
            b = g(x, y, z)
            if b in ANY_BELOW and b != under:
                edits[(x, y, z)] = under
        free = above in AIRS or above in PLANTS
        if t == 1 and free:
            if r2 < 0.15:
                edits[(x, gy + 1, z)] = 'minecraft:short_grass'
            elif r2 < 0.175:
                edits[(x, gy + 1, z)] = FLOWERS[int(r * 5) % 5]
        elif t == 2 and free and not keep_bush and surf != 'minecraft:gravel' and r2 < 0.035:
            edits[(x, gy + 1, z)] = 'minecraft:dead_bush'
    return edits, st


def hits_protect(bx1, bz1, bx2, bz2):
    return any(not (bx2 < p[0] or bx1 > p[2] or bz2 < p[1] or bz1 > p[3]) for p in protect)


def split_jobs(edits):
    if not edits:
        return []
    xs = [c[0] for c in edits]; zs = [c[2] for c in edits]
    bx1, bx2, bz1, bz2 = min(xs), max(xs), min(zs), max(zs)
    if not hits_protect(bx1, bz1, bx2, bz2):
        return [edits]
    if bx2 - bx1 >= bz2 - bz1:
        m = (bx1 + bx2) // 2
        a = {c: b for c, b in edits.items() if c[0] <= m}; d = {c: b for c, b in edits.items() if c[0] > m}
    else:
        m = (bz1 + bz2) // 2
        a = {c: b for c, b in edits.items() if c[2] <= m}; d = {c: b for c, b in edits.items() if c[2] > m}
    return split_jobs(a) + split_jobs(d)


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
    starts = np.concatenate([[0], np.flatnonzero(np.diff(flat)) + 1])
    lens = np.diff(np.concatenate([starts, [len(flat)]]))
    rle = [[int(a), int(flat[s])] for a, s in zip(lens, starts)]
    return {"dim": "minecraft:overworld", "origin": [ox, oy, oz], "size": [w, h, l], "palette": pal, "rle": rle, "dry_run": dry,
            "label": label, "updates": "quiet", "fix_shapes": False}


def run(mode, limit=None, size=64):
    dry = mode != 'place'
    jobs, tot, n = [], {}, 0
    t0 = time.time()
    for tz in range(Z1, P.Z2 + 1, size):
        for tx in range(X1, P.X2 + 1, size):
            if not change[tz - Z1:tz - Z1 + size, tx - X1:tx - X1 + size].any():
                continue
            edits, st = tile_edits(tx, tz, size)
            for part in split_jobs(edits):
                job = encode(part, f'lore_west pass2 tile {tx},{tz}', dry)
                res = mcp_server._bridge().post("jobs", job)
                jobs.append({"tile": [tx, tz], "id": res.get("id"), "origin": job["origin"], "size": job["size"], "cells": len(part), "res": res if dry else res.get('phase')})
                if not dry:
                    while mcp_server._bridge().get("health")["queued_jobs"] > 12:
                        time.sleep(0.5)
            for k, v in st.items():
                tot[k] = tot.get(k, 0) + v
            n += 1
            if n % 25 == 0:
                print(n, 'tiles', len(jobs), 'jobs', round(time.time() - t0), 's', flush=True)
            if limit and n >= limit:
                break
        if limit and n >= limit:
            break
    json.dump(dict(mode=mode, stats=tot, jobs=jobs), open(HERE + f'jobs2_{mode}{os.environ.get("TAG","")}.json', 'w'), indent=1)
    print(mode, 'tiles', n, 'jobs', len(jobs), tot)


if __name__ == '__main__':
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
