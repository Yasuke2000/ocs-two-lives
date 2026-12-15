"""read all three villages back from live as they stand, and walk road -> chief on the real blocks"""
import sys
from place import *
site,mod=sys.argv[1:3]; m=load_v(mod); s=srv('live'); got,b=capture(s,f'goblin_{site}/final',m.w.box)
d=mism(m.w.out(),got); import collections; print(site,'cells',len(m.w.out()),'match',len(m.w.out())-len(d),collections.Counter((nm(a),nm(c or '?')) for a,c in d.values()))
w=W(f'goblin_{site}/final'); r=m.ROAD; S=walk(w,(r[0],w.ground(*r)+1,r[1]),w.box); c=(m.CHIEF[0],m.w.ground(*m.CHIEF)+1,m.CHIEF[1])
print('chief',c,'ground',w.get(c[0],c[1]-1,c[2]),w.get(*c),w.get(c[0],c[1]+1,c[2]),'reachable',c in S,'road cell',r,w.ground(*r),'beds',sum(1 for v in b.values() if v.get('id')=='minecraft:bed')//2)
L=light(w,m.BOX); print('dark tops',spawnable(w,L,m.BOX,m.inside)[:10])
