import json, math, numpy as np
from terr import load
from astar import *
X0,Z0,X1,Z1=1900,600,2600,1300
H,B=load(['a1','a2','a3','a4'],X0,Z0,X1,Z1)
nm,water,log,nonnat=masks(B)
ban=dilate(nonnat,3)|dilate(log,1)
ban &= ~np.isin(nm,['dirt_path'])
ban[1199-Z0:1205-Z0+1, 2153-X0:2168-X0+1]=True   # jetty, cairn, sign
ban[:2,:]=ban[-2:,:]=True; ban[:,:2]=ban[:,-2:]=True
nearw=dilate(water,2)&~water
R=json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))
road=[r for r in R['roads'] if r['id']=='milim_river_road'][0]['points']
goals=set()
for q in road:
    for dx in range(-2,3):
        for dz in range(-2,3):
            x,z=int(round(q[0]))+dx,int(round(q[1]))+dz
            if X0<=x<=X1 and Z0<=z<=Z1 and nm[z-Z0,x-X0]=='dirt_path' and not ban[z-Z0,x-X0]: goals.add((x,z))
print('goal cells',len(goals))
S=(2161,1197); ban[S[1]-Z0,S[0]-X0]=False
p=dijkstra_to(H,ban,water,S,goals,X0,Z0,wcost=60,nearw=nearw)
json.dump(p,open('ameld_route_raw.json','w'))
L=sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(p,p[1:]))
wc=[q for q in p if water[q[1]-Z0,q[0]-X0]]
print('end',p[-1],'cells',len(p),'length',round(L),'water cells',len(wc),wc[:20])
from render import render
render(['a1','a2','a3','a4'],X0,Z0,X1,Z1,'ameld_route.png',lines=[(p,(255,0,0))])
