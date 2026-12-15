import sys,math,random,collections
sys.path.insert(0,'C:/ttl/scratch/build-tools/b4')
from glib import *
A='minecraft:air'
nm=lambda s:s.split('[')[0].split(':')[-1]
mc=lambda s:s if ':' in s.split('[')[0] else 'minecraft:'+s
SOFT=('short_grass','tall_grass','fern','large_fern','dandelion','poppy','sapling','petals','vine','tulip','bluet','daisy','cornflower','orchid','allium','lily','brown_mushroom','red_mushroom','seagrass','kelp','sugar_cane','dead_bush','cobweb','peony','rose_bush','lilac','sunflower','torchflower','hipokute','baffledil','moss_carpet','azalea','sweet_berry_bush','bamboo','glow_lichen','melon','pumpkin','bush')
def soft(s):
    n=nm(s)
    if n in('air','cave_air','snow'): return True
    if n=='carved_pumpkin': return False
    if n.endswith(('_block','_stem')) : return False
    return any(k in n for k in SOFT) and not n.endswith(('_log','_leaves'))
def tree(s):
    n=nm(s); return n.endswith(('_leaves','_log','_wood','mushroom_block','mushroom_stem')) 
class W:
    def __init__(s,name):
        s.name=name; s.cap,s.bes=load(name); s.ed={}; s.nbt={}; s.lock=set()
        a=list(zip(*s.cap)); s.box=(min(a[0]),min(a[1]),min(a[2]),max(a[0]),max(a[1]),max(a[2])); s._g={}
        s.keep=set()
    def get(s,x,y,z): p=(x,y,z); return s.ed.get(p,s.cap.get(p,A))
    def set(s,x,y,z,b,be=None,force=False):
        p=(x,y,z)
        if p not in s.cap: raise KeyError(f'outside capture {p} {b}')
        if p in s.lock and not force: return False
        s.ed[p]=mc(b)
        if be is not None: s.nbt[p]=be
        else: s.nbt.pop(p,None)
        return True
    def g0(s,x,z):
        """natural ground of the capture (water = its bed), cached"""
        if (x,z) in s._g: return s._g[(x,z)]
        for y in range(s.box[4],s.box[1]-1,-1):
            b=s.cap[(x,y,z)]
            if not soft(b) and not tree(b) and nm(b) not in('water','bubble_column'): break
        s._g[(x,z)]=y; return y
    def ground(s,x,z,top=None):
        for y in range(top or s.box[4],s.box[1]-1,-1):
            b=s.get(x,y,z)
            if not soft(b) and not tree(b) and nm(b) not in('water','bubble_column'): return y
        return s.box[1]
    def wl(s,x,z):
        g=s.ground(x,z); y=g
        while nm(s.get(x,y+1,z)) in('water','seagrass','tall_seagrass','kelp','kelp_plant'): y+=1
        return y if y>g else None
def hm(w,x1,z1,x2,z2,logs=True):
    vals=[w.ground(x,z) for x in range(x1,x2+1) for z in range(z1,z2+1)]; b=sorted(vals)[len(vals)//50]
    print('base',b,'(0) ; ~ deep water, number under water shown as lower letters: s = 1 deep, w = 2 deep; T log; # path; a.. = 10+')
    print(' '*6+''.join(str(abs(x)//100%10) if x%10==0 else ' ' for x in range(x1,x2+1))); print(' '*6+''.join(str(abs(x)//10%10) if x%10==0 else ' ' for x in range(x1,x2+1))); print(' '*6+''.join(str(abs(x)%10) for x in range(x1,x2+1)))
    for z in range(z1,z2+1):
        r=''
        for x in range(x1,x2+1):
            y=w.ground(x,z); wl=w.wl(x,z); d=y-b
            c='-' if d<0 else str(d) if d<10 else chr(87+d) if d<36 else '+'
            if wl is not None: c={1:'s',2:'w'}.get(wl-y,'~')
            elif nm(w.get(x,y,z))=='dirt_path': c='#'
            elif logs and any(nm(w.get(x,y+k,z)).endswith('_log') for k in(1,2)): c='T'
            elif nm(w.get(x,y,z)) not in('grass_block','dirt','podzol','coarse_dirt','sand','gravel'): c={'stone':'o','clay':'c'}.get(nm(w.get(x,y,z)),'?')
            r+=c
        print(f'{z:5d} '+r)
