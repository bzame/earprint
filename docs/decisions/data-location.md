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
