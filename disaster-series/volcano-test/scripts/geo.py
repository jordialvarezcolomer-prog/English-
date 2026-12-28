"""Real relief (AWS Terrain Tiles) around Osorno volcano on a local metric grid, and a list of clear Sentinel-2 scenes."""
import numpy as np,cv2,math,urllib.request as U,concurrent.futures as F,re,json,sys
LAT,LON=-41.1050,-72.4960
def get(u):
    for k in range(4):
        try: return U.urlopen(u,timeout=40).read()
        except Exception as e: er=e
    raise er
def dem(z,half,n):
    """n x n heights, metres, row 0 = south, col 0 = west"""
    x=np.linspace(-half,half,n);lon=LON+np.degrees(x/(6371000*math.cos(math.radians(LAT))));lat=LAT+np.degrees(x/6371000)
    px=(lon+180)/360*2**z*256;r=np.radians(lat);py=(1-np.arcsinh(np.tan(r))/math.pi)/2*2**z*256
    x0,x1,y0,y1=int(px.min()//256),int(px.max()//256),int(py.min()//256),int(py.max()//256);C=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),np.float32)
    def f(a):
        i,j=a;t=cv2.imdecode(np.frombuffer(get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{i}/{j}.png'),np.uint8),1).astype(np.float32);C[(j-y0)*256:(j-y0+1)*256,(i-x0)*256:(i-x0+1)*256]=t[...,2]*256+t[...,1]+t[...,0]/256-32768
    list(F.ThreadPoolExecutor(12).map(f,[(i,j) for i in range(x0,x1+1) for j in range(y0,y1+1)]))
    X,Y=np.meshgrid((px-x0*256).astype(np.float32),(py-y0*256).astype(np.float32));return cv2.remap(C,X-.5,Y-.5,cv2.INTER_CUBIC)
if __name__=='__main__':
    a=dem(12,9000,1201);b=dem(10,45000,1201);np.savez('cache/dem.npz',near=a,far=b);i=np.unravel_index(a.argmax(),a.shape);print('near',a.min(),a.max(),'peak at',(i[1]-600)*15,(i[0]-600)*15,'far',b.min(),b.max())
    from pyproj import Transformer
    e,n=Transformer.from_crs(4326,32718,always_xy=True).transform(LON,LAT);print('utm',e,n)
    B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/';ls=lambda p:re.findall(r'<Prefix>([^<]+/)</Prefix>',get(B+f'?list-type=2&delimiter=/&prefix={p}').decode())[0:]
    sq=[s for s in ls('sentinel-s2-l2a-cogs/18/G/') if s.count('/')==4];print([s.split('/')[-2] for s in sq])
