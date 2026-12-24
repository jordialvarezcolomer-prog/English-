#!/bin/bash
# Resumable full-quality render: 10 s chunks (finished ones are skipped), audio separately, then muxed.
cd "$(dirname "$0")/.." || exit 1
mkdir -p out/chunks
for n in 0 1 2 3 4 5 6; do
  a=$((n*600)); b=$((a+599)); ((b>3629)) && b=3629; f=out/chunks/c$n.mp4
  [ -f "$f.done" ] || npx remotion render src/index.ts Futbol7Presion "$f" --frames=$a-$b --muted --codec=h264 --crf=16 --jpeg-quality=95 --concurrency=4 > out/chunks/c$n.log 2>&1 || { echo "FAILED chunk $n"; exit 1; }
  touch "$f.done"; echo "chunk $n ok"
done
npx remotion render src/index.ts Futbol7Presion out/chunks/audio.wav --codec=wav > out/chunks/audio.log 2>&1 || exit 1
printf "file 'c%s.mp4'\n" 0 1 2 3 4 5 6 > out/chunks/list.txt
ffmpeg -y -loglevel error -f concat -i out/chunks/list.txt -i out/chunks/audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -ar 48000 -b:a 256k -af loudnorm=I=-16:TP=-1.5 -shortest out/pressing_7aside.mp4
echo ALLDONE
