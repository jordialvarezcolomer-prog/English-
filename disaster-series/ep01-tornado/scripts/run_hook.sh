#!/bin/bash
# render the 288 hook frames in two processes (15 GB RAM: never three), resume whatever is missing, then composite
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python
for try in 1 2 3; do
 [ $(ls renders/scene/*.exr 2>/dev/null | wc -l) -ge 288 ] && break
 $P scripts/hook.py 0-153 50 12 >> cache/ra.log 2>&1 & $P scripts/hook.py 154-287 50 12 >> cache/rb.log 2>&1 & wait
done
echo SCENEDONE; rm -rf renders/final
printf '%s\n' 0-71 72-153 154-221 222-287 | xargs -P3 -I{} $P scripts/hookcomp.py {} renders/final 1
echo "COMPDONE $(ls renders/final | wc -l)"
