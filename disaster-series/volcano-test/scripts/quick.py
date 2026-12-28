"""tone-mapped look at raw ground renders: quick.py out.jpg a.exr b.exr ..."""
import sys,OpenEXR,numpy as np,cv2
I=[]
for p in sys.argv[2:]:
    with OpenEXR.File(p,separate_channels=True) as f:
        c=f.channels();g=lambda n:c[next(k for k in c if k.endswith('Combined.'+n))].pixels;a=np.stack([g(n) for n in 'RGB'],-1).astype('f4')
    a=a*1.0;a=a*(1+a/16)/(1+a);I.append(cv2.resize(np.clip(a*1.15,0,1)**(1/2.2),(432,768),interpolation=cv2.INTER_AREA)[...,::-1])
cv2.imwrite(sys.argv[1],(np.hstack(I)*255).astype('u1'))
