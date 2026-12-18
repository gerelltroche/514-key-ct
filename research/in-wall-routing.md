# How the estimated pipes and wires are routed

Last updated 2026-12-18. The routes in `app/scene.js` are estimates: nothing here was seen inside a wall or the attic. They follow the rules below, which come from three research passes saved beside this file in `research/routing/` (plumbing, electrical, builder), each with its sources and a confidence note per rule.

## Rules the model applies

1. Nothing runs through open room air, glass, a door or a window opening.
2. Long runs go through the attic, lying on the truss bottom chords. Over a vaulted room the run climbs to that room's ceiling and comes back down on the far side.
3. Supply pipes (2019 PEX re-pipe): the old under-slab lines and the garage manifold are abandoned. New 3/4 in. hot and cold trunks cross the attic and 1/2 in. branches drop inside interior stud walls behind each fixture.
4. A fixture on an outside block wall is fed from the nearest interior wall, then through its cabinet or tub deck. The block wall has only a thin furring space and a concrete tie beam on top, so it is the last choice.
5. The kitchen sink sits on a half wall, so its lines come down the full-height laundry wall and run through the base cabinets. The dishwasher feeds from the sink cabinet.
6. Wiring: every circuit leaves the top of the panel inside the garage back wall, crosses the attic and drops inside a wall beside the first box. On outside block walls the cable is in the furring space, beside openings and never across them.
7. Vent stacks rise inside wet walls and go out through the roof.

## What is still a guess for this house

- Where the water service enters and where the main shutoff is. The model ties in at the abandoned manifold in the garage wall; the research says a riser on an outside garage-side wall is also common.
- The primary shower bath vanity and toilet sit on the rear block wall with no interior wall nearby. They are drawn in the furring space and labelled least certain.
- The primary shower valve is drawn in the short wall beside the windows, matching where the shower head sits in the walkthrough video. The modelled shower head is still in front of a window.
- Circuit grouping, the meter-to-panel feeder path and the 1996 pool feed (its permit expired with no final inspection).
- No Centex plan, model name or same-plan house was found. County plans for the 1994 permit were probably destroyed under the state retention schedule; `research/routing/builder.md` has the two county addresses to ask.

## Checking the routes

`TW.routes` lists every estimated route as 3D points. A check run on 2026-12-18 sampled all plumbing, drain-vent and electrical routes every two inches and classed each point as under the slab, outside, attic, inside a wall, or inside a cabinet. One point of about 11,900 fell in open air: a two-inch gap between the laundry wall and the kitchen half wall in the model.
