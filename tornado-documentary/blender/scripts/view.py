"""contact sheet of EXR/PNG frames with a documentary-ish tone curve: view.py out.jpg height files..."""
import cv2,sys,numpy as np,exr
def tone(x,ev=1.7): x=np.clip(x*ev,0,None);x=x*(1+x/2.2)/(1+x);return np.clip(x,0,1)**(1/2.2)
if __name__=='__main__':
    ims=[];h=int(sys.argv[2])
    for p in sys.argv[3:]:
        im=(255*tone(exr.read(p)[...,2::-1])).astype('u1') if p.endswith('exr') else cv2.imread(p)
        ims.append(cv2.resize(im,(int(im.shape[1]*h/im.shape[0]),h),interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1],np.hstack(ims),[1,90])
