"""print a surface grid round a site: symbol per column (path #, grass ., stone s, log L, leaves l, water ~, other ?) and
height relative to the anchor's ground as a second char. python grid.py <site> [r]"""
import sys; sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/f4_anchors')
from f4 import *
site = sys.argv[1]; r = int(sys.argv[2]) if len(sys.argv) > 2 else 15
x, y, z = SITES[site]
hm = heightmap(x - r, z - r, x + r, z + r, 'terrain'); hw = heightmap(x - r, z - r, x + r, z + r, 'world')
save_pkl((hm, hw), f'{site}_hm.pkl')
g = hm['h'][r, r]
def sym(b, w):
    if b is None: return ' '
    if 'water' in b: return '~'
    if 'path' in b: return '#'
    if 'grass_block' in b or 'podzol' in b or 'moss' in b: return 'l' if w else '.'
    if 'stone' in b or 'tuff' in b or 'basalt' in b or 'andesite' in b or 'calcite' in b: return 's'
    if 'gravel' in b: return 'g'
    if 'coarse' in b or 'dirt' in b: return 'c'
    if 'log' in b or 'wood' in b or 'mushroom' in b: return 'L'
    return '?'
print('ground', g, 'cols x', x - r, '..', x + r)
for i in range(2 * r + 1):
    row = ''
    for j in range(2 * r + 1):
        d = hm['h'][i, j] - g
        canopy = hw['h'][i, j] > hm['h'][i, j] + 2
        row += sym(hm['b'][i, j], canopy) + ('+' if d > 9 else '-' if d < -9 else str(abs(d)) if d >= 0 else 'abcdefghi'[abs(d) - 1])
    print(f"{z - r + i:5d} {row}")
