# Adding a piece of furniture

Everything the owner can put in the house comes from this folder. One group is three files:

| file | holds |
|---|---|
| `<group>.json` | the facts: id, name, size, styles, colours, places to put things or lie down |
| `<group>.py` | the shapes: `ITEMS = {id: function}` |
| `<group>_materials.json` | extra colours and fabrics, only if the house materials do not have them |

Optional: `<group>_textures.py` draws fabrics and prints into `app/v2/assets/items/tex/`.

## Steps
1. Add an entry to `<group>.json` (or start a new group: any `<name>.json` plus `<name>.py` here is picked up). Fields are in `../OWNER.md` section 5.
2. Write a function in `<group>.py` that builds the piece with `itemkit.py` and returns its parts. End with `return fit([...], w, d, h)`: it centres the parts and trims the last few percent to the exact size.
3. `python3 tools/v2/items/build_items.py --only my-id --check` until it says ok.
4. Shape first: `build_items.py --only my-id --look /tmp/look --views a,close,back,low --fast` draws untextured sketches in a second each.
5. `python3 tools/v2/items/build_items.py --only my-id --thumbs` writes the GLB, the thumbnail, `app/v2/catalog/catalog.json` and the colour swatches. Pieces that did not change are skipped. No app code changes.
6. Then the real look: `python3 tools/v2/items/snap.py my-id --view close --slots fabric=vel_ruby --size 500 --out /tmp/look` draws the finished GLB with its textures, about 4 seconds a picture. LOOK at a close view of every new piece. `--look` without `--fast` gives a Cycles picture instead (slow, takes the shared render lock).

Needs Python with `bpy` 5.x, numpy, scipy, Pillow, and Node with `tools/v2/pack/node_modules` installed (`npm ci` there).

## The frame
Feet. x is width, the front faces -y, z is up. Origin: middle of the footprint, on the floor. Wall items: middle of the back face, at y = 0. Ceiling items: the mounting point, everything hangs below z = 0. JSON sizes `w d h` are inches; `tops`, `seats` and `light` are feet.

- `tops`: flat places something can stand on. Height must match the surface within 3/8 inch.
- `seats`: soft places a dog can lie. `h` is the height of the cushion in the middle, `rot` the way the dog faces. Keep the rectangle inside the arms and in front of the back cushions. A standard poodle needs about 40 x 20 in to lie down, a shih tzu about 20 x 12 in. Dining chairs and stools have none on purpose.
- `free: true`: a sofa or desk that also looks right in the middle of a room, so it does not snap its back to a wall.
- `refs`: real products of about that size, only from pages that were opened. `seen` is the date of the copy we read. Leave out any size the page did not give.

## Shapes that look right
- Soft things: `cushion` (crown, bulging sides, piping, puckers, sag), `softbox` (frames, arms), `tufted` (diamond, biscuit, fluted; `place` wraps it round a curve), `puffpanel` (rolled arms), `tubshell`, `pillow`, `drape` (real cloth simulation, cached in `cache/`), `duvet`.
- Hard things: `slab` (tops with a worked edge), `wbox`, `bar`, `leg`, `pipe`, `lathe`, `loft`, `carcass`, `front` (drawers and doors with gaps), `pull`, `hairpin`, `castor`.
- `sharp(obj, 75)` for soft things: edges bent less than that shade smooth. Hard things use 38 unless told otherwise.
- `aim(sheet, out=True)` turns an open sheet's faces away from the middle.
- `slot(obj, 'fabric', 'Cushions')` makes a part recolourable. Model it in the first colour of the slot's list. Everything with the same slot and material becomes one draw call: aim for 2 to 5 per piece.
- Wood grain runs along v; `wbox`, `bar` and `slab` do this for you.

## What the checks mean
| message | usual cause |
|---|---|
| inside-out or open | an open sheet faces the wrong way, or a hole shows. Materials with "fabric" and a few other words are drawn on both sides and are not tested |
| share a plane and will flicker | two parts end at exactly the same height or depth: move one 1/16 inch |
| a part floats | it touches nothing that reaches the floor (or wall, or ceiling) |
| seat or top says h ... | the number in the JSON does not match the model |

## Thumbnails
`snap.py` draws them from the GLB that ships, with plain numpy: same camera, same light, same result on any machine. 400 px webp, transparent, with a soft floor shadow. Raise `VERSION` in it after changing the look and run `build_items.py --thumbs`: all of them are redrawn.

## What ends up in the file
One node per (slot, material) with extras `slot` and `l`, positions in three.js axes, UVs in feet, and soft shading in `COLOR_0` (1 = open, 0 = closed in), which the engine uses to dim the light, not to tint the colour. Large flat faces are split only where the shading changes. Build facts are kept in `built/<id>.json`; delete one (or use `--force`) to rebuild it. After changing what `build_items.py` writes, raise `PIPE` in it: everything is rebuilt.
