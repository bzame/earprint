# Where code and data live

Context (2026-11-20): the code should be public, the listening data must stay private (it includes timestamps, devices and IP addresses for every play).

## Options

### i. One public repo, data gitignored inside it

- Pros: one folder.
- Cons: one wrong `git add` (or a notebook saved with outputs) publishes the data, and public history is hard to clean. No backup.

### ii. Public code repo + private data repo

- Pros: hard separation; backup and sync via GitHub.
- Cons: Git adds nothing for data that never changes (the export is replaced, not edited) or can be regenerated (caches); bulky files weigh down history.

### iii. Public code repo + plain private folder outside it

- Pros: same separation as ii, without versioning data that needs none. Backup by syncing the folder (e.g. Google Drive).
- Cons: no history for hand-written data, if some appears later.

## Choice

**2026-11-20: iii.** Code in `earprint` (private until ready, then public); data in `../earprint-data`, a plain folder next to the repo. The code reads `EARPRINT_DATA`, defaulting to `../earprint-data`. Aggregated outputs a site page shows go to `site-data/` in this repo (public by design).

Revisit (ii) if non-regenerable personal data appears (e.g. hand-made genre labels, ratings of the counsellor's suggestions).

Update 2026-11-20: outputs no longer go to `site-data/` but to the site's own data folder (`outputs-location.md`).

Update 2026-11-20: the folder is synced across PCs with OneDrive. `../earprint-data` stays a real local folder (the code's default path doesn't change); a copy lives in the personal OneDrive and the two are kept in step by `bz-claude-tools/sync_folders.py`, which leaves conflicts to Bruno (first set up with junctions, replaced the same day: `bz-claude-tools/docs/decisions/folder-sync.md`; commands in `CLAUDE.md`).
