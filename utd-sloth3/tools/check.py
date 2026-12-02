import sys, glob
from PIL import Image
import numpy as np
def tiled(f):
    a=np.array(Image.open(f).reduce(4).convert('L')).astype(float)  # 270x480
    best=0
    for sh in range(85,105):
        x=a[:300]; y=a[sh:sh+300]
        if x.std()>1 and y.std()>1: best=max(best,np.corrcoef(x.ravel(),y.ravel())[0,1])
    return best
if __name__=='__main__':
    fs=sorted(glob.glob(sys.argv[1]+'/*.jp*g'))
    sc=[tiled(f) for f in fs]
    bad=[f.split('-')[-1] for f,s in zip(fs,sc) if s>0.6]
    print(len(fs),'frames;',len(bad),'bad', bad[:12])
