from wlib import *
from rend import iso,sheet
OPP={'north':'south','south':'north','east':'west','west':'east'}
DV={'north':(0,-1),'south':(0,1),'east':(1,0),'west':(-1,0)}
CW={'north':'east','east':'south','south':'west','west':'north'}
def h01(x,y,z,k=0):
    v=(x*374761393+y*668265263+z*2147483647+k*1274126177)&0xffffffff; v=((v^(v>>13))*1274126177)&0xffffffff; return ((v^(v>>16))&0xffff)/65536
def pick(pal,x,y,z,k=0):
    """pal: [(weight,state)]"""
    t=h01(x,y,z,k)*sum(a for a,_ in pal)
    for a,s in pal:
        t-=a
        if t<0: return s
    return pal[-1][1]
def noise(x,z,s=5,k=0):
    fx,fz=x/s,z/s; ix,iz=math.floor(fx),math.floor(fz); u,v=fx-ix,fz-iz; u=u*u*(3-2*u); v=v*v*(3-2*v)
    g=lambda a,b:h01(a,k,b,77)
    return (g(ix,iz)*(1-u)+g(ix+1,iz)*u)*(1-v)+(g(ix,iz+1)*(1-u)+g(ix+1,iz+1)*u)*v
def stairs(m,f,half='bottom',shape='straight'): return f'{m}_stairs[facing={f},half={half},shape={shape},waterlogged=false]'
def slab(m,t='bottom'): return f'{m}_slab[type={t},waterlogged=false]'
def log(m,a='y'): return f'{m}[axis={a}]'
def fence(m='oak',**k):
    d=dict(east='false',north='false',south='false',waterlogged='false',west='false'); d.update(k); return f'{m}_fence['+','.join(f'{a}={b}' for a,b in sorted(d.items()))+']'
def wall(m,up='true',**k):
    d=dict(east='none',north='none',south='none',up=up,waterlogged='false',west='none'); d.update(k); return f'{m}_wall['+','.join(f'{a}={b}' for a,b in sorted(d.items()))+']'
def trap(m,f,half='bottom',o=False): return f'{m}_trapdoor[facing={f},half={half},open={str(o).lower()},powered=false,waterlogged=false]'
def leaves(m): return f'{m}_leaves[distance=7,persistent=true,waterlogged=false]'
TORCH='torch'
def wtorch(f): return f'wall_torch[facing={f}]'
def lantern(h=True): return f'lantern[hanging={str(h).lower()},waterlogged=false]'
def camp(f='north',lit=True): return f'campfire[facing={f},lit={str(lit).lower()},signal_fire=false,waterlogged=false]'
TH='tensura:thatch'
def tstairs(f): return stairs(TH,f)
def ladder(f): return f'ladder[facing={f},waterlogged=false]'
def barrel(f='up'): return f'barrel[facing={f},open=false]'
def items(*it): return [{'Slot':nbtw.Byte(i),'id':'minecraft:'+n if ':' not in n else n,'count':c} for i,(n,c) in enumerate(it)]
def sign_be(lines):
    import json as J
    m=[J.dumps(t) for t in (lines+['','','',''])[:4]]; e=['""']*4
    return {'id':'minecraft:sign','is_waxed':nbtw.Byte(1),'front_text':{'messages':m,'color':'black','has_glowing_text':nbtw.Byte(0)},'back_text':{'messages':e,'color':'black','has_glowing_text':nbtw.Byte(0)}}
NATTOP=('grass_block','dirt','coarse_dirt','podzol','sand','gravel','clay','rooted_dirt','mud','moss_block','dirt_path')
class V(W):
    """village build state on a capture"""
    def __init__(s,name):
        super().__init__(name); s.beds=[]; s.chests=[]; s.lights=[]; s.huts=[]
        for (x,y,z),b in s.cap.items():
            if nm(b)=='dirt_path': s.lock|={(x,y,z),(x,y+1,z),(x,y+2,z)}
        s.trees()
    # ---- trees
    def trees(s):
        s.logs={p for p,b in s.cap.items() if nm(b).endswith('_log')}; s.comp={}; s.comps=[]
        for p in s.logs:
            if p in s.comp: continue
            q=[p]; i=len(s.comps); c=[]; s.comp[p]=i
            while q:
                a=q.pop(); c.append(a)
                for dx in(-1,0,1):
                    for dy in(-1,0,1):
                        for dz in(-1,0,1):
                            n=(a[0]+dx,a[1]+dy,a[2]+dz)
                            if n in s.logs and n not in s.comp and nm(s.cap[n])==nm(s.cap[a]): s.comp[n]=i; q.append(n)
            s.comps.append(c)
        s.killed=set()
    def trunks(s):
        """per component: base cells (lowest logs)"""
        o=[]
        for i,c in enumerate(s.comps):
            m=min(p[1] for p in c); b=[p for p in c if p[1]==m]; o.append((i,min(p[0] for p in b),min(p[2] for p in b),m,len(c),nm(s.cap[c[0]])))
        return o
    def fell(s,pred):
        """remove every tree with a low log (<= 3 above ground) in pred(x,z); leaves that keep no log within 6 go too"""
        n=0
        for i,c in enumerate(s.comps):
            if i in s.killed: continue
            if any(pred(p[0],p[2]) and p[1]<=s.g0(p[0],p[2])+3 for p in c): s.killed.add(i); n+=1
        return n
    def finish_fell(s):
        dead={p for i in s.killed for p in s.comps[i]}; live=s.logs-dead
        for p in dead: s.set(*p,A,force=True)
        # leaf support by path distance through leaves, as the game counts it
        lv={p for p,b in s.cap.items() if nm(b).endswith('_leaves')}; dist={p:0 for p in live}; q=collections.deque(live)
        while q:
            p=q.popleft(); d=dist[p]
            if d>=6: continue
            for a,b,c in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                n=(p[0]+a,p[1]+b,p[2]+c)
                if n in lv and n not in dist: dist[n]=d+1; q.append(n)
        dx=[(p[0],p[2]) for p in dead]
        if not dx: return
        X1,X2=min(a for a,_ in dx)-7,max(a for a,_ in dx)+7; Z1,Z2=min(b for _,b in dx)-7,max(b for _,b in dx)+7
        # only leaves orphaned by our felling: supported before, not now
        before={p:0 for p in s.logs}; q=collections.deque(s.logs)
        while q:
            p=q.popleft(); d=before[p]
            if d>=6: continue
            for a,b,c in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                n=(p[0]+a,p[1]+b,p[2]+c)
                if n in lv and n not in before: before[n]=d+1; q.append(n)
        k=0
        for p in lv:
            if p in before and p not in dist and p not in s.ed: s.set(*p,A); k+=1
            elif p in dist and p in before and p not in s.ed and dist[p]!=before[p]:
                b=s.cap[p]; s.ed[p]=b.replace(f'distance={before[p]}',f'distance={dist[p]}')
        for p,b in s.cap.items():
            if nm(b) in('vine','bee_nest','cocoa') and p not in s.ed:
                x,y,z=p
                if X1<=x<=X2 and Z1<=z<=Z2 and not any(s.get(x+a,y,z+c)!=A and not soft(s.get(x+a,y,z+c)) for a,c in((1,0),(-1,0),(0,1),(0,-1))): s.set(*p,A)
        s.orph=k
    # ---- ground
    def clear(s,x,z,y,h=4):
        for yy in range(y+1,y+1+h):
            b=s.get(x,yy,z)
            if b!=A and soft(b): s.set(x,yy,z,A)
    def col(s,x,z,y,top=None,sub='dirt',h=8):
        """ground at exactly y"""
        g=s.ground(x,z)
        t=top or (nm(s.get(x,g,z)) if nm(s.get(x,g,z)) in NATTOP and nm(s.get(x,g,z))!='dirt_path' else 'grass_block')
        if t=='grass_block': t='grass_block[snowy=false]'
        if t=='podzol': t='podzol[snowy=false]'
        for yy in range(y+1,max(g,y)+1): s.set(x,yy,z,A)
        for yy in range(min(g,y),y): s.set(x,yy,z,sub)
        for yy in range(y-1,y-4,-1):
            b=s.get(x,yy,z)
            if soft(b) or nm(b)=='water' : s.set(x,yy,z,sub)
            elif nm(b)=='grass_block': s.set(x,yy,z,sub)
        s.set(x,y,z,t); s.clear(x,z,y,h)
    def pad(s,x1,z1,x2,z2,y,top=None,apron=1):
        for x in range(x1-apron,x2+apron+1):
            for z in range(z1-apron,z2+apron+1):
                inn=x1<=x<=x2 and z1<=z<=z2
                if inn: s.col(x,z,y,top)
                else:
                    g=s.ground(x,z)
                    if nm(s.get(x,g+1,z))=='water': continue
                    if g>y+1: s.col(x,z,y+1)
                    elif g<y-1: s.col(x,z,y-1)
    def dress(s,x,z,pal,k=0):
        """surface material only, where the ground is natural soil and free"""
        g=s.ground(x,z); b=nm(s.get(x,g,z))
        if b not in NATTOP or (x,g,z) in s.lock: return
        if nm(s.get(x,g+1,z))=='water': return
        m=pick(pal,x,g,z,k)
        if m is None: return
        u=s.get(x,g+1,z)
        if u!=A and soft(u): s.set(x,g+1,z,A); (soft(s.get(x,g+2,z)) and s.set(x,g+2,z,A))
        elif u!=A and nm(u) not in('torch',) : 
            if m=='dirt_path': m='coarse_dirt'
        s.set(x,g,z,m if m!='grass_block' else 'grass_block[snowy=false]')
    # ---- furniture
    def bed(s,x,y,z,f,m='tensura:thatch'):
        """foot at x,z ; head one step towards f"""
        d=DV[f]; s.set(x,y,z,f'{m}_bed[facing={f},occupied=false,part=foot]',be={'id':'minecraft:bed'}); s.set(x+d[0],y,z+d[1],f'{m}_bed[facing={f},occupied=false,part=head]',be={'id':'minecraft:bed'}); s.beds.append((x,y,z))
    def chest(s,x,y,z,f,*it): s.set(x,y,z,f'chest[facing={f},type=single,waterlogged=false]',be={'id':'minecraft:chest','Items':items(*it)}); s.chests.append((x,y,z))
    def barrel(s,x,y,z,f='up',*it): s.set(x,y,z,barrel(f),be={'id':'minecraft:barrel','Items':items(*it)}); s.chests.append((x,y,z))
    def banner(s,x,y,z,f,c='brown',pats=None):
        be={'id':'minecraft:banner'}
        if pats: be['patterns']=[{'color':a,'pattern':'minecraft:'+p} for a,p in pats]
        s.set(x,y,z,f'{c}_wall_banner[facing={f}]',be=be)
    def sign(s,x,y,z,rot,lines,m='oak'): s.set(x,y,z,f'{m}_sign[rotation={rot},waterlogged=false]',be=sign_be(lines))
    def campfire(s,x,y,z,f='north'): s.set(x,y,z,camp(f),be={'id':'minecraft:campfire'})
    def beam(s,x,z,F,axis,a,b,m='stripped_oak_log'):
        """tie beam one row above the wall top, a lantern under it"""
        for k in range(a+1,b): s.set(*((k,F+4,z) if axis=='x' else (x,F+4,k)),log(m,axis))
        s.set(x,F+3,z,lantern())
    def seat(s,x,z,b):
        g=s.ground(x,z); nm(s.get(x,g,z))=='dirt_path' and s.set(x,g,z,'coarse_dirt'); s.set(x,g+1,z,b)
    def post_torch(s,x,z,m='oak',h=2):
        g=s.ground(x,z); nm(s.get(x,g,z))=='dirt_path' and s.set(x,g,z,'coarse_dirt')
        for i in range(h): s.set(x,g+1+i,z,wall(m) if 'stone' in m else fence(m))
        s.set(x,g+1+h,z,TORCH)
    # ---- roofs
    def gable(s,x1,z1,x2,z2,ye,axis,mat=TH,over=1,end=1,gablemat=None,ridge=None):
        """roof over the wall rectangle; ye = y of the lowest roof row; ridge along axis"""
        if axis=='x': a1,a2,b1,b2,lo,hi=x1-end,x2+end,z1-over,z2+over,'south','north'
        else: a1,a2,b1,b2,lo,hi=z1-end,z2+end,x1-over,x2+over,'east','west'
        P=lambda a,b,y:(a,y,b) if axis=='x' else (b,y,a)
        i=0
        while b1+i<=b2-i:
            y=ye+i; bl,bh=b1+i,b2-i
            for a in range(a1,a2+1):
                if bl==bh: s.set(*P(a,bl,y),ridge or slab(mat))
                else: s.set(*P(a,bl,y),stairs(mat,lo)); s.set(*P(a,bh,y),stairs(mat,hi))
                if a1+end<=a<=a2-end:
                    for b in range(bl+1,bh):
                        g=a in(a1+end,a2-end); ins=b1+over<=b<=b2-over
                        if not ins: continue
                        if g and i>=over: s.set(*P(a,b,y),pick(gablemat,a,y,b) if gablemat else A)
                        elif not g and i>=over: s.set(*P(a,b,y),A)
            i+=1
        return ye+i-1
    def connect(s):
        """fence / wall connection states for every edited cell (the game does the same on placement)"""
        for p in list(s.ed):
            b=s.ed[p]; n=nm(b)
            if not(n.endswith('_fence') or n.endswith('_wall')): continue
            x,y,z=p; pr={}
            for d,(a,c) in DV.items():
                o=s.get(x+a,y,z+c); m=nm(o)
                ok=(m.endswith('_fence') or m.endswith('_fence_gate')) if n.endswith('_fence') else (m.endswith('_wall') or m.endswith('_fence_gate'))
                full=not soft(o) and m not in('water','torch','wall_torch','campfire','chest','lantern','ladder','dirt_path','farmland','cobweb','tripwire','stone_button','barrier') and not m.endswith(('_slab','_stairs','_leaves','_fence','_wall','_bed','_carpet','_banner','_sign','_trapdoor','_fan','_skull','_door','_gate','_dripstone','mangrove_roots','_button','_pot'))
                ok=ok or full; pr[d]=ok
            if n.endswith('_fence'): s.ed[p]=mc(fence(n[:-6],**{k:str(v).lower() for k,v in pr.items()}))
            else: 
                line=(pr['north'] and pr['south'] and not pr['east'] and not pr['west']) or (pr['east'] and pr['west'] and not pr['north'] and not pr['south'])
                up=not line or s.get(x,y+1,z)!=A
                s.ed[p]=mc(wall(n[:-5],up=str(up).lower(),**{k:('low' if v else 'none') for k,v in pr.items()}))
    def out(s): return {p:b for p,b in s.ed.items() if b!=s.cap[p] or p in s.nbt}
