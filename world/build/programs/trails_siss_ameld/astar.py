import heapq, math, numpy as np
NATURAL = {'grass_block','dirt','coarse_dirt','podzol','mud','sand','red_sand','gravel','clay','stone','andesite','diorite',
           'granite','tuff','moss_block','dirt_path','rooted_dirt','mycelium','water','seagrass','tall_seagrass','kelp',
           'kelp_plant','calcite','snow','snow_block','deepslate','sandstone','muddy_mangrove_roots','lily_pad','ice','air','cobblestone_slab'}
def bname(s): return s.split('[')[0].split(':')[-1]
def dilate(m, r):
    o = m.copy()
    for dz in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dz * dz <= r * r + r:
                o |= np.roll(np.roll(m, dz, 0), dx, 1)
    return o
def masks(B):
    nm = np.vectorize(bname)(B)
    water = np.isin(nm, ['water', 'seagrass', 'tall_seagrass', 'kelp', 'kelp_plant', 'lily_pad'])
    log = np.vectorize(lambda s: 'log' in s or s.endswith('_wood') or 'mushroom' in s)(nm)
    nat = np.vectorize(lambda s: s in NATURAL or s.endswith('_ore') or 'log' in s or s.endswith('_wood') or 'mushroom' in s)(nm)
    return nm, water, log, ~nat
def astar(H, ban, water, S, E, X0, Z0, wcost=60.0, nearw=None, extra=None):
    L, W = H.shape
    Hf = H.astype(float)
    gy, gx = np.gradient(Hf); G = np.hypot(gx, gy)
    PM = np.full_like(Hf, -999)
    for dz in range(-4, 5):
        for dx in range(-4, 5):
            PM = np.maximum(PM, np.roll(np.roll(Hf, dz, 0), dx, 1))
    PIT = np.clip(PM - Hf - 2, 0, 12)
    sx, sz = S[0] - X0, S[1] - Z0; ex, ez = E[0] - X0, E[1] - Z0
    best = {(sx, sz): 0.0}; prev = {}; q = [(0.0, 0.0, sx, sz)]
    while q:
        f, gc, x, z = heapq.heappop(q)
        if (x, z) == (ex, ez): break
        if gc > best[(x, z)]: continue
        h0 = H[z, x]
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if not dx and not dz: continue
                nx, nz = x + dx, z + dz
                if not (0 <= nx < W and 0 <= nz < L) or ban[nz, nx]: continue
                dh = int(H[nz, nx]) - int(h0)
                if abs(dh) > 3: continue
                d = 1.4142 if dx and dz else 1.0
                c = d * (1 + 0.8 * G[nz, nx]) + 3.0 * abs(dh) ** 1.6 + d * 2.0 * PIT[nz, nx]
                if water[nz, nx]: c += wcost * d
                if nearw is not None and nearw[nz, nx]: c += 1.5 * d
                if extra is not None: c += d * extra[nz, nx]
                ng = gc + c
                if ng < best.get((nx, nz), 1e18):
                    best[(nx, nz)] = ng; prev[(nx, nz)] = (x, z)
                    heapq.heappush(q, (ng + math.hypot(nx - ex, nz - ez), ng, nx, nz))
    p = [(ex, ez)]
    while p[-1] != (sx, sz): p.append(prev[p[-1]])
    return [(x + X0, z + Z0) for x, z in p[::-1]]
def dijkstra_to(H, ban, water, S, goals, X0, Z0, wcost=60.0, nearw=None, extra=None):
    """Like astar but stops at the first reached cell of the goal set (no heuristic)."""
    L, W = H.shape
    Hf = H.astype(float)
    gy, gx = np.gradient(Hf); G = np.hypot(gx, gy)
    PM = np.full_like(Hf, -999)
    for dz in range(-4, 5):
        for dx in range(-4, 5):
            PM = np.maximum(PM, np.roll(np.roll(Hf, dz, 0), dx, 1))
    PIT = np.clip(PM - Hf - 2, 0, 12)
    gs = {(x - X0, z - Z0) for x, z in goals}
    sx, sz = S[0] - X0, S[1] - Z0
    best = {(sx, sz): 0.0}; prev = {}; q = [(0.0, sx, sz)]; end = None
    while q:
        gc, x, z = heapq.heappop(q)
        if (x, z) in gs: end = (x, z); break
        if gc > best[(x, z)]: continue
        h0 = H[z, x]
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if not dx and not dz: continue
                nx, nz = x + dx, z + dz
                if not (0 <= nx < W and 0 <= nz < L) or ban[nz, nx]: continue
                dh = int(H[nz, nx]) - int(h0)
                if abs(dh) > 3: continue
                d = 1.4142 if dx and dz else 1.0
                c = d * (1 + 0.8 * G[nz, nx]) + 3.0 * abs(dh) ** 1.6 + d * 2.0 * PIT[nz, nx]
                if water[nz, nx]: c += wcost * d
                if nearw is not None and nearw[nz, nx]: c += 1.5 * d
                if extra is not None: c += d * extra[nz, nx]
                ng = gc + c
                if ng < best.get((nx, nz), 1e18):
                    best[(nx, nz)] = ng; prev[(nx, nz)] = (x, z)
                    heapq.heappush(q, (ng, nx, nz))
    p = [end]
    while p[-1] != (sx, sz): p.append(prev[p[-1]])
    return [(x + X0, z + Z0) for x, z in p[::-1]]
