"""Write world/build/receipts/elmine_world_tree.json from plan.pkl, state.json (job ids), verify_tree.json (1:1),
scan_live.json (floating/doors) and plan_info.json; mark receipts/elmine.json SUPERSEDED.
python world/build/programs/elmine_world_tree/make_receipt.py"""
import json, math, pickle
from collections import Counter
from lv import *

p = pickle.load(open(HERE + 'plan_final.pkl', 'rb'))
E, info = p['edits'], p['info']
st = json.load(open(HERE + 'state.json'))
jobs = st['jobs']['tree']
ver = json.load(open(HERE + 'verify_tree.json'))
scan = json.load(open(HERE + 'scan_live.json'))
fd = json.load(open(HERE + 'float_diff.json'))
CX, CZ = info['centre']
TOPS = info['tops']


def tr(y):            # gen.trunk_r (profile written for a T4 top at y 106, shifted to the built T4 top)
    y = y - (TOPS[3] - 106)
    if y <= 106:
        return 22.0
    if y <= 118:
        return 16 + 6 * ((118 - y) / 12) ** 2
    if y <= 165:
        return 16 - 5 * (y - 118) / 47
    if y <= 185:
        return 11 - 2.5 * (y - 165) / 20
    return max(2.5, 8.5 - 6 * (y - 185) / 21)


def seg(px, pz, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        t = max(0, min(1, ((px - ax) * vx + (pz - az) * vz) / ((vx * vx + vz * vz) or 1e-9)))
        best = min(best, math.hypot(px - ax - t * vx, pz - az - t * vz))
    return best


groups = {'tree': [], 'lake': [], 'elmine_tree_path': [], 'elmine_east_path': [], 'elmine_west_path': []}
for (x, y, z), s in E.items():
    if s.startswith('minecraft:water') or (y <= 77 and z < 1537 and -1510 < x < -1415 and 'diorite_wall' in s):
        groups['lake'].append((x, y, z)); continue
    if math.hypot(x - CX, z - CZ) <= 92:
        groups['tree'].append((x, y, z)); continue
    d = {k: seg(x + 0.5, z + 0.5, v) for k, v in info['paths'].items()}
    k = min(d, key=d.get)
    if d[k] <= 5:
        groups[k].append((x, y, z))
    else:
        groups['tree'].append((x, y, z))


def bbox(c):
    xs = [q[0] for q in c]; ys = [q[1] for q in c]; zs = [q[2] for q in c]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


WHAT = {
    'tree': 'Divine Tree of Elmine: 4 stacked rock terraces (tops y 85/95/104/112, organic outlines, flared moss/calcite '
            'cliffs) with ring paths, stairs, 16 buildings and lantern posts; fluted twisting trunk (11 root ribs, white/pale '
            'wood mix) from T4 to y ~206, 9 boughs + 18 forks + 4 leaders, persistent-leaf canopy (column-built, no sealed '
            'voids) to y 242; 13 roots draping over the cliffs and arching over the paths; shrine chamber in the trunk foot',
    'lake': 'lake in front of the tree (real water, surface y 75, depth 2-5, sand/gravel/clay bed, banks checked) with the '
            'quartz bridge of elmine_tree_path, diorite railings, lanterns and quartz piers',
    'elmine_tree_path': '3-wide quartz/calcite path: road hub (-1456,1489) -> bridge -> north grand stair foot (-1478,1527)',
    'elmine_east_path': '3-wide path: east stair foot (-1400,1596) -> ulgracia_south_road (-1358,1586)',
    'elmine_west_path': '3-wide path: west stair foot (-1558,1606) -> sainte_malukshure_trail (-1570,1600)',
}
boxes = []
for k in ('tree', 'lake', 'elmine_tree_path', 'elmine_east_path', 'elmine_west_path'):
    if groups[k]:
        a, b = bbox(groups[k])
        boxes.append({'what': WHAT[k], 'from': a, 'to': b, 'cells': len(groups[k])})
cnt = Counter(s.split('[')[0].replace('minecraft:', '') for s in E.values())
leaves = sum(v for k, v in cnt.items() if k.endswith('_leaves'))
woodn = sum(cnt[k] for k in ('stripped_birch_wood', 'birch_wood', 'bone_block', 'mushroom_stem'))
job_ids = [j['id'] for k, j in sorted(jobs.items(), key=lambda kv: kv[1]['id'])] + [st['jobs']['edge_restore']['id'], st['jobs']['stray_fix']['id']]
houses = [{'template': n, 'terrace': t, 'origin': o} for n, t, o in info['houses']]
rec = {
    'id': 'elmine_world_tree',
    'title': 'Elmine - the Divine Tree capital of the Sorcerous Dynasty of Sarion (anime look, owner reference image)',
    'status': 'BUILT-interpretation',
    'date': '25/11/2026',
    'anchor_xyz': [CX, TOPS[3] + 1, CZ],
    'anchor_note': 'trunk centre on the top terrace (T4 walk y 113); design/data/anchors.toml elmine stays at the plate '
                   'anchor (-1456,76,1588), 37 blocks north-east, in front of the lake (no anchor move, no generated data change)',
    'requested_by': 'Yasuke (owner), reference screenshot: colossal world tree, pale twisting root trunk, rounded bright-green '
                    'canopy, roots over stacked flat rock terraces with greenery and small structures, lake in front, plains',
    'dimensions': {
        'trunk_centre': [CX, CZ],
        'ground_y': 75, 'terrace_tops_y': TOPS, 'terrace_base_radius': info['terrace_radius_base'],
        'trunk_width_y113_flare': round(2 * tr(113)), 'trunk_width_y118': round(2 * tr(118)), 'trunk_width_y124': round(2 * tr(124)),
        'trunk_width_y171': round(2 * tr(171)), 'trunk_top_leader_y': 206,
        'canopy_y': [info['canopy_bottom'], info['canopy_top']], 'canopy_span_x_z': [info['canopy_span_x'], info['canopy_span_z']],
        'total_height_above_ground': info['canopy_top'] - 75,
    },
    'counts': {'cells_changed': len(E), 'leaves': leaves, 'trunk_root_bough_wood': woodn, 'terrace_stone': cnt['stone'],
               'water': cnt['water'], 'lights': info['lights'], 'lights_from_light_check': info['lights_added_by_check'],
               'houses_and_pavilions': len(houses), 'roots': len(info['roots']), 'vines': info['vines'],
               'blocks': dict(cnt.most_common(30))},
    'boxes_placed': boxes,
    'job_ids': job_ids,
    'job_label': 'elmine_world_tree tree <tile>; follow-ups: edge_restore (617 forest leaves at the snapshot edge put '
                 'back: the model had cut them as strays only because their trees stand outside the box), stray_fix (25 '
                 'leaves of cut trees near the hub)',
    'reused_structures': {
        'towns_and_towers_1.13.11': {
            'what': 'birch_forest_romanian + flower_forest_japanese village houses (extracted to programs/elmine_world_tree/'
                    'templates, gitignored; jigsaws -> final_state; entities dropped); elven material swap (our '
                    'interpretation): dark oak/spruce/mangrove -> birch, deepslate/cobble -> stone bricks, deepslate tile/brick '
                    'and Romanian birch roofs -> prismarine bricks (Sarion teal caps)',
            'placed': [h for h in houses if h['template'].startswith('tt_')]},
        'own_kit_elmine_pavilions': {
            'what': 'the white quartz pavilions with prismarine caps of the old Elmine precinct (programs/elmine/precinct.json), '
                    're-placed on terraces T2/T3', 'placed': [h for h in houses if h['template'].startswith('elmine_')]},
        'checked_not_used': 'Tensura 2.0.1.5 structures (C:/ttl/tensura-structures: goblin/dwarf/lizardman/orc villages, '
                            'ruins, nests, ancient_forest/labyrinth trees: no elven or world-tree piece; the ancient-forest '
                            'trees are 1/10 of the scale needed); other Towns and Towers sets (Iberian/Mediterranean stone, '
                            'Swedish/Tudor/Rustic timber, mushroom fantasy) do not read as elven',
    },
    'roots': info['roots'],
    'stairs': [{k: v for k, v in s.items()} for s in info['stairs']],
    'paths': info['paths'],
    'shrine_chamber': info['chamber'],
    'sources': [
        {'url': 'https://tensura.fandom.com/wiki/Sorcerous_Dynasty_of_Sarion',
         'what': 'Fan wiki (summarising the LN/WN; the page itself answers HTTP 402 to fetches, read via search snippets): the '
                 'capital Elmine Sarion is built into the gigantic Divine Tree; Sarion = 13 kingdoms under Emperor Elmesia, '
                 'founded after the old elven kingdom fell ~2000 years ago'},
        {'url': 'https://myanimelist.net/character/245731',
         'what': 'Elmesia El-Ru Sarion, Emperor of the Sorcerous Dynasty of Sarion (first anime appearance season 3, later '
                 'than episode 10)'},
        {'url': 'https://www.ten-sura.com/map', 'what': 'Official world guide (via sites.tsv): Sarion exists, magic kingdom'},
        {'url': 'owner reference screenshot (anime still, 25/11/2026)', 'what': 'the look: pale twisting root trunk, '
                 'round green canopy, roots over stacked flat rock terraces, small structures, lake in front'},
    ],
    'literal': 'Canon (fan wiki summary of the novels): the elven capital Elmine Sarion is built into the gigantic Divine '
               'Tree. The owner reference image fixes the look (white root trunk, green dome canopy, rock terraces, lake).',
    'interpretation': 'Our interpretation: scale (161 blocks above the plate, canopy 138 x 134), the four terraces, the '
                      'building set and its teal roofs, the shrine chamber, the lake and bridge, the paths. The era is just '
                      'after the Kijin naming (anime ep. 10): an existing, peaceful capital; no Elmesia, no alliance, no '
                      'later-story events, no NPCs. The capital is shown by its Divine Tree and terrace town only, not a '
                      'full city of thousands.',
    'transfer_1to1': f"{ver['all_edits']['percent']:.2f} % of {ver['all_edits']['defined']} cells (verify.py on a live "
                     f"capture, {ver['all_edits']['exact']} exact + {ver['all_edits']['adjusted']} adjusted by the game); "
                     f"{len(ver['structures'])} buildings min {ver['structures_min']:.2f} %",
    'checks': {
        'floating': (f"wide live capture x -1612..-1300, y 36..250, z 1452..1748, 26-connected ground flood fill, before/after "
                     f"(float_diff.py): {fd['new']} floating cells caused by this build -> 0 floating; {fd['pre_existing']} "
                     f"pre-existing floating forest leaves in the wide box (old road clears of the import, box edges) "
                     f"are not ours, {fd['pre_existing'] - fd['after']} of them removed with the clear"),
        'leaves': 'persistent=true everywhere; canopy columns run from a lumpy top down to an underside capped at 12 '
                  'below it (no sealed voids); every leaf 26-connected to the boughs (the flood fill above includes them)',
        'doors': f"{scan['doors']} doors, {len(scan['doors_blocked'])} blocked on both sides",
        'walk': 'BFS from the road hub (-1456,1489) over standable cells (step +1 / drop 3): shrine chamber, all 16 '
                'building doors/pavilions, the east and west path ends reached (check_model.py on the live capture)',
        'water': '4,837 lake cells; no lake cell has air beside it or below it (the two hits of the scan are a pre-existing '
                 'cave aquifer at (-1492,67,1623) / (-1404,63,1526), untouched); bridge railings stand on the deck',
        'light': 'block-light model: every spawnable floor under the canopy has block light >= 1 (lantern posts, standing '
                 f"lanterns, hanging lanterns on chains, {info['lights_added_by_check']} lights added by the check incl. "
                 'shroomlights set into bough/root tops and path cells); shrine lit by 5 lanterns; dark spawnable cells left: '
                 f"{info['dark_spawnable_left']}",
        'protected_and_neighbours': 'nothing written in the Blade Bear Cave protect box (-1634..-1615, z 1710..1745) or '
                                    'within 100 blocks of it; Root Culvert (-1305,1811) and Trembling Bridge House '
                                    '(-1085,1577) untouched (outside the edit box x -1568..-1333, z 1485..1705); road and '
                                    'trail surfaces (southern_royal_road/fulbrosia_stair hub, ulgracia_south_road, '
                                    'sainte_malukshure_trail) kept: no repaving within 4 blocks of their centre lines',
    },
    'undo': 'bridge undo of the 27 job ids, newest first (each job snapshots what it changed); full pre-build capture '
            'programs/elmine_world_tree/before_blocks.npz (local, gitignored)',
    'before_capture': 'world/build/programs/elmine_world_tree/before_blocks.npz (x -1580..-1330, y 42..250, z 1480..1720)',
    'replaces': 'receipts/elmine.json (the r24 tree precinct: ring wall, quartz paths, small tree, 4 pavilions; all inside '
                'the terraces now; its pavilions re-placed as kit)',
    'programs': ['world/build/programs/elmine_world_tree/gen.py', 'world/build/programs/elmine_world_tree/kit.py',
                 'world/build/programs/elmine_world_tree/apply.py', 'world/build/programs/elmine_world_tree/verify.py',
                 'world/build/programs/elmine_world_tree/scan_live.py', 'world/build/programs/elmine_world_tree/check_model.py',
                 'world/build/programs/source_sync/elmine_tree.py'],
    'bluemap': {'server': 'http://localhost:8101',
                'look_at': {'trunk door + shrine': [CX, TOPS[3] + 1, CZ - 24], 'lake bridge': [-1466, 77, 1515],
                            'canopy top': [CX, info['canopy_top'], CZ]},
                'screenshot_view': 'free camera over the north shore of the lake, about (-1440, 100, 1452), looking '
                                   'south-south-west at the trunk (-1478, 150, 1618): lake in the foreground, terraces and '
                                   'roots, trunk, dome canopy',
                'url': 'http://localhost:8101/#tensura:-1470:120:1560:260:3.0:1.25:0:0:perspective',
                'render': 'bluemap force-update tensura -1478 1618 200 (25/11/2026)'},
}
json.dump(rec, open('world/build/receipts/elmine_world_tree.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
old = json.load(open('world/build/receipts/elmine.json', encoding='utf-8'))
old['status'] = 'SUPERSEDED'
old['superseded_by'] = {'date': '25/11/2026', 'receipt': 'receipts/elmine_world_tree.json',
                        'what': 'the precinct (ring wall, quartz cross paths, small tree, pavilions) lies under / was cleared '
                                'for the Divine Tree terraces; its four pavilions are re-placed as kit on T2/T3; the old quartz '
                                'path is replaced by elmine_tree_path'}
json.dump(old, open('world/build/receipts/elmine.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('boxes', [(b['from'], b['to'], b['cells']) for b in boxes])
print('jobs', len(job_ids), 'leaves', leaves, 'wood', woodn)
