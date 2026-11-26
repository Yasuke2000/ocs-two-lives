"""step 2: programs/laura_v2/palace.json = programs/laura/palace.json + the two review roof fixes as set ops
(converted from the old origin (1462,60,1508)). Compiles it and caches the cells (palace_cells.pkl)."""
import json, sys
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
from lv import *
import program
OLD = (1462, 60, 1508)
p = json.load(open('world/build/programs/laura/palace.json'))
p['name'] = 'laura_v2_palace'
n0 = len(p['ops'])
for f in ('fix_laura_roof_gap', 'fix_laura_wing_posts', 'fixes/review_fix_cleanup_region_east_south_31_32'):
    q = json.load(open(f'world/build/programs/_review/{f}.json'))
    off = [q['origin'][i] - OLD[i] for i in range(3)]
    for o in q['ops']:
        assert o['op'] == 'set'
        p['ops'].append({'op': 'set', 'at': [o['at'][i] + off[i] for i in range(3)], 'block': o['block']})
json.dump(p, open(HERE + 'palace.json', 'w'))
bp, warn = program.compile_program(HERE + 'palace.json')
save_pkl(dict(size=bp.size, blocks=bp.blocks), 'palace_cells.pkl')
print('ops', n0, '->', len(p['ops']), 'cells', len(bp.blocks), 'warnings', len(warn), warn[:3])
