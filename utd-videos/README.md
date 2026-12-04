# UTD videos (Remotion + Three.js)

Vertical 1080x1920, 30 fps, 3D blocky-character Man United satire shorts.

## Workflow (per episode)
1. Claude writes the episode: `src/episodes/epXX.js` (staging) + `public/episodes/epXX/SCRIPT.md` (lines to voice, with tone tags).
2. You paste each **SAY** line into your TTS tool and save one file per scene: `public/episodes/epXX/audio/01.mp3`, `02.mp3`...
3. `npm run render -- epXX` → `out/epXX.mp4`. Scene length = audio length (+0.3 s), so everything syncs automatically.
   Without audio the episode still renders as a silent preview using estimated timings.

## Commands
- `npm install`
- `npm run prep -- ep01`   regenerate SFX + SCRIPT files, list missing audio
- `npm run studio`         live preview
- `npm run render -- ep01` final MP4 (~12 min for ~50 s of video on 4 CPU cores)
- `node scripts/render.mjs ep01 --still 120` one frame as PNG
- `scripts/stills.sh ep01` contact sheet with one frame per scene

## Scene format (see `src/types.ts`)
`say` (TTS text with [audio tags]), `tone`, `caption` (`{y|yellow} {r|red} {b|blue} {g|green}`), `clock`/`score` (scoreboard),
`big` (giant center text), `tag` (name label over an actor), `cam` (`wide|mid|close|top|low|side|orbit`), `cast`, `props`, `ball`, `rain`, `crowd`, `fx`, `sfx`.
