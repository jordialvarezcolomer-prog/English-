import json,sys,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
for n in ['A_tree','C_full']:
    d=json.load(open(f'../data/{n}_analysis.json')); r=d['per_frame']
    t=np.array([x['t'] for x in r]); z=np.array([np.log(x['zoom']) if x['zoom']>0 else 0 for x in r])*d['fps']
    dx=np.array([x['dx'] for x in r])*d['fps']; dy=np.array([x['dy'] for x in r])*d['fps']; mad=np.array([x['mad'] for x in r])
    fig,ax=plt.subplots(4,1,figsize=(18,9),sharex=True)
    ax[0].plot(t,z,lw=.7);ax[0].set_ylabel('zoom rate 1/s (+ = push-in)')
    ax[1].plot(t,dx,lw=.7,label='dx');ax[1].plot(t,dy,lw=.7,label='dy');ax[1].set_ylabel('pan /s');ax[1].legend()
    ax[2].plot(t,mad,lw=.7);ax[2].set_ylabel('MAD')
    ax[3].plot(t,[x['inl'] for x in r],lw=.7);ax[3].set_ylabel('inliers')
    for c in d['cuts']:
        for a in ax: a.axvline(c,color='r',lw=.5,alpha=.6)
    plt.tight_layout();plt.savefig(f'../data/{n}_camera.png',dpi=60)
