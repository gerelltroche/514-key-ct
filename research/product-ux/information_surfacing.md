# Information architecture and patterns for surfacing dense asset-condition information to non-experts (single-house digital twin)

Reading note: anything under "Cited Findings" was read on the linked page during this research. Anything under "Inferences" is my recommendation or synthesis, not a sourced fact. Topics I could not source are in "Gaps" and should not be presented as researched.

## 1. How do condition products summarize for non-experts, and what goes above the fold?

### Takeaway
Every product examined leads with a small set of counted, categorical facts (number of owners, number of accidents, number of findings per severity) before any detail, and puts the chronological record last. Severity is always a 3-level scale with a written key, and each finding carries a stable ID, a location, a plain description and a "who to call" line.

### Cited Findings
- Carfax's own guide lists the report order as: history-based value, vehicle overview (accident history, service record count, owner count, use type, mileage, title issues, open recalls), recent service highlights, additional history, title history, ownership history, then the chronological "detailed history", then accident/damage severity, warranty check, buyback guarantee. — [Carfax: How to read a Carfax report](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- For each owner Carfax shows purchase date, length of ownership, registration location, estimated miles per year and personal vs commercial use. — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- Carfax's damage section pairs a severity scale with a graphic of where on the vehicle the damage occurred (a direct precedent for linking a finding to a location on a model). — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- Carfax states its limits openly: it only has what was reported to it, does not hold the full history of every vehicle, and recommends pairing the report with an inspection and test drive. — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- Carfax Canada's 2020 redesign added a top summary of four counts (accident/damage reports, open recalls, service records, liens), per-section tooltips, glossary and FAQ links, a responsive layout and a printable version; the stated rationale was customer feedback, not published testing. — [Auto Remarketing Canada](https://www.autoremarketing.com/arcanada/carfax-canada-revamps-history-report-design)
- A Spectora-generated sample report opens with counts per category (25 "Moderate Concern", 5 "Major Concern") and uses three colour-coded levels: Minor Concern (blue, maintenance or typical for age), Moderate Concern (orange, could lead to further problems), Major Concern (red, potentially costly or a serious safety hazard). It adds a caveat that the category is not a ranking of importance. — [Spectora sample report](https://cdn.spectora.com/reports/sample_pdfs/698283aa-a053-4d5e-add8-40f335dc070f/original/sample-report.pdf?1557199402)
- Finding anatomy in that Spectora report: numbered ID plus section (e.g. "3.1.1 Siding, Flashing & Trim"), headline, location line, description paragraph, a "Recommendation" line naming the trade to contact, category label, optional photos/video. — [Spectora sample report](https://cdn.spectora.com/reports/sample_pdfs/698283aa-a053-4d5e-add8-40f335dc070f/original/sample-report.pdf?1557199402)
- Structure Tech's sample report puts a one-page summary of 31 findings (ID + title only) before the body, with three levels defined in an "Observation Key": Maintenance & Information (23), Attention Recommended (6), Critical/Important (2). — [Structure Tech sample report](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf)
- In the Structure Tech report each system section runs Information (what is there) → Limitations (what could not be checked) → Observations (findings). — [Structure Tech sample report](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf)
- Both inspection reports organise the body by building system (roof, exterior, structure, plumbing, electrical, heating, cooling, interior, attic, garage), not by room. — [Spectora sample](https://cdn.spectora.com/reports/sample_pdfs/698283aa-a053-4d5e-add8-40f335dc070f/original/sample-report.pdf?1557199402); [Structure Tech sample](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf)
- Facility Condition Index = cost of outstanding maintenance/repair/renewal ÷ current replacement value; bands attributed to IFMA are Good 0–5%, Fair 5–10%, Poor 10–30%, Critical above 30%. Higher is worse, and accuracy depends on the cost estimates. It can be computed per system as well as for the whole building. — [Designing Buildings Wiki: FCI](https://www.designingbuildings.co.uk/wiki/Facility_condition_index_FCI)

### Inferences
- Recommended above-the-fold content for this app (recommendation): one plain-language verdict sentence, then 4 count tiles mirroring the Carfax/inspection pattern: "N things need attention" (split by severity), "N components past or near end of expected life", "N open questions", "N owners / N permits on record". Counts first, money second.
- A single FCI-style number is tempting but risky here: with estimated ages and costs the ratio would be false precision. If used, show it as a band word (Good/Fair/Poor) with the cost range underneath, and compute it per system as well so it leads somewhere.
- Adopt the Information → Limitations → Observations triple per system. "Limitations" maps exactly to this app's "open questions" and makes absence of data visible instead of silent.
- Give every finding and component a stable short ID (e.g. "R-02 Roof covering") so it can be cited in a report, a deep link and a conversation with a contractor.

### Gaps
- Did not retrieve a HomeGauge sample report, or Spectora's own default category names (commonly cited as Maintenance Item / Recommendation / Safety Hazard) from a primary source; the Spectora report read here used an inspector-customised Minor/Moderate/Major scheme.
- Did not source ASTM E2018 property condition assessment structure (immediate vs short-term costs, reserve tables); behind a paywall and not searched.
- Carfax's use of icons and colour in the summary row is visible in its sample images but was not described in the text I could read.
- No health-dashboard source was reviewed.

## 2. Dashboard and overview-first best practices

### Takeaway
The overview must fit one screen, serve one task, and encode quantities with bar length or position, not gauges, donuts or colour. Start with the whole house, then let the user zoom and filter, and only then show record-level detail.

### Cited Findings
- Shneiderman's mantra is "Overview first, zoom and filter, then details-on-demand" (the one direct quote in these notes). — [Shneiderman 1996, "The Eyes Have It"](https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf)
- The same paper lists seven tasks: overview, zoom, filter, details-on-demand, relate (see relationships between items), history (undo/replay), extract (save, send or print a subset). Its data-type taxonomy includes 3D objects such as buildings, and temporal data such as timelines. — [Shneiderman 1996](https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf)
- NN/g separates operational dashboards (time-critical monitoring) from analytical ones (decision support); both should be a single-screen, at-a-glance view built around one task. — [NN/g: Dashboards and preattentive processing](https://www.nngroup.com/articles/dashboards-preattentive/)
- NN/g ranks length (bars) and 2D position as the most accurately read encodings for quantities and advises sorting bars; it advises against pie/donut charts, radial gauges and 3D charts, and against using colour to show magnitude. — [NN/g](https://www.nngroup.com/articles/dashboards-preattentive/)
- NN/g: shape and proximity are more dependable grouping cues than colour; colour should reinforce something already shown another way. About 8% of men and 0.5% of women have a colour-vision deficiency. — [NN/g](https://www.nngroup.com/articles/dashboards-preattentive/)
- IBM Carbon: there is no hard cap on status types, but beyond five or six they overwhelm; when rolling several statuses into one indicator, show the most severe. Use plain text, not an indicator, when nothing needs doing. — [Carbon: Status indicator pattern](https://carbondesignsystem.com/patterns/status-indicator-pattern/)

### Inferences
- This app is an analytical dashboard, so density is acceptable but everything should still fit one screen at the top level.
- Recommended count (recommendation, not sourced): 4 top-level tiles, at most 5; 8 to 10 system groups beneath them (Roof, Structure, Exterior, Plumbing, Electrical, HVAC, Interior, Site, Appliances), each as one row with a roll-up status using Carbon's "worst wins" rule.
- Remaining life is a length: show it as a horizontal bar per component, sorted by least remaining life first. Avoid a "home health score" gauge.
- Shneiderman's "relate" and "extract" tasks map to two features that are easy to forget: showing what a component is connected to (water heater → supply lines → panel circuit), and exporting a filtered subset as a report.
- Order everywhere by severity first, then by soonest expected action date, then by cost.

### Gaps
- Stephen Few's dashboard guidance (e.g. bullet graphs, single-screen rule) was not retrieved from a primary source; do not cite it from these notes.
- No sourced number for "ideal count of KPIs"; the 4–5 figure above is my recommendation.

## 3. Findings / issue list patterns

### Takeaway
Use three severity levels with defined, action-oriented labels, start with as few workflow statuses as possible, make the entire row clickable, and let completed items recede visually so unfinished ones stand out.

### Cited Findings
- Both inspection reports use exactly three severity levels with a printed key; labels describe consequence and action ("Attention Recommended", "Critical/Important ... serviced as soon as possible") and not just colour. — [Structure Tech sample](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf); [Spectora sample](https://cdn.spectora.com/reports/sample_pdfs/698283aa-a053-4d5e-add8-40f335dc070f/original/sample-report.pdf?1557199402)
- Distribution in a real report is heavily bottom-weighted (23 / 6 / 2), so the top level stays scarce and meaningful. — [Structure Tech sample](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf)
- GOV.UK task list: each row is task name, optional hint text and a status; the whole row is the link because users in testing tried to click the status tag. — [GOV.UK Design System: Task list](https://design-system.service.gov.uk/components/task-list/)
- GOV.UK shows "Completed" as plain unstyled text precisely so that incomplete rows draw the eye; status text is sentence case because capitals are harder to read. — [GOV.UK: Task list](https://design-system.service.gov.uk/components/task-list/)
- GOV.UK status vocabulary: Completed (plain), Incomplete / Not yet started (blue), In progress (teal), Cannot start yet (grey, row not linked), There is a problem (red, errors only). Begin with the minimum set, e.g. two, and add only when research shows need. — [GOV.UK: Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks/)
- GOV.UK: task names should start with a verb and describe the activity; large sets are split into headed groups. — [GOV.UK: Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks/); [GOV.UK: Task list](https://design-system.service.gov.uk/components/task-list/)
- Carbon defines attention tiers: high (act now), medium (no immediate action), low (informational). — [Carbon: Status indicator pattern](https://carbondesignsystem.com/patterns/status-indicator-pattern/)
- Baymard found horizontal filter/sort bars worked better than a vertical filter sidebar in a split list+map layout, because the sidebar squeezed the listings. — [Baymard: split view](https://baymard.com/blog/accommodations-split-view)

### Inferences
- Recommended severity labels (recommendation): "Act now" (safety or active damage), "Plan for it" (likely cost within about 5 years), "Keep an eye on it" (monitor / routine upkeep), plus a separate non-severity state "Unknown, needs checking". Keep severity (how bad) separate from workflow status (To do / Scheduled / Done) and from confidence (how sure).
- Recommended row anatomy for a finding, left to right: severity icon+word · verb-first title ("Replace water heater") · component and location chip · time window ("within 1–3 yrs") · cost range ("$1,800–2,600 est.") · confidence badge · chevron. One line on desktop, two on mobile.
- Default sort: severity, then soonest window. Default grouping: by severity for buyers, by system for owners. Filters as a horizontal chip bar: Severity, System, Area/floor, Time window, Confidence, Status. Show counts in each chip.
- Each finding needs one primary "what next" action, chosen from a short fixed set: Ask the seller, Get it inspected (with trade named, per the Spectora pattern), Get a quote, Add to maintenance plan, Mark as resolved.
- Buyer due-diligence checklist: GOV.UK task-list pattern, grouped ("Before you offer", "During inspection period", "Before closing"), two statuses to start (To do / Done).

### Gaps
- No primary research found on optimal number of severity levels for lay homeowners specifically; 3 is the observed industry convention.
- No sourced guidance on displaying repair cost ranges in list rows; the anatomy above is a recommendation.

## 4. Progressive disclosure and master-detail in a 3D/map + list interface

### Takeaway
Keep list and canvas side by side by default (not behind a toggle), make canvas navigation filter the list and persist, limit disclosure to two levels, and on mobile put detail in a non-modal bottom sheet over the model.

### Cited Findings
- NN/g: progressive disclosure shows the frequently needed items first and defers specialised ones; two levels is the practical limit, and designs with three or more tend to lose users. The trigger must be visible and its label must predict what is behind it. — [NN/g: Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- NN/g distinguishes staged disclosure (a linear wizard, good when steps are independent) from progressive disclosure (hierarchical, most users never open level two). — [NN/g: Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- Baymard hotel-search testing: 70% of sites defaulted to list-only and 65% of users on those sites never used the map; on Hilton's side-by-side layout 95% of users engaged the map. — [Baymard: split view](https://baymard.com/blog/accommodations-split-view)
- Baymard: panning/zooming the map should update the list and the constraint should persist; on Expedia 75% of users who zoomed and returned to the list got the unfiltered list back. — [Baymard: split view](https://baymard.com/blog/accommodations-split-view)
- Baymard: do not present the split view as an overlay (it hid sorting and confused Back; several Booking.com users mistook it for a different page). — [Baymard: split view](https://baymard.com/blog/accommodations-split-view)
- NN/g: a bottom sheet keeps part of the underlying screen visible and avoids re-orientation; non-modal sheets (Google Maps) let the user keep panning the map while reading details. — [NN/g: Bottom sheets](https://www.nngroup.com/articles/bottom-sheet/)
- NN/g bottom-sheet rules: support Back to dismiss, provide a visible close button (grab handles get missed), never stack sheets, do not use for long content or to replace page navigation. — [NN/g: Bottom sheets](https://www.nngroup.com/articles/bottom-sheet/)

### Inferences
- Desktop layout (recommendation): three regions. Left list (320–380 px), centre 3D canvas, right detail panel (360–420 px) that appears on selection and replaces nothing. The canvas never fully disappears.
- Sync contract (recommendation): hover a row → outline the mesh; hover a mesh → highlight the row and scroll it into view; click either → select both, open the detail panel, fly the camera only if the object is off-screen or occluded; isolating a floor/room/system in the canvas filters the list and shows a removable chip ("Showing: Attic ×"). Selection is stored in the URL.
- The detail panel is level two. Inside it, use sections that are all visible as headings (Summary, Condition and life, Evidence and sources, History, Related, Actions) and collapse bodies, not a third navigation level.
- Mobile: canvas on top, non-modal bottom sheet with three detents (peek = selected item title and status; half = list or summary; full = detail). Provide a close button and Back support.
- Because most people will not discover a hidden mode, the default view should already show status colouring on the model; X-ray and system isolation are visible toggles on the canvas, not buried in a menu.

### Gaps
- Material Design list-detail canonical layout page failed to load; Apple HIG split-view/inspector guidance, Figma and CAD property-panel conventions, Airbnb/Zillow/Google Maps specifics were not sourced. The hover/pin sync behaviour above is common practice but is my recommendation here, not a cited finding (Baymard's article did not cover hover or pin states, nor mobile).
- No research found specific to 3D model + list synchronisation for lay users.

## 5. Communicating uncertainty and provenance to lay users

### Takeaway
Show a point estimate with a numeric range, and add a separate, explicit confidence label. Numeric ranges convey uncertainty without costing trust; vague hedge words do not register, and blunt verbal uncertainty lowers trust.

### Cited Findings
- Across five experiments (n = 5,780, including a BBC News field test), numeric ranges raised perceived uncertainty (d ≈ 0.43) without meaningfully lowering trust in the number or the source (source trust d ≈ −0.03); explicit verbal uncertainty statements raised perceived uncertainty more (d ≈ 0.88) but cut trust in the number (d ≈ −0.55) and slightly in the source (d ≈ −0.21). — [van der Bles et al. 2020, PNAS](https://pmc.ncbi.nlm.nih.gov/articles/PMC7149229)
- In the same study, hedges such as "estimated" or "around" did not measurably register as uncertainty. The authors recommend a point estimate plus numeric range. — [van der Bles et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7149229)
- Padilla, Powell, Kay and Hullman (two experiments, about 90 participants each): a High/Medium/Low forecaster-confidence label moved trust ratings in order (Low least trusted) while the displayed spread barely affected trust; both the label and the spread made decisions more cautious, and without any confidence cue people took more risk than optimal. They recommend giving a qualitative confidence statement together with quantified uncertainty. — [Padilla et al. 2021, Frontiers in Psychology](https://pmc.ncbi.nlm.nih.gov/articles/PMC7868089)
- Individual differences were large in that study: roughly half the participants barely changed their decision in response to the confidence label. — [Padilla et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7868089)
- A 2024 review summarises prior findings that people read a statistic more accurately when it is directly visible than when they must estimate it from an area; that probability stated in text supported better decisions than probability read off a map; that viewers compare the distance between estimates and ignore the uncertainty; and that readers carry ordinary chart-reading habits into uncertainty displays even when invalid. — [Mason et al. 2024 (arXiv 2411.10482)](https://ar5iv.arxiv.org/html/2411.10482)
- Carfax models the "state the limits of the data" disclosure: coverage depends on what sources reported. — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)

### Inferences
- Provenance tiers (recommendation), each with icon + word, never colour alone:
  - "Verified" (solid check): from a document or record, e.g. permit, tax record, dated invoice. Shows source name and date.
  - "Reported" (speech bubble): stated by a listing, seller or agent, not independently confirmed.
  - "Observed" (eye): seen in photos or video; shows the frame/thumbnail.
  - "Estimated" (dashed outline): inferred from build year, typical practice or model reasoning; shows the reasoning in one sentence.
  - "Unknown" (question mark): no evidence; becomes an open question.
- Never print a bare year for an estimated age. Print "about 2008–2012 (estimated from permit gap)" and draw the bar end as a faded/hatched range, not a hard edge. Print remaining life as a range ("3–8 years left"), and cost as a range rounded to the nearest $100 or $500.
- Put confidence in text next to the number as well as in the 3D styling (e.g. estimated pipe runs drawn dashed/translucent with a legend entry "Assumed route"), because the review evidence says text beats decoding a visual.
- Every fact row gets a "Source" line and a "Last verified" date; unverified items older than a chosen threshold (recommend 12 months for condition, never for static facts like build year) show "Not re-checked since <date>".
- Because confidence labels move trust more than spread does, define the tiers by rule (what evidence qualifies) and publish the rule in a "How we know" page; do not let the label drift into a vibe.
- Give a house-level coverage line on the overview: "38 of 55 components have at least one verified or observed source; 17 are estimates."

### Gaps
- No study found on confidence badges specifically in real-estate or home-inspection products.
- Did not retrieve the Padilla/Kay/Hullman "Uncertainty Visualization" handbook chapter itself (frequency framing, quantile dotplots, hypothetical outcome plots); only the 2021 experiment paper and a third-party review were read.
- The Mason et al. review reports few effect sizes; treat its summaries as secondary.

## 6. Timeline design for an asset's past and future

### Takeaway
Sourced precedent supports a chronological record placed after the summary, grouped by owner, with ownership duration explicit. A combined history + forecast timeline with lifecycle bars is a sound extension but is my design recommendation, not something I found documented.

### Cited Findings
- Carfax separates "Ownership history" (per-owner block with start date and duration) from "Detailed history" (single chronological event list covering sales, service, accidents, inspections), and places both after the summary sections. — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- Carfax forecasts forward only in a narrow, caveated way (estimated remaining warranty, with a note on what the estimate ignores). — [Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)
- Shneiderman classes temporal data (items with start and end that may overlap) as its own data type needing its own view, and lists "history" and "relate" among core tasks. — [Shneiderman 1996](https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf)
- Length on a common scale is the most accurately read quantitative encoding, which supports horizontal lifecycle bars. — [NN/g](https://www.nngroup.com/articles/dashboards-preattentive/)

### Inferences
- Recommended structure (recommendation): one horizontal time axis from build year to about 20–30 years ahead, with a fixed vertical "Today" line.
  - Top band: ownership spans as labelled blocks (name/initials, years held).
  - Second band: event markers (permits, sales, renovations, storms) with icon by type; solid for verified, hollow for reported/estimated.
  - Below: one lifecycle bar per component or system, starting at install date and ending at expected end of life; the part left of Today is solid, the part right is lighter; uncertain start or end is drawn as a gradient/hatched cap spanning the range. Bars sorted by end date.
- Scrubbing the timeline (the date picker requested by the user) should set the 3D model's state to that date and filter the list to "what existed then"; show the scrub date as a persistent chip with a one-click "Back to today".
- Offer a plain vertical list version of the same events (newest first, grouped by owner) for mobile, print and screen readers.
- Forward view should be bucketed for lay users: "Now", "Next 1–2 years", "3–5 years", "6–10 years", "Later", with summed cost ranges per bucket.

### Gaps
- No sourced guidance found on GitHub-style or financial-app timeline conventions, today markers, or Gantt-style remaining-life bars; searches for these were not run within budget. Treat this whole section's design as recommendation.

## 7. Navigation for a two-mode product (buying vs owning)

### Takeaway
I found no source that directly compares tabs with a mode switch for this situation. The applicable sourced principles are: two disclosure levels, staged flows only for genuinely sequential work, verb-first plain names, and minimal statuses.

### Cited Findings
- Staged (wizard-like) disclosure fits tasks with distinct, mostly independent steps and breaks down when users need to move back and forth. — [NN/g: Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- Labels on navigation into deeper content must set an accurate expectation of what is behind them. — [NN/g: Progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- Name tasks with a leading verb; group long task sets under short headings such as "Check before you start"; let people do tasks in any order where possible. — [GOV.UK: Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks/)
- Empty states are a better place for teaching than forced tutorials. — [NN/g: Empty states](https://www.nngroup.com/articles/empty-state-interface-design/)

### Inferences
- Recommendation: one shared set of sections, with a two-option mode switch in the header ("I'm buying" / "I own it") that changes defaults, not the structure. Same data, different first screen, ordering and verbs.
  - Buying mode: overview leads with risks, unknowns and "questions to ask"; findings grouped by severity; checklist is due diligence; costs framed as "first 5 years".
  - Owning mode: overview leads with "due soon" and upcoming replacements; findings grouped by system; checklist is seasonal maintenance; adds logging (I replaced this, attach receipt), which upgrades provenance to Verified.
- Plain-language section names (recommendation): "Overview", "Needs attention" (findings), "What's in the house" (components), "History" (owners, permits, timeline), "Unknowns" (open questions), "Plan" (checklist, budget), "Report" (export). Avoid "Assets", "FCI", "Provenance", "Digital twin" in the UI.
- No forced tour. On first load show a three-item orientation in the overview ("Click anything in the model", "Red and amber items are listed here", "Dashed means estimated") that dismisses permanently.

### Gaps
- No primary source found on mode switches vs tabs, or on real-estate buyer-vs-owner product navigation; this section is recommendation. Apple HIG and Material navigation guidance were not retrieved.

## 8. Command palette, search, shortcuts, deep links, empty states, export

### Takeaway
A single always-available palette with forgiving search and aliases is the fastest route to "the right item" among about 55 components; empty states must say why they are empty and offer the next step; export should be a first-class, printable subset.

### Cited Findings
- Superhuman's published rules for a command palette: one shortcut that works on every screen and toggles the palette; every command reachable there; fuzzy, case-insensitive matching; aliases per command with the matched alias displayed beside the canonical name; ranking with boosts for context and recent use; hide only what is irrelevant in the current context; show each action's keyboard shortcut in the list so people learn it. — [Superhuman: How to build a remarkable command palette](https://blog.superhuman.com/how-to-build-a-remarkable-command-palette/)
- NN/g: an empty state should do three jobs: say what the system status is (nothing matches vs still loading vs error), teach what the area is for, and give a direct path to the key action. Avoid blank areas, premature "no records" during loading, and vague instructions. — [NN/g: Empty states](https://www.nngroup.com/articles/empty-state-interface-design/)
- Shneiderman lists "extract" (save, send, print a sub-collection or the query) as a core task. — [Shneiderman 1996](https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf)
- Carfax Canada's redesign explicitly kept the report printable and added tooltips, glossary and FAQ links per section. — [Auto Remarketing Canada](https://www.autoremarketing.com/arcanada/carfax-canada-revamps-history-report-design)

### Inferences
- Palette (recommendation): Cmd/Ctrl+K plus a visible search field in the header labelled "Search the house" (a shortcut-only palette is invisible to non-experts). Results grouped: Components, Findings, Rooms/areas, Documents and permits, People/owners, Actions (Toggle X-ray, Isolate plumbing, Export report). Aliases matter for lay vocabulary: "AC" → HVAC condenser, "hot water" → water heater, "breaker box" → electrical panel, "fireplace" → chimney/flue.
- Shortcuts (recommendation): `/` or Cmd+K search, `X` X-ray, `1–9` isolate system, `F` frame selection, `[` `]` previous/next finding, `Esc` clear selection, `?` shortcut sheet.
- Deep links: every component, finding, document and saved view (camera + filters + date) has a URL; "Copy link" in each detail panel.
- Empty-state copy examples (recommendation): no filter results → "Nothing matches these filters. Clear filters"; no findings in a system → "No issues recorded for Electrical. 3 items here are estimates, see Unknowns"; no documents → "No permits found for this period. Records before 1995 may not be online."
- Export: "Report" builds a printable/PDF summary with the same order as the overview (verdict, counts, findings by severity, unknowns, timeline, sources appendix), with options for full or filtered, and a share link.

### Gaps
- Only one practitioner source (Superhuman) on command palettes; no usability study on palette discoverability for non-technical users was found. NN/g search guidance and Baymard autocomplete research were not retrieved.

## 9. Risk microcopy and accessible status colour

### Takeaway
Status must be carried by at least two channels besides colour (icon/shape and a word), with 3:1 contrast for the indicator; labels in sentence case; red reserved for the top level only. Risk wording should state consequence, timeframe and next step, with numeric ranges instead of adjectives.

### Cited Findings
- WCAG 2.2 SC 1.4.1 (Level A) requires that colour is not the sole visual means of conveying information; sufficient techniques include adding text or an icon/pattern alongside colour. — [W3C: Understanding Use of Color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
- Carbon: status colours need at least 3:1 contrast against the background and each other; light yellow/orange indicators need an outline and text. Colour roles: red = danger/error, orange = serious warning, yellow = warning, green = normal, blue = informational/progress, grey = not started, purple = undefined/outlier. — [Carbon: Status indicator pattern](https://carbondesignsystem.com/patterns/status-indicator-pattern/)
- Carbon is internally inconsistent on the redundancy rule: one section asks for at least three of symbol, shape, colour and text; another says at least two of colour, shape or symbol. — [Carbon: Status indicator pattern](https://carbondesignsystem.com/patterns/status-indicator-pattern/)
- Atlassian: do not rely on colour alone for a status lozenge; pair with a clear label and an icon where relevant; use sentence case; labels truncate at 200 px so keep them short. — [Atlassian Design: Lozenge](https://atlassian.design/components/lozenge/usage)
- GOV.UK: reserve red for genuine problems only; sentence case over capitals; de-emphasise the "fine/done" state. — [GOV.UK: Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks/)
- Explicit verbal uncertainty lowers trust while numeric ranges do not, which argues for numbers over adjectives in risk copy. — [van der Bles et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7149229)
- A real inspection report notes that its severity category is not a measure of importance and all items should be addressed, i.e. the industry pairs calm labels with a clear call to act. — [Spectora sample report](https://cdn.spectora.com/reports/sample_pdfs/698283aa-a053-4d5e-add8-40f335dc070f/original/sample-report.pdf?1557199402)

### Inferences
- Status set (recommendation), each = colour + distinct shape + word:
  - Act now: red, filled octagon/triangle with "!".
  - Plan for it: amber/orange, filled diamond, dark outline.
  - Keep an eye on it: blue, circle with "i" or eye.
  - Looks fine: no badge at all, plain grey text "No issues recorded" (follow GOV.UK: do not paint the house green; green implies a guarantee the data cannot support).
  - Unknown: purple or grey dashed circle with "?".
- In the 3D view apply the same rule: status tint plus an outline style or pin glyph, and a legend that is always visible. Estimated geometry is dashed/translucent regardless of status.
- Copy formula (recommendation): what it is + what the evidence says + what that usually means + what to do. Example: "Water heater: installed about 2011–2013 (estimated). Tank heaters typically last 8–12 years, so budget $1,800–2,600 for replacement in the next 1–3 years. Ask the seller for the install date."
- Words to avoid: "failing", "dangerous", "critical" (unless a verified safety issue), "guaranteed", "healthy", "passed". Prefer "past its typical lifespan", "worth checking", "no record found", "typical for a house of this age".
- Always distinguish "no issues found" from "not checked".

### Gaps
- WCAG SC 1.4.11 (non-text contrast, 3:1) and 1.4.3 (text contrast 4.5:1) were not fetched directly; the 3:1 figure here is as cited by Carbon. Verify against W3C before quoting.
- No research retrieved on risk-communication wording for homebuyers specifically (e.g. plain-language risk literature); microcopy examples are my recommendations. Typical-lifespan and cost figures in the example sentence are placeholders, not sourced.

## 10. Proposed information architecture (implementable outline)

### Takeaway
One persistent shell (header with search and mode switch, list on the left, 3D canvas in the centre, detail panel on the right, timeline docked at the bottom) with seven plain-named sections; each section leads with counts, then a severity-sorted list, then detail on demand.

### Cited Findings
- Structural basis: summary counts first and chronology last ([Carfax](https://www.carfax.com/buying/how-to-read-a-carfax-report)); three severity levels with a key and Information/Limitations/Observations per system ([Structure Tech](https://structuretech.com/wp-content/uploads/2021/04/Structure-Tech-Home-Inspections-Sample-Report.pdf)); overview → zoom/filter → details ([Shneiderman](https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf)); side-by-side list and canvas with persistent canvas-driven filtering ([Baymard](https://baymard.com/blog/accommodations-split-view)); two disclosure levels ([NN/g](https://www.nngroup.com/articles/progressive-disclosure/)); non-modal bottom sheet on mobile ([NN/g](https://www.nngroup.com/articles/bottom-sheet/)); point estimate + range + confidence label ([van der Bles](https://pmc.ncbi.nlm.nih.gov/articles/PMC7149229); [Padilla et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC7868089)); redundant status encoding ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html); [Carbon](https://carbondesignsystem.com/patterns/status-indicator-pattern/)).

### Inferences
Everything below is my recommendation.

**A. Shell**
- Header: address · mode switch (I'm buying / I own it) · "Search the house" field (Cmd/Ctrl+K) · Report/Share.
- Left rail (section nav + list, 320–380 px). Centre: 3D canvas with on-canvas toggles (X-ray, Systems, Floors, Status colours, Legend). Right: detail panel on selection (360–420 px). Bottom: collapsible timeline strip with Today marker and date scrubber.
- Mobile: canvas top, bottom sheet with peek/half/full; section nav as bottom tabs (max 5: Overview, Attention, House, History, More).

**B. Sections and what each shows first**
1. Overview
   - Verdict sentence (one line, generated by rule).
   - 4 tiles: Needs attention (n, split Act now / Plan / Watch) · Near end of life (n of 55) · Unknowns (n) · Next 5 years cost range.
   - Coverage line: "x of 55 components verified or observed; y estimated."
   - System roll-up: 8–10 rows, each = system name, worst status, mini remaining-life bar, count of findings. Click → filters list and isolates system in 3D.
   - Top 5 findings by severity, "See all".
2. Needs attention (findings)
   - Chip filter bar with counts; default sort severity → soonest; group toggle (severity / system / area).
3. What's in the house (components)
   - Grouped by system; switchable to by room/floor. Remaining-life bars sorted shortest first. Search-within.
4. History
   - Owner blocks (years held, changes made), permit list, event timeline; lifecycle bars; date scrubber drives 3D.
5. Unknowns
   - Open questions as a task list: question, why it matters, how to find out (ask seller / pull permit / inspect), status.
6. Plan
   - Buying: due-diligence checklist grouped by stage. Owning: seasonal maintenance + replacement budget by time bucket.
7. Report
   - Printable/PDF, full or filtered; share link; sources appendix; "How we know" method page.

**C. Component row / card anatomy**
- Row: status glyph+word · name ("Water heater") · location chip ("Garage") · remaining-life bar with range cap · "3–8 yrs left" · provenance badge (Verified / Reported / Observed / Estimated / Unknown) · findings count.
- Detail panel sections, in order:
  1. Header: ID, name, system, location, "Show in model", copy link.
  2. At a glance: material/type, installed (point or range), typical lifespan range, remaining range, replacement cost range. Each value has its own provenance badge.
  3. Condition and findings: linked finding rows.
  4. Evidence: photos/video frames, documents, source name, date, "Last verified".
  5. How we estimated this: one or two sentences, shown only for Estimated values.
  6. History: events for this component.
  7. Connected to: upstream/downstream components (opens them, highlights in X-ray).
  8. Actions: Ask seller · Add to plan · Log replacement/repair · Correct this · Add document.

**D. Finding row / card anatomy**
- Row: severity glyph+word · verb-first title · component + location chip · time window · cost range · confidence badge · workflow status (To do / Scheduled / Done).
- Detail panel sections, in order:
  1. Header: ID, title, severity with one-line definition, "Show in model".
  2. What we saw: plain description plus evidence thumbnail.
  3. Why it matters: consequence if ignored, in one or two sentences.
  4. What to do next: single primary action plus who to call (trade).
  5. Cost and timing: range, basis for the range, time window.
  6. How sure are we: provenance tier, source, last verified, what would raise confidence.
  7. Related: component, other findings on the same system, relevant permits/events.

**E. Data fields implied**
- Component: id, name, aliases[], system, location(room, floor), meshIds[], material, installDate{min,max,point}, life{min,max}, replaceCost{min,max}, status, provenance per field {tier, source, date, note}, connectedTo[], documents[], events[].
- Finding: id, title, componentId, severity, window{min,max}, cost{min,max}, evidence[], consequence, nextAction{type, trade}, provenance, workflowStatus, createdAt, verifiedAt.

**F. Rules**
- Worst-status-wins roll-ups; no green "healthy" state; never a bare number for an estimate; every list filter and canvas isolation shows as a removable chip; selection, filters, camera and date are in the URL.

### Gaps
- This IA has not been user-tested; the panel widths, tile count, tier names and shortcut set are starting points to validate with 5 or so buyers and owners.
