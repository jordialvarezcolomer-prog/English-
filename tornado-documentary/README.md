# The Tornado: 10-second disaster documentary

`tornado_documentary_10s.mp4`: 1080x1920, 30 fps, exactly 300 frames, H.264 + AAC.

## How it is made
| Pass | Tool | Script |
|---|---|---|
| A. Tornado, wall cloud, debris cloud, sky | Blender 5.2 LTS / Cycles, OpenVDB volumes (baked per frame, emission/absorption) | `blender/scripts/vortex.py`, `render_volume.py` |
| Storm plates to every frame | OpenCV optical flow (volumes are rendered every 2nd frame) | `plates.py` |
| B. Road, fields, trees, power line, debris, car | Blender / Cycles, lit by and reflecting the storm plates | `world.py`, `carmodel.py`, `render_scene.py` |
| C. Cabin, bonnet, wipers | Blender / Cycles, alpha | `render_interior.py` |
| Rain, mist, spray, windscreen drops, lens, grade | Python (numba/OpenCV), 3D-projected with the Blender cameras | `comp.py` |
| Sound | Python synthesis + one recording | `audio.py` |
| Edit, sound mix, final encode | Remotion 4 | `remotion/` |

`blender/scripts/shots.py` is the single source of truth: timing, car motion, cameras, tornado position, wipers.

## Rebuild
    python3.13 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
    blender/scripts/run_volume.sh
    (cd blender/scripts && python plates.py 0 300 1)
    python blender/scripts/render_scene.py 129-197 67 18
    python blender/scripts/render_scene.py 0-128,198-299 57 14
    python blender/scripts/render_interior.py wipers 1,4,5 60 12
    python blender/scripts/render_interior.py 1,2,4,5 85 40
    blender/scripts/finish.sh
    (cd blender/scripts && python audio.py)
    cd remotion && npm i && npm run render

On a machine with a GPU, raise the scale/sample arguments (`render_scene.py <frames> <scale%> <samples>`).

## Open the Blender project
`blender/tornado_shot3_exterior.blend` (exterior, car, trees, debris) and `blender/tornado_cabin.blend` open in Blender 5.2+.
Car, camera, wheels and debris are ordinary keyframes. Foliage sway, cables and the storm background are set per frame by
`world.update()` / `render_scene.set_plate()`, so scrubbing the timeline shows them frozen; use the scripts for animation renders.

## Edit in Remotion
`cd remotion && npm i && npm run studio`. Shots and the 8 audio stems are separate timeline layers.

## Asset sources and licences
- Trees, leaf/bark/grass/dirt textures: ez-tree 1.1.0 by Daniel Greenheck, MIT (`assets/EZ-TREE-LICENSE.txt`).
- `assets/audio/wipers_elevenlabs.mp3`: generated with ElevenLabs Sound Effects on the owner's account; its plan's terms apply.
- All other sounds, the car, cabin, road, storm and debris: created by the scripts here.
