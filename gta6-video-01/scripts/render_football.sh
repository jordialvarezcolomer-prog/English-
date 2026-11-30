#!/bin/bash
# Resumable render of FootballSatire (60 fps): video in 9 s chunks (skips finished ones), audio rendered separately, then muxed.
# If the container restarts, just run this script again.
cd /home/user/English-/gta6-video-01/remotion || exit 1
TOTAL=${TOTAL:-4359}; CH=540; mkdir -p out/chunks
n=0
for ((a=0; a<TOTAL; a+=CH)); do
  b=$((a+CH-1)); ((b>=TOTAL)) && b=$((TOTAL-1)); f=out/chunks/c$(printf %02d $n).mp4
  if [ ! -s "$f.done" ]; then
    echo "chunk $n frames $a-$b" >> /tmp/fbchunks.log
    npx remotion render FootballSatire "$f" --frames=$a-$b --muted --codec=h264 --crf=14 --jpeg-quality=100 --concurrency=4 --gl=swangle > /tmp/fbchunk_$n.log 2>&1 && touch "$f.done"
  fi
  n=$((n+1))
done
[ -s out/chunks/audio.wav ] || npx remotion render FootballSatire out/chunks/audio.wav --codec=wav > /tmp/fbaudio.log 2>&1
ls out/chunks/c*.mp4 | sort | sed "s#^#file '$PWD/#; s#\$#'#" > out/chunks/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i out/chunks/list.txt -c copy out/chunks/video_all.mp4
ffmpeg -y -loglevel error -i out/chunks/video_all.mp4 -i out/chunks/audio.wav -c:v copy -c:a aac -b:a 256k -af loudnorm=I=-14:TP=-1.5 -shortest out/football_satire_v3_max.mp4
ffmpeg -y -loglevel error -i out/football_satire_v3_max.mp4 -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -c:a copy out/football_satire_v3_share.mp4
echo ALLDONE >> /tmp/fbchunks.log
