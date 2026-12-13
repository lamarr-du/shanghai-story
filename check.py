from make import *
def grid(S,name,width=600):
    tiles=[]
    for n,t in S:
        tic=time.perf_counter()
        img=develop(n,t,1280);tiles.append(cv2.resize(img,(width,width*9//16),interpolation=cv2.INTER_AREA))
        print(n,t,round(time.perf_counter()-tic,2),flush=True)
    if len(tiles)%2:tiles.append(tiles[-1])
    cv2.imwrite('work/'+name+'.jpg',np.vstack([np.hstack(tiles[i:i+2]) for i in range(0,len(tiles),2)]),[1,95])
if __name__=='__main__':grid([(int(n),float(t)) for n,t in zip(sys.argv[2::2],sys.argv[3::2])],sys.argv[1])
