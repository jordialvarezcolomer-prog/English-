import OpenEXR,numpy as np
def read(p):
    """float32 HxWx(3|4) RGB(A)"""
    with OpenEXR.File(p,separate_channels=True) as f:
        c=f.channels(); g=lambda n:next((c[k].pixels for k in c if k==n or k.endswith('.'+n)),None)
        a=[g(n) for n in 'RGBA']; return np.stack([x for x in a if x is not None],-1).astype(np.float32)
