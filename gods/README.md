# WOW BUILDING BREAKER (estate -29,130)

Buildings fall from the sky onto the arena. Jump under them, slash (E) the bottom floor apart, guard (F) to push
them back up. Five buildings (pagoda, apartment, office tower, castle keep, clock tower), each tougher and faster.
Upgrade JUMP / POWER / SPEED / GUARD / REACH in the DOJO; the sword evolves. Gold is shared with WOW Nightswarm.
The estate is a sealed box: painted walls on every edge and a sky ceiling.

- `python3 blender/build_smash.py` — every model, texture and UI picture (`sky_layout.py` writes `src/layout.ts`,
  `build_smash.py buildings` writes `src/buildings.ts`)
- `python3 blender/make_sky_sfx.py` — sounds + music
- `python3 blender/check_sky.py` — parcel bounds check
- the save server reuses the `/api/sky/*` routes (floors = kills, buildings = boss kills, stage = wave)
