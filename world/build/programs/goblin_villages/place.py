"""place.py <live|local> <module> <site> <tag>: check the ground is as captured, upload one piece, place, read back, sweep items"""
import sys
from final import *
def tag_block(s):
    n=nm(s); d={'Name':s.split('[')[0]}
    if '[' in s: d['Properties']=dict(kv.split('=') for kv in s[s.index('[')+1:-1].split(','))
    return d
def piece(w,cells,f):
    xs,ys,zs=zip(*cells); o=(min(xs),min(ys),min(zs)); size=[max(xs)-o[0]+1,max(ys)-o[1]+1,max(zs)-o[2]+1]; pal={}; bl=[]
    for (x,y,z),s in sorted(cells.items(),key=lambda kv:(kv[0][1],kv[0][2],kv[0][0])):
        i=pal.setdefault(s,len(pal)); e={'pos':[x-o[0],y-o[1],z-o[2]],'state':i}
        if (x,y,z) in w.nbt: e['nbt']=w.nbt[(x,y,z)]
        bl.append(e)
    nbtw.write_gzip(Path(f),{'DataVersion':3955,'size':size,'palette':[tag_block(s) for s in pal],'blocks':bl,'entities':[]}); return o,size
IGN={'north','south','east','west','up','shape','distance','age','moisture','snowy','occupied','lit','waterlogged','level'}
def norm(s):
    n=nm(s); p=dict(kv.split('=') for kv in s[s.index('[')+1:-1].split(',')) if '[' in s else {}
    if n in('grass_block','dirt','farmland'): n='soil'
    return n,tuple(sorted((k,v) for k,v in p.items() if k not in IGN))
def mism(want,got): return {p:(s,got.get(p)) for p,s in want.items() if norm(s)!=norm(got.get(p,'?'))}
if __name__=='__main__':
    sv,mod,site,tag=sys.argv[1:5]; s=srv(sv); m=load_v(mod); w=m.w; e=w.out(); assert len(e)<=32768; assert not support(w)
    if s.who(): sys.exit('players online: '+s.who())
    b=w.box; now,_=capture(s,f'goblin_{site}/pre_{tag}',b); ch={p for p in w.cap if norm(w.cap[p])!=norm(now[p])}
    real=[p for p in ch if not(soft(w.cap[p]) and soft(now[p]))]; print('changed since design',len(ch),'solid',len(real),[(p,w.cap[p],now[p]) for p in real[:5]])
    if sv=='live' and len(real)>40: sys.exit('ground changed, stop')
    out=Path('pieces'); out.mkdir(exist_ok=True); name=f'{site}_{tag}'; o,size=piece(w,e,out/f'{name}.nbt'); print(name,o,size,len(e))
    s.put([out/f'{name}.nbt']); x1,z1,x2,z2=o[0],o[2],o[0]+size[0]-1,o[2]+size[2]-1
    if s.who(): sys.exit('players online')
    s.rc(OW+f'forceload add {x1} {z1} {x2} {z2}'); time.sleep(5); print(s.rc(OW+f'place template {NS}:{name} {o[0]} {o[1]} {o[2]}').strip()[:200]); time.sleep(2)
    s.rc(OW+f'kill @e[type=minecraft:item,x={x1},y={o[1]-4},z={z1},dx={size[0]},dy={size[1]+8},dz={size[2]}]'); time.sleep(1)
    s.rc(OW+f'forceload remove {x1} {z1} {x2} {z2}')
    got,bes=capture(s,f'goblin_{site}/after' if sv=='live' else f'goblin_{site}/local_after',b); d=mism(e,got); print('read back',len(e)-len(d),'of',len(e)); import collections
    print(collections.Counter((nm(a),nm(c or '?')) for a,c in d.values()).most_common(20)); print(list(d.items())[:10])
    un={p for p in w.cap if p not in e and norm(now[p])!=norm(got[p]) and not(soft(now[p]) and soft(got[p]))}; print('cells changed outside the plan',len(un),[(p,now[p],got[p]) for p in list(un)[:6]]); print('block entities',collections.Counter(v.get('id') for v in bes.values()))
