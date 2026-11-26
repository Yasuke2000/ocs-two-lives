import sys, pickle, numpy as np
from PIL import Image, ImageDraw
COL={'minecraft:grass_block':(96,150,60),'minecraft:sand':(230,215,150),'minecraft:red_sand':(190,100,50),'minecraft:water':(50,90,190),
 'minecraft:stone':(130,130,130),'minecraft:dirt_path':(150,110,60),'minecraft:sandstone':(210,190,130),'minecraft:coarse_dirt':(120,85,55),
 'minecraft:gravel':(150,145,140),'minecraft:dirt':(110,80,50),'minecraft:cactus':(20,100,20),'minecraft:terracotta':(160,90,65),
 'minecraft:red_terracotta':(150,60,45),'minecraft:orange_terracotta':(190,100,50),'minecraft:brown_terracotta':(110,75,55),'minecraft:light_gray_terracotta':(150,125,115),
 'minecraft:yellow_terracotta':(190,150,60),'minecraft:white_terracotta':(200,170,150),'minecraft:lava':(255,100,0),'minecraft:andesite':(140,140,140)}
def render(path, T, scale=1, box=None, title=None, W_=None):
    h,b=T['h'],T['b']
    L,Wd=h.shape
    img=np.zeros((L,Wd,3),np.uint8)
    cache={}
    for name in set(b.ravel()):
        cache[name]=COL.get(name,(200,0,200) if name else (0,0,0))
    flat=b.ravel(); out=np.array([cache[n] for n in flat],np.uint8).reshape(L,Wd,3)
    hh=h.astype(float); west=np.roll(hh,1,1); north=np.roll(hh,1,0)
    sh=np.clip(1+0.06*((hh-west)+(hh-north)),0.7,1.3)[...,None]
    out=np.clip(out*sh,0,255).astype(np.uint8)
    im=Image.fromarray(out)
    if scale!=1: im=im.resize((Wd//scale,L//scale),Image.NEAREST)
    if box:
        dr=ImageDraw.Draw(im)
        for (x1,z1,x2,z2,c) in box:
            dr.rectangle([(x1-T['x0'])//scale,(z1-T['z0'])//scale,(x2-T['x0'])//scale,(z2-T['z0'])//scale],outline=c)
    im.save(path)
if __name__=='__main__':
    d=pickle.load(open(f'world/build/programs/lore_west/{sys.argv[1]}.pkl','rb'))
    boxes=[(-4700,-1100,-3650,-330,(255,0,0)),(-3650,-1000,-3330,-450,(255,160,0)),(-6000,-1200,-4700,400,(0,255,255))]
    render(f'world/build/refs/lore_west/{sys.argv[1]}_overview.png',d['T'],2,boxes)
