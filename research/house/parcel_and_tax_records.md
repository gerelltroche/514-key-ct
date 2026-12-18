# Parcel and Tax Records: 514 Key Ct, Orlando, FL 32828

Research date: 2026-12-18 (UTC). Access summary:
- Orange County Tax Collector (county-taxes.net, official): READ IN FULL for bill years 2017-2026.
- Orange County Property Appraiser (ocpaweb.ocpafl.org, official): BLOCKED. The page shell loads but OCPA's data API (ocpa-mainsite-afd-standard.azurefd.net) is behind a bot firewall and returned "Error getting property records" for every query. Only the parcel ID header and a front photo thumbnail rendered. No building sub-areas, sketch, extra features, land lines, or OCPA value history were obtained.
- Third-party mirrors used and labelled as such: Homes.com, realgeeks MLS mirror, neighborhoods.com.
- Not readable: Redfin, mybrokerone.com, Orange County ArcGIS parcel service (token required), Florida statewide cadastral service (empty result / timeout), FEMA NFHL query (URL too long for the fetch tool).

## 1. Parcel identity, legal description, zoning, land use, flood zone, jurisdiction

### Takeaway
The parcel is 26-22-31-9050-00-070, legal "WATERFORD LAKES TRACT N-24 30/89 LOT 7" (Plat Book 30, Page 89, Lot 7), in unincorporated Orange County. Confidence that this is the right parcel is very high: the official tax collector record ties this account number to situs "514 KEY CT, Orlando 32828", and it links to the OCPA card for the same parcel.

### Cited Findings
- Official tax account number: 26-22-31-9050-00070; situs 514 KEY CT, Orlando 32828; owner of record 514 KEY CT LLC; owner mailing address 639 SPRING ISLAND WAY, ORLANDO, FL 32828-8436 — [Orange County Tax Collector, 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- Legal description (verbatim): "WATERFORD LAKES TRACT N-24 30/89 LOT 7" — [Tax Collector 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- Alternate Key: 384141. Millage code: "11 ORG - 11 ORG-FIRE SJWM". Use code: 103. "Location" fields on the bill: Block 90, Lot 5000 (these look like fragments of the parcel number, not the plat block/lot) — [Tax Collector 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- OCPA property card URL for this parcel (OCPA's internal parcel number 312226905000070); the page header shows "Property Record Card: 26-22-31-9050-00-070" — [OCPA property card](https://ocpaweb.ocpafl.org/propertycard/312226905000070)
- Taxing authorities on the bill include COUNTY FIRE, UNINCORPORATED TAXING DIST, LIBRARY, ST JOHNS RIVER WTR MGMT DIST, and no city line — [Tax Collector 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- THIRD-PARTY (MLS mirror): Parcel ID 26-22-31-9050-00-070; Legal Subdivision Name "Waterford Lakes Tr N24"; zoning P-D; flood zone X; lot size 8,694 sq ft; 0.20 acres; HOA $250 — [realgeeks mirror of MLS O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- THIRD-PARTY: Tax lot 7; tax book number 30-89; tax block 0; zoning P-D; flood zone X, FEMA panel 12095C0290F; lot 8,694 sq ft / 0.2 acres — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/)
- THIRD-PARTY: neighbor 515 Key Ct is parcel 26-22-31-9050-00-020, Tax Lot 2, same plat 30-89, lot 7,697 sq ft, built 1994, 2,721 sq ft, two stories — [Homes.com 515 Key Ct](https://www.homes.com/property/515-key-ct-orlando-fl/synkhg5n3685n)

### Inferences
- Parcel number decodes as Section 26, Township 22 South, Range 31 East, subdivision code 9050, block 00, lot 070 (= Lot 7). Tract N-24 has no blocks.
- Jurisdiction is unincorporated Orange County (no municipal millage; "UNINCORPORATED TAXING DIST" line). "Orlando" is the postal city only.
- Use code 103 is consistent with a single-family residential class; the exact OCPA label was not readable.
- Lot numbers 2 (515) and 7 (514) on a short cul-de-sac suggest roughly 8 to 12 lots on Key Ct; odd/even house numbers imply 515 is on the opposite side of the street from 514.

### Gaps
- Lot dimensions (frontage, depth, side lines, curve data) were NOT found. They are on the plat (PB 30, PG 89), which was not retrieved.
- OCPA land line (land use code/description, land units, zoning as shown by OCPA) not readable because OCPA blocked.
- Official FEMA zone not verified directly; zone X and panel 12095C0290F are third-party only.

## 2. Building details (year built, areas, construction)

### Takeaway
No official OCPA building record could be read. Third-party data says built 1995, 2,455 sq ft living, 3,250 sq ft total building area, concrete block with stucco, slab, shingle roof, 4 bed / 4 full bath, 2-car attached garage.

### Cited Findings
- THIRD-PARTY: Year built 1995; living area 2,455 sq ft (228.08 m2); "Building Area Total" 3,250; stories/levels 1; 4 bedrooms; 4 full baths; construction block, stucco; slab foundation; shingle roof; 2-car attached garage; pool private (labelled "indoor"); heated spa; wood-burning fireplace — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/)
- THIRD-PARTY (MLS mirror): Exterior construction Block, Stucco; foundation Slab; roof Shingle; heating Central; cooling Central Air; flooring Carpet, Ceramic Tile; fireplace Wood Burning; garage 2 spaces plus "carport"; cathedral, high and tray ceilings; utilities public — [realgeeks mirror of MLS O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- THIRD-PARTY: 10 rooms total, 0 half baths, public sewer and water, laundry room — [neighborhoods.com](https://www.neighborhoods.com/fl/orlando/514-key-ct/property/41199592)

### Inferences
- 3,250 total minus 2,455 living leaves about 795 sq ft of non-living area under roof (garage plus covered porches/lanai). A 2-car garage is typically 400 to 480 sq ft, leaving roughly 300 to 400 sq ft of porch/lanai. This split is an estimate, not a record.
- CONFLICT: Homes.com says 1 story; the listing calls it a "tri-split" plan. In Florida MLS usage "split plan" normally describes bedroom placement on one floor, so a single-story house is plausible, but this must be confirmed from photos/video.
- The "indoor" pool label most likely means a screen-enclosed pool; not confirmed by records.

### Gaps
- NOT obtained from OCPA: actual vs effective year built, gross area, sub-area codes and square footages (BAS, FGR, FOP, FSP, etc.), exterior wall code, interior wall, roof structure, floor codes, HVAC code, building quality/class, fixture counts.
- Whether "carport" in the MLS is real or a data-entry artifact.

## 3. Building sketch

### Takeaway
The OCPA sketch was not retrievable. No segment labels or dimensions are available from any source reached.

### Cited Findings
- OCPA card page loads only a shell with null fields; the features tab had no data in this session — [OCPA property card](https://ocpaweb.ocpafl.org/propertycard/312226905000070)

### Inferences
- The footprint must be reconstructed from aerials, listing photos, floor plan and video until someone opens the OCPA card from an ordinary home browser (Property Features tab, building sketch) and copies the dimensions.

### Gaps
- Every sketch segment and dimension. Fastest fix: the user opens the OCPA link above on their own network and saves the sketch image and sub-area table.

## 4. Extra features (pool, spa, enclosure, etc.)

### Takeaway
No official extra-features list (with years and sizes) was obtained. Listings confirm a private pool, heated spa and wood-burning fireplace only.

### Cited Findings
- THIRD-PARTY: private pool, heated spa, wood-burning fireplace — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/)
- THIRD-PARTY: rain gutters, sidewalk listed as exterior features — [realgeeks mirror of MLS O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)

### Inferences
- THIRD-PARTY improvement value rose from $170,702 (2014) to $220,340 (2015) per Homes.com, a 29% one-year jump that could reflect an added feature or simply a market revaluation; it is not evidence of construction by itself.

### Gaps
- Pool year built, pool size, screen enclosure area and year, spa year, patio/deck area, fence, shed: all unknown. These live in OCPA "Extra Features" and in county building permits.

## 5. Value, tax, exemption and non-ad valorem history

### Takeaway
Official bills for 2017-2026 show zero exemptions every year, so the house has not been homesteaded in that decade; it has been held by an LLC and taxed as non-homestead. Total tax rose from $5,082.36 (2017) to $8,757.16 (2026).

### Cited Findings
Official Orange County Tax Collector figures. Owner on every bill 2017-2026: 514 KEY CT LLC. Exemption $0.00 on every line every year. "Assessed" is the county (capped) value; "School" is the school assessed value.

| Year | Assessed (county) | School assessed | Millage | Ad valorem | Street lights | Garbage | Total tax | Paid (amount, date) |
|---|---|---|---|---|---|---|---|---|
| 2026 | $504,220 | $504,220 | 15.9798 | $8,057.33 | $269.83 (STREET LIGHTS-3135) | $430.00 (GARBAGE - FCC-335) | $8,757.16 | Unpaid; $8,494.45 due if paid by Dec 31, 2026 |
| 2025 | $476,416 | $512,470 | 16.0858 | $7,896.04 | $269.83 | $400.00 (FCC-335) | $8,565.87 | $8,308.89 on 12/02/2025 |
| 2024 | $433,105 | $492,732 | 16.1008 | $7,358.77 | $227.26 | $300.00 (FCC-336) | $7,886.03 | $7,649.45 on 12/26/2024 |
| 2023 | $393,732 | $463,682 | 15.4578 | $6,535.38 | $213.62 | $290.00 | $7,039.00 | $6,757.44 on 11/07/2023 |
| 2022 | $357,938 | $405,604 | 15.5169 | $5,862.12 | $178.02 | $260.00 | $6,300.14 | $6,048.13 on 11/23/2022 |
| 2021 | $325,398 | $325,398 | 15.8134 | $5,145.65 | $178.02 | $250.00 | $5,573.67 | $5,350.72 on 11/01/2021 |
| 2020 | $327,997 | $327,997 | 15.9432 | $5,229.31 | $178.02 | $245.00 | $5,652.33 | $5,426.24 on 11/06/2020 |
| 2019 | $306,939 | $306,939 | 16.2079 | $4,974.84 | $178.02 | $230.00 | $5,382.86 | $5,275.20 on 01/07/2020 |
| 2018 | $288,429 | $288,429 | 16.4127 | $4,733.91 | $178.02 | $230.00 | $5,141.93 | $4,936.25 on 11/26/2018 |
| 2017 | $283,102 | $283,102 | 16.5999 | $4,699.48 | $162.88 | $220.00 | $5,082.36 | $4,879.07 on 11/28/2017 |

Sources, one per year:
- Payment amounts, dates and receipt numbers for all years — [Tax Collector account summary](https://county-taxes.net/fl-orange/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi)
- 2026 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- 2025 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/ca0334bb-aad7-11f0-bb75-005056815849)
- 2024 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/54492d14-d864-11ef-857b-c84bd6950ade)
- 2023 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/54474536-d864-11ef-857b-c84bd6950ade)
- 2022 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/5444ffbb-d864-11ef-857b-c84bd6950ade)
- 2021 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/54432f1b-d864-11ef-857b-c84bd6950ade)
- 2020 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/54407640-d864-11ef-857b-c84bd6950ade)
- 2019 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/543df097-d864-11ef-857b-c84bd6950ade)
- 2018 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/543afdeb-d864-11ef-857b-c84bd6950ade)
- 2017 — [bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/543903c3-d864-11ef-857b-c84bd6950ade)

2026 bill detail (official), all lines assessed $504,220, exemption $0, taxable $504,220: BY STATE LAW (RLE) 3.0950 = $1,560.56; CAPITAL OUTLAY 1.5000 = $756.33; CRITICAL OPERATING 1.0000 = $504.22; DISCRETIONARY OPERATING 0.7480 = $377.16; CNTY-CAPITAL PROJECT 0.2250 = $113.45; CNTY-GENERAL REVENUE 4.0441 = $2,039.11; CNTY-PARKS & RECREAT 0.1656 = $83.50; COUNTY FIRE 2.8437 = $1,433.85; UNINCORPORATED TAXING DIST 1.8043 = $909.76; LIBRARY 0.3748 = $188.98; ST JOHNS RIVER WTR MGMT DIST 0.1793 = $90.41. Early-payment schedule: Nov 30 2026 $8,406.87; Dec 31 2026 $8,494.45; Jan 31 2027 $8,582.02; Feb 28 2027 $8,669.59; Mar 31 2027 $8,757.16 — [Tax Collector 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)

THIRD-PARTY land / improvement split and pre-2017 years (assessed total, land, improvement) — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/):
- 2026: $500,090 / $65,000 / $435,090 (CONFLICT: official 2026 bill says $504,220)
- 2025: $512,470 / $65,000 / $447,470 (matches official school assessed value)
- 2024: $476,416 / not shown (CONFLICT: official 2024 values are $433,105 county and $492,732 school; $476,416 is the official 2025 county value, so Homes.com appears shifted by a year here)
- 2023: $463,682 / $65,000 / $398,682
- 2022: $405,604 / $65,000 / $340,604
- 2021: $325,398 / $55,000 / $270,398
- 2020: $327,997 / $55,000 / $272,997
- 2019: $306,939 / $55,000 / $251,939
- 2018: $288,429 / $39,000 / $249,429
- 2017: $283,102 / $39,000 / $244,102
- 2016: $272,601 / $38,000 / $234,601; tax $4,982
- 2015: $258,340 / $38,000 / $220,340; tax $4,845
- 2014: $220,702 / $50,000 / $170,702; tax $4,276

THIRD-PARTY deed history (property data only) — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/): 01/13/95 Deed $134,000; 04/06/99 Warranty Deed $190,000; 06/22/99 Warranty Deed $175,000; 07/21/00 Warranty Deed $189,000; 02/13/14 Interfamily Deed Transfer (no price); 02/13/16 Deed (no price); 07/01/16 Deed $100. Mortgages: 12/18/02 $161,000; 03/17/06 $100,000 revolving credit line.

### Inferences
- School assessed value equals market (just) value for a non-homestead parcel, so approximate just values are: 2022 $405,604; 2023 $463,682; 2024 $492,732; 2025 $512,470; 2026 $504,220. The lower county figure in 2022-2025 is the 10% non-homestead cap (each year is about 1.10 times the prior year: 325,398 to 357,938 to 393,732 to 433,105 to 476,416).
- No homestead exemption 2017-2026, combined with LLC ownership and a 7-month minimum lease note in the MLS, points to a rental/investment property for at least the last decade.
- The first deed at $134,000 in January 1995 fits a builder-to-first-buyer sale of a house completed around the turn of 1994/1995.
- The buyer will lose the capped history: after a sale the assessed value resets to market the following January 1, so taxes will be computed on roughly the purchase-price-level just value (less homestead if they claim it).
- The only non-ad valorem charges are county street lighting and garbage. There is no CDD assessment on the tax bill.

### Gaps
- Official just/land/building/feature split by year (OCPA table) not readable.
- Exemption status before 2017 unknown; the tax collector site only lists bills back to 2017.
- Deed parties, book/page and instrument numbers were not pulled (and are another researcher's scope).

## 6. Plat, lot geometry, easements, setbacks, orientation, neighbors

### Takeaway
The plat reference is confirmed (Waterford Lakes Tract N-24, Plat Book 30, Page 89, Lot 7) but the plat image itself was not retrieved, so lot line bearings/distances, easements and setbacks remain unknown.

### Cited Findings
- Plat reference "30/89 LOT 7" — [Tax Collector 2026 bill](https://county-taxes.net/iframe-taxsys/orange.county-taxes.com/govhub/property-tax/b3JhbmdlOnJlYWxfZXN0YXRlOnBhcmVudHM6NzJkNmUyOGUtZDg1My0xMWVmLWFlYzItY2Y2ZTU3ZjIyODNi/bills/47e63a75-cba5-11f1-982a-005056819bd5)
- THIRD-PARTY: home is on a cul-de-sac; zoning P-D — [realgeeks mirror of MLS O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- THIRD-PARTY: subdivision homes built 1994-1995 (median 1994) — [movewithmomentum subdivision page](https://movewithmomentum.com/home-value/waterford-lakes-tr-n24-orlando)
- THIRD-PARTY: other Key Ct addresses seen in search results are 503, 508 and 515 Key Ct — [Homes.com 515 Key Ct](https://www.homes.com/property/515-key-ct-orlando-fl/synkhg5n3685n)

### Inferences
- P-D (Planned Development) zoning means setbacks come from the Waterford Lakes PD land use plan / development plan and the plat notes, not from a standard county zoning table.
- An 8,694 sq ft lot on a cul-de-sac is probably pie-shaped or irregular (narrow frontage on the bulb, wider rear), which matters for placing the house and pool in the model.

### Gaps
- Plat image: obtain from Orange County Comptroller official records (plat search, Book 30 Page 89) or OCPA's plat link. Not fetched.
- Lot dimensions, utility/drainage easements, building setback lines, front-facing compass direction, which lots adjoin Lot 7 (likely Lots 6 and 8 plus whatever is behind): all unknown.

## 7. Coordinates, GIS, elevation, flood

### Takeaway
Approximate coordinates are 28.544407, -81.193299 (third-party listing metadata), ground elevation about 76 ft by USGS, flood zone X per third-party data.

### Cited Findings
- THIRD-PARTY: latitude 28.544407, longitude -81.193299 from listing page metadata — [realgeeks mirror of MLS O6436947](https://themillerrealtygroup.realgeeks.com/property/O6436947/)
- USGS Elevation Point Query Service at that point returned 76.08331337954785 (query requested feet; the response does not label units) — [USGS EPQS](https://epqs.nationalmap.gov/v1/json?x=-81.193299&y=28.544407&units=Feet&wkid=4326)
- THIRD-PARTY: flood zone X; FEMA panel 12095C0290F — [Homes.com 514 Key Ct](https://www.homes.com/property/514-key-ct-orlando-fl/t5b29c7ybr0mb/)
- An OCPA street-front photo of the house exists on the property card (thumbnail rendered; appears to be a one-story stucco house with a front-facing garage and a hip/gable shingle roof) — [OCPA property card](https://ocpaweb.ocpafl.org/propertycard/312226905000070)

### Inferences
- About 76 ft elevation in flood zone X is consistent with no mandatory flood insurance; the elevation is a DEM value at a geocoded point, not a surveyed finished-floor elevation.
- The listing coordinates are a geocode and may sit at the street or parcel centroid rather than on the building.

### Gaps
- Parcel polygon vertices (county GIS requires a token; statewide cadastral query returned nothing).
- Official FEMA NFHL lookup and Orange County InfoMap layers (future land use, commission district, utilities service area) not retrieved.
- Front-facing compass direction not determined.
