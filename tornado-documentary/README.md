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

## Open the Blender projects (Blender 5.2+, textures packed)
- `blender/tornado_shot3_exterior.blend`: road, trees, power line, debris and car, shot 3.
- `blender/tornado_cabin.blend`: car interior, shot 2 (passenger side, door mirror).
- `blender/tornado_volume.blend`: the tornado itself, linked to one sample OpenVDB frame beside it (`tornado_volume_f0160.vdb`).

Other shots: `python blender/scripts/render_scene.py <frame> 10 1 --save x.blend`, `python blender/scripts/render_interior.py <shot> 10 1 --save x.blend`,
then `python blender/scripts/pack.py x.blend`. Both need the storm plates (`run_volume.sh` + `plates.py`) in `cache/plates`.

Car, camera, wheels and debris are ordinary keyframes. Foliage sway, cables and the storm background are set per frame by the scripts,
so scrubbing the timeline shows them frozen; use the scripts for animation renders.

## Edit in Remotion
`cd remotion && npm i && npm run studio`. Shots and the 8 audio stems are separate timeline layers.

If Remotion cannot download its browser, set `REMOTION_BROWSER=/path/to/chrome-headless-shell` before `npm run render`.
`remotion/public/footage/shot1-5.mp4` is the intermediate footage (near-lossless, one clip per shot), so the edit renders without Blender.

## Limitations
- Rendered with Blender's official Python module (`bpy`) on a 4-core CPU, no GPU. The 3D scene was rendered at 57% size (67% for shot 3),
  the cabin at 85% and the storm at 50%, then scaled to 1080x1920 in compositing. Rain, spray, drops and grain are full size.
- The tornado is a procedural density field animated in Python and rendered as OpenVDB in Cycles, not a fluid simulation.
- Rain, mist, windscreen water and the grade are composited outside Blender. The cabin is one rendered plate per shot, moved with the
  camera shake; the door-mirror reflection is therefore static.
- Only the wiper sound is a generated sample; every other sound is synthesised. Levels were measured, the mix was not judged by ear.
- EXR passes, storm plates and PNG frames are not in the repository (size); the rebuild steps recreate them.

## Asset sources and licences
- Trees, leaf/bark/grass/dirt textures: ez-tree 1.1.0 by Daniel Greenheck, MIT (`assets/EZ-TREE-LICENSE.txt`).
- `assets/audio/wipers_elevenlabs.mp3`: generated with ElevenLabs Sound Effects on the owner's account; its plan's terms apply.
- All other sounds, the car, cabin, road, storm and debris: created by the scripts here.
