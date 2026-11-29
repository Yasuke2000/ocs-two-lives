"""Pass 3 look: top-down render of the world surface (trees visible) for a box, plus floating-leaf check.
python look3.py x1 z1 x2 z2 name [scale] [check]"""
import sys, collections
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west')
import lib, render
from PIL import Image
x1, z1, x2, z2 = map(int, sys.argv[1:5]); name = sys.argv[5]; sc = int(sys.argv[6]) if len(sys.argv) > 6 else 1
W = lib.fetch(x1, z1, x2, z2, 'world')
EXTRA = {'leaves': (40, 90, 30), 'log': (90, 60, 30), 'short_grass': (110, 160, 70), 'tall_grass': (110, 160, 70), 'dead_bush': (140, 110, 60),
         'dandelion': (230, 220, 40), 'poppy': (220, 40, 40)}
for n in set(W['b'].ravel()):
    if n and n not in render.COL:
        for k, v in EXTRA.items():
            if k in n:
                render.COL[n] = v
render.render(f'world/build/refs/lore_west/{name}.png', W, sc)
print(collections.Counter(W['b'].ravel()).most_common(12))
if len(sys.argv) > 7:
    import gen3_read as R
