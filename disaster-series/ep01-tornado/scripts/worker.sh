#!/bin/bash
# Render some of the shots on another machine.  worker.sh setup | render "ids" | pack "ids"
# setup: python packages, the public Rocketbox avatars (MIT), storm backdrops and motion clips from worker/
# render: scripts/run_all.sh on those shots (resumable) -> renders/scene3, renders/final2     pack: one near-lossless clip per shot -> parts/
set -e; cd "$(dirname "$0")/.."; EP=$PWD; TD=$(cd ../../tornado-documentary; pwd); export ROCKETBOX=${ROCKETBOX:-$HOME/rocketbox/Assets/Avatars}
case $1 in
setup)
 [ -x $TD/.venv/bin/python ] || uv venv -q --python 3.13 $TD/.venv
 uv pip install -q -p $TD/.venv/bin/python -r $TD/requirements.txt pillow
 mkdir -p cache/people $TD/cache/plates renders; cp worker/list.txt cache/; cp worker/people/*.npz cache/people/; cp -n worker/plates/*.exr $TD/cache/plates/
 # the few tornado sprites some shots need; the clip length comes from the number of files, so the others are empty stand-ins
 for c in worker/sprites/*/count; do [ -f $c ] || continue; d=cache/${c#worker/}; d=${d%/count}; mkdir -p $d; for i in $(seq -f %03g 0 $(($(cat $c)-1))); do [ -s $d/$i.exr ] || : > $d/$i.exr; done; cp ${c%/count}/*.exr $d/; done
 if [ ! -d $ROCKETBOX ]; then R=${ROCKETBOX%/Assets/Avatars}; git clone -q --depth 1 --filter=blob:none --sparse https://github.com/microsoft/microsoft-rocketbox $R
  git -C $R sparse-checkout set $(for a in Adults/{Female_Adult_01,Female_Adult_05,Female_Adult_08,Male_Adult_01,Male_Adult_04,Male_Adult_08} Professions/{Gardener,Wood}_Male_01; do echo Assets/Avatars/$a; done); fi
 echo SETUP OK;;
render) scripts/run_all.sh "$(tr ' ' '\n' <<< "$2")";;
pack) mkdir -p parts; for k in $2; do read a b < <(awk -v k=$k '$1==k{print $3,$4-1}' cache/list.txt); n=0; for f in $(seq -f %04g $a $b); do [ -s renders/final2/$f.png ] && n=$((n+1)); done
  [ $n -eq $((b-a+1)) ] || { echo "shot $k incomplete $n/$((b-a+1))"; exit 1; }
  ffmpeg -v error -y -framerate 30 -start_number $a -i renders/final2/%04d.png -frames:v $n -c:v libx264 -preset slow -crf 14 -pix_fmt yuv444p -colorspace bt709 -vf scale=out_color_matrix=bt709:out_range=tv parts/$k.mp4
  echo "PACKED $k $(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 parts/$k.mp4)/$n frames $(du -h parts/$k.mp4 | cut -f1)"; done;;
esac
