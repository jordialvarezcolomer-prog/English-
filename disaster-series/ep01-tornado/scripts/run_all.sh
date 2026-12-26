#!/bin/bash
# full render of scenes 2-8: one process per shot, two at a time, resumable; each finished shot is composited at once
# run_all.sh "shot ids" (default: all, in order)
cd "$(dirname "$0")/.."; export P=../../tornado-documentary/.venv/bin/python; mkdir -p renders/scene2 renders/final cache/log
[ -z "$1" ] && set -- "$(seq 10 76)"
one(){ k=$1; read a b < <(awk -v k=$k '$1==k{print $3,$4-1}' cache/list.txt)
 for try in 1 2 3 4 5 6 7 8; do
  while :; do sleep $((RANDOM%9+1)); [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -gt 6300 ] && mkdir cache/lock 2>/dev/null && break; done
  (sleep 40; rmdir cache/lock) &   # one start at a time, only with enough free memory
  $P scripts/ep.py $k all 50 12 --out renders/scene2 >> cache/log/$k.log 2>&1
  n=0; for f in $(seq $a $b); do [ -s renders/scene2/$(printf %04d $f).exr ] && n=$((n+1)); done; [ $n -eq $((b-a+1)) ] && break; done
 $P scripts/epcomp.py $a-$b renders/final 1 renders/scene2 >> cache/log/$k.log 2>&1
 echo "SHOT $k $n/$((b-a+1)) $(date +%H:%M)"; }
export -f one; printf '%s\n' $1 | xargs -P2 -I{} bash -c 'one {}'; echo ALLDONE
