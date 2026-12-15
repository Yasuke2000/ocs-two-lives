"""final check over the whole capture: road -> chief on foot; writes pieces"""
import sys,importlib
from vlib import *
def load_v(n):
    m=importlib.import_module(n); tidy(m.w); m.w.connect(); return m
if __name__=='__main__':
    for n in sys.argv[1:]:
        m=load_v(n); w=m.w; r=m.ROAD; a=(r[0],w.ground(*r)+1,r[1]); S=walk(w,a,w.box); c=(m.CHIEF[0],w.ground(*m.CHIEF)+1,m.CHIEF[1])
        print(n,'road',a,'chief',c,'reachable',c in S,'trail steps',steps:=max(abs(w.ground(*p)-w.ground(*q)) for p,q in zip(m.TRAILCELLS,m.TRAILCELLS[1:])),'cells',len(w.out()),'support',support(w)[:5])
        e=w.out(); xs=[p[0] for p in e]; ys=[p[1] for p in e]; zs=[p[2] for p in e]; print('  box',min(xs),min(ys),min(zs),max(xs),max(ys),max(zs)); assert not any(p in w.lock for p in e)
