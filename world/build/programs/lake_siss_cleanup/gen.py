"""Remove the Iron's Spellbooks stilt house in Lake Siss and lower its terrain mound (structure beard) to the
natural lakebed. Reads before.pkl (bridge block read of x1255..1335 y45..95 z55..125), writes prog_cleanup.json."""
import sys, json, random, pickle, numpy as np
sys.argv=[sys.argv[0],"before.pkl"]
exec(open("anal.py").read().split("st=np.array")[0])
ST=np.array([not nat(s) for s in pal])[a]
X1,X2,Z1,Z2=1272,1314,74,103   # work box (house x1280..1306 z81..96 + mound ring)
SURF=65; YTOP=90
SOLID=np.array([base(s) not in ("air","cave_air","water","seagrass","tall_seagrass","kelp","kelp_plant","lily_pad") for s in pal])
def bed(x,z):
    i,k=x-ox,z-oz
    for y in range(SURF-oy,-1,-1):
        if ST[i,y,k]: continue
        if SOLID[a[i,y,k]]: return y+oy
    return None
B={(x,z):bed(x,z) for x in range(X1,X2+1) for z in range(Z1,Z2+1)}
house={(x,z) for x in range(X1,X2+1) for z in range(Z1,Z2+1) if ST[x-ox,:,z-oz].any()}
# the mound: columns whose bed is >= 57 (natural bed here is y53-56) plus every house column
low={k for k,v in B.items() if (v is None or v>=57)} | house
# exclude the natural odd pillars outside the mound rectangle (lily pads on stone stubs at the box corners)
low={k for k in low if 1276<=k[0]<=1310 and 76<=k[1]<=100}
ring=[(k,v) for k,v in B.items() if k not in low and v is not None and v<=56]
print("lower",len(low),"house cols",len(house),"ring",len(ring))
rng=random.Random(2411)
tgt={}
for (x,z) in low:
    ws=0;s=0
    for (u,w),v in ring:
        d2=(u-x)**2+(w-z)**2; wt=1/(d2**2); ws+=wt; s+=wt*v
    tgt[(x,z)]=int(round(s/ws))
print("target bed range",min(tgt.values()),max(tgt.values()))
def bedblock():
    t=rng.random()
    return "minecraft:sand" if t<0.53 else "minecraft:gravel" if t<0.84 else "minecraft:clay"
ops=[];O=(X1,min(tgt.values())-1,Z1)
def L(x,y,z): return [x-O[0],y-O[1],z-O[2]]
changes={}
for (x,z),t in tgt.items():
    i,k=x-ox,z-oz
    cur=base(pal[a[i,t-oy,k]])
    if cur not in ("sand","gravel","clay"): ops.append({"op":"set","at":L(x,t,z),"block":bedblock()})
    # dirt under a new bed top that was water/structure: make sure the bed is solid
    below=pal[a[i,t-1-oy,k]]
    if not SOLID[a[i,t-1-oy,k]] or ST[i,t-1-oy,k]: ops.append({"op":"set","at":L(x,t-1,z),"block":"minecraft:dirt"})
    ops.append({"op":"fill","from":L(x,t+1,z),"to":L(x,SURF,z),"block":"minecraft:water"})
    if rng.random()<0.12: ops.append({"op":"set","at":L(x,t+1,z),"block":"minecraft:seagrass"})
# everything of the house above the water line, and any house cell outside the lowered set
for (x,z) in house:
    i,k=x-ox,z-oz
    for y in range(oy,YTOP+1):
        if ST[i,y-oy,k]:
            if y>SURF: ops.append({"op":"clear","from":L(x,y,z),"to":L(x,y,z)})
            elif (x,z) not in tgt: ops.append({"op":"set","at":L(x,y,z),"block":"minecraft:water"})
size=[X2-X1+1,YTOP-O[1]+1,Z2-Z1+1]
prog={"name":"lake_siss_stilt_house_removal","size":size,"ops":ops}
json.dump(prog,open("prog_cleanup.json","w"))
json.dump({"origin":list(O),"size":size,"lowered":len(tgt),"house_cols":len(house),"target":{f"{k[0]},{k[1]}":v for k,v in tgt.items()}},open("plan.json","w"))
print("origin",O,"size",size,"ops",len(ops))
