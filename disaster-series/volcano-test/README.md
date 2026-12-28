# Volcano: 10-second look test

Daylight eruption with POV shots. Real terrain of Osorno volcano (Chile).

`scripts/geo.py`, `sat.py`, `sat2.py` (terrain and colour) → `fluid.py plume|column|surge` (ash simulations) → `render.sh` (Blender, all frames) → `comp.py` (ash, light, grade) → `mix.py` (ambient sound) → `finish.sh` (video).

Sources: contains modified Copernicus Sentinel data 2021; AWS Terrain Tiles. `audio/*_elevenlabs.mp3`: ElevenLabs Sound Effects, owner's account. People: Microsoft Rocketbox (MIT).
