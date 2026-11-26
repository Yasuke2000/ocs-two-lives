import sys; sys.argv=[sys.argv[0],"before.pkl"]+sys.argv[1:]
exec(open("anal.py").read().split("st=np.array")[0])
AB={"air":".","cave_air":".","water":"~","stone":"#","dirt":"d","gravel":"g","sand":"s","clay":"c","seagrass":",","tall_seagrass":",","granite":"#","diorite":"#","andesite":"#","lily_pad":"_"}
z=int(sys.argv[2]); xa,xb=int(sys.argv[3]),int(sys.argv[4])
for y in range(int(sys.argv[6]),int(sys.argv[5])-1,-1):
    print(f"{y:3d} "+"".join(AB.get(base(pal[a[x-ox,y-oy,z-oz]]), "X" if True else "") for x in range(xa,xb+1)))
