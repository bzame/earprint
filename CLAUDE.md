# earprint

Analyses of Bruno's Spotify extended streaming history. Private for now, **will become public**: treat every commit as public, history included.

## Hard rules

- **No personal data in this repo, ever.** Raw export, caches and intermediate outputs live in `../earprint-data` (plain folder, not a repo; path override `EARPRINT_DATA`). See `docs/decisions/data-location.md`.
- Only `site-data/` holds outputs derived from Bruno's data, and only aggregates a site page actually shows.
- **Never output `ip_addr`** (present in every export row) or anything derived from it (locations finer than `conn_country`). Same for `platform` device strings beyond a coarse device type.
- Notebooks: commit with outputs stripped (`nbstripout`, to install with Python). Saved outputs leak data.
- **Lyrics** are copyrighted: never commit lyrics text; keep it in the data folder, publish only derived results (topics, sentiment).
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

The project page lives in `../bzame-site/content/projects/spotify/index.md` (draft, "My listening, in data"). The site will read `site-data/` through a Hugo mount, like `../bz-quotes-crunch` for quotes. Charts follow `../bz-visual-identity/guide/style-guide.md` §7 (dark / light / sepia).

## Environment

Windows, PowerShell 5.1, Smart App Control on (signed python.org Python only). Per-host tools: see the Machines table in the global CLAUDE.md (`bz-claude-tools/global/CLAUDE.md`); on BRUNO-APP Python 3.15.2 is there but uv isn't, so use `python -m venv .venv` + `pip`. Run scripts that read the export with `python -I -X utf8`. Commit identity from global git config (GitHub noreply).

Claude's project memory and handoffs live in `_claude/` (`memory/`, `handoff/`), **gitignored** (decided 2026-11-20): they may reference findings from personal data.

## State (2026-11-20)

Repo setup only: decisions on name and data location, `.gitignore`, empty package `src/earprint/`. No code, venv or sample data yet.

## Next

1. Choose the tooling (venv + pip vs uv, pandas vs polars, notebooks vs scripts) as a decision note; set up the package, tests, `nbstripout`.
2. Loader + cleaning (UTC → Europe/Rome, play thresholds e.g. ≥30 s, music vs podcast), synthetic sample data, tests.
3. Descriptive statistics → first `site-data/` JSON → page in `bzame-site`.
4. NLP (titles, podcasts, lyrics?), then part 2.
