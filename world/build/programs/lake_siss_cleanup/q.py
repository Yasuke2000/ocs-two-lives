import sys; sys.argv=[sys.argv[0],"before.pkl"]
exec(open("anal.py").read().split("st=np.array")[0])
for x,z in [(1314,75),(1310,80),(1284,98),(1282,103),(1314,103),(1284,84),(1308,87)]:
    print(x,z,[ (y+oy,base(pal[a[x-ox,y,z-oz]])) for y in range(a.shape[1]) if base(pal[a[x-ox,y,z-oz]]) not in ("air","water","dirt","stone","sand","gravel","clay","granite","diorite","andesite")][:12])
