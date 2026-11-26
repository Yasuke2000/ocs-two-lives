import json,glob,os
boxes=[]
def walk(o,src,key=None):
    if isinstance(o,dict):
        f=o.get('from') or o.get('min'); t=o.get('to') or o.get('max')
        if isinstance(f,list) and isinstance(t,list) and len(f)==3 and len(t)==3 and all(isinstance(v,(int,float)) for v in f+t):
            boxes.append((src,[f[0],f[2],t[0],t[2]],key))
        for k,v in o.items(): walk(v,src,k)
    elif isinstance(o,list):
        if len(o)==2 and all(isinstance(p,list) and len(p)==3 for p in o) and key in('box','boxes','bounds','region'):
            boxes.append((src,[o[0][0],o[0][2],o[1][0],o[1][2]],key))
        for v in o: walk(v,src,key)
for f in glob.glob('world/build/receipts/*.json'):
    try: walk(json.load(open(f,encoding='utf-8')),os.path.basename(f))
    except Exception as e: print('ERR',f,e)
sel=[]
for s,(a,b,c,d),k in boxes:
    x1,x2=sorted((a,c));z1,z2=sorted((b,d))
    if x2>-6400 and x1<-3200 and z2>-1400 and z1<1700: sel.append((s,x1,z1,x2,z2,k))
print(len(boxes),len(sel))
for s in sorted(set(x[0] for x in sel)): print(s, sum(1 for x in sel if x[0]==s), [x[1:5] for x in sel if x[0]==s][:2])
json.dump(sel,open('world/build/programs/lore_west/boxes_raw.json','w'))
