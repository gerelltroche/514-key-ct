# Owner mode: shared contract

v2 becomes the app for the people who OWN the house and live in it for years. Quality bar: a product that lasts. Everything is data plus small modules, so adding an item, a style, a panel or a dog trick later is a small change. Read `CONTRACT.md` and `VIEWER.md` first; everything there still holds (coordinates, truth rules, vendored files, no build step, relative URLs, works offline).

## 1. Privacy (hard rules)
- Repo and site are PUBLIC. The inspection report is private and marked non-transferable by the inspector. Nothing from it may appear in any file under this repo: no findings, no numbers, no wording, no "for example" that echoes a real finding, not in tests, comments or docs either.
- Private content lives in `/home/claude/private/` and reaches the app only as a "private pack" JSON the owner opens on their own device (kept in that browser). Quotes, contacts, costs paid, notes and photos are also device-only.
- No names of the owners, purchase terms, phone numbers or emails in the repo. The dogs' names (Mud Puddle, Risa) are fine.
- Never copy the wording of the inspection report. Summarise in plain words.

## 2. Who owns what (edit only your own files; ask the lead for anything else)
| agent | files |
|---|---|
| inspection | `/home/claude/private/**` only. Sole user of the Chrome browser |
| engine | `app/v2/engine/**` except `dogs.js`, `app/v2/dev.html` |
| pipeline | `tools/v2/items/{build_items.py,itemkit.py,README.md}`, `app/v2/assets/items/**`, `app/v2/catalog/**`, plus the `seating` group |
| modellers | `tools/v2/items/<group>.py`, `<group>.json`, `<group>_materials.json` |
| ui | `app/v2/ui/**` except `furnish.js`, `dogs.js`, `furnish.css`; `app/v2/index.html` |
| furnish | `app/v2/ui/furnish.js`, `ui/dogs.js`, `ui/furnish.css`, `app/v2/catalog/layouts/*.json` |
| dogs | `app/v2/engine/dogs.js`, `app/v2/assets/dogs/**`, `tools/v2/dogs/**` |
| lead | everything else: git, house rebuild and bake, `tools/v2/parts/**` |

Only the lead uses git. Do not start, stop or kill other people's processes.

## 3. Shared machine
2 cores, 7 GB, no GPU. Blender renders AND browser runs both take the lock: `flock /tmp/v2-render.lock <cmd>` (`shot.sh` does it already). Hold it briefly: small images (up to 960x600), few shots per run, always a timeout. Use `?quality=low&pr=1` unless you are judging looks. Static server is already up: `http://localhost:8101/v2/` (serves `app/`, no cache). Playwright: `NODE_PATH` works from any directory, launch args `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`. A full page load takes about a minute in software, so test logic in plain node or a tiny page where you can. Scratch: `/tmp/claude-0/s/658635778087/scratchpad/<your name>/`. LOOK at your images with Read.

## 4. Units and placement
Plan feet: X north, Y west (pool), h up. three.js is (X, h, -Y). An item's local frame: origin at the centre of its footprint on the floor (wall items: centre of the back face; ceiling items: ceiling mount point), its FRONT faces local -y in Blender (plan -Y, toward the street) at rot 0. `rot` is degrees counterclockwise seen from above (three.js `rotation.y`). Catalog sizes are INCHES, everything else feet.

## 5. Furniture catalog
Models are ORIGINAL designs. Research real pieces (IKEA, Article, West Elm, Crate & Barrel, CB2, Target, Wayfair, Ashley ...) for true sizes, proportions, construction and what people actually buy in each style, then design our own piece of that type at those sizes. Do not replicate a recognisable product or designer icon (no Eames, Noguchi, Togo, POANG look-alikes), and use no brand or product names in ids, names, labels or textures. Real products appear only as text in `refs`: "about this size, on sale now", each opened on the store's own page or in search results; never invent a product, size, price or URL.

`tools/v2/items/<group>.json`: list of
```
{ "id": "sofa-low-3", "n": "Low three-seat sofa", "cat": "sofas", "styles": ["minimal"], "blurb": "one plain sentence",
  "w": 90, "d": 37, "h": 30,                      // inches, true overall size of the model
  "place": "floor|rug|wall|top|ceiling",          // top = sits on another item's top or a counter
  "slots": [{ "slot": "fabric", "n": "Fabric", "opts": [["fabric_linen_oat","Oat linen"], ...] }],   // first = default; material names
  "tops":  [{ "x":0,"y":0,"w":4,"d":2,"h":1.4 }],  // feet, local: flat surfaces things can stand on
  "seats": [{ "x":0,"y":0.1,"w":6,"d":2,"h":1.35,"rot":0 }], // feet, local: soft places a dog could lie; rot = way it faces
  "light": { "at":[0,0,4.8], "lm": 800, "k": 2700 },  // lamps only
  "resize": { "w":[60,120], "d":[30,45] },        // optional: sizes a stretch still looks right (tables, rugs, curtains, beds no)
  "clear": { "front": 30 },                       // inches people need in front of it
  "price": [600, 1400], "refs": [{ "n":"...", "store":"...", "w":0,"d":0,"h":0, "price":0, "url":"https://...", "seen":"2026-12-22" }] }
```
Categories: sofas, chairs, tables, beds, storage, desks, lighting, rugs, decor, plants, media, outdoor, kids-pets. Styles: `minimal`, `maximal`, `midcentury`, `coastal`, `retrofuture` (an item may have several).

`tools/v2/items/<group>.py`: `ITEMS = { id: function }`. Each function builds its meshes with `tools/v2/kit.py` helpers in the local frame, in feet, tags the swappable parts with `slot`, and returns the objects. UV0 in feet. Bevels everywhere a hand would touch; cushions look stuffed (real curvature, piping, seams, slight sag), fabrics drape. Budget: 3k to 25k triangles each, hero sofas up to 40k. New materials go in `<group>_materials.json` (same fields as `app/v2/assets/materials.json`); reuse existing ones first. Preview with your own small bpy scene under `flock`.

`build_items.py` (pipeline) checks sizes against the JSON (within 0.5 in), adds ambient occlusion, writes `app/v2/assets/items/<id>.glb` (meshopt), a `<id>.webp` thumbnail (320 px, neutral ground, consistent camera), merged `assets/items/materials.json`, and `app/v2/catalog/catalog.json` `{v, cats:[{id,n}], styles:[{id,n,blurb}], items:[...]}`. Target: typical GLB under 150 kB.

## 6. Engine API for owner mode (added to `E`)
```
E.items.ready()                    // Promise<catalog>; loads catalog.json on first use, never at page start
E.items.catalog
E.items.add({ item, X, Y, h?, rot?, slots?:{slot:material}, size?:{w,d,h}, on?:iid, id? }) -> Promise<iid>
E.items.add({ box:{ n, w, d, h } , X, Y })          // plain box "something I already own"
E.items.update(iid, patch)  remove(iid)  duplicate(iid)  get(iid)  list()   // list() is plain JSON, the saved form
E.items.set(list)  clear()  undo()  redo()  canUndo  canRedo
E.items.place(itemId | {box})      // start placing: ghost follows the finger or the view centre, lands in the current room
E.items.select(iid | null)  selected   rotate(iid, deg)   nudge(iid, dx, dy)
E.items.status(iid) -> { hit, touching:[iid], room, clear:{n,s,e,w}, blocksDoor: [..], tight: bool }
E.setArrange(bool)                 // furniture mode: tap selects, drag moves, two-finger twist or the ring rotates; camera still works on empty space
E.items.occupancy(cell, radius) -> grid for path finding;  E.items.seats() -> [{iid, X,Y,h,w,d,rot,item,room}] in world plan feet; E.items.windows() -> [{id,room,X,Y,rot,n}] places to look outside from
events: 'items' {why:'add|move|remove|slot|set|undo', iid}, 'itemselect' iid|null, 'itemblocked' {iid, why}
E.addActor({ update(dt) -> bool active, dispose() })   // per-frame hook; returning true keeps frames coming, the engine sleeps otherwise
E.actorMaterial(def, opts), E.shadowBlob(...)          // lighting for things that move: room probe irradiance plus soft contact shadow
```
Rules: snaps gently to walls (back to the wall), to other items' edges and to 15 degree steps, with a way to override; rugs go under, `top` items stand on tops and move with them, `wall` items stay on the wall they are dragged along, `ceiling` items hang. Collisions warn, never forbid. Everything works in walk, dollhouse and floor plan views, in all light presets, in x-ray (hidden) and with a cut plane. Item lamps give real-looking light at night.
Staged furniture is being removed from the house model by the lead; until then call `E.setFurniture(false)`.

Dogs: `E.dogs.set({ mud:{ on, mode, coat, spot }, risa:{...} })`, `mode`: `'walk'` (wander the house), `'couch'` (lie on furniture), `'spot'` (go to the favourite place and lie or sit, looking out a window), `'mix'` (a believable day of all three). `E.dogs.spots()` -> suggestions, `E.dogs.pickSpot(id)` -> next floor tap sets it (event `dogspot`), `E.dogs.call(id, [X,Y])`, `E.dogs.find(id)` (camera goes to the dog), event `dog` {id, doing}.

## 7. Saved data (`ui/store.js`, one JSON document, versioned)
```
{ v: 2,
  issues: { "<id>": { st:'todo|quotes|booked|done|watch|skip', sev?, note, due?, paid?, done?, log:[{d,t}], quotes:[Quote], photos:[key] } },
  mine:   [ Issue ],                      // added by the owner
  people: [{ id, n, trade, phone, email, note }],
  jobs:   [{ id, n, trade, issues:[id], st, date?, quotes:[Quote], note }],   // one visit covering several issues
  layouts:[{ id, n, style?, at, items:[...] }], layout: id|null,
  dogs: {...}, tasks, facts, found, checks, finishes, boxes }     // the last six carry over from v1
Quote: { id, who, person?, amt|null, lo?, hi?, d, exp?, st:'asked|in|yes|no', covers:[issueId], inc, note, photos:[key] }
```
Migrates from v1 without losing anything. Photos and PDFs are blobs in IndexedDB (images shrunk to 1600 px). Export and import carry everything; import shows what will change before replacing.

### Private pack (file the owner opens; kept under its own key, never mixed with their own edits)
```
{ "app":"514-key-ct", "kind":"private-pack", "v":1, "made":"YYYY-MM-DD",
  "sources":[{ "id":"home", "n":"...", "d":"YYYY-MM-DD", "by":"..." }],
  "issues":[Issue], "comps":{ "<compId>": { "specs":[["Brand","...","source id"]], "yr":2022 } },
  "answers":[{ "f":"F4", "st":"settled|worse|same", "t":"what is now known" }],  // updates to the public findings in data2.js
  "good":[ "plain sentences: what is in good shape" ], "watch":[...], "asks":[{ "who":"...", "t":"question still open" }] }
Issue: { "id":"i-...", "ref":"source id + item number", "t":"short plain title", "sys":"H.systems id", "c":"component id|null", "room":"room id|null", "at":[X,Y,h]|null,
  "atSure":"seen|likely|unknown", "sev":1..4, "why":"", "do":"", "trade":"trade id", "diy":bool, "safety":bool,
  "cost":{ "lo":0,"hi":0,"src":"...","note":"" }|null, "group":"id of a job that should be done in one visit"|null, "links":["F7"], "photo":"where to look in the report" }
```
Severity: 1 Do first (safety, or active water or damage getting worse), 2 Do soon, 3 Plan for it, 4 Keep an eye on it. A new pack replaces the old pack; the owner's own statuses, quotes and notes stay, matched by issue id.
Trades: roof, plumb, elec, hvac, pool, gas, chimney, window, tree, garage, gutter, handy, gc, carpenter, concrete, paint, mold, irrigation, yard, screen, engineer, self.

## 8. Voice
Short plain words, for busy people reading on a phone. Say what to do. No jargon without a few words of meaning, no exclamation marks, no emoji. Estimates are always labelled as estimates and never look like quotes. Accessible: 44 px targets, contrast AA, keyboard works, reduced motion respected.

## 9. Reporting back
Finish with: what works (and how you checked it), what does not, files touched, anything another agent needs to know. Be exact about what you did not test.
