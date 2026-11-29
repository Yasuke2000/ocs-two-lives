"""damargania_east: apply plan.pkl per 48 x 48 tile (resumable: done tiles + job ids in state.json): surface classes
(barren recipe of lore_west pass 3 + rocky patches), tree removal in the new wasteland strip (logs + their leaves; ~30 %
stay as stripped dead snags 2-4 high), scattered dead trees, new trees in the forest belt.  Adapted from lore_west/gen3.py.
python world/build/programs/damargania_east/gen.py dry|place [limit_tiles]   (env XMIN/XMAX/ZMIN/ZMAX)
"""
import os, sys, json, pickle, time, random
os.chdir('C:/ttl/r2-src')
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
from collections import deque
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west'); sys.path.insert(3, 'world/build/programs/damargania_east')
import mcp_server
import plan2 as P2
import plan3 as P3
sys.path.insert(0, 'world/build/programs/damargania_east')
if 'plan' in sys.modules: del sys.modules['plan']
import plan as P

HERE = 'world/build/programs/damargania_east/'
PL = pickle.load(open(HERE + 'plan.pkl', 'rb'))
STATE = HERE + 'state.json'
X1, Z1, X2, Z2, L, WD = P.X1, P.Z1, P.X2, P.Z2, P.L, P.WD
change, cur, final, F, EX, ET, H, WH, protect = PL['change'], PL['cur'], PL['final'], PL['F'], PL['EX'], PL['ET'], PL['H'], PL['WH'], PL['protect']
tgt, badl, gravel, rnd, belt, rock = F['tgt'], F['badl'], F['gravel'], F['rnd'], F['belt'], F['rock']
TREEZONE = PL['treezone']          # columns whose trees are judged (barren side of the border + margin)
AIR = 'minecraft:air'
AIRS = (None, AIR, 'minecraft:cave_air')
FLOWERS = ['minecraft:dandelion', 'minecraft:poppy', 'minecraft:cornflower', 'minecraft:azure_bluet', 'minecraft:oxeye_daisy']
TERRA_PICK = [(0.45, 'minecraft:terracotta'), (0.65, 'minecraft:red_terracotta'), (0.80, 'minecraft:orange_terracotta'), (0.90, 'minecraft:brown_terracotta'),
              (0.96, 'minecraft:light_gray_terracotta'), (1.01, 'minecraft:yellow_terracotta')]
TOPS = {0: tuple(P3.SAND), 1: tuple(P3.GREEN_TOP), 2: tuple(P3.BN_TOP)}
ANY_BELOW = set(P3.SAND) | {'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:grass_block', 'minecraft:podzol',
                           'minecraft:rooted_dirt', 'minecraft:mycelium'} | set(P2.TERRA)
PLANTS = set(json.load(open(HERE + 'plants.json')))
GROUND = ANY_BELOW | {'minecraft:stone', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite', 'minecraft:clay', 'minecraft:mud',
                      'minecraft:moss_block', 'minecraft:tuff', 'minecraft:calcite', 'minecraft:snow_block'}
TILE, MARGIN = 48, 8
DELTA = False
ROCKS = [(0.40, 'minecraft:stone'), (0.65, 'minecraft:andesite'), (0.80, 'minecraft:cobblestone'), (0.92, 'minecraft:tuff'), (1.01, 'minecraft:gravel')]


def is_log(b):
    return b is not None and (b.endswith('_log') or b.endswith('_wood')) and 'stripped' not in b


def is_leaf(b):
    return b is not None and 'leaves' in b


ATTACHED = {'minecraft:vine', 'minecraft:bee_nest', 'minecraft:cocoa', 'minecraft:moss_carpet', 'minecraft:glow_lichen'}


def ix(x, z):
    return z - Z1, x - X1


# ---------------- new trees (global, deterministic) ----------------
def add_tree(cells, rng, sp, bx, by, bz, tall=False):
    log = f'minecraft:{sp}_log'
    leaf = f'minecraft:{sp}_leaves[persistent=true]'

    def leaves(x, y, z):
        if not (X1 <= x <= X2 and Z1 <= z <= Z2):
            return
        zi, xi = ix(x, z)
        if EX[zi, xi] or y <= WH[zi, xi] or (x, y, z) in cells:
            return
        cells[(x, y, z)] = leaf
    if sp == 'spruce':
        h = rng.randint(8, 11) if tall else rng.randint(6, 9)
        for y in range(by, by + h):
            cells[(bx, y, bz)] = log
        rings = [0, 1, 2, 1, 2, 3, 2, 3, 2, 3]
        for k in range(h - 1):
            r = rings[k] if k < len(rings) else 2
            y = by + h - k
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    if dx * dx + dz * dz <= r * r + 1 and not (dx == 0 and dz == 0 and y < by + h):
                        leaves(bx + dx, y, bz + dz)
        leaves(bx, by + h + 1, bz)
    else:
        h = (rng.randint(5, 7) if sp == 'oak' else rng.randint(6, 8)) if tall else (rng.randint(4, 6) if sp == 'oak' else rng.randint(5, 7))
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


def make_trees():
    rng = random.Random(2027)
    green_ok = (final == 1) & ~PL['EP'] & ~PL['treecol_near']
    cells, trunks = {}, []
    occ = np.zeros((L, WD), bool)

    def try_plant(x, z, sp, tall):
        zi, xi = ix(x, z)
        if not (0 <= zi < L and 0 <= xi < WD) or not green_ok[zi, xi] or occ[max(0, zi - 2):zi + 3, max(0, xi - 2):xi + 3].any():
            return False
        nb = H[max(0, zi - 1):zi + 2, max(0, xi - 1):xi + 2]
        if nb.max() - nb.min() > 2 or WH[zi, xi] > H[zi, xi] + 1:
            return False
        occ[zi, xi] = True
        trunks.append((x, z, sp))
        add_tree(cells, rng, sp, x, int(H[zi, xi]) + 1, z, tall)
        return True
    bio = PL['green_bio']
    # forest belt: one tree per ~8x8 cell, most cells
    S = 8
    for cz in range(Z1, Z2 - S, S):
        for cx in range(X1, X2 - S, S):
            zi, xi = ix(cx + S // 2, cz + S // 2)
            if not belt[zi, xi] or final[zi, xi] != 1 or rng.random() > 0.78 or (DELTA and not change[zi, xi]):
                continue
            x, z = cx + rng.randrange(S), cz + rng.randrange(S)
            r = rng.random()
            taiga = bio[zi, xi] == 'minecraft:taiga'
            sp = ('spruce' if r < 0.75 else 'birch' if r < 0.85 else 'oak') if taiga else ('oak' if r < 0.55 else 'birch' if r < 0.85 else 'spruce')
            try_plant(x, z, sp, True)
    # dead trees scattered over the new strip: stripped trunk 3-5 high, 1-2 bare stub branches (no leaves)
    S = 36
    newb = PL['ch']['g2b'] & (final == 2)
    for cz in range(Z1, Z2 - S, S):
        for cx in range(X1, X2 - S, S):
            if rng.random() > 0.55:
                continue
            x, z = cx + rng.randrange(S), cz + rng.randrange(S)
            zi, xi = ix(x, z)
            if not newb[zi, xi] or PL['ET'][zi, xi] or occ[max(0, zi - 3):zi + 4, max(0, xi - 3):xi + 4].any():
                continue
            nb = H[max(0, zi - 1):zi + 2, max(0, xi - 1):xi + 2]
            if nb.max() - nb.min() > 1 or WH[zi, xi] > H[zi, xi] + 1:
                continue
            occ[zi, xi] = True
            sp = rng.choice(['oak', 'oak', 'spruce', 'birch', 'dark_oak'])
            log = f'minecraft:stripped_{sp}_log'
            y0 = int(H[zi, xi]) + 1
            h = rng.randint(3, 5)
            for y in range(y0, y0 + h):
                cells[(x, y, z)] = log
            for _ in range(rng.randint(1, 2)):
                dx, dz, ax = rng.choice([(1, 0, 'x'), (-1, 0, 'x'), (0, 1, 'z'), (0, -1, 'z')])
                yb = y0 + rng.randint(h - 2, h - 1)
                for k in (1, 2)[:rng.randint(1, 2)]:
                    zj, xj = ix(x + dx * k, z + dz * k)
                    if 0 <= zj < L and 0 <= xj < WD and not EX[zj, xj]:
                        cells[(x + dx * k, yb, z + dz * k)] = f'{log}[axis={ax}]'
            trunks.append((x, z, 'dead_' + sp))
    return cells, trunks


# ---------------- block reads ----------------
def read_blocks(x1, z1, x2, z2, y1, y2):
    w, l = x2 - x1 + 1, z2 - z1 + 1
    out = np.empty((y2 - y1 + 1, l, w), dtype=object)
    for ya in range(y1, y2 + 1, 64):
        yb = min(ya + 63, y2)
        d = mcp_server._bridge().get("region", dim="minecraft:overworld", x1=x1, y1=ya, z1=z1, x2=x2, y2=yb, z2=z2, mode="blocks", load="true")
        names = [p.split('[')[0] for p in d['palette']] + [None]
        pal = np.array(names, dtype=object)
        flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
        out[ya - y1:yb - y1 + 1] = pal[flat].reshape(yb - ya + 1, l, w)
    return out


# ---------------- trees to remove (voxel analysis of one window) ----------------
def tree_removals(blk, y0, wx1, wz1, tx1, tz1, tx2, tz2, st):
    """-> dict of edits inside the tile (tx1..tx2, tz1..tz2) removing trees whose root column is barren (tgt 2) and not protected."""
    ny, nz, nx = blk.shape
    flat = blk.ravel()
    uniq = set(np.unique(flat[flat != None]).tolist())
    logn = [b for b in uniq if is_log(b)]
    leafn = [b for b in uniq if is_leaf(b)]
    if not logn and not leafn:
        return {}
    LOG = np.isin(blk, logn)
    LEAF = np.isin(blk, leafn)
    lab = np.zeros(blk.shape, np.int32)
    comps = []          # (removed?, has_root)
    for start in zip(*np.nonzero(LOG)):
        if lab[start]:
            continue
        cid = len(comps) + 1
        lab[start] = cid
        q = [start]
        vox = []
        root = None
        touches = False
        while q:
            c = q.pop()
            vox.append(c)
            y, z, x = c
            if x in (0, nx - 1) or z in (0, nz - 1) or y in (0, ny - 1):
                touches = True
            if y > 0 and blk[y - 1, z, x] in GROUND and (root is None or y < root[0]):
                root = (y, z, x)
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        n = (y + dy, z + dz, x + dx)
                        if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LOG[n] and not lab[n]:
                            lab[n] = cid
                            q.append(n)
        if root is not None:
            zi, xi = ix(wx1 + root[2], wz1 + root[1])
            rem = bool(TREEZONE[zi, xi] and tgt[zi, xi] == 2 and not ET[zi, xi])
        else:
            if touches:
                rem = False
            else:
                zi, xi = ix(wx1 + vox[0][2], wz1 + vox[0][1])
                rem = bool(TREEZONE[zi, xi] and tgt[zi, xi] == 2 and not ET[zi, xi])
        comps.append((rem, root, vox))
    # leaves: nearest log component through leaves (BFS, max 8)
    q = deque()
    for c in zip(*np.nonzero(LOG)):
        q.append((c, 0))
    while q:
        (y, z, x), d = q.popleft()
        if d >= 8:
            continue
        cid = lab[y, z, x]
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (y + dy, z + dz, x + dx)
            if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and LEAF[n] and not lab[n]:
                lab[n] = cid
                q.append((n, d + 1))
    edits = {}

    def inside(x, z):
        return tx1 <= x <= tx2 and tz1 <= z <= tz2
    removed = np.zeros(len(comps) + 2, bool)
    for i, (rem, root, vox) in enumerate(comps):
        removed[i + 1] = rem
        if not rem:
            continue
        snag = 0
        if root is not None:
            rx, rz = wx1 + root[2], wz1 + root[1]
            hsh = P2.coordhash(np.array([rx]), np.array([rz]), 91)[0]
            snag = 0 if hsh > 0.30 else 2 + int(hsh * 1000) % 3
            if inside(rx, rz):
                st['trees_removed'] = st.get('trees_removed', 0) + 1
                if snag:
                    st['snags'] = st.get('snags', 0) + 1
                gb = blk[root[0] - 1, root[1], root[2]]
                if gb in ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:podzol', 'minecraft:rooted_dirt'):
                    edits[(rx, y0 + root[0] - 1, rz)] = 'minecraft:coarse_dirt'
        for (y, z, x) in vox:
            wx, wz = wx1 + x, wz1 + z
            if not inside(wx, wz):
                continue
            if snag and root is not None and x == root[2] and z == root[1] and root[0] <= y < root[0] + snag:
                b = blk[y, z, x]
                sp = b.split(':')[1].replace('_log', '').replace('_wood', '') if b.startswith('minecraft:') else 'oak'
                edits[(wx, y0 + y, wz)] = f'minecraft:stripped_{sp}_log'
            else:
                edits[(wx, y0 + y, wz)] = AIR
                st['log_cells'] = st.get('log_cells', 0) + 1
    LZ, LX = np.nonzero(LEAF.any(0))
    for y, z, x in zip(*np.nonzero(LEAF)):
        wx, wz = wx1 + x, wz1 + z
        if not inside(wx, wz):
            continue
        c = lab[y, z, x]
        zi, xi = ix(wx, wz)
        if c:
            kill = removed[c]
        else:   # orphan leaves (no log within 8): only on the barren side
            kill = bool(TREEZONE[zi, xi] and tgt[zi, xi] == 2 and not ET[zi, xi])
        if kill:
            edits[(wx, y0 + y, wz)] = AIR
            st['leaf_cells'] = st.get('leaf_cells', 0) + 1
            # vines / bee nests / cocoa hanging on removed leaves or logs
    for (wx, wy, wz), b in list(edits.items()):
        if b != AIR:
            continue
        x, y, z = wx - wx1, wy - y0, wz - wz1
        for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (y + dy, z + dz, x + dx)
            if 0 <= n[0] < ny and 0 <= n[1] < nz and 0 <= n[2] < nx and blk[n] in ATTACHED and inside(wx1 + n[2], wz1 + n[1]):
                yy = n[0]
                while yy >= 0 and blk[yy, n[1], n[2]] in ATTACHED:      # vine curtains hang down
                    edits[(wx1 + n[2], y0 + yy, wz1 + n[1])] = AIR
                    yy -= 1
    return edits


def surface_edits(blk, y0, wx1, wz1, tx1, tz1, tx2, tz2, st):
    edits = {}
    zi1, xi1 = ix(tx1, tz1)
    ch = change[zi1:zi1 + tz2 - tz1 + 1, xi1:xi1 + tx2 - tx1 + 1]

    def g(x, y, z):
        yy = y - y0
        if 0 <= yy < blk.shape[0]:
            return blk[yy, z - wz1, x - wx1]
        return None
    for dz, dx in zip(*np.nonzero(ch)):
        x, z = tx1 + int(dx), tz1 + int(dz)
        zi, xi = zi1 + int(dz), xi1 + int(dx)
        t, c = int(final[zi, xi]), int(cur[zi, xi])
        gy = int(H[zi, xi])
        n = 0
        while g(x, gy, z) == 'minecraft:cactus' and n < 5:
            gy -= 1
            n += 1
        if g(x, gy, z) not in TOPS[c]:
            st['skipped'] = st.get('skipped', 0) + 1
            continue
        r = float(rnd[zi, xi])
        r2 = P2.coordhash(np.array([x]), np.array([z]), 7)[0]
        above = g(x, gy + 1, z)
        keep_bush = t in (0, 2) and above == 'minecraft:dead_bush'
        for y in range(gy + 1, gy + 6):
            b = g(x, y, z)
            if b in PLANTS and not (keep_bush and y == gy + 1):
                edits[(x, y, z)] = AIR
            else:
                break
        key = {0: 'to_sand', 1: 'to_green', 2: 'to_barren'}[t] + {0: '_from_sand', 1: '_from_green', 2: '_from_barren'}[c]
        st[key] = st.get(key, 0) + 1
        if t == 1:
            surf, under = 'minecraft:grass_block', 'minecraft:dirt'
        elif t == 0:
            surf, under = 'minecraft:sand', 'minecraft:sand'
        elif badl[zi, xi]:
            surf, under = next(b for lim, b in TERRA_PICK if r < lim), 'minecraft:terracotta'
        elif rock[zi, xi] and not keep_bush:
            surf, under = next(b for lim, b in ROCKS if r < lim), 'minecraft:stone'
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
                edits[(x, gy + 1, z)] = 'minecraft:fern' if (PL['green_bio'][zi, xi] == 'minecraft:taiga' and r2 < 0.05) else 'minecraft:short_grass'
            elif r2 < 0.175:
                edits[(x, gy + 1, z)] = FLOWERS[int(r * 5) % 5]
        elif t == 2 and free and not keep_bush and surf != 'minecraft:gravel' and r2 < 0.03:
            edits[(x, gy + 1, z)] = 'minecraft:dead_bush'
    return edits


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
    ox, oy, oz = int(min(xs)), int(min(ys)), int(min(zs))
    w, h, l = int(max(xs)) - ox + 1, int(max(ys)) - oy + 1, int(max(zs)) - oz + 1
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


def run(mode, limit=None):
    dry = mode != 'place'
    t0 = time.time()
    tree_cells, trunks = make_trees()
    print('planned trees', len(trunks), 'cells', len(tree_cells), round(time.time() - t0), 's', flush=True)
    tc_by_tile = {}
    for c, b in tree_cells.items():
        tc_by_tile.setdefault(((c[0] - X1) // TILE, (c[2] - Z1) // TILE), {})[c] = b
    xmin, xmax = int(os.environ.get('XMIN', X1)), int(os.environ.get('XMAX', X2))
    zmin, zmax = int(os.environ.get('ZMIN', Z1)), int(os.environ.get('ZMAX', Z2))
    jobs, tot, n = [], {}, 0
    treework = PL['treework']
    try:
        state = json.load(open(STATE))
    except FileNotFoundError:
        state = {}
    done = state.setdefault('done', {})
    for tz in range(Z1, Z2 + 1, TILE):
        for tx in range(X1, X2 + 1, TILE):
            tx2, tz2 = min(tx + TILE - 1, X2), min(tz + TILE - 1, Z2)
            if tx2 < xmin or tx > xmax or tz2 < zmin or tz > zmax:
                continue
            zi1, xi1 = ix(tx, tz)
            sl = np.s_[zi1:zi1 + TILE, xi1:xi1 + TILE]
            tcells = tc_by_tile.get(((tx - X1) // TILE, (tz - Z1) // TILE), {})
            has_ch, has_tw = change[sl].any(), treework[sl].any()
            if not (has_ch or has_tw or tcells):
                continue
            if not dry and f'{tx},{tz}' in done:
                continue
            st = {}
            wx1, wz1 = max(X1, tx - MARGIN), max(Z1, tz - MARGIN)
            wx2, wz2 = min(X2, tx2 + MARGIN), min(Z2, tz2 + MARGIN)
            wsl = np.s_[wz1 - Z1:wz2 - Z1 + 1, wx1 - X1:wx2 - X1 + 1]
            land = ~PL['water'][wsl]
            hh = H[wsl][land] if land.any() else H[wsl]
            y1 = int(hh.min()) - 5
            y2 = int(WH[wsl].max()) + 2
            if tcells:
                y2 = max(y2, max(c[1] for c in tcells) + 1)
            y2 = min(y2, y1 + 127)
            blk = read_blocks(wx1, wz1, wx2, wz2, y1, y2)
            edits = {}
            if has_tw:
                edits.update(tree_removals(blk, y1, wx1, wz1, tx, tz, tx2, tz2, st))
            if has_ch:
                for c, b in surface_edits(blk, y1, wx1, wz1, tx, tz, tx2, tz2, st).items():
                    if c not in edits or b != AIR:
                        edits[c] = b
            if tcells:
                for (x, y, z), b in tcells.items():
                    cb = blk[y - y1, z - wz1, x - wx1] if 0 <= y - y1 < blk.shape[0] else 'minecraft:stone'
                    planned = edits.get((x, y, z))
                    if cb in AIRS or cb in PLANTS or planned in (AIR,) or planned in PLANTS:
                        edits[(x, y, z)] = b
                        if '_log' in b:
                            st['new_log_cells'] = st.get('new_log_cells', 0) + 1
                        else:
                            st['new_leaf_cells'] = st.get('new_leaf_cells', 0) + 1
                    else:
                        st['tree_cells_blocked'] = st.get('tree_cells_blocked', 0) + 1
                st['new_trees'] = sum(1 for t in trunks if tx <= t[0] <= tx2 and tz <= t[1] <= tz2)
            for part in split_jobs(edits):
                job = encode(part, f'damargania_east tile {tx},{tz}', dry)
                for k_ in range(120):
                    try:
                        res = mcp_server._bridge().post("jobs", job)
                        break
                    except Exception as e:  # bridge busy / reload by another agent: wait, never give up a tile half-done
                        print('retry post', tx, tz, str(e)[:80], flush=True)
                        time.sleep(10)
                jobs.append({"tile": [tx, tz], "id": res.get("id"), "origin": job["origin"], "size": job["size"], "cells": len(part),
                             "res": res if dry else res.get('phase')})
                if not dry:
                    while mcp_server._bridge().get("health")["queued_jobs"] > 10:
                        time.sleep(0.5)
            for k, v in st.items():
                tot[k] = tot.get(k, 0) + int(v)
            if not dry:
                done[f'{tx},{tz}'] = dict(jobs=[j['id'] for j in jobs if j['tile'] == [tx, tz]], stats=st)
                tmp = STATE + '.tmp'
                json.dump(state, open(tmp, 'w'))
                os.replace(tmp, STATE)
            n += 1
            if n % 50 == 0:
                print(n, 'tiles', len(jobs), 'jobs', round(time.time() - t0), 's', flush=True)
            if limit and n >= limit:
                break
        if limit and n >= limit:
            break
    if dry:
        json.dump(dict(mode=mode, stats=tot, jobs=jobs), open(HERE + 'jobs_dry.json', 'w'), indent=1)
    print(mode, 'tiles', n, 'jobs', len(jobs), tot, round(time.time() - t0), 's')


if __name__ == '__main__':
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
