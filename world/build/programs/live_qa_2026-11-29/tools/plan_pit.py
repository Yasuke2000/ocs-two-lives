import tops, mca, math, json
X1, X2, Z1, Z2 = -16, 18, -1024, -992
WAY = (-10, -5, -999, -993)   # f4_arrival waystone box + 1
def inway(x, z): return WAY[0] <= x <= WAY[1] and WAY[2] <= z <= WAY[3]
cells = {}
for x in range(X1, X2 + 1):
    for z in range(Z1, Z2 + 1):
        t = tops.top(x, z)
        cells[(x, z)] = (t[2], tops.short(t[3]))
pit = {p for p, (y, n) in cells.items() if n in ('stone', 'grave_simple', 'andesite', 'diorite', 'granite', 'tuff', 'gravel', 'cobblestone', 'water') and y <= 68 and not inway(*p)}
rim = [(p, y) for p, (y, n) in cells.items() if p not in pit and not inway(*p) and n not in ('stone',) and 64 <= y <= 72]
T = {}
for p in pit:
    num = den = 0.0
    for q, y in rim:
        d2 = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
        w = 1.0 / (d2 ** 1.5 + 1e-6); num += w * y; den += w
    T[p] = num / den
# the arrival spot and the road junction sit at 70 (stand at 71)
for p in pit:
    d = math.hypot(p[0] + 4, p[1] + 1004)
    dj = min(math.hypot(p[0] - 0, p[1] + 1000), 99)
    if d <= 4 or dj <= 3: T[p] = 70
    elif d <= 8: T[p] = max(T[p], 70 - (d - 4) * 0.5)
T = {p: min(70, int(round(v))) for p, v in T.items()}
# only raise
fill = {p: t for p, t in T.items() if t > cells[p][0]}
json.dump({f"{x},{z}": t for (x, z), t in fill.items()}, open('pit_target.json', 'w'))
for z in range(Z1, Z2 + 1):
    print(z, ''.join((str(fill[(x, z)] - 60) if (x, z) in fill else '.') if (x, z) in pit else ('W' if inway(x, z) else ' ') for x in range(X1, X2 + 1)))
print(len(pit), 'pit cells', len(fill), 'to raise; volume', sum(t - cells[p][0] for p, t in fill.items()))
