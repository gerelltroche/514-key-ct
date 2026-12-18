# House ledger: 514 Key Ct, Orlando, FL 32828

What this folder is: the text record of everything known about the house, written so that a person or an AI agent with no prior context can learn its facts, history, permits, systems, weak spots and upkeep without opening the 3D app. The app in `app/` draws from the same data; this folder is the readable ledger.

Last updated 2026-12-18.

## Where each topic lives

| File | What it holds |
|---|---|
| property.md | Address, parcel, legal description, areas, construction type, county footprint sketch, tax history, room list |
| ownership.md | Chain of title, recorded transfers, rental and listing history |
| permits.md | All 15 county permits, expired permits, work with no permit found |
| systems.md | All 55 components by system: material, brand, install year, expected life, provenance |
| findings.md | The 15 numbered findings with severity, cost range, suggested action |
| maintenance.md | 16 upkeep tasks, replacement cost table, 8 emergency cards with shutoff locations |
| timeline.md | Dated events, oldest first |
| open-questions.md | What is unverified and what would settle it |
| sources.md | Where each kind of fact came from |
| data/house.json | Machine-readable copy of the non-geometry model data |

Product and UX research for the app is in `../research/product-ux.md`.

## How provenance works

Every fact carries one of three levels. Keep the level attached whenever a fact is copied or updated.

| Level | Meaning | Tags used in the data |
|---|---|---|
| Record | A public record: county property card, tax bill, deed, permit, state corporation filing | `record`, `official`, `stated` (also used for listing statements), "Verified" |
| Seen | Visible in the walkthrough videos or listing photos | `seen`, "Observed" |
| Guess | An estimate: typical for the era, inferred from appearance, or a trade rule of thumb | `guess`, `est`, `estimate`, "Estimated" |

Two further labels appear:

- Reported: something the buyer was told, either in the seller-side report or in the buyer's own account. It is not verified.
- Listing / aggregator: from the for-sale listing or a third-party site. Not a public record.

Rules for anyone updating this ledger:

- Write only what a source states. Leave a gap as a gap and list it in open-questions.md.
- When a Guess is settled (a data plate is read, an inspector reports), change the fact, change its level, and record the date and source.
- When sources disagree, keep both and say which is the authority.
- The buyer's purchase terms and personal details are kept out of this folder on purpose.

## Regenerating

property.md, ownership.md, permits.md, systems.md, findings.md, maintenance.md, timeline.md and data/house.json were produced from `app/data.js` and `app/data2.js` on 2026-12-18. If the app data changes, these files need to be updated to match.
