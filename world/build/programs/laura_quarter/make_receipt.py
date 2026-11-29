"""laura_quarter -> world/build/receipts/laura_quarter.json (from plan.pkl, state.json, verify.json, checks_after_blocks.json
and the live capture after_blocks.npz for the NPC spots' ground y).   python world/build/programs/laura_quarter/make_receipt.py"""
import sys, json
from collections import Counter
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *
import numpy as np

plan = load_pkl('plan.pkl')
st = json.load(open(HERE + 'state.json'))
ver = json.load(open(HERE + 'verify.json'))
chk = json.load(open(HERE + 'checks_after_blocks.json'))
D = np.load(HERE + 'after_blocks.npz', allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(p) for p in D['pal']]
AIRISH = ('air', 'carpet', 'flower', 'poppy', 'dandelion', 'short_grass', 'banner', 'lantern', 'candle', 'door', 'cornflower',
          'tulip', 'daisy', 'bluet', 'potted')


def blk(x, y, z):
    return pal[A[y - y0, z - z0, x - x0]]


def free(s):
    n = s.split('[')[0].split(':')[1]
    return n == 'air' or any(k in n for k in AIRISH[1:])


def ground(x, yf, z):
    """the standing spot nearest the given feet y: (ground block y, block)"""
    for dy in (0, 1, -1, 2, -2, 3):
        y = yf + dy
        if free(blk(x, y, z)) and free(blk(x, y + 1, z)) and not free(blk(x, y - 1, z)):
            return y - 1, blk(x, y - 1, z).split('[')[0].replace('minecraft:', '')
    return None, None


def spot(name, xyz, role):
    gy, gb = ground(*xyz)
    return {'name': name, 'role': role, 'x': xyz[0], 'z': xyz[2], 'ground_y': gy, 'feet_y': None if gy is None else gy + 1,
            'stands_on': gb}


N = plan['npc']
spots = []
for s in N['market_stall_keepers']:
    spots.append(spot(f"market {s['stall']} keeper ({s['awning']} awning)", s['keeper_feet'], 'market stall keeper (behind the counter)'))
for s in N['market_stall_keepers']:
    spots.append(spot(f"market {s['stall']} customer side", s['customer_feet'], 'customer / quest giver in front of the stall'))
spots += [
    spot('plaza: fountain, north side', N['plaza_fountain'], 'plaza (town crier, quest board, meeting point)'),
    spot('plaza: fountain, south side (before the hall porch)', N['plaza_centre_south'], 'plaza'),
    spot("warriors' hall master (before the throne on the dais)", [1321, 73, 1339], "warriors' hall master"),
    spot("warriors' hall: portal (inside the great door)", N['warriors_hall_entrance'], "warriors' hall guard / greeter"),
    spot("warriors' hall: long table (west)", N['warriors_hall_table'], "warriors' hall (feast, recruits)"),
    spot('training arena: instructor at the north gate', N['training_yard_instructor'], 'training yard instructor'),
    spot('training arena: centre of the sand floor', N['training_yard_centre'], 'training yard (duels, sparring quests)'),
    spot('training arena: west stands (top tier)', [1310, 75, 1358], 'training yard spectator'),
    spot('East Street lookout (above the arena, road end)', N['east_street_lookout'], 'guard / patrol post'),
]
for h in plan['houses']:
    x1, z1, x2, z2 = h['box']
    ds = sorted([d for d in h['doors'] if d[1] == h['pad'] + 1], key=lambda d: d[0])
    if ds:
        x, y, z, f = ds[0]
        spots.append(spot(f"house {h['name']} (row {'A' if x1 < 1320 else 'B'}) on the street before the door", [x1 - 1, y, z],
                          'resident / house door'))
bad = [s['name'] for s in spots if s['ground_y'] is None]
houses = [{'name': h['name'], 'origin': h['origin'], 'size': h['size'], 'front': h['front'],
           'doors': [list(d) for d in h['doors']], 'row': 'A (west, lower terrace)' if h['origin'][0] < 1320 else 'B (east, upper terrace)'}
          for h in plan['houses']]
jobs = [j['id'] for k, j in sorted(st['jobs']['main'].items())]
ae = ver['all_edits']
cnt = Counter(s.split('[')[0].replace('minecraft:', '') for s in plan['edits'].values())
rec = {
    'id': 'laura_quarter',
    'title': "Laura's city quarter on the gate road below the palace: market plaza with fountain and six stalls, the warriors' "
             "hall, the training arena and 11 houses in the palace's sandstone / terracotta palette",
    'status': 'BUILT',
    'date': '26/11/2026',
    'requested_by': 'owner Yasuke, 25/11/2026 (rebuild the city quarter laura_v2 / laura_v3 lost: 10 houses, market plaza, '
                    "training yard, warriors' hall)",
    'anchor_xyz': [1321, 71, 1309],
    'footprint': {'x': [1302, 1341], 'z': [1299, 1466], 'note': 'west of laura_gate_road (x 1336..1344) on its southern stretch, '
                  '80-150 blocks south of the palace stair foot (1340,68,1222); the street continues as East Street from the road end '
                  '(1340,1336)'},
    'boxes_placed': [
        {'what': 'market plaza y 70 (smooth / cut sandstone paving, orange terracotta rays round the fountain): octagonal fountain '
                 '(chiseled sandstone rim, water y 71, column with a gold-capped lantern), 6 market stalls (dark oak posts, striped '
                 'wool awnings, counters, goods, lantern), 7 lantern posts, 2 banner poles, 3 acacias, 4 planters; opens onto the '
                 'gate road along its whole east side', 'from': [1305, 70, 1299], 'to': [1335, 76, 1323]},
        {'what': "warriors' hall 27 x 19 (+ porch): plinth y 70-71, smooth sandstone walls with dark oak posts, beams and window "
                 "bands, brick gable roof to y 97 (overhang 1), porch with 4 dark oak columns, open 3-wide great portal facing the "
                 "plaza, 4 doors (side doors to the West Lane / road, 2 back doors to the arena yard), inside: 2 rows of dark oak "
                 "columns, tie beams with 12 chained lanterns, yellow / orange carpet runner, 2 campfire braziers, 2 long tables "
                 "with benches, a 2-step dais with the hall master's seat, yellow banners, smithing table / anvil / grindstone",
         'from': [1307, 70, 1320], 'to': [1335, 98, 1343]},
        {'what': 'training arena 27 x 22: sand / coarse dirt / packed mud floor 15 x 15 (y 70), barrier wall, 3 tiers of '
                 'sandstone stands on the west, east and south, rim walkway y 75 level with East Street and Arena Street, north '
                 'gate from the hall yard, west tunnel gate from the West Lane, east stair gate from East Street; 5 dummies (fence, '
                 'hay bale, carved pumpkin), 3 targets on hay, 4 weapon racks, 4 banner poles, 8 lanterns',
         'from': [1308, 70, 1346], 'to': [1334, 79, 1367]},
        {'what': 'streets: West Lane x 1304..1307 (sandstone / packed mud / coarse dirt, slab steps) from the plaza to z 1456; '
                 'yard z 1343..1345 behind the hall with stairs up to East Street; East Street x 1335..1340 from the road end '
                 '(1340,74,1336) to z 1370 (y 74 -> 75, masonry wall on the east); Arena Street z 1368..1370 (stairs from the West '
                 'Lane up to y 75); Middle Walk x 1319..1321 y 75 with a parapet over the lower terrace; south stair lane z '
                 '1454..1456; sandstone terrace walls with cut sandstone courses and pilasters; lantern posts',
         'from': [1302, 61, 1299], 'to': [1341, 90, 1466]},
        {'what': '11 houses (Towns and Towers 1.13.11, palette swapped: bricks -> smooth sandstone except roof / eave bricks, '
                 'quartz bricks -> smooth sandstone, andesite -> terracotta, spruce / birch / jungle / oak -> dark oak): row A '
                 '(6, lower terrace y 64-66, doors to the West Lane) and row B (5, upper terrace y 75, doors to the Middle Walk), '
                 'flowers and acacias in the yards', 'from': [1308, 64, 1373], 'to': [1333, 86, 1450]},
    ],
    'counts': {'houses': len(houses), 'stalls': len(plan['stalls']), 'warriors_hall': 1, 'training_arena': 1, 'fountain': 1,
               'doors': chk['doors']['total'], 'cells_changed': len(plan['edits']),
               'lanterns': cnt.get('lantern', 0), 'banners': cnt.get('yellow_banner', 0) + cnt.get('yellow_wall_banner', 0),
               'dummies': 5, 'targets': 3, 'trees_planted': len(plan['trees']), 'trees_felled_logs': 128},
    'houses': houses,
    'stalls': plan['stalls'],
    'npc_quest_spots': {
        '_doc': 'for the follow-up NPC / quest registration job: x, z, ground_y = the block the NPC stands on, feet_y = ground_y + 1 '
                '(read from the live capture after the build). No inn in this quarter (houses only).',
        'spots': spots},
    'removed': {
        'laura_v3 plots': [
            {'what': 'crop field (wheat / carrots / potatoes / beetroots, water rows, oak-leaf hedge)', 'box': [1311, 1302, 1332, 1336], 'y': 70,
             'now': 'market plaza, hall porch and warriors\' hall'},
            {'what': 'orchard (oak + flowering azalea, hedge)', 'box': [1310, 1339, 1334, 1360], 'y': 69, 'now': 'hall yard and training arena'}],
        'kept': 'the laura_v3 yellow field east of the road (1347..1357, 1304..1336), the orchard by the palace (1371..1393, 1225..1250), '
                'the v3 road houses, the v2 houses and the v2 farm belt west of the West Lane',
        'trees': '128 log cells of the felled orchard / grassland trees, 1,693 leaf cells that lost their log'},
    'job_ids': jobs,
    'job_files': ['world/build/programs/laura_quarter/state.json (key jobs.main: 4 tile jobs, 48 x 48 columns)'],
    'undo': 'bridge undo of the 4 tile jobs (state.json jobs.main), any order (tiles are disjoint): that restores the laura_v3 '
            'field and orchard and the grassland exactly (each job snapshots what it changes)',
    'mods_first': {
        'checked': 'Towns and Towers 1.13.11 (kaisyn Iberian / Mediterranean, already extracted by laura_v2 into its gitignored '
                   'templates/), the v2 / v3 Laura programs',
        'reused': 'iberian_medium_house_1..6, iberian_small_house_1, 2, regular_med_large_house_1, regular_med_library_1, '
                  'regular_med_leatherworker_1 (geometry 1:1, palette swapped to the palace\'s sandstone / terracotta / dark oak)',
        'own': "the plaza, fountain, stalls, warriors' hall and arena are our program (no T&T piece at this scale in this palette; "
               'the v2 Iberian temple was 15 x 11, too small for a muster hall); no Tensura structure NBT, no Lerfing kit material'},
    'sources': [
        {'url': 'https://gcnovels.jp/reading/slime5.htm',
         'what': 'LN vol. 5 sample: 「城だけではなくその麓に広がる町並み」 the town spreads at the castle\'s foot; 「自然と調和する素朴な石造りの町並み」 '
                 'a simple stone-built town in harmony with nature; 「国民の大半が戦士」 most citizens are warriors'},
        {'url': 'owner request 25/11/2026 (Yasuke)', 'what': "rebuild the lost quarter: >= 10 houses, market plaza, training yard, warriors' hall"}],
    'interpretation': "Our interpretation: the sources only say a simple stone town at the castle's foot, and that the people are "
                      "warriors. The layout, the market, the warriors' hall (the Beast Warrior Corps' muster hall; Carrion's canon "
                      "great hall stays in the palace) and the arena, materials and every detail are ours.",
    'deviations': [
        "the quarter replaces 2 of laura_v3's 4 road plots (the field west of the road and the orchard south of it): the only "
        "flat free land on the road below the palace; the yellow field opposite and the orchard by the palace stay (owner may want "
        "the 2 plots re-planted elsewhere)",
        "the quarter starts 80 blocks south of the palace stair foot (the road between them is lined by the 8 laura_v3 houses); "
        "it is a city quarter on the road, not a ring round the palace",
        'the residential part climbs the ridge foot in 2 terraces (row A y 64-66, row B / Middle Walk y 75) with a 9-11 high '
        'sandstone terrace wall between them; the perched river on the ridge (x >= 1344) is never cut: 8-10 blocks of rock stay',
        'no inn: 11 houses; the library / leatherworker / Iberian interiors are kept as T&T made them',
        'one upper-floor balcony door (library, (1330,80,1425)) is reached by the house\'s own ladder',
        'biomes unchanged (plains); sites.json / sites.png unchanged (the quarter lies outside every site plate)'],
    'checks': {
        'transfer_percent': ae['percent'],
        'transfer_1to1': f"live capture (bridge read of x 1286..1400, z 1268..1484, y 13..150 after the jobs) vs every edited cell "
                         f"with tools/verify_build.py's compare: {ae['percent']:.2f} % of {ae['defined']} cells ({ae['exact']} exact, "
                         f"{ae['adjusted']} adjusted shapes / connections), {ae['fluids']} unexpected fluids; "
                         f"{len(ver['structures'])} structures min {ver['structures_min']:.2f} %",
        'structures_min': ver['structures_min'],
        'unexpected_changes': 0,
        'unexpected': '0 cells changed outside the edits (before / after capture of the whole box)',
        'floating_new': chk['floating']['new_cells'],
        'floating': f"26-connected flood from natural ground over the after capture: {chk['floating']['new_cells']} new floating "
                    f"cells ({chk['floating']['before_cells']} preexisting, untouched)",
        'open_water_new': chk['water']['new_open'],
        'water': 'the fountain basin is closed on every side and below; no water cell got an open side; the river and the '
                 'yellow field untouched',
        'doors': chk['doors']['total'],
        'doors_unreached': len(chk['doors']['unreached']),
        'doors_detail': f"3D walk on the live capture from the gate road (1340,71,1310): {chk['doors']['reached']} of "
                        f"{chk['doors']['total']} doors in and round the quarter reached (hall, 11 houses, the neighbouring v2 / v3 "
                        "houses; ladders climbable)",
        'npc_spots_unreached': [k for k, v in chk['spots'].items() if not v],
        'npc_spots_without_ground': bad,
        'lava_cells': chk['lava_cells'],
        'kept': 'laura_gate_road (x 1336..1344, z <= 1336), the palace, cleft, waterfall and needle peaks, the yellow field, the '
                'river ridge (x >= 1342) and all houses outside the quarter: no block changed there (edits x 1302..1341, '
                'z 1299..1466); Heaven Tower is 5,500 blocks away'},
    'source_sync': 'world/build/programs/source_sync/laura_quarter.py (called by source_sync/apply.py): exclude.png site bit '
                   'over the build boxes + 8, height.png + rugged.png over the terraces (359 px), canon_regions _doc note; '
                   'check_sync section laura_quarter',
    'programs': ['world/build/programs/laura_quarter/' + f for f in (
        'PLAN.md', 'lq.py', 'fetch.py', 'readall.py', 'analyse.py', 'gen.py', 'render_plan.py', 'checks.py', 'apply.py',
        'verify.py', 'make_sources.py', 'make_receipt.py')] + ['world/build/programs/source_sync/laura_quarter.py'],
    'before_capture': 'programs/laura_quarter/before_blocks.npz, after_blocks.npz (local)',
    'bluemap': {
        'server': 'http://localhost:8101',
        'marker': 'canon-laura-quarter at the fountain (1321,71,1309) (design/data/map_locations.json -> tools/gen_map.py -> '
                  'pack/config/bluemap/maps/tensura.conf; server copy updated, reload light)',
        'look_at': {'market plaza / fountain': [1321, 71, 1309], "warriors' hall": [1321, 85, 1333],
                    'training arena': [1321, 71, 1356], 'residential terraces': [1320, 75, 1410],
                    'from the palace down the road': [1340, 110, 1225]},
        'render': 'bluemap force-update tensura 1322 1380 130 (26/11/2026)'},
}
json.dump(rec, open('world/build/receipts/laura_quarter.json', 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('receipt written; spots', len(spots), 'without ground', bad, 'jobs', jobs)
for s in spots[:22]:
    print(' ', s['name'], s['x'], s['ground_y'], s['z'], s['stands_on'])
