#!/bin/bash
# contact sheet of preview frames: sheet.sh out.jpg id id ...
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; o=$1; shift
L=$($P - "$@" <<'P' 2>/dev/null
import sys,glob,os,re
ids=[int(x) for x in sys.argv[1:]];R={int(l.split()[0]):(int(l.split()[2]),int(l.split()[3])) for l in open('cache/list.txt') if l[:1].isdigit()}
print(' '.join(f for k in ids for f in sorted(os.path.basename(p)[:4] for p in glob.glob('cache/prev/*.exr') if p[-8:-4].isdigit() and R[k][0]<=int(p[-8:-4])<R[k][1])))
P
); $P scripts/epcomp.py $(echo $L | tr ' ' ,) cache/prevc .32 cache/prev; $P ../../tornado-documentary/blender/scripts/view.py $o 600 $(for i in $L;do echo cache/prevc/$i.png;done); echo $L
