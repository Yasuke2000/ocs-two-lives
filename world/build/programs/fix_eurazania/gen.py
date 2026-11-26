"""Surface + tree jobs per 40 x 40 tile (read window +12): ground conversion, E6 snow, E5 mega jungle felling + acacia,
E3 / Lubelius trees. One bridge job per tile (split round protect boxes); state.json 'surf:<area>' = finished tiles with
their job ids and counts (resumable: rerun skips them).   python gen.py eur|lub dry|place [max_tiles]
env XMIN XMAX ZMIN ZMAX limit the tiles."""
import os, sys, json, pickle, random, time
from collections import deque
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C

area, mode = sys.argv[1], sys.argv[2]
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else None
dry = mode != 'place'
S = pickle.load(open(C.HERE + f'surf_{area}.pkl', 'rb'))
D = pickle.load(open(C.HERE + f'before_{area}.pkl', 'rb'))
ax, az = S['ax'], S['az']
L, WD = S['shape']
H, WH = D['T']['h'], D['W']['h']
FT = np.load(C.HERE + f'foot_{area}.npz')
cfg = json.load(open('C:/ttl/own-world/server/config/ttl/bridge.json'))
PROT = [(p['from'][0], p['from'][2], p['to'][0], p['to'][2]) for p in cfg['protect']]


def dil(m, r):
    out = m.copy()
    for _ in range(r):
        n = out.copy()
        n[1:] |= out[:-1]; n[:-1] |= out[1:]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]
        n[1:, 1:] |= out[:-1, :-1]; n[:-1, :-1] |= out[1:, 1:]; n[1:, :-1] |= out[:-1, 1:]; n[:-1, 1:] |= out[1:, :-1]
        out = n
    return out


HARD = dil(FT['box'] | FT['cells'], 1)          # never write here (build boxes and the exact build cells + 1)
conv, coarse, tuft = S['conv'], S['coarse'], S['tuft']
snow = S.get('snow', np.zeros((L, WD), bool))
fell = S.get('fell', np.zeros((L, WD), bool))
TILE, MARGIN = 40, 12
AIR = 'minecraft:air'
AIRS = {None, AIR, 'minecraft:cave_air'}
PLANTS = {'minecraft:' + b for b in (
    'short_grass tall_grass fern large_fern dead_bush dandelion poppy azure_bluet oxeye_daisy cornflower allium '
    'lily_of_the_valley blue_orchid sweet_berry_bush pink_petals red_tulip orange_tulip white_tulip pink_tulip '
    'brown_mushroom red_mushroom snow vine glow_lichen moss_carpet sunflower lilac rose_bush peony').split()} | \
    {'tensura:hipokute_grass'}
SANDY = {'minecraft:sand', 'minecraft:sandstone', 'minecraft:red_sand'}
SOIL = {'minecraft:grass_block', 'minecraft:dirt', 'minecraft:podzol', 'minecraft:coarse_dirt', 'minecraft:rooted_dirt',
        'minecraft:mycelium'}
SNOWS = {'minecraft:snow', 'minecraft:snow_block', 'minecraft:powder_snow'}
GROUND = SOIL | SANDY | {'minecraft:stone', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite', 'minecraft:gravel',
                         'minecraft:clay', 'minecraft:tuff', 'minecraft:calcite', 'minecraft:moss_block', 'minecraft:mud'}


def h01(x, y, z, seed):
    return float(C.lattice(np.array(x * 31 + y), np.array(z), seed))


# ---------------- tree shapes ----------------
def tree_cells(sp, x, y, z, seed):
    """{(x, y, z): block} for a new tree whose lowest log is at y (ground at y - 1)."""
    rng = random.Random(seed)
    out = {}
    if sp == 'acacia':
        log, leaf = 'minecraft:acacia_log', 'minecraft:acacia_leaves[persistent=true]'
        h0 = rng.randint(2, 3)
        cx, cz, cy = x, z, y
        for k in range(h0):
            out[(cx, cy + k, cz)] = log
        cy += h0
        dx, dz = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)])
        for k in range(rng.randint(1, 2)):
            cx, cz = cx + dx, cz + dz
            out[(cx, cy, cz)] = log
            cy += 1
        out[(cx, cy, cz)] = log
        top = (cx, cy, cz)

        def canopy(px, py, pz, r):
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if abs(a) + abs(b) <= r + 1 and not (abs(a) == r and abs(b) == r):
                        out.setdefault((px + a, py, pz + b), leaf)
            for a in range(-1, 2):
                for b in range(-1, 2):
                    if abs(a) + abs(b) <= 1 or rng.random() < 0.5:
                        out.setdefault((px + a, py + 1, pz + b), leaf)
        canopy(top[0], top[1] + 1, top[2], 3)
        if rng.random() < 0.55:      # vanilla-like second fork with a small crown
            bx, bz = x - dx, z - dz
            by = y + h0 - 1
            out[(bx, by, bz)] = log
            out[(bx - dx, by + 1, bz - dz)] = log
            canopy(bx - dx, by + 2, bz - dz, 2)
        return out
    log, leaf = f'minecraft:{sp}_log', f'minecraft:{sp}_leaves[persistent=true]'
    h = rng.randint(4, 6) if sp == 'oak' else rng.randint(5, 6)
    for k in range(h):
        out[(x, y + k, z)] = log
    for dy, r in ((h - 3, 2), (h - 2, 2), (h - 1, 1), (h, 1)):
        for a in range(-r, r + 1):
            for b in range(-r, r + 1):
                if abs(a) == r and abs(b) == r and (r == 2 and rng.random() < 0.5 or dy == h):
                    continue
                if a == 0 and b == 0 and dy < h:
                    continue
                out.setdefault((x + a, y + dy, z + b), leaf)
    return out


# ---------------- mega jungle felling ----------------
def felling(blk, y0, wx1, wz1, tx1, tz1, tx2, tz2, st):
    ny, nz, nx = blk.shape
    LOG = blk == 'minecraft:jungle_log'
    if not LOG.any():
        return {}
    LEAF = blk == 'minecraft:jungle_leaves'
    GR = np.isin(blk, list(GROUND))
    base = LOG.copy(); base[1:] &= GR[:-1]; base[0] = False      # log standing on ground
    roots = []
    for y, z, x in zip(*np.nonzero(base[:, :-1, :-1])):
        if base[y, z, x + 1] and base[y, z + 1, x] and base[y, z + 1, x + 1]:
            if not (base[y, z - 1, x] and base[y, z - 1, x + 1]) if z > 0 else True:
                if not (base[y, z, x - 1] and base[y, z + 1, x - 1]) if x > 0 else True:
                    roots.append((y, z, x))
    lab = np.zeros(blk.shape, np.int32)
    comps = []
    for (y, z, x) in roots:
        wx, wz = wx1 + x, wz1 + z
        if not (tx1 <= wx <= tx2 and tz1 <= wz <= tz2):
            continue                                  # the tile holding the trunk corner fells it
        zi, xi = wz - az, wx - ax
        st['mega_found_in_tile'] = st.get('mega_found_in_tile', 0) + 1
        if not fell[zi:zi + 2, xi:xi + 2].all():
            continue
        st['mega_in_savanna'] = st.get('mega_in_savanna', 0) + 1
        if lab[y, z, x]:
            continue
        cid = len(comps) + 1
        q = [(y, z, x)]; lab[y, z, x] = cid; vox = []
        while q:
            c = q.pop(); vox.append(c)
            cy, cz_, cx_ = c
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        n = (cy + dy, cz_ + dz, cx_ + dx)
                        if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LOG[n] and not lab[n]:
                            lab[n] = cid; q.append(n)
        # a trunk touching the window edge or a build is left standing (cannot see all of it)
        xs = [v[2] for v in vox]; zs = [v[1] for v in vox]; ys = [v[0] for v in vox]
        bad = min(xs) == 0 or max(xs) == nx - 1 or min(zs) == 0 or max(zs) == nz - 1 or max(ys) == ny - 1
        if not bad:
            bad = bool(HARD[wz1 + min(zs) - az:wz1 + max(zs) - az + 1, wx1 + min(xs) - ax:wx1 + max(xs) - ax + 1].any())
        comps.append((not bad, (y, z, x), vox))
        if bad:
            st['mega_kept_edge_or_build'] = st.get('mega_kept_edge_or_build', 0) + 1
    if not comps:
        return {}
    # leaves -> nearest felled-or-not log component (BFS through leaves, max 6); other jungle logs seed too
    other = LOG & (lab == 0)
    oid = len(comps) + 1
    lab[other] = oid
    dq = deque((c, 0) for c in zip(*np.nonzero(LOG)))
    while dq:
        (y, z, x), d = dq.popleft()
        if d >= 6:
            continue
        cid = lab[y, z, x]
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (y + dy, z + dz, x + dx)
            if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LEAF[n] and not lab[n]:
                lab[n] = cid; dq.append((n, d + 1))
    kill = np.zeros(oid + 1, bool)
    for i, (ok, root, vox) in enumerate(comps):
        kill[i + 1] = ok
    edits = {}
    M = kill[lab] & (LOG | LEAF)
    for y, z, x in zip(*np.nonzero(M)):
        edits[(wx1 + x, y0 + y, wz1 + z)] = AIR
    for i, (ok, root, vox) in enumerate(comps):
        if not ok:
            continue
        st['mega_felled'] = st.get('mega_felled', 0) + 1
        st['mega_log_cells'] = st.get('mega_log_cells', 0) + len(vox)
        y, z, x = root
        for a in (0, 1):
            for b in (0, 1):
                g = blk[y - 1, z + a, x + b]
                if g in ('minecraft:dirt', 'minecraft:podzol', 'minecraft:rooted_dirt', 'minecraft:coarse_dirt'):
                    edits[(wx1 + x + b, y0 + y - 1, wz1 + z + a)] = 'minecraft:grass_block'
    st['mega_leaf_cells'] = st.get('mega_leaf_cells', 0) + int((M & LEAF).sum())
    # cocoa / vines on removed cells (vine curtains hang down)
    ATT = {'minecraft:vine', 'minecraft:cocoa'}
    for (wx, wy, wz) in list(edits):
        if edits[(wx, wy, wz)] != AIR:
            continue
        x, y, z = wx - wx1, wy - y0, wz - wz1
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (y + dy, z + dz, x + dx)
            if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and blk[n] in ATT:
                yy = n[0]
                while yy >= 0 and blk[yy, n[1], n[2]] in ATT:
                    edits[(wx1 + n[2], y0 + yy, wz1 + n[1])] = AIR
                    yy -= 1
    return edits


def hits_protect(e):
    xs = [c[0] for c in e]; zs = [c[2] for c in e]
    return any(not (max(xs) < p[0] or min(xs) > p[2] or max(zs) < p[1] or min(zs) > p[3]) for p in PROT)


def split_jobs(e):
    if not e:
        return []
    if not hits_protect(e):
        return [e]
    xs = [c[0] for c in e]; zs = [c[2] for c in e]
    if max(xs) - min(xs) >= max(zs) - min(zs):
        m = (min(xs) + max(xs)) // 2
        a = {c: b for c, b in e.items() if c[0] <= m}; d = {c: b for c, b in e.items() if c[0] > m}
    else:
        m = (min(zs) + max(zs)) // 2
        a = {c: b for c, b in e.items() if c[2] <= m}; d = {c: b for c, b in e.items() if c[2] > m}
    if not a or not d:
        return []   # a single column inside a protect box: drop
    return split_jobs(a) + split_jobs(d)


trees = S['trees'] + [t + ('e5',) for t in S.get('cand5', [])]
by_tile = {}
for t in trees:
    by_tile.setdefault(((t[0] - ax) // TILE, (t[1] - az) // TILE), []).append(t)
st = C.load_state()
key = 'surf:' + area
done = st.get(key, {})
xmin, xmax = int(os.environ.get('XMIN', -10**6)), int(os.environ.get('XMAX', 10**6))
zmin, zmax = int(os.environ.get('ZMIN', -10**6)), int(os.environ.get('ZMAX', 10**6))
t0 = time.time()
n = 0
tot = {}
for tz in range(az, az + L, TILE):
    for tx in range(ax, ax + WD, TILE):
        tk = f'{tx},{tz}'
        if tk in done and not dry:
            continue
        tx2, tz2 = min(tx + TILE - 1, ax + WD - 1), min(tz + TILE - 1, az + L - 1)
        if tx2 < xmin or tx > xmax or tz2 < zmin or tz > zmax:
            continue
        sl = np.s_[tz - az:tz2 - az + 1, tx - ax:tx2 - ax + 1]
        tt = by_tile.get(((tx - ax) // TILE, (tz - az) // TILE), [])
        has_c, has_s, has_f = conv[sl].any(), snow[sl].any(), fell[sl].any()
        if not (has_c or has_s or has_f or tt):
            continue
        wx1, wz1 = max(ax, tx - MARGIN), max(az, tz - MARGIN)
        wx2, wz2 = min(ax + WD - 1, tx2 + MARGIN), min(az + L - 1, tz2 + MARGIN)
        wsl = np.s_[wz1 - az:wz2 - az + 1, wx1 - ax:wx2 - ax + 1]
        need_lo, need_hi = [], []
        for m in (conv, snow):
            if m[sl].any():
                need_lo.append(int(H[sl][m[sl]].min()) - 4); need_hi.append(int(WH[sl][m[sl]].max()) + 4)
        if has_f:
            hh = H[wsl][H[wsl] > -9000]
            need_lo.append(int(hh.min()) - 2); need_hi.append(int(WH[wsl].max()) + 1)
        if tt:
            need_lo.append(min(t[3] for t in tt) - 2); need_hi.append(max(t[3] for t in tt) + 11)
        y1, y2 = min(need_lo), max(need_hi)
        y2 = min(y2, y1 + 191, 319)
        blk = C.read_blocks(wx1, wz1, wx2, wz2, y1, y2)

        def g(x, y, z):
            yy = y - y1
            if 0 <= yy < blk.shape[0] and wx1 <= x <= wx2 and wz1 <= z <= wz2:
                return blk[yy, z - wz1, x - wx1]
            return 'minecraft:stone'
        tst = {}
        edits = {}
        if has_f:
            edits.update(felling(blk, y1, wx1, wz1, tx, tz, tx2, tz2, tst))
        # ground conversion
        for dz, dx in zip(*np.nonzero(conv[sl])):
            x, z = tx + int(dx), tz + int(dz)
            zi, xi = z - az, x - ax
            if HARD[zi, xi]:
                continue
            gy = int(H[zi, xi])
            k = 0
            while g(x, gy, z) == 'minecraft:cactus' and k < 6:
                edits[(x, gy, z)] = AIR; gy -= 1; k += 1
            if g(x, gy, z) not in SANDY:
                tst['ground_skipped'] = tst.get('ground_skipped', 0) + 1
                continue
            top = 'minecraft:coarse_dirt' if coarse[zi, xi] else 'minecraft:grass_block'
            edits[(x, gy, z)] = top
            tst['to_coarse' if coarse[zi, xi] else 'to_grass'] = tst.get('to_coarse' if coarse[zi, xi] else 'to_grass', 0) + 1
            for y in range(gy - 1, gy - 4, -1):
                if g(x, y, z) in SANDY:
                    edits[(x, y, z)] = 'minecraft:dirt'
                    tst['dirt_below'] = tst.get('dirt_below', 0) + 1
            for y in range(gy + 1, gy + 4):
                b = g(x, y, z)
                if b in ('minecraft:dead_bush', 'minecraft:cactus'):
                    edits[(x, y, z)] = AIR
                    tst['dead_bush_removed' if b == 'minecraft:dead_bush' else 'cactus_cells_removed'] = \
                        tst.get('dead_bush_removed' if b == 'minecraft:dead_bush' else 'cactus_cells_removed', 0) + 1
                else:
                    break
            if tuft[zi, xi] and g(x, gy + 1, z) in AIRS | {'minecraft:dead_bush'}:
                fern = area == 'lub' and h01(x, 0, z, 5) < 0.15
                edits[(x, gy + 1, z)] = 'minecraft:fern' if fern else 'minecraft:short_grass'
                tst['tufts'] = tst.get('tufts', 0) + 1
        # E6 snow: snow layers -> air; snow blocks / powder snow -> rock (y >= 200) or grass over dirt (steep: coarse dirt)
        for dz, dx in zip(*np.nonzero(snow[sl])):
            x, z = tx + int(dx), tz + int(dz)
            zi, xi = z - az, x - ax
            if HARD[zi, xi]:
                continue
            y = int(WH[zi, xi]) + 1
            while y > y1 and g(x, y, z) in AIRS:
                y -= 1
            first = True
            steep = abs(int(H[max(zi - 1, 0), xi]) - int(H[min(zi + 1, L - 1), xi])) > 2 or \
                abs(int(H[zi, max(xi - 1, 0)]) - int(H[zi, min(xi + 1, WD - 1)])) > 2
            k = 0
            touched = False
            while g(x, y, z) in SNOWS and k < 16:
                b = g(x, y, z)
                if b == 'minecraft:snow':
                    edits[(x, y, z)] = AIR
                    tst['snow_layers'] = tst.get('snow_layers', 0) + 1
                else:
                    r = h01(x, y, z, 9)
                    if y >= 200:
                        nb = 'minecraft:gravel' if r < 0.1 else 'minecraft:andesite' if r < 0.2 else 'minecraft:stone'
                    elif first:
                        nb = 'minecraft:coarse_dirt' if steep else 'minecraft:grass_block'
                    else:
                        nb = 'minecraft:dirt'
                    edits[(x, y, z)] = nb
                    first = False
                    tst['snow_blocks' if b == 'minecraft:snow_block' else 'powder_snow'] = \
                        tst.get('snow_blocks' if b == 'minecraft:snow_block' else 'powder_snow', 0) + 1
                touched = True
                y -= 1; k += 1
            if touched:
                b = g(x, y, z)
                if b == 'minecraft:grass_block' and first:        # was snowy=true under a snow layer
                    edits[(x, y, z)] = 'minecraft:coarse_dirt' if steep and y < 200 else (
                        'minecraft:grass_block' if y < 200 else 'minecraft:stone')
                elif b in ('minecraft:dirt', 'minecraft:podzol') and first and y >= 200:
                    edits[(x, y, z)] = 'minecraft:stone'
                tst['snow_columns'] = tst.get('snow_columns', 0) + 1
        # new trees
        for t in tt:
            x, z, sp, by, seed = t[:5]
            is5 = len(t) > 5
            gb = edits.get((x, by - 1, z), g(x, by - 1, z))
            if gb not in ('minecraft:grass_block', 'minecraft:dirt'):
                tst['tree_no_ground'] = tst.get('tree_no_ground', 0) + 1
                continue
            cells = tree_cells(sp, x, by, z, seed)
            clear = True
            for (cx, cy, cz), b in cells.items():
                cur = edits.get((cx, cy, cz), g(cx, cy, cz))
                if cur not in AIRS and cur not in PLANTS:
                    if b.endswith('_log'):
                        clear = False; break
                if HARD[min(max(cz - az, 0), L - 1), min(max(cx - ax, 0), WD - 1)]:
                    clear = False; break
            if not clear:
                tst['tree_blocked'] = tst.get('tree_blocked', 0) + 1
                continue
            for (cx, cy, cz), b in cells.items():
                cur = edits.get((cx, cy, cz), g(cx, cy, cz))
                if cur in AIRS or cur in PLANTS:
                    edits[(cx, cy, cz)] = b
            k = ('acacia_e5' if is5 else sp)
            tst['trees_' + k] = tst.get('trees_' + k, 0) + 1
        # never write into a build column
        edits = {c: b for c, b in edits.items()
                 if not (0 <= c[2] - az < L and 0 <= c[0] - ax < WD and HARD[c[2] - az, c[0] - ax])}
        ids = []
        for part in split_jobs(edits):
            res, job = C.post_job(part, f'fix_eurazania {area} tile {tx},{tz}', dry)
            ids.append(res.get('id') if not dry else res.get('cells_changed', res.get('changed')))
        for k_, v in tst.items():
            tot[k_] = tot.get(k_, 0) + v
        if not dry:
            st = C.load_state(); st.setdefault(key, {})[tk] = {'jobs': ids, 'cells': len(edits), 'stats': tst}; C.save_state(st)
        else:
            print('dry tile', tk, 'cells', len(edits), tst, ids)
        n += 1
        if n % 25 == 0:
            print(area, n, 'tiles', round(time.time() - t0), 's', flush=True)
        if LIMIT and n >= LIMIT:
            break
    if LIMIT and n >= LIMIT:
        break
print(area, mode, 'tiles', n, tot, round(time.time() - t0), 's')
