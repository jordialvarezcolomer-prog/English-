#!/bin/bash
# full episode: captioned master, then a two-pass mp4 under 50 MB (voice + ambience) and one with ambience only
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; C="-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709"
$P - <<'E2' | ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 30 -i - -vf scale=out_color_matrix=bt709 -c:v libx264 -preset fast -crf 10 $C cache/master.mp4
import sys,cv2;sys.path.insert(0,'scripts');import subs
for f in range(2506):
    i=cv2.imread(f'renders/final2/{f:04d}.png');assert i is not None and i.shape==(1920,1080,3),f
    sys.stdout.buffer.write(subs.draw(i,f).tobytes())
E2
V="-c:v libx264 -preset slow -b:v ${BR:-4400k} -maxrate 9M -bufsize 14M $C"
ffmpeg -v error -y -i cache/master.mp4 $V -pass 1 -passlogfile cache/2p -an -f null - 
ffmpeg -v error -y -i cache/master.mp4 -i cache/mix.wav -map 0:v -map 1:a $V -pass 2 -passlogfile cache/2p -c:a aac -b:a 192k -movflags +faststart out/ep01_tornado.mp4
ffmpeg -v error -y -i out/ep01_tornado.mp4 -i cache/ambience.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart cache/ep01_ambience_only.mp4
ffmpeg -v error -y -i cache/ambience.wav -b:a 256k out/ep01_ambience.mp3
ls -la out cache/master.mp4
