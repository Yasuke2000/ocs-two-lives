import sys, pickle
sys.path.insert(0, "C:/ttl/r2-src/world/build/review")
import scan
from collections import Counter
x1,y1,z1,x2,y2,z2 = map(int, sys.argv[1:7])
v = scan.Vol(x1,y1,z1,x2,y2,z2)
pickle.dump({"o":v.o,"a":v.a,"pal":v.pal}, open(sys.argv[7],"wb"))
c = Counter()
for i,s in enumerate(v.pal):
    c[s] = int((v.a==i).sum())
for s,n in c.most_common(): print(n, s)
