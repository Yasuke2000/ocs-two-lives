import sys, numpy as np
sys.path.insert(0,'world/build/programs/lore_west')
import lib
# coarse: terrain tiles, sandy columns histogram per 100x100 cell
res={}
for (x1,z1,x2,z2) in [(-6700,-2000,-3330,-1201),(-6700,401,-3330,2000),(-6700,-1200,-6001,400)]:
    d=lib.fetch(x1,z1,x2,z2,"terrain")
    S=np.isin(d['b'],['minecraft:sand','minecraft:red_sand'])
    for zi in range(0,S.shape[0],100):
        for xi in range(0,S.shape[1],100):
            n=int(S[zi:zi+100,xi:xi+100].sum())
            if n>200: res[(x1+xi,z1+zi)]=n
import json; json.dump([[k[0],k[1],v] for k,v in res.items()],open("world/build/programs/lore_west/scan.json","w"))
