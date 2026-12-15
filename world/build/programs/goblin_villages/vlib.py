"""vlib: hut / path / palisade builders and the offline checks (light, walk, support) on top of blib.V"""
from blib import *
import heapq


def hip(w, x1, z1, x2, z2, ye, mat=TH):
    """hipped roof over the wall rectangle with one block of overhang"""
    i = 0; a1, a2, b1, b2 = x1 - 1, x2 + 1, z1 - 1, z2 + 1
    while a1 <= a2 and b1 <= b2:
        y = ye + i
        for x in range(a1, a2 + 1):
            for z in range(b1, b2 + 1):
                e = [f for f, t in (('south', z == b1), ('north', z == b2), ('east', x == a1), ('west', x == a2)) if t]
                if not e:
                    if i > 0: w.set(x, y, z, A)
                elif a1 == a2 or b1 == b2: w.set(x, y, z, slab(mat))
                else: w.set(x, y, z, stairs(mat, e[0]))
        a1 += 1; a2 -= 1; b1 += 1; b2 -= 1; i += 1
    return ye + i - 1


def hut(w, x1, z1, x2, z2, F, door, walls, post, floor, h=2, axis='x', roof='gable', mat=TH, stilts=None, win=None, found=None, wins=(), gablemat=None, over=1, end=1, ridge=None):
    """walls on the rectangle edge; F = floor block y; door = (side, k), k along that wall; returns the cell outside the door"""
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2); corner = x in (x1, x2) and z in (z1, z2)
            for y in range(F + 1, F + h + 6): w.set(x, y, z, A)
            w.set(x, F, z, pick(floor, x, F, z)); g = w.ground(x, z, F - 1)
            if stilts:
                if corner or (edge and ((x - x1) % 3 == 0 and z in (z1, z2) or (z - z1) % 3 == 0 and x in (x1, x2))):
                    for y in range(g + 1, F): w.set(x, y, z, stilts)
            else:
                for y in range(g + 1, F): w.set(x, y, z, pick(found or [(1, 'dirt')], x, y, z))
            if edge:
                for y in range(F + 1, F + h + 1): w.set(x, y, z, post if corner else pick(walls, x, y, z))
    at = lambda s, k: {'north': (k, z1), 'south': (k, z2), 'west': (x1, k), 'east': (x2, k)}[s]
    s, k = door; D = at(s, k); d = DV[s]
    if roof == 'gable': w.gable(x1, z1, x2, z2, F + h + 1, axis, mat, over, end, gablemat or walls, ridge)
    else: hip(w, x1, z1, x2, z2, F + h + 1, mat)
    for y in (F + 1, F + 2): w.set(D[0], y, D[1], A)
    for s2, k2 in wins: q = at(s2, k2); w.set(q[0], F + 2, q[1], win or fence('oak'))
    w.huts.append((x1, z1, x2, z2, F)); return D[0] + d[0], F, D[1] + d[1]


def line(p, q):
    n = max(abs(q[0] - p[0]), abs(q[1] - p[1])); return [(round(p[0] + (q[0] - p[0]) * i / n), round(p[1] + (q[1] - p[1]) * i / n)) for i in range(n + 1)] if n else [p]


def poly(pts):
    """4-connected cells along the corner points"""
    o = []
    for a, b in zip(pts, pts[1:]):
        for c in line(a, b):
            if o and o[-1] == c: continue
            if o and abs(o[-1][0] - c[0]) == 1 and abs(o[-1][1] - c[1]) == 1: o.append((c[0], o[-1][1]))
            o.append(c)
    return o


def inpoly(P):
    def f(x, z):
        c = False
        for (a, b), (d, e) in zip(P, P[1:] + P[:1]):
            if (b > z) != (e > z) and x < (d - a) * (z - b) / (e - b) + a: c = not c
        return c
    return f


def route(w, a, b, avoid=lambda x, z: False, bias=lambda x, z: 0, treepen=2, slope=3):
    """4-connected walk over the ground: steps of at most 1, no water, round the trees"""
    g = {}

    def G(x, z):
        if (x, z) not in g: g[(x, z)] = w.ground(x, z)
        return g[(x, z)]
    x1, y1, z1, x2, y2, z2 = w.box; H = [(0, a)]; C = {a: 0}; P = {}
    while H:
        c, p = heapq.heappop(H)
        if p == b: break
        if c > C[p]: continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dz)
            if not (x1 + 1 <= n[0] <= x2 - 1 and z1 + 1 <= n[1] <= z2 - 1) or avoid(*n): continue
            d = abs(G(*n) - G(*p))
            if d > 1 or w.wl(*n) is not None: continue
            b1 = nm(w.get(n[0], G(*n) + 1, n[1]))
            if b1.endswith('_log') or b1 == 'mushroom_stem': continue
            near = sum(nm(w.get(n[0] + i, G(*n) + 1, n[1] + j)).endswith('_log') for i in (-1, 0, 1) for j in (-1, 0, 1))
            k = c + 1 + d * slope + near * treepen + bias(*n) + 1.6 * noise(n[0], n[1], 6, 3)
            if k < C.get(n, 1e9): C[n] = k; P[n] = p; heapq.heappush(H, (k, n))
    else: raise SystemExit(f'no route {a} {b}')
    o = [b]
    while o[-1] != a: o.append(P[o[-1]])
    return o[::-1]


TRAIL = [(6, 'dirt_path'), (2, 'coarse_dirt'), (1, 'gravel')]
EDGE = [(2, 'coarse_dirt'), (1.2, 'dirt_path'), (5, None)]


def lay(w, cells, width=1, pal=TRAIL, edge=EDGE, headroom=3):
    c = set(cells); core = c | {(x + 1, z) for x, z in c} | {(x, z + 1) for x, z in c} if width else c
    for x, z in sorted({(x + i, z + j) for x, z in core for i in range(-width, width + 1) for j in range(-width, width + 1)}):
        w.dress(x, z, pal if (x, z) in core else edge, 5)
    for x, z in core:
        g = w.ground(x, z)
        for y in range(g + 1, g + 1 + headroom):
            b = w.get(x, y, z)
            if b != A and (soft(b) or nm(b).endswith('_leaves')): w.set(x, y, z, A)
    return core


# ---------------------------------------------------------------- checks
EMIT = {'torch': 14, 'wall_torch': 14, 'campfire': 15, 'lantern': 15, 'soul_torch': 10, 'shroomlight': 15, 'glow_lichen': 7}
NOTFULL = ('_leaves', '_fence', '_wall', '_trapdoor', '_carpet', '_banner', '_sign', '_slab', '_stairs', '_bed', '_fan', '_gate', '_door', '_pot', '_skull', '_dripstone', 'mangrove_roots', '_pane')


def opaque(b):
    n = nm(b); return not (soft(b) or n in EMIT or n in ('water', 'ladder', 'cobweb', 'chest', 'potatoes', 'beetroots', 'wheat', 'carrots', 'cauldron', 'composter') or n.endswith(NOTFULL))


def light(w, box):
    L = {}; q = collections.deque(); x1, y1, z1, x2, y2, z2 = box
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(y1, y2 + 1):
                b = w.get(x, y, z); e = EMIT.get(nm(b), 0)
                if e and 'lit=false' not in b: L[(x, y, z)] = e; q.append((x, y, z))
    while q:
        p = q.popleft(); l = L[p]
        if l <= 1: continue
        for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (p[0] + a, p[1] + b, p[2] + c)
            if not (x1 <= n[0] <= x2 and y1 <= n[1] <= y2 and z1 <= n[2] <= z2) or L.get(n, 0) >= l - 1 or opaque(w.get(*n)): continue
            L[n] = l - 1; q.append(n)
    return L


def passable(b):
    n = nm(b); return soft(b) and n not in ('cobweb', 'sweet_berry_bush') or n in ('torch', 'wall_torch', 'ladder') or n.endswith(('_carpet', '_wall_banner', '_sign', '_wall_fan', '_wall_skull', '_button')) or (n.endswith(('_trapdoor', '_gate')) and 'open=true' in b)


def stand(w, x, y, z):
    """a 2-high body fits with its feet in (x,y,z)"""
    b = w.get(x, y - 1, z); n = nm(b)
    if not passable(w.get(x, y, z)) or not passable(w.get(x, y + 1, z)): return False
    return nm(w.get(x, y, z)) == 'ladder' or n == 'ladder' or not (passable(b) or n in ('water', 'campfire', 'cobweb', 'sweet_berry_bush', 'pointed_dripstone') or n.endswith(('_fence', '_wall', '_leaves')))


def walk(w, start, box):
    seen = {start}; q = collections.deque([start]); x1, y1, z1, x2, y2, z2 = box
    while q:
        x, y, z = q.popleft(); nb = []
        if nm(w.get(x, y, z)) == 'ladder': nb += [(x, y + 1, z)]
        if nm(w.get(x, y - 1, z)) == 'ladder': nb += [(x, y - 1, z)]
        for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb.append((x + a, y, z + c))
            if passable(w.get(x, y + 2, z)): nb.append((x + a, y + 1, z + c))
            if passable(w.get(x + a, y, z + c)) and passable(w.get(x + a, y + 1, z + c)): nb += [(x + a, y - 1, z + c), (x + a, y - 2, z + c)]
        for n in nb:
            if n in seen or not (x1 <= n[0] <= x2 and y1 <= n[1] <= y2 and z1 <= n[2] <= z2): continue
            if stand(w, *n): seen.add(n); q.append(n)
    return seen


def support(w):
    bad = []
    full = lambda s: not soft(s) and nm(s) not in ('water', 'torch', 'wall_torch', 'campfire', 'lantern', 'ladder', 'cobweb') and not nm(s).endswith(('_carpet', '_banner', '_sign', '_fan', '_skull', '_bed'))
    soil = ('grass_block', 'dirt', 'podzol', 'coarse_dirt', 'rooted_dirt', 'moss_block', 'mud', 'farmland', 'mycelium', 'clay', 'sand', 'gravel', 'water')
    for (x, y, z), b in w.ed.items():
        n = nm(b); d = w.get(x, y - 1, z); dn = nm(d); p = dict(k.split('=') for k in b[b.index('[') + 1:-1].split(',')) if '[' in b else {}; up = w.get(x, y + 1, z)
        if n == 'torch' and (not full(d) or dn.endswith(('_trapdoor', '_leaves')) or dn.endswith('_slab') and 'type=bottom' in d or dn.endswith('_stairs') and 'half=bottom' in d): bad.append(((x, y, z), n, dn))
        if n in ('wall_torch', 'ladder') or n.endswith(('_wall_banner', '_wall_fan', 'wall_sign', 'wall_skull')):
            a = DV[OPP[p['facing']]]; o = w.get(x + a[0], y, z + a[1])
            if not full(o) or nm(o).endswith(('_leaves', '_fence', '_wall', '_slab', '_trapdoor')): bad.append(((x, y, z), n, nm(o)))
        if n == 'lantern':
            o = up if 'hanging=true' in b else d
            if soft(o) or nm(o).endswith('_leaves'): bad.append(((x, y, z), n, nm(o)))
        if n.endswith(('_carpet', '_sign', '_pot')) and 'wall' not in n and soft(d): bad.append(((x, y, z), n, dn))
        if n in ('short_grass', 'fern', 'sweet_berry_bush', 'dandelion', 'poppy', 'dead_bush', 'oxeye_daisy') and dn not in soil[:8]: bad.append(((x, y, z), n, dn))
        if n in ('wheat', 'potatoes', 'beetroots', 'carrots') and dn != 'farmland': bad.append(((x, y, z), n, dn))
        if n in ('dirt_path', 'farmland') and opaque(up) and nm(up) != 'hay_block': bad.append(((x, y, z), n + ' under', nm(up)))
        if n in ('gravel', 'sand') and soft(d): bad.append(((x, y, z), n, dn))
        if soft(up) and nm(up) not in ('air', 'cave_air', 'moss_carpet') and n not in soil and not n.endswith('_leaves') and 'cobweb' not in nm(up) and n != nm(up): bad.append(((x, y + 1, z), 'plant ' + nm(up), n))
    return bad


def tidy(w):
    """no plant stays on a cell that is no longer soil"""
    soil = ('grass_block', 'dirt', 'podzol', 'coarse_dirt', 'rooted_dirt', 'moss_block', 'mud', 'farmland', 'mycelium', 'clay', 'sand', 'gravel', 'water', 'sugar_cane')
    for (x, y, z), b in list(w.ed.items()):
        for k in (1, 2):
            u = w.get(x, y + k, z)
            if not soft(u) or nm(u) in ('air', 'cave_air', 'moss_carpet') or nm(b) in soil and b != A: break
            if nm(b).endswith('_leaves') or nm(b) == nm(u): break
            w.set(x, y + k, z, A)


def spawnable(w, L, box, inside):
    """dark full-block tops (roofs too) inside the village, where a monster could appear"""
    o = []
    for x in range(box[0], box[3] + 1):
        for z in range(box[2], box[5] + 1):
            if inside(x, z):
                for y in range(box[1] + 1, box[4] - 1):
                    if L.get((x, y, z), 0) == 0 and opaque(w.get(x, y - 1, z)) and passable(w.get(x, y, z)) and passable(w.get(x, y + 1, z)) and y >= w.g0(x, z) - 2 and nm(w.get(x, y, z)) != 'water': o.append((x, y, z))
    return o


def report(w, box, start, chief, inside, lightmin=1):
    b = support(w); print('support', len(b), b[:14]); L = light(w, box); S = walk(w, start, box)
    print('chief reachable', chief in S, 'feet', chief, 'ground', w.get(chief[0], chief[1] - 1, chief[2]), 'free around', sum(any(stand(w, chief[0] + a, chief[1] + k, chief[2] + c) for k in (-1, 0, 1)) for a in (-1, 0, 1) for c in (-1, 0, 1)), '/9')

    def near(p, r=2): return any((p[0] + a, p[1] + k, p[2] + c) in S for a in range(-r, r + 1) for c in range(-r, r + 1) if abs(a) + abs(c) <= r for k in (-1, 0, 1, 2))
    print('beds', len(w.beds), 'unreached', [b for b in w.beds if not near(b)]); print('containers', len(w.chests), 'unreached', [b for b in w.chests if not near(b)])
    ins = [p for p in S if inside(p[0], p[2])]; dark = [p for p in ins if L.get(p, 0) < lightmin]; d2 = spawnable(w, L, box, inside); print('dark tops', len(d2), d2[:24]); print('walkable inside', len(ins), 'dark', len(dark), sorted(dark)[:16])
    return L, S


def preview(w, box, name, rots=(0, 2), S=12, noleaves=True, **k):
    fs = []
    for r in rots: iso(w, box, f'{name}_{r}.png', r, S, noleaves, **k); fs.append(f'{name}_{r}.png')
    return fs


def trail(w, a, b, every=12, avoid=lambda x, z: False, m='oak', sign=None, skip=6, bias=lambda x, z: 0, treepen=2):
    """route a (village) -> b (road), lay it and set torch posts on alternating sides"""
    cells = route(w, a, b, avoid, bias, treepen); core = lay(w, cells, 1, TRAIL, EDGE); n = 0; posts = []
    for i in range(skip, len(cells) - 4):
        if i - (posts[-1][0] if posts else -99) < every: continue
        x, z = cells[i]; dx, dz = cells[i + 1][0] - cells[i - 1][0], cells[i + 1][1] - cells[i - 1][1]
        for s in ((1, -1) if len(posts) % 2 else (-1, 1)):
            for r in (2, 3):
                q = (x + (s * r if abs(dz) >= abs(dx) else 0), z + (s * r if abs(dx) > abs(dz) else 0)); g = w.ground(*q)
                if q in core or w.wl(*q) is not None or abs(g - w.ground(x, z)) > 1 or (q[0], g, q[1]) in w.lock or not soft(w.get(q[0], g + 1, q[1])) or nm(w.get(q[0], g, q[1])) not in NATTOP: continue
                for y in range(g + 1, g + 5):
                    u = w.get(q[0], y, q[1])
                    if u != A and (soft(u) or nm(u).endswith('_leaves')): w.set(q[0], y, q[1], A)
                w.post_torch(*q, m=m); posts.append((i, *q)); break
            else: continue
            break
    print('trail', len(cells), 'cells, posts', [p[1:] for p in posts]); return cells
