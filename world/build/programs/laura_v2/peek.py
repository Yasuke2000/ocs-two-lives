import sys
from lv import *
hm = load_pkl('before_site.pkl'); H = hm['h']; x0, z0 = hm['x0'], hm['z0']
a = [int(v) for v in sys.argv[1:]] if len(sys.argv) > 1 else [1200, 1470, 1000, 1470, 10]
xa, xb, za, zb, st = a
xs = list(range(xa, xb, st))
print('z/x  ' + ' '.join(f'{x % 1000:3d}' for x in xs))
for z in range(za, zb, st):
    print(f'{z:4d} ' + ' '.join(f'{H[z - z0, x - x0]:3d}' for x in xs))
