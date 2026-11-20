# earprint

Analyses of Bruno's Spotify extended streaming history. Private for now, **will become public**: treat every commit as public, history included.

## Hard rules

- **No personal data in this repo, ever.** Raw export, caches and intermediate outputs live in `../earprint-data` (plain folder, not a repo, synced via OneDrive through a junction; path override `EARPRINT_DATA`). See `docs/decisions/data-location.md`.
- **Results belong to the site, not here**: statistics, sentiment results and chart data are written to `../bzame-site/data/earprint/` (override `EARPRINT_SITE_DATA`), only aggregates a page actually shows. This repo documents their structure (`docs/outputs.md`) but never commits real outputs (`docs/decisions/outputs-location.md`). Changing an output's structure means updating the site templates that read it, in the same piece of work.
- **Never output `ip_addr`** (present in every export row) or anything derived from it (locations finer than `conn_country`). Same for `platform` device strings beyond a coarse device type.
- No notebooks for now (`docs/decisions/tooling.md`). If they come in: `nbstripout` as a git filter first; saved outputs leak data.
- **Lyrics** are copyrighted: fetched online at run time and kept in memory only, never stored (not in git, not in the data folder); only derived results (sentiment, language) are kept.
- `sample-data/` is synthetic (invented tracks/plays in the export's format), never a slice of the real export.
- **Spotify Web API**: since Nov 2024 new apps cannot use recommendations, audio-features, audio-analysis, related-artists; the developer terms restrict using Spotify content to train models and using "Spotify" in app names. Part 2 should rely on open sources (MusicBrainz, ListenBrainz, Last.fm); verify current terms before designing it.
- Decisions with several options: commit the options first, then the choice in a separate commit, alternatives kept in `docs/decisions/` (same practice as the sibling repos).

## Data (export received 2026-09-18, in `../earprint-data`)

Spotify **Extended streaming history**, account lifetime: 34,003 plays, 2016-07-07 → 2026-09-17.
- `Streaming_History_Audio_<year>.json` (2016–2026) and `Streaming_History_Video_<year>.json` (2023–2026; video podcasts).
- 27,529 music plays (~1,771 h, 7,211 tracks, 1,907 artists); 6,474 podcast plays (~1,366 h); no audiobooks.
- Thin years: 2016 (255), 2017 (179), 2020 (75); whole months missing in 2017 and Apr–Dec 2020. Cause unknown (other service? other account?), ask Bruno before reading them as "no listening".
- Fields per row: `ts` (UTC, end of play), `ms_played`, `platform`, `conn_country`, `ip_addr`, track/album/artist names, `spotify_track_uri`, episode/show fields, audiobook fields, `reason_start`, `reason_end`, `shuffle`, `skipped`, `offline`, `offline_timestamp`, `incognito_mode`. Field docs: `ReadMeFirst_ExtendedStreamingHistory.pdf` in the data folder.
- Not in this export: library / liked songs, playlists, follows, search queries (Spotify's separate "Account data" package).
- Read the JSON as UTF-8 (Italian and other non-ASCII titles).

## Site

The project page lives in `../bzame-site/content/projects/spotify/index.md` (draft, "My listening, in data"). The site reads the results from its own `data/earprint/` (already mounted as `data`, so as `site.Data.earprint`); data that page scripts fetch for filters may need a copy under `static/` or `assets/` (to settle with the first page). Charts follow `../bz-visual-identity/guide/style-guide.md` §7 (dark / light / sepia).

## Environment

Windows, PowerShell 5.1, Smart App Control on (signed python.org Python only; it also blocks some compiled wheels: pandas and `sklearn.cluster` on 3.15, test results in `docs/decisions/tooling.md`). Stack: Python ≥ 3.14, venv + pip, **polars**, scripts + pytest. Per-host tools: see the Machines table in the global CLAUDE.md (`bz-claude-tools/global/CLAUDE.md`); on BRUNO-APP Python 3.15.2 is there but uv isn't, so use `python -m venv .venv` + `pip`. Run scripts that read the export with `python -I -X utf8`. Commit identity from global git config (GitHub noreply).

Claude's project memory and handoffs live in `_claude/` (`memory/`, `handoff/`), **gitignored** (decided 2026-11-20): they may reference findings from personal data.

**Synced folders** (global rule "Sync across devices with OneDrive", conflict rules included): both are directory junctions into `$env:OneDriveConsumer\bzame-claude-synch\earprint\`. On a new host, before working:

```powershell
$s = Join-Path $env:OneDriveConsumer 'bzame-claude-synch\earprint'
New-Item -ItemType Junction -Path ..\earprint-data -Target "$s\data"
New-Item -ItemType Junction -Path _claude -Target "$s\_claude"
```

BRUNO-APP: junctions created 2026-11-20; the pre-sync copy is in `../earprint-data.bak-2026-11-20` (identical by hash, can be deleted once Bruno has checked).

## State (2026-11-20)

Decisions on name, data location (synced via OneDrive), tooling, where results live. Strategy **draft** in `docs/strategy.md` (analyses A-D, steps 0-7, open questions; awaiting Bruno's review). **Step 0 done**: `pyproject.toml` (polars pinned, pytest), `.venv` on BRUNO-APP, `src/earprint/paths.py` (`EARPRINT_DATA`, `EARPRINT_SITE_DATA`; keeps junction paths unresolved), 3 tests passing. No sample data yet.

## Next

Follow the development plan in `docs/strategy.md`, one step at a time:

1. Step 1: loader + cleaning (UTF-8, drop `ip_addr` at load, coarse device type, UTC -> Europe/Rome, music / podcast / video, counted play >= 30 s), synthetic sample generator, tests.
2. Step 2: descriptive statistics (year filter, delta mode) -> JSON in `../bzame-site/data/earprint/` -> page section; then the go-public milestone.
