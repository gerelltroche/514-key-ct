# Working in this repo

Read this before changing anything.

## Layout

- `house/` is the ledger: the text source of truth about the house. `house/README.md` indexes it and explains the provenance tags (Record, Seen, Guess). `house/data/house.json` is the same data in machine-readable form.
- `app/` is the 3D viewer, a static site with no build step. `app/index.html` forwards to `app/v2/`, the live version. Read `tools/v2/OWNER.md` before changing it, and run `python3 tools/v2/offline.py` last, before every push that touches `app/`.
  - The files below, with `app/classic.html`, are the first version. `data.js`, `data2.js` and `photos/` are used by both.
  - `app/scene.js`: geometry, materials, lighting, camera (three.js r128 from cdnjs).
  - `app/data.js`: the house itself: rooms, components, events, owners.
  - `app/data2.js`: findings, costs, upkeep, emergency cards.
  - `app/ui.js` and `app/classic.html`: panels, modes, navigation, styling.
  - `app/photos/`: frames from the walkthrough videos.
- `research/` holds background research.

## Lanes

Three agents work in parallel. Each owns files and stays out of the others'.

| Lane | Branch | Owns |
|---|---|---|
| Visuals | `visuals` | `app/scene.js` |
| Facts | `facts` | `house/**`, `app/data.js`, `app/data2.js`, `app/photos/**` |
| Product | `product` | `app/ui.js`, `app/classic.html`, `app/index.html` |

If your change needs a file you do not own, say so to the user and let that lane make it.

## Workflow

1. Work on your lane's branch, never directly on `main`.
2. Start each session with `git fetch origin && git merge origin/main`.
3. Commit small and push. Every push that touches `app/` deploys a preview in about a minute:
   `https://gerelltroche.github.io/514-key-ct/preview/<branch>/`
4. End every turn by giving the user that preview link and a short list of what to check.
5. When the user approves, merge your branch into `main` (fast-forward or a merge commit, no force pushes). `main` deploys to `https://gerelltroche.github.io/514-key-ct/`.
6. `version.json` beside each deployed `index.html` shows the branch, commit and build time, so you can confirm your push is live before sending the link.

## Rules for facts

- Every fact carries where it came from: Record, Seen or Guess. Never upgrade a Guess without a source.
- When a fact changes, update `house/` and the matching entry in `app/data.js` or `app/data2.js` in the same commit.
- This repo is public. Keep out purchase terms (offer price, financing, closing date), the buyers' names and contact details, and anything about the people involved beyond the public ownership record.
