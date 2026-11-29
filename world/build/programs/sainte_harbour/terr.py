import json, numpy as np
X0,Z0,X1,Z1=-2440,1430,-1440,1730
W,L=X1-X0+1,Z1-Z0+1
H=np.zeros((L,W),np.int16); WATER=np.zeros((L,W),bool); LOG=np.zeros((L,W),bool); BLK=np.empty((L,W),object)
for n in 'ABCD':
    T=json.load(open(f'hm_rt{n}.json')); fx,fz=T['from']; w,l=T['size']; P=T['palette']
    h=np.array(T['heights'],np.int16).reshape(l,w); b=np.array(T['blocks']).reshape(l,w)
    names=np.array(P,object)[b]
    H[fz-Z0:fz-Z0+l,fx-X0:fx-X0+w]=h
    BLK[fz-Z0:fz-Z0+l,fx-X0:fx-X0+w]=names
WATER=(BLK=='minecraft:water')
LOG=np.vectorize(lambda s:('log' in s or 'wood' in s))(BLK)
def g(x,z): return int(H[z-Z0,x-X0])
