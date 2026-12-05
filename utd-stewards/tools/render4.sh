#!/bin/bash
# 4 isolated Chromium processes (concurrency 1 each) over disjoint frame ranges
cd "$(dirname "$0")/.."
N=2537; P=4; per=$(( (N + P - 1) / P ))
for i in $(seq 0 $((P-1))); do
  a=$((i*per)); b=$(( (i+1)*per - 1 )); [ $b -ge $N ] && b=$((N-1))
  npx remotion render src/index.ts Main build/f2/p$i --sequence --frames=$a-$b --browser-executable=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome --gl=angle --concurrency=1 --log=error > build/r$i.log 2>&1 &
done
wait
echo ALLDONE > build/render4.done
