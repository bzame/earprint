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

1. **Public** repo since 2026-12-13. History was rewritten and the GitHub repo then deleted and recreated (2026-12-13, same URL): on the other PC, `git fetch` + `git reset --hard origin/main` before anything else; never `pull` or push from the old history.
2. **Steps 0–3 done** (D5 and the same-dates comparison on 2026-12-13): `load.py`, `sample.py`, `stats.py`, CLI `summary` / `stats` / `delta` / `make-sample`; 44 tests. Dependencies: polars 2.1.0 (pinned), tzdata. MIT licence (`docs/decisions/licence.md`).
3. **Site**: https://bzame.github.io/projects/spotify/ is live, drawn by `bzame-site/assets/js/earprint.js` (shortcode `earprint`), with the sessions and skips sections; data in the site's `data/earprint/` (structure: `docs/outputs.md`).
4. Skips are recorded from 2022-10 only. Sessions: `docs/decisions/sessions.md`. Plan, progress and findings: `docs/strategy.md`.
5. D5 and the same-dates comparison are published (2026-12-13). The page is now in four tabs (How much, What, When, How I listen; decision `bzame-site/docs/decisions/spotify-page.md`): new charts go in one tab, genres and podcast themes in "What I listen to".
6. Site publishing isn't done from this project's sessions: commit in `bzame-site`, then hand over.
7. **Step 4 decided** (2026-12-13): lyrics from LRCLIB, STLyrics as fallback (`docs/decisions/lyrics-source.md`); sentiment with `cardiffnlp/twitter-xlm-roberta-base-sentiment` run locally (`docs/decisions/sentiment-model.md`); torch and transformers pass Smart App Control on BRUNO (3.14) only. No pipeline code yet.

## Next

1. Step 4 pipeline: fetch → score in one pass, YAML song database in `../earprint-data`, able to resume, `[lyrics]` extra; then the full run (~2 h), match review, statistics. Backlog (`docs/strategy.md`): music genres, podcast themes, stopped following vs no new episodes, audio analysis, a structured store.
