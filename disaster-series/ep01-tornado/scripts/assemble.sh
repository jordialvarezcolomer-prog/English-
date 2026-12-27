#!/bin/bash
# finished frames + captions + sound -> mp4.  assemble.sh a b out.mp4 [mix|ambience] [nosubs]
cd "$(dirname "$0")/.."; P=../../tornado-documentary/.venv/bin/python; a=$1 b=$2 o=$3 w=${4:-mix}
$P - $a $b $5 <<'E2' | ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 30 -i - -ss $(python3 -c "print($a/30)") -t $(python3 -c "print(($b-$a+1)/30)") -i cache/$w.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf ${CRF:-20} -maxrate 9M -bufsize 14M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart "$o"
import sys,cv2;sys.path.insert(0,'scripts');import subs
a,b=int(sys.argv[1]),int(sys.argv[2]);ns=len(sys.argv)>3
for f in range(a,b+1):
    i=cv2.imread(f'renders/final2/{f:04d}.png');assert i is not None and i.shape==(1920,1080,3),f
    sys.stdout.buffer.write((i if ns else subs.draw(i,f)).tobytes())
E2
ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets,duration -of csv=p=0 "$o"; ls -la "$o"
