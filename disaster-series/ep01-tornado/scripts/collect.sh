#!/bin/bash
# bring the shots rendered on other machines (parts/<id>.mp4) into renders/final2 as frames; checks every frame count.  collect.sh
cd "$(dirname "$0")/.."; for p in parts/*.mp4; do k=$(basename $p .mp4); read a b < <(awk -v k=$k '$1==k{print $3,$4}' cache/list.txt)
 n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 $p); [ "$n" = $((b-a)) ] || { echo "BAD $k $n/$((b-a))"; continue; }
 ffmpeg -v error -y -i $p -vf scale=in_color_matrix=bt709:in_range=tv,format=bgr24 -start_number $a renders/final2/%04d.png && echo "IN $k $n"; done
