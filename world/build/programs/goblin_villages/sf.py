"""The goblins of the stone ford: round fieldstone huts under sod, a barrow with standing stones as the chief's hall, barley plots, a fish weir."""
from vlib import *
w = V('goblin_stoneford/before')
BOX = (-447, 54, -556, -378, 80, -494)
FIRE = (-408, -519); CHIEF = (-404, -519); START = (-439, -519)
ST = [(4, 'cobblestone'), (3, 'mossy_cobblestone'), (2, 'andesite'), (2, 'stone'), (1, 'tuff')]
BIG = [(4, 'stone'), (3, 'andesite'), (2, 'mossy_cobblestone'), (1, 'tuff')]
SOD = [(6, 'grass_block[snowy=false]'), (3, 'moss_block'), (.35, 'rooted_dirt')]
WALLPTS = [(-427, -536), (-426, -548), (-406, -549)], [(-402, -549), (-389, -545), (-384, -533), (-381, -518), (-384, -501), (-396, -498), (-412, -499), (-421, -502), (-426, -509)]
WL = [poly(p) for p in WALLPTS]; wset = {c for p in WL for c in p}
inside = inpoly([(-427, -536), (-426, -548), (-389, -547), (-384, -533), (-381, -518), (-384, -501), (-396, -498), (-412, -499), (-421, -502), (-426, -509), (-428, -518), (-428, -522)])
HUTS = [(-411, -508, 64, 'north'), (-401, -506, 64, 'north'), (-415, -530, 62, 'south'), (-405, -531, 63, 'south'), (-394, -533, 63, 'south'), (-391, -504, 63, 'west')]
PLOTS = [(-423, -545, -416, -540), (-413, -546, -406, -541)]
rects = [(a - 5, b - 5, a + 5, b + 5) for a, b, _, _ in HUTS] + [(a - 1, b - 1, c + 1, d + 1) for a, b, c, d in PLOTS] + [(-403, -528, -381, -511), (-415, -526, -402, -512), (-440, -524, -415, -515), (-400, -544, -393, -538), (-406, -558, -402, -546)]


def near(x, z): return any(a <= x <= c and b <= z <= d for a, b, c, d in rects) or any((x + i, z + j) in wset for i in (-1, 0, 1) for j in (-1, 0, 1))


print('felled', w.fell(near)); w.finish_fell(); print('orphan leaves', w.orph)
for x in range(-428, -380):
    for z in range(-549, -498):
        if not inside(x, z): continue
        d = math.hypot(x - FIRE[0], z - FIRE[1]); t = noise(x, z, 5, 1)
        if d < 5.5 + 2 * t: w.dress(x, z, [(5, 'dirt_path'), (3, 'coarse_dirt'), (2, 'gravel')], 1)
        elif t > .62: w.dress(x, z, [(3, 'coarse_dirt'), (3, 'grass_block'), (1, 'gravel')], 2)
for x in range(FIRE[0] - 5, FIRE[0] + 8):   # level fire place; the knoll it stands on is y 64
    for z in range(FIRE[1] - 5, FIRE[1] + 6):
        if math.hypot(x - FIRE[0], z - FIRE[1]) < 5.4 or (x > FIRE[0] and abs(z - FIRE[1]) < 4): w.ground(x, z) != 64 and w.col(x, z, 64, 'coarse_dirt')
# ---------------------------------------------------------------- the ford: a raised gravel bed with stepping stones
for x in range(-438, -426):
    for z in range(-523, -515):
        if w.wl(x, z) is None: continue
        t = 66 if -521 <= z <= -518 else 65; g = w.g0(x, z)
        if g < t:
            for y in range(g, t): w.set(x, y, z, 'gravel' if y > g else w.get(x, y, z))
            w.set(x, t, z, pick([(5, 'gravel'), (2, 'cobblestone'), (1, 'mossy_cobblestone'), (1, 'stone')], x, t, z))
        elif g == 66 and nm(w.get(x, g, z)) in ('grass_block', 'dirt', 'sand', 'clay'): w.set(x, g, z, 'gravel')
        for y in range(t + 1, 68): w.set(x, y, z, 'water[level=0]')
for i, x in enumerate(range(-437, -427)):
    for z in (-520, -519):
        if w.wl(x, z) is None: continue
        big = (i + (z == -519)) % 3 != 1
        w.set(x, 67, z, pick(BIG, x, 67, z) if big else 'mossy_cobblestone_slab[type=bottom,waterlogged=true]')
for x, z, h in ((-439, -523, 3), (-439, -516, 2), (-427, -523, 2), (-427, -516, 3)):   # marker stones on both banks
    g = w.ground(x, z)
    for y in range(g, g + h + 1): w.set(x, y, z, pick(BIG, x, y, z))
    w.set(x, g + h + 1, z, TORCH); w.set(x + (1 if x < -433 else -1), g + 1, z, 'mossy_cobblestone_slab[type=bottom,waterlogged=false]') if w.wl(x + (1 if x < -433 else -1), z) is None and w.ground(x + (1 if x < -433 else -1), z) == g else None
# fish weir just below: a stone V with a wicker trap in the gap
for x, z in ((-435, -512), (-434, -512), (-433, -511), (-429, -512), (-428, -512), (-430, -511)):
    if w.wl(x, z) is None: continue
    for y in range(w.g0(x, z) + 1, 69): w.set(x, y, z, pick([(3, 'cobblestone'), (2, 'mossy_cobblestone'), (1, 'andesite')], x, y, z) if y < 68 else 'mossy_cobblestone_slab[type=bottom,waterlogged=false]')
for x, z in ((-432, -510), (-431, -510)):
    for y in range(w.g0(x, z) + 1, 69): w.set(x, y, z, fence('spruce').replace('waterlogged=false', 'waterlogged=' + str(y <= 67).lower()))
w.barrel(-432, 67, -511, 'south', ('cod', 4), ('salmon', 2))
for y in range(w.g0(-432, -511) + 1, 67): w.set(-432, y, -511, 'cobblestone')


# ---------------------------------------------------------------- round huts
def round_hut(cx, cz, g, door, fire, goods):
    def R(a, b):   # door side of the plan is +b
        return {'south': (cx + a, cz + b), 'north': (cx - a, cz - b), 'east': (cx + b, cz - a), 'west': (cx - b, cz + a)}[door]
    for a in range(-5, 6):
        for b in range(-5, 6):
            x, z = R(a, b); d = math.hypot(a, b)
            if d > 4.6: continue
            if d > 3.65:
                gg = w.ground(x, z)
                if abs(gg - g) > 1: w.col(x, z, g + (1 if gg > g else -1))
                else: w.clear(x, z, gg)
                continue
            for y in range(g, g + 8): w.set(x, y, z, A)
            for y in range(w.ground(x, z, g - 1) + 1, g): w.set(x, y, z, 'dirt')
            if d > 2.6:
                for y in range(g - 1, g + 3): w.set(x, y, z, pick(ST, x, y, z))
            else: w.set(x, g - 1, z, pick([(3, 'packed_mud'), (2, 'coarse_dirt'), (1, 'gravel')], x, g - 1, z))
    for y, r0, r1 in ((g + 3, 1.9, 3.9), (g + 4, .6, 2.9), (g + 5, 0 if not fire else .6, 1.6)):
        for a in range(-4, 5):
            for b in range(-4, 5):
                d = math.hypot(a, b); x, z = R(a, b)
                if r0 <= d <= r1 or (r0 == 0 and d == 0): w.set(x, y, z, pick(SOD, x, y, z))
                elif d < r0: w.set(x, y, z, A)
    for a in range(-4, 5):   # grass and flowers on the sod
        for b in range(-4, 5):
            x, z = R(a, b)
            if math.hypot(a, b) > 3.9: continue
            t = w.ground(x, z)
            if t > g + 2 and nm(w.get(x, t, z)) in ('grass_block', 'moss_block') and w.get(x, t + 1, z) == A and h01(x, 4, z) < .3: w.set(x, t + 1, z, pick([(6, 'short_grass'), (2, 'fern'), (1, 'dandelion'), (1, 'oxeye_daisy')], x, 8, z))
    x, z = R(0, 3)
    for y in (g + 1, g + 2): w.set(x, y, z, A)
    w.set(x, g, z, 'cobblestone'); w.set(x, g + 3, z, log('stripped_spruce_log', 'x' if door in ('north', 'south') else 'z'))
    for s in (-1, 1):
        p = R(s, 3)
        for y in (g + 1, g + 2): w.set(p[0], y, p[1], log('spruce_log'))
    p = R(-1, 4); w.banner(p[0], g + 2, p[1], door, 'gray' if h01(cx, 1, cz) < .5 else 'brown')
    up = OPP[door]; side = {'south': 'west', 'north': 'east', 'east': 'south', 'west': 'north'}[door]
    for a in (-2, 2): p = R(a, 0); w.bed(p[0], g, p[1], up)
    p = R(1, -2); w.bed(p[0], g, p[1], side)
    p = R(-1, -2); w.barrel(p[0], g, p[1], 'up', *goods)
    if nm(w.get(*(R(0, -2)[0], g, R(0, -2)[1]))).endswith('_bed') is False: raise SystemExit('bed layout')
    p = R(0, 0)
    if fire:
        w.campfire(p[0], g, p[1])
    else: w.set(p[0], g + 4, p[1], log('spruce_log')); w.set(p[0], g + 3, p[1], lantern())
    if not fire: w.set(p[0], w.ground(*p) + 1, p[1], TORCH)
    w.huts.append((cx - 3, cz - 3, cx + 3, cz + 3, g - 1))


GOODS = [[('wheat', 6), ('flint', 2)], [('bread', 3)], [('wheat_seeds', 8)], [('mutton', 2), ('bone', 3)], [('string', 4), ('stick', 8)], [('cod', 3)]]
for i, (a, b, g, d) in enumerate(HUTS): round_hut(a, b, g, d, i in (1, 3), GOODS[i])
# ---------------------------------------------------------------- the chief's barrow
G = 63; Zc = -519
for x in range(-402, -380):
    for z in range(-528, -510):
        e = ((x + 391) / 10.2) ** 2 + ((z - Zc) / 7.6) ** 2
        if x < -400 or e > 1.18: continue
        for y in range(min(w.ground(x, z), G) + 1, G + 1): w.set(x, y, z, 'dirt')
        if e <= 1:
            top = G + round(7.4 * (1 - e) ** .5)
            top = min(top, G + 7)
            for y in range(G + 1, G + 10): w.set(x, y, z, A)
            for y in range(G, top): w.set(x, y, z, 'dirt')
            w.set(x, top, z, pick(SOD, x, top, z) if top > G else 'grass_block[snowy=false]')
            if h01(x, 5, z) < .25 and top > G and nm(w.get(x, top, z)) != 'rooted_dirt': w.set(x, top + 1, z, pick([(6, 'short_grass'), (2, 'fern'), (1, 'oxeye_daisy')], x, 9, z))
# the chamber: orthostats, capstones
for x in range(-401, -388):
    for z in range(-522, -515):
        edge = z in (-522, -516) or x == -389
        for y in range(G + 1, G + 6):
            w.set(x, y, z, pick(BIG, x // 2, y // 3, z) if edge else A)
        w.set(x, G, z, pick([(3, 'packed_mud'), (2, 'cobblestone'), (1, 'gravel')], x, G, z))
        if x > -401:
            w.set(x, G + 5, z, pick(BIG, x // 3, 9, 0))
        if x == -401 and edge: [w.set(x, y, z, A) for y in range(G + 1, G + 6)]
for x in (-400, -401):   # facade
    for z, h in ((-525, 3), (-524, 4), (-523, 5), (-522, 5), (-516, 5), (-515, 5), (-514, 4), (-513, 3)):
        if x == -401 and z in (-524, -514, -522, -516): continue
        for y in range(w.ground(x, z, G) + 1, G + h + (1 if x == -400 else 0)): w.set(x, y, z, pick(BIG, x, y // 3, z))
    for z in range(-523, -514): w.set(x, G + 5, z, pick(BIG, 3, 2, z // 3));
for z in range(-523, -514): w.set(-401, G + 5, z, pick(BIG, 5, 2, z // 3)); w.set(-400, G + 6, z, pick([(2, 'mossy_cobblestone'), (2, 'stone'), (1, 'andesite')], 5, 3, z) if -521 <= z <= -517 else w.get(-400, G + 6, z))
for z in (-522, -516):
    for y in range(G + 1, G + 5): w.set(-401, y, z, A)
for z in range(-521, -516):   # entry step from the fire knoll (64) down to the chamber floor (63)
    w.set(-402, w.ground(-402, z), z, 'cobblestone') if z in (-520, -519, -518) else None
for z, x in ((-521, -400), (-517, -400)):
    for y in range(G + 1, G + 5): w.set(x, y, z, pick(BIG, x, y // 3, z + 1))
w.banner(-401, G + 4, -521, 'west', 'gray', [('white', 'triangles_bottom'), ('brown', 'rhombus')]) if nm(w.get(-400, G + 4, -521)) != 'air' else None
w.banner(-401, G + 4, -517, 'west', 'gray', [('white', 'triangles_bottom'), ('brown', 'rhombus')])
w.bed(-391, G + 1, -521, 'east'); w.bed(-391, G + 1, -517, 'east')
w.set(-390, G + 1, -519, stairs('cobblestone', 'east')); w.set(-390, G + 1, -520, 'mossy_cobblestone'); w.set(-390, G + 1, -518, 'mossy_cobblestone'); w.banner(-390, G + 3, -519, 'west', 'gray', [('white', 'triangles_bottom'), ('brown', 'rhombus')])
for x in range(-397, -391): w.set(x, G + 1, -519, 'gray_carpet' if x % 2 else 'brown_carpet')
w.chest(-394, G + 1, -521, 'south', ('bread', 3), ('flint', 4), ('leather', 2)); w.barrel(-395, G + 1, -521, 'up', ('wheat', 8)); w.barrel(-394, G + 1, -517, 'north', ('bone', 4)); w.set(-396, G + 1, -517, 'grindstone[face=floor,facing=north]')
for x in (-397, -392): w.set(x, G + 4, -519, lantern())
# ---------------------------------------------------------------- fire in a small ring of stones
fx, fz = FIRE; w.set(fx, 64, fz, 'coarse_dirt'); w.campfire(fx, 65, fz)
for a in (-1, 0, 1):
    for c in (-1, 0, 1):
        if a or c: w.set(fx + a, 64, fz + c, pick(ST, a, 1, c))
for a, c, h in ((-4, -3, 2), (-1, -5, 3), (3, -5, 2), (-4, 3, 3), (-1, 5, 2), (3, 5, 3)):
    x, z = fx + a, fz + c; g = w.ground(x, z)
    for y in range(g, g + h + 1): w.set(x, y, z, pick(BIG, x, y // 2, z))
    if h == 2: w.set(x, g + 3, z, TORCH)
for x, z, b in ((-411, -521, log('spruce_log', 'z')), (-411, -520, log('spruce_log', 'z')), (-409, -522, log('spruce_log', 'x')), (-408, -522, log('spruce_log', 'x')), (-409, -516, log('spruce_log', 'x')), (-408, -516, log('spruce_log', 'x')), (-406, -515, 'grindstone[face=floor,facing=north]'), (-411, -517, 'cauldron')): w.seat(x, z, b)
# ---------------------------------------------------------------- barley plots in stone edging
for (x1, z1, x2, z2), cut in zip(PLOTS, (0, 1)):
    w.pad(x1 - 1, z1 - 1, x2 + 1, z2 + 1, 62, apron=1); zm = (z1 + z2) // 2
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            e = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1)
            if e:
                w.set(x, 62, z, pick(ST, x, 62, z))
                if not (z == z2 + 1 and x in ((x1 + x2) // 2, (x1 + x2) // 2 + 1)): w.set(x, 63, z, wall('cobblestone' if h01(x, 2, z) < .6 else 'mossy_cobblestone')) if h01(x, 3, z) < .8 else None
            elif z == zm and x1 < x < x2 and x % 3 != 0: w.set(x, 62, z, 'water[level=0]')
            else: w.set(x, 62, z, 'farmland[moisture=7]'); w.set(x, 63, z, f'wheat[age={7 if cut == 0 and h01(x, 1, z) < .6 else int(h01(x, 1, z) * 7)}]')
sx, sz = -410, -543; w.set(sx, 63, sz, fence('spruce')); w.set(sx, 64, sz, fence('spruce')); w.set(sx, 65, sz, 'hay_block[axis=y]'); w.set(sx, 66, sz, 'carved_pumpkin[facing=south]'); w.set(sx - 1, 65, sz, fence('spruce')); w.set(sx + 1, 65, sz, fence('spruce'))
w.set(sx, 62, sz, 'coarse_dirt'); w.set(-415, w.ground(-415, -539) + 1, -539, 'composter[level=5]')
# ---------------------------------------------------------------- stone store with the harvest
w.pad(-399, -543, -394, -539, 63, apron=1)
for x in range(-399, -393):
    for z in range(-543, -538):
        e = x in (-399, -394) or z in (-543, -539)
        for y in (64, 65, 66): w.set(x, y, z, pick(ST, x, y, z) if e else A)
        w.set(x, 63, z, 'cobblestone'); w.set(x, 67, z, pick(SOD, x, 67, z)); w.set(x, 68, z, pick(SOD, x, 68, z) if -398 <= x <= -395 and -542 <= z <= -540 else A)
        if not soft(w.get(x, 68, z)) and h01(x, 2, z) < .4: w.set(x, 69, z, 'short_grass')
for y in (64, 65): w.set(-397, y, -539, A)
w.set(-397, 66, -539, log('stripped_spruce_log', 'x')); w.set(-398, 65, -541, A)
for x, z, it in ((-398, -542, ('wheat', 9)), (-397, -542, ('wheat', 7)), (-396, -542, ('bread', 4)), (-395, -541, ('beetroot', 5))): w.barrel(x, 64, z, 'up', it)
w.set(-398, 65, -542, 'hay_block[axis=x]'); w.set(-397, 65, -542, 'hay_block[axis=z]'); w.set(-395, 65, -541, lantern(False)); w.set(-395, 64, -540, 'hay_block[axis=x]')
# ---------------------------------------------------------------- dry-stone wall
for x, z in sorted(wset):
    g = w.ground(x, z)
    if w.wl(x, z) is not None: continue
    if nm(w.get(x, g, z)) in ('grass_block', 'dirt_path', 'farmland'): w.set(x, g, z, 'dirt')
    t = h01(x, 3, z); m = 'cobblestone' if h01(x, 2, z) < .55 else 'mossy_cobblestone'
    for y in (1, 2, 3): soft(w.get(x, g + y, z)) and w.get(x, g + y, z) != A and w.set(x, g + y, z, A)
    if t < .55: w.set(x, g + 1, z, wall(m)); t < .15 and w.set(x, g + 2, z, wall(m))
    elif t < .9: w.set(x, g + 1, z, pick(BIG, x, 1, z)); w.set(x, g + 2, z, slab(m) if t < .75 else A)
    else: w.set(x, g + 1, z, pick(BIG, x, 1, z)); w.set(x, g + 2, z, pick(BIG, x, 2, z))
w.sign(-439, w.ground(-439, -514) + 1, -514, 0, ['The goblins of', 'the stone ford', 'Mind the gaps'])
for x, z in ((-424, -546), (-412, -546), (-424, -541)): w.set(x, w.ground(x, z) + 1, z, TORCH)
for x in (-396, -389): w.set(x, w.ground(x, -519) + 1, -519, TORCH)
# ---------------------------------------------------------------- inner paths
IP = [(4, 'dirt_path'), (2, 'coarse_dirt'), (2, 'gravel')]
for pts, wd in (([(-427, -520), (-412, -520)], 1), ([(-404, -519), (-403, -519)], 0), ([(-411, -513), (-409, -515)], 0), ([(-401, -510), (-404, -514)], 0), ([(-415, -526), (-412, -523)], 0), ([(-405, -527), (-406, -525)], 0), ([(-396, -530), (-396, -529), (-404, -526)], 0), ([(-395, -504), (-397, -504), (-397, -510), (-403, -514)], 0), ([(-410, -526), (-410, -538), (-404, -540), (-404, -557)], 0), ([(-404, -538), (-397, -538)], 0), ([(-420, -538), (-410, -537)], 0)): lay(w, poly(pts), wd, IP)
for x, z in ((-420, -523), (-420, -514), (-404, -547), (-390, -541), (-387, -529), (-396, -512), (-384, -509), (-398, -500), (-413, -502), (-422, -507), (-424, -537), (-411, -536), (-402, -536), (-387, -525), (-420, -530), (-386, -513), (-406, -504)): w.post_torch(x, z, 'cobblestone', 1)
# ---------------------------------------------------------------- the trail: along the west bank up from the bridge road, over the stones
def stone_bias(x, z): return 0 if x > -446 else 2
ROAD = (-438, -421)
TRAILCELLS = trail(w, (-440, -519), ROAD, 12, avoid=lambda x, z: x > -429 and z < -425 or (x, z) in ((-439, -523), (-439, -516)), m='spruce', bias=stone_bias)
w.sign(-435, w.ground(-435, -422) + 1, -422, 0, ['The goblins of', 'the stone ford', 'Follow the', 'torches north'], 'spruce')
