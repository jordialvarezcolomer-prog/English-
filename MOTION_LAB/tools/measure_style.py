import cv2,numpy as np,json,glob,os
R={}
def runs(mask):
    out=[];c=0
    for v in mask:
        if v: c+=1
        elif c: out.append(c);c=0
    if c: out.append(c)
    return out
# 1) grosor de contorno relativo al ancho de cabeza: escanear filas por la cabeza (cabeza = blob claro rodeado de oscuro)
def head_scan(img,y,x0,x1):
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)[y,x0:x1]
    dark=g<70; light=g>200
    xs=np.where(light)[0]
    if len(xs)==0: return None
    l,r=xs.min(),xs.max()
    # contorno: carrera oscura inmediatamente antes de l
    k=l-1;ct=0
    while k>=0 and dark[k]: ct+=1;k-=1
    k=r+1;ct2=0
    while k<len(dark) and dark[k]: ct2+=1;k+=1
    return dict(head_w=int(r-l),outline_l=ct,outline_r=ct2)
for name,(y,x0,x1) in {'A_ronaldo_grin':(520,150,420),'A_ferguson_rage':(500,330,560)}.items():
    im=cv2.imread(f'../ref/full/{name}.png'); print(name,head_scan(im,y,x0,x1))
# 2) subtítulos: centroide vertical del texto blanco con borde negro (zona media). Medir sobre muchos fotogramas de vídeos
for n in ['A_tree','C_full']:
    cap=cv2.VideoCapture(f'../ref/{n}/source.mp4'); ys=[];hs=[]
    for t in np.arange(2,50,1.7):
        cap.set(cv2.CAP_PROP_POS_MSEC,t*1000); ok,f=cap.read()
        if not ok: continue
        g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); band=g[int(1024*.55):int(1024*.75),:]
        w=(band>245); rows=np.where(w.sum(1)>14)[0]
        if len(rows)>5: ys.append((rows.min()+rows.max())/2/1024+.55); hs.append((rows.max()-rows.min())/1024)
    print(n,'subtítulo: centro y=%.3f (±%.3f) alto de línea=%.3f'%(np.median(ys),np.std(ys),np.median(hs)),len(ys),'muestras')
