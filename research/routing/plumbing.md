# Water supply routing rules for the 514 Key Ct model (estimated route)

Scope: how a Florida re-pipe crew most likely ran the 2019 PEX in a single-story CMU / slab-on-grade / truss-roof house. Researched 2026-12-18. Everything here is a rule for drawing an ESTIMATE; nothing was traced in the house.

Confidence key: HIGH = stated by several independent sources or a manufacturer/industry guide. MED = stated by one or two contractor sources, consistent with trade practice. LOW = my inference from trade practice; no good source found.

Source quality note: Florida contractor marketing pages (Del-Air, Cool Today, Repipe Specialists) say almost nothing about routing. The usable detail came from repipe explainers written for slab homes in general, the Plastics Pipe Institute (PPI) PEX guide, the Uponor residential guide, and forum threads. I could not open the Florida Building Code text itself (the code viewer blocks automated readers), so code numbers below come from the PPI/Uponor guides, not from FBC section text. Handling of fixtures on exterior block walls is the weakest-sourced part.

## A. Overall layout

1. All new supply piping is overhead, in the attic. On a single-story slab house the re-pipe abandons the under-slab lines and runs new mains across the attic. Nothing new goes under or through the slab. Confidence HIGH.
   https://repipechampions.com/repipe-slab-foundation/ ; https://engineerfix.com/how-to-repipe-a-house-on-a-slab/ ; https://plumbingusa.pages.dev/blog/repiping-guide ; https://finehomebuilding.com/forum/re-piping-a-house-water-supply-lines

2. Draw trunk-and-branch, not home runs: one cold trunk and one hot trunk, tees off to each wet room. Trunk 3/4 in. (possibly 1 in. for the first cold leg from the entry to the water heater tee), branches 1/2 in. The abandoned garage manifold confirms the new system is not a manifold system at that location. Confidence MED for this house (one explainer claims home-run is used on most jobs; Florida crimp-ring PEX-B crews commonly tee in the attic; this is the main thing that varies).
   https://plumbingusa.pages.dev/blog/repiping-guide ; https://www.huduser.gov/Publications/PDF/pex_design_guide.pdf

3. Trunks take the short, straight path between wet rooms, not a neat perimeter loop. The cold trunk starts at the service entry, goes to the water heater, and both trunks then run together (hot and cold side by side) toward the kitchen/laundry group and the bath groups. Minimise total length; PEX coils bend, so gentle diagonals are realistic. Confidence MED (general design guidance: keep main and heater near the middle of fixture groups).
   https://www.huduser.gov/Publications/PDF/pex_design_guide.pdf

4. Height in the attic: lay the pipe low, on or just above the ceiling plane, resting on / strapped to the truss bottom chords and crossing them roughly perpendicular, underneath the loose insulation. Model height = top of ceiling drywall plus about 4 in. (top of a 2x4 bottom chord), not floating mid-attic. Confidence MED-HIGH (several sources say below the insulation line / close to the ceiling; one generic explainer says above insulation, which I discount for a hot Florida attic).
   https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/ ; https://greenbuildingadvisor.com/question/is-it-ok-to-run-the-main-water-supply-line-up-into-attic-to-be-supplied-throughout-the-home

5. Keep trunks where a person can crawl: toward the middle of the roof span, away from the low eaves. A 3/12 hip roof has almost no headroom within a few feet of the exterior walls, so pipe only goes near an eave when a fixture forces it. Avoid the skylight shafts, the chimney chase and the attic duct trunk (route around, do not pass through). Confidence LOW (inference from roof geometry and access).

6. Support: PEX 1 in. and smaller is supported at most every 32 in. horizontally. Trusses at 24 in. on centre therefore support it at every chord; no extra hangers needed in the drawing. Vertical runs: support about every 5 ft (one clamp mid-wall). Confidence HIGH.
   https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf ; https://constructioninstruction.com/wp-content/uploads/2020/11/Uponor-ResidPlumb_InsG_01901_0119.pdf

## B. Drops to fixtures

7. Every drop is inside a wall cavity. Never draw a pipe descending through open room air, through glass, through a window or door opening, or through a cased opening/arch. A drop goes: attic -> hole drilled in the double top plate -> down one stud bay -> fixture stop. Confidence HIGH.
   https://repipechampions.com/repipe-slab-foundation/ ; https://engineerfix.com/how-to-repipe-a-house-on-a-slab/

8. Prefer interior 2x4 stud walls for drops. Choose the wall the fixture's supply stops are already on; if that is an exterior wall, see rule 14. Confidence HIGH.
   https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/ ; https://repipechampions.com/repipe-slab-foundation/

9. Drop straight down in one stud bay, directly above the fixture connection. Horizontal travel happens in the attic, not in the wall (drilling studs sideways means opening a long strip of drywall). Allow at most one stud bay of sideways offset. Confidence MED (follows from the small-access-hole method all sources describe).
   https://plumbingusa.pages.dev/blog/repiping-guide

10. Pipe sits in the middle of the wall thickness. Where a pipe passes within about an inch of a stud/plate face, a steel plate protects it; nothing to draw, but keep the pipe centred in the wall, not on its surface. Confidence HIGH.
    https://repipechampions.com/repipe-slab-foundation/ ; https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf

11. Terminal heights (typical rough-in, LOW confidence on exact numbers, standard trade values): sink/vanity stops about 20 in. above floor, hot left and cold right, inside the cabinet; toilet stop about 6 to 8 in. above floor, cold only, left of the bowl centre; tub/shower valve about 28 in. (tub) or 45 to 48 in. (shower) above floor, hot and cold both; shower head about 78 in.; laundry box about 42 in.; hose bib about 18 to 24 in. above grade.

12. Tub and shower: both hot and cold drop in the VALVE wall (the wall with the handle and shower head), in the stud bay behind the valve. If the valve wall is tiled, the plumber reaches it from the room behind that wall. Never route across the glass side or the door side of an enclosure. The riser from the valve up to the shower head, and the drop to a tub spout, are in the same bay (those short pieces are typically not PEX; Uponor says not to use PEX to a tub spout). Confidence HIGH for valve wall, MED for access side.
    https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/ ; https://constructioninstruction.com/wp-content/uploads/2020/11/Uponor-ResidPlumb_InsG_01901_0119.pdf

13. Kitchen sink: lines come down in the wall directly behind the sink base cabinet and enter through the cabinet back; the access cut is hidden by the cabinet. Dishwasher (hot) and fridge ice maker (cold, 1/4 in. tube) are normally fed from the sink cabinet through the cabinet sides/toe space, not by their own attic drops; an ice-maker box with its own 1/2 in. cold drop in the wall behind the fridge is the alternative. Confidence MED-HIGH for sink, LOW-MED for ice maker.
    https://repipechampions.com/repipe-slab-foundation/

14. Fixtures on an exterior CMU wall (weakly sourced, treat as LOW-MED). The block wall has only a thin furring space (about 3/4 in. behind the drywall) and a solid concrete tie beam at the top, so there is no cavity to drop through from the attic. In order of least effort a re-pipe crew will:
    a. Drop in the nearest interior stud wall that meets the exterior wall, then run horizontally a short distance to the fixture inside the vanity/sink cabinet (behind the cabinet back or through the cabinet sides). Use this for kitchen sinks and vanities on exterior walls.
    b. If the exterior wall is framed out at that spot (window seat, tub deck, a furred-out wet wall or a 2x4 framed section, which builders used where original plumbing or a vent stack had to rise), drop inside that framing.
    c. Come down through the ceiling inside an upper cabinet / soffit / closet corner and continue inside the cabinetry.
    d. Last resort: a shallow drywall channel on the block (chiselled groove or furred-out bump) or a boxed surface chase.
    Model default: option a. Never draw the drop inside the block itself and never in front of a window. If the kitchen sink is under a window on an exterior wall, bring the lines down in the interior wall at the end of the cabinet run and travel behind the base cabinets below counter height.
    Sources (partial): https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/ (prefers interior walls); https://www.justanswer.com/plumbing/spj6o-vertical-water-lines-behind-paneling.html (lines in furring space on block are allowed if supported and protected)

15. Island or peninsula sink after a slab re-pipe (LOW): an island has no wall to the ceiling, so its supply cannot come from the attic without a visible column. A peninsula is fed from the wall it is attached to, running inside the cabinets. A true island usually keeps its under-slab feed or gets a slab trench. If this kitchen's sink is on a peninsula or wall run, use the wall; do not draw a mid-room drop.

16. Toilets: cold only, drop in the wall behind the tank. Laundry: hot and cold drop to a recessed washer box in the wall behind the washer; the utility sink tees off the same drop. Confidence MED.
    https://repipechampions.com/repipe-slab-foundation/

17. Water heater (garage alcove): the cold trunk drops down the alcove wall to the heater's cold inlet with a shutoff; the hot rises from the heater back up the same wall into the attic and becomes the hot trunk. The last piece to the tank is usually a flexible metal connector. Draw both risers against/in the alcove wall, side by side. Confidence MED-HIGH.
    https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/ ; https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf

18. Hose bibs: included in a whole-house re-pipe and tied to the new system. On a block wall the realistic options are (a) the bib at the service riser, fed directly at the entry, and (b) other bibs either left on their old under-slab feed (if the crew skipped them) or fed from the attic down an interior/garage wall and through the block low on the wall. PEX cannot be exposed outdoors, so anything outside the wall is copper/brass or sleeved. Confidence MED that they are tied in, LOW on the path.
    https://repipechampions.com/repipe-slab-foundation/ ; https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/

## C. Service entry and tie-in

19. The cold service comes underground from the meter at the street/sidewalk to a riser at an exterior wall, normally the front or side of the house on the garage side, with the main shutoff and a hose bib at that riser. A re-pipe ties in there: a new connection at/after the house shutoff, then through the wall and up into the attic (garage wall is the easy place, since garage walls can carry a surface or furred riser). Draw: buried line from the meter -> riser at the garage-side exterior wall -> through the wall -> up the inside of the garage wall -> attic. The exact wall is unknown for this house (systems.md lists the main shutoff as not located). Confidence MED on pattern, LOW on location.
    https://www.lauderhill-fl.gov/departments/utilities/water/home-valves ; https://plumbingusa.pages.dev/blog/repiping-guide

20. The buried yard line from meter to house is a separate scope and may or may not have been replaced in 2019. Confidence MED.
    https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/

## D. Old piping

21. Old under-slab supply lines are cut, capped and left in the concrete. Old stubs may still be visible at fixtures or in walls, dead. Draw them (if at all) as a separate abandoned layer, not connected to anything. Confidence HIGH.
    https://repipechampions.com/repipe-slab-foundation/ ; https://plumbingusa.pages.dev/blog/repiping-guide ; https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/

22. The old garage manifold is left in the wall, disconnected (matches what is seen at this house). Old pipe that is easy to reach is sometimes pulled; pipe sealed in walls or slab stays. Confidence HIGH.
    https://cliorlando.blogspot.com/2025/10/what-it-means-to-repipe-home-buyers.html ; https://www.veteranplumbing.us/whole-house-repiping-step-by-step-guide/

## E. Constraints that shape the route

23. No PEX in sunlight: no exposed PEX outdoors, none under the skylight shafts where daylight reaches. White PEX tolerates only about a month of direct sun. Confidence HIGH.
    https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf ; https://constructioninstruction.com/wp-content/uploads/2020/11/Uponor-ResidPlumb_InsG_01901_0119.pdf

24. Keep away from heat: at least 12 in. from non-IC recessed light cans (2 in. from IC-rated), at least 6 in. from a gas appliance flue (1 in. from double-wall B-vent). For this house: keep attic PEX at least 12 in., preferably a truss bay, away from the fireplace chimney and from any recessed lights. The water heater is electric, so no flue there. Confidence HIGH.
    https://constructioninstruction.com/wp-content/uploads/2020/11/Uponor-ResidPlumb_InsG_01901_0119.pdf ; https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf

25. Uninsulated hot and cold runs are kept about 6 in. apart when bundled; in practice draw the two trunks parallel a few inches apart. Confidence MED.
    https://constructioninstruction.com/wp-content/uploads/2020/11/Uponor-ResidPlumb_InsG_01901_0119.pdf

26. Bend radius: minimum about 6 times the outside diameter (about 4 in. for 1/2 in., 5 in. for 3/4 in., 7 in. for 1 in.). Sharp 90s in the drawing imply an elbow fitting; sweeping bends are equally realistic. Confidence HIGH.
    https://www.plasticpipe.org/common/Uploaded%20files/Technical/PEX%20Plumbing%20Design%20Installation%20Guide%20Third%20Edition_Ch9.pdf

27. Fittings: crimp tees in the attic are normal for trunk-and-branch and are permitted concealed; drops are usually one unbroken piece from the attic tee to the fixture stub-out. Confidence MED.
    https://greenbuildingadvisor.com/question/is-it-ok-to-run-the-main-water-supply-line-up-into-attic-to-be-supplied-throughout-the-home

28. Attic insulation: in Central Florida freeze risk is low; the pipe is buried under the ceiling insulation rather than individually wrapped, though some crews sleeve the hot line. Not something to draw. Confidence MED.
    https://greenbuildingadvisor.com/question/is-it-ok-to-run-the-main-water-supply-line-up-into-attic-to-be-supplied-throughout-the-home

## F. Drains and vents (brief)

29. Drains are original PVC under the slab and were not touched by the re-pipe. They run from each fixture toward a main building drain that exits toward the street sewer connection. Confidence HIGH (general), route LOW.
    https://finehomebuilding.com/forum/re-piping-a-house-water-supply-lines

30. Vents rise inside the wet walls behind fixtures (one per bath group, typically behind the toilet/lavatory wall; one for kitchen; one for laundry), pass through the top plate, and exit through the roof at least 6 in. above the shingles; vents from nearby fixtures may join in the attic before a single roof penetration. A lavatory, tub and toilet can share one 3 in. stack. Use the roof vent jacks visible in the photos/video to place stacks, then put the stack in the nearest wet wall directly below. An island sink would use a loop vent or an air admittance valve under the counter. Confidence HIGH (principle), LOW (positions).
    https://www.finehomebuilding.com/project-guides/plumbing/venting-options-for-plumbing-drains

31. Where an original fixture sits on an exterior block wall, its drain and vent had to rise somewhere: look for a furred-out or framed section of that wall, or a vent that jogs to an adjacent interior wall. That same spot is the likeliest place for a supply drop (rule 14b). Confidence LOW (inference).

## Things that vary by plumber (do not present as fact)

- Trunk-and-branch vs. a new manifold elsewhere (e.g. above the water heater) with home runs. Sources disagree on which is more common.
- Trunk size: 3/4 in. throughout vs. 1 in. to the first split.
- Pipe above vs. below the attic insulation, and whether hot is sleeved.
- Whether hose bibs and the meter-to-house yard line were included.
- How exterior-wall fixtures were reached (side-wall drop and cabinet run, furred chase, or soffit).
- Ice maker: 1/4 in. line from the sink cabinet vs. its own wall box.
- Whether PEX runs right to the electric water heater or stops at a metal flex connector (PPI recommends an 18 in. metal connector; Uponor allows direct connection to electric tanks where code allows).
- How much dead pipe was removed vs. left.

## Not established / would settle it

- The 2019 permit (P19013868) contractor name; calling them or reading the permit file could confirm layout.
- A look in the attic from the hatch would show trunk path and tee points in minutes.
- Location of the service riser and main shutoff (walk the garage-side exterior walls).
- Florida Building Code, Plumbing section text was not read directly.
