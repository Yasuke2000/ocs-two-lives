import sys, pickle, time
sys.path.insert(0,'world/build/programs/lore_west')
import lib
X1,X2,Z1,Z2=map(int,sys.argv[2:6]) if len(sys.argv)>5 else (-6000,-3330,-1200,400)
out=sys.argv[1]
T=lib.fetch(X1,Z1,X2,Z2,"terrain"); W=lib.fetch(X1,Z1,X2,Z2,"world")
pickle.dump(dict(T=T,W=W),open(f'world/build/programs/lore_west/{out}.pkl','wb'))
