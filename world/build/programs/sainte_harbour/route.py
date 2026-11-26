import sys, heapq, json, math
sys.path.insert(0,'.')
from terr import *
import numpy as np
S=(-1458,1484); E=(-2406,1637)
# forbidden: elmine boxes +3
FB=[(-1513,1557,-1427,1643),(-1475,1485,-1451,1579),(-2441,1594,-2410,1636)]
ban=np.zeros((L,W),bool)
for a,b,c,d in FB: ban[b-Z0:d-Z0+1,a-X0:c-X0+1]=True
Hf=H.astype(float)
gy,gx=np.gradient(Hf); G=np.hypot(gx,gy)
PM=np.full_like(Hf,-999)
for dz in range(-5,6):
    for dx in range(-5,6):
        PM=np.maximum(PM,np.roll(np.roll(Hf,dz,0),dx,1))
PIT=np.clip(PM-Hf-2,0,12)
def cost(x,z,dh,d):
    i,j=z-Z0,x-X0
    c=d*(1+0.8*G[i,j]) + 3.0*abs(dh)**1.6
    if WATER[i,j]: c+=10*d
    if LOG[i,j]: c+=4
    c+=d*2.0*PIT[i,j]
    return c
def astar(S,E):
    sx,sz=S;ex,ez=E
    openq=[(0,0,sx,sz)];best={(sx,sz):0};prev={}
    while openq:
        f,gc,x,z=heapq.heappop(openq)
        if (x,z)==(ex,ez): break
        if gc>best[(x,z)]: continue
        for dx in (-1,0,1):
            for dz in (-1,0,1):
                if dx==0 and dz==0: continue
                nx,nz=x+dx,z+dz
                if not(X0<=nx<=X1 and Z0<=nz<=Z1) or ban[nz-Z0,nx-X0]: continue
                dh=int(H[nz-Z0,nx-X0])-int(H[z-Z0,x-X0]); 
                if abs(dh)>3: continue
                d=math.hypot(dx,dz)
                ng=gc+cost(nx,nz,dh,d)
                if ng<best.get((nx,nz),1e18):
                    best[(nx,nz)]=ng;prev[(nx,nz)]=(x,z)
                    h=math.hypot(nx-ex,nz-ez)*1.0
                    heapq.heappush(openq,(ng+h,ng,nx,nz))
    p=[(ex,ez)]
    while p[-1]!=(sx,sz): p.append(prev[p[-1]])
    return p[::-1]
if __name__=='__main__':
    p=astar(S,E)
    json.dump(p,open('route_raw.json','w'))
    print(len(p), sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(p,p[1:])))
    wat=sum(WATER[z-Z0,x-X0] for x,z in p); print('water cells',wat)
    print([ (x,z,g(x,z)) for x,z in p[::60]])
