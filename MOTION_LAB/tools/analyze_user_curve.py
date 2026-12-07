import numpy as np, json
def seg(p0,p1,t0,t1,out_infl,in_infl,v_out,v_in,n=3000):
    """Segmento Bézier estilo After Effects (influencia % y velocidad en unidades/s)."""
    T=t1-t0; x=[t0, t0+T*out_infl, t1-T*in_infl, t1]
    # velocidad -> pendiente en y: handle_y = p + v*(influencia*T)
    y=[p0, p0+v_out*out_infl*T, p1-v_in*in_infl*T, p1]
    s=np.linspace(0,1,n); B=lambda a:(1-s)**3*a[0]+3*(1-s)**2*s*a[1]+3*(1-s)*s**2*a[2]+s**3*a[3]
    return B(x),B(y)
keys=[(0,0),(1/3,33.333),(2/3,66.667),(1,100)]
out_i=[.825,.825,.825]; in_i=[.85,.85,.85]
X=[];Y=[]
for k in range(3):
    x,y=seg(keys[k][1],keys[k+1][1],keys[k][0],keys[k+1][0],out_i[k],in_i[k],0,0); X.append(x);Y.append(y)
X=np.concatenate(X);Y=np.concatenate(Y); t=np.linspace(0,1,1001); y=np.interp(t,X,Y); v=np.gradient(y,t)
print('Velocidad media global: %.1f %%/s'%(100/1)); print('Pico de velocidad: %.1f %%/s en t=%.3fs'%(v.max(),t[v.argmax()]))
print('Mínimos de velocidad (en cada clave):',[round(float(v[i]),2) for i in (333,334,666,667)])
low=(v<0.15*v.max()).mean(); print('Fracción del tiempo con velocidad <15%% del pico: %.0f%%'%(low*100))
print('Cambios de aceleración: %d picos de velocidad'%(((v[1:-1]>v[:-2])&(v[1:-1]>v[2:])&(v[1:-1]>20)).sum()))
np.save('../data/_user_v.npy',np.array([t,y,v]))
# alternativa A: dos claves 0,100, ease suave de la referencia
def bz(p,n=3000):
    s=np.linspace(0,1,n); return 3*(1-s)**2*s*p[0]+3*(1-s)*s**2*p[2]+s**3, 3*(1-s)**2*s*p[1]+3*(1-s)*s**2*p[3]+s**3
x,yy=bz([.39,.176,.634,.893]); ya=np.interp(t,x,yy)*100; va=np.gradient(ya,t); print('Ref mediana: pico %.0f %%/s en t=%.2f'%(va.max(),t[va.argmax()]))
# alternativa B: 4 claves con velocidad continua (100%/s) e influencia 33%
X=[];Y=[]
vk=[0,100,100,0]
for k in range(3):
    x,y_=seg(keys[k][1],keys[k+1][1],keys[k][0],keys[k+1][0],.333,.333,vk[k],vk[k+1]); X.append(x);Y.append(y_)
X=np.concatenate(X);Y=np.concatenate(Y); yb=np.interp(t,X,Y); vb=np.gradient(yb,t)
print('B (velocidad continua): pico %.0f %%/s, mínimo interior %.0f %%/s'%(vb.max(),vb[100:900].min()))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True)
ax[0].plot(t,y,label='tu curva (4 claves, vel 0, infl 83-85%)');ax[0].plot(t,ya,label='2 claves, ease de la referencia');ax[0].plot(t,yb,label='4 claves, velocidad continua');ax[0].legend(fontsize=8);ax[0].set_ylabel('valor %')
ax[1].plot(t,v);ax[1].plot(t,va);ax[1].plot(t,vb);ax[1].set_ylabel('velocidad %/s');ax[1].set_xlabel('s')
plt.tight_layout();plt.savefig('../data/user_curve_analysis.png',dpi=70)
