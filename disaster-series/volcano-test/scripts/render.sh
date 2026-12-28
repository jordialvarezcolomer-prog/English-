#!/bin/bash
# whole test, coarse frames first; safe to restart (finished frames are skipped)
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; N=(0 45 42 39 36 42 39 57)
for st in 8 1; do for k in 3 5 7 4 6 1 2; do for try in 1 2; do $P scripts/plan.py $k $(seq -s, 0 $st $((${N[$k]}-1))) 58 10 > cache/r$k.log 2>&1 && break; done; echo "done $k step $st $(date +%T)"; done; done
