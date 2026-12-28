import re,json,concurrent.futures as F,sys;sys.path.insert(0,'scripts');from geo import get
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/';ls=lambda p:re.findall(r'<Prefix>([^<]+/)</Prefix>',get(B+f'?list-type=2&delimiter=/&prefix={p}').decode())
P='sentinel-s2-l2a-cogs/18/G/YV/';S=[]
def m(a):
    return [s for s in ls(P+f'{a[0]}/{a[1]}/') if s.count('/')==8 or s.count('/')==7]
A=[(y,k) for y in range(2017,2027) for k in(11,12,1,2,3)]
with F.ThreadPoolExecutor(16) as X: S=[s for q in X.map(m,A) for s in q if 'S2' in s]
def c(s):
    n=s.rstrip('/').split('/')[-1]
    try:p=json.loads(get(B+s+n+'.json'))['properties'];return p['eo:cloud_cover'],p.get('s2:nodata_pixel_percentage',p.get('sentinel:data_coverage')),s
    except Exception as e:return 999,0,s
with F.ThreadPoolExecutor(16) as X: R=sorted(X.map(c,S))
print(len(S));[print(r) for r in R[:14]]
