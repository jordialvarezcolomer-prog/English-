#!/bin/bash
# encode the composited frames as near-lossless clips, one per shot, for Remotion
cd "$(dirname "$0")/../.."; mkdir -p remotion/public/footage
i=1; for r in "0 66" "66 63" "129 69" "198 54" "252 48"; do set -- $r
 ffmpeg -v error -y -framerate 30 -start_number $1 -i renders/final/%04d.png -frames:v $2 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 9 -g 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart remotion/public/footage/shot$i.mp4; i=$((i+1)); done
