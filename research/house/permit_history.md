# Permit and code history: 514 Key Ct, Orlando, FL 32828 (parcel 26-22-31-9050-00-070)

RESEARCH STATUS (read first): NO PERMIT RECORDS WERE RETRIEVED. The county permit system (Orange County Fast Track) is the only authoritative source and its search pages are behind a CAPTCHA, which I did not solve. No third-party aggregator returned a permit record for this address. Nothing below assigns an install date to any component from a permit. Every permit number, date, contractor and valuation remains unknown. Do not fill these in by estimate.

What was tried (exact log):
- `curl` to fasttrack.ocfl.net and maps.ocpafl.org: blocked by this session's network allowlist (proxy 403).
- Cloud browser to https://fasttrack.ocfl.net/OnlineServices/ : home page loads. https://fasttrack.ocfl.net/OnlineServices/Properties.aspx (address/parcel search): immediately shows a modal "Are you a HUMAN?" text CAPTCHA before any search can be run. Not solved; search not run.
- WebFetch of https://fasttrack.ocfl.net/OnlineServices/permit-history.aspx : returned only the page description (stored copy), no query possible.
- BuildZoom https://www.buildzoom.com/property/fl/orlando/514-key-ct : HTTP 404 in browser, client error in WebFetch (guessed URL pattern; BuildZoom may have a page under another slug).
- openpermitdata.com/orlando/address/514-key-ct : not fetchable (robots unreachable). That site appears to cover City of Orlando data anyway, which is the wrong jurisdiction.
- Orange County Property Appraiser parcel page https://ocpaweb.ocpafl.org/parcelsearch/Parcel%20ID/312226905000070 : site loaded but returned "Error getting property records" with a notice that its anti-bot firewall may be blocking the client.
- Orange County GIS REST directory https://ocgis4.ocfl.net/arcgis/rest/services : "administrator has disabled the Services Directory" (403).
- Web searches (4 variants) for "514 Key Ct" + permit/reroof/mechanical/polybutylene: zero permit hits; only listing pages for 514 and neighbours 508/515 Key Ct.
- Listing pages read: themillerrealtygroup.realgeeks.com/property/O6436947/ and neighborhoods.com. mybrokerone.com listing page failed to fetch.
- NOT tried: Orange County Comptroller official records (Notices of Commencement, liens), Orange County Code Enforcement case search, Shovels, PropertyShark, Homes.com/Redfin/Realtor.com property pages for 514 (search engines returned no URL for them), Waterford Lakes association documents. Tool budget ran out.

## Jurisdiction: which permit system applies

### Takeaway
The address is treated here as unincorporated Orange County, so the permit system of record is Orange County Fast Track, not the City of Orlando portal. I could not confirm this from a parcel record (OCPA blocked); it rests on the task brief plus the general rule below.

### Cited Findings
- Listing data: parcel ID 26-22-31-9050-00-070, legal description "Waterford Lakes Tract N-24 30/89 Lot 7", subdivision "Waterford Lakes Tr N24", year built 1995 — [Miller Realty Group listing O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- Addresses inside City of Orlando limits are permitted by the City; unincorporated Orange County addresses are permitted by the county through Fast Track — [Assure-U roof permit guide](https://www.assure-u.net/guides/roof-permits-orlando-orange-county) (secondary, contractor-marketing source)
- Fast Track offers public search tools with no account needed: Permit Search (all types), Properties (Address or Parcel), Inspections, Field Investigative Reports — [Fast Track home](https://fasttrack.ocfl.net/OnlineServices/)
- Fast Track keeps permits issued BEFORE June 4, 2012 in a separate "Historical Permits" search (by full address, partial street number, partial street name, or parcel ID; capped at 1,000 results) — [Fast Track Historical Permits](https://fasttrack.ocfl.net/OnlineServices/permit-history.aspx)
- Fast Track parcel search form takes Section / Township / Range / Sub / Block / Lot as separate fields; Township options run 20-24 and Range 27-34 — [Fast Track Properties search](https://fasttrack.ocfl.net/OnlineServices/Properties.aspx)

### Inferences
- A complete history needs TWO Fast Track searches: the current system (June 4, 2012 onward: would hold the claimed ~8-year-old roof and ~2-year-old A/C) and the Historical Permits search (1994-2012: original construction, pool, any early re-pipe).
- Parcel entry for the form: Section 26, Township 22, Range 31, Sub 9050, Block 00, Lot 070. (Listing format is Sec-Twp-Rge; the OCPA URL format reorders to Rge-Twp-Sec = 312226905000070.)
- A human can do this in a few minutes: open Properties.aspx, pass the CAPTCHA, enter Street Number 514, Street Name Key, Type Court, Zip 32828; then repeat on permit-history.aspx.

### Gaps
- Jurisdiction not verified against the OCPA parcel record or a municipal boundary map (OCPA blocked by firewall).

## Original construction permits (new residence, CO, sub-permits)

### Takeaway
Not found. The only sourced fact is year built 1995.

### Cited Findings
- Year built 1995; shingle roof; wood-burning fireplace; 2-car garage; public water and sewer; private pool — [neighborhoods.com listing](https://www.neighborhoods.com/fl/orlando/514-key-ct/property/41199592)
- Plat reference in the legal description is Plat Book 30, Page 89 (Waterford Lakes Tract N-24) — [Miller Realty Group listing](https://themillerrealtygroup.realgeeks.com/property/O6436947/)

### Inferences
- The new-residence permit would have been applied for in 1994 or 1995 and will sit in the Fast Track Historical Permits database, if the county digitized it. Fast Track itself warns that entry of historical development records is ongoing and some may be absent.

### Gaps
- Building permit number, builder/contractor, application/issue dates, certificate of occupancy date: unknown.
- Electrical, plumbing, mechanical, roofing, fireplace sub-permits: unknown.
- Whether the pool/spa was built with the house or later under a separate pool permit: unknown.

## Later permits (re-roof, HVAC, water heater, re-pipe, electrical, windows, pool, enclosure, fence, solar, gas, alterations)

### Takeaway
Not found. Zero later permits were retrieved from any source.

### Cited Findings
- None. No source returned a permit record for this address.
- Context only: in unincorporated Orange County a re-roof needs an in-progress and a final inspection, and a recorded Notice of Commencement is required for jobs over $5,000 — [Assure-U roof permit guide](https://www.assure-u.net/guides/roof-permits-orlando-orange-county) (secondary source; verify against county)

### Inferences
- If the roof really is ~8 years old (about 2018), a re-roof permit and a Notice of Commencement should both exist; the NOC would be in Orange County Comptroller official records. Same logic for an A/C changeout about 2024 (mechanical permit).
- The listing says kitchen and all bathrooms were "recently updated". Whether permits were pulled for that work (plumbing/electrical) is worth checking.

### Gaps
- All permit numbers, types, descriptions, contractors, valuations, dates, statuses.
- HVAC tonnage/SEER/brand.

## Open/expired permits, failed inspections, code enforcement, liens, Notices of Commencement

### Takeaway
Not researched to a result. No source was reached.

### Cited Findings
- None.

### Gaps
- Open or expired permits, failed inspections: need Fast Track.
- Code enforcement cases and liens: Orange County Code Enforcement search and Comptroller official records not queried.
- Notices of Commencement: Comptroller official records not queried.

## Listing claims vs permits (roof ~8 yr, A/C ~2 yr, polybutylene re-pipe, hurricane roof leak)

### Takeaway
None of the four claims is supported by a permit I could see, and none is contradicted either: status is UNVERIFIED for all four. Separately, the two public listing pages I could read do not contain these claims at all.

### Cited Findings
- Miller Realty Group's page for MLS O6436947 states roof "Shingle" and "Central Air" with no ages, and has no mention of re-pipe, polybutylene, or a hurricane leak — [Miller Realty Group listing](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- neighborhoods.com likewise has no roof age, A/C age, re-pipe or leak statement; its description text is truncated — [neighborhoods.com listing](https://www.neighborhoods.com/fl/orlando/514-key-ct/property/41199592)
- Both pages list the pool as "Indoor", which conflicts with the remarks describing a pool and spa off the family room sliders; treat that field as a data-entry error to verify — [Miller Realty Group listing](https://themillerrealtygroup.realgeeks.com/property/O6436947/)

### Inferences
- The four claims given in the brief likely come from a source I did not see (agent remarks, seller disclosure, Zillow/Redfin text, or video). The report writer should cite wherever they were actually found, not these notes.
- Claim-by-claim: roof ~8 yr = UNVERIFIED (expect a ~2018 roofing permit if true). A/C ~2 yr = UNVERIFIED (expect a ~2024 mechanical permit). Re-pipe = UNVERIFIED (expect a plumbing permit; date unknown). Hurricane roof leak = not a permit matter unless a repair permit was pulled; UNVERIFIED.

### Gaps
- Original wording and source of each claim.

## Building code edition at original construction and at later permits

### Takeaway
The house predates the statewide Florida Building Code, which first took effect March 1, 2002. Later work is governed by whichever FBC edition was in force on the permit application date (table below). The specific pre-2002 code Orange County enforced in 1994-1995 was not sourced.

### Cited Findings
- 2001 FBC effective March 1, 2002; 2004 FBC effective October 1, 2005; 2007 FBC effective March 1, 2009; 2010 FBC effective March 15, 2012; 5th Edition (2014) effective June 30, 2015; 6th Edition (2017) effective December 31, 2017 — [Broward County FBC implementation dates](https://www.broward.org/CodeAppeals/Documents/FBC%20ImplementationDates%20(09-18-2018).pdf)
- 7th Edition (2020) effective December 31, 2020; 8th Edition (2023) effective December 31, 2023, marked current — [Florida Building Commission effective dates](https://www.floridabuilding.org/fbc/Publications/2023_Effective_Dates.pdf)
- Before the statewide code, Florida's 67 counties and 400+ municipalities each ran their own codes with no overarching code; the first FBC was adopted in 2001 and took effect March 1, 2002 — [ICC Florida Building Code Story](https://www.iccsafe.org/content/florida-case-study/)

### Inferences
- Mapping to the listing claims IF the claimed ages are right (not verified): a roof permitted in 2018 would fall under FBC 6th Edition (2017); an A/C changeout permitted in 2024 would fall under FBC 8th Edition (2023). Use the actual permit application date once known; near an edition boundary the answer can flip.
- A re-pipe or pool permit between 2002 and 2017 would fall under the 2001, 2004, 2007, 2010 or 5th Edition per the dates above.
- UNSOURCED background (researcher's general knowledge, not verified this session): Central Florida counties outside Miami-Dade/Broward generally enforced the SBCCI Standard Building Code with the CABO One and Two Family Dwelling Code and National Electrical Code in the mid-1990s. Which edition year Orange County had adopted in 1994-1995 needs a county ordinance or the permit card to confirm.

### Gaps
- Orange County's adopted code edition and local amendments for 1994-1995.
- Whether a 9th Edition (2026) FBC is in effect as of December 2026: not checked.

## Waterford Lakes Community Association architectural rules

### Takeaway
Not found. One search returned only unrelated communities' ARC manuals.

### Cited Findings
- Listing shows an HOA fee of $250 quarterly plus a second $350 fee, managed through FirstService Residential — [neighborhoods.com listing](https://www.neighborhoods.com/fl/orlando/514-key-ct/property/41199592)

### Gaps
- Waterford Lakes ARB guidelines (roof colour/material, fences, exterior paint, enclosures, solar): not located.

## UPDATE 2026-12-18: retrieved via the buyer's own browser (buyer passed the human check)
Orange County Fast Track, address search 514 Key: 15 records.
| Permit | Applied | Type | Status | Detail |
|---|---|---|---|---|
| P19013868 | 12/16/19 | Plumbing, residential repair | Complete | "Re-Pipe". Final passed 12/17/19. |
| T18022791 | 09/10/18 | Roof, re-roof | Complete | 46 squares GAF, synthetic felt, pitch 3/12, 4,500 sq ft, $16,380. Roof final passed 10/06/18. |
| F18011786 | 06/06/18 | Fence-wall | Complete | details not opened |
| H09003425 | 09/24/09 | Mechanical | EXPIRED 10/02/10 | A/C change-out, split system, 5 ton, 15 SEER, 5 kW heat, no ductwork. No inspections. |
| E96003901 | 03/21/96 | Electrical (pool sub-permit) | EXPIRED | |
| B96003833 | 03/21/96 | Residential, outdoor pool | Complete | 250 sq ft pool. Steel 4/1/96, slab 4/12/96, final 5/31/96. |
| P96002309 | 03/21/96 | Plumbing (pool) | Complete | |
| B95000476 | 01/13/95 | Residential, non-census | Complete in list; detail shows expired intake, no inspections | 46 ft x 6 ft wood fence at side |
| E94017329 | 12/06/94 | Electrical | Complete | |
| T94005842 | 11/22/94 | Roof (original) | Complete | |
| H94007217 | 11/10/94 | Mechanical (original) | Complete | |
| E94917882 | 10/28/94 | Electrical | Complete | |
| P94009145 | 09/22/94 | Plumbing (original) | Complete | |
| E94013662 | 09/16/94 | Electrical | Complete | |
| B94014479 | 08/29/94 | Residential (new house) | Complete | |
No permit found for: any A/C work after 2009, water heater, gas pool heater / propane, screen enclosure, windows, panel.

OCPA property card (official): built 1995; 4/4; 1 floor; gross 3,250; living 2,455; CB stucco; subareas BAS 2455, FOP 315 (lanai), FGR 420 (21x20), FOP 60 (entry). Extra features: fireplace 1995; pool, spa, screen enclosure 1996. Land 8,693 sq ft.
Sketch (front at bottom, garage at left/south): garage 21 wide x 20 deep, 2 ft forward of house front; house front line 36 ft more to 57 wide with a 6x5 entry recess 12 ft north of the garage; north wall steps out 3 ft at 24 ft back; main rear wall 47 ft behind the house front, the north 23 ft of the rear is 5 ft deeper; lanai 23x10 plus 17x5.
Deed chain: 12/17/1993 Waterford Property Holdings Inc -> Centex Real Estate Corp $21,600 (vacant, multi-parcel); 01/13/1995 Centex -> Darryl L Colwell $134,000; 03/30/1999 Colwell -> Centex Homes $190,000; 06/17/1999 Centex Homes -> Matthew E Kinney & Alison Brady Kinney $175,000; 07/17/2000 Kinney -> Louis W Cortes & Sonia E Cortes $189,000; 02/13/2014 -> Cortes Family Revocable Living Trust $100; 07/20/2016 -> 514 Key Ct LLC $100 (trustee's deed).
