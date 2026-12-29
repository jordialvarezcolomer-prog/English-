"""Parametric fighter bodies on the MakeHuman base mesh (CC0). Blender axes: -y front, +x character left, +z up, metres."""
import gzip,json,os,numpy as np
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/cache/mh'
def load():
    V=[];F=[];G=[];U=[];FU=[];g=''
    for l in open(D+'/3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': U.append([float(x) for x in p[1:3]])
        elif p[0]=='g': g=p[1]
        elif p[0]=='f': q=[x.split('/') for x in p[1:]];F.append([int(x[0])-1 for x in q]);FU.append([int(x[1])-1 for x in q]);G.append(g)
    return np.array(V),F,np.array(G),np.array(U),FU
V0,F,G,UV,FU=load()
GV={g:np.unique(np.concatenate([np.array(F[i]) for i in np.where(G==g)[0]])) for g in np.unique(G)}
def target(n):
    d=np.zeros_like(V0)
    for l in gzip.open(f'{D}/targets/{n}.target.gz','rt'):
        p=l.split()
        if len(p)==4 and p[0][0]!='#': d[int(p[0])]=[float(x) for x in p[1:]]
    return d
def both(n): return target(n.replace('*','l'))+target(n.replace('*','r'))
def shape(mix):
    v=V0.copy()
    for n,w in mix.items():
        if w: v+=w*(both(n) if '*' in n else target(n))
    return v
def to_bl(v,s=.1): return np.stack([v[:,0],-v[:,2],v[:,1]],1)*s
RIG=json.load(open(D+'/rigs/standard/rig.default.json'));W=json.load(open(D+'/rigs/standard/weights.default.json'))
def joint(v,e):
    st=e['strategy']
    if st=='CUBE': return v[GV[e['cube_name']]].mean(0)
    if st=='VERTEX': return v[e['vertex_index']]
    if st=='MEAN': return v[e['vertex_indices']].mean(0)
    raise ValueError(st)
