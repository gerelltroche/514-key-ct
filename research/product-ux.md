# Product and UX research for the house app

What this file is: the conclusions of four research passes (buyer needs, owner needs, 3D viewer UX, information surfacing) that shaped the app's Buying and Owning modes, recovered from the chat in which they were run. The full research notes were saved in that session's workspace (`research_notes/Home twin product UX/`, including `3d_viewer_ux.md` and `information_surfacing.md`) and are not in this repo.

Last updated 2026-12-18.

## Product aim

The app serves a buyer first (finding a house's weak spots before closing) and then the owner (keeping track of everything in the home). The brief for the redesign was that the first version read as a proof of concept: 3D navigation needed to improve, information was hard to reach, and it was not obvious what was available.

## Buyer needs: conclusions

- Buyers mostly regret the costs that show up after purchase, not defects the inspection missed.
- In Florida the binding constraint is whether the house can be insured.
- So the buyer view opens on a short verdict: what it costs to fix now, the expected spend over the next five years, and how many items could block insurance.
- Below the verdict, each finding gets a suggested action (negotiate, ask the seller to fix, budget, monitor) and a note on how sure the underlying data is.

## Owner needs: conclusions

Existing home-management apps are item vaults or binders and none is spatial, so the 3D model is the differentiator. Owner mode priorities, in order:

1. A pre-filled register of every component with its age, expected life, and how sure the date is.
2. A one-tap emergency card showing the water shutoff, breaker panel, A/C disconnect and gas shutoff in the model.
3. A "needs attention now" home screen.
4. A maintenance calendar fitted to this house and climate, with the reason for each task.
5. A replacement forecast and yearly budget.
6. Service history, documents, and reference facts such as filter sizes and paint colors.

Recommended to leave out: a contractor marketplace, home-value estimates, and contents inventory.

## 3D viewer UX and information surfacing

The written conclusions of these two passes were not summarized in the chat; only their research questions and the resulting build are recoverable.

Questions the 3D viewer pass covered: how leading consumer viewers handle navigation (dollhouse, floor plan, walk mode and the transitions between them), camera control mappings for mouse, trackpad and touch, clamping so users cannot get lost, fit-to-selection and reset, and how cutaways, wall hiding and see-through modes keep interiors readable.

Questions the information-surfacing pass covered: overview-first dashboards, the anatomy of a findings list (severity levels, sort order, cost and urgency, next action, completion state), keeping a list and a 3D canvas in sync, communicating uncertainty and provenance to lay users (verified versus reported versus estimated), timelines with lifecycle bars, navigation for a two-mode product, and accessible status color.

What was built from them:

- Buying mode: four numbers up top (items to act on now, likely five-year replacement spend, insurance items, parts with no date), 15 numbered findings ranked Act now / Plan for it / Keep an eye on it, each with why it matters, what to do, who to call, a cost range and what is verified versus reported or estimated. Pins on the model carry the same numbers; a pin or list row flies the camera there and opens the detail card. Each finding can be marked Open, Asked or Resolved.
- Owning mode: an upkeep list of 16 tasks with reasons and next-due dates, a 20-year replacement chart with cost ranges, eight emergency cards that fly to the spot, reference facts to fill in, and a service log.
- 3D navigation: three views (3D, Floor plan, Walk; in Walk you click the floor to move and a small map shows where you are), four wall settings (Solid, Roof off, Cutaway at about four feet, See-through), room labels with name and size that zoom to the room, smoothed and limited camera movement, double-click to zoom to a part, and Reset.

## Known gaps at the time of writing

- Saving of ticks and notes was not tested.
- Later feedback on the model: some surfaces flash where faces overlap, and it still reads as a CAD drawing rather than a realistic house. Work on overlapping surfaces, lighting and textures was under way in the original chat.
