"""stoneford v2: torch poles in the barley plots (crops need light 8 under the canopy) and the lost wheat sown again"""
from place import *
from blib import wall,fence
w=W('goblin_stoneford/after'); P=[(-423,-545,-416,-540),(-413,-546,-406,-541)]
for x,z in ((-420,-543),(-417,-543),(-411,-544),(-408,-544)): w.set(x,62,z,'coarse_dirt'); w.set(x,63,z,fence('spruce')); w.set(x,64,z,TORCH)
for x1,z1,x2,z2 in P:
    for x in range(x1,x2+1):
        for z in range(z1,z2+1):
            b=nm(w.get(x,62,z))
            if b in('farmland','dirt') and w.get(x,63,z)==A: w.set(x,62,z,'farmland[moisture=7]'); w.set(x,63,z,f'wheat[age={int(h01(x,1,z)*8)}]')
L=light(w,(-432,60,-556,-398,70,-530)); low=[(x,z,L.get((x,63,z),0)) for x1,z1,x2,z2 in P for x in range(x1,x2+1) for z in range(z1,z2+1) if nm(w.get(x,63,z))=='wheat' and L.get((x,63,z),0)<8]
e={p:b for p,b in w.ed.items() if b!=w.cap[p]}; print('cells',len(e),'too dark',low); assert not low
s=srv('live'); assert not s.who(),'players online'
o,size=piece(w,e,'pieces/stoneford_v2.nbt'); s.put(['pieces/stoneford_v2.nbt']); b=(o[0],o[2],o[0]+size[0]-1,o[2]+size[2]-1)
s.rc(OW+'forceload add %d %d %d %d'%b); time.sleep(4); print(s.rc(OW+f'place template {NS}:stoneford_v2 {o[0]} {o[1]} {o[2]}').strip()[:120]); time.sleep(8)
s.rc(OW+f'kill @e[type=minecraft:item,x={b[0]},y=58,z={b[1]},dx={size[0]},dy=12,dz={size[2]}]'); s.rc(OW+'forceload remove %d %d %d %d'%b)
got,_=capture(s,'goblin_stoneford/after_v2',(-426,60,-549,-403,68,-537)); d=mism(e,got); print('read back',len(e)-len(d),'of',len(e),list(d.items())[:5])
