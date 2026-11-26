import sys, json, pickle
sys.path.insert(0,'C:/ttl/r2-src/tools/forge');sys.path.insert(1,'C:/ttl/r2-src/tools')
import mcp_server, client
x1,z1,x2,z2=-2475,1634,-2372,1678
r=mcp_server._bridge().get("region",x1=x1,y1=50,z1=z1,x2=x2,y2=74,z2=z2,mode="blocks",load=True)
B=client.decode_blocks(r).blocks
pickle.dump({(x+x1,y+50,z+z1):s for (x,y,z),s in B.items()},open('town_blocks.pkl','wb'))
print(len(B))
