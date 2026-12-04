#!/bin/bash
# quick look: renders one still per scene midpoint into out/stills and builds a contact sheet
set -e
cd "$(dirname "$0")/.."
EP=${1:-ep01}
mkdir -p out/stills
node -e "
import('./src/episodes/index.js').then(({episodes})=>{
  const d=episodes['$EP'];let f=0;const out=[];
  for(const s of d.scenes){const w=s.say.replace(/\[[^\]]*\]/g,'').split(/\s+/).filter(Boolean).length;const fr=Math.round((Math.max(1.6,w*0.36+0.4)+(s.pad??0.3))*30);out.push(f+Math.round(fr*0.75));f+=fr;}
  console.log(out.join(' '));
});" 2>/dev/null > out/frames.txt
for f in $(cat out/frames.txt); do node scripts/render.mjs $EP --still $f >/dev/null 2>&1 && mv out/$EP-frame$f.png out/stills/$(printf %05d $f).png; done
ffmpeg -v error -y -pattern_type glob -i 'out/stills/*.png' -vf "scale=270:-1,tile=7x2" -frames:v 1 out/sheet.png
echo done
