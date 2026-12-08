import json, math, tops, mca, lay, struct, zlib, audit
OW = "execute in minecraft:overworld run "
cmds = []
# A. bot graves at the spawn
def chunk_nbt(cx, cz):
    data = mca.region(cx >> 5, cz >> 5)
    i = 4 * ((cx & 31) + (cz & 31) * 32); off = int.from_bytes(data[i:i + 3], 'big')
    p = off * 4096; ln = struct.unpack_from('>i', data, p)[0]
    return mca.NBT(zlib.decompress(data[p + 5:p + 4 + ln])).root()
graves = []
for cx in range(-2, 2):
    for cz in range(-64, -61):
        for be in chunk_nbt(cx, cz).get('block_entities', []):
            if 'grave' in be.get('id', '') and str(be.get('ownerName', '')).startswith('TtlBot'):
                graves.append((be['x'], be['y'], be['z'], be['ownerName']))
for x, y, z, o in graves:
    cmds.append(f"{OW}setblock {x} {y} {z} minecraft:air")
gcol = {(x, z): y for x, y, z, o in graves}
# B. the pit, filled to the rim's natural height (arrival spot 70)
fill = {tuple(map(int, k.split(','))): t for k, t in json.load(open('pit_target.json')).items()}
for (x, z), T in sorted(fill.items()):
    t = tops.top(x, z); y0 = t[2]
    if (x, z) in gcol: y0 = gcol[(x, z)] - 1
    if T - 4 > y0: cmds.append(f"{OW}fill {x} {y0 + 1} {z} {x} {T - 4} {z} minecraft:stone")
    lo = max(y0 + 1, T - 3)
    if T - 1 >= lo: cmds.append(f"{OW}fill {x} {lo} {z} {x} {T - 1} {z} minecraft:dirt")
    cmds.append(f"{OW}setblock {x} {T} {z} minecraft:grass_block")
# C. the road along the Dwarven Road centre line, 3 wide, on the design surface (first air 71 -> block 70)
R = {r['id']: r for r in json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))['roads']}
pts = [p for p in R['tempest_dwargon']['points'] if -1078 <= p[1] <= -925]
def J(x, z):
    r = lay.H(x, z, 11)
    return "minecraft:dirt_path" if r < 0.7 else "minecraft:gravel" if r < 0.82 else "minecraft:coarse_dirt" if r < 0.92 else "minecraft:cobblestone"
WAY = (-10, -5, -999, -993)
road = {}
for a, b in zip(pts, pts[1:]):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L * 3))
    for i in range(n + 1):
        f = i / n; x = a[0] + (b[0] - a[0]) * f; z = a[1] + (b[1] - a[1]) * f; h = a[2] + (b[2] - a[2]) * f
        tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for o in (-1.2, -0.6, 0, 0.6, 1.2):
            c = (int(math.floor(x - tz * o + 0.5)), int(math.floor(z + tx * o + 0.5)))
            if WAY[0] <= c[0] <= WAY[1] and WAY[2] <= c[1] <= WAY[3]: continue
            road[c] = int(math.floor(h + 0.5)) - 1
ups = 0
for (x, z), T in sorted(road.items()):
    T0 = fill.get((x, z))
    t = tops.top(x, z); y0 = T0 if T0 is not None else t[2]
    if T0 is None and (x, z) in gcol: y0 = gcol[(x, z)] - 1
    n0 = tops.short(t[3])
    if T0 is None and y0 == T and n0 in ('dirt_path', 'gravel', 'coarse_dirt', 'cobblestone', 'mossy_cobblestone'):
        above = tops.short(mca.block(x, T + 1, z) or 'minecraft:air')
        if above in ('air', 'cave_air'): continue          # already road at the right height
    if y0 < T:
        cmds.append(f"{OW}fill {x} {y0 + 1} {z} {x} {T - 1} {z} minecraft:dirt"); ups += 1
    elif y0 > T:
        cmds.append(f"{OW}fill {x} {T + 1} {z} {x} {y0} {z} minecraft:air")
    cmds.append(f"{OW}setblock {x} {T} {z} {J(x, z)}")
    cmds.append(f"{OW}fill {x} {T + 1} {z} {x} {T + 3} {z} minecraft:air replace #minecraft:replaceable")
    # a trunk on the road goes
    yy = T + 1
    while (mca.block(x, yy, z) or '').split('[')[0].endswith('_log'): yy += 1
    if yy > T + 1: cmds.append(f"{OW}fill {x} {T + 1} {z} {x} {yy - 1} {z} minecraft:air")
# side grading where the road now stands above its neighbours
side = {}
for (x, z), T in road.items():
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            q = (x + dx, z + dz)
            if q in road or q in fill: continue
            side[q] = max(side.get(q, -999), T - max(abs(dx), abs(dz)))
for (x, z), lo in sorted(side.items()):
    if WAY[0] - 1 <= x <= WAY[1] + 1 and WAY[2] - 1 <= z <= WAY[3] + 1: continue
    t = tops.top(x, z); yg = t[2]
    if yg < lo and tops.short(t[3]) not in ('water', 'lava') and not audit.roadmat(t[3]) or (yg < lo and tops.short(t[3]) in ('stone', 'dirt', 'grass_block', 'coarse_dirt')):
        if tops.short(t[3]) in ('water', 'lava'): continue
        if lo - 1 > yg: cmds.append(f"{OW}fill {x} {yg + 1} {z} {x} {lo - 1} {z} minecraft:dirt replace #minecraft:replaceable")
        cmds.append(f"{OW}setblock {x} {lo} {z} minecraft:grass_block")
# D. the 112 path cells blown out by the craters (holes of 1 block): put back only where air
for x, y, z in json.load(open('C:/ttl/scratch/wt-liveqa/world/build/receipts/live_builds/arrival/road_cells_lost.json')):
    if (x, z) in road: continue
    m = "minecraft:dirt_path" if lay.H(x, z, 3) < 0.8 else "minecraft:gravel"
    cmds.append(f"{OW}setblock {x} {y} {z} {m} keep")
open('cmd_arrival.txt', 'w').write("\n".join(cmds) + "\n")
print(len(graves), 'graves;', len(fill), 'pit columns;', len(road), 'road cells (', ups, 'raised);', len(cmds), 'commands')
