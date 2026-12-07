import cv2,numpy as np,json
def lapvar(g): g=g.copy(); g[int(512*.6):int(512*.72)]=g.mean(); return cv2.Laplacian(g,cv2.CV_32F).var()
res=[]; 
for src in ('../ref/full/C_vault_emerge.png','../ref/full/A_lockerroom.png','../ref/full/A_ronaldo_grin.png'):
    g=cv2.cvtColor(cv2.resize(cv2.imread(src),(288,512)),cv2.COLOR_BGR2GRAY).astype(np.float32); base=lapvar(g); tab=[]
    for L in range(1,81):
        k=np.ones((1,L),np.float32)/L; tab.append((L,lapvar(cv2.filter2D(g,-1,k,borderType=cv2.BORDER_REFLECT))/base))
    res.append(np.array(tab))
tab=np.mean(res,0)                      # L (px a 288 de ancho) -> nitidez relativa
def L_for(s): 
    i=np.argmin(np.abs(tab[:,1]-s)); return float(tab[i,0]) if s<0.97 else 0.0
profiles={ 'blur_cut_sym (A 9.57 s)':[1.0,.44,.29,.24,'CUT',.32,.50,1.13],'blur_out_5f (A 18.70 s)':['CUT',.26,.28,.34,.42,.58,1.06],'blur_out_3f (A 19.50 s)':['CUT',.21,.38,1.03],'blur_heavy_out (A 11.57 s)':['CUT',.09,.10,.11,.16,.27,1.0],'blur_in (A 2.57 s)':[1.35,1.05,1.0,.5,.28,'CUT',.30,.41,.64,1.7]}
out={'L_vs_sharp':[[float(a),float(b)] for a,b in tab.tolist()],'unidad':'L = longitud del desenfoque horizontal en px sobre ancho 288 (×2 para 576, ×3.75 para 1080)','perfiles':{}}
for k,v in profiles.items(): out['perfiles'][k]=[x if x=='CUT' else dict(sharp=x,L288=L_for(x)) for x in v]; print(k,[x if x=='CUT' else (x,L_for(x)) for x in v])
json.dump(out,open('../data/blur_calibration.json','w'),indent=1)
