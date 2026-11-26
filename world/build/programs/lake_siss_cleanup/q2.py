import sys; sys.argv=[sys.argv[0],"before.pkl"]
exec(open("anal.py").read().split("st=np.array")[0])
for x,z in [(1314,75),(1284,98),(1290,100)]:
    print(x,z,[ (y+oy,pal[a[x-ox,y,z-oz]][10:30]) for y in range(5,22)])
