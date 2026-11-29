import sys, collections
sys.path.insert(0,'C:/ttl/r2-src/tools/forge');sys.path.insert(1,'C:/ttl/r2-src/tools')
import mcp_server, client
x1,y1,z1,x2,y2,z2=-2472,55,1634,-2384,78,1676
r=mcp_server._bridge().get("region",x1=x1,y1=y1,z1=z1,x2=x2,y2=y2,z2=z2,mode="blocks")
B={(x+x1,y+y1,z+z1):s for (x,y,z),s in client.decode_blocks(r).blocks.items()}
def name(s): return s.split('[')[0][10:]
PASS=('air','short_grass','tall_grass','fern','lantern','dandelion','poppy','cornflower','azure_bluet','oxeye_daisy','pink_tulip','red_tulip','white_tulip','orange_tulip','allium','blue_orchid','sunflower','lilac','rose_bush','peony','vine','spruce_pressure_plate','snow','large_fern','cobweb','bed')
def passable(s):
    n=name(s); 
    return n in PASS or n.endswith('_door') or n.endswith('_carpet') or n.endswith('_bed') or n=='ladder' or n.endswith('pressure_plate') or n=='brown_mushroom' or n=='red_mushroom'
def top(s):
    n=name(s)
    if 'slab' in n and 'type=bottom' in s: return 0.5
    if n.endswith('_fence') or n.endswith('_wall') or n.endswith('_fence_gate'): return 99
    if n in('water','lava','kelp','seagrass','tall_seagrass'): return -1
    if n=='dirt_path': return 1.0
    if n.endswith('leaves'): return 1.0
    return 1.0
def support(x,y,z):
    s=B.get((x,y,z),'minecraft:air'); return s
def stand(x,z):
    """candidate standing levels in column: list of float surfaces"""
    out=[]
    for y in range(y1+1,y2-3):
        below=B.get((x,y-1,z)); f=B.get((x,y,z)); h=B.get((x,y+1,z)); h2=B.get((x,y+2,z))
        if below is None: continue
        # case full block below, feet cell passable (or bottom slab) 
        if not passable(below) and top(below)==1.0 and name(below) not in('water',) and passable(f) and passable(h) and name(f)!='water':
            out.append((float(y),y))
        if 'slab' in name(below) and 'type=bottom' in below and passable(f) and passable(h):
            out.append((y-0.5,y))
        if name(below)=='water' : pass
    return out
st={}
def getst(x,z):
    if (x,z) not in st: st[(x,z)]=stand(x,z)
    return st[(x,z)]
def bfs(start,goals):
    sx,sz=start
    cand=getst(sx,sz); 
    if not cand: return None
    q=collections.deque([(sx,sz,cand[0][0])]);seen={(sx,sz,cand[0][0])}
    reach=set()
    while q:
        x,z,s=q.popleft(); reach.add((x,z))
        for dx,dz in((1,0),(-1,0),(0,1),(0,-1)):
            nx,nz=x+dx,z+dz
            if not(x1<=nx<=x2 and z1<=nz<=z2): continue
            for s2,_ in getst(nx,nz):
                if -4<=s2-s<=1.0001 and (nx,nz,s2) not in seen:
                    seen.add((nx,nz,s2)); q.append((nx,nz,s2))
    return reach
start=(-2406,1637)
R=bfs(start,None)
print('reachable columns',len(R))
goals={'pier end':(-2467,1651),'wharf':(-2433,1651),'office door out':(-2421,1649),'netshed':(-2412,1649),'wh1 door out':(-2398,1649),'wh2 door out':(-2421,1654),'house2 out':(-2399,1654),'house3 out':(-2391,1654),'house4 out':(-2403,1667),'mole mid':(-2430,1667),'lighthouse door out':(-2439,1667),'boat1 deck':(-2458,1647),'boat2 deck':(-2451,1655)}
for k,(x,z) in goals.items(): print(k,(x,z) in R)
# interior reach: inside houses
ins={'office in':(-2421,1646),'wh1 in':(-2398,1645),'wh2 in':(-2421,1658),'house2 in':(-2400,1658),'house4 in':(-2400,1666),'lighthouse in':(-2443,1667)}
for k,(x,z) in ins.items(): print(k,(x,z) in R)
def col(x,z): return [(y,name(B.get((x,y,z),'minecraft:air'))) for y in range(60,72) if name(B.get((x,y,z),'minecraft:air'))!='air']
for p in [(-2421,1649),(-2421,1648),(-2421,1650),(-2459,1649),(-2459,1648),(-2459,1647),(-2403,1667),(-2403,1666),(-2402,1667),(-2402,1668)]:
    print(p,col(*p), (p in R))
