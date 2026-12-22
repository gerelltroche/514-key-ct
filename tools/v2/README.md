# v2 lightmaps and export

One command, from anywhere: `tools/v2/make.sh` (final) or `tools/v2/make.sh --draft` (same steps, fewer samples).

| step | file | writes |
|---|---|---|
| prep | `bake.py prep` | `out/scene.blend` (joined, tagged, UV1), `out/bake.blend` (merged bake meshes), `out/prep.json`, `out/probes.npz` |
| export | `export.py`, `pack/pack.mjs` | `app/v2/assets/house.glb`, `routes.json`, `lawn.json` |
| bake | `bake.py bake` | `out/raw/<atlas>_<layer>_dir.npz`, `_ind.npz` (float32), `lit_<layer>.npz` (rounds) |
| encode | `bake.py encode` | `app/v2/assets/lm/*.webp`, `manifest.json` |
| report | `bake.py report` | texel density, times, sizes |

Options: `--spp N`, `--only sky,gold` (layers to bake), `--final-spp` (draft size, final samples), `--force` (ignore finished passes), `--skip-prep` (make.sh: keep geometry, continue), `--parts a,b`, `--standin` (simple rooms from data.js), `--out DIR`, `--assets DIR` (work beside the live files).
Bakes run in passes of a few minutes, each holding `/tmp/v2-render.lock`, and are resumable. A pass is reused only when the geometry, UVs, materials' names and lamps are unchanged (stamp in `prep.json`). Colour or texture changes in `materials.json` do not change the stamp: use `--force` if a large surface changed colour, because the bounce light changes too.

Check a view: `python3 tools/v2/bake.py verify --eye X,Y,h --at X,Y,h --light sky` writes `out/verify.png`, lightmap times albedo on the left, a fresh Cycles render on the right, and prints the difference.

## What the viewer must know
- Texel to light: `E = pow(texel.rgb * texel.a, 3.0) * range`, linear data, no sRGB. Alpha is a smooth local maximum, stored lossless and not premultiplied; it keeps dim rooms in the top 8-bit codes. Decode per texel at full atlas size, before filtering. `E` is true irradiance, so outgoing radiance is `albedo / PI * E`: a three.js lightMap with intensity 1.
- `flipY = false`, UV set 1. No mipmaps, or LOD 2 at most: charts have about 4 px of padding.
- `layers` add up. `open` (`int` and `fix` only) is lit with the roof, the ceilings and all of groups `ceil` and `roof` away, under a uniform white sky of radiance 1, no sun, 3 bounces. Use it for dollhouse and plan views, or a few percent as fill. Ceilings hold soft occlusion within 3 ft, scaled to 0.8 of the median room value. `furnao` (atlas `int` only, `"multiply": true` in the manifest) is a factor 0 to 1. The shell is baked without furniture; multiply by `furnao` while furniture is shown.
- Extras `lm` names the atlas. Empty or missing: light it from the environment (glass, water, screens, instanced plants).
- Extras may sit on a parent: doors, and any node with extra props, are an outer node (name, extras, pivot on the hinge) with one unnamed child that has the mesh. A mesh with several materials arrives as several three.js meshes under one Group.
- UV0 is in feet, snapped to 1/256 ft. It is all zero where neither the material nor a finish slot has a texture.
- Repeated scenery uses EXT_mesh_gpu_instancing: one node per tag, one label for all copies.

## How it works
- Meshes with the same group, component, label, room and slot are joined. Doors and objects with extra props stay alone. Shared meshes are instanced for scenery (3 or more copies, over 1,500 triangles in total) or very heavy repeats, otherwise made unique so each copy has its own light.
- Atlases: `int` = shell and ceilings inside rooms; `fix` = fixtures, furniture, doors, lights; `ext` = roof, site, and anything outside the envelope.
- UV1 comes from xatlas, scaled by a target density per object (`density()`, `ext_density()`), then fitted to the atlas.
- Fiddly parts (wires, slats, handles: narrower than about 3 texels) get no chart. Each 2.5 ft cell of them (7 ft outside) shares one 8x8 patch, an octahedral map of light by normal direction, fitted from 64 samples on the real surfaces. The viewer needs no special case. Light does not vary within a cell, only with direction.
- Materials are plain diffuse stand-ins with the average texture colour. Glass, screens, water, sheers and lamp shades let part of the light through (`THROUGH`). Sun and sky come from `lighting()` in `shot.py`. Emissive materials do not light the bake; use `area_light`.
- `wall_tops` (section caps) get no lightmap and do not shadow the bake. Sky portals were tried and removed: no less noise, twice the time.
- Each layer is direct light plus radiosity. Direct light is baked first. Then the lit scene is kept in half-size lightmaps and glows (albedo times light), and each of `ROUNDS` = 7 rounds gathers it with one ray per sample. A final gather at full size makes 8 diffuse bounces. Plain path tracing found the small windows too rarely, which is what mottled dim rooms.
- Direct and gathered light are denoised apart; gathered light on wide charts at half resolution.
- `valid` is a short AO bake that finds texels buried in other geometry. They are filled from their neighbours before denoising (OIDN lightmap filter), so they do not bleed.
- Thin charts (trim, frames, mantels) are smoothed in the real world instead: each texel averages its nearest neighbours in the same plane facing the same way, across chart borders (`narrow()`).
- Final run: about 2 hours on two free cores, 3 GB peak. Draft: 28 minutes. Expect up to 30 MB of lightmaps for desktop and about 9 MB for phones.
