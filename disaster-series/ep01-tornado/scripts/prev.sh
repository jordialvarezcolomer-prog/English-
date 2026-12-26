#!/bin/bash
# quick look: prev.sh "shots" frames ; one process per shot, two at a time
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; mkdir -p cache/prev
printf '%s\n' $1 | FORCE=1 xargs -P${3:-2} -I{} sh -c "timeout 400 $P scripts/ep.py {} ${2:-mid} 25 6 --out cache/prev > cache/prev/{}.log 2>&1 || echo FAIL {}"
