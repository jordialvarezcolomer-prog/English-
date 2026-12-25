#!/bin/bash
# comp every shot (each shot is one sequential water simulation) and encode near-lossless clips for Remotion
cd "$(dirname "$0")/../.."; . .venv/bin/activate; export NUMBA_NUM_THREADS=2; rm -rf renders/final; mkdir -p renders/final remotion/public/footage
printf '%s\n' "0 66" "66 129" "129 164" "164 198" "198 252" "252 300" | xargs -P4 -L1 sh -c 'python blender/scripts/comp.py $0 $1 1 > cache/comp_$0.log 2>&1'
i=1; for r in "0 66" "66 63" "129 69" "198 54" "252 48"; do set -- $r
 ffmpeg -v error -y -framerate 30 -start_number $1 -i renders/final/%04d.png -frames:v $2 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 9 -g 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart remotion/public/footage/shot$i.mp4; i=$((i+1)); done
ls renders/final | wc -l; echo COMPDONE
