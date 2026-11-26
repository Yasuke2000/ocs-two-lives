import sys, json, glob, math, collections, random
sys.path.insert(0,'C:/ttl/r2-src/tools/forge');sys.path.insert(1,'C:/ttl/r2-src/tools')
import numpy as np, mcp_server
R=json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))['roads']
roads={r['id']:np.array([p[:2] for p in r['points']],float) for r in R}
TARGET=['tempest_dwargon','tempest_blumund']
ROAD={'minecraft:dirt_path','minecraft:coarse_dirt','minecraft:cobblestone','minecraft:gravel'}
boxes=[(-47,-59,47,35)]
for f in glob.glob('C:/ttl/r2-src/world/build/receipts/*.json'):
    try: d=json.load(open(f))
    except Exception: continue
    bp=d.get('boxes_placed')
    if isinstance(bp,list):
        for b in bp:
            if isinstance(b,dict) and 'from' in b and 'to' in b: boxes.append((b['from'][0],b['from'][2],b['to'][0],b['to'][2]))
M=3
def inbox(x,z): return any(a-M<=x<=c+M and b-M<=z<=d+M for a,b,c,d in boxes)
def dseg(pts,X,Z):
    best=np.full(X.shape,1e9)
    for a,b in zip(pts,pts[1:]):
        d=b-a;l=d@d
        t=np.clip(((X-a[0])*d[0]+(Z-a[1])*d[1])/l,0,1) if l>0 else 0*X
        best=np.minimum(best,np.hypot(X-(a[0]+t*d[0]),Z-(a[1]+t*d[1])))
    return best
rng=random.Random(5)
out={}
for rid in TARGET:
    pts=roads[rid]; others=[v for k,v in roads.items() if k!=rid]
    endz=pts[-1][1]
    tiles=set((int(math.floor(p[0]/128)),int(math.floor(p[1]/128))) for p in pts)
    for dx in(-1,0,1):
        for dz in(-1,0,1): pass
    changes=[]
    for (tx,tz) in sorted(tiles):
        x1,z1=tx*128-4,tz*128-4;x2,z2=x1+135,z1+135
        d=mcp_server._bridge().get("region",x1=x1,y1=40,z1=z1,x2=x2,y2=260,z2=z2,mode="heightmap",surface="terrain",load=True)
        blocks=[]
        for c,v in d["blocks_rle"]: blocks.extend([v]*c)
        W,L=d['size'];P=d['block_palette']
        Hh=np.array(d['heights']).reshape(L,W);B=np.array(P,object)[np.array(blocks)].reshape(L,W)
        X,Z=np.meshgrid(np.arange(x1,x1+W),np.arange(z1,z1+L))
        near=dseg(pts,X.astype(float),Z.astype(float))
        isroad=np.vectorize(lambda s:s in ROAD)(B)
        oth=np.full(X.shape,1e9)
        for o in others:
            if o[:,0].min()-10<x2 and o[:,0].max()+10>x1 and o[:,1].min()-10<z2 and o[:,1].max()+10>z1:
                oth=np.minimum(oth,dseg(o,X.astype(float),Z.astype(float)))
        cand=isroad&(near>1.5)&(near<=2.75)&(oth>6)
        for iz,ix in zip(*np.nonzero(cand)):
            x,z=int(X[iz,ix]),int(Z[iz,ix])
            if inbox(x,z) or (rid=='tempest_dwargon' and z<=-1276) : continue
            # natural ground: mode of non-road cells 4-7 off the line within the tile
            cnt=collections.Counter()
            for jz in range(max(0,iz-7),min(L,iz+8)):
                for jx in range(max(0,ix-7),min(W,ix+8)):
                    if 3.5<near[jz,jx]<=7.5 and not isroad[jz,jx] and B[jz,jx] not in('minecraft:water',) and 'log' not in B[jz,jx] and 'plank' not in B[jz,jx] and 'slab' not in B[jz,jx] and 'fence' not in B[jz,jx]:
                        cnt[B[jz,jx]]+=1
            nat=cnt.most_common(1)[0][0] if cnt else 'minecraft:grass_block'
            changes.append((x,int(Hh[iz,ix]),z,nat))
        # centre line cobblestone -> dirt_path / coarse_dirt (60%)
        cc=isroad&(near<=0.9)&(B=='minecraft:cobblestone')
        for iz,ix in zip(*np.nonzero(cc)):
            x,z=int(X[iz,ix]),int(Z[iz,ix])
            if inbox(x,z) or (rid=='tempest_dwargon' and z<=-1276) or oth[iz,ix]<=6: continue
            if rng.random()<0.6: changes.append((x,int(Hh[iz,ix]),z,'minecraft:dirt_path' if rng.random()<0.7 else 'minecraft:coarse_dirt'))
    out[rid]=changes
    print(rid,len(changes),collections.Counter(c[3] for c in changes).most_common(5))
json.dump(out,open('changes_after.json','w'))
# programs: tiles of 128
plan=[]
for rid,ch in out.items():
    by=collections.defaultdict(list)
    for c in ch: by[(c[0]//128,c[2]//128)].append(c)
    for (tx,tz),cs in sorted(by.items()):
        xs=[c[0] for c in cs];ys=[c[1] for c in cs];zs=[c[2] for c in cs]
        o=[min(xs),min(ys),min(zs)]
        ops=[{"op":"set","at":[c[0]-o[0],c[1]-o[1],c[2]-o[2]],"block":c[3]} for c in cs]
        prog={"name":f"{rid}_{tx}_{tz}","size":[max(xs)-o[0]+1,max(ys)-o[1]+1,max(zs)-o[2]+1],"ops":ops}
        fn=f"chk_{rid}_{tx}_{tz}.json".replace('-','m');open(fn,'w').write(json.dumps(prog))
        plan.append({"name":prog['name'],"file":fn,"origin":o,"ops":len(ops)})
json.dump(plan,open('plan_chk.json','w'),indent=1);print(len(plan),'programs')
