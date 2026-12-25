#!/bin/bash
# composite single frames in parallel: cpeek.sh outdir frames...
cd "$(dirname "$0")/../.."; . .venv/bin/activate; export NUMBA_NUM_THREADS=2; o=$1; shift
printf '%s\n' "$@" | xargs -P4 -I{} python -c "
import sys;sys.path.insert(0,'blender/scripts')
import comp,cv2,os
f=int(sys.argv[1]);s=comp.shots.shot_of(f);os.makedirs(sys.argv[2],exist_ok=True)
w=comp.Water(s) if s!=3 else None
while w and w.f<=f: w.step()
cv2.imwrite(f'{sys.argv[2]}/{f:04d}.png',comp.frame(f,w,1080,1920))" {} $o
