import numpy as np, json, sys
from terr import load
from PIL import Image
def render(names, X0,Z0,X1,Z1, out, marks=(), lines=(), scale=1):
    H,B=load(names,X0,Z0,X1,Z1)
    W=np.vectorize(lambda s: s.startswith('minecraft:water'))(B)
    P=np.vectorize(lambda s: s in ('minecraft:dirt_path','minecraft:coarse_dirt','minecraft:gravel','minecraft:cobblestone_slab'))(B)
    NB=np.vectorize(lambda s: not (s.startswith('minecraft:') and any(k in s for k in ('grass_block','water','stone','dirt','sand','gravel','clay','andesite','diorite','granite','seagrass','mud','moss','podzol','snow','ice','tuff','calcite','terracotta','ore'))))(B)
    img=np.zeros(H.shape+(3,),np.uint8)
    g=np.clip((H-55)*4,0,255).astype(np.uint8)
    img[...,0]=g;img[...,1]=np.clip(g+40,0,255);img[...,2]=g//2
    img[W]=[40,80,200]; img[NB]=[150,60,150]; img[P]=[230,200,120]
    d=json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))
    for r in d['roads']:
        for q in r['points']:
            x,z=int(q[0]),int(q[1])
            if X0<=x<=X1 and Z0<=z<=Z1: img[z-Z0,x-X0]=[255,60,60]
    for pts,c in lines:
        for x,z in pts:
            x,z=int(round(x)),int(round(z))
            if X0<=x<=X1 and Z0<=z<=Z1: img[z-Z0,x-X0]=c
    for (x,z,c) in marks:
        if X0<=x<=X1 and Z0<=z<=Z1: img[max(0,z-Z0-3):z-Z0+4, max(0,x-X0-3):x-X0+4]=c
    im=Image.fromarray(img)
    if scale!=1: im=im.resize((im.width*scale,im.height*scale),Image.NEAREST)
    im.save(out); return H,B
