#!/bin/bash
# stills of the Board comp at the start+60% of each beat -> out/stills3/*.png + sheet
cd "$(dirname "$0")/.."; EP=${1:-f343}; mkdir -p out/stills3; rm -f out/stills3/*
node -e "
const t=require('./public/episodes/$EP/timings.json');let f=0;const o=[];
for(const k of Object.keys(t)){const x=t[k];for(let i=0;i<x.beats.length-1;i++){o.push(Math.round(f+(x.beats[i]+(x.beats[i+1]-x.beats[i])*0.7)*30));}f+=Math.ceil(x.dur*30);}
console.log(o.join(' '))" > out/frames3.txt
for f in $(cat out/frames3.txt); do COMP=Match node scripts/render.mjs $EP --still $f >/dev/null 2>&1; mv out/$EP-frame$f.png out/stills3/$(printf %05d $f).png; done
ffmpeg -v error -y -pattern_type glob -i 'out/stills3/*.png' -vf "scale=216:-1,tile=10x4" -frames:v 1 out/sheet3.png; echo done
