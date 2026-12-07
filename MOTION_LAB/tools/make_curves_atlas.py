import json,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
L=json.load(open('../02_BIBLIOTECA/library.json'))['curves']
def bz(p,n=400):
    s=np.linspace(0,1,n); x=3*(1-s)**2*s*p[0]+3*(1-s)*s**2*p[2]+s**3; y=3*(1-s)**2*s*p[1]+3*(1-s)*s**2*p[3]+s**3; return x,y
t,y,v=np.load('../data/_user_v.npy')
fig,ax=plt.subplots(2,4,figsize=(16,7))
for a,c in zip(ax.ravel()[:7],[c for c in L if c['bezier']]):
    x,yy=bz(c['bezier']); a.plot(x,yy,lw=2.2); a.plot([0,1],[0,1],'--',c='#bbb',lw=.8); a.set_title(f"{c['id']}  {c['bezier']}\n{c['estado']}",fontsize=8); a.set_aspect('equal'); a.grid(alpha=.3)
a=ax.ravel()[7]; a.plot(t,y/100,c='crimson',lw=2.2); a.plot([0,1],[0,1],'--',c='#bbb',lw=.8); a.set_title('USUARIO_4claves_infl83  (NO USAR)\npico 6.16×, 4 paradas, 70 % casi quieta',fontsize=8,color='crimson'); a.set_aspect('equal'); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig('../02_BIBLIOTECA/atlas/curves.png',dpi=80); print('ok')
