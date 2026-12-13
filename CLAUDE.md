# earprint

Analyses of Bruno's Spotify extended streaming history. **Public** since 2026-12-13 (https://github.com/bzame/earprint): every commit is world-readable, history included.

## Hard rules

- **No personal data in this repo, ever.** Raw export, caches and intermediate outputs live in `../earprint-data` (plain folder, not a repo, synced via OneDrive with `sync_folders.py`; path override `EARPRINT_DATA`). See `docs/decisions/data-location.md`.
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
- Thin years: 2016 (255), 2017 (179), 2020 (75); whole months missing in 2017 and Apr–Dec 2020. **Cause (Bruno, 2026-11-20)**: free plan, hardly used; his music lived in his own MP3 library (VLC), MP3 players, sometimes YouTube. He moved to the paid plan "likely in 2021" (not sure) and only then used Spotify a lot. So the early years are real but say little about his listening: label them "free plan era", don't read gaps as silence. The data agrees but can't date the switch: 2016 is 100% shuffle (forced on free mobile), offline plays (Premium) are too rare to date it. This story is on the site page ("Before the data", approved 2026-11-20).
- Loader (`src/earprint/load.py`, `python -m earprint summary`): drops 6 exact duplicate rows → 33,997 plays (27,524 music incl. 60 music videos, 6,473 podcast incl. 884 video); 31,147 counted (≥ 30 s); 730 plays at 0 ms. Devices from `platform`: phone, computer, tv, tablet, other. **Published outputs fold `tv` into `other`** (Bruno's call: which devices he owns beyond phone / computer / tablet stays private). Year follows Rome local time. `incognito_mode` is always false.
- Fields per row: `ts` (UTC, end of play), `ms_played`, `platform`, `conn_country`, `ip_addr`, track/album/artist names, `spotify_track_uri`, episode/show fields, audiobook fields, `reason_start`, `reason_end`, `shuffle`, `skipped`, `offline`, `offline_timestamp`, `incognito_mode`. Field docs: `ReadMeFirst_ExtendedStreamingHistory.pdf` in the data folder.
- Not in this export: library / liked songs, playlists, follows, search queries (Spotify's separate "Account data" package).
- Read the JSON as UTF-8 (Italian and other non-ASCII titles).

## Site

The project page lives in `../bzame-site/content/projects/spotify/index.md` (published, "My listening, in data"). The site reads the results from its own `data/earprint/` (already mounted as `data`, so as `site.Data.earprint`); data that page scripts fetch for filters may need a copy under `static/` or `assets/` (to settle with the first page). Charts follow `../bz-visual-identity/guide/style-guide.md` §7 (dark / light / sepia).

## Environment

Windows, PowerShell 5.1, Smart App Control on (signed python.org Python only; it also blocks some compiled wheels: pandas and `sklearn.cluster` on 3.15, test results in `docs/decisions/tooling.md`). Stack: Python ≥ 3.14, venv + pip, **polars**, scripts + pytest. Per-host tools: see the Machines table in the global CLAUDE.md (`bz-claude-tools/global/CLAUDE.md`); on BRUNO-APP Python 3.15.2 is there but uv isn't, so use `python -m venv .venv` + `pip`. Run scripts that read the export with `python -I -X utf8`. Commit identity from global git config (GitHub noreply).

Claude's project memory and handoffs live in `_claude/` (`memory/`, `handoff/`), **gitignored** (decided 2026-11-20): they may reference findings from personal data.

**Synced folders**: `../earprint-data` and `_claude/` are real local folders, synced with `$env:OneDriveConsumer\bzame-claude-synch\earprint\` by the `folder-sync` skill (`python -I ..\bz-claude-tools\sync_folders.py --project`; pairs in `.sync-folders.json`). Run it at session start; the `handoff` skill runs it at the end. Conflicts go to Bruno (global rule "Sync across devices with OneDrive"). On a new host, `--apply` creates the local folders.

## State (2026-12-13)

Decisions on name, data location (synced via OneDrive with `sync_folders.py`), tooling, where results live. Strategy in `docs/strategy.md` (draft; progress and findings at its top). **Steps 0–2 done**: `load.py`, `sample.py`, `stats.py` (two levels, music and podcasts; per-year totals, per-entity tables for deltas, monthly series with changepoints, rhythm, exploration measures, obsessions), CLI `summary` / `stats` / `delta` / `make-sample`; 36 tests passing. Real outputs written to `../bzame-site/data/earprint/` (structure: `docs/outputs.md`). Site page section drawn by `bzame-site/assets/js/earprint.js` (shortcode `earprint`): checked in a standalone harness in headless Chrome (three themes, year / compare / podcasts views, no JS errors); page approved and **published 2026-11-21** (https://bzame.github.io/projects/spotify/); the review's additions (year dropdown, colour modes on the top lists, heatmap compare mode, five tiles in a row) live in `earprint.js` only, no change to the outputs. Dependencies: polars 2.1.0 (pinned), tzdata. Go-public prep (2026-12-06): whole history scanned, two lines hinting at a private device removed by a **history rewrite** (force-pushed; the other PC needs `git fetch` + `git reset --hard origin/main`, not `pull`); MIT licence (`docs/decisions/licence.md`). Going public is **postponed** (Bruno): analyses first. **Step 3 started (2026-12-06)**: D3 sessions done (`sessions.json`, decision `docs/decisions/sessions.md`: one table labelled music / podcast / mixed, 30-min gap, `queued` start = one song then a podcast from the queue); 39 tests. Site: sessions section in `earprint.js` (`renderSessions`) and the shortcode passes `sessions`; approved by Bruno, **published 2026-12-06** (bzame-site `1533ee8`, pages build `0b3d65f`). **D4 done (2026-12-12)**: `music.json` `skips` (shuffle on / off, most-skipped tracks, ≥ 3 skips); skips are recorded from **2022-10** only, so `skips_recorded_from` is now a month (the published 2022 skip rate is too low until republished); 41 tests. Site section `renderSkips` (with Bruno's note on once-favourite songs he now skips) approved by Bruno and **published 2026-12-13** (bzame-site `ec42e81`, by the site session; live page checked: section, note and corrected 2022 skip rate). **Gone public (2026-12-13)**: README status updated, history rescanned, one old `CLAUDE.md` line reworded by a second **history rewrite** (force-pushed; the other PC needs `git fetch` + `git reset --hard origin/main`, not `pull`), visibility set to public at Bruno's request.

## Next

1. Step 4 (lyrics sentiment): decide the source and the model first. Step 3 is closed (2026-12-13); the rest of D5 and the audio analysis are in the backlog (`docs/strategy.md`).
