"""A* on the downloaded heightmap for a 3-wide terrain-following trail. route(start, goal, box) -> list of cells."""
import heapq, math, tops
FOOT = 1
def ok(x, z):
    t = tops.top(x, z)
    if t is None: return None
    n = tops.short(t[3])
    if n in ("water", "lava", "ice") or "waterlogged=true" in t[3]: return None
    return t[2]
def route(start, goal, box, maxdh=1):
    x1, z1, x2, z2 = box
    H = {}
    def h(p):
        if p not in H:
            # the 3x3 footprint must be dry and within 1 of the centre
            c = ok(*p)
            if c is None: H[p] = None
            else:
                fs = [ok(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
                H[p] = None if any(f is None or abs(f - c) > FOOT for f in fs) else c
        return H[p]
    openq = [(0, start)]; g = {start: 0}; came = {}
    while openq:
        f, p = heapq.heappop(openq)
        if p == goal: break
        hp = h(p)
        if hp is None and p != start: continue
        for dx, dz in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            q = (p[0] + dx, p[1] + dz)
            if not (x1 <= q[0] <= x2 and z1 <= q[1] <= z2): continue
            hq = h(q)
            if hq is None: continue
            dh = abs(hq - (hp if hp is not None else hq))
            if dh > maxdh: continue
            step = math.hypot(dx, dz)
            ng = g[p] + step * (1 + 3 * dh)
            if ng < g.get(q, 1e18):
                g[q] = ng; came[q] = p
                heapq.heappush(openq, (ng + math.hypot(goal[0] - q[0], goal[1] - q[1]), q))
    if goal not in came: return None
    path = [goal]
    while path[-1] != start: path.append(came[path[-1]])
    return path[::-1]
