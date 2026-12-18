# Systems and components

What this file is: every component the model tracks (55 in all), grouped by system, with material, brand where known, install year, expected life and how each fact is known. It is generated from app/data.js and app/data2.js; ids in backticks are the component ids used in the app and in data/house.json.

Last updated 2026-12-18.

Provenance in this file: "stated" = from a public record or the listing, "seen" = visible in the walkthrough videos or listing photos, "est" = estimate for the era with nothing specific observed. Per-line spec tags are Record, Seen or Guess. Expected life is in years (low to high); where the data says no sourced figure exists for the life, that is noted.

## Roof

### Roof shingles (`shingle`)

- Material: GAF asphalt shingles over synthetic felt, 46 squares
- Installed: 2018. Basis: Permit T18022791: re-roof, final inspection passed Oct 6, 2018. Job value $16,380.
- Expected life: 15 to 20 years
- Provenance: stated
- Replacement cost range: $18,000 to $28,000 (source: permit; The 2018 re-roof was $16,380 by permit. Expect more today.)
- Note: The permit lists a 3/12 pitch; the model draws the roof steeper, as it looks in your video. Insurers often ask for proof of remaining life once a shingle roof passes 15 years (2033). A past hurricane roof leak was reported; ask for the repair invoice.
- Before 2018.75: Original roof from November 1994 (permit T94005842)

### Skylights (3) (`skylight`)

- Material: Curb-mounted fixed skylights over the family room
- Installed: 1995. Basis: Look original in photos; not confirmed
- Expected life: 20 to 30 years (no sourced figure; common trade range)
- Provenance: seen
- Replacement cost range: $1,500 to $4,500 (source: rough; Three units, usually swapped with a re-roof.)
- Note: Old skylights are a common leak point. Check the ceiling around them.

### Roof trusses and deck (`truss`)

- Material: Engineered wood trusses at 24 in., OSB or plywood deck. Strap type and nailing unknown.
- Installed: 1995. Basis: Estimated for the era
- Expected life: 100 to 100 years
- Provenance: est
- Note: A wind mitigation inspection records the strap type and deck nailing. Layout drawn is schematic.

### Soffit, fascia and gutters (`soffit`)

- Material: Vented aluminum soffit, gray fascia, white aluminum gutters and downspouts
- Installed: unknown. Basis: Unknown
- Expected life: 20 to 40 years (no sourced figure)
- Provenance: seen

## Heating and cooling

### A/C condenser (`cond`)

- Material: Goodman outdoor unit at the southwest corner (brand read from your video)
- Installed: unknown. Basis: Conflict: the report you shared says about 2 years old, but the last county A/C permit is from 2009
- Expected life: 10 to 15 years
- Provenance: seen
- Replacement cost range: $5,000 to $16,000 (source: national; Whole system, condenser and air handler together.)
- Note: If it was replaced around 2024, that work has no permit. If it is the 2009 unit, it is 17 years old and past typical life. The data plate on the unit settles it.

| Spec | Value | Provenance |
|---|---|---|
| Brand | Goodman | Seen |
| Type | Split-system air conditioner, cooling only with electric heat indoors | Guess |
| Capacity | 5 ton, about 60,000 BTU/h | Guess |
| Efficiency | 15 SEER on the 2009 permit | Record |
| Model family | GSX or SSX series (louvered wrap-around cabinet) | Guess |
| Refrigerant | R-410A | Guess |
| Compressor | Single-stage scroll | Guess |
| Power | 208/230 V single phase, 40 to 50 A two-pole breaker | Guess |

### Air handler (`ah`)

- Material: Dark gray vertical unit on a return plenum platform in the garage
- Installed: unknown. Basis: Conflict: the report you shared says about 2 years old, but the last county A/C permit is from 2009
- Expected life: 10 to 15 years
- Provenance: seen
- Note: The 2009 permit (H09003425) was for a 5 ton, 15 SEER system with 5 kW heat and no new ductwork. It expired with no inspection. No later A/C permit exists. Read the data plate for the real date.

| Spec | Value | Provenance |
|---|---|---|
| Brand | Goodman family (charcoal cabinet; a Clean Comfort filter box, a Goodman accessory brand, sits beside it) | Guess |
| Model family | ARUF or ASPT multi-position air handler | Guess |
| Size | 5 ton, about 2,000 CFM | Guess |
| Heat | Electric strip, 5 kW on the 2009 permit; 10 kW is more usual for this size | Guess |
| Refrigerant | R-410A | Guess |
| Power | 240 V; breaker 30 to 60 A depending on the heat kit | Guess |
| Condensate | Float safety switch on the drain | Seen |

### Ductwork (`duct`)

- Material: Attic ductboard trunk with insulated flex branches; high wall and ceiling registers
- Installed: 1994. Basis: Original, permit H94007217. The 2009 A/C permit states no ductwork was replaced.
- Expected life: 20 to 25 years (flex duct jackets; no sourced figure)
- Provenance: est
- Replacement cost range: $4,000 to $9,000 (source: rough)
- Note: Registers and the hall return grille are seen. Duct routes are estimates.

## Plumbing

### Water supply piping (`pex`)

- Material: White PEX with crimp rings at the fixtures seen (primary vanity, kitchen sink)
- Installed: 2019. Basis: Permit P19013868: whole-house re-pipe, final inspection passed Dec 17, 2019
- Expected life: 40 to 40 years
- Provenance: stated
- Note: The 2019 re-pipe replaced the original plumbing and did not reuse the garage manifold, which is cut off and abandoned. Routes drawn are estimates: PEX from the water service and water heater through the attic, dropping inside walls to each fixture.

| Spec | Value | Provenance |
|---|---|---|
| Material | White PEX, crimp-ring fittings | Seen |
| Layout | Branches through the attic, not home runs to a manifold | Guess |
| Fixture shutoffs | Stop valves at each fixture | Seen |
| Main shutoff | Not located | Guess |

### Original plumbing manifold (abandoned) (`manifold`)

- Material: Gray plastic home-run manifold, two stacked blocks with red and blue port labels. Cut off and left in the wall; nothing in the house runs through it now.
- Installed: 1995. Basis: Assumed original to the house (a guess)
- Expected life: not given
- Provenance: seen
- Note: You report the lines are cut and it was never reconnected after the 2019 PEX re-pipe. Manifolds of this type were commonly installed with gray polybutylene tubing in the mid-1990s, so the cut stubs behind it may be polybutylene. Have the inspector confirm the stubs are dead (not capped under pressure) and that no gray pipe is still in service anywhere.

| Spec | Value | Provenance |
|---|---|---|
| Type | Manabloc-style home-run manifold (Vanguard made the common one) | Guess |
| Status | Abandoned in place, lines cut | Seen |
| Original tubing | Likely gray polybutylene | Guess |
| Ports | About 24, hot and cold | Guess |

### Drain, waste and vent piping (`dwv`)

- Material: PVC under the slab, vent stacks through the roof
- Installed: 1995. Basis: Estimated for the era
- Expected life: 50 to 80 years
- Provenance: est
- Note: Routes drawn are estimates. A sewer camera inspection would map the real ones.

### Water heater (`wh`)

- Material: Rheem electric tank with a gray jacket, tall, with a leak sensor on the wall above it
- Installed: unknown. Basis: Unknown; looks recent. No permit on file. The rating label has the date.
- Expected life: 6 to 12 years
- Provenance: seen
- Replacement cost range: $1,200 to $2,500 (source: rough)
- Note: The $419 EnergyGuide figure is printed on both the 40 and 50 gallon Rheem Performance tanks, so the label alone does not settle the size.

| Spec | Value | Provenance |
|---|---|---|
| Brand | Rheem | Seen |
| Product line | Performance series (gray jacket, sold at Home Depot) | Guess |
| Capacity | 50 gallons nominal, tall | Guess |
| EnergyGuide | $419 per year on the yellow label | Seen |
| Heating | Two 4,500 W elements, 240 V | Guess |
| Circuit | 30 A two-pole | Guess |
| First-hour rating | About 61 to 62 gallons if it is the 50 gallon | Guess |
| Efficiency | UEF about 0.92 to 0.93 | Guess |
| Tank warranty | 6 or 9 years depending on model | Guess |

## Electrical

### Electric service and meter (`service`)

- Material: Underground service to a meter on the south garage wall
- Installed: 1995. Basis: Estimated
- Expected life: 60 to 60 years
- Provenance: seen

| Spec | Value | Provenance |
|---|---|---|
| Service size | 200 A, 120/240 V single phase | Guess |
| Feed | Underground | Seen |
| Main disconnect | Possibly in the box below the meter | Guess |

### Main electrical panel (`panel`)

- Material: Gray flush-mounted load center in the garage with black plug-in breakers in two columns; brand not readable in the video
- Installed: 1995. Basis: Assumed original
- Expected life: 60 to 60 years
- Provenance: seen
- Replacement cost range: $800 to $4,000 (source: national)
- Note: Read the brand off the label inside the door. Some insurers reject certain panel brands of this era.

| Spec | Value | Provenance |
|---|---|---|
| Brand | Not legible | Seen |
| Likely makes | Square D Homeline, GE, Cutler-Hammer or Siemens were typical for 1994 to 1995 Florida tract homes | Guess |
| Rating | 200 A bus | Guess |
| Spaces | About 40 (two columns of about 20) | Seen |
| In use | Left column full, right column about two thirds full | Seen |
| Main breaker | None obvious at the top; may be at the meter | Guess |
| Look | Does not resemble a Federal Pacific or Zinsco panel | Guess |

### Branch wiring (`wire`)

- Material: Copper NM cable through the attic, dropping inside walls
- Installed: 1995. Basis: Estimated for the era
- Expected life: 100 to 100 years
- Provenance: est
- Note: Routes drawn are representative, not traced.

### Alarm system (`alarm`)

- Material: ADT keypad and sensors
- Installed: unknown. Basis: Unknown
- Expected life: not given
- Provenance: seen

## Fireplace and chimney

### Fireplace (`firebox`)

- Material: See-through factory-built wood-burning unit, glass doors both sides, tile surround, white mantel
- Installed: 1995. Basis: County record lists the fireplace as built 1995
- Expected life: 20 to 30 years (no sourced figure; common trade range)
- Provenance: seen
- Replacement cost range: $4,000 to $9,000 (source: rough; Factory-built unit and its chimney are replaced together.)
- Note: Make and model unknown. The rating plate inside the opening names the unit and the only chimney it is listed for.

### Chimney flue (`flue`)

- Material: Air-cooled double-wall metal chimney, about 11 in. inside and 13 in. outside (from a comparable unit manual)
- Installed: 1995. Basis: Estimated
- Expected life: 20 to 30 years (no sourced figure)
- Provenance: est
- Note: Drawn straight up from the firebox: the chase on the roof sits directly above it. Needs 2 in. clearance to framing, a firestop at the ceiling and an insulation shield in the attic.

### Chimney chase and cap (`chase`)

- Material: Wood-framed chase with stucco, sheet-metal chase cover and termination cap
- Installed: 1995. Basis: Frame assumed original; cover age unknown
- Expected life: 8 to 20 years
- Provenance: seen
- Replacement cost range: $500 to $2,000 (source: rough; Chase cover and cap.)
- Note: The metal chase cover is the usual leak point on this kind of chimney. Ask for a Level 2 chimney inspection.

## Structure

### Concrete slab on grade (`slab`)

- Material: About 4 in. concrete over vapor barrier, thickened edge
- Installed: 1995. Basis: Listing says slab; details estimated for the era
- Expected life: 75 to 100 years
- Provenance: est

### Exterior block walls (`block`)

- Material: 8 in. concrete block with stucco (county record: CB stucco), reinforced tie beam on top (tie beam estimated)
- Installed: 1995. Basis: County record: built 1995 by Centex
- Expected life: 75 to 100 years
- Provenance: stated

### Interior wall framing and drywall (`framing`)

- Material: 2x4 wood studs at 16 in., 1/2 in. drywall, textured
- Installed: 1995. Basis: Estimated for the era
- Expected life: 75 to 100 years
- Provenance: est

## Exterior shell

### Stucco (`stucco`)

- Material: Cement stucco applied to block, textured
- Installed: 1995. Basis: Listing says stucco
- Expected life: 25 to 50 years
- Provenance: stated

### Exterior paint (`xpaint`)

- Material: White body, gray trim bands
- Installed: unknown. Basis: Unknown; looks fresh in video
- Expected life: 5 to 10 years
- Provenance: seen
- Replacement cost range: $4,000 to $8,000 (source: rough)

### Windows (`window`)

- Material: Aluminum single-hung, likely single pane; arched fixed units at the front
- Installed: 1995. Basis: Assumed original
- Expected life: 15 to 20 years
- Provenance: seen
- Replacement cost range: $12,000 to $30,000 (source: rough; All windows and sliders; more with impact glass.)

### Glass block window (`gblock`)

- Material: Glass block panel at the primary tub
- Installed: 1995. Basis: Assumed original
- Expected life: 50 to 100 years (no sourced figure)
- Provenance: seen

### Sliding glass doors (`slider`)

- Material: Aluminum pocket sliders, family room to lanai
- Installed: 1995. Basis: Assumed original
- Expected life: 20 to 30 years
- Provenance: seen

### Front doors (`entry`)

- Material: Double doors with oval decorative glass, half-round transom
- Installed: unknown. Basis: Unknown
- Expected life: 20 to 40 years (no sourced figure)
- Provenance: seen

### Garage door (`gdoor`)

- Material: White steel sectional, 16 ft, with horizontal reinforcement struts
- Installed: unknown. Basis: Unknown
- Expected life: 10 to 30 years
- Provenance: seen
- Replacement cost range: $1,500 to $3,500 (source: rough)

### Garage door opener (`opener`)

- Material: LiftMaster 1/3 HP chain drive
- Installed: unknown. Basis: Unknown; looks old in video
- Expected life: 10 to 15 years
- Provenance: seen
- Replacement cost range: $350 to $650 (source: rough)

| Spec | Value | Provenance |
|---|---|---|
| Brand | LiftMaster | Seen |
| Motor | 1/3 HP | Seen |
| Drive | Chain | Seen |
| Power | 120 V ceiling outlet | Seen |
| Safety sensors | Not checked | Guess |

### Covered lanai (`lanai`)

- Material: Under the main roof, 315 sq ft per the county record, textured ceiling, ceiling fans, square posts
- Installed: 1995. Basis: Assumed original
- Expected life: 75 to 100 years
- Provenance: seen

## Pool and spa

### Pool and spa shell (`pool`)

- Material: Concrete pool about 11 x 19 ft with raised spillover spa, dark blue waterline tile
- Installed: 1996. Basis: Permit B96003833: pool built March to May 1996, final inspection May 31, 1996. About 250 sq ft. Surface age unknown.
- Expected life: 25 to 50 years
- Provenance: seen
- Replacement cost range: $6,000 to $12,000 (source: rough; Resurfacing the interior finish, not the shell.)
- Note: The shell is 30 years old. The interior finish is on a 10 to 20 year cycle; ask when it was last resurfaced.

### Pool deck and lanai slab (`deck`)

- Material: Painted concrete
- Installed: 1996. Basis: Assumed built with the pool in 1996
- Expected life: 25 to 50 years (no sourced figure)
- Provenance: seen

### Screen enclosure (`cage`)

- Material: White aluminum frame, mansard roof, fiberglass screen
- Installed: 1996. Basis: County record: screen enclosure built 1996
- Expected life: 25 to 40 years (frame; no sourced figure. Screens 8 to 12 years.)
- Provenance: seen
- Replacement cost range: $2,500 to $15,000 (source: rough; Low end is a full re-screen, high end a new frame.)

### Pool pump, filter and chlorinator (`pump`)

- Material: Pump, cartridge filter, inline chlorinator, spa air blower, PVC plumbing
- Installed: unknown. Basis: Unknown
- Expected life: 5 to 10 years
- Provenance: seen
- Replacement cost range: $1,200 to $2,500 (source: rough)

| Spec | Value | Provenance |
|---|---|---|
| Filter | Cartridge type, tan tank | Seen |
| Pump | 1 to 1.5 HP; single or variable speed not known | Guess |
| Filter label | On the tank lid, too small to read in the video | Seen |
| Sanitizer | Inline tablet chlorinator | Seen |
| Spa air blower | Gray dome unit on a post beside the heater | Seen |
| Power | 230 V on a timer or switch at the wall | Guess |

### Pool and spa heater (`heater`)

- Material: Hayward gas heater with touchscreen
- Installed: unknown. Basis: Unknown. No gas or mechanical permit on file.
- Expected life: 3 to 8 years
- Provenance: seen
- Replacement cost range: $2,500 to $5,000 (source: rough)

| Spec | Value | Provenance |
|---|---|---|
| Brand | Hayward (name moulded into the side panel) | Seen |
| Model family | Universal H-Series | Guess |
| Rating label | On the front panel, too small to read in the video | Seen |
| Fuel | Propane, from the tank on the south side | Guess |
| Output | 250,000 BTU/h (the line runs 150,000 to 400,000) | Guess |
| Efficiency | About 83 to 84 percent | Guess |
| Power | 120 or 240 V control circuit, 15 A | Guess |
| Controls | Touchscreen on the front | Seen |

### Propane tank and gas line (`propane`)

- Material: White upright above-ground tank on the south side
- Installed: unknown. Basis: Unknown
- Expected life: not given
- Provenance: seen
- Note: Ask whether the tank is owned or leased. Line route to the heater is estimated.

| Spec | Value | Provenance |
|---|---|---|
| Shape | Upright cylinder with a top collar | Seen |
| Size | About 120 gallons | Guess |
| Serves | Pool and spa heater only | Guess |
| Line | Buried, route not seen | Guess |

### Pool plumbing (`poolpipe`)

- Material: Buried PVC: skimmer and drain suction, returns, spa lines
- Installed: unknown. Basis: Unknown
- Expected life: 60 to 60 years
- Provenance: est
- Note: Routes drawn are estimates.

## Interior finishes

### Ceramic floor tile (`tile`)

- Material: Cream ceramic tile, about 12 in.
- Installed: 1995. Basis: Looks original; not confirmed
- Expected life: 75 to 100 years
- Provenance: seen

### Carpet (`carpet`)

- Material: Brown cut-pile carpet
- Installed: unknown. Basis: Unknown
- Expected life: 8 to 10 years
- Provenance: seen
- Replacement cost range: $4,000 to $8,000 (source: rough; About 1,200 sq ft of carpeted floor.)

### Interior paint (`ipaint`)

- Material: Light gray-green walls, white trim
- Installed: 2026. Basis: Looks recent; year assumed from the pre-listing update
- Expected life: 7 to 10 years (no sourced figure)
- Provenance: seen

### Interior doors (`idoor`)

- Material: White two-panel arch-top hollow-core doors, lever handles
- Installed: unknown. Basis: Unknown
- Expected life: 30 to 50 years (no sourced figure)
- Provenance: seen

### Kitchen cabinets (`cab`)

- Material: Raised-panel boxes and doors, repainted greige
- Installed: 1995. Basis: Boxes look original; paint is recent
- Expected life: 50 to 50 years
- Provenance: seen
- Before 2026: Original finish before repaint (assumed)

### Countertops (kitchen and baths) (`counter`)

- Material: White quartz with gray veining
- Installed: 2026. Basis: Listing says recently updated; year assumed
- Expected life: 100 to 100 years
- Provenance: stated
- Before 2026: Earlier countertops (assumed laminate)

### Kitchen backsplash (`splash`)

- Material: White subway tile
- Installed: 2026. Basis: Looks recent; year assumed
- Expected life: 75 to 100 years
- Provenance: seen

### Kitchen sink, faucet and disposal (`ksink`)

- Material: Stainless double-bowl undermount sink, pull-down faucet, disposal
- Installed: 2026. Basis: Looks recent; year assumed
- Expected life: 12 to 20 years
- Provenance: seen

### Kitchen appliances (`appl`)

- Material: White side-by-side refrigerator, electric range, over-range microwave, dishwasher
- Installed: unknown. Basis: Unknown; not new
- Expected life: 9 to 15 years
- Provenance: seen
- Replacement cost range: $3,000 to $6,000 (source: rough; Refrigerator, range, microwave, dishwasher.)

### Bath vanities (`vanity`)

- Material: Painted cabinets with quartz tops, single sinks
- Installed: 2026. Basis: Tops look recent; cabinets may be original
- Expected life: 20 to 50 years
- Provenance: seen

### Garden tub and tub/showers (`tub`)

- Material: Almond corner garden tub; two tub/shower combinations with 4 in. white wall tile and beige band
- Installed: 1995. Basis: Look original
- Expected life: 30 to 50 years (no sourced figure)
- Provenance: seen

### Primary shower (`shower`)

- Material: Tiled walk-in shower, framed obscure-glass enclosure
- Installed: 1995. Basis: Looks original
- Expected life: 30 to 50 years (no sourced figure)
- Provenance: seen

### Toilets (`toilet`)

- Material: Two-piece toilets, some almond
- Installed: unknown. Basis: Mixed ages
- Expected life: 50 to 100 years
- Provenance: seen

### Washer, dryer and utility sink (`laundry`)

- Material: Top-load washer, dryer, plastic utility sink
- Installed: unknown. Basis: Unknown; may not convey
- Expected life: 10 to 13 years
- Provenance: seen

### Built-ins, trim and closet shelving (`trim`)

- Material: Painted shelves beside the fireplace, mantels, baseboards, door and window casings, chair rail in the nook, wire closet shelving, bath mirrors
- Installed: unknown. Basis: Not dated; seen in your video
- Expected life: 30 to 60 years
- Provenance: seen

### Ceiling fans and light fixtures (`lights`)

- Material: Ceiling fans in the family room and primary bedroom, five-arm chandeliers in the foyer and dining room, dome pendant in the nook, light bars over the bath mirrors
- Installed: unknown. Basis: Not dated; seen in your video
- Expected life: 15 to 25 years
- Provenance: seen

## Site

### Privacy fence (`fence`)

- Material: White vinyl privacy fence with gates (installer tag seen)
- Installed: 2018. Basis: Permit F18011786, June 2018
- Expected life: 20 to 30 years (no sourced figure)
- Provenance: seen

### Driveway and walk (`drive`)

- Material: Broom-finish concrete, stained
- Installed: 1995. Basis: Looks original
- Expected life: 25 to 50 years (no sourced figure)
- Provenance: seen

## Cost source key

"permit" = a figure from this house's own permit; "national" = a published national range; "rough" = trade rule of thumb, not sourced.
