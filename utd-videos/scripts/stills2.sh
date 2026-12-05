#!/bin/bash
# stills of the Board comp at the start+60% of each beat -> out/stills2/*.png + sheet
cd "$(dirname "$0")/.."; EP=${1:-ep02}; mkdir -p out/stills2; rm -f out/stills2/*
node -e "
const t=require('./public/episodes/$EP/timings.json');let f=0;const o=[];
for(const k of Object.keys(t)){const x=t[k];for(let i=0;i<x.beats.length-1;i++){o.push(Math.round(f+(x.beats[i]+(x.beats[i+1]-x.beats[i])*0.7)*30));}f+=Math.ceil(x.dur*30);}
console.log(o.join(' '))" > out/frames2.txt
for f in $(cat out/frames2.txt); do COMP=Board node scripts/render.mjs $EP --still $f >/dev/null 2>&1; mv out/$EP-frame$f.png out/stills2/$(printf %05d $f).png; done
ffmpeg -v error -y -pattern_type glob -i 'out/stills2/*.png' -vf "scale=216:-1,tile=9x3" -frames:v 1 out/sheet2.png; echo done
