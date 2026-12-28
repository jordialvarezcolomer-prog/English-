#!/bin/bash
# composites (4 at a time) and encodes out/volcano_test_10s.mp4
set -e; cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; rm -rf cache/seq; mkdir -p cache/seq out
printf '%s\n' 1 2 3 4 5 6 7 | xargs -P2 -I{} env NT=2 $P scripts/comp.py {} all 1
n=0; for k in 1 2 3 4 5 6 7; do for f in renders/c$k/*.png; do ln -s "$PWD/$f" $(printf cache/seq/%04d.png $n); n=$((n+1)); done; done; echo frames $n
$P scripts/mix.py
ffmpeg -v error -y -framerate 30 -i cache/seq/%04d.png -i cache/ambience.wav -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709 -af volume=-1.5dB,aresample=192000,alimiter=limit=0.63:level=false:attack=2:release=60,aresample=48000 -c:a aac -b:a 256k -movflags +faststart -shortest out/volcano_test_10s.mp4; ls -l out
