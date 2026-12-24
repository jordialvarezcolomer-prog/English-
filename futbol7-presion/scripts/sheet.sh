#!/bin/bash
# contact sheet of out/stills -> $1
cd "$(dirname "$0")/.." && ffmpeg -y -loglevel error -pattern_type glob -i 'out/stills/*.jpg' -vf "scale=432:768,tile=5x${2:-2}:padding=6:color=white" -frames:v 1 "$1"
