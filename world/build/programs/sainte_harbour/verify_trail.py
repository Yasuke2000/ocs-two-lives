import json, math, sys
sys.path.insert(0,'.')
import numpy as np
X0,Z0,X1,Z1=-2440,1430,-1434,1730
W,L=X1-X0+1,Z1-Z0+1
H=np.zeros((L,W),int); BLK=np.empty((L,W),object)
for n in 'ABCD':
    T=json.load(open(f'hm_aft{n}.json')); fx,fz=T['from']; w,l=T['size']; P=T['palette']
    H[fz-Z0:fz-Z0+l,fx-X0:fx-X0+w]=np.array(T['heights']).reshape(l,w)
    BLK[fz-Z0:fz-Z0+l,fx-X0:fx-X0+w]=np.array(P,object)[np.array(T['blocks']).reshape(l,w)]
c=json.load(open('conn_centre.json')); c2=json.load(open('trail_centre.json'))
S=c['S']+c2['S'][22:]; e=c['e']+c2['e'][22:]
BOX=[(-1513,1557,-1427,1643),(-1475,1485,-1451,1579)]
def surf(x,z):
    h=H[z-Z0,x-X0]; b=BLK[z-Z0,x-X0]
    return h+(0.5+1 if False else 1) - (0.5 if 'slab' in b else 0), b
bad=[];prev=None;cnt={}
for i,(x,z) in enumerate(S):
    x,z=int(round(x)),int(round(z))
    if any(a<=x<=cc and bb<=z<=d for a,bb,cc,d in BOX): continue
    s,b=surf(x,z)
    cnt[b]=cnt.get(b,0)+1
    if b not in ('minecraft:dirt_path','minecraft:coarse_dirt','minecraft:gravel','minecraft:cobblestone_slab[type=bottom]') and 'slab' not in b: bad.append((i,x,z,b))
    if prev is not None and (x,z)!=prev[0] and abs(s-prev[1])>1.0001: bad.append((i,x,z,'STEP',prev[1],s))
    prev=((x,z),s)
print('samples',len(S),'problems',len(bad)); print(bad[:30]); print(cnt)
# width check: cells beside the centre
