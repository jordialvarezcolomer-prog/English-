import sys,cv2,numpy as np
v,t0,t1,step,cols,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
cap=cv2.VideoCapture(f'{v}/source.mp4');fps=cap.get(5);cap.set(1,int(t0*fps));fr=[]
for i in range(int((t1-t0)*fps)):
    ok,f=cap.read()
    if not ok:break
    if i%step==0:
        f=cv2.resize(f,(216,384));cv2.putText(f,f'{t0+i/fps:.2f}',(4,16),0,.5,(0,255,255),1);fr.append(f)
rows=[np.hstack(fr[i:i+cols]+[np.zeros_like(fr[0])]*(cols-len(fr[i:i+cols]))) for i in range(0,len(fr),cols)]
cv2.imwrite(out,np.vstack(rows))
