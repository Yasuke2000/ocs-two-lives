"""glib: capture / upload / place / verify on the live or the local server. Replies are never trusted: files and read-backs decide."""
import sys,io,tarfile,time,subprocess,json,os,gzip,collections
from pathlib import Path
sys.path.insert(0,'C:/ttl/scratch/wt-terrain2/tools/terrain'); import tlib
sys.path.insert(0,'C:/ttl/scratch/wt-goblins/tools')
import importlib.util
sp=importlib.util.spec_from_file_location('nbtw','C:/ttl/scratch/wt-goblins/tools/nbt.py'); nbtw=importlib.util.module_from_spec(sp); sp.loader.exec_module(nbtw)
NS='ttlgob'; REC=Path('C:/ttl/scratch/wt-goblins/world/build/receipts/live_builds')
LOC=Path('C:/ttl/own-world/server')
OW='execute in minecraft:overworld run '
class Live:
    name='live'
    def rc(s,c): return tlib.rcon(c)
    def batch(s,cs,pause=.3): return tlib.rcon_batch(cs,pause)
    def read(s,p): return tlib.kube(['exec','deploy/mc','--','cat','/data/'+p],capture_output=True).stdout
    def rm(s,ps): tlib.kube(['exec','deploy/mc','--','rm','-f']+['/data/'+p for p in ps],capture_output=True)
    def put(s,paths):
        b=io.BytesIO(); t=tarfile.open(fileobj=b,mode='w'); [t.add(p,arcname=Path(p).name) for p in paths]; t.close()
        d=f'/data/world-ttl/generated/{NS}/structures'
        r=tlib.kube(['exec','-i','deploy/mc','--','sh','-c',f'mkdir -p {d} && tar xf - -C {d}'],input=b.getvalue(),capture_output=True); assert r.returncode==0,r.stderr
    def who(s): 
        r=subprocess.run(['bash','C:/ttl/scratch/wt-goblins/tools/server.sh','who'],capture_output=True,text=True); assert r.returncode==0,r.stderr[:200]
        return r.stdout.strip()
class Local:
    name='local'
    world=None
    def rc(s,c): return subprocess.run([sys.executable,'-I','C:/ttl/scratch/wt-goblins/tools/rcon.py','--port','25576','--password-file','C:/ttl/own-world/state/rcon.password',c],capture_output=True,text=True).stdout
    def batch(s,cs,pause=.1):
        o=[]
        for c in cs: o.append(s.rc(c)); time.sleep(pause)
        return o
    def read(s,p): return (LOC/p).read_bytes()
    def rm(s,ps): [(LOC/p).unlink(missing_ok=True) for p in ps]
    def put(s,paths):
        w=[l.split('=')[1].strip() for l in open(LOC/'server.properties') if l.startswith('level-name')][0]
        d=LOC/w/'generated'/NS/'structures'; d.mkdir(parents=True,exist_ok=True); [ (d/Path(p).name).write_bytes(Path(p).read_bytes()) for p in paths]
    def who(s): return ''
def srv(n): return Live() if n=='live' else Local()
def st(p):
    q=p.get('Properties'); return p['Name']+('['+','.join(f'{k}={v}' for k,v in sorted(q.items()))+']' if q else '')
def capture(s,name,box,cells=90000):
    """box x1 y1 z1 x2 y2 z2 -> dict pos->state, dict pos->be ; keeps nbt strips beside the receipts"""
    x1,y1,z1,x2,y2,z2=box; d=REC/name.split('/')[0]; d.mkdir(parents=True,exist_ok=True); leaf=name.split('/')[1]
    w,h=x2-x1+1,y2-y1+1; step=max(1,min(64,cells//(w*h))); out,bes={},{}; idx=[]
    s.rc(OW+f'forceload add {x1} {z1} {x2} {z2}'); time.sleep(4)
    try:
        strips=[(z,min(z+step-1,z2)) for z in range(z1,z2+1,step)]; tag=f'gob_{leaf}_{int(time.time())%100000}'
        ns=[f'{tag}_{i}' for i in range(len(strips))]
        s.batch([OW+f'ttlcapture {n} {x1} {y1} {a} {x2} {y2} {b}' for n,(a,b) in zip(ns,strips)],.4)
        time.sleep(.5)
        for i,(n,(a,b)) in enumerate(zip(ns,strips)):
            raw=s.read(f'ttl-captures/{n}.nbt')
            if len(raw)<50: raise RuntimeError(f'capture {n} empty')
            (d/f'{leaf}_{i}.nbt').write_bytes(raw); idx.append(f'{leaf}_{i} {x1} {y1} {a} {x2} {y2} {b}')
            t=tlib.nbt.parse(gzip.decompress(raw)); t=t[-1] if isinstance(t,tuple) else t
            assert list(t['size'])==[w,h,b-a+1],(t['size'],w,h,b-a+1)
            pal=[st(p) for p in t['palette']]
            for e in t['blocks']:
                X,Y,Z=e['pos']; p=(X+x1,Y+y1,Z+a); out[p]=pal[e['state']]
                if 'nbt' in e: bes[p]=e['nbt']
        s.rm([f'ttl-captures/{n}.nbt' for n in ns])
        (d/f'{leaf}.index').write_text('\n'.join(idx)+'\n',newline='\n')
    finally: s.rc(OW+f'forceload remove {x1} {z1} {x2} {z2}')
    return out,bes
def load(name):
    d=REC/name.split('/')[0]; leaf=name.split('/')[1]; out,bes={},{}
    for l in (d/f'{leaf}.index').read_text().split('\n'):
        if not l.strip(): continue
        f,*b=l.split(); x1,y1,a,x2,y2,bb=map(int,b)
        t=tlib.nbt.parse(gzip.decompress((d/f'{f}.nbt').read_bytes())); t=t[-1] if isinstance(t,tuple) else t
        pal=[st(p) for p in t['palette']]
        for e in t['blocks']:
            X,Y,Z=e['pos']; p=(X+x1,Y+y1,Z+a); out[p]=pal[e['state']]
            if 'nbt' in e: bes[p]=e['nbt']
    return out,bes
