# 3D viewer UX for a single-house web app (three.js): navigation, layers, selection, mobile

Reading notes for the report writer:
- "Cited Findings" are things I read on the linked page in this session. Numbers there are sourced.
- "Inferences" hold my recommendations. Any number in an Inferences block is MY RECOMMENDATION, not a sourced value, unless it repeats a cited number.
- Several vendor help pages (Autodesk, Speckle, Matterport) describe features but give few numbers (no tween durations, opacities, FOV). Those absences are listed under Gaps rather than filled from memory.

## 1. How leading consumer and BIM viewers handle navigation (Matterport, Zillow, Autodesk, Speckle, Sketchfab)

### Takeaway
The consumer leaders converge on three linked views (3D overview "dollhouse", 2D floor plan, inside/walk view) switched from one bottom bar, with labelled rooms and click-a-floor selection; BIM viewers add Home, Fit, ViewCube, Section, Explode, a model browser and a properties panel. Usability research says the 3D view is a secondary tool that people open for specific questions, so it must be fast to operate and show details by default.

### Cited Findings
- NN/g qualitative study (16 users): virtual tours work best as a secondary or tertiary source after photos, descriptions and video; many users called a tour "nice" but did not use it, or used it late. — [NN/g, Virtual Tours](https://www.nngroup.com/articles/virtual-tours/)
- Users treated the tour as a cost-benefit decision: photos first because they are quick and give direct access to a specific view; the 3D tour once they wanted details. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- What users checked in 3D tours of homes: room-to-room flow, room size, condition of windows/floors/molding, appliances, outlet count, light and views, furniture fit. One user found a bedroom "much smaller" in 3D than in photos. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Home buyers wanted outlet count, sound insulation, and appliance brand and age; users wanted basic dimensions (room size, ceiling height) shown by default rather than through a measuring tool. NN/g's recommendation is to provide such details by default ("better than reality"). — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Movement was slow and effortful; turning around was worst (one user needed 8 swipes to turn 180 degrees). Raising pan sensitivity made tours twitchy and dizzying. Gyroscope camera control was described as nauseating and tiring. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Users often did not know which room they were in or what was nearby. Floor circles/arrows were read as "move here" but the destination was unclear; on mobile, clustered arrows hurt clarity. Labels should sit on thresholds between rooms. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Linear access (walk room to room) was slow when users wanted to jump between floors. A bottom filmstrip of labelled images allowed teleporting but was often ignored until pointed out. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Floor plans and dollhouse views gave context and faster navigation but were buggy/stuttering; users lost spatial awareness when zooming; after returning from dollhouse to inside view users were sometimes placed facing a wall and needed seconds to reorient. Zillow's text labels plus bottom filmstrip were cited as clearer. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- The initial "wow" faded within seconds on many tours; tours held attention longer when curated, low-effort and annotated with narration or text. A single well-annotated zoomable image tour was among the best received. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Matterport dollhouse upgrade: room/area labels now appear in Dollhouse view (previously Floor Plan only); a floor can be selected by clicking/tapping it from the side while the traditional floor selector remains; touch controls were improved (no detail). Labels are on by default for spaces created after July 8. — [Matterport blog, Dollhouse upgrade](https://matterport.com/blog/dollhouse-view-just-got-upgrade)
- Matterport Showcase refresh: Dollhouse / Floor Plan / Inside open from a panel along the bottom instead of a side panel that covered content; all tools sit in one bottom toolbar with the most-used visible and the rest in a labelled menu one tap away; starting a measurement hides the rest of the toolbar and shows a small set of labelled buttons; plugins include Minimap and Compass; every button has a label and clearer shapes/states. Stated rationale: the tools existed but were hard to find. — [Matterport blog, Refreshing the way to explore](https://matterport.com/blog/refreshing-the-way-to-explore-your-digital-twins)
- Matterport keyboard (user manual quoted in a 2014 community thread, so dated): walk-through uses WASD to move and mouse/arrow keys to look; dollhouse uses A/D and W/S to pan (W/S zooms when tilted), left/right arrows rotate, up/down tilt; viewers click Floor Plan/Dollhouse bottom-left, then click to "fly in". — [We Get Around Network thread](https://www.wegetaroundnetwork.com/topic/58/instructionshelp-using-player)
- Zillow: listing photos are placed on the interactive floor plan and linked with the 3D tour so shoppers move between photo, plan and tour. Zillow survey figures (Consumer Housing Trends Report, fielded Mar-Aug 2021): 56% of buyers agree they wasted time on homes they would have skipped had they understood the floor plan; 74% agree a dynamic floor plan helps them decide; 81% of buyers are more likely to visit a home whose listing had a floor plan they liked. Vendor press release, so treat as marketing-sourced. — [Zillow press release, June 2022](https://zillow.mediaroom.com/2022-06-15-Zillow-expands-and-improves-AI-powered-interactive-tours,-helping-home-shoppers-move-with-speed-and-confidence)
- Autodesk Viewer tool set: Orbit, Pan, Zoom, First Person, Fit (make entire design visible), Home (return to default state and camera angle), ViewCube (clickable/draggable, top-right), Section (plane along an axis or a box), Explode, Model Browser (click, search, hide parts), Properties, Measure, Settings (can lower quality for performance, change background). — [Autodesk Viewer tools](https://help.autodesk.com/cloudhelp/ENU/ADSKVIEWER-Help/files/ADSKVIEWER_Help_AutodeskViewerTools_html.html)
- Autodesk Model Coordination: right-click context menu offers Show Properties, Isolate ("hides the rest of the model by making it transparent"), Hide selected / Show all, Focus (zoom to selection), Pivot (use selection as pivot), Section Box / Section Plane from the selected object. Fit to View zooms to the selection, or to all visible elements if nothing is selected. Toolbar sits at the bottom of the viewer. — [Autodesk Model Coordination viewing toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)
- Sketchfab defaults: orbit = left-drag / 1 finger; pan = right-drag, Shift+left-drag / 2 fingers; zoom = wheel, pinch, Ctrl+left-drag. Double-click on model zooms to that spot and sets the pivot there; double-click on background zooms out and re-centres with the pivot at the bounding-box centre. Annotations step with J/K or PageUp/PageDown. — [Sketchfab help, navigation](https://help.sketchfab.com/en/articles/16152696)
- Speckle viewer: Filters panel (property cards combined with All/Any, colour by values), "Show all" to restore hidden/isolated objects, an Elements table where selecting a row inspects it and double-clicking frames it in the scene, section planes added by clicking a surface or XY/XZ/YZ presets (Esc to exit), measure tools (Esc to exit, Ctrl/Cmd+Z to undo). — [Speckle docs, exploration](https://docs.speckle.systems/3d-viewer/exploration)

### Inferences
- Default camera recommendation: open on a 3/4 exterior "dollhouse" view (not first person), because dollhouse/plan gives the context users lacked in NN/g's study, and because inside-view movement was the most painful part.
- Use the same three-mode model (3D overview, plan, walk) with one persistent bottom mode switch; Matterport moved to exactly this after finding its tools were hard to discover.
- What these products avoid, by observation of the docs: free-fly cameras with roll, modes without an exit, and tool sprawl (Matterport hides the toolbar during measuring). This is my reading; no source states an "avoid" list.
- Because users arrive with a question (room size, appliance age, outlet count), answers should be reachable from a list/search and shown as labels by default, with 3D as the locator rather than the only route.

### Gaps
- No source read gave Matterport's or Zillow's transition durations/easing between dollhouse, plan and inside view. I did not find published numbers.
- Apple Maps / Google Earth, IKEA and Planner 5D were not researched (time budget); no findings to report.
- Matterport "Mattertag" behaviour (hover preview vs click) was not confirmed from a current primary help page; the Matterport support site was not fetched.
- The Matterport keyboard mapping comes from a 2014 forum quote and may be outdated.

## 2. Camera control specifics (mappings, zoom-to-cursor, damping, clamps, fit, home, tweens)

### Takeaway
Two mainstream three.js options exist: OrbitControls (simple; damping 0.05, zoomToCursor flag, angle and distance clamps) and yomotsu camera-controls (adds promise-based transitions, fitToBox/fitToSphere, boundary box, collision, smoothTime 0.25 s). The de-facto mapping across OrbitControls, camera-controls, Sketchfab is left-drag/1-finger orbit, right-drag/2-finger pan, wheel/pinch zoom, and double-click to focus.

### Cited Findings
- OrbitControls defaults: enableDamping false; dampingFactor 0.05; zoomToCursor false; minDistance 0; maxDistance Infinity; minPolarAngle 0; maxPolarAngle PI; rotateSpeed/zoomSpeed/panSpeed 1; screenSpacePanning true; autoRotate false; autoRotateSpeed 2 (about 30 s per orbit at 60 fps); minTargetRadius 0; maxTargetRadius Infinity, measured from a `cursor` Vector3. — [three.js docs, OrbitControls](https://threejs.org/docs/pages/OrbitControls.html)
- OrbitControls mapping: orbit = left mouse / one finger; zoom = middle mouse, wheel, two-finger pinch; pan = right mouse, left + ctrl/meta/shift, arrow keys, two-finger move. Damping and autoRotate require calling update() each frame. — [three.js docs, OrbitControls](https://threejs.org/docs/pages/OrbitControls.html)
- camera-controls defaults: smoothTime 0.25 s (approximate time to reach target); draggingSmoothTime 0.125; dollyToCursor false; maxPolarAngle PI; restThreshold 0.0025; boundaryFriction 0; boundaryEnclosesCamera false; infinityDolly false; colliderMeshes [] (collision uses 4 raycasters from the camera and may reduce performance). — [yomotsu/camera-controls README](https://github.com/yomotsu/camera-controls)
- camera-controls mapping: left = rotate, right = truck (pan), middle and wheel = dolly; one finger = rotate, two or three fingers = dolly + truck. — [camera-controls README](https://github.com/yomotsu/camera-controls)
- camera-controls methods: fitToBox(box3OrMesh, enableTransition, {padding..., cover}), fitToSphere, setLookAt(pos, target, enableTransition), rotateTo(azimuth, polar, enableTransition), reset(enableTransition), saveState(), setBoundary(box3) to limit the target. Transition methods return a Promise so they can be chained with await; `rest` and `sleep` events fire when motion ends. — [camera-controls README](https://github.com/yomotsu/camera-controls)
- Sketchfab double-click: on model = zoom there and set pivot; on background = zoom out, re-centre, pivot at bounding-box centre (acts as reset). — [Sketchfab help](https://help.sketchfab.com/en/articles/16152696)
- Autodesk: Home returns to default state and camera angle; Fit shows the whole design or the selection; ViewCube top-right; "Pivot" sets the orbit pivot to the selection. — [Autodesk Viewer tools](https://help.autodesk.com/cloudhelp/ENU/ADSKVIEWER-Help/files/ADSKVIEWER_Help_AutodeskViewerTools_html.html); [Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)
- Mapbox camera animation options: duration (ms), easing function, `essential` (if true the animation ignores prefers-reduced-motion, implying non-essential animations are skipped under that setting), flight `curve` where 1.42 is "the average value" from a user study, `speed` 1.2 = 1.2 x curve screenfuls per second, `around` keeps a location fixed on screen during zoom, `padding` shifts the view centre to account for overlays. — [Mapbox GL JS API, properties](https://docs.mapbox.com/mapbox-gl-js/api/properties)
- Material motion tokens: durations run 50-200 ms (short), 250-400 ms (medium), 450-600 ms (long), 700-1000 ms (extra long); duration should grow with the area/distance travelled; standard easing cubic-bezier(0.2, 0, 0, 1); emphasized decelerate cubic-bezier(0.05, 0.7, 0.1, 1). The page is internally inconsistent on some defaults. — [Material Components Android, Motion.md](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md?ref=androidweekly.io)

### Inferences (recommended spec; numbers are mine unless repeated from above)
- Library: use camera-controls rather than OrbitControls, because fit-to-object, boundary, and awaitable transitions are built in and are exactly the "polish" features.
- Mapping: left-drag / 1 finger orbit; right-drag or Shift+drag / 2-finger drag pan; wheel / pinch zoom with dollyToCursor = true (zoomToCursor in OrbitControls). Arrow keys orbit, +/- zoom.
- Clamps so nobody gets lost: maxPolarAngle about 85-88 degrees (never below ground); minDistance about 2 m; maxDistance about 2.5-3x the house bounding-sphere radius; setBoundary to the house bounding box expanded by about 2 m so the target cannot leave the house.
- Inertia: camera-controls smoothTime 0.25 s (sourced default) for programmatic moves is too abrupt for large jumps; use about 0.6-0.8 s for room/floor/system focus moves, 0.25 s for small nudges, 0.125 s dragging (sourced default). With OrbitControls keep dampingFactor 0.05-0.1.
- Tween durations aligned with Material's scale: UI panels 200-300 ms; camera move within a floor 500-700 ms; mode change (dollhouse to plan to walk) 800-1000 ms; never above about 1.2 s. Ease in-out or decelerate; keep the target object in frame for the whole move.
- Fit-to-selection: fitToBox with padding equal to visible viewport minus overlays (side panel/bottom sheet), mirroring Mapbox's `padding` idea, so the object is centred in the unobscured area.
- Home button always visible (Autodesk pattern); double-click on object = focus and set pivot, double-click on empty space = reset (Sketchfab pattern).
- A full ViewCube is an expert affordance; for home buyers use a small compass (north arrow, click to face north) plus four preset buttons (Front/Back/Left/Right or street-side names) and "Top/Plan".
- Plan view should be a true top-down orthographic (or very long lens) camera with rotation locked to 90-degree snaps.

### Gaps
- No authoritative source read specifies ideal tween duration/easing for 3D camera moves; Material tokens are for 2D UI and are used here by analogy.
- No source read for trackpad-specific mapping (two-finger scroll = pan vs zoom, pinch = zoom). Recommendation (mine): treat ctrl+wheel (browser pinch signal) as zoom and plain two-finger scroll as zoom too unless cooperative-scroll mode is on.

## 3. Floors, room focus, section/cutaway, exploded views, wall hiding, x-ray

### Takeaway
The proven readable-interior patterns are: pick a floor (click it or use a selector) and hide everything above; cut with a horizontal section plane; hide camera-facing exterior walls (The Sims "cutaway"); and ghost rather than delete context. BIM viewers expose section plane/box and explode as tools; games automate the wall hiding.

### Cited Findings
- The Sims 4 has three wall modes: Walls Up (all visible), Walls Cutaway (exterior walls that would block the camera plus all interior walls are hidden; other exterior walls stay), Walls Down (all walls hidden). A player request describes a wanted fourth mode hiding only walls blocking the current room, because Cutaway lets you see through the whole house. Source is a player forum post, not EA documentation. — [EA Forums post](https://forums.ea.com/discussions/the-sims-4-feedback-en/suggestion-new-walls-view-mode/13103932)
- Matterport: click/tap a floor from the side in dollhouse to select it; floor selector also available; room labels shown in dollhouse. — [Matterport blog](https://matterport.com/blog/dollhouse-view-just-got-upgrade)
- Autodesk: Section cuts along an axis with a plane or through a box; a selected object can be used to define the section box/plane; Explode separates geometry so parts can be seen. — [Autodesk Viewer tools](https://help.autodesk.com/cloudhelp/ENU/ADSKVIEWER-Help/files/ADSKVIEWER_Help_AutodeskViewerTools_html.html); [Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)
- Speckle: section planes are added by clicking a surface or via XY/XZ/YZ presets; a plane's handle can be dragged, the cut side flipped, cutting paused, handles hidden; Esc exits. — [Speckle docs](https://docs.speckle.systems/3d-viewer/exploration)
- Autodesk mini-map shows one level at a time and follows the camera's level; a levels dropdown moves between floors. — [Autodesk minimap](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/models-viewing-toolbar/Model_Coord_Minimap_Settings.html)
- NN/g: users wanted to jump between floors directly; room-to-room walking was slow. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)

### Inferences (recommendations; numbers are mine)
- Floor selector: vertical pill stack (Roof / Attic / 2 / 1 / Crawlspace or Slab / Site) at one screen edge; selecting a floor hides or lifts everything above it and tweens to a 55-65 degree pitched view of that floor. Also allow clicking the floor in the dollhouse (Matterport).
- Offer three wall modes with Sims naming logic: "Full" (walls up), "Cutaway" (default for interiors), "Open" (walls down / plan). Implement Cutaway two ways and combine: (a) horizontal clipping plane at about 1.2 m above the active floor (keeps window sills and counters readable); (b) per-wall test of wall outward normal against camera direction (dot product), fading camera-facing exterior walls to 0-15% opacity over about 150-200 ms with hysteresis so they do not flicker while orbiting.
- Room focus: clicking a room dims other rooms (for example to 25-35% saturation/opacity), fits the camera to the room box, shows the room's name, dimensions and ceiling height as an always-on label (NN/g: dimensions by default).
- Roof: a single "Roof on/off" toggle; default off once a floor is selected, on in exterior view.
- Exploded view: for one house the useful explode is vertical only (roof, attic, floors, foundation separated along Y by about 1.0-1.5x storey height) driven by one slider; do not explode horizontally. Treat it as secondary to the floor selector.
- X-ray: do not use a single global transparency slider as the main tool. Use "ghost context" (see section 4) tied to a system or selection, so there is always a clear subject.
- In three.js, use renderer.clippingPlanes / material.clippingPlanes for the cut and a stencil cap or dark cap colour on cut faces so walls read as solid poche rather than hollow shells.

### Gaps
- No official EA documentation of the wall modes was read; the description comes from one player post.
- I found no published numbers for wall fade opacity, cut height, or explode distances in any product; all are recommendations.
- Planner 5D / IKEA wall-hiding behaviour not researched.

## 4. Showing hidden systems (plumbing, wiring, ducts) clearly

### Takeaway
BIM viewers' standard answer is isolate plus ghost: show one set in full colour and render everything else faintly instead of removing it, with colour-by-property and a "show all" escape. Sources confirm the mechanism but not specific opacities or colour codes.

### Cited Findings
- Speckle FilteringExtension: isolateObjects(ids, ..., ghost = true) and setColorFilter(prop, ghost = true) ghost the non-affected objects by default; hideObjects defaults ghost = false; setUserObjectColors colours groups of objects efficiently; resetFilters clears everything. — [Speckle FilteringExtension API](https://docs.speckle.systems/developers/viewer/extensions/filtering-extension-api)
- Autodesk: Isolate "hides the rest of the model by making it transparent"; a "Ghost hidden objects" setting leaves hidden objects slightly visible; a GHOSTING preference toggles ghosting during search and isolate; object colours can be applied by property, file or model; transparent overlapping objects are drawn with order-independent transparency to avoid flicker. — [Autodesk Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html); [APS Viewer reference](https://aps.autodesk.com/en/docs/viewer/v7/reference/Viewing/)
- Speckle: only one filter card colours the scene at a time; "Show all" restores hidden and isolated objects. — [Speckle docs](https://docs.speckle.systems/3d-viewer/exploration)
- NN/g: buyers want facts like outlet counts and appliance age surfaced by default. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)

### Inferences (recommendations; all numbers and colours are mine)
- Layer panel with one row per system: Structure, Roof, Plumbing supply (cold/hot), Drain-waste-vent, Gas, Electrical, HVAC supply, HVAC return, Low-voltage. Each row: colour swatch, eye toggle, "solo" (isolate) button, item count, and a confidence badge.
- Solo behaviour = isolate with ghosting: soloed system at 100% opacity and saturated colour with depthTest off or a second pass so it shows through walls; building shell ghosted at about 10-20% opacity, desaturated, with edge lines kept at about 30-40% so rooms remain legible. One system at a time by default; multi-select as an advanced option.
- Colour coding by trade convention (my recommendation, not sourced here): cold water blue, hot water red, drain/waste green or brown, vent grey/purple, gas yellow, electrical orange/amber, HVAC supply cyan, return magenta/pink. Always pair with a legend and with a second cue (line style or label) so it is not colour-only.
- Confidence styling, critical for an estimated model: Verified (seen in photo/video/permit) = solid tube, full opacity; Inferred (typical routing) = dashed line (LineDashedMaterial) or striped tube at about 60% opacity; Unknown = dotted, about 35% opacity, with a "?" pin. Put the same three states in the legend and in every info card ("Estimated route, not verified").
- Flow direction: small arrowheads or an animated dash offset along the pipe at low speed; disable animation under prefers-reduced-motion and keep static arrows.
- Labels and leader lines: CSS2D labels at fixtures and endpoints only (water heater, panel, main shutoff, cleanouts, air handler), not along every run; cap to about 8-12 visible labels and cull by distance/occlusion.
- Give pipes/wires exaggerated display radius (for example min 3-4 px on screen) so they stay visible when zoomed out.
- Provide "Where is my...?" shortcuts: main water shutoff, electrical panel, gas shutoff, cleanout, attic access. These are the owner's highest-value lookups.

### Gaps
- No source read gives the actual ghost opacity used by Autodesk or Speckle.
- No source was found on uncertainty/confidence visualisation for building systems; dashed-for-estimated is a drafting convention applied by recommendation.
- Colour conventions for building services were not verified against a standard in this session.

## 5. Selection and information (hover, outline, cards, pins, list-to-3D linking, search)

### Takeaway
Viewers pair a searchable object list with the 3D view and make them bidirectional: select in list to inspect, double-click to frame; right-click or select in 3D to show properties/isolate/focus. NN/g's findings argue for labels and key facts visible by default rather than hidden behind tools.

### Cited Findings
- Speckle Elements table follows the active filters; selecting a row inspects the object, double-clicking a row frames it in the scene. — [Speckle docs](https://docs.speckle.systems/3d-viewer/exploration)
- Autodesk Model Browser lets users click on, search for and hide parts; Properties shows metadata; context menu on selection: Show Properties, Isolate, Hide, Focus, Pivot, Clear selection. Selection mode setting chooses whole model vs composite vs leaf part. — [Autodesk Viewer tools](https://help.autodesk.com/cloudhelp/ENU/ADSKVIEWER-Help/files/ADSKVIEWER_Help_AutodeskViewerTools_html.html); [Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)
- Sketchfab annotations are an ordered sequence stepped with J/K or PageUp/PageDown, each with its own camera view. — [Sketchfab help](https://help.sketchfab.com/en/articles/16152696)
- Matterport lets owners add tags and notes that viewers see; room labels appear in dollhouse. — [Matterport blog](https://matterport.com/blog/refreshing-the-way-to-explore-your-digital-twins); [Matterport dollhouse](https://matterport.com/blog/dollhouse-view-just-got-upgrade)
- three.js OutlinePass defaults: edgeStrength 3, edgeGlow 0, edgeThickness 1, pulsePeriod 0, visibleEdgeColor white, hiddenEdgeColor (0.1, 0.04, 0.02), downSampleRatio 2; takes a selectedObjects array. — [three.js docs, OutlinePass](https://threejs.org/docs/pages/OutlinePass.html)
- NN/g: precise tapping for measurement was "nearly impossible" on mobile and hard with a mouse; measuring tools had confusing mode changes and poor icon signifiers. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)

### Inferences (recommendations)
- Hover (desktop only): cursor becomes pointer, object tints about +10-15% lightness, tooltip with name after about 150-300 ms. Selected: outline (OutlinePass with visibleEdgeColor = brand accent, hiddenEdgeColor = same colour at lower intensity so selected hidden pipes show through walls) plus dimming of non-selected items.
- Click opens a compact anchored card (name, type, age/condition, confidence, one primary action "Details") next to the object; "Details" opens the side panel (desktop, about 360-400 px) or bottom sheet (mobile). Do not put the full record in a floating 3D-anchored bubble.
- Breadcrumb at the top of the panel: Home > Floor 1 > Kitchen > Dishwasher supply line; each crumb is clickable and re-frames the camera at that level.
- Bidirectional linking: hovering a list row highlights the object; clicking a row selects and fits the camera (about 600 ms); selecting in 3D scrolls the list to the row and expands it. Keep selection in the URL (deep link) so findings can be shared.
- Numbered pins for issues/inspection findings (CSS2DRenderer sprites, constant screen size about 24-28 px visual with a 44 px hit area), coloured by severity, clustered when overlapping, with prev/next stepping (Sketchfab pattern) that drives a guided "inspection tour". This answers NN/g's point that curated, annotated tours outperform free roaming.
- Search box (also "/" or Ctrl/Cmd+K) across rooms, components, systems, materials, issues; results grouped by type; Enter flies to the first result.
- Hit testing: raycast against enlarged invisible proxies for thin objects (pipes, wires) so they are selectable; on touch, pick the nearest selectable within about 12-16 px of the tap.
- Selection granularity default = meaningful component (a "wall assembly", a "pipe run"), not mesh leaf; Autodesk exposes the same choice as a setting.

### Gaps
- No source read compares anchored info cards vs side panels in usability testing; recommendation is judgement.
- Matterport's exact tag interaction (hover preview vs click) not verified this session.

## 6. First-person walk mode for non-gamers

### Takeaway
Use click-to-move teleport with a short eased glide as the primary walk mechanic, a minimap you can click to jump, and WASD only as an optional extra. Evidence: tour users struggle with continuous movement and turning, and a VR study found teleportation produced lower sickness scores and faster wayfinding than continuous steering.

### Cited Findings
- VR study (37 participants, Meta Quest 3, hospital environment): in free exploration, continuous steering at 1.2 m/s without mitigation averaged SSQ 83.8 vs 38.7 for plain teleport, 44.1 for teleport with a 0.2 s blink, 54.0 for steering with tunnelling (translation effect marginal, p = .081). Continuous-steering groups took about 61 s longer on wayfinding than teleport-with-blink (p < .001). Continuous movement gave marginally better pointing accuracy (about 12.9 degrees less error, p = .096). VR headset result, small sample; applies to a desktop/phone viewer only by analogy. — [arXiv 2410.20675](https://arxiv.org/pdf/2410.20675)
- NN/g: turning around is the worst part of tours; speed is deliberately capped to avoid vertigo; higher sensitivity made tours dizzying; users were unsure where a floor hotspot would take them; after leaving dollhouse they sometimes faced a wall. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Autodesk mini-map: top-right by default, shows current level, a blue icon marks position and view angle; drag the icon to move, drag the angle indicator to rotate; in First Person double-click a spot on the map to teleport; a levels dropdown changes floors. — [Autodesk minimap](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/models-viewing-toolbar/Model_Coord_Minimap_Settings.html)
- Sketchfab first person: WASD/arrows move, drag to look, wheel adjusts speed. Matterport walk-through historically: WASD move, mouse/arrows look. — [Sketchfab help](https://help.sketchfab.com/en/articles/16152696); [We Get Around Network thread](https://www.wegetaroundnetwork.com/topic/58/instructionshelp-using-player)
- camera-controls supports collision via colliderMeshes (4 raycasts, performance cost). — [camera-controls README](https://github.com/yomotsu/camera-controls)

### Inferences (recommendations; numbers are mine)
- Primary: click/tap floor to move there; show a ground reticle under the cursor ("you will stand here"); glide in about 500-800 ms with ease-in-out, or cross-fade/instant jump under reduced motion. Door thresholds carry room-name labels (NN/g).
- Look: drag to look (no pointer lock, no gyroscope). Provide on-screen "turn 90 degrees left/right" and "turn around" buttons to fix the 180-degree problem NN/g observed.
- Entering a room from dollhouse or list: place the camera at the doorway facing the room's centroid, never against a wall.
- Eye height about 1.6 m; vertical FOV about 60-70 degrees on desktop (wider reads as fisheye, narrower as tunnel); clamp pitch to about plus/minus 60 degrees; no head-bob, no roll, constant speed about 1.2-1.5 m/s for the optional WASD mode.
- Collision: keep the camera inside a per-floor walkable polygon (navmesh-lite) instead of full mesh collision; stairs are handled by the floor switcher or a "go upstairs" hotspot.
- Minimap in walk mode: plan of the current floor, position + view cone, click to teleport, floor dropdown (Autodesk pattern). On mobile it collapses to a chip.
- Always-visible "Exit walk / Back to overview" button, and Esc.

### Gaps
- No desktop/mobile (non-VR) controlled study on click-to-move vs WASD for non-gamers was found; the VR study is the nearest evidence.
- No sourced FOV recommendation was found; FOV and eye-height values are recommendations.
- Street View / Matterport transition specifics not sourced.

## 7. Mobile and touch

### Takeaway
On phones use one-finger orbit and two-finger pan/zoom inside a viewer that owns its gestures, protect page scrolling when the viewer is embedded, put details in a non-modal bottom sheet with a real close button, and size targets at 44 px where possible (24 px is the WCAG AA floor).

### Cited Findings
- Bottom sheets: non-modal sheets let users keep using the background (Google Maps style) and suit brief contextual information when the background must stay visible; do not use them for lengthy content or to replace full pages; always include a visible Close button and support Back; avoid stacking sheets; bottom placement does not automatically improve reachability. — [NN/g, Bottom Sheets](https://www.nngroup.com/articles/bottom-sheet/)
- WCAG 2.2 SC 2.5.8 (AA): pointer targets at least 24 by 24 CSS px, or spaced so 24 px circles do not intersect; the enhanced criterion 2.5.5 uses 44 by 44 CSS px. — [W3C Understanding SC 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- Google Maps cooperative gesture handling on mobile: one finger scrolls the page, two fingers pan the map. — [Google Maps JS example](https://developers.google.com/maps/documentation/javascript/examples/interaction-cooperative)
- Matterport mobile: space fills the screen; tools appear when needed; single bottom toolbar with labelled overflow. — [Matterport blog](https://matterport.com/blog/refreshing-the-way-to-explore-your-digital-twins)
- NN/g: clustered hotspots and precise tapping are major mobile problems; gyroscope control is disliked. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Touch defaults in both three.js control libraries: one finger rotate, two fingers dolly + pan. — [OrbitControls](https://threejs.org/docs/pages/OrbitControls.html); [camera-controls](https://github.com/yomotsu/camera-controls)
- Autodesk settings expose progressive display, target frame rate and reduced quality to keep navigation smooth. — [Autodesk Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)

### Inferences (recommendations; numbers are mine)
- If the viewer is full-screen (app-like), set `touch-action: none` on the canvas and take all gestures. If it is embedded in a scrolling page, use cooperative mode: one finger scrolls the page until the user taps "Explore 3D" (or uses two fingers), and wheel requires Ctrl/Cmd, with a brief hint overlay.
- Bottom sheet with three detents: peek (about 88-120 px: title + key fact), half (about 50%), full (about 90%). When the sheet is at half, re-fit the camera with bottom padding so the selected object stays visible above it.
- Targets: 44 x 44 px minimum for toolbar buttons and pins' hit areas, at least 8 px gaps. Tap = select; double-tap = focus; long-press = context actions. No hover-dependent information.
- Performance budget (recommendation, not sourced): target 60 fps on desktop, 30+ on mid-range phones; cap devicePixelRatio at 2 (1.5 on low-end); under about 100-150 draw calls via merged/instanced geometry; under about 300-500k triangles; one shadow-casting light with a 1024-2048 map, shadows off or baked on low-end; render on demand (only when camera or state changes) to save battery; drop post-processing (outline/AO) first when frame time exceeds budget.
- Layer panel on mobile becomes a horizontally scrollable chip row above the sheet.

### Gaps
- Apple HIG (44 pt) and Material (48 dp) target sizes could not be read from primary pages this session (Apple page needs JavaScript); only the WCAG 24/44 px figures are sourced.
- No sourced mobile WebGL performance budget; figures above are rule-of-thumb recommendations.
- Google's desktop cooperative behaviour (Ctrl+scroll) was not stated on the page read.

## 8. Cheap visual quality in three.js (architectural rather than toy-like)

### Takeaway
Sourced guidance supports a colour-faithful tone mapper (Khronos PBR Neutral / three.js NeutralToneMapping, or AgX) over ACES for product-style visualisation, plus edge lines via EdgesGeometry and ambient/ground shadows as BIM viewers provide. The rest of the "architectural model" look is craft recommendation.

### Cited Findings
- Tone mapping: no tone mapping clips highlights; ACES imposes a look (more contrast, darker, hue shifts toward primaries); AgX is neutral and flatter; Khronos PBR Neutral is recommended for product visualisers and 3D embedded in 2D pages because it reproduces colours faithfully; performance is similar across options. Community forum post by a three.js practitioner, not official docs. — [three.js forum, Tone Mapping Overview](https://discourse.threejs.org/t/tone-mapping-overview/75204)
- EdgesGeometry(geometry, thresholdAngle): renders an edge only where adjoining face normals differ by more than thresholdAngle degrees (default 1); used with LineSegments. — [three.js docs, EdgesGeometry](https://threejs.org/docs/pages/EdgesGeometry.html)
- Autodesk viewer preferences include ground shadow, ambient shadows, light presets (environments), progressive rendering; overlapping transparent objects use order-independent transparency. — [APS Viewer reference](https://aps.autodesk.com/en/docs/viewer/v7/reference/Viewing/); [Model Coordination toolbar](https://help.autodesk.com/cloudhelp/ENU/Coord-Models/files/Model_Coord_Viewing_Toolbar.html)
- OutlinePass defaults (edgeStrength 3, edgeThickness 1, downSampleRatio 2). — [three.js docs, OutlinePass](https://threejs.org/docs/pages/OutlinePass.html)

### Inferences (recommendations; numbers are mine)
- Renderer: antialias true (MSAA), outputColorSpace sRGB, NeutralToneMapping (fallback AgX), exposure about 1.0; cap pixel ratio at 2.
- Lighting: HemisphereLight (sky off-white, ground warm grey, intensity about 0.6-1.0) + one DirectionalLight "sun" at about 35-50 degrees elevation from a consistent corner, with soft shadow map (PCFSoftShadowMap, 2048, small bias, radius about 3-4) + a low-intensity environment map (RoomEnvironment) for PBR materials. Avoid multiple coloured lights.
- Grounding: contact shadow or baked AO plane under the house and a large matte ground disc that fades into the background colour (fog or gradient) so the model does not float. Background: soft neutral vertical gradient (off-white to light grey-blue), not a saturated skybox.
- Ambient occlusion: bake vertex AO or a simple lightmap if possible; otherwise a light SSAO/GTAO pass on desktop only.
- Edge lines: EdgesGeometry with thresholdAngle about 20-30 degrees to suppress tessellation edges, drawn in dark grey at about 20-40% opacity. This single step does most of the work of making massing read as an architectural model.
- Material palette: matte (roughness 0.8-1.0, metalness 0), desaturated, 5-7 base colours: white/off-white walls, warm wood floors, mid-grey roof, pale concrete, cool glass at about 25-35% opacity. Reserve saturated colour for systems, selection and issue pins so data pops against a neutral model.
- Wall thickness and cut faces: give walls real thickness and fill cut sections with a solid dark tone (poche); paper-thin walls and hollow cuts are the main "toy" tells. Add doors/windows as recessed openings, and correct real-world scale with a human/scale figure toggle.
- Transparency: ghosted shells need depthWrite false and sorted or two-pass rendering to avoid popping; keep ghost objects edge-lined.
- Keep text out of WebGL: CSS2DRenderer labels for crisp type that matches the app's font.

### Gaps
- Official three.js manual pages on lighting/shadows/colour management were not fetched; shadow and light settings are recommendations.
- No authoritative source found on "what makes a model read as architectural"; that guidance is design judgement.

## 9. Accessibility

### Takeaway
Interaction-triggered motion (camera flights) must be disableable, honour prefers-reduced-motion, every 3D action needs a keyboard path and a non-3D equivalent (list/table), and controls need labels and adequate target sizes.

### Cited Findings
- WCAG SC 2.3.3 (AAA): motion animation triggered by interaction can be disabled unless essential; opacity/colour changes do not count as motion unless they change apparent size/shape/position; vestibular disorders can cause dizziness, nausea, headaches; techniques include honouring prefers-reduced-motion in CSS (C39) and JS (SCR40) and offering a user preference. — [W3C Understanding SC 2.3.3](https://w3.org/WAI/WCAG21/Understanding/animation-from-interactions)
- Mapbox treats camera animations as non-essential by default: only animations flagged `essential: true` ignore prefers-reduced-motion. — [Mapbox GL JS API](https://docs.mapbox.com/mapbox-gl-js/api/properties)
- WCAG SC 2.5.8 target size 24 x 24 CSS px (AA). — [W3C](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- Matterport's refresh gave every button a label and clearer states, explicitly to help screen-reader and keyboard users. — [Matterport blog](https://matterport.com/blog/refreshing-the-way-to-explore-your-digital-twins)
- Keyboard precedents: OrbitControls arrow keys pan; Sketchfab J/K step annotations; Speckle uses Esc to exit tools and Ctrl/Cmd+Z to undo; Speckle Elements table is a tabular equivalent of the scene. — [OrbitControls](https://threejs.org/docs/pages/OrbitControls.html); [Sketchfab](https://help.sketchfab.com/en/articles/16152696); [Speckle](https://docs.speckle.systems/3d-viewer/exploration)

### Inferences (recommendations)
- Under prefers-reduced-motion (and an in-app "Reduce motion" toggle): replace camera tweens with a 150-200 ms cross-fade or instant cut, stop auto-rotate, flow animation and pulsing pins.
- Keyboard map: arrows orbit, Shift+arrows pan, +/- zoom, H or Home = reset, F = fit selection, 1-9 = floors, Tab/Shift+Tab cycles pins and listed objects (focus drives selection and camera), Enter opens details, Esc closes/deselects/exits mode, "/" search, "?" shortcut sheet.
- The canvas gets role="application" or an aria-label and an adjacent visually available "List view" that exposes every room, component, system and issue as a sortable, filterable table; everything reachable in 3D must be reachable there. Announce selection changes through an aria-live region.
- Do not rely on colour alone for systems, severity or confidence: add icons, line styles, text labels; check 3:1 contrast for pins/lines against the model.
- Fallback when WebGL is unavailable or the device is weak: static rendered floor-plan images with the same clickable hotspots and the list view.

### Gaps
- No source read on screen-reader patterns specific to WebGL canvases; recommendations follow general ARIA practice and were not verified this session.

## 10. Onboarding and discoverability

### Takeaway
Discoverability failures are the documented problem (Matterport: tools existed but were hard to find; NN/g: teleport filmstrip ignored, hotspots ambiguous), so labels on every control, visible-by-default information and a short guided path beat a tutorial overlay.

### Cited Findings
- Matterport reorganised into one labelled bottom toolbar because tools were hard to find; aimed at first-time viewers understanding the buttons. — [Matterport blog](https://matterport.com/blog/refreshing-the-way-to-explore-your-digital-twins)
- NN/g: useful navigation aids (labelled filmstrip) were ignored until prompted; icons for measuring had poor signifiers and confusing modes; curated/guided experiences with commentary held attention; "wow" fades in seconds. — [NN/g](https://www.nngroup.com/articles/virtual-tours/)
- Google's cooperative-gesture pattern shows an instruction only when the user tries the wrong gesture. — [Google Maps JS example](https://developers.google.com/maps/documentation/javascript/examples/interaction-cooperative)
- Speckle hides advanced panels by default and enables them from settings. — [Speckle docs](https://docs.speckle.systems/3d-viewer/exploration)

### Inferences (recommendations; numbers are mine)
- First run: a 3-5 s gentle auto-orbit (about 20-30 degrees, stops on first input, skipped under reduced motion) plus one dismissible hint chip adapted to input type ("Drag to rotate, scroll to zoom, right-drag to move" / "One finger rotates, two fingers move and zoom"). Hide after first successful gesture; store in localStorage. No multi-step modal tutorial.
- Text labels under icons in the main toolbar (Matterport), at least until the viewport is too narrow; tooltips with shortcut keys on desktop.
- Offer 3-5 "Start here" guided views as cards: "Top concerns for buyers", "Where are the shutoffs?", "Roof and attic", "Plumbing routes", "What was renovated and when". Each is a saved camera + layer state + narration text, stepped with Next/Prev.
- Contextual just-in-time hints: first time a system is soloed, show "Dashed = estimated route"; first time walls block the view, suggest Cutaway.
- Empty states: when a layer has no data, show the row disabled with "No data yet - add from inspection report" rather than hiding it; when a search has no hits, suggest nearby categories.
- Persistent "?" opens a one-screen cheat sheet of gestures and keys. A visible Home/Reset button is the universal recovery affordance.
- Show counts and badges on entry points (for example "Issues 7", "Estimated items 23") so users know what exists before exploring.

### Gaps
- No quantitative study on first-run hints for 3D viewers was found; the recommendations rest on NN/g's qualitative findings and vendor practice.

## 11. Implementable checklist, ordered by impact

### Takeaway
The highest-impact work is the camera (constrained, animated, recoverable), cutaway/floor readability, isolate-with-ghost for systems, and bidirectional list-to-3D linking; visual polish and walk mode come after.

### Cited Findings
- Each item below rests on findings cited in sections 1-10; sources are named in brackets. Numeric values are recommendations unless marked (sourced).

### Inferences (the checklist)
1. Replace raw controls with yomotsu camera-controls; left-drag/1-finger orbit, right-drag/2-finger pan, wheel/pinch zoom, dollyToCursor on. [camera-controls, Sketchfab, OrbitControls]
2. Clamp the camera: maxPolarAngle about 85-88 degrees, minDistance about 2 m, maxDistance about 3x house radius, setBoundary to house box + 2 m. [camera-controls]
3. Persistent Home/Reset button; double-click empty space also resets. [Autodesk, Sketchfab]
4. Animate every programmatic camera move with fitToBox/setLookAt transitions: 500-700 ms within a floor, 800-1000 ms for mode changes, eased; never cut except under reduced motion. [camera-controls; Material tokens by analogy]
5. Double-click/double-tap an object to focus and set pivot; "F" fits the selection; fit with padding for open panels. [Sketchfab, Autodesk, Mapbox padding]
6. Three modes on one bottom switch: 3D (dollhouse, default), Plan (top-down ortho), Walk. [Matterport, NN/g]
7. Floor selector (pills + click floor in 3D) that hides upper levels and roof. [Matterport, Autodesk minimap, NN/g]
8. Wall modes Full / Cutaway / Open; Cutaway = clip at about 1.2 m plus auto-fade of camera-facing exterior walls with hysteresis; solid cut caps. [The Sims, Autodesk/Speckle section tools]
9. Always-on room labels with name and dimensions; ceiling height in the room card. [Matterport labels, NN/g "show by default"]
10. System layer panel with colour swatch, eye, solo, count; solo = isolate + ghost shell at about 10-20% with edges. [Speckle ghost=true, Autodesk isolate/ghosting]
11. Confidence styling everywhere: solid = verified, dashed = inferred, dotted + "?" = unknown; legend always visible when a system is shown. [recommendation; no source]
12. Hover highlight + selection outline (OutlinePass, hidden-edge colour visible through walls) + dim non-selected. [three.js OutlinePass]
13. Bidirectional linking: list row hover/click highlights and frames the object; 3D selection scrolls and expands the list row; selection in URL. [Speckle Elements table, Autodesk Model Browser]
14. Compact anchored card on click, full details in side panel (desktop) / non-modal bottom sheet with Close button and three detents (mobile). [NN/g bottom sheets]
15. Global search over rooms, components, systems, issues; Enter flies to result. [Autodesk Model Browser search, Speckle filters]
16. Numbered, severity-coloured issue pins with 44 px hit areas, clustering, and Prev/Next stepping as a guided "inspection tour". [Sketchfab annotations, NN/g curated tours, WCAG target size]
17. "Where is...?" quick jumps for shutoffs, panel, water heater, cleanouts, attic access. [NN/g: users arrive with specific questions]
18. Rendering baseline: MSAA, sRGB output, NeutralToneMapping, hemisphere + one soft-shadowed sun, ground disc with contact shadow, neutral gradient background. [three.js forum tone mapping; Autodesk ground/ambient shadows]
19. Edge lines on all architectural geometry (EdgesGeometry, threshold about 20-30 degrees, 20-40% dark grey) and a matte, desaturated material palette; saturated colour reserved for data. [three.js EdgesGeometry]
20. Real wall thickness, recessed openings, solid section fill, optional scale figure. [recommendation]
21. Walk mode: click-to-move with ground reticle, 500-800 ms glide, drag-to-look, turn-around button, spawn at doorway facing room centre, eye height 1.6 m, FOV 60-70 degrees, no bob. [NN/g, arXiv 2410.20675]
22. Minimap in walk mode with position/view cone, click to teleport, floor dropdown; one-tap "Back to overview". [Autodesk minimap, Matterport plugins]
23. Touch: canvas touch-action none when full-screen; cooperative scroll when embedded; tap select, double-tap focus, long-press actions; no hover-only info. [Google Maps cooperative, NN/g mobile findings]
24. Performance: render on demand, cap DPR at 2, merge/instance geometry, one shadow light, degrade post-processing first; quality setting in menu. [Autodesk progressive display/settings; budget numbers are recommendations]
25. Reduced motion: honour prefers-reduced-motion and an in-app toggle; swap tweens for fades, stop auto-rotate and flow animation. [WCAG 2.3.3, Mapbox essential flag]
26. Full keyboard map (arrows, +/-, Home, F, 1-9 floors, Tab through pins, Enter, Esc, "/", "?") with a shortcut sheet. [OrbitControls keys, Sketchfab, Speckle]
27. Non-3D equivalent: sortable list/table of everything in the model, plus static plan fallback without WebGL; aria-live selection announcements. [Speckle Elements table; WCAG]
28. First-run: brief auto-orbit, one input-specific hint chip, labelled toolbar buttons, 3-5 guided "Start here" views; just-in-time hints after that. [Matterport refresh, NN/g]
29. Vertical explode slider (roof/floors/foundation) as a secondary tool. [Autodesk Explode]
30. Compass/north indicator with snap-to-north and named elevation presets instead of a full ViewCube. [Autodesk ViewCube, Matterport Compass plugin]

### Gaps
- Ordering by impact is my judgement informed by the NN/g findings; no source ranks these features.
- Not covered in this pass: Apple Maps, Google Earth, IKEA, Planner 5D, Cesium, Apple HIG spatial guidance, official three.js lighting manual. A follow-up could verify Apple/Material target sizes and collect measured transition timings by recording Matterport and Zillow tours.
