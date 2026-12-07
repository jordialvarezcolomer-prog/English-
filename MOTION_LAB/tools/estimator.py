"""Estimador de movimiento global de cámara entre dos fotogramas: (dlogzoom, dx, dy) por fotograma, dx/dy en fracción de pantalla."""
import cv2, numpy as np
def bez_ease(p):
    s=np.linspace(0,1,2000); x=3*(1-s)**2*s*p[0]+3*(1-s)*s**2*p[2]+s**3; y=3*(1-s)**2*s*p[1]+3*(1-s)*s**2*p[3]+s**3
    return lambda u: np.interp(u,x,y)
def _lk(g0,g1,mask,win,levels,ncorn):
    pts=cv2.goodFeaturesToTrack(g0,maxCorners=ncorn,qualityLevel=.005,minDistance=5,mask=mask)
    if pts is None or len(pts)<10: return None
    nx,st,_=cv2.calcOpticalFlowPyrLK(g0,g1,pts,None,winSize=(win,win),maxLevel=levels)
    st=st.ravel()==1
    if st.sum()<10: return None
    M,inl=cv2.estimateAffinePartial2D(pts[st],nx[st],method=cv2.RANSAC,ransacReprojThreshold=2.0)
    return M,int(inl.sum()) if inl is not None else 0
def _ecc(g0,g1,M0,iters=60,mask=None):
    """Refina con ECC (similitud) a media resolución; robusto al desenfoque porque usa toda la imagen."""
    A=np.vstack([M0,[0,0,1]]).astype(np.float32)
    try:
        _,W=cv2.findTransformECC(g0.astype(np.float32),g1.astype(np.float32),A[:2].copy(),cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,iters,1e-5),mask,5)
        return W
    except cv2.error: return M0
def ink_mask(f,W,H):
    """Máscara que EXCLUYE al personaje 2D: tinta casi negra + relleno plano crema, dilatados (el 3D de fondo es texturizado)."""
    s=cv2.resize(f,(W,H),interpolation=cv2.INTER_AREA); g=cv2.cvtColor(s,cv2.COLOR_BGR2GRAY)
    ink=(g<38).astype(np.uint8)
    # el contorno del personaje es tinta continua gruesa: abrir para quitar texturas oscuras finas del fondo
    ink=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,stats,_=cv2.connectedComponentsWithStats(ink); big=np.zeros_like(ink)
    for i in range(1,n):
        if stats[i,cv2.CC_STAT_AREA]>=120: big[lab==i]=1
    # relleno plano (poca varianza local) cercano a tinta => piel/ropa del personaje
    lap=cv2.Laplacian(cv2.GaussianBlur(g,(5,5),0),cv2.CV_32F); flat=(np.abs(lap)<0.6).astype(np.uint8)
    near=cv2.dilate(big,np.ones((25,25),np.uint8)); chars=(near&flat)|big
    chars=cv2.dilate(chars,np.ones((15,15),np.uint8)); return (chars==0).astype(np.uint8)*255
def estimate_pair(f0,f1,W=288,H=512,use_ecc=True,use_ink=False):
    g0=cv2.cvtColor(cv2.resize(f0,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY); g1=cv2.cvtColor(cv2.resize(f1,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    mask=ink_mask(f0,W,H) if use_ink else np.full(g0.shape,255,np.uint8); mask[int(H*.60):int(H*.72),:]=0
    r=_lk(g0,g1,mask,31,5,600)
    M=r[0] if r else np.array([[1,0,0],[0,1,0]],np.float32)
    if use_ecc: M=_ecc(g0,g1,M.astype(np.float32),mask=mask)
    a,b=M[0,0],M[1,0]; s=float(np.hypot(a,b)) if abs(M[0,1])<0.5 else float(np.sqrt(abs(np.linalg.det(M[:2,:2]))))
    c=M@np.array([W/2,H/2,1.0]); return (float(np.log(max(s,1e-3))),float((c[0]-W/2)/W),float((c[1]-H/2)/H))
