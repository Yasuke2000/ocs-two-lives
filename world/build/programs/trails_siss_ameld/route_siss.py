import json, math, numpy as np, pickle
from terr import load
from astar import *
X0,Z0,X1,Z1=1000,-350,1900,400
H,B=load(['s1','s2','s3','s4','e1','e2'],X0,Z0,X1,Z1)
nm,water,log,nonnat=masks(B)
ban=dilate(nonnat,3)|dilate(log,1)
def box(a,b,c,d,m=0): ban[b-Z0-m:d-Z0+m+1, a-X0-m:c-X0+m+1]=True
for a,b,c,d in [(1052,246,1123,288),(1067,289,1123,331),(1124,255,1153,288)]: box(a,b,c,d,2)  # lizardmen village
box(1102,-232,1108,-222)            # landing sign + lookout post
# existing trails are fine to walk on: unban dirt_path
ban &= ~np.isin(nm,['dirt_path'])
ban[-222-Z0:-220-Z0+1, 1100-X0:1112-X0+1]=False  # jetty foot and bank east of the sign
ban[-232-Z0:-222-Z0+1, 1102-X0:1108-X0+1]=True
ban[:2,:]=ban[-2:,:]=True; ban[:,:2]=ban[:,-2:]=True
nearw=dilate(water,2)&~water
S=(1105,-221)
c=[(x,z) for x in range(1118,1140) for z in range(326,345) if nm[z-Z0,x-X0]=='dirt_path' and not ban[z-Z0,x-X0]]
E=min(c,key=lambda q:(q[0]-1124)**2+(q[1]-332)**2); print('E',E)
for p in (S,E): ban[p[1]-Z0,p[0]-X0]=False
print('S',H[S[1]-Z0,S[0]-X0],nm[S[1]-Z0,S[0]-X0],'E',H[E[1]-Z0,E[0]-X0],nm[E[1]-Z0,E[0]-X0])
p=astar(H,ban,water,S,E,X0,Z0,wcost=60,nearw=nearw)
json.dump(p,open('siss_route_raw.json','w'))
L=sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(p,p[1:]))
wc=[q for q in p if water[q[1]-Z0,q[0]-X0]]
print('cells',len(p),'length',round(L),'water cells',len(wc),wc[:20])
from render import render
render(['s1','s2','s3','s4','e1','e2'],X0,Z0,X1,Z1,'siss_route.png',lines=[(p,(255,0,0))])
