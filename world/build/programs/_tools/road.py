"""road.py <out.json> <width> <block> x1,z1 x2,z2 ... [--edge BLOCK] [--bridge BLOCK]
Terrain-following road: reads the terrain heightmap via the bridge, keeps steps <= 1 block, fills dips under the
road (dirt), clears 3 blocks of headroom, decks over water at water level + 1 with fences. Writes a forge program
whose origin is printed (use apply_build with that origin)."""
import json, math, sys
sys.path.insert(0, r"C:\ttl\r2-src\tools\forge"); sys.path.insert(1, r"C:\ttl\r2-src\tools")
import client

args = sys.argv[1:]
out, width, block = args[0], int(args[1]), args[2]
edge = None; bridge = "minecraft:spruce_planks"
pts = []
i = 3
while i < len(args):
    if args[i] == "--edge":
        edge = args[i + 1]; i += 2; continue
    if args[i] == "--force":
        i += 1; continue
    if args[i] == "--bridge":
        bridge = args[i + 1]; i += 2; continue
    pts.append(tuple(map(int, args[i].split(",")))); i += 1
half = width / 2
xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
X1, Z1, X2, Z2 = min(xs) - width - 2, min(zs) - width - 2, max(xs) + width + 2, max(zs) + width + 2
d = client.Bridge(timeout=900).get("region", dim="minecraft:overworld", x1=X1, y1=0, z1=Z1, x2=X2, y2=0, z2=Z2, mode="heightmap", surface="terrain")
w, l = d["size"]
blk = []
for c, v in d["blocks_rle"]:
    blk.extend([v] * c)
pal = d["block_palette"]
def H(x, z):
    i = (z - Z1) * w + (x - X1)
    return d["heights"][i], (pal[blk[i]] if blk[i] >= 0 else "")
# centreline samples
line = []
for (ax, az), (bx, bz) in zip(pts, pts[1:]):
    n = max(abs(bx - ax), abs(bz - az))
    for k in range(n):
        line.append((round(ax + (bx - ax) * k / n), round(az + (bz - az) * k / n)))
line.append(pts[-1])
ys, wet = [], []
for (x, z) in line:
    h, b = H(x, z)
    if "water" in b:
        ys.append(h + 1); wet.append(True)       # deck one above the water surface block
    else:
        if "log" in b or "leaves" in b:
            h = ys[-1] - 1 if ys else h
        ys.append(h); wet.append(False)
jumps = [(line[k], ys[k - 1], ys[k]) for k in range(1, len(ys)) if ys[k] - ys[k - 1] > 3]
if jumps and "--force" not in sys.argv:
    raise SystemExit("ABORT: terrain jumps >3 (building or cliff on the route?): " + str(jumps[:6]))
# median smoothing then limit grade to 1/step (raise lows, so we build up, not dig)
sm = []
for k in range(len(ys)):
    win = sorted(ys[max(0, k - 2):k + 3]); sm.append(win[len(win) // 2])
for k in range(len(ys)):
    if wet[k]:
        sm[k] = max(sm[k], ys[k])
for _ in range(2):
    for k in range(1, len(sm)):
        sm[k] = max(sm[k], sm[k - 1] - 1)
    for k in range(len(sm) - 2, -1, -1):
        sm[k] = max(sm[k], sm[k + 1] - 1)
ymin = min(min(sm) - 6, min(h for h in d["heights"] if h is not None) if False else min(sm) - 6)
ymax = max(sm) + 4
cells = {}
for k, (x, z) in enumerate(line):
    y = sm[k]
    for dx in range(-int(half) - 1, int(half) + 2):
        for dz in range(-int(half) - 1, int(half) + 2):
            # distance to the local segment direction approximated by distance to the centre sample
            if math.hypot(dx, dz) > half:
                continue
            cx, cz = x + dx, z + dz
            if (cx, cz) in cells and cells[(cx, cz)][0] >= y:
                continue
            cells[(cx, cz)] = (y, wet[k])
ops = []
for (cx, cz), (y, isw) in cells.items():
    h, b = H(cx, cz)
    lx, lz = cx - X1, cz - Z1
    if isw or "water" in b:
        ops.append({"op": "set", "at": [lx, y - ymin, lz], "block": bridge})
        continue
    if h is not None and h < y:  # embankment
        ops.append({"op": "fill", "from": [lx, max(h, y - 6) - ymin, lz], "to": [lx, y - 1 - ymin, lz], "block": "minecraft:dirt"})
    ops.append({"op": "set", "at": [lx, y - ymin, lz], "block": block})
    ops.append({"op": "clear", "from": [lx, y + 1 - ymin, lz], "to": [lx, y + 3 - ymin, lz]})
# fences along water decks
for k, (x, z) in enumerate(line):
    if not wet[k]:
        continue
    for s in (-1, 1):
        # perpendicular of local direction
        a = line[max(0, k - 1)]; b2 = line[min(len(line) - 1, k + 1)]
        dx, dz = b2[0] - a[0], b2[1] - a[1]
        n = math.hypot(dx, dz) or 1
        px, pz = round(x - s * dz / n * (half + 0.5)), round(z + s * dx / n * (half + 0.5))
        if (px, pz) in cells:
            continue
        ops.append({"op": "set", "at": [px - X1, sm[k] - ymin, pz - Z1], "block": bridge})
        ops.append({"op": "set", "at": [px - X1, sm[k] + 1 - ymin, pz - Z1], "block": "minecraft:spruce_fence"})
prog = {"name": out.split("\\")[-1].split("/")[-1].replace(".json", ""), "size": [X2 - X1 + 1, ymax - ymin + 1, Z2 - Z1 + 1], "ops": ops}
json.dump(prog, open(out, "w"), separators=(",", ":"))
print(json.dumps({"origin": [X1, ymin, Z1], "len": len(line), "y": [min(sm), max(sm)], "wet": sum(wet), "ops": len(ops)}))
