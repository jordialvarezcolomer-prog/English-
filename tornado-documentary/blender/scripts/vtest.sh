#!/bin/bash
# quick look at the volume pass, 5 representative frames, 2 processes
cd "$(dirname "$0")/../.."; . .venv/bin/activate; export NUMBA_NUM_THREADS=2
printf '%s\n' ${F:-30 95 160 225 280} | xargs -P2 -I{} sh -c "python blender/scripts/render_volume.py {} \$(({}+1)) 2 ${1:-30} ${2:-8} ${3:-.7} 2>&1 | grep -E 'VOL|Error|error|line '"
