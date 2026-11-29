"""Write a temporary bridge.json whose rimuru_r2_settlement box is split into boxes that cover every cell of the
original box EXCEPT the chain cells (one 1x1xN column per lamp, between the lamp's log and the roof above)."""
import json, itertools
ORIG = json.load(open('bridge.json.bak', encoding='utf-8'))
lamps = [l for l in json.load(open('lamps_found.json')) if l['lantern'] != [-17, 72, -6]]  # (-17,72,-6) hangs from a spruce beam
holes = [((l['log'][0], l['log'][1] + 1, l['log'][2]), (l['log'][0], l['roof'][1] - 1, l['log'][2])) for l in lamps]
def sub(b, h):
    (ax, ay, az), (bx, by, bz) = b; (hx1, hy1, hz1), (hx2, hy2, hz2) = h
    if hx2 < ax or hx1 > bx or hy2 < ay or hy1 > by or hz2 < az or hz1 > bz: return [b]
    out = []
    if ax < hx1: out.append(((ax, ay, az), (hx1 - 1, by, bz)))
    if hx2 < bx: out.append(((hx2 + 1, ay, az), (bx, by, bz)))
    x1, x2 = max(ax, hx1), min(bx, hx2)
    if az < hz1: out.append(((x1, ay, az), (x2, by, hz1 - 1)))
    if hz2 < bz: out.append(((x1, ay, hz2 + 1), (x2, by, bz)))
    z1, z2 = max(az, hz1), min(bz, hz2)
    if ay < hy1: out.append(((x1, ay, z1), (x2, hy1 - 1, z2)))
    if hy2 < by: out.append(((x1, hy2 + 1, z1), (x2, by, z2)))
    return out
r = [p for p in ORIG['protect'] if p['name'] == 'rimuru_r2_settlement'][0]
boxes = [(tuple(r['from']), tuple(r['to']))]
for h in holes:
    boxes = [nb for b in boxes for nb in sub(b, h)]
# proof: cell count of the parts == original minus the holes, parts disjoint
vol = lambda b: (b[1][0] - b[0][0] + 1) * (b[1][1] - b[0][1] + 1) * (b[1][2] - b[0][2] + 1)
total = vol((tuple(r['from']), tuple(r['to']))); hv = sum(vol(h) for h in holes)
assert sum(vol(b) for b in boxes) == total - hv, (sum(vol(b) for b in boxes), total, hv)
new = dict(ORIG); prot = []
for p in ORIG['protect']:
    if p['name'] != 'rimuru_r2_settlement': prot.append(p); continue
    for i, (a, b) in enumerate(boxes):
        prot.append({"name": f"rimuru_r2_settlement_part{i:02d}", "dim": p['dim'], "from": list(a), "to": list(b)})
new['protect'] = prot
json.dump(new, open('bridge.exception.json', 'w', encoding='utf-8'), indent=1)
json.dump([{"lantern": l['lantern'], "from": list(h[0]), "to": list(h[1]), "chains": h[1][1] - h[0][1] + 1} for l, h in zip(lamps, holes)], open('chain_cells.json', 'w'), indent=1)
print('parts', len(boxes), 'hole cells', hv, 'holes', holes)
