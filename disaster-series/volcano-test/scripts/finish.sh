#!/bin/bash
# composites (4 at a time) and encodes out/volcano_test_10s.mp4
set -e; cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; rm -rf cache/seq; mkdir -p cache/seq out
printf '%s\n' 1 2 3 4 5 6 7 | xargs -P2 -I{} env NUMBA_NUM_THREADS=2 $P scripts/comp.py {} all 1
n=0; for k in 1 2 3 4 5 6 7; do for f in renders/c$k/*.png; do ln -s "$PWD/$f" $(printf cache/seq/%04d.png $n); n=$((n+1)); done; done; echo frames $n
$P scripts/mix.py
ffmpeg -v error -y -framerate 30 -i cache/seq/%04d.png -i cache/ambience.wav -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 -c:a aac -b:a 256k -movflags +faststart -shortest out/volcano_test_10s.mp4; ls -l out
