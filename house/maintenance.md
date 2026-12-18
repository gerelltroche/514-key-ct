# Maintenance, replacement plan and emergency shutoffs

What this file is: the 16-task upkeep schedule, the replacement cost and life table that drives the model's replacement plan, and the 8 emergency cards with shutoff locations. Generated from app/data2.js.

Last updated 2026-12-18.

## Upkeep schedule

| # | Task | How often | Season | Component | Where | Why |
|---|---|---|---|---|---|---|
| T1 | Change the A/C filter | monthly |  | `ah` | Air handler in the garage | Florida systems run most of the year; a clogged filter strains the unit. |
| T2 | Flush the A/C condensate drain | every 3 months |  | `ah` | White pipe at the air handler | Algae clogs the drain line and trips the float switch or floods the platform. |
| T3 | Test pool water and clean baskets | weekly (0.25 months) |  | `pool` | Pool and equipment pad | Weekly chemistry keeps the finish and equipment from wearing early. |
| T4 | Clean the pool cartridge filter | every 3 months |  | `pump` | Equipment pad, southwest corner | A dirty cartridge raises pump pressure and shortens motor life. |
| T5 | Test GFCI outlets and smoke alarms | every 6 months |  | `wire` | Baths, kitchen, garage, exterior | Safety devices fail silently. Smoke alarms are replaced at 10 years. |
| T6 | Service the A/C | yearly | Mar | `cond` | Condenser and air handler | A spring tune-up before the heavy cooling season catches low charge and worn parts. |
| T7 | Inspect the chimney | yearly | Oct | `flue` | Fireplace, attic and roof chase | The fire code standard calls for a chimney inspection every year, before the burning season. |
| T8 | Check the roof, skylights and chase cover | yearly | May | `shingle` | Roof | Do it before hurricane season starts June 1, and again after any major storm. |
| T9 | Clean gutters and downspouts | every 6 months | May | `soffit` | Eaves | Overflow wets the stucco and the slab edge. |
| T10 | Termite inspection | yearly |  | `slab` | Perimeter and attic | Subterranean termites are active year round in Central Florida. |
| T11 | Flush the water heater | yearly |  | `wh` | Garage, beside the laundry door | Sediment shortens tank life. |
| T12 | Re-caulk windows, doors and stucco cracks | every 2 years | Apr | `stucco` | Exterior walls | Exterior caulk lasts only a few years in this sun. |
| T13 | Check screen enclosure fasteners and panels | yearly | May | `cage` | Pool cage | Fasteners rust first; loose panels tear in storms. |
| T14 | Pressure wash driveway, deck and walls | yearly |  | `drive` | Driveway, pool deck | Mildew builds up quickly and makes the deck slippery. |
| T15 | Repaint the exterior | every 7 years |  | `xpaint` | Exterior walls | Paint is the stucco's weather seal; plan on every 5 to 10 years. |
| T16 | Renew the wind mitigation inspection | every 5 years |  | `truss` | Attic and openings | The form is valid for 5 years and earns the insurance discount. |

## Replacement plan

The app draws a 20-year replacement chart from install year plus expected life. The inputs are below; "unknown" install years are the gaps that stop a date being forecast.

| Component | Installed | Expected life (years) | Replacement cost | Cost source | Note |
|---|---|---|---|---|---|
| Roof shingles (`shingle`) | 2018 | 15 to 20 | $18,000 to $28,000 | permit | The 2018 re-roof was $16,380 by permit. Expect more today. |
| A/C condenser (`cond`) | unknown | 10 to 15 | $5,000 to $16,000 | national | Whole system, condenser and air handler together. |
| Ductwork (`duct`) | 1994 | 20 to 25 | $4,000 to $9,000 | rough |  |
| Water heater (`wh`) | unknown | 6 to 12 | $1,200 to $2,500 | rough |  |
| Main electrical panel (`panel`) | 1995 | 60 to 60 | $800 to $4,000 | national |  |
| Fireplace (`firebox`) | 1995 | 20 to 30 | $4,000 to $9,000 | rough | Factory-built unit and its chimney are replaced together. |
| Chimney chase and cap (`chase`) | 1995 | 8 to 20 | $500 to $2,000 | rough | Chase cover and cap. |
| Skylights (3) (`skylight`) | 1995 | 20 to 30 | $1,500 to $4,500 | rough | Three units, usually swapped with a re-roof. |
| Windows (`window`) | 1995 | 15 to 20 | $12,000 to $30,000 | rough | All windows and sliders; more with impact glass. |
| Garage door (`gdoor`) | unknown | 10 to 30 | $1,500 to $3,500 | rough |  |
| Garage door opener (`opener`) | unknown | 10 to 15 | $350 to $650 | rough |  |
| Exterior paint (`xpaint`) | unknown | 5 to 10 | $4,000 to $8,000 | rough |  |
| Carpet (`carpet`) | unknown | 8 to 10 | $4,000 to $8,000 | rough | About 1,200 sq ft of carpeted floor. |
| Kitchen appliances (`appl`) | unknown | 9 to 15 | $3,000 to $6,000 | rough | Refrigerator, range, microwave, dishwasher. |
| Pool and spa shell (`pool`) | 1996 | 25 to 50 | $6,000 to $12,000 | rough | Resurfacing the interior finish, not the shell. |
| Screen enclosure (`cage`) | 1996 | 25 to 40 | $2,500 to $15,000 | rough | Low end is a full re-screen, high end a new frame. |
| Pool pump, filter and chlorinator (`pump`) | unknown | 5 to 10 | $1,200 to $2,500 | rough |  |
| Pool and spa heater (`heater`) | unknown | 3 to 8 | $2,500 to $5,000 | rough |  |

## Emergency cards

Location confidence: "seen" = the item is visible in the walkthrough video at that spot; "find" = not located yet.

| # | Situation | What to do | Where | Confidence |
|---|---|---|---|---|
| E1 | Shut off water to one fixture | Turn the small stop valve under the sink or behind the toilet. The old manifold in the garage is disconnected, so its valves do nothing. | At each fixture; the kitchen sink valves are inside the sink cabinet | seen |
| E2 | Shut off all water | Main shutoff has not been located. A riser with a hose bib on the north side wall is the likely spot; the meter box at the street always works. | Not confirmed: check the north side wall, or the meter at the street | find |
| E3 | Cut power | Main breaker is at the top of the panel. The label on the door maps the circuits. | Garage back wall, left of the air handler | seen |
| E4 | Stop a water heater leak | Close the cold valve above the tank and switch off its breaker. | Garage, beside the door to the laundry | seen |
| E5 | A/C is flooding or will not stop | Pull the disconnect at the outdoor unit, or switch off the air handler breaker. | Outdoor unit at the southwest corner; air handler in the garage | seen |
| E6 | Smell gas | Close the valve on top of the propane tank, leave the area and call the gas supplier. | Propane tank on the south side of the house | seen |
| E7 | Pool pump or heater problem | Switch off at the timer or disconnect on the wall behind the equipment. | Equipment pad, southwest corner | seen |
| E8 | Chimney fire or smoke in the room | Close the glass doors on both sides, leave, and call 911. | Fireplace between the family room and primary bedroom | seen |

The main water shutoff (E2) has not been located. See open-questions.md.
