#!/bin/bash
cd "$(dirname "$0")/../.."; . .venv/bin/activate
for r in "0 66" "66 129" "129 198" "198 252" "252 300"; do set -- $r; python blender/scripts/render_volume.py $1 $2 2 50 7 1; [ $(( ($2-1-$1)%2 )) = 1 ] && python blender/scripts/render_volume.py $(($2-1)) $2 1 50 7 1; done; echo ALLDONE
