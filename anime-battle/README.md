# Anime battle: original fighters
- `scripts/body.py`, `rig.py`: body, armature, garments, hair, poses. `cel.py`, `ink.py`: anime shading and ink lines. `kael.py`: Kael. `aura.py`: storm aura. `sheets.py`: reference sheets.
- Run `scripts/kael.py f,q,s,b calm stand full`, then `scripts/sheets.py`. Needs MakeHuman data in `cache/mh` (folder `anny/data/mpfb2` of the PyPI package anny 0.6.2).
- Body data: MakeHuman / MPFB2, CC0 (see `assets/`). Character designs are original.
- `blocks/kael_blocks.py`: blocky Kael, 39 separate parts on a 22-bone rig (`.blend`, `.glb`). Run `kael_blocks.py front,three,side,back,hero 100 20`; add `save` to export.
