import mca, tops, json
def solid(x,y,z):
    b=mca.block(x,y,z); return b is not None and not tops.airlike(b) and tops.short(b) not in('water','lava')
def face(x,y,z0=-1800,z1=-1760):
    zf=None
    for z in range(z0,z1):
        if tops.top(x,z)[2] >= y: zf=z
        else: break
    return zf
X0, Y0 = 646, 192
steps=[]; x=X0-1; h=Y0+1; prev=-1789
while True:
    f=face(x,h+1)
    o = prev if f is None else max(prev-1, min(prev+1, f))
    lane=[o-3,o-2,o-1,o]
    ttop=max(tops.top(x,z)[2] for z in lane)
    steps.append(dict(x=x,h=h,o=o,face=f,ttop=ttop))
    prev=o
    if ttop <= h: break
    x-=1; h+=1
for s in steps:
    x,h,o=s['x'],s['h'],s['o']
    out=[tops.top(x,o+k)[2] for k in (1,2)]
    s['drop']=h-max(out)
    s['air_under']=[ (y,z) for z in range(o-3,o+1) for y in range(h-3,h) if not solid(x,y,z)]
    print(x,h,'o',o,'face',s['face'],'ttop',s['ttop'],'drop',s['drop'],'airUnder',len(s['air_under']))
json.dump(steps,open('nest_steps.json','w'))
