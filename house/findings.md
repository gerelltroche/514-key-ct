# Findings

What this file is: the 15 numbered findings from the model's buying view, in the model's own order, each with severity, why it matters, the evidence and its provenance, the suggested action, who to call, a cost range and whether it is an insurance item. Generated from app/data2.js.

Last updated 2026-12-18.

Severity levels: Act now, Plan for it, Keep an eye on it. In the Evidence line, "Verified" means a public record, "Observed" means seen in video or photos, "Reported" means told to the buyer (seller-side report or the buyer's own account), and "Estimated" means a guess. Cost ranges come from the cost table in data/house.json.

| # | Severity | Finding | Insurance item |
|---|---|---|---|
| F1 | Act now | A/C age does not match the county record | yes |
| F2 | Act now | Three county permits expired without a final inspection | no |
| F3 | Act now | Fireplace and chimney are original, 31 years old | yes |
| F4 | Act now | Electrical panel brand and size are unknown | yes |
| F5 | Act now | Confirm no polybutylene pipe remains | yes |
| F6 | Act now | Gas pool heater, propane line and water heater have no permit | no |
| F7 | Act now | Past hurricane roof leak, and 31-year-old skylights | no |
| F8 | Plan for it | Ductwork is original from 1994 | no |
| F9 | Plan for it | Roof is 8 years old; insurers look harder at 15 | yes |
| F10 | Plan for it | Windows and sliders are original single-pane aluminum | yes |
| F11 | Plan for it | Pool is 30 years old; surface and screen age unknown | no |
| F12 | Plan for it | Water heater age unknown | yes |
| F13 | Keep an eye on it | Garage door opener, appliances and carpet are older | no |
| F14 | Keep an eye on it | Stucco and the framed chimney chase | no |
| F15 | Keep an eye on it | Property tax will reset after the sale | no |

## F1. A/C age does not match the county record

- Severity: Act now
- System: Heating and cooling
- Components: `cond`, `ah`
- Why it matters: You were told the A/C is about 2 years old. The last county A/C permit is from September 2009 and nothing has been filed since. The county requires a mechanical permit for any A/C replacement, so either a newer system went in without one, or the 2009 system is still there at 17 years old, past its typical 10 to 15 years here.
- Evidence: Verified: county permit H09003425 (5 ton, 15 SEER, expired with no inspection). Reported: about 2 years old, from the report you shared.
- Suggested action: Read the data plates on the condenser and air handler during inspection. If it is the 2009 system, ask for a credit toward replacement.
- Who: Home inspector, then A/C contractor
- Cost range: $5,000 to $16,000 (cost entry `cond`, source: national; Whole system, condenser and air handler together.)
- Insurance item: yes

## F2. Three county permits expired without a final inspection

- Severity: Act now
- System: Site
- Components: `cond`, `pool`, `fence`
- Why it matters: Expired permits stay with the property, not the seller, and title insurance does not cover them. State law limits the downside for a buyer: the county may not fine an arms-length buyer or refuse them new permits only because a previous owner left a permit unclosed, and it may close a permit more than 6 years old without an inspection if it sees no safety hazard. The county's stated practice is that an expired permit is replaced with a new permit and the remaining inspections are done.
- Evidence: Verified: A/C change-out 2009 (H09003425), pool electrical 1996 (E96003901), wood fence 1995 (B95000476). Verified: Florida Statutes s. 553.79(17) and (18) (2023 text); Orange County Fast Track FAQ on expired permits.
- Suggested action: Ask your attorney to order a permit and municipal lien search and to have the seller close these before closing. All three are more than 6 years old, so the county has the power to close them without an inspection; the county's contact for expired permits is PermittingServices@ocfl.net.
- Who: Closing attorney
- Cost range: none given
- Insurance item: no

## F3. Fireplace and chimney are original, 31 years old

- Severity: Act now
- System: Fireplace and chimney
- Components: `firebox`, `flue`, `chase`
- Why it matters: Factory-built fireplaces of this kind are commonly worn out at 20 to 30 years. The sheet-metal chase cover on the roof is the usual leak point, and this house has a reported past roof leak. The make and model are unknown.
- Evidence: Verified: county lists the fireplace as 1995. Observed: framed stucco chase with a metal cap in your video. Estimated: flue size and route.
- Suggested action: Order a Level 2 chimney inspection with a camera before the inspection period ends, and photograph the rating plate inside the firebox. Do not use it until then.
- Who: Certified chimney sweep
- Cost range: $4,000 to $9,000 (cost entry `firebox`, source: rough; Factory-built unit and its chimney are replaced together.)
- Insurance item: yes

## F4. Electrical panel brand and size are unknown

- Severity: Act now
- System: Electrical
- Components: `panel`
- Why it matters: The panel looks original to 1994. Florida insurers ask about the panel on the 4-point inspection and reject some brands of that era.
- Evidence: Observed: gray flush panel in the garage, label not readable in the video.
- Suggested action: Have the inspector open the panel and record the brand, amperage and any signs of overheating.
- Who: Home inspector
- Cost range: $800 to $4,000 (cost entry `panel`, source: national)
- Insurance item: yes

## F5. Confirm no polybutylene pipe remains

- Severity: Act now
- System: Plumbing
- Components: `pex`, `manifold`
- Why it matters: The house was re-piped in PEX under permit in 2019, which is good news. The original garage manifold was not reused: it is cut off and abandoned in the wall. It is a type that was commonly installed with polybutylene, and some insurers will not cover a house that still has any in service.
- Evidence: Verified: re-pipe permit P19013868, final passed Dec 17, 2019. Observed: white PEX at two sinks. Reported by you: the manifold lines are cut and it was never reconnected. Estimated: that the original tubing was polybutylene.
- Suggested action: Ask the inspector to confirm the cut stubs at the old manifold are dead, and to check the attic and the line from the meter for gray pipe still in service.
- Who: Home inspector
- Cost range: none given
- Insurance item: yes

## F6. Gas pool heater, propane line and water heater have no permit

- Severity: Act now
- System: Pool and spa
- Components: `heater`, `propane`, `wh`
- Why it matters: All three look recent but the county has no permit for any of them. The county requires a plumbing permit to replace a water heater, and its gas permit application lists pool heaters. Unpermitted gas work is a safety question first and a paperwork question second.
- Evidence: Observed in your video. Verified: no matching permit in the county's address search; the county's permit guide and gas permit application.
- Suggested action: Ask the seller for install dates and invoices, and whether the propane tank is owned or leased. Have the gas line checked.
- Who: Seller, then licensed gas contractor
- Cost range: none given
- Insurance item: no

## F7. Past hurricane roof leak, and 31-year-old skylights

- Severity: Act now
- System: Roof
- Components: `shingle`, `skylight`
- Why it matters: A past roof leak was reported. The roof itself was replaced in 2018, but the three skylights over the family room look original and old skylights are a common leak point.
- Evidence: Reported: leak, from the report you shared. Verified: 2018 re-roof. Observed: skylights look original.
- Suggested action: Ask for the leak repair invoice. Have the inspector check the ceiling around the skylights and the chimney with a moisture meter.
- Who: Home inspector
- Cost range: $1,500 to $4,500 (cost entry `skylight`, source: rough; Three units, usually swapped with a re-roof.)
- Insurance item: no

## F8. Ductwork is original from 1994

- Severity: Plan for it
- System: Heating and cooling
- Components: `duct`
- Why it matters: The 2009 A/C permit states no ductwork was replaced. Flexible attic ducts of this age often leak or sag, which costs cooling and comfort.
- Evidence: Verified: permits H94007217 and H09003425. Estimated: duct routes.
- Suggested action: Budget to replace the ducts with the next A/C system. Ask the inspector to look at them in the attic.
- Who: A/C contractor
- Cost range: $4,000 to $9,000 (cost entry `duct`, source: rough)
- Insurance item: no

## F9. Roof is 8 years old; insurers look harder at 15

- Severity: Plan for it
- System: Roof
- Components: `shingle`
- Why it matters: Shingle roofs here last about 15 to 20 years. From around 2033 an insurer may ask for proof of remaining life. The finalized 2018 permit is your proof of age.
- Evidence: Verified: permit T18022791, final passed Oct 6, 2018.
- Suggested action: Keep the permit on file. Get a wind mitigation inspection now for the insurance discount.
- Who: Wind mitigation inspector
- Cost range: $18,000 to $28,000 (cost entry `shingle`, source: permit; The 2018 re-roof was $16,380 by permit. Expect more today.)
- Insurance item: yes

## F10. Windows and sliders are original single-pane aluminum

- Severity: Plan for it
- System: Exterior shell
- Components: `window`, `slider`
- Why it matters: They are past typical life and have no storm protection, which raises the wind portion of the insurance premium.
- Evidence: Observed in photos and video. Assumed original to 1995.
- Suggested action: Ask the wind mitigation inspector what opening protection would save. Budget for shutters or impact windows.
- Who: Wind mitigation inspector
- Cost range: $12,000 to $30,000 (cost entry `window`, source: rough; All windows and sliders; more with impact glass.)
- Insurance item: yes

## F11. Pool is 30 years old; surface and screen age unknown

- Severity: Plan for it
- System: Pool and spa
- Components: `pool`, `cage`, `pump`
- Why it matters: The shell dates from 1996. Interior finishes run on a 10 to 20 year cycle and screen frames about 25 to 40 years. Nobody has said when either was last redone.
- Evidence: Verified: pool permit B96003833, final May 31, 1996. Observed: equipment in your video.
- Suggested action: Add a pool inspection. Ask the seller when it was last resurfaced and re-screened.
- Who: Pool inspector
- Cost range: $6,000 to $12,000 (cost entry `pool`, source: rough; Resurfacing the interior finish, not the shell.)
- Insurance item: no

## F12. Water heater age unknown

- Severity: Plan for it
- System: Plumbing
- Components: `wh`
- Why it matters: Tank water heaters last about 6 to 12 years here. It looks recent, and the 4-point inspection will record its age.
- Evidence: Observed: Rheem electric tank in the garage. No permit on file.
- Suggested action: Read the date on the label.
- Who: Home inspector
- Cost range: $1,200 to $2,500 (cost entry `wh`, source: rough)
- Insurance item: yes

## F13. Garage door opener, appliances and carpet are older

- Severity: Keep an eye on it
- System: Exterior shell
- Components: `opener`, `appl`, `carpet`
- Why it matters: None is urgent. They are the likely small replacements in your first few years.
- Evidence: Observed in your video.
- Suggested action: Budget for them; no action before closing.
- Who: nobody needed
- Cost range: $3,000 to $6,000 (cost entry `appl`, source: rough; Refrigerator, range, microwave, dishwasher.)
- Insurance item: no

## F14. Stucco and the framed chimney chase

- Severity: Keep an eye on it
- System: Exterior shell
- Components: `stucco`, `chase`
- Why it matters: Hairline stucco cracks on block are normal. The framed parts, the chimney chase and gable ends, are where trapped water does damage.
- Evidence: Estimated from typical construction; nothing specific seen.
- Suggested action: Seal cracks and repaint on a 5 to 10 year cycle.
- Who: Painter
- Cost range: $4,000 to $8,000 (cost entry `xpaint`, source: rough)
- Insurance item: no

## F15. Property tax will reset after the sale

- Severity: Keep an eye on it
- System: Site
- Components: none
- Why it matters: The 2026 bill is $8,757 on a $504,220 assessment with no homestead exemption. Your assessment resets to market value the year after you buy; filing for homestead then caps future increases.
- Evidence: Verified: Orange County tax bill.
- Suggested action: File for homestead exemption by March 1 after closing.
- Who: Property appraiser
- Cost range: none given
- Insurance item: no

