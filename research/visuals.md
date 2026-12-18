# Visuals research: flashing, lighting, textures

Three reviews of `app/scene.js` run on 2026-12-18, and what was done with each. The viewer uses three.js r128 from cdnjs with no add-ons, so everything here stays inside `three.min.js`.

## 1. Flashing surfaces (z-fighting)

Method: the scene was built headless and every pair of triangles was tested for being coplanar (within 0.02 ft), overlapping in area, facing the same way and exposed.

Findings, largest first:

- Door casings shared a plane with the wall end they wrap, on every door (about 100 sq ft). Fix: casings sit 0.02 ft into the opening; heads start at 6.78 ft.
- Window sill tops were level with the stucco below the opening on ten windows. Fix: sill top raised 0.02 ft.
- About ten interior walls were drawn twice, once by each adjoining room (about 1,040 sq ft). Same paint, but box-relative UVs put the texture out of phase. Fix: wall requests are collected, sorted tallest first, and a wall already drawn in the same place is skipped; side-face UVs are anchored to world coordinates.
- Baseboard ends sat on wall ends at every opening. Fix: baseboards are 0.01 ft short at each end.
- Smaller pairs: arched-window infill against the frame, bay ceiling patches, floor patches 0.022 ft above floors, the tub-bath mirror, the shower accent band, the fireplace box sides, the front-door glass ovals, the linen closet panel.
- Tall walls were built from 2 ft pieces above 8 ft, which left hairline seams once per-pixel lighting was on. Fix: the part above 8 ft is one mesh whose top follows the roof slope.

Global measures and why:

- Camera near and far: tightened and set per mode (0.3 ft in walk, 1.5 ft otherwise). This helps near-coplanar pairs at distance; it does nothing for exact overlaps.
- `logarithmicDepthBuffer`: not used. It does not separate equal depths, costs fill rate, and its fallback breaks on large triangles near the camera.
- `polygonOffset`: a two-step ladder. Trim, doors and casings are pulled forward (-1, -2); other opaque materials are pushed back (1, 1), which also stops the edge lines stippling.

Still open, in files the visuals lane does not own (`app/data.js`): the kitchen stops 0.2 ft short of the family room, the vestibule and Bedroom 4 rectangles overlap by 0.1 ft, and two foyer floor patches overlap by 0.2 ft.

## 2. Lighting

Findings in the old setup: Lambert materials are lit per vertex in r128, so point lights on box walls look wrong; glass panes cast shadows, so no sun reached interior floors; shadow bias was large enough to detach shadows from window frames.

What was adopted:

- sRGB output with ACES filmic tone mapping. r128 has no colour management, so every material and light colour is converted to linear and canvas textures are tagged sRGB. Tone mapping is switched off in the heat-map mode so status colours stay saturated.
- `MeshStandardMaterial` everywhere, with roughness per surface.
- A gradient sky dome, and an environment map built from the same gradient with `PMREMGenerator` (a small in-memory scene with a bright disc for the sun). Environment strength drops to 30 percent in walk mode because it is not occluded by walls.
- Sun about four times the sky fill; shadow box fitted tightly to the house and pool; transparent panes no longer cast.
- Walk mode: a pool of warm point lights (6, or 3 on touch devices) that moves to the fixtures nearest the camera, one spot under the skylights and one fill at the sliders, none casting shadows.
- Contact shading: one merged mesh of soft dark strips where interior walls meet the floor.

Not adopted: wall ambient occlusion through `aoMap`, which needs a second UV set on every box.

## 3. Textures

All main surfaces are generated at load on canvas from a seeded, tileable fractal noise, each as an albedo plus a height map used as `bumpMap`: floor tile with recessed grout, cut-pile carpet, orange-peel wall paint, textured ceiling, stucco, architectural shingles in stepped courses, broom-finished concrete, knockdown pool deck, St. Augustine grass, veined quartz, shaker cabinet doors, subway tile and pool water. Sizes are 256 or 512 px; build time was about 0.6 s in Node.

Repetition on large surfaces is broken up in the shader (`onBeforeCompile`): albedo is multiplied by two rotated samples of one shared low-frequency noise texture. No second UV set is needed.

The roof's texture coordinates were changed so shingle courses step downhill on every slope.

## Limits of the testing

Everything was checked as still frames in a software renderer. Flashing only shows in motion, and frame rate on real devices was not measured.
