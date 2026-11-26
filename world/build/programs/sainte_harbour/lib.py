import pickle, json, random
B=pickle.load(open('town_blocks.pkl','rb'))
VEG=('air','grass','fern','flower','leaves','log','dandelion','poppy','azure','cornflower','oxeye','tulip','bush','vine','sapling','snow','mushroom','berry','roots','cobweb','dead_bush','lily','kelp','seagrass','allium','orchid','rose','peony','lilac','sunflower','petals','moss_carpet')
def blk(x,y,z): return B.get((x,y,z),'minecraft:air')
def isveg(s):
    n=s.split('[')[0][10:]
    return any(v in n for v in VEG) and n not in ('grass_block',)
def gnd(x,z):
    for y in range(74,49,-1):
        s=blk(x,y,z); n=s.split('[')[0][10:]
        if s=='minecraft:air' or n=='water' or (isveg(s)): continue
        return y
    return 50
def surf(x,z):  # topmost block y that is not air/veg (water counts)
    for y in range(74,49,-1):
        s=blk(x,y,z)
        if s=='minecraft:air' or isveg(s): continue
        return y
def waterline(x,z): return blk(x,62,z).startswith('minecraft:water')
class P:
    def __init__(s,name): s.name=name; s.ops=[]; s.cells={}
    def set(s,x,y,z,b): s.ops.append({"op":"set","at":[x,y,z],"block":b})
    def fill(s,x1,y1,z1,x2,y2,z2,b):
        a=[min(x1,x2),min(y1,y2),min(z1,z2)];c=[max(x1,x2),max(y1,y2),max(z1,z2)]
        s.ops.append({"op":"fill","from":a,"to":c,"block":b})
    def clear(s,x1,y1,z1,x2,y2,z2):
        a=[min(x1,x2),min(y1,y2),min(z1,z2)];c=[max(x1,x2),max(y1,y2),max(z1,z2)]
        s.ops.append({"op":"clear","from":a,"to":c})
    def walls(s,x1,y1,z1,x2,y2,z2,b):
        s.ops.append({"op":"walls","from":[min(x1,x2),min(y1,y2),min(z1,z2)],"to":[max(x1,x2),max(y1,y2),max(z1,z2)],"block":b})
    def op(s,d): s.ops.append(d)
    def done(s):
        xs=[];ys=[];zs=[]
        for o in s.ops:
            for k in ('at','from','to'):
                if k in o: xs.append(o[k][0]);ys.append(o[k][1]);zs.append(o[k][2])
            if o['op']=='roof':
                a,b=o['from'],o['to']; ys.append(a[1]+max(abs(b[0]-a[0]),abs(b[2]-a[2]))//2+2)
        ox,oy,oz=min(xs),min(ys),min(zs)
        out=[]
        for o in s.ops:
            o=dict(o)
            for k in ('at','from','to'):
                if k in o: o[k]=[o[k][0]-ox,o[k][1]-oy,o[k][2]-oz]
            out.append(o)
        size=[max(xs)-ox+1,max(ys)-oy+1,max(zs)-oz+1]
        return {"name":s.name,"size":size,"ops":out},[ox,oy,oz]
