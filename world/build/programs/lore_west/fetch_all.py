import sys, pickle, time
sys.path.insert(0,'world/build/programs/lore_west')
import lib
X1,X2,Z1,Z2=-6000,-3330,-1200,400
out=sys.argv[1]
t=time.time()
T=lib.fetch(X1,Z1,X2,Z2,"terrain")
W=lib.fetch(X1,Z1,X2,Z2,"world")
pickle.dump(dict(T=T,W=W),open(f'world/build/programs/lore_west/{out}.pkl','wb'))
print(out,time.time()-t)
