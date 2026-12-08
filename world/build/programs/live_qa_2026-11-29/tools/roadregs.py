import json, math, sys
R = {r['id']: r for r in json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))['roads']}
regs = set()
for a, b in zip(R[sys.argv[1]]['points'], R[sys.argv[1]]['points'][1:]):
    L = max(1, int(math.dist(a[:2], b[:2])))
    for i in range(L + 1):
        x = a[0] + (b[0] - a[0]) * i / L; z = a[1] + (b[1] - a[1]) * i / L
        for dx in (-20, 20):
            for dz in (-20, 20): regs.add(f"{int(x + dx) >> 9}.{int(z + dz) >> 9}")
print(' '.join(sorted(regs)))
