import cv2,numpy as np,json,sys
sys.path.insert(0,'.'); from estimator import estimate_pair
base=cv2.imread('../ref/full/C_vault_emerge.png'); H,W=base.shape[:2]
def warp(img,dx,yaw=0):
    M=np.array([[1,0,dx*W],[0,1,0]],np.float32); return cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
out=[]
for total in (0.3,0.6,1.0):             # desplazamiento total (fracción de pantalla) en 4 fotogramas (≈ un whip)
  for shutter in (0.5,1.0):
    n=10; fps=30; tr=[]; frames=[]
    prof=lambda u: u*u*(3-2*u)         # perfil acelerado/frenado simple
    def pos(t): u=np.clip((t-3/fps)/(4/fps),0,1); return total*prof(u)
    for f in range(n):
        acc=np.zeros(base.shape,np.float32)
        for k in range(24):
            t=(f+(k/23-.5)*shutter)/fps; acc+=warp(base,pos(t))
        frames.append((acc/24).astype(np.uint8)); tr.append(pos(f/fps))
    vt=np.diff(tr,prepend=tr[0])*fps
    for name,kw in {'LK+tinta':dict(use_ecc=False,use_ink=True),'LK+tinta+ECC':dict(use_ecc=True,use_ink=True)}.items():
        ve=np.array([0]+[estimate_pair(frames[i-1],frames[i],**kw)[1] for i in range(1,n)])*fps
        out.append(dict(total=total,shutter=shutter,variant=name,peak_true=float(np.abs(vt).max()),peak_est=float(np.abs(ve).max()),disp_true=float(np.sum(vt)/fps),disp_est=float(np.sum(ve)/fps)))
        print(f"whip {total:.1f} pantalla/4f obturador {shutter}  {name:13s} pico real {abs(vt).max():5.2f}/s est {abs(ve).max():5.2f}/s razón {abs(ve).max()/abs(vt).max():.2f} | desplaz. razón {np.sum(ve)/np.sum(vt):.2f}")
json.dump(out,open('../data/whip_validation.json','w'),indent=1)
