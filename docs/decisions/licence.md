# Licence for the public repo

Context (2026-12-06): go-public milestone (`docs/strategy.md`). The repo holds code, docs and a synthetic sample export (`sample-data/`, invented tracks and plays); no real data and no results (`outputs-location.md`), so the licence covers only what is here. The sibling repo `bz-quaderno-statistica` uses MIT for its code.

## Options

### i. MIT for everything in the repo

- Pros: the shortest and best-known permissive licence; anyone can reuse the loader or the statistics on their own export. Same as `bz-quaderno-statistica`. Docs and the synthetic sample are small and have nothing worth protecting separately.
- Cons: no patent grant (irrelevant for analysis scripts); docs reusable without the attribution a content licence would ask for (MIT still asks to keep the notice).

### ii. Apache-2.0

- Pros: permissive, with an explicit patent grant and a NOTICE mechanism.
- Cons: longer and heavier than this project needs; nothing here is patent-relevant.

### iii. MIT for the code, CC BY 4.0 for the docs (`docs/`)

- Pros: the usual split for prose; attribution required for reused texts.
- Cons: two licences to explain for a small repo; the docs are mostly method notes tied to the code.

### iv. GPL-3.0

- Pros: derived tools stay open.
- Cons: deters reuse of small helpers; nothing here needs copyleft protection.
