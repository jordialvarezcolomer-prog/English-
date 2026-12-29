"""Contact sheets for a fighter from finished renders."""
import cv2,numpy as np,os;C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));r=lambda n:cv2.imread(f'{C}/cache/k_{n}.png')
a=np.hstack([r(n+'_calm_stand')[60:1870,70:1010] for n in 'fqsb']);cv2.imwrite(C+'/out/kael_1_vistas.png',a)
f=lambda n:r(n)[250:1750,40:1060];cv2.imwrite(C+'/out/kael_2_caras.png',np.vstack([np.hstack([f('hf_calm_stand'),f('h_rage_stand')]),np.hstack([f('h_smirk_stand'),f('hs_calm_stand')])]))
