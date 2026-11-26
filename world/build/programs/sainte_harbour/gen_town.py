"""Sainte-Malukshure harbour: writes prog_*.json + plan.json. Absolute coordinates, own terrain pickle (fetch_town.py)."""
import sys, json, math, random
sys.path.insert(0, '.')
from lib import *

rng = random.Random(2411)
LOG = 'minecraft:stripped_birch_log'
PL = 'minecraft:birch_planks'
WALL = 'minecraft:calcite'
BASE = 'minecraft:stone_bricks'
TEAL = 'minecraft:prismarine_brick_stairs'
DTEAL = 'minecraft:dark_prismarine_stairs'
STREET = [(0.55, 'minecraft:dirt_path'), (0.25, 'minecraft:gravel'), (0.1, 'minecraft:coarse_dirt'), (0.1, 'minecraft:cobblestone')]
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
DIR = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}


def mixed(r, opts):
    t = r.random()
    for p, b in opts:
        if t < p:
            return b
        t -= p
    return opts[-1][1]


def street(p, pts, half=1.5, opts=STREET, clear=3):
    xs = [q[0] for q in pts]; zs = [q[1] for q in pts]
    cells = set()
    for x in range(math.floor(min(xs) - half), math.ceil(max(xs) + half) + 1):
        for z in range(math.floor(min(zs) - half), math.ceil(max(zs) + half) + 1):
            for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                dx, dz = bx - ax, bz - az
                t = 0 if dx == dz == 0 else max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
                if math.hypot(x - (ax + t * dx), z - (az + t * dz)) <= half:
                    cells.add((x, z)); break
    for (x, z) in sorted(cells):
        g = gnd(x, z)
        if g < 62 or waterline(x, z):
            continue
        p.set(x, g, z, mixed(rng, opts))
        p.clear(x, g + 1, z, x, g + clear, z)
    return cells


def foundation(p, x1, z1, x2, z2, fl):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            g = gnd(x, z)
            if g < fl:
                edge = x in (x1, x2) or z in (z1, z2)
                p.fill(x, g, z, x, fl - 1, z, BASE if edge else 'minecraft:cobblestone')


def lantern(p, x, y, z):
    p.set(x, y, z, 'minecraft:lantern[hanging=true]')


def bed(p, x, y, z, facing):
    dx, dz = DIR[facing]
    p.set(x, y, z, f'minecraft:white_bed[facing={facing},part=foot]')
    p.set(x + dx, y, z + dz, f'minecraft:white_bed[facing={facing},part=head]')


def furnish_house(p, x1, z1, x2, z2, fl, front):
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    if front in ('north', 'south'):
        back = z1 + 1 if front == 'south' else z2 - 1
        into = 'north' if front == 'south' else 'south'      # foot near the door, head to the back wall
        away = OPP[into]
        bed(p, x1 + 1, fl + 1, back - DIR[away][1], away)
        p.set(x2 - 1, fl + 1, back, 'minecraft:barrel[facing=up]')
        p.set(x2 - 2, fl + 1, back, f'minecraft:chest[facing={front}]')
    else:
        back = x1 + 1 if front == 'east' else x2 - 1
        away = 'west' if front == 'east' else 'east'
        bed(p, back - DIR[away][0], fl + 1, z1 + 1, away)
        p.set(back, fl + 1, z2 - 1, 'minecraft:barrel[facing=up]')
        p.set(back, fl + 1, z2 - 2, f'minecraft:chest[facing={front}]')
    p.set(cx, fl + 1, cz, 'minecraft:spruce_fence'); p.set(cx, fl + 2, cz, 'minecraft:spruce_pressure_plate')
    lantern(p, cx, CEIL, cz)


def furnish_store(p, x1, z1, x2, z2, fl, front):
    r = random.Random(x1 * 7 + z1)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            back = (z == z2 - 1 if front == 'north' else z == z1 + 1 if front == 'south' else x == x2 - 1 if front == 'west' else x == x1 + 1)
            if back or r.random() < 0.12:
                p.set(x, fl + 1, z, r.choice(['minecraft:barrel[facing=up]', 'minecraft:hay_block', 'minecraft:chest[facing=north]', 'minecraft:barrel[facing=up]']))
                if r.random() < 0.3:
                    p.set(x, fl + 2, z, r.choice(['minecraft:barrel[facing=up]', 'minecraft:hay_block']))
    xc, zc = (x1 + x2) // 2, (z1 + z2) // 2
    if front in ('north', 'south'):
        p.clear(xc - 1, fl + 1, z1 + 1, xc + 2, fl + 3, z2 - 1)
    else:
        p.clear(x1 + 1, fl + 1, zc - 1, x2 - 1, fl + 3, zc + 2)
    lantern(p, xc, CEIL, zc)


def furnish_office(p, x1, z1, x2, z2, fl, front):
    cx = (x1 + x2) // 2
    p.fill(x1 + 1, fl + 1, z1 + 1, x2 - 1, fl + 2, z1 + 1, 'minecraft:bookshelf')
    p.set(cx, fl + 1, z1 + 3, 'minecraft:lectern[facing=south]'); p.set(cx - 2, fl + 1, z1 + 3, 'minecraft:barrel[facing=up]')
    p.set(cx + 2, fl + 1, z1 + 3, 'minecraft:chest[facing=north]'); p.set(x2 - 1, fl + 1, z2 - 1, 'minecraft:crafting_table')
    lantern(p, cx, CEIL, (z1 + z2) // 2); lantern(p, x1 + 2, CEIL, z2 - 2)


def building(p, x1, z1, x2, z2, front, H=4, roof=TEAL, interior=None, door_off=0, wide=False, axis=None):
    fl = max(gnd(x, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1))
    foundation(p, x1, z1, x2, z2, fl)
    p.fill(x1, fl, z1, x2, fl, z2, PL)
    p.clear(x1 - 1, fl + 1, z1 - 1, x2 + 1, fl + H + 8, z2 + 1)
    p.walls(x1, fl + 1, z1, x2, fl + H, z2, WALL)
    p.walls(x1, fl + 1, z1, x2, fl + 1, z2, BASE)
    for (cx, cz) in ((x1, z1), (x1, z2), (x2, z1), (x2, z2)):
        p.fill(cx, fl + 1, cz, cx, fl + H, cz, LOG)
    p.fill(x1, fl + H, z1, x2, fl + H, z2, PL)
    global CEIL
    CEIL = fl + H - 1
    for (a, b, c, d) in ((x1, z1, x2, z1), (x1, z2, x2, z2), (x1, z1, x1, z2), (x2, z1, x2, z2)):
        p.op({"op": "window_grid", "from": [a, fl + 1, b], "to": [c, fl + H - 1, d], "block": "minecraft:glass_pane", "spacing": 2, "width": 1, "height": 2, "bottom": 1, "margin": 2})
    if front in ('north', 'south'):
        zc = z1 if front == 'north' else z2
        xc = (x1 + x2) // 2 + door_off
        doors = [(xc, zc)] + ([(xc + 1, zc)] if wide else [])
    else:
        xc = x1 if front == 'west' else x2
        zc = (z1 + z2) // 2 + door_off
        doors = [(xc, zc)] + ([(xc, zc + 1)] if wide else [])
    ox_, oz_ = DIR[front]
    for i, (x, z) in enumerate(doors):
        p.clear(x, fl + 1, z, x, fl + 3, z)
        p.op({"op": "door", "at": [x, fl + 1, z], "facing": front, "block": "minecraft:birch_door", "hinge": "left" if i == 0 else "right"})
        ox, oz = x + ox_, z + oz_
        DOORS.append((x, z, front, fl))
        g = gnd(ox, oz)
        if g < fl:
            p.set(ox, fl, oz, f'minecraft:stone_brick_stairs[facing={OPP[front]},half=bottom]')
            if g < fl - 1:
                p.fill(ox, g, oz, ox, fl - 1, oz, BASE)
        # lantern hanging over the doorstep
    ax = axis or ('x' if (x2 - x1) >= (z2 - z1) else 'z')
    p.op({"op": "roof", "from": [x1 - 1, fl + H + 1, z1 - 1], "to": [x2 + 1, fl + H + 1, z2 + 1], "style": "gable", "axis": ax, "stairs": roof, "fill": WALL})
    if interior:
        interior(p, x1, z1, x2, z2, fl, front)
    return fl


def street_lamp(p, x, z):
    g = gnd(x, z)
    p.fill(x, g + 1, z, x, g + 3, z, 'minecraft:spruce_fence')
    p.set(x, g + 4, z, 'minecraft:lantern[hanging=false]')


progs = {}
CEIL = 0
DOORS = []

# ---------------- streets ----------------
S = P('sainte_streets')
street(S, [(-2406, 1637), (-2406, 1672)])                       # Quay Street
street(S, [(-2426, 1651), (-2392, 1651)])                       # Pier Road
street(S, [(-2406, 1667), (-2419, 1667)])                       # Mole Walk
for dx in (-2401, -2399):
    pass
# door yards of the two houses north-facing on Pier Road
street(S, [(-2399, 1653), (-2399, 1654)], half=0.8)
street(S, [(-2391, 1653), (-2391, 1654)], half=0.8)
# door yard of the east house on Quay Street
street(S, [(-2403, 1667), (-2405, 1667)], half=0.8)
street(S, [(-2421, 1649), (-2421, 1650)], half=0.8)
street(S, [(-2412, 1649), (-2412, 1650)], half=0.8)
street(S, [(-2397.5, 1649), (-2397.5, 1650)], half=1.2)
street(S, [(-2420.5, 1653), (-2420.5, 1654)], half=1.2)
for x in (-2423, -2415, -2403, -2395):
    street_lamp(S, x, 1649)
street_lamp(S, -2408, 1639); street_lamp(S, -2404, 1670)
progs['streets'] = S

# ---------------- wharf + pier ----------------
W = P('sainte_wharf')
WX1, WX2, WZ1, WZ2 = -2440, -2427, 1646, 1656
for x in range(WX1, WX2 + 1):
    for z in range(WZ1, WZ2 + 1):
        g = gnd(x, z)
        edge = x == WX1 or z in (WZ1, WZ2)
        if g < 63:
            W.fill(x, g, z, x, 62, z, 'minecraft:stone_bricks' if edge else 'minecraft:cobblestone')
        W.set(x, 63, z, mixed(rng, [(0.6, 'minecraft:stone_bricks'), (0.2, 'minecraft:cracked_stone_bricks'), (0.2, 'minecraft:mossy_stone_bricks')]))
        W.clear(x, 64, z, x, 67, z)
# curb and bollards on the water sides
for x in range(WX1, WX2 + 1):
    for z in (WZ1, WZ2):
        if (x - WX1) % 4 == 0:
            W.set(x, 64, z, 'minecraft:stone_brick_wall')
for z in range(WZ1, WZ2 + 1):
    if (z - WZ1) % 4 == 0:
        W.set(WX1, 64, z, 'minecraft:stone_brick_wall')
for (x, z) in ((WX1, WZ1), (WX1, WZ2)):
    W.set(x, 65, z, 'minecraft:lantern[hanging=false]')
# stone steps down to the water on the wharf's south side
for x in (WX1 + 3, WX1 + 4):
    W.set(x, 62, WZ2 + 1, 'minecraft:stone_brick_stairs[facing=north,half=bottom]')
    W.fill(x, gnd(x, WZ2 + 1), WZ2 + 1, x, 61, WZ2 + 1, 'minecraft:cobblestone')
progs['wharf'] = W

PI = P('sainte_pier')
PX1, PX2 = -2468, -2441
for x in range(PX1, PX2 + 1):
    for z in range(1649, 1654):
        PI.set(x, 63, z, 'minecraft:spruce_planks' if (x + z) % 5 else 'minecraft:stripped_spruce_log[axis=x]')
        PI.clear(x, 64, z, x, 67, z)
    for z in (1649, 1653):
        gap = (z == 1649 and x in (-2459, -2458)) or (z == 1653 and x in (-2452, -2451))
        if (x - PX1) % 4 == 0:
            g = gnd(x, z)
            PI.fill(x, g, z, x, 63, z, 'minecraft:spruce_log[axis=y]')
            PI.set(x, 64, z, 'minecraft:spruce_fence')
            if (x - PX1) % 8 == 0:
                PI.set(x, 65, z, 'minecraft:lantern[hanging=false]')
        elif not gap:
            PI.set(x, 64, z, 'minecraft:spruce_fence')
for z in range(1649, 1654):
    PI.set(PX1, 64, z, 'minecraft:spruce_fence')
# extra piles under the middle
for x in range(PX1 + 2, PX2, 4):
    g = gnd(x, 1651)
    PI.fill(x, g, 1651, x, 62, 1651, 'minecraft:spruce_log[axis=y]')
progs['pier'] = PI


def boat(p, xw, zc, hull, trim, sail, L=7):
    for dx in range(L):
        for dz in (-1, 0, 1):
            x, z = xw + dx, zc + dz
            if dx == 0 and dz != 0:
                continue
            if dx == 1 and False:
                continue
            p.fill(x, 61, z, x, 62, z, hull)
    # gunwale
    for dx in range(L):
        for dz in (-1, 0, 1):
            x, z = xw + dx, zc + dz
            if dx == 0 and dz != 0:
                continue
            ring = abs(dz) == 1 or dx in (0, L - 1)
            if dx == 0:
                p.set(x, 63, z, f'minecraft:spruce_stairs[facing=east,half=bottom]')
            elif ring:
                p.set(x, 63, z, trim + '[type=bottom]')
    p.clear(xw + 1, 63, zc, xw + L - 2, 63, zc)
    mx = xw + 3
    p.fill(mx, 63, zc, mx, 68, zc, 'minecraft:spruce_fence')
    for dx in (-1, 0, 1):
        for y in (65, 66, 67):
            p.set(mx + dx, y, zc + 1 if zc > 1650 else zc - 1, sail)
    p.set(xw + L - 2, 63, zc, 'minecraft:barrel[facing=up]')
    p.set(xw + L - 3, 63, zc, 'minecraft:chest[facing=east]')


B_ = P('sainte_boats')
boat(B_, -2462, 1647, 'minecraft:spruce_planks', 'minecraft:spruce_slab', 'minecraft:white_wool')
boat(B_, -2455, 1655, 'minecraft:dark_oak_planks', 'minecraft:birch_slab', 'minecraft:light_blue_wool')
progs['boats'] = B_

# ---------------- buildings ----------------
BU = P('sainte_buildings')
building(BU, -2425, 1641, -2417, 1648, 'south', H=4, roof=TEAL, interior=furnish_office)                      # harbour office
building(BU, -2414, 1642, -2409, 1648, 'south', H=4, roof=DTEAL, interior=furnish_house)                       # net shed / fisher's house
building(BU, -2402, 1641, -2391, 1648, 'south', H=5, roof=TEAL, interior=furnish_store, wide=True, door_off=-1)  # warehouse 1
building(BU, -2426, 1655, -2414, 1663, 'north', H=5, roof=DTEAL, interior=furnish_store, wide=True, door_off=-1)  # warehouse 2
building(BU, -2402, 1655, -2396, 1661, 'north', H=4, roof=TEAL, interior=furnish_house, axis='x')              # houses
building(BU, -2394, 1655, -2388, 1661, 'north', H=4, roof=DTEAL, interior=furnish_house, axis='x')
building(BU, -2402, 1664, -2396, 1670, 'west', H=4, roof=TEAL, interior=furnish_house, axis='z')
progs['buildings'] = BU

# ---------------- entrance stair runs (one step per block down to the street) ----------------
ST = P('sainte_steps')
for (x, z, front, fl) in DOORS:
    dx, dz = DIR[front]
    for k in range(1, 6):
        cx, cz = x + dx * k, z + dz * k
        y = fl - (k - 1)
        g = gnd(cx, cz)
        if g >= y:
            break
        ST.fill(cx, g, cz, cx, y - 1, cz, BASE) if y - 1 >= g else None
        ST.set(cx, y, cz, f'minecraft:stone_brick_stairs[facing={OPP[front]},half=bottom]')
        ST.clear(cx, y + 1, cz, cx, y + 3, cz)
        if y == g + 1:
            break
progs['steps'] = ST

# ---------------- mole + lighthouse ----------------
M = P('sainte_lighthouse')
for x in range(-2441, -2417):
    for z in (1666, 1667, 1668):
        g = gnd(x, z)
        if g < 63:
            M.fill(x, g, z, x, 62, z, 'minecraft:stone_bricks' if z != 1667 else 'minecraft:cobblestone')
        M.set(x, 63, z, mixed(rng, [(0.6, 'minecraft:stone_bricks'), (0.2, 'minecraft:cracked_stone_bricks'), (0.2, 'minecraft:mossy_stone_bricks')]))
        M.clear(x, 64, z, x, 67, z)
    if x % 4 == 0:
        M.set(x, 64, 1666, 'minecraft:stone_brick_wall'); M.set(x, 64, 1668, 'minecraft:stone_brick_wall')
CX, CZ = -2443, 1667
for x in range(CX - 4, CX + 4):
    for z in range(CZ - 4, CZ + 5):
        g = gnd(x, z)
        if g < 63:
            M.fill(x, g, z, x, 62, z, 'minecraft:stone_bricks' if (x in (CX - 4, CX + 3) or z in (CZ - 4, CZ + 4)) else 'minecraft:cobblestone')
        M.set(x, 63, z, 'minecraft:stone_bricks')
        M.clear(x, 64, z, x, 90, z)
# plinth ring (y64) then tower 5x5 y64..75
for x in range(CX - 3, CX + 4):
    for z in range(CZ - 3, CZ + 4):
        if x == CX + 3 and abs(z - CZ) <= 1:
            continue
        M.set(x, 64, z, 'minecraft:stone_brick_slab[type=bottom]')
T1, T2 = CX - 2, CX + 2
Z1, Z2 = CZ - 2, CZ + 2
for y in range(64, 76):
    band = 'minecraft:prismarine_bricks' if y in (68, 69, 74) else ('minecraft:stone_bricks' if y == 64 else WALL)
    M.walls(T1, y, Z1, T2, y, Z2, band)
    M.fill(T1 + 1, y, Z1 + 1, T2 - 1, y, Z2 - 1, 'minecraft:air')
# door on the east face, ladder in the NW interior corner
M.clear(T2, 64, CZ, T2, 65, CZ)
M.op({"op": "door", "at": [T2, 64, CZ], "facing": "east", "block": "minecraft:birch_door", "hinge": "left"})
for y in range(64, 77):
    M.set(T1 + 1, y, Z1 + 1, 'minecraft:ladder[facing=east]')
for y in (70, 73):
    M.set(T1 + 1, y, CZ, 'minecraft:glass_pane'); M.set(T2 - 1, y, CZ, 'minecraft:glass_pane')
M.set(CX, 64, CZ, 'minecraft:lantern[hanging=false]')
# gallery y=76 (7x7) with a hole for the ladder
for x in range(CX - 3, CX + 4):
    for z in range(CZ - 3, CZ + 4):
        M.set(x, 76, z, 'minecraft:birch_planks' if (x, z) != (T1 + 1, Z1 + 1) else 'minecraft:air')
        if max(abs(x - CX), abs(z - CZ)) == 3:
            M.set(x, 77, z, 'minecraft:spruce_fence')
for (x, z) in ((CX - 3, CZ - 3), (CX + 3, CZ - 3), (CX - 3, CZ + 3), (CX + 3, CZ + 3)):
    M.set(x, 78, z, 'minecraft:lantern[hanging=false]')
# lantern: sea lantern core, glass on the four sides, ring of pale stone above
for y in (77, 78):
    M.set(CX, y, CZ, 'minecraft:sea_lantern')
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        M.set(CX + dx, y, CZ + dz, 'minecraft:glass_pane')
for (x, z) in ((T1, Z1), (T2, Z1), (T1, Z2), (T2, Z2)):
    M.fill(x, 77, z, x, 78, z, LOG)
M.walls(T1, 79, Z1, T2, 79, Z2, 'minecraft:prismarine_bricks')
M.fill(T1 + 1, 79, Z1 + 1, T2 - 1, 79, Z2 - 1, 'minecraft:prismarine_bricks')
M.op({"op": "roof", "from": [T1 - 1, 80, Z1 - 1], "to": [T2 + 1, 80, Z2 + 1], "style": "hip", "stairs": TEAL, "fill": 'minecraft:prismarine_bricks'})
M.set(CX, 83, CZ, 'minecraft:lightning_rod[facing=up]')
progs['lighthouse'] = M

plan = []
for name, pr in progs.items():
    prog, origin = pr.done()
    (__import__('pathlib').Path(f'prog_{name}.json')).write_text(json.dumps(prog))
    plan.append({'name': name, 'file': f'prog_{name}.json', 'origin': origin, 'size': prog['size'], 'ops': len(prog['ops'])})
    print(plan[-1])
json.dump(plan, open('plan_town.json', 'w'), indent=1)
