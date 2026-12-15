"""The goblins of the river bend: fishers. Stilt huts over the bank, a river barge turned over as the chief's hall, jetty, smokehouse."""
from vlib import *
w = V('goblin_riverbend/before')
BOX = (-363, 60, 453, -314, 84, 506)
WALL = [(5, 'packed_mud'), (2, 'oak_planks'), (1.4, 'stripped_oak_wood[axis=y]'), (1, 'mud_bricks')]
POST = log('stripped_oak_log'); FL = [(3, 'oak_planks'), (2, 'spruce_planks')]; MUDF = [(3, 'packed_mud'), (2, 'coarse_dirt'), (1, 'rooted_dirt')]
FIRE = (-340, 483); CHIEF = (-340, 479); START = (-350, 455)
PAL = poly([(-360, 458), (-352, 458)]), poly([(-348, 458), (-343, 460), (-337, 464), (-331, 468), (-324, 472), (-319, 478), (-317, 486), (-318, 495), (-322, 502), (-328, 503)])
palset = {c for p in PAL for c in p}
inside = inpoly([(-359, 458), (-343, 460), (-331, 468), (-324, 472), (-319, 478), (-317, 486), (-318, 495), (-322, 502), (-331, 504), (-340, 496), (-347, 486), (-351, 480), (-354, 476), (-358, 468)])
rects = [(-357, 465, -339, 477), (-352, 475, -345, 482), (-345, 487, -336, 496), (-339, 495, -330, 504), (-333, 475, -324, 483), (-331, 483, -322, 492), (-330, 492, -320, 501), (-338, 467, -330, 476), (-338, 487, -329, 496), (-346, 477, -334, 489), (-362, 480, -346, 487)]


def near(x, z): return any(a <= x <= c and b <= z <= d for a, b, c, d in rects) or any((x + i, z + j) in palset for i in (-1, 0, 1) for j in (-1, 0, 1)) or (-353 <= x <= -347 and 454 <= z <= 466)


print('felled', w.fell(near)); w.finish_fell(); print('orphan leaves', w.orph)
for p, b in list(w.cap.items()):   # huge mushrooms in the village
    if nm(b) in ('red_mushroom_block', 'brown_mushroom_block', 'mushroom_stem') and inside(p[0], p[2]): w.set(*p, A)
# ---------------------------------------------------------------- worn ground
for x in range(-360, -316):
    for z in range(457, 505):
        if not inside(x, z): continue
        d = math.hypot(x - FIRE[0], z - FIRE[1]); t = noise(x, z, 5, 1)
        if d < 5.2 + 2 * t: w.dress(x, z, [(5, 'dirt_path'), (3, 'coarse_dirt'), (1, 'packed_mud'), (.8, 'gravel')], 1)
        elif t > .62: w.dress(x, z, [(3, 'coarse_dirt'), (2, 'grass_block'), (1, 'rooted_dirt')], 2)
for x in range(FIRE[0] - 6, FIRE[0] + 7):   # level the fire place
    for z in range(FIRE[1] - 5, FIRE[1] + 6):
        if math.hypot(x - FIRE[0], z - FIRE[1]) < 5.3 and w.ground(x, z) in (69, 71): w.col(x, z, 70, 'coarse_dirt')
# ---------------------------------------------------------------- the chief's hall: a river barge washed up at the bend, turned over
X0, X1, Z0, G = -355, -341, 471, 70
hw = lambda x: {0: 1, 1: 2, 2: 3, 3: 3}.get(x - X0, 3 if x == X1 else 4)
w.pad(X0 + 2, Z0 - 4, X1, Z0 + 4, G)
HULL = [(5, 'spruce_planks'), (2, 'dark_oak_planks'), (1, 'stripped_spruce_wood[axis=x]')]
for x in range(X0, X1 + 1):
    h = hw(x); end = x in (X0, X1)
    for k in range(-h, h + 1):
        z = Z0 + k; side = abs(k) == h
        for y in range(G + 1, G + 9): w.set(x, y, z, A)
        for y in range(w.ground(x, z, G - 1) + 1, G): w.set(x, y, z, 'dirt')
        w.set(x, G, z, 'coarse_dirt' if side or end else pick(MUDF, x, G, z))
        if side or end:
            w.set(x, G + 1, z, log('stripped_oak_log') if side and ((x - X0) % 3 == 0 or end) else pick([(3, 'packed_mud'), (1, 'oak_planks')], x, G + 1, z))
            w.set(x, G + 2, z, pick(HULL, x, G + 2, z)); w.set(x, G + 3, z, pick(HULL, x, G + 3, z))
            w.set(x, G + 4, z, stairs('spruce' if h01(x, 4, z) < .7 else 'dark_oak', 'south' if k < 0 else 'north') if side else pick(HULL, x, G + 4, z))
        elif h >= 3: w.set(x, G + 5, z, stairs('spruce', 'south' if k < 0 else 'north') if abs(k) == h - 1 else pick(HULL, x, G + 5, z))
        else: w.set(x, G + 4, z, pick(HULL, x, G + 4, z))
    w.set(x, G + 6, Z0, log('stripped_dark_oak_log', 'x'))
    if h < 3 or end:
        for k in range(-h + 1, h): w.set(x, G + 5, Z0 + k, 'spruce_planks')
for y in range(w.ground(X0 - 1, Z0, G) + 1, G + 7): w.set(X0 - 1, y, Z0, log('stripped_dark_oak_log'))
w.set(X0 - 2, G + 6, Z0, stairs('dark_oak', 'east', 'top'))
for y in (G + 5, G + 6): w.set(X1 + 1, y, Z0, log('stripped_dark_oak_log'))   # the rudder post
w.set(X1 + 1, G + 4, Z0, 'spruce_planks'); w.set(X1 + 2, G + 4, Z0, trap('spruce', 'east', 'top', True)); w.set(X1 + 2, G + 5, Z0, trap('spruce', 'east', 'top', True))
for x, z in ((-351, -1), (-346, 1), (-344, -2), (-352, 1), (-348, -1), (-349, 2)): w.set(x, G + 6, Z0 + z, 'moss_carpet')
for x in (-347, -346):
    for y in (G + 1, G + 2): w.set(x, y, Z0 + 4, A)
    w.set(x, G + 3, Z0 + 4, log('stripped_oak_log', 'x'))
CREST = [('orange', 'bricks'), ('white', 'circle')]
for x in (-348, -345):
    for y in (G + 1, G + 2): w.set(x, y, Z0 + 4, POST)
    w.banner(x, G + 2, Z0 + 5, 'south', 'brown', CREST)
for x, y in ((-351, 3), (-350, 3), (-351, 2)): w.set(x, G + y, Z0 + 4, 'brown_wool')   # a hole patched with hide
for x, k in ((-343, 4), (-352, -4), (-346, -4)): w.set(x, G + 2, Z0 + k, fence('spruce'))
w.bed(-351, G + 1, Z0 - 1, 'west'); w.bed(-351, G + 1, Z0 + 1, 'west')
w.chest(-350, G + 1, Z0 - 3, 'south', ('bread', 2), ('string', 5), ('cod', 3)); w.barrel(-349, G + 1, Z0 - 3, 'up', ('salmon', 4)); w.barrel(-342, G + 1, Z0 - 2, 'west', ('oak_planks', 6)); w.barrel(-342, G + 1, Z0 + 2, 'west', ('leather', 2))
w.set(-342, G + 1, Z0, stairs('dark_oak', 'east')); w.banner(-342, G + 3, Z0, 'west', 'brown', CREST)
for x in range(-348, -342): w.set(x, G + 1, Z0, 'brown_carpet')
for x in (-350, -345): w.set(x, G + 4, Z0, lantern())
w.set(-347, G + 1, Z0 - 3, 'crafting_table')
# ---------------------------------------------------------------- stilt hut 1, over the bank
OF = fence('oak')
hut(w, -343, 489, -338, 494, 71, ('north', -340), WALL, POST, FL, 2, 'z', stilts=log('oak_log'), win=OF, wins=[('west', 491), ('south', -341), ('east', 492)])
w.set(-340, 71, 488, stairs('oak', 'south')); w.set(-341, 71, 488, slab('oak', 'top'))
w.bed(-342, 72, 490, 'south'); w.bed(-341, 72, 493, 'west'); w.bed(-339, 72, 492, 'south'); w.barrel(-339, 72, 490, 'up', ('cod', 5), ('string', 3)); w.beam(-341, 491, 71, 'x', -343, -338)
for z in range(490, 494): w.set(-344, 71, z, slab('spruce', 'top'))
for z in (490, 493):
    for y in range(w.g0(-344, z) + 1, 71): w.set(-344, y, z, log('oak_log'))
    w.set(-344, 71, z, 'spruce_planks'); w.set(-344, 72, z, OF)
# stilt hut 2, downstream
hut(w, -337, 497, -332, 502, 71, ('east', 499), WALL, POST, FL, 2, 'x', stilts=log('oak_log'), win=OF, wins=[('north', -335), ('south', -334), ('west', 500)])
w.set(-331, 71, 499, stairs('oak', 'west')); w.bed(-336, 72, 498, 'south'); w.bed(-335, 72, 501, 'west'); w.bed(-335, 72, 498, 'east'); w.barrel(-333, 72, 501, 'up', ('tropical_fish', 1), ('cod', 2)); w.beam(-335, 500, 71, 'z', 497, 502)
# ---------------------------------------------------------------- huts on dry land
w.pad(-331, 477, -326, 481, 72); hut(w, -331, 477, -326, 481, 72, ('west', 479), WALL, POST, MUDF, 2, 'x', win=OF, wins=[('south', -328)])
w.bed(-328, 73, 478, 'east'); w.bed(-328, 73, 480, 'east')
w.barrel(-330, 73, 478, 'up', ('beetroot', 4)); w.bed(-330, 73, 480, 'east'); w.beam(-329, 479, 72, 'z', 477, 481)
w.pad(-329, 485, -324, 490, 71); hut(w, -329, 485, -324, 490, 71, ('west', 488), WALL, POST, MUDF, 2, 'z', roof='hip', win=OF, wins=[('south', -326), ('north', -327)])
w.bed(-326, 72, 486, 'east'); w.bed(-325, 72, 488, 'south'); w.bed(-328, 72, 486, 'east'); w.barrel(-327, 72, 489, 'up', ('potato', 6)); w.beam(-327, 487, 71, 'z', 485, 490)
w.pad(-328, 494, -322, 499, 71); hut(w, -328, 494, -322, 499, 71, ('west', 496), WALL, POST, MUDF, 2, 'x', win=OF, wins=[('north', -325), ('south', -326), ('east', 497)])
w.bed(-324, 72, 495, 'east'); w.bed(-324, 72, 498, 'east'); w.bed(-327, 72, 498, 'east'); w.bed(-326, 72, 495, 'east'); w.chest(-323, 72, 496, 'west', ('wheat_seeds', 3), ('bowl', 2)); w.beam(-326, 497, 71, 'z', 494, 499)
# ---------------------------------------------------------------- food store on legs, out of reach of rats and floods
w.pad(-336, 469, -332, 473, 71, apron=1)
hut(w, -336, 469, -332, 473, 74, ('south', -334), [(3, 'oak_planks'), (2, 'packed_mud'), (1, 'spruce_planks')], POST, FL, 2, 'z', stilts=log('oak_log'))
for x in (-335, -334, -333): w.set(x, 74, 474, 'oak_planks')
for y in (72, 73): w.set(-333, y, 474, OF)
w.set(-334, 74, 474, A)
for y in (72, 73): w.set(-334, y, 473, log('oak_log')); w.set(-334, y, 474, ladder('south'))
w.set(-334, 74, 474, ladder('south'))
w.barrel(-335, 75, 470, 'up', ('potato', 8)); w.barrel(-334, 75, 470, 'up', ('beetroot', 6)); w.barrel(-333, 75, 470, 'up', ('dried_kelp', 8)); w.barrel(-333, 75, 471, 'up', ('cod', 6)); w.set(-335, 75, 471, 'hay_block[axis=y]'); w.beam(-334, 471, 74, 'x', -336, -332)
w.set(-335, 72, 470, 'hay_block[axis=x]'); w.set(-334, 72, 470, 'hay_block[axis=z]'); w.set(-333, 72, 471, 'hay_block[axis=x]'); w.set(-334, 73, 471, lantern())
# ---------------------------------------------------------------- smokehouse: the fire on the floor, the catch under the open roof
w.pad(-350, 477, -347, 480, 70, top='coarse_dirt')
SM = [(3, 'mud_bricks'), (3, 'packed_mud'), (1, 'cobblestone')]
for x in range(-350, -346):
    for z in range(477, 481):
        e = x in (-350, -347) or z in (477, 480)
        for y in (71, 72, 73): w.set(x, y, z, pick(SM, x, y, z) if e else A)
for y in (71, 72): w.set(-347, y, 479, A)
w.campfire(-349, 71, 478); w.set(-349, 71, 479, 'smoker[facing=east,lit=false]', be={'id': 'minecraft:smoker'})
for x in range(-351, -345):
    for z in range(476, 482):
        k = min(x + 351, -346 - x, z - 476, 481 - z)
        if k == 0: w.set(x, 74, z, slab(TH))
        elif k == 1: w.set(x, 74, z, TH + '_block[axis=x]')
w.set(-349, 74, 478, A); w.set(-349, 74, 479, OF); w.set(-348, 74, 478, OF); w.set(-348, 74, 479, A)
w.set(-348, 73, 478, 'dead_horn_coral_wall_fan[facing=south,waterlogged=false]'); w.set(-349, 73, 479, 'dead_bubble_coral_wall_fan[facing=east,waterlogged=false]')
for p, f in (((-349, 75, 479), 'south'), ((-348, 75, 478), 'north')): w.set(*p, slab(TH))
FISH = ('dead_bubble_coral_wall_fan', 'dead_horn_coral_wall_fan', 'dead_fire_coral_wall_fan')


def rack(x, z, ax, n=4):
    """a pole rack with split fish hung on both sides"""
    d = (1, 0) if ax == 'x' else (0, 1); cs = [(x + d[0] * i, z + d[1] * i) for i in range(n)]; g = max(w.ground(*c) for c in cs)
    for i in (0, n - 1):
        for y in range(w.ground(*cs[i]) + 1, g + 3): w.set(cs[i][0], y, cs[i][1], OF)
    for X, Z in cs:
        w.set(X, g + 3, Z, log('stripped_oak_log', ax))
        for f in (('north', 'south') if ax == 'x' else ('west', 'east')):
            if h01(X, g, Z, ord(f[0])) < .85: w.set(X + DV[f][0], g + 3, Z + DV[f][1], f'{FISH[int(h01(X, 9, Z, ord(f[0])) * 3)]}[facing={f},waterlogged=false]')


rack(-346, 483, 'z', 4)

# ---------------------------------------------------------------- jetty and punt
for x in range(-359, -347):
    for z in (482, 483):
        if w.ground(x, z) <= 68: w.set(x, 68, z, slab('oak' if h01(x, 1, z) < .6 else 'spruce', 'top') if x < -351 else 'oak_planks')
        for y in (69, 70, 71):
            if w.get(x, y, z) != A and soft(w.get(x, y, z)): w.set(x, y, z, A)
for x in (-359, -358, -357):
    for z in (481, 484): w.set(x, 68, z, 'spruce_planks')
for x, z in ((-359, 481), (-359, 484), (-354, 484), (-354, 481), (-357, 484)):
    for y in range(w.g0(x, z) + 1, 70): w.set(x, y, z, log('oak_log'))
w.set(-359, 70, 481, TORCH); w.set(-354, 70, 484, TORCH); w.barrel(-358, 69, 481, 'up', ('cod', 3)); w.set(-357, 69, 481, slab('oak'))
for z in range(486, 491):
    x = -355
    if z in (486, 490): w.set(x, 67, z, stairs('dark_oak', 'north' if z == 486 else 'south', 'top'))
    else: w.set(x, 67, z, slab('spruce')); w.set(x - 1, 67, z, stairs('dark_oak', 'west', 'top')); w.set(x + 1, 67, z, stairs('dark_oak', 'east', 'top'))
# eel nets between stakes in the slack water below the jetty
for i, x in enumerate(range(-353, -348)):
    z = 487
    if w.wl(x, z) is None: continue
    for y in range(w.g0(x, z) + 1, 70 if i % 2 == 0 else 69): w.set(x, y, z, OF.replace('waterlogged=false', 'waterlogged=true') if y <= 67 else (OF if i % 2 == 0 else 'cobweb'))
# ---------------------------------------------------------------- garden round a dug pool
x1, z1, x2, z2 = -334, 490, -331, 494
w.pad(x1 - 1, z1 - 1, x2 + 1, z2 + 1, 71, apron=1)
for x in range(x1 - 1, x2 + 2):
    for z in range(z1 - 1, z2 + 2):
        if x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1): w.set(x, 71, z, log('oak_log', 'x' if z in (z1 - 1, z2 + 1) else 'z'))
        elif (x, z) in ((-333, 492), (-332, 492)): w.set(x, 71, z, 'water[level=0]')
        else:
            c = 'potatoes' if z < 492 else 'beetroots'; w.set(x, 71, z, 'farmland[moisture=7]'); w.set(x, 72, z, f'{c}[age={int(h01(x, 2, z) * (4 if c == "beetroots" else 8))}]')
w.set(-335, 72, 489, 'composter[level=4]')
# ---------------------------------------------------------------- fire and seats
fx, fz = FIRE; w.set(fx, 70, fz, 'coarse_dirt'); w.campfire(fx, 71, fz)
for a in (-1, 0, 1):
    for c in (-1, 0, 1):
        if a or c: w.set(fx + a, 70, fz + c, 'cobblestone' if (a + c) % 2 else 'mossy_cobblestone')
for x, z, ax in ((-343, 480, 'z'), (-343, 481, 'z'), (-336, 482, 'z'), (-336, 483, 'z'), (-342, 486, 'x'), (-341, 486, 'x'), (-338, 487, 'x')): w.seat(x, z, log('stripped_oak_log', ax))
w.barrel(-336, 71, 484, 'up', ('bowl', 3)); w.seat(-343, 485, 'cauldron')
# ---------------------------------------------------------------- palisade of driftwood stakes, the river closes the other sides
STK = [(4, log('stripped_oak_log')), (3, log('oak_log')), (2, log('stripped_spruce_log'))]
for x, z in sorted(palset):
    g = w.ground(x, z)
    if (x, g, z) in w.lock or w.wl(x, z) is not None: continue
    if nm(w.get(x, g, z)) in ('grass_block', 'dirt_path'): w.set(x, g, z, 'dirt')
    n = 0 if h01(x, 7, z) < .14 else 2 + (h01(x, 3, z) < .3); m = pick(STK, x, 0, z)
    for y in range(1, n + 1): w.set(x, g + y, z, m)
    top = OF if n == 0 or h01(x, 5, z) < .4 else A
    for y in range(n + 1, n + 3): w.set(x, g + y, z, top if y == n + 1 or n == 0 else A)
for x in (-352, -348):
    for y in range(w.g0(x, 458) + 1, 76): w.set(x, y, 458, log('stripped_oak_log'))
    w.set(x, 74, 457, 'skeleton_wall_skull[facing=north,powered=false]', be={'id': 'minecraft:skull'})
for x in range(-353, -346): w.set(x, 76, 458, log('stripped_oak_log', 'x'))
w.set(-350, 75, 458, lantern())
w.sign(-347, w.ground(-347, 456) + 1, 456, 8, ['The goblins of', 'the river bend'])
# ---------------------------------------------------------------- inner paths
IP = [(5, 'dirt_path'), (2, 'coarse_dirt'), (.6, 'gravel')]
for pts, wd in (([(-350, 456), (-350, 463), (-344, 465), (-339, 467), (-338, 476), (-339, 479)], 1), ([(-346, 476), (-343, 478)], 0), ([(-344, 482), (-348, 482)], 0), ([(-336, 480), (-332, 479)], 0), ([(-335, 485), (-330, 488)], 0), ([(-337, 487), (-337, 496), (-330, 497), (-330, 499)], 0), ([(-330, 496), (-329, 496)], 0), ([(-340, 486), (-340, 487)], 0), ([(-334, 478), (-334, 475)], 0)): lay(w, poly(pts), wd, IP)
# reeds along the bank
for x in range(-361, -330):
    for z in range(460, 505):
        if w.wl(x, z) is None and w.ground(x, z) == 67 and nm(w.get(x, 67, z)) in ('grass_block', 'dirt', 'sand', 'mud') and soft(w.get(x, 68, z)) and any(nm(w.get(x + a, 67, z + c)) == 'water' for a, c in DV.values()) and h01(x, 1, z) < .4:
            for y in range(1, 2 + int(h01(x, 6, z) * 3)): w.set(x, 67 + y, z, 'sugar_cane[age=0]') if soft(w.get(x, 67 + y, z)) else None
for x, z in ((-344, 466), (-337, 475), (-355, 463), (-333, 484), (-329, 493), (-321, 492), (-322, 482), (-325, 501), (-328, 475), (-345, 488), (-321, 477)): w.post_torch(x, z)
# ---------------------------------------------------------------- the trail north to the Blumund road
ROAD = (-352, 405)
TRAILCELLS = trail(w, (-350, 456), ROAD, 12, avoid=lambda x, z: z > 457)
w.sign(-353, w.ground(-353, 407) + 1, 407, 8, ['The goblins of', 'the river bend', 'Follow the', 'torches'])
