# v2 graphics: contract between the parts

Goal: 514 Key Ct at archviz quality in a browser, on a phone too, and useful to people buying and then owning it.
v1 (`app/index.html`) stays as it is. v2 lives at `app/v2/` and reads the same facts (`app/data.js`, `app/data2.js`), which v2 never edits.

## Pipeline
    parts/*.py --build.py--> Blender scene --bake.py--> GLB + lightmap layers --> app/v2 (three.js, no build step)
- Python `bpy` 5.x is installed. `python3 tools/v2/build.py --parts x` builds; `tools/v2/shot.sh out.png --eye X,Y,h --at X,Y,h --parts x,shell --light day` renders.
- Box has 2 cores and 7 GB. Use shot.sh (it queues). Keep previews at or under 960x600 and 24 spp. Give the call a long timeout (600000 ms).
- Put scratch images in /tmp/claude-0/s/658635778087/scratchpad/<your-part>/. LOOK at your renders with Read, compare them with the photo, and iterate.

## Coordinates
Feet. x = X = north, y = Y = west toward the pool, z = height above finished floor. Front door faces -y. Same numbers as `app/data.js` (rooms, cuts, segs, envelope). Outside grade is about z = -0.4; lanai and pool deck about -0.1 to 0.

## Truth
Sources in order: photos in `app/photos/` (Seen), `research/house/*.md`, `app/data.js`, then v1's positions (`scratchpad/old_fixtures_reference.txt`). Do not invent facts about the house: detail level is free, claims are not. If a thing's position is a guess, say "(position approximate)" in its label. If data.js looks wrong, report it, do not edit it. No purchase terms, no buyer names, in anything.

## Parts (one author per file)
| file | owns |
|---|---|
| shell.py | slab, floors per room, interior wall faces per room, ceilings (vaults, trays, skylight wells), baseboards, plant shelf, chair rail |
| openings.py | windows, blinds, glass block, sliders, front doors, exterior doors, interior doors and leaves, casings, hardware |
| exterior.py | roof, ridge vents, skylight curbs, chase and cap, fascia, soffit, gutters, stucco outer walls with bands, gables, portico and columns, garage door outside, coach lights, house number |
| site.py | lawn, driveway, walk, street and cul-de-sac, fence, planting, palms, neighbours, A/C condenser, propane, meter, hose reel, hedge |
| pool.py | pool, spa, deck, lanai slab, posts and ceiling, screen cage, pool equipment pad, outdoor furniture |
| kitchen.py | kitchen, laundry |
| baths.py | bath3, bath4, both primary baths, walk-in closet and all wire shelving |
| living.py | fireplace (both faces), built-ins, mantels, wall grilles, return grille, switches and outlets, thermostat, smoke alarms |
| garage.py | garage interior, water heater, air handler, panel, manifold, opener, door tracks, attic hatch |
| furniture.py | staging as in the photos. group `furn`, comp None |
| lights.py | fans, chandeliers, pendant, vanity bars, cans, plus every `area_light` |

`shell.py` builds each wall with real openings from `H['cuts']`, `SEGS`; `openings.py` fills them. Interior partitions are 0.4 ft thick, exterior block 0.75 ft outside the envelope line. Interior face of outside walls sits on the envelope line.

## Rules for geometry
- Every mesh is `K.tag`ged: component id, plain-language label (what a person sees on tap), group, room, slot.
- Materials only by name through `K.M('name')`, from `app/v2/assets/materials.json`. Need a new one: add an entry (small atomic edit, valid JSON), and tell the lead. Never hand-build node trees in a part.
- UV0 is in FEET (kit does this). For rotated or curved things, make sure the UVs are not smeared; rebuild with your own feet-based UVs.
- Bevel everything a person gets close to (0.005 to 0.03 ft). Sharp CG edges are what made v1 look fake.
- No coplanar faces, no intersecting open shells, outward normals. Delete faces nobody can see (backs against walls): they waste lightmap space.
- Join small pieces of the same thing and room into one object. Target under 60 objects per part, and triangle budgets: shell 60k, openings 120k, exterior 80k, site 200k (reuse mesh data for repeated plants: linked duplicates), pool 80k, kitchen 90k, baths 90k, living 40k, garage 60k, furniture 200k, lights 50k.
- Door leaves are group `door`, one object per leaf, origin ON the hinge axis, with props `hinge_open` (radians about z from closed to as-built) so the viewer can swing them. Build them at the as-built (open) pose from data.js; exterior doors closed.
- Repeating objects share mesh data (`obj.copy()`), so the exporter can instance them.
- Group `roof` = everything lifted off with the roof; `ceil` = ceilings and what hangs from them that must vanish in dollhouse view; `light` fixtures' own geometry is `ceil` when it hangs from a ceiling.

## Lighting layers (light adds up, so bakes are separate and mixed live)
`sky` (blue sky only), `day` (sun from the southeast, high), `gold` (late sun from the west-southwest, low, through the sliders), `lamp` (every area_light). Lightmap = irradiance without albedo, so finish swaps keep working.

## Files the viewer loads (written by bake.py)
- `app/v2/assets/house.glb`: meshopt-compressed. Node `extras` = the tag props. Attributes: POSITION, NORMAL, TEXCOORD_0 (feet), TEXCOORD_1 (lightmap). Material names are the materials.json names; the viewer builds the materials itself.
- `app/v2/assets/materials.json`: name -> {color, rough, metal, tex, tile:[ft,ft], normalScale, transmission, ior, opacity, emissive, emissiveStrength}
- `app/v2/assets/tex/<tex>_{a,n,r}.webp`: albedo sRGB, normal (GL, +Y), roughness. Repeat = 1/tile.
- `app/v2/assets/lm/<atlas>_<layer>.webp` and `lm/manifest.json`: {"atlases":{"int":{"size":2048,"layers":{"sky":{"file":"int_sky.webp","range":R}}}}}. Decode: irradiance = pow(texel, 3.0) * range (cube-root encoded, no sRGB). Node extras `lm` = atlas name; objects without it are lit by the environment. A `_s` half-size file sits beside each for phones.

## Git
Only the lead commits, pushes or switches branches. Edit only your own files.
