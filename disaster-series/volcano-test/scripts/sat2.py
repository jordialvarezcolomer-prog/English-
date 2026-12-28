import sys;sys.path.insert(0,'scripts');import numpy as np,cv2,rasterio,os,concurrent.futures as F
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from geo import get
import re
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MULTIRANGE='YES')
H='https://sentinel-cogs.s3.us-west-2.amazonaws.com/';E0,N0=710264.88,5446565.12;day=sys.argv[1];y,m=day[:4],str(int(day[4:6]))
def scenes(sq):
    p=f'sentinel-s2-l2a-cogs/18/G/{sq}/{y}/{m}/';return [s for s in re.findall(r'<Prefix>([^<]+/)</Prefix>',get(H+f'?list-type=2&delimiter=/&prefix={p}').decode()) if day in s and s!=p]
def one(a):
    s,b,half,res=a;n=int(2*half/res);o=np.zeros((n,n),np.float32)
    with rasterio.open('/vsicurl/'+H+s+b+'.tif') as d: reproject(rasterio.band(d,1),o,dst_transform=from_origin(E0-half,N0+half,res,res),dst_crs='EPSG:32718',resampling=Resampling.bilinear,src_nodata=0,dst_nodata=0)
    return o
S=[s for q in('XV','YV','XA','YA') for s in scenes(q)];print(S);out={}
for nm,half,res in(('near',9000,10),('far',45000,40)):
    J=[(s,b,half,res) for s in S for b in('B04','B03','B02')]
    with F.ThreadPoolExecutor(6) as X:R=list(X.map(one,J))
    I=np.zeros(R[0].shape+(3,),np.float32)
    for k in range(len(S)):
        q=np.stack(R[3*k:3*k+3],-1);w=(q.min(-1)>0)&(I.max(-1)==0);I[w]=q[w]
    out[nm]=I[::-1]/10000;print(nm,(I.max(-1)==0).mean(),np.percentile(I/10000,[1,50,99],axis=(0,1)))   # row 0 = south
np.savez(f'cache/sat_{day}.npz',**out)
P=[cv2.resize((np.clip(out[k][::-1,:,::-1]*2.6,0,1)**(1/2.0)*255).astype('u1'),(1000,1000),interpolation=cv2.INTER_AREA) for k in out];cv2.imwrite(f'cache/sat_{day}.jpg',np.hstack(P))
