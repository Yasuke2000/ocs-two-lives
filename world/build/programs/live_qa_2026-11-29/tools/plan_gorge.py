import mca, tops, audit, json, sys
OW = "execute in minecraft:overworld run "
X1, X2, Z1, Z2 = map(int, sys.argv[1:5])     # road cells box (inclusive)
axis = sys.argv[5] if len(sys.argv) > 5 else "x"   # road runs along x (edges at Z1-1, Z2+1) or z
def surf(x, z):
    t = tops.top(x, z); y = t[2]
    if tops.short(t[3]).endswith("_slab"): y -= 1
    return y, t
def hanging(x, z, y):
    d = 0; dirt = 0
    while d < 22:
        b = mca.block(x, y - 1 - d, z)
        if b is None or tops.airlike(b) or tops.short(b) in ("water", "lava"): break
        if tops.short(b) in ("dirt", "coarse_dirt", "grass_block", "dirt_path", "rooted_dirt"): dirt += 1
        d += 1
    if d >= 22: return None
    g = 0
    while g < 80:
        b = mca.block(x, y - 1 - d - g, z)
        if b is None or not (tops.airlike(b) or tops.short(b) == "water"): break
        g += 1
    if g >= 3 and (d <= 1 or dirt >= 0.6 * d): return d, g
    return None
cmds = []; span = set(); info = {}
cells = [(x, z) for x in range(X1, X2 + 1) for z in range(Z1, Z2 + 1)]
for x, z in cells:
    y, t = surf(x, z)
    h = hanging(x, z, y)
    info[(x, z)] = (y, h)
    if h: span.add(x if axis == "x" else z)
if not span: print("nothing hangs"); sys.exit()
s1, s2 = min(span), max(span)
print("span", s1, s2)
def road_y_at(a, b):
    return info[(a, b)][0]
for x, z in cells:
    a = x if axis == "x" else z
    if not (s1 <= a <= s2): continue
    y, h = info[(x, z)]
    # deck: road surface kept, one spruce plank layer under it; the hanging dirt below goes
    cmds.append(f"{OW}setblock {x} {y - 1} {z} minecraft:spruce_planks")
    if h:
        d, g = h
        if d > 1:
            cmds.append(f"{OW}fill {x} {y - d} {z} {x} {y - 2} {z} minecraft:air")
# edges: plank deck + fence railing; log pillars every 5 along each edge down to the ground
edges = []
for a in range(s1, s2 + 1):
    if axis == "x":
        edges += [((a, Z1 - 1), (a, Z1)), ((a, Z2 + 1), (a, Z2))]
    else:
        edges += [((X1 - 1, a), (X1, a)), ((X2 + 1, a), (X2, a))]
for (ex, ez), (rx, rz) in edges:
    y = info[(rx, rz)][0]
    cmds.append(f"{OW}fill {ex} {y - 1} {ez} {ex} {y} {ez} minecraft:spruce_planks")
    cmds.append(f"{OW}setblock {ex} {y + 1} {ez} minecraft:spruce_fence")
    a = ex if axis == "x" else ez
    if (a - s1) % 5 == 0 or a == s2:
        # pillar down to the first solid block
        yy = y - 2; n = 0
        while n < 60:
            b = mca.block(ex, yy - n, ez)
            if b is None or not (tops.airlike(b) or tops.short(b) in ("water",) or tops.short(b) in ("dirt", "coarse_dirt", "grass_block")):
                break
            n += 1
        if n:
            cmds.append(f"{OW}fill {ex} {yy - n + 1} {ez} {ex} {yy} {ez} minecraft:spruce_log")
print(len(cmds))
open(sys.argv[6] if len(sys.argv) > 6 else "cmd_bridge.txt", "w").write("\n".join(cmds) + "\n")
