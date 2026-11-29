import pickle, numpy as np, sys
from collections import Counter
import sys; sys.argv=[sys.argv[0],"before.pkl"]+sys.argv[1:]
exec(open("anal.py").read().split("st=np.array")[0])
st=np.array([not nat(s) for s in pal])[a]
W=np.array([base(s)=="water" for s in pal])[a]
AIR=np.array([base(s) in("air","cave_air") for s in pal])[a]
PLANT=np.array([base(s) in ("seagrass","tall_seagrass","kelp","kelp_plant","lily_pad") for s in pal])[a]
X=range(1272,1316); Z=range(74,104)
def col(x,z):
    i,k=x-ox,z-oz
    ys=[y for y in range(a.shape[1]) if W[i,y,k] or (PLANT[i,y,k])]
    wt = max(ys)+oy if ys else None
    # bed: highest solid natural below water top
    bed=None
    for y in range(a.shape[1]-1,-1,-1):
        s=pal[a[i,y,k]]; b=base(s)
        if st[i,y,k] or W[i,y,k] or AIR[i,y,k] or PLANT[i,y,k]: continue
        bed=(y+oy,b); break
    return wt,bed
print("   x:"+"".join(f"{x%100:3d}" for x in X))
for z in Z:
    row=[]
    for x in X:
        wt,bed=col(x,z); s=st[x-ox,:,z-oz].any()
        row.append(("*" if s else " ")+(f"{bed[0]-60:2d}" if bed else "--"))
    print(f"{z:4d} "+"".join(row))
print("water tops", Counter(col(x,z)[0] for x in X for z in Z))
beds=Counter(); 
for x in X:
  for z in Z:
    if not st[x-ox,:,z-oz].any():
      wt,bed=col(x,z)
      if bed: beds[bed[1]]+=1
print("bed materials (non-structure cols)",beds)
