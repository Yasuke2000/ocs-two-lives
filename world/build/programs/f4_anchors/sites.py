"""F4: the six map anchors that had no build (BUILD_AUDIT section 3). One function per site builds the edit set on top of
the live before-state (engine.Site). python sites.py <site> -> <site>_plan.pkl + <site>_program.json"""
import sys, math
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/f4_anchors')
from engine import *  # noqa


def sign(block, lines):
    msg = ",".join("'\"%s\"'" % t for t in (lines + ['', '', '', ''])[:4])
    return block + "{front_text:{messages:[" + msg + "]}}"


def pick(S, weights):
    r = S.rng.random() * sum(w for _, w in weights)
    for b, w in weights:
        r -= w
        if r <= 0:
            return b
    return weights[-1][0]


def surface_mix(S, x, z, weights, only=('grass_block', 'dirt', 'stone', 'coarse_dirt', 'podzol', 'moss_block')):
    g = S.ground(x, z)
    if g is None:
        return
    b = base(S.at(x, g, z)) or ''
    if any(k in b for k in only) and 'path' not in b:
        S.set(x, g, z, pick(S, weights))


# ------------------------------------------------------------------------------------------------ Life 2 arrival
def arrival():
    """Waystone on the west verge of the Tempest-Dwargon cart track, 7 W / 4 S of the spawn point (0,-1000); the spawn
    column and the track are not touched."""
    S = Site('arrival', -14, -1004, 4, -986, 60, 84, seed=11)
    cx, cz = -7, -996
    g = S.ground(cx, cz)
    stones = [('minecraft:mossy_stone_bricks', 4), ('minecraft:stone_bricks', 3), ('minecraft:mossy_cobblestone', 2),
              ('minecraft:cobblestone', 1)]
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            S.column(cx + dx, cz + dz, g, pick(S, stones))
    st = 'minecraft:stone_brick_stairs[facing=%s,half=bottom]'
    S.set(cx, g + 1, cz - 1, st % 'south'); S.set(cx, g + 1, cz + 1, st % 'north')
    S.set(cx - 1, g + 1, cz, st % 'east'); S.set(cx + 1, g + 1, cz, st % 'west')
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        S.set(cx + dx, g + 1, cz + dz, 'minecraft:mossy_cobblestone_slab[type=bottom]')
    S.set(cx, g + 1, cz, 'minecraft:stone_bricks')
    S.set(cx, g + 2, cz, 'minecraft:mossy_stone_bricks')
    S.set(cx, g + 3, cz, 'minecraft:chiseled_stone_bricks')
    S.set(cx, g + 4, cz, 'minecraft:stone_brick_wall')
    S.set(cx, g + 5, cz, 'minecraft:lantern[hanging=false]')
    S.set(cx + 1, g + 2, cz, sign('minecraft:oak_wall_sign[facing=east]', ['Jura Forest', 'NE: Dwargon', 'S: the goblin', 'village']))
    # a few moss tufts round the plinth
    for (x, z) in ((cx - 2, cz), (cx, cz + 2), (cx - 2, cz - 2), (cx + 1, cz + 2)):
        gg = S.ground(x, z)
        if gg is not None and 'grass_block' in (S.at(x, gg, z) or '') and (is_air(S.at(x, gg + 1, z)) or is_plant(S.at(x, gg + 1, z))):
            S.set(x, gg + 1, z, 'minecraft:fern')
    S.meta = dict(anchor=(cx, g + 1, cz), title='Waystone at the Life 2 arrival', door=None,
                  walk=[(cx + 2, cz), (cx + 1, cz + 2)])
    return S


# ------------------------------------------------------------------------------------------------ The Outcast pin
def outcast_road():
    """Roadside rest shelter on the Outcast pin (0,52) beside a new 3-wide footpath that links the village's south edge
    (z 36, outside the rimuru_r2_settlement protect box z <= 35) to the head of treyni_marsh_trail at (0,108)."""
    S = Site('outcast_road', -8, 34, 12, 112, 62, 92, seed=12)
    # footpath x -1..1, z 36..107; fell only trees whose trunk stands in x -2..2
    for z in range(36, 108):
        for x in range(-2, 3):
            g = S.ground(x, z)
            for y in range(g + 1, g + 4):
                b = base(S.at(x, y, z)) or ''
                if b.endswith('_log') or 'mushroom_stem' in b:
                    S.fell(x, z, 0, why='footpath corridor'); break
    pathw = [('minecraft:dirt_path', 6), ('minecraft:coarse_dirt', 2), ('minecraft:gravel', 1)]
    for z in range(36, 108):
        for x in (-1, 0, 1):
            g = S.ground(x, z)
            S.column(x, z, g, 'minecraft:dirt_path' if x == 0 else pick(S, pathw), clear_h=1)
            S.clear_canopy(x, z, g + 1, g + 4)
    # shelter: floor x 3..5 z 50..54, posts at the corners, back wall at x 5, gable roof with ridge along z at x 4
    g0 = S.ground(4, 52)
    for x in range(2, 7):
        for z in range(49, 56):
            gg = S.ground(x, z)
            if gg != g0:
                S.column(x, z, g0, 'minecraft:grass_block')
            S.clear_above(x, z, g0 + 1, 8)
    for x in range(3, 6):
        for z in range(50, 55):
            S.set(x, g0, z, 'minecraft:spruce_planks')
    for (x, z) in ((3, 50), (3, 54), (5, 50), (5, 54)):
        for y in range(g0 + 1, g0 + 5):
            S.set(x, y, z, 'minecraft:stripped_spruce_log[axis=y]')
    for z in (51, 52, 53):
        for y in range(g0 + 1, g0 + 4):
            S.set(5, y, z, 'minecraft:spruce_planks')
        S.set(5, g0 + 4, z, 'minecraft:spruce_planks')
    for z in (50, 54):
        S.set(4, g0 + 1, z, 'minecraft:spruce_planks')
        S.set(4, g0 + 4, z, 'minecraft:spruce_planks')
    for z in range(49, 56):
        S.set(2, g0 + 5, z, 'minecraft:spruce_stairs[facing=east,half=bottom]')
        for x in (3, 4, 5):
            S.set(x, g0 + 5, z, 'minecraft:spruce_planks')
        S.set(6, g0 + 5, z, 'minecraft:spruce_stairs[facing=west,half=bottom]')
        S.set(3, g0 + 6, z, 'minecraft:spruce_stairs[facing=east,half=bottom]')
        S.set(4, g0 + 6, z, 'minecraft:spruce_planks')
        S.set(5, g0 + 6, z, 'minecraft:spruce_stairs[facing=west,half=bottom]')
        S.set(4, g0 + 7, z, 'minecraft:spruce_slab[type=bottom]')
    S.set(4, g0 + 4, 52, 'minecraft:chain[axis=y]')
    S.set(4, g0 + 3, 52, 'minecraft:lantern[hanging=true]')
    S.set(4, g0 + 1, 51, 'minecraft:spruce_stairs[facing=east,half=bottom]')
    S.set(4, g0 + 1, 52, 'minecraft:spruce_stairs[facing=east,half=bottom]')
    S.set(4, g0 + 1, 53, 'minecraft:barrel[facing=up]')
    # link from the footpath (x 1) to the open front (x 3)
    for z in (51, 52, 53):
        S.column(2, z, g0, 'minecraft:dirt_path', clear_h=6)
    S.set(2, g0 + 2, 50, sign('minecraft:oak_wall_sign[facing=west]', ['Rest shelter', 'S: forest trails', 'N: the village']))
    S.meta = dict(anchor=(4, g0 + 1, 52), title='Roadside rest shelter on the Outcast pin', door=None,
                  walk=[(0, 36), (0, 70), (0, 107), (2, 52), (3, 52), (3, 51), (3, 53)])
    return S


# ------------------------------------------------------------------------------------------------ Spirit Gate pin
def spirit_gate():
    """Inert moss-grown stone arch (no portal, no label) on a short spur off southern_royal_road; passage along z,
    3 wide x 4 high, pillars 2 x 2."""
    S = Site('spirit_gate', -300, 332, -270, 368, 60, 100, seed=13)
    cx, cz = -286, 350
    S.fell(cx, cz + 1, 6, why='arch glade')
    for z in range(339, 350):            # spur corridor x -287..-285 up to the road
        for x in range(cx - 2, cx + 3):
            g = S.ground(x, z)
            if any((base(S.at(x, y, z)) or '').endswith('_log') or 'mushroom' in (S.at(x, y, z) or '') for y in range(g + 1, g + 4)):
                S.fell(x, z, 0, why='spur corridor')
    g0 = S.ground(cx, cz)
    glade = [('minecraft:moss_block', 5), ('minecraft:grass_block', 4), ('minecraft:coarse_dirt', 1), ('minecraft:mossy_cobblestone', 1)]
    for x in range(cx - 6, cx + 7):
        for z in range(cz - 5, cz + 8):
            d = math.hypot(x - cx, z - cz - 0.5)
            if d <= 5.5:
                g = S.ground(x, z)
                S.column(x, z, g0, pick(S, glade) if g == g0 else 'minecraft:grass_block', clear_h=8)
            elif d <= 6.5 and S.rng.random() < 0.4:
                surface_mix(S, x, z, [('minecraft:moss_block', 1)])
    bricks = [('minecraft:mossy_stone_bricks', 45), ('minecraft:stone_bricks', 25), ('minecraft:cracked_stone_bricks', 20),
              ('minecraft:mossy_cobblestone', 10)]
    px = (cx - 3, cx - 2, cx + 2, cx + 3)
    for x in px:
        for z in (cz, cz + 1):
            S.set(x, g0, z, 'minecraft:stone_bricks')
            for y in range(g0 + 1, g0 + 6):
                S.set(x, y, z, pick(S, bricks))
    for z in (cz, cz + 1):
        S.set(cx - 1, g0 + 5, z, 'minecraft:stone_brick_stairs[facing=west,half=top]')
        S.set(cx + 1, g0 + 5, z, 'minecraft:stone_brick_stairs[facing=east,half=top]')
        for x in range(cx - 3, cx + 4):
            S.set(x, g0 + 6, z, 'minecraft:chiseled_stone_bricks' if x == cx else pick(S, bricks))
        for x in (cx - 2, cx - 1, cx):
            S.set(x, g0 + 7, z, 'minecraft:mossy_stone_brick_slab[type=bottom]')
        S.set(cx + 2, g0 + 7, z, 'minecraft:mossy_stone_brick_wall')
    for z in (cz, cz + 1):
        for y in (g0 + 3, g0 + 4, g0 + 5):
            if is_air(S.at(cx - 4, y, z)):
                S.set(cx - 4, y, z, 'minecraft:vine[east=true]')
            if y >= g0 + 4 and is_air(S.at(cx + 4, y, z)):
                S.set(cx + 4, y, z, 'minecraft:vine[west=true]')
    # fallen stones from the broken crown
    for (x, z, b) in ((cx + 4, cz + 3, 'minecraft:mossy_cobblestone'), (cx - 5, cz - 2, 'minecraft:mossy_stone_brick_slab[type=bottom]'),
                      (cx + 1, cz + 5, 'minecraft:cracked_stone_bricks')):
        S.set(x, S.ground(x, z) + 1, z, b)
    # spur path from the arch's north face to the road
    for z in range(339, cz):
        for x in (cx - 1, cx, cx + 1):
            g = S.ground(x, z)
            b = base(S.at(x, g, z)) or ''
            if 'path' in b:
                continue
            S.column(x, z, g0, pick(S, [('minecraft:dirt_path', 5), ('minecraft:moss_block', 2), ('minecraft:coarse_dirt', 2)]), clear_h=5)
            S.clear_canopy(x, z, g0 + 1, g0 + 5)
    for (x, z) in ((cx - 4, cz + 3), (cx + 3, cz - 3), (cx - 2, cz + 5), (cx + 5, cz + 1)):
        g = S.ground(x, z)
        if is_air(S.at(x, g + 1, z)) and base(S.at(x, g, z)) in ('minecraft:moss_block', 'minecraft:grass_block'):
            S.set(x, g + 1, z, 'minecraft:fern')
    S.meta = dict(anchor=(cx, g0 + 1, cz), title='Moss-grown stone arch (Spirit Gate pin, inert)', door=None,
                  walk=[(cx, z) for z in range(341, cz + 4)])
    return S


# ------------------------------------------------------------------------------------------------ Hinata pin
def shizu_spawn():
    """Quiet unlabeled glade by the stream: a moss-grown standing stone, a fallen dark-oak log, moss and ferns. No
    ambush, no scorch, no name (the event is later than the opening, sites.tsv hide_and_disable)."""
    S = Site('shizu_spawn', -432, -92, -408, -68, 58, 92, seed=14)
    cx, cz = -419, -80
    S.fell(cx, cz + 1, 4, why='glade')
    g0 = S.ground(cx, cz)
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 4, cz + 6):
            if math.hypot(x - cx, z - cz - 1) <= 4.5:
                g = S.ground(x, z)
                if g == g0:
                    surface_mix(S, x, z, [('minecraft:moss_block', 4), ('minecraft:grass_block', 4), ('minecraft:podzol', 1)])
                S.clear_above(x, z, g + 1, 6)
    # standing stone 1 x 1 x 3 plus a low stone beside it
    S.set(cx, g0, cz, 'minecraft:stone')
    S.set(cx, g0 + 1, cz, 'minecraft:mossy_cobblestone')
    S.set(cx, g0 + 2, cz, 'minecraft:stone')
    S.set(cx, g0 + 3, cz, 'minecraft:mossy_cobblestone_wall')
    S.set(cx + 1, g0 + 1, cz, 'minecraft:mossy_cobblestone_slab[type=bottom]')
    # fallen log along x where the ground is level
    lz = cz + 3
    for x in range(cx - 3, cx + 1):
        if S.ground(x, lz) == g0:
            S.set(x, g0 + 1, lz, 'minecraft:dark_oak_log[axis=x]')
    S.set(cx - 1, g0 + 2, lz, 'minecraft:moss_carpet')
    for (x, z) in ((cx - 2, cz - 1), (cx + 2, cz + 1), (cx + 1, cz + 4), (cx - 3, cz + 1)):
        g = S.ground(x, z)
        if g == g0 and is_air(S.at(x, g + 1, z)):
            S.set(x, g + 1, z, 'minecraft:fern')
    S.meta = dict(anchor=(cx, g0 + 1, cz), title='Quiet glade with a standing stone (Hinata pin, unlabeled)', door=None,
                  walk=[(cx + 2, cz), (cx, cz + 1), (cx - 2, cz + 1)])
    return S


# ------------------------------------------------------------------------------------------------ Treyni's grove
def treyni_grove():
    """Dryad grove: one broad oak with flowering-azalea leaves in a moss clearing (r 6), ringed by azalea and
    flowering-azalea bushes, a few flowers. Only trees inside r 7 are felled; the forest round it stays."""
    S = Site('treyni_grove', 300, 450, 340, 490, 66, 100, seed=15)
    cx, cz = 320, 470
    S.fell(cx, cz, 7, why='grove clearing')
    g0 = S.ground(cx, cz)
    for x in range(cx - 8, cx + 9):
        for z in range(cz - 8, cz + 9):
            d = math.hypot(x - cx - 0.5, z - cz - 0.5)
            g = S.ground(x, z)
            if d <= 6.5:
                S.column(x, z, g0, pick(S, [('minecraft:moss_block', 6), ('minecraft:grass_block', 3), ('minecraft:rooted_dirt', 1)]) if g == g0 else 'minecraft:moss_block', clear_h=4)
            elif d <= 8 and S.rng.random() < 0.35:
                surface_mix(S, x, z, [('minecraft:moss_block', 1)])
    # trunk 2 x 2, 9 high, root flares, four branches
    for x in (cx, cx + 1):
        for z in (cz, cz + 1):
            S.set(x, g0, z, 'minecraft:rooted_dirt')
            for y in range(g0 + 1, g0 + 10):
                S.set(x, y, z, 'minecraft:oak_wood' if y == g0 + 1 else 'minecraft:oak_log[axis=y]')
    for (x, z, ax) in ((cx - 1, cz, 'x'), (cx + 2, cz + 1, 'x'), (cx + 1, cz - 1, 'z'), (cx, cz + 2, 'z')):
        S.set(x, g0 + 1, z, f'minecraft:oak_log[axis={ax}]')
    for (dx, dz, ax) in ((-1, 0, 'x'), (-2, 0, 'x'), (2, 1, 'x'), (3, 1, 'x'), (1, -1, 'z'), (1, -2, 'z'), (0, 2, 'z'), (0, 3, 'z')):
        S.set(cx + dx, g0 + 8 if abs(dx) + abs(dz) == 1 or (dx, dz) in ((2, 1), (1, -1), (0, 2), (-1, 0)) else g0 + 9, cz + dz, f'minecraft:oak_log[axis={ax}]')
    # canopy: flattened ellipsoid, oak + flowering azalea leaves (persistent)
    ccx, ccz, ccy = cx + 0.5, cz + 0.5, g0 + 11
    for x in range(cx - 6, cx + 8):
        for z in range(cz - 6, cz + 8):
            for y in range(g0 + 8, g0 + 15):
                e = ((x - ccx) / 5.6) ** 2 + ((z - ccz) / 5.6) ** 2 + ((y - ccy) / 3.2) ** 2
                if e <= 1 and is_air(S.at(x, y, z)) and not (e > 0.8 and S.rng.random() < 0.35):
                    S.set(x, y, z, pick(S, [('minecraft:oak_leaves[persistent=true]', 5),
                                            ('minecraft:flowering_azalea_leaves[persistent=true]', 4),
                                            ('minecraft:azalea_leaves[persistent=true]', 1)]))
    # ring of bushes at r 5
    for k in range(10):
        a = k * math.pi / 5
        x, z = round(cx + 0.5 + 5.2 * math.cos(a)), round(cz + 0.5 + 5.2 * math.sin(a))
        S.set(x, g0, z, 'minecraft:moss_block')
        S.set(x, g0 + 1, z, 'minecraft:flowering_azalea' if k % 2 == 0 else 'minecraft:azalea')
    for (x, z, b) in ((cx - 2, cz - 3, 'minecraft:lily_of_the_valley'), (cx + 3, cz + 3, 'minecraft:allium'),
                      (cx - 3, cz + 2, 'minecraft:lily_of_the_valley'), (cx + 3, cz - 2, 'minecraft:pink_petals[flower_amount=3,facing=north]'),
                      (cx - 1, cz + 4, 'minecraft:pink_petals[flower_amount=2,facing=east]'), (cx + 4, cz, 'minecraft:fern')):
        if is_air(S.at(x, g0 + 1, z)):
            S.set(x, g0 + 1, z, b)
    S.meta = dict(anchor=(cx, g0 + 1, cz), title="Treyni's grove: dryad oak in a moss clearing", door=None,
                  walk=[(cx + 4, cz - 3), (cx - 3, cz - 3), (cx - 2, cz + 3)])
    return S


# ------------------------------------------------------------------------------------------------ El Dorado volcano
def el_dorado_volcano():
    """Stone cairn with a lantern post at the end of el_dorado_volcanic_way, on the terrace 2 below the trail end; a
    step down from the trail, a basalt bench facing south over the lowlands, tuff/basalt ground round it. No lava,
    no smoke (the volcano's activity is not sourced)."""
    S = Site('el_dorado_volcano', -4468, 3376, -4434, 3406, 196, 232, seed=16)
    cx, cz = -4454, 3389
    g0 = S.ground(cx, cz)                         # 203 terrace
    soil = [('minecraft:tuff', 3), ('minecraft:basalt[axis=y]', 2), ('minecraft:smooth_basalt', 2), ('minecraft:blackstone', 1)]
    for x in range(cx - 4, cx + 5):
        for z in range(cz - 4, cz + 8):
            if math.hypot(x - cx, z - cz - 1) <= 4.6 and S.rng.random() < 0.55:
                surface_mix(S, x, z, soil, only=('stone', 'gravel', 'calcite', 'andesite', 'diorite', 'granite', 'coal_ore', 'iron_ore', 'dirt'))
    cairn = [('minecraft:blackstone', 3), ('minecraft:basalt[axis=y]', 3), ('minecraft:tuff', 2), ('minecraft:cobbled_deepslate', 2)]
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            S.column(cx + dx, cz + dz, g0, 'minecraft:tuff', clear_h=1)
            S.set(cx + dx, g0 + 1, cz + dz, pick(S, cairn))
            if dx == 0 or dz == 0:
                S.set(cx + dx, g0 + 2, cz + dz, pick(S, cairn))
    S.set(cx, g0 + 3, cz, 'minecraft:polished_basalt[axis=y]')
    S.set(cx, g0 + 4, cz, 'minecraft:polished_basalt[axis=y]')
    S.set(cx, g0 + 5, cz, 'minecraft:blackstone_wall')
    S.set(cx, g0 + 6, cz, 'minecraft:lantern[hanging=false]')
    S.set(cx + 1, g0 + 3, cz, sign('minecraft:dark_oak_wall_sign[facing=east]', ['Volcanic Way', '- trail end -', 'El Dorado:', 'back down W']))
    # step from the trail end (205) down to the terrace (203) at x -4451..-4450, z 3392
    for x in (-4451, -4450):
        S.column(x, 3392, g0 + 1, 'minecraft:polished_blackstone_bricks', clear_h=3)
        S.set(x, g0 + 2, 3392, 'minecraft:polished_blackstone_stairs[facing=north,half=bottom]')
        S.set(x, g0 + 1, 3393, 'minecraft:polished_blackstone_stairs[facing=north,half=bottom]')
    # bench facing south
    for x in (-4453, -4452):
        if S.ground(x, 3394) == g0:
            S.set(x, g0 + 1, 3394, 'minecraft:polished_blackstone_stairs[facing=north,half=bottom]')
    S.meta = dict(anchor=(cx, g0 + 1, cz), title='Cairn at the end of the Volcanic Way', door=None,
                  walk=[(-4450, 3390), (-4450, 3392), (-4450, 3394), (-4452, 3392)])
    return S


SITE_FUNCS = dict(arrival=arrival, outcast_road=outcast_road, spirit_gate=spirit_gate, shizu_spawn=shizu_spawn,
                  treyni_grove=treyni_grove, el_dorado_volcano=el_dorado_volcano)

if __name__ == '__main__':
    for name in sys.argv[1:]:
        S = SITE_FUNCS[name]()
        prog, o = S.save()
        pickle.dump(S.meta, open(HERE + f'{name}_meta.pkl', 'wb'))
        from collections import Counter
        c = Counter(base(v) for v in S.E.values())
        print(name, 'edits', len(S.E), 'origin', o, 'size', prog['size'], c.most_common(6), S.notes[:3], len(S.notes))
