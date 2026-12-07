import json,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.ndimage import median_filter
for n,rng in [('C_full',(0,32)),('C_full',(32,55)),('A_tree',(0,32)),('A_tree',(32,62))]:
    d=json.load(open(f'../data/{n}_analysis.json')); r=d['per_frame']; fps=d['fps']
    t=np.array([x['t'] for x in r]); z=np.array([np.log(max(x['zoom'],1e-3)) for x in r])*fps
    dx=np.array([x['dx'] for x in r])*fps; dy=np.array([x['dy'] for x in r])*fps
    cut=np.array([x['cut'] for x in r]); inl=np.array([x['inl'] for x in r])
    bad=cut|(inl<25)|(np.abs(z)>2.5)
    for a in (z,dx,dy): a[bad]=np.nan
    m=(t>=rng[0])&(t<rng[1])
    fig,ax=plt.subplots(3,1,figsize=(18,7),sharex=True)
    for a,v,l in zip(ax,(z,dx,dy),('zoom rate (1/s) +push-in','pan x (frac/s)','pan y (frac/s)')):
        a.plot(t[m],v[m],lw=.8);a.set_ylabel(l);a.grid(alpha=.3);a.set_ylim(-2,2) if l[0]=='z' else a.set_ylim(-1.2,1.2)
    ax[2].set_xticks(np.arange(rng[0],rng[1]+1,1));plt.tight_layout();plt.savefig(f'../data/{n}_cam_{rng[0]}_{rng[1]}.png',dpi=55);plt.close()
