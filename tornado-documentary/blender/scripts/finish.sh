#!/bin/bash
# comp every shot (each shot is one sequential water simulation) and encode near-lossless clips for Remotion
cd "$(dirname "$0")/../.."; . .venv/bin/activate; export NUMBA_NUM_THREADS=2; rm -rf renders/final; mkdir -p renders/final remotion/public/footage
printf '%s\n' "0 66" "66 129" "129 164" "164 198" "198 252" "252 300" | xargs -P3 -L1 sh -c 'python blender/scripts/comp.py $0 $1 1 > cache/comp_$0.log 2>&1'
blender/scripts/clips.sh
ls renders/final | wc -l; echo COMPDONE
