"""python verify.py <name>: walk test of the placed trail. Reads the world back per segment and checks every trail cell:
standing surface found near the planned height, 2 blocks headroom, no water underfoot (bridge decks excepted), steps
between neighbouring trail cells <= 1 block, and centre-line continuity. Writes <name>_walk.json."""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/review")
import scan
name = sys.argv[1]
C = json.load(open(f'{name}_cells.json'))
cells = C['cells']
SOLIDISH = lambda b: b not in scan.NONSOLID and not scan.passable(b)
by_seg = {}
for c in cells: by_seg.setdefault(c['i'] // 140, []).append(c)
surf = {}; probs = {'no_surface': [], 'headroom': [], 'water': [], 'step>1': []}
for k, cs in sorted(by_seg.items()):
    xs = [c['x'] for c in cs]; zs = [c['z'] for c in cs]; ws = [c['walk'] for c in cs]
    v = scan.Vol(min(xs) - 1, int(min(ws)) - 4, min(zs) - 1, max(xs) + 1, int(max(ws)) + 4, max(zs) + 1)
    for c in cs:
        x, z, w = c['x'], c['z'], c['walk']
        found = None
        for y in range(int(w) + 2, int(w) - 4, -1):
            s = v.at(x, y, z); b = scan.base(s)
            if b == 'water': found = ('water', y + 1); break
            if SOLIDISH(b) or b.endswith('_slab'):
                top = y + (0.5 if (b.endswith('_slab') and 'type=bottom' in s) else 1)
                found = (b, top); break
        if not found: probs['no_surface'].append((x, z, w)); continue
        b, top = found
        if b == 'water' and not c['bridge']: probs['water'].append((x, z, top))
        surf[(x, z)] = top
        y0 = int(math.ceil(top))
        for h in (0, 1):
            bb = scan.base(v.at(x, y0 + h, z))
            if SOLIDISH(bb) or bb.endswith('_slab'):
                probs['headroom'].append((x, y0 + h, z, bb)); break
for (x, z), t in surf.items():
    for dx, dz in ((1, 0), (0, 1)):
        n = surf.get((x + dx, z + dz))
        if n is not None and abs(n - t) > 1: probs['step>1'].append((x, z, t, n))
S = C['S']; cl = []
for i in range(len(S)):
    k = (int(round(S[i][0])), int(round(S[i][1])))
    if k in surf: cl.append(surf[k])
jumps = [(i, a, b) for i, (a, b) in enumerate(zip(cl, cl[1:])) if abs(a - b) > 1]
res = {'cells': len(cells), 'surface_found': len(surf), 'problems': {k: len(v_) for k, v_ in probs.items()},
       'examples': {k: v_[:8] for k, v_ in probs.items() if v_}, 'centre_jumps>1': jumps[:10],
       'max_step_centre': max(abs(a - b) for a, b in zip(cl, cl[1:]))}
json.dump(res, open(f'{name}_walk.json', 'w'), indent=1)
print(json.dumps(res)[:1500])
