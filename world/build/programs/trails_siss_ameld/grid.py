import sys, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/review")
import scan
x1,z1,x2,z2,y1,y2=map(int,sys.argv[1:7])
v=scan.Vol(x1,y1,z1,x2,y2,z2)
def top(x,z):
    for y in range(y2,y1-1,-1):
        s=v.at(x,y,z); b=scan.base(s)
        if b=='water': return '~~~~'
        if b not in scan.NONSOLID and not scan.passable(b) or b.endswith('_slab'):
            t=y+(0.5 if b.endswith('_slab') and 'type=bottom' in s else 1)
            tag={'dirt_path':'p','coarse_dirt':'c','gravel':'g','cobblestone_slab':'s','oak_slab':'o','grass_block':'.','stripped_oak_log':'|','dirt':'d'}.get(b,'?')
            return f"{t:4.1f}"[:4].rstrip('0').rstrip('.').rjust(3)+tag
    return '   -'
print('      '+''.join(f"{x%1000:4d}" for x in range(x1,x2+1)))
for z in range(z1,z2+1):
    print(f"{z:5d} "+''.join(top(x,z) for x in range(x1,x2+1)))
