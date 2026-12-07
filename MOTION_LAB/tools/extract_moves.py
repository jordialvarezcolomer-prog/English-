#!/usr/bin/env python3
"""Segmenta los movimientos de cámara de la referencia y ajusta cada uno a un Bézier cúbico (x1,y1,x2,y2).
Salida: data/camera_moves.json + resumen estadístico."""
import json,numpy as np
from scipy.signal import savgol_filter
from scipy.optimize import least_squares
def bez(p,u):  # y(x) de cubic-bezier(x1,y1,x2,y2) por muestreo paramétrico
    s=np.linspace(0,1,400); x=3*(1-s)**2*s*p[0]+3*(1-s)*s**2*p[2]+s**3
    y=3*(1-s)**2*s*p[1]+3*(1-s)*s**2*p[3]+s**3; return np.interp(u,x,y)
moves=[]; whips=[]
for n in ['A_tree','C_full','B_trim']:
    d=json.load(open(f'../data/{n}_analysis.json')); r=d['per_frame']; fps=d['fps']
    z=np.array([np.log(max(x['zoom'],1e-3)) for x in r]); dx=np.array([x['dx'] for x in r]); dy=np.array([x['dy'] for x in r])
    bad=np.array([x['cut'] or x['inl']<25 for x in r]); bad|=np.abs(z)*fps>30     # solo se descartan cortes reales / sin puntos; los whips se MIDEN
    bad=np.convolve(bad,np.ones(3),'same')>0
    # velocidad de cámara combinada (fracciones/s): zoom + paneo
    v=np.sqrt((z*fps)**2*0.5+(dx*fps)**2+(dy*fps)**2)
    v[bad]=0; vs=savgol_filter(v,9,2); vs=np.clip(vs,0,None)
    thr=0.10; act=vs>thr; i=0
    while i<len(act):
        if act[i]:
            j=i
            while j<len(act) and act[j]: j+=1
            # ampliar a los extremos hasta 25% del pico
            seg=vs[i:j]; pk=seg.max(); a,b=i,j
            while a>0 and vs[a-1]>0.22*pk and not bad[a-1]: a-=1
            while b<len(vs)-1 and vs[b]>0.22*pk and not bad[b]: b+=1
            dur=(b-a)/fps
            if pk>1.5 and 0.07<=dur<0.45 and not bad[a:b].any():
                prof=(vs[a:b]/pk).round(2).tolist()
                whips.append(dict(video=n,t0=round(a/fps,2),frames=b-a,dur=round(dur,3),peak_speed=round(float(pk),2),peak_frame=int(np.argmax(vs[a:b])),profile=prof,
                                  dx=round(float(dx[a:b].sum()),3),dy=round(float(dy[a:b].sum()),3),zoom=round(float(z[a:b].sum()),3)))
            elif 0.35<=dur<=4.0 and not bad[a:b].any():
                s=vs[a:b]; c=np.cumsum(s); c=(c-c[0])/(c[-1]-c[0]+1e-9); u=np.linspace(0,1,len(s))
                best=None
                for init in ([.4,.0,.6,1.],[.25,.1,.25,1.],[.5,0,.5,1],[.1,.0,.7,1.]):
                    res=least_squares(lambda p:bez(p,u)-c,init,bounds=([0,-.5,0,.5],[1,1,1,1.5]))
                    if best is None or res.cost<best.cost: best=res
                p=best.x; pkpos=float(np.argmax(s)/(len(s)-1))
                moves.append(dict(video=n,t0=round(a/fps,2),dur=round(dur,2),peak_speed=round(float(pk),3),
                   peak_pos=round(pkpos,2),bezier=[round(float(x),3) for x in p],fit_rmse=round(float(np.sqrt(2*best.cost/len(u))),4),
                   zoom_net=round(float(z[a:b].sum()),3),pan_net=[round(float(dx[a:b].sum()),3),round(float(dy[a:b].sum()),3)]))
            i=max(j,b)
        else: i+=1
    # deriva basal: velocidad mediana cuando no hay movimiento y no es corte
    base=vs[(vs<thr)&(~bad)]; print(n,'deriva basal mediana %.3f /s, p90 %.3f'%(np.median(base),np.percentile(base,90)))
json.dump(moves,open('../data/camera_moves.json','w'),indent=1); json.dump(whips,open('../data/camera_whips.json','w'),indent=1)
M=[m for m in moves if m['fit_rmse']<0.06]
print(len(moves),'movimientos;',len(M),'con buen ajuste')
for k in ('dur','peak_speed','peak_pos'): 
    a=np.array([m[k] for m in M]); print(k,'mediana %.2f  p10 %.2f  p90 %.2f'%(np.median(a),*np.percentile(a,[10,90])))
B=np.array([m['bezier'] for m in M]); print('bezier mediana',np.median(B,0).round(3),'p25',np.percentile(B,25,0).round(2),'p75',np.percentile(B,75,0).round(2))

# ---- incertidumbre: bootstrap 95 % de las medianas ----
rng=np.random.default_rng(7); Bz=np.array([m['bezier'] for m in M]); D=np.array([m['dur'] for m in M]); P=np.array([m['peak_speed'] for m in M]); PP=np.array([m['peak_pos'] for m in M])
def ci(x): 
    b=[np.median(rng.choice(x,len(x))) for _ in range(2000)]; return np.percentile(b,[2.5,97.5]).round(3).tolist()
print('IC95 bézier mediana:',[ci(Bz[:,i]) for i in range(4)]); print('IC95 dur',ci(D),'pico',ci(P),'pico_pos',ci(PP))
print('whips:',len(whips)); 
for w in whips: print('  ',w['video'],w['t0'],'s  %d f  pico %.1f/s  pico en f%d  perfil %s'%(w['frames'],w['peak_speed'],w['peak_frame'],w['profile']))
json.dump(dict(n=len(M),bezier_median=np.median(Bz,0).round(3).tolist(),ci95_bezier=[ci(Bz[:,i]) for i in range(4)],dur=[float(np.median(D)),ci(D)],peak=[float(np.median(P)),ci(P)],peak_pos=[float(np.median(PP)),ci(PP)],n_whips=len(whips)),open('../data/camera_summary.json','w'),indent=1)
