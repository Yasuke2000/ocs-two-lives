"""laura_inn: convert Row B house 1 of the quarter (iberian_medium_house_4, origin (1322,75,1373), 12 x 11 x 14, the
house nearest the plaza: East Street / Arena Street corner) into the inn "The Golden Fang" (owner Yasuke, 26/11/2026).

Conversion, not a rebuild: the footprint, the outer walls, the roofs, the tower and the upper floor stay as Towns and
Towers made them (palette already swapped by gen.py). Ground floor: the partition walls between the four small rooms
come out (their y 78 lintels stay) -> one taproom with a corner hearth, two tables with benches, a window table, a bar
counter with kegs, bottles and mugs and a back bar; the passage mouth on the porch and the porch chair become wall.
Upper floor: the two bedrooms are the guest rooms (beds recoloured to the palace's yellow / orange, a guest barrel and a
lantern). Outside: a hanging inn sign at the door with a lantern, a name sign towards Arena Street, a chimney.

Reads the live capture inn_before.npz (inn_read.py), checks every replaced cell holds what this script expects, and
writes inn_plan.pkl {edits, structs, npc, notes, boxes} for apply.py / verify.py (same format as plan.pkl).
    python world/build/programs/laura_quarter/inn_gen.py
"""
import sys
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *  # noqa

D = np.load(HERE + 'inn_before.npz', allow_pickle=True)
A, Y0, X0, Z0, PAL = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(p) for p in D['pal']]


def live(x, y, z):
    return PAL[A[y - Y0, z - Z0, x - X0]]


def sm(st, **p):
    if not p:
        return 'minecraft:' + st
    return 'minecraft:' + st + '[' + ','.join(f'{k}={v}' for k, v in sorted(p.items())) + ']'


AIR = 'minecraft:air'
WALL = 'minecraft:smooth_sandstone'
PLANKS = 'minecraft:dark_oak_planks'
BRICKS = 'minecraft:bricks'
E = {}          # (x, y, z) -> state
EXPECT = {}     # (x, y, z) -> block name the live cell must hold (sanity check against a wrong coordinate)


def put(x, y, z, s, was=None):
    E[(x, y, z)] = s
    if was:
        EXPECT[(x, y, z)] = was


def stairs(facing, half='bottom'):
    return sm('dark_oak_stairs', facing=facing, half=half, shape='straight', waterlogged='false')


def table(x, z):
    put(x, 76, z, sm('dark_oak_fence', east='false', north='false', south='false', west='false', waterlogged='false'))
    put(x, 77, z, sm('dark_oak_pressure_plate', powered='false'))


def barrel(x, y, z, facing='up'):
    put(x, y, z, sm('barrel', facing=facing, open='false'))


def mugs(x, y, z, n=3):
    put(x, y, z, sm('brown_candle', candles=n, lit='false', waterlogged='false'))


WATER_BOTTLE = '{Slot:%db,id:"minecraft:potion",count:1,components:{"minecraft:potion_contents":{potion:"minecraft:water"}}}'
BOTTLES = (sm('brewing_stand', has_bottle_0='true', has_bottle_1='true', has_bottle_2='true')
           + '{Items:[' + ','.join(WATER_BOTTLE % i for i in range(3)) + ']}')
LANTERN = sm('lantern', hanging='false', waterlogged='false')


def text(lines):
    return "{messages:[" + ",".join("'\"%s\"'" % t for t in lines) + "],color:\"black\",has_glowing_text:0b}"


NAME = 'The Golden Fang'

# ------------------------------------------------------------------ ground floor: partitions out (y 76..77), lintels stay
for x, z, was in [(1324, 1379, 'dark_oak_door'), (1325, 1379, 'smooth_sandstone'), (1326, 1379, 'smooth_sandstone'),
                  (1327, 1378, 'smooth_sandstone'), (1327, 1379, 'smooth_sandstone'), (1327, 1380, 'dark_oak_door'),
                  (1326, 1381, 'smooth_sandstone'), (1327, 1381, 'smooth_sandstone'),
                  (1328, 1382, 'smooth_sandstone'), (1328, 1383, 'smooth_sandstone')]:
    for y in (76, 77):
        put(x, y, z, AIR, was)
# the old furniture of the four rooms (beds, chests, chairs, desk, bookshelf, candle)
for (x, y, z), was in {(1327, 76, 1382): 'blue_bed', (1327, 76, 1383): 'blue_bed', (1326, 76, 1383): 'chest',
                       (1324, 76, 1380): 'dark_oak_wall_sign', (1330, 76, 1380): 'dark_oak_wall_sign',
                       (1331, 76, 1380): 'dark_oak_stairs', (1330, 76, 1381): 'dark_oak_stairs',
                       (1331, 76, 1381): 'dark_oak_stairs', (1331, 77, 1381): 'candle',
                       (1329, 76, 1384): 'dark_oak_slab', (1330, 76, 1384): 'bookshelf'}.items():
    put(x, y, z, AIR, was)
# one plank floor (the removed walls stood on the terracotta plinth)
for x, z in [(1324, 1379), (1325, 1379), (1326, 1379), (1327, 1378), (1327, 1379), (1327, 1380), (1325, 1380), (1326, 1380),
             (1326, 1381), (1327, 1381), (1328, 1383)]:
    put(x, 75, z, PLANKS, 'terracotta')

# ------------------------------------------------------------------ porch side: the passage mouth and the porch chair -> wall
put(1323, 76, 1380, WALL)
put(1323, 77, 1380, WALL)
for y, was in ((76, 'dark_oak_stairs'), (77, None), (78, None)):
    put(1324, y, 1381, WALL, was)
put(1324, 76, 1382, AIR, 'dark_oak_wall_sign')          # the porch chair's armrest

# ------------------------------------------------------------------ corner hearth (west end of the old passage) + chimney
put(1324, 76, 1380, sm('campfire', facing='east', lit='true', signal_fire='false', waterlogged='false'))
put(1324, 77, 1380, BRICKS)                               # hood
put(1324, 78, 1380, BRICKS, 'brick_slab')                 # chimney through the porch roof
put(1324, 79, 1380, sm('brick_wall', east='none', north='none', south='none', west='none', up='true', waterlogged='false'))

# ------------------------------------------------------------------ taproom furniture
# room A (x 1324..1326, z 1376..1378): long table of two, benches both sides, keg and amphora by the north wall, banner
table(1325, 1377)
table(1325, 1378)
put(1324, 76, 1377, stairs('west'))
put(1324, 76, 1378, stairs('west'))
put(1326, 76, 1377, stairs('east'))
put(1326, 76, 1378, stairs('east'))
barrel(1324, 76, 1376)
mugs(1324, 77, 1376, 2)
put(1326, 76, 1376, sm('decorated_pot', cracked='false', facing='south', waterlogged='false'))
put(1325, 77, 1376, sm('yellow_wall_banner', facing='south'))
# room B: window table by the east wall with two chairs (the stair up to the guest rooms and the chest under it stay)
put(1331, 76, 1380, sm('dark_oak_slab', type='top', waterlogged='false'))
put(1331, 77, 1380, LANTERN)
put(1330, 76, 1380, stairs('west'))
put(1331, 76, 1381, stairs('south'))
# bar counter along z 1382 (x 1327..1330: the old bed, wall, door and wall), customers on z 1381
barrel(1327, 76, 1382)
put(1328, 76, 1382, sm('stripped_dark_oak_log', axis='x'), 'smooth_sandstone')
put(1329, 76, 1382, sm('stripped_dark_oak_log', axis='x'), 'dark_oak_door')
put(1329, 77, 1382, AIR, 'dark_oak_door')
put(1330, 76, 1382, sm('barrel', facing='up', open='false'), 'smooth_sandstone')
put(1330, 77, 1382, LANTERN, 'smooth_sandstone')
put(1328, 77, 1382, BOTTLES)
mugs(1327, 77, 1382, 3)
put(1329, 77, 1382, sm('brown_candle', candles=2, lit='false', waterlogged='false'), 'dark_oak_door')
# back bar: walkway z 1383 (x 1326..1328) to the keeper at (1329, 1383); kegs in the south recess and round the keeper
for x in (1327, 1328):                                     # recess in the double south wall (z 1385 stays)
    barrel(x, 76, 1384, 'north')
    barrel(x, 77, 1384, 'north')
    EXPECT[(x, 76, 1384)] = EXPECT[(x, 77, 1384)] = 'smooth_sandstone'
barrel(1329, 76, 1384)
put(1329, 77, 1384, BOTTLES)
barrel(1330, 76, 1384, 'north')
EXPECT[(1330, 77, 1384)] = 'lantern'                        # the lantern on the old bookshelf stays on the keg
barrel(1330, 76, 1383, 'west')
barrel(1330, 77, 1383, 'west')

# ------------------------------------------------------------------ guest rooms upstairs (y 79): beds in the palace colours
for (x, z), was in {(1330, 1381): 'cyan_bed', (1331, 1381): 'cyan_bed'}.items():
    s = live(x, 79, z)
    put(x, 79, z, s.replace('cyan_bed', 'yellow_bed'), was)
for (x, z), was in {(1326, 1383): 'light_blue_bed', (1327, 1383): 'light_blue_bed'}.items():
    s = live(x, 79, z)
    put(x, 79, z, s.replace('light_blue_bed', 'orange_bed'), was)
barrel(1329, 79, 1381)
EXPECT[(1329, 79, 1381)] = 'scaffolding'
put(1327, 79, 1382, LANTERN, None)                          # tower room

# ------------------------------------------------------------------ outside: hanging inn sign at the door, lantern, name sign
SIGN_LINES = ['- Inn -', 'The Golden', 'Fang', 'beds - ale']
put(1324, 78, 1382, sm('dark_oak_wall_hanging_sign', facing='west', waterlogged='false')
    + '{front_text:' + text(SIGN_LINES) + ',back_text:' + text(SIGN_LINES) + ',is_waxed:1b}')
put(1324, 79, 1381, LANTERN)
put(1325, 77, 1374, sm('dark_oak_wall_sign', facing='north', waterlogged='false')
    + '{front_text:' + text(['The Golden Fang', 'inn and taproom', 'beds upstairs', 'door: porch side']) + ',is_waxed:1b}')

# ------------------------------------------------------------------ sanity: every replaced cell holds what we expect
bad = []
for k, nm in EXPECT.items():
    cur = live(*k).split('[')[0].replace('minecraft:', '')
    if cur != nm:
        bad.append((k, nm, cur))
for k, s in E.items():
    if k not in EXPECT:
        cur = live(*k)
        if cur.split('[')[0] not in (AIR, 'minecraft:cave_air') and k[1] in (76, 77) and cur.split('[')[0] != s.split('[')[0]:
            # furniture placed where something stands: only allowed over the listed cells
            bad.append((k, 'air (unlisted)', cur))
if bad:
    for b in bad:
        print('UNEXPECTED', b)
    sys.exit('live cells differ from the plan: not writing inn_plan.pkl')

edits = {k: v for k, v in E.items() if live(*k) != v.split('{')[0] or '{' in v}
cells = dict(edits)
NPC = {'innkeeper': [1329, 76, 1383], 'taproom': [1326, 76, 1380], 'inn_door_outside': [1324, 76, 1382]}
plan = dict(edits=edits,
            structs=[dict(name='inn: ' + NAME + ' (Row B house 1, iberian_medium_house_4)', origin=[1322, 75, 1373],
                          size=[12, 11, 14], cells=cells)],
            npc=NPC, name=NAME, sign=SIGN_LINES,
            boxes=dict(inn=[1322, 1373, 1333, 1386]),
            notes=[f'{len(edits)} cells', 'innkeeper (1329, ground 75, 1383) facing north behind the counter'])
save_pkl(plan, 'inn_plan.pkl')
xs = [k[0] for k in edits]; ys = [k[1] for k in edits]; zs = [k[2] for k in edits]
print(len(edits), 'cells, box x', min(xs), max(xs), 'y', min(ys), max(ys), 'z', min(zs), max(zs))
