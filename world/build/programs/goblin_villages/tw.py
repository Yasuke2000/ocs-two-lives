"""The goblins of the thornwood: hunters under the dark oaks. Bark tents dug half into the ground, a hollow stump for the chief, a hedge of thorns."""
from vlib import *
w = V('goblin_thornwood/before')
BOX = (119, 66, -458, 176, 90, -404)
FIRE = (148, -429); CHIEF = (153, -431); START = (124, -431); G = 74
BARK = [(5, 'dark_oak'), (3, 'spruce')]; HIDE = [(4, 'brown_wool'), (2, 'brown_terracotta'), (1, 'light_gray_wool'), (1, 'orange_terracotta')]
RING = [(127, -435), (129, -443), (134, -449), (142, -452), (151, -452), (159, -450), (166, -445), (170, -437), (171, -428), (168, -419), (162, -412), (153, -408), (143, -408), (134, -410), (129, -416), (127, -424), (127, -429)]
ring = poly(RING); rset = set(ring); inside = inpoly(RING)
TENTS = [(138, -441, 73, 'z', 1, 3), (150, -441, 74, 'z', 1, 3), (139, -416, 75, 'z', -1, 3), (151, -415, 74, 'z', -1, 3), (162, -420, 74, 'x', -1, 2)]   # cx, cz, ground, ridge axis, door end (+1 = south / east), beds
STUMP = (162, -433)
rects = [(a - 5, b - 5, a + 5, b + 5) for a, b, *_ in TENTS] + [(143, -434, 153, -424), (156, -439, 169, -427), (156, -447, 161, -440), (160, -428, 168, -424), (131, -435, 136, -432)]
KEEP = {(132, -426), (142, -425), (154, -428)}
gone = set()


def near(x, z): return any(a <= x <= c and b <= z <= d for a, b, c, d in rects)


print('felled', w.fell(lambda x, z: near(x, z) and not any(a <= x <= a + 1 and b <= z <= b + 1 for a, b in KEEP)), 'of', sum(inside(x, z) for _, x, z, *_ in w.trunks())); w.finish_fell(); print('orphan leaves', w.orph)
for p, b in list(w.cap.items()):
    if nm(b) in ('red_mushroom_block', 'brown_mushroom_block', 'mushroom_stem') and near(p[0], p[2]): w.set(*p, A)
for x in range(135, 139):     # a crack into the caves in the middle of the village: closed
    for z in range(-427, -423):
        if w.ground(x, z) < 75 or nm(w.get(x, w.ground(x, z), z)) not in NATTOP: w.col(x, z, 75, 'coarse_dirt')
# ---------------------------------------------------------------- forest floor
for x in range(126, 172):
    for z in range(-453, -406):
        if not inside(x, z): continue
        d = math.hypot(x - FIRE[0], z - FIRE[1]); t = noise(x, z, 5, 1)
        if d < 5 + 2 * t: w.dress(x, z, [(4, 'dirt_path'), (4, 'coarse_dirt'), (2, 'podzol[snowy=false]')], 1)
        elif t > .45: w.dress(x, z, [(5, 'podzol[snowy=false]'), (2, 'coarse_dirt'), (1, 'rooted_dirt')], 2)
        g = w.ground(x, z)
        if w.get(x, g + 1, z) == A and nm(w.get(x, g, z)) in ('podzol', 'coarse_dirt') and d > 8 and h01(x, 6, z) < .12: w.set(x, g + 1, z, pick([(3, 'fern'), (2, 'dead_bush'), (2, 'brown_mushroom'), (1, 'red_mushroom')], x, 7, z))
for x in range(FIRE[0] - 6, FIRE[0] + 8):
    for z in range(FIRE[1] - 6, FIRE[1] + 7):
        if math.hypot(x - FIRE[0], z - FIRE[1]) < 5.6 and w.ground(x, z) in (73, 75) and not nm(w.get(x, w.ground(x, z) + 1, z)).endswith('_log'): w.col(x, z, G, 'coarse_dirt')


# ---------------------------------------------------------------- bark tents: the floor one block down, the roof to the ground
def tent(cx, cz, g, ax, end, nb, goods, L=3):
    P = (lambda a, k: (cx + a * end, cz + k)) if ax == 'x' else (lambda a, k: (cx + k, cz + a * end))     # a: along the ridge, + = door end
    inn = (lambda k: ('south' if k < 0 else 'north')) if ax == 'x' else (lambda k: ('east' if k < 0 else 'west'))
    for a in range(-L - 1, L + 2):
        for k in range(-4, 5):
            x, z = P(a, k); gg = w.ground(x, z)
            if abs(a) <= L and abs(k) <= 3:
                for y in range(min(gg, g) + 1, g + 1): w.set(x, y, z, 'dirt')
                for y in range(g + 1, g + 8): w.set(x, y, z, A)
                w.set(x, g, z, 'coarse_dirt')
                if abs(a) < L and abs(k) <= 2: w.set(x, g, z, A); w.set(x, g - 1, z, pick([(3, 'podzol[snowy=false]'), (3, 'packed_mud'), (2, 'coarse_dirt')], x, g - 1, z))
            elif gg > g + 1: w.col(x, z, g + 1)
            elif gg < g - 1: w.col(x, z, g - 1)
            else: w.clear(x, z, gg)
    for a in range(-L, L + 1):
        for k in range(-3, 4):
            x, z = P(a, k); y = g + 4 - abs(k); patch = noise(x * 3, z * 3, 5, cx) > .66
            if k == 0: w.set(x, y, z, log('dark_oak_log', ax))
            elif patch and abs(k) < 3: w.set(x, y, z, pick(HIDE, x, y, z))
            else: w.set(x, y, z, stairs(pick(BARK, x, y, z), inn(k)))
            if abs(a) == L:
                for yy in range(g + 1, y): w.set(x, yy, z, pick([(3, 'dark_oak_planks'), (2, 'spruce_planks'), (1, 'stripped_dark_oak_wood[axis=y]')], x, yy, z) if a < 0 else pick(HIDE, x, yy, z))
    for s in (-1, 1):      # ridge pole ends with crossed poles
        x, z = P(s * (L + 1), 0); w.set(x, g + 4, z, log('dark_oak_log', ax)); x, z = P(s * L, 0); w.set(x, g + 5, z, fence('dark_oak'))
    x, z = P(L, 0)
    for y in (g + 1, g + 2): w.set(x, y, z, A)
    d = ('east' if end > 0 else 'west') if ax == 'x' else ('south' if end > 0 else 'north'); b = OPP[d]
    for k in (-1, 1):
        for y in (g + 1, g + 2): q = P(L, k); w.set(q[0], y, q[1], log('dark_oak_log'))
    q = P(L + 1, 1); w.banner(q[0], g + 2, q[1], d, 'brown')
    for k in (-2, 2)[:nb]: q = P(0, k); w.bed(q[0], g, q[1], b)
    if nb == 3: q = P(-2, 1); r = P(-2, 0); w.bed(q[0], g, q[1], ('north' if ax == 'x' else 'west'))
    q = P(-2, -2); w.barrel(q[0], g, q[1], 'up', *goods); q = P(-2, 2); w.set(q[0], g, q[1], pick([(1, 'hay_block[axis=y]'), (1, 'spruce_log[axis=x]')], cx, 1, cz))
    q = P(-1, 0); w.set(q[0], g + 3, q[1], lantern())
    for a, k in ((-L, -4), (-L + 2, 4), (1, -4), (2, 4)):     # moss and bracken at the foot of the roof
        x, z = P(a, k); t = w.ground(x, z)
        if w.get(x, t + 1, z) == A and nm(w.get(x, t, z)) in ('grass_block', 'podzol', 'coarse_dirt', 'dirt'): w.set(x, t + 1, z, 'fern')
    w.huts.append((cx - 3, cz - 3, cx + 3, cz + 3, g - 1))


GOODS = [[('leather', 3), ('bone', 4)], [('arrow', 12), ('flint', 3)], [('sweet_berries', 8)], [('rabbit', 2), ('string', 4)], [('brown_mushroom', 6)]]
for t, it in zip(TENTS, GOODS): tent(*t, it)
# ---------------------------------------------------------------- the chief's stump: a giant that fell long ago, hollowed out
sx, sz = STUMP; WOOD = 'dark_oak_wood[axis=y]'
for x in range(sx - 6, sx + 7):
    for z in range(sz - 6, sz + 7):
        d = math.hypot(x - sx, z - sz)
        if d <= 5.4: w.col(x, z, G, None if d > 4.5 else 'coarse_dirt')
for x in range(sx - 5, sx + 6):
    for z in range(sz - 5, sz + 6):
        d = math.hypot(x - sx, z - sz); a = math.atan2(z - sz, x - sx)
        if d > 4.5: continue
        for y in range(G + 1, G + 14): w.set(x, y, z, A)
        if d > 3.4:
            top = G + 6 + round(2.2 * math.sin(2 * a + .8) + 1.6 * h01(x, 3, z))
            for y in range(G, top + 1): w.set(x, y, z, WOOD if h01(x, y, z) < .86 else 'stripped_dark_oak_wood[axis=y]' if y > top - 2 else WOOD)
        else: w.set(x, G, z, pick([(3, 'podzol[snowy=false]'), (2, 'stripped_dark_oak_wood[axis=y]'), (2, 'packed_mud')], x, G, z))
for k in range(6):       # roots
    a = k * math.pi / 3 + .35
    if abs(math.cos(a) + 1) < .12: continue
    for r in range(8, 17):
        x, z = round(sx + r / 2 * math.cos(a)), round(sz + r / 2 * math.sin(a)); h = max(0, 3 - (r - 8) // 3)
        if math.hypot(x - sx, z - sz) <= 4.5 and r < 10 or (x < sx - 4 and abs(z - sz) < 2): continue
        g = w.ground(x, z, G + 1)
        for y in range(g + (0 if h == 0 else 1), G + h + 1):
            if soft(w.get(x, y, z)) or h == 0: w.set(x, y, z, WOOD)
for x in range(sx - 3, sx + 4):      # hide roof stretched inside the broken rim
    for z in range(sz - 3, sz + 4):
        d = math.hypot(x - sx, z - sz)
        if d <= 3.4: w.set(x, G + 5 + (d < 1.6), z, pick(HIDE, x, 5, z))
w.set(sx, G + 6, sz, WOOD); w.set(sx, G + 5, sz, WOOD); w.set(sx, G + 4, sz, lantern())
for dz in (-1, 0, 1):                # the doorway, a root arch over it
    for x in (sx - 4, sx - 3): w.set(x, G + 4, sz + dz, 'mangrove_roots[waterlogged=false]' if x == sx - 4 else A)
    if dz == 0:
        for y in (G + 1, G + 2, G + 3): w.set(sx - 4, y, sz, A); w.set(sx - 3, y, sz, A)
for dz in (-1, 1):
    for y in range(G + 1, G + 4): w.set(sx - 4, y, sz + dz, log('dark_oak_log'))
    w.banner(sx - 5, G + 3, sz + dz, 'west', 'black', [('brown', 'curly_border'), ('white', 'skull')])
w.set(sx - 5, G + 4, sz, 'skeleton_wall_skull[facing=west,powered=false]', be={'id': 'minecraft:skull'}) if nm(w.get(sx - 4, G + 4, sz)) != 'mangrove_roots' else (w.set(sx - 4, G + 4, sz, WOOD), w.set(sx - 5, G + 4, sz, 'skeleton_wall_skull[facing=west,powered=false]', be={'id': 'minecraft:skull'}))
for i in range(1, 5): w.set(sx + 2 + i, G + 6 + i // 2, sz + 3 + i // 2, WOOD) if i > 1 else None     # one dead limb, still in leaf
for dx, dy, dz in ((7, 8, 5), (6, 9, 5), (7, 8, 6), (6, 8, 6), (5, 9, 5), (7, 9, 5)): w.set(sx + dx, G + dy, sz + dz, leaves('dark_oak')) if soft(w.get(sx + dx, G + dy, sz + dz)) else None
w.bed(sx, G + 1, sz - 3, 'east'); w.set(sx + 3, G + 1, sz, stairs('dark_oak', 'east')); w.set(sx + 3, G + 1, sz - 1, log('stripped_dark_oak_log')); w.set(sx + 3, G + 1, sz + 1, log('stripped_dark_oak_log'))
w.chest(sx - 1, G + 1, sz + 3, 'north', ('leather', 4), ('bone', 5), ('arrow', 6)); w.barrel(sx, G + 1, sz + 3, 'up', ('rabbit_hide', 4)); w.barrel(sx + 1, G + 1, sz + 3, 'up', ('sweet_berries', 6))
for dx in range(-2, 3): w.set(sx + dx, G + 1, sz, 'brown_carpet' if dx % 2 else 'black_carpet')
w.set(sx - 2, G + 1, sz - 2, 'fletching_table')
# ---------------------------------------------------------------- fire
fx, fz = FIRE; w.set(fx, G, fz, 'coarse_dirt'); w.campfire(fx, G + 1, fz)
for a in (-1, 0, 1):
    for c in (-1, 0, 1):
        if a or c: w.set(fx + a, G, fz + c, 'mossy_cobblestone' if (a + c) % 2 else 'cobblestone')
for x, z, ax in ((145, -431, 'z'), (145, -430, 'z'), (147, -432, 'x'), (148, -432, 'x'), (147, -426, 'x'), (148, -426, 'x'), (151, -427, 'z')): w.seat(x, z, log('dark_oak_log', ax))
w.seat(145, -428, 'cauldron'); w.seat(151, -433, 'bone_block[axis=y]'); w.set(151, w.ground(151, -433) + 1, -433, 'skeleton_skull[powered=false,rotation=8]', be={'id': 'minecraft:skull'})


# ---------------------------------------------------------------- hides on stretching frames
def frame(x, z, ax, cols):
    d = (1, 0) if ax == 'x' else (0, 1); n = len(cols) + 1; cs = [(x + d[0] * i, z + d[1] * i) for i in range(n + 1)]; g = max(w.ground(*c) for c in cs)
    for c in (cs[0], cs[-1]):
        for y in range(w.ground(*c) + 1, g + 4): w.set(c[0], y, c[1], log('stripped_spruce_log') if y < g + 4 else A)
    for i, c in enumerate(cs):
        w.set(c[0], g + 4, c[1], log('stripped_spruce_log', ax))
        if 0 < i < n: w.banner(c[0] + (0 if ax == 'x' else 1), g + 4, c[1] + (1 if ax == 'x' else 0), 'south' if ax == 'x' else 'east', cols[i - 1])


frame(130, -436, 'x', ['brown', 'light_gray', 'brown', 'orange']); frame(156, -412, 'x', ['brown', 'brown', 'white'])
# ---------------------------------------------------------------- mushroom beds in the shade
for x in range(156, 162):
    for z in range(-447, -440):
        g = 74; w.col(x, z, g, 'podzol' if (z + 447) % 3 else 'coarse_dirt')
        if (z + 447) % 3 == 0: w.set(x, g, z, 'coarse_dirt')
        elif x in (156, 161): w.set(x, g, z, log('dark_oak_log', 'z'))
        else:
            w.set(x, g, z, 'podzol[snowy=false]')
            if h01(x, 2, z) < .8: w.set(x, g + 1, z, 'brown_mushroom' if h01(x, 3, z) < .6 else 'red_mushroom')
w.set(162, w.ground(162, -443) + 1, -443, 'composter[level=6]'); w.barrel(162, w.ground(162, -442) + 1, -442, 'up', ('brown_mushroom', 7), ('red_mushroom', 5))
# ---------------------------------------------------------------- berry patch inside a brushwood rail
for x in range(160, 168):
    for z in range(-428, -423):
        g = w.ground(x, z); e = x in (160, 167) or z in (-428, -424)
        if nm(w.get(x, g + 1, z)).endswith('_log'): continue
        if e:
            if (x, z) == (160, -426): w.set(x, g, z, 'coarse_dirt'); continue
            w.set(x, g + 1, z, fence('dark_oak'))
        elif z != -426: w.set(x, g, z, 'grass_block[snowy=false]'); w.set(x, g + 1, z, f'sweet_berry_bush[age={1 + int(h01(x, 1, z) * 3)}]')
        else: w.set(x, g, z, 'coarse_dirt'); w.set(x, g + 1, z, A)
# ---------------------------------------------------------------- lookout in the old oak by the gate
tx, tz, F = 132, -426, 79
for x in range(tx - 2, tx + 4):
    for z in range(tz - 2, tz + 4):
        if x in (tx, tx + 1) and z in (tz, tz + 1): continue
        corner = x in (tx - 2, tx + 3) and z in (tz - 2, tz + 3)
        if corner: continue
        w.set(x, F, z, slab('dark_oak' if h01(x, 1, z) < .6 else 'spruce', 'top'))
        for y in (F + 1, F + 2): w.set(x, y, z, A)
        if x in (tx - 2, tx + 3) or z in (tz - 2, tz + 3): w.set(x, F + 1, z, fence('dark_oak'))
for x, z in ((tx - 1, tz - 1), (tx + 2, tz - 1), (tx - 1, tz + 2), (tx + 2, tz + 2)): w.set(x, F - 1, z, trap('dark_oak', 'north', 'top')) if soft(w.get(x, F - 1, z)) else None
for x in (tx, tx + 1):
    for z in (tz, tz + 1):
        for y in range(F, F + 3): w.set(x, y, z, log('dark_oak_log'))
for y in range(w.ground(tx + 2, tz, F - 2) + 1, F + 1): w.set(tx + 2, y, tz, ladder('east'))
w.barrel(tx - 1, F + 1, tz + 2, 'up', ('arrow', 8)); w.set(tx - 1, F + 1, tz + 1, TORCH)
# ---------------------------------------------------------------- the hedge of thorns
THORN = [(4, 'mangrove_roots[waterlogged=false]'), (3, leaves('dark_oak')), (1, leaves('spruce'))]
cx0, cz0 = 148, -430
for x, z in sorted(rset):
    if nm(w.get(x, w.g0(x, z) + 1, z)).endswith('_log'): continue
    g = w.ground(x, z)
    if nm(w.get(x, g, z)) in ('grass_block', 'dirt_path'): w.set(x, g, z, 'dirt')
    for y in range(1, 5): w.get(x, g + y, z) != A and soft(w.get(x, g + y, z)) and w.set(x, g + y, z, A)
    t = h01(x, 3, z)
    if t < .5:
        n = 2 + (h01(x, 4, z) < .35)
        for y in range(1, n + 1): w.set(x, g + y, z, log('dark_oak_log'))
        if h01(x, 5, z) < .6: w.set(x, g + n + 1, z, 'pointed_dripstone[thickness=tip,vertical_direction=up,waterlogged=false]')
    else:
        for y in range(1, 3 + (t > .9)): w.set(x, g + y, z, pick(THORN, x, y, z))
    r = math.hypot(x - cx0, z - cz0); ox, oz = round(x + (x - cx0) / r * 1.45), round(z + (z - cz0) / r * 1.45)      # brambles on the outside
    if (ox, oz) not in rset and not inside(ox, oz) and not (ox < 128 and -434 <= oz <= -428) and not nm(w.get(ox, w.g0(ox, oz) + 1, oz)).endswith('_log'):
        g2 = w.ground(ox, oz); t = h01(ox, 6, oz)
        if abs(g2 - g) > 1: continue
        if t < .45: w.set(ox, g2, oz, 'podzol[snowy=false]'); w.set(ox, g2 + 1, oz, 'sweet_berry_bush[age=1]')
        elif t < .65: w.set(ox, g2, oz, 'coarse_dirt'); w.set(ox, g2 + 1, oz, 'dead_bush')
        elif t < .88: w.set(ox, g2 + 1, oz, pick(THORN, ox, 1, oz))
for z in (-434, -429):          # gate
    for y in range(w.g0(127, z) + 1, 80): w.set(127, y, z, log('dark_oak_log'))
    w.set(127, 80, z, 'pointed_dripstone[thickness=tip,vertical_direction=up,waterlogged=false]')
    w.set(126, 78, z, 'skeleton_wall_skull[facing=west,powered=false]', be={'id': 'minecraft:skull'})
for z in range(-433, -429):
    for y in range(w.g0(127, z) + 1, 79): w.set(127, y, z, A)
    w.set(127, 79, z, log('dark_oak_log', 'z'))
w.set(127, 78, -432, lantern()); w.set(127, 78, -431, 'mangrove_roots[waterlogged=false]'); w.set(127, 78, -430, 'mangrove_roots[waterlogged=false]')
w.sign(125, w.ground(125, -428) + 1, -428, 4, ['The goblins of', 'the thornwood', 'Mind the thorns'], 'dark_oak')
# ---------------------------------------------------------------- inner paths
IP = [(4, 'dirt_path'), (3, 'coarse_dirt'), (2, 'podzol[snowy=false]')]
for pts, wd in (([(125, -432), (131, -431), (140, -430), (144, -429)], 1), ([(152, -431), (157, -433)], 1), ([(138, -436), (139, -431)], 0), ([(150, -436), (150, -433)], 0), ([(139, -421), (140, -429)], 0), ([(151, -420), (151, -425)], 0), ([(157, -420), (152, -424)], 0), ([(155, -433), (155, -441), (155, -444)], 0), ([(155, -427), (159, -426)], 0), ([(135, -426), (136, -430)], 0), ([(157, -413), (153, -419)], 0)): lay(w, poly(pts), wd, IP)
for x, z in ((131, -434), (131, -429), (137, -433), (144, -436), (134, -443), (144, -446), (139, -448), (150, -449), (157, -449), (164, -444), (155, -438), (168, -437), (168, -430), (157, -424), (166, -421), (162, -415), (156, -417), (157, -411), (146, -411), (145, -418), (139, -411), (133, -413), (132, -419), (136, -423), (144, -424), (129, -439), (169, -423), (163, -448), (158, -429), (166, -438), (132, -446), (150, -410)):
    if not nm(w.get(x, w.ground(x, z) + 1, z)).endswith(('_log', '_stairs', '_fence')) and (x, z) not in rset: w.post_torch(x, z, 'dark_oak', 1 + (h01(x, 1, z) < .5))
w.set(159, 84, -435, TORCH); w.set(160, 83, -436, A)
# ---------------------------------------------------------------- the trail west to the Dwarven Road
ROAD = (7, -441)
TRAILCELLS = trail(w, (124, -431), ROAD, 12, avoid=lambda x, z: x > 125, m='dark_oak', treepen=1.2)
w.sign(9, w.ground(9, -439) + 1, -439, 4, ['The goblins of', 'the thornwood', 'Follow the', 'torches east'], 'dark_oak')
