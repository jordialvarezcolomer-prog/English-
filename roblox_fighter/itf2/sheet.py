"""contact sheet: python3 sheet.py <dir> <out.png> [columns]"""
import sys, glob, os, cv2, numpy as np
fs = sorted(glob.glob(os.path.join(sys.argv[1], 'png', '*.png'))); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
ims = []
for f in fs:
    im = cv2.resize(cv2.imread(f), (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(im, os.path.basename(f)[2:-4], (6, 18), 0, .5, (255, 255, 255), 1); ims.append(im)
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
