"""render the live world surface of a box: python look.py x1 z1 x2 z2 out.png [scale]"""
import os, sys
os.chdir('C:/ttl/r2-src')
sys.path.insert(0, 'world/build/programs/lubelius_v2')
from lb import heightmap, save_pkl
import subprocess
x1, z1, x2, z2 = map(int, sys.argv[1:5])
T = heightmap(x1, z1, x2, z2, 'terrain'); W = heightmap(x1, z1, x2, z2, 'world')
save_pkl(dict(T=T, W=W), '_look.pkl')
subprocess.run([sys.executable, 'world/build/programs/lubelius_v2/topview.py', *sys.argv[1:5], '../../refs/damargania_east/' + sys.argv[5],
                sys.argv[6] if len(sys.argv) > 6 else '2', '_look.pkl'])
