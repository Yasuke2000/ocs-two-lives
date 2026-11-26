import pickle, numpy as np, sys
from collections import Counter
d=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else "before.pkl","rb")); a=d["a"]; pal=d["pal"]; ox,oy,oz=d["o"]
def base(s): return s.split("[")[0].split(":")[-1]
NAT={"air","cave_air","water","stone","dirt","gravel","granite","diorite","sand","andesite","clay","seagrass","tall_seagrass","lily_pad","kelp","kelp_plant","hanging_roots","cave_vines","cave_vines_plant","grass_block","short_grass","tall_grass","fern","large_fern","deepslate","tuff","calcite","sugar_cane","glow_lichen","moss_block","rooted_dirt","coarse_dirt","mud","bedrock","smooth_basalt","amethyst_block","budding_amethyst"}
def nat(s):
    b=base(s); return b in NAT or b.endswith("_ore") or "leaves" in b or b in ("?",)
st=np.array([not nat(s) for s in pal])[a]
idx=np.argwhere(st)
print("non-natural cells",len(idx))
c=Counter(base(pal[a[tuple(i)]]) for i in idx)
print(c.most_common())
mn=idx.min(0)+[ox,oy,oz]; mx=idx.max(0)+[ox,oy,oz]; print("bbox",mn,mx)
# per base bbox
for b,_ in c.most_common():
    ii=np.array([i for i in idx if base(pal[a[tuple(i)]])==b])
    print(b, (ii.min(0)+[ox,oy,oz]).tolist(), (ii.max(0)+[ox,oy,oz]).tolist())
