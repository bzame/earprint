# Strategy: analyses and development plan

Status: **draft, review: true** (2026-11-20). Bruno's calls are marked *(B)*; the rest are proposals.

## Principles

1. One step at a time: each step ends with tested code, documented output structures (`docs/outputs.md`) and, where it makes sense, a new section of the site page.
2. Results live in the site (`../bzame-site/data/earprint/`), not here (`decisions/outputs-location.md`). This repo shares method and structure.
3. Everything runs on the synthetic `sample-data/` too, so tests and outside readers never need the real export.
4. Never published: `ip_addr`, fine-grained locations, device strings, lyrics text.
5. The repo goes public once steps 0–2 are done (milestone below), then grows in the open.

## Progress

| Step | Status (2026-12-13) |
|---|---|
| 0–1 | done: package, loader, synthetic sample, tests |
| 2 | done, page published 2026-11-21: A (all six points) plus D1 (new artists, "obsessions"), D2 (rarefied artists, effective number, top-10 share), D4 (skip rate) and part of D5 (podcast shows, video share), at two levels (music, podcasts; no "overall", Bruno's call). Changepoints on monthly hours (two-level binary segmentation). Same-window comparison for the partial year: done 2026-12-13 (chosen over shares alone, *(B)*) |
| 3 | done. D3 sessions (`sessions.json`, `docs/decisions/sessions.md`; published 2026-12-06) and D4 skips (published 2026-12-13) done. D5 done 2026-12-13: show lifetimes, music vs podcast share over time (podcast shows and video share came with step 2) |

Findings so far (Bruno's guesses, tested):

1. *More exploration since Spotify became the main player*: **supported**, also with volume-independent measures. Distinct artists in 150 random plays: 7–34 in the free-plan years, 65–93 in the paid years; effective number of artists 3–19 vs 70–158. Within the paid years there is no further growth (lowest in 2024). Genres and themes: not measurable yet (D6).
2. *A podcast changepoint*: **supported, in two steps**: onset March 2021 (~10–12 h/month), main step September 2023 (11.8 → 27.3 h/month).
3. Unplanned: the music series dates the paid plan. Monthly music hours step up in **May 2021** (3.7 → 14.9 h/month), consistent with Bruno's "likely 2021"; a bigger step in January 2023 (to ~28 h/month).

Data caveats: `skipped` is never true before October 2022 (not recorded, not "no skips"; found in step 3, the 2022 skip rate was too low until then); in 2023 most podcast plays end with `endplay`, so a "finished episodes" share is unreliable and isn't published.

## Analyses

### A. Descriptive statistics *(B)*

1. Overview: plays, hours, distinct tracks / artists / albums, music vs podcast split.
2. Tops: artists, tracks, albums, podcast shows, by hours and by plays.
3. Rhythms (Europe/Rome time): hour × weekday heatmap, months, seasons, calendar heatmap.
4. Behaviour: skip rate, shuffle share, offline share, how plays start and end (`reason_start` / `reason_end`).
5. **Year filter** *(B)*: every view for all years or a single year.
6. **Delta mode** *(B)*: pick two years (default: the last two), show what grew or shrank most (artists, tracks, shows, hours of the day). Two caveats for the default:
   1. The latest year is partial (the export ends mid-September). Proposal: compare **shares** of each year's listening, not raw hours, and offer a same-window comparison (1 Jan → the export end date in both years).
   2. Thin years (very few plays, whole months missing) make deltas meaningless. Proposal: flag low-coverage years in the selector. Answered 2026-11-20: before the paid plan (around 2021) Spotify was a minor source (free plan, little use; most listening was a personal MP3 library), so pre-2021 years are labelled "free plan era" and a delta involving them says more about switching apps than about taste.

Implementation note: the site gets per-year aggregates for every entity above a small threshold, not top-N lists (an artist outside one year's top 10 still needs a value for the delta). The browser computes the deltas, so there is one file per view instead of one per pair of years.

### B. Lyrics sentiment, music only *(B)*

1. For each distinct track (proposal: only tracks with a counted play, ≥ 30 s, to cut the fetches), look up the lyrics **online at run time**, keep them in memory only, never store them *(B)*.
2. Detect the language; mark tracks as instrumental or not found.
3. Score sentiment per song (polarity −1…1 plus a label; later emotions, if the model gives them).
4. Record the results in a per-song "database" *(B)*. Proposal: one YAML file (`ruamel.yaml`), one entry per track: `track_uri`, artist, title, `lyrics_status` (found / instrumental / not_found), `language`, `sentiment`, `label`, `source`, `model`, `scored_on`, `review`. YAML lets me correct wrong matches by hand. The file lists every song I've listened to, so it lives in `../earprint-data`, and the site gets aggregates only.
5. New statistics: sentiment weighted by listening time per year / month / hour / season, saddest and happiest artists, sentiment vs skip rate, sentiment of my most-replayed songs, language mix over the years.

Direction *(B)*, 2026-12-12: use a source whose terms allow temporary download for analysis: fetch the text, turn it into a sentiment vector, keep the vector, drop the text.

Decided 2026-12-13: LRCLIB, with STLyrics as fallback (`decisions/lyrics-source.md`); `cardiffnlp/twitter-xlm-roberta-base-sentiment` run locally (`decisions/sentiment-model.md`). The questions as they were:
1. **Lyrics source** and its terms of use. Candidates to verify: LRCLIB (open lyrics database with a public API), Musixmatch API (partial lyrics on the free plan), Genius (its API gives song pages, not lyrics; scraping them is against its terms). The rule is to read the current terms first.
2. **Sentiment model**, multilingual (many titles are Italian): a transformer model (torch has a 3.15 wheel; Smart App Control not tested), an LLM through an API (no local DLLs; sends the lyrics to a third party), or a lexicon (weak outside English).

### C. Clustering *(B)*

Proposal: two clusterings that answer different questions.

1. **Artists** (or tracks) by listening profile: share by hour, weekday, season, skip rate, shuffle share, lifetime, plus mean sentiment once B exists. Answers "which artists do I use the same way?".
2. **Listening sessions** (plays split by gaps of > 30 min) by length, time, skip rate, variety, sentiment. Answers "what modes do I listen in?" (e.g. commute, work, late night).

Tool: `scipy.cluster` (k-means, hierarchical), which works under Smart App Control (`decisions/tooling.md`). Output: clusters described by their top members, plus a 2-D map.

### D. More analyses (Claude's proposals, ranked by value / effort)

| ID | Analysis | Needs | Effort |
|---|---|---|---|
| 1 | **Discovery and loyalty**: new artists per year, artist lifetimes (first → last play), comebacks, "obsessions" (bursts of repeats in a few days) | A | low |
| 2 | **Diversity**: concentration per year (share of the top 10 artists, entropy), does my taste widen or narrow? | A | low |
| 3 | **Sessions**: length, time of day, what starts and ends them | A | low |
| 4 | **Skips**: most-skipped songs, skips vs shuffle, skip rate over the years | A | low |
| 5 | **Podcasts**: show lifetimes, completion rate, podcast vs music share over time (descriptive only, no sentiment) | A | low |
| 6 | **Genres and tags** from open sources (MusicBrainz, ListenBrainz, Last.fm): genre mix over time, an input for C and for part 2 | API lookups | medium |
| 7 | **Part 2, the counsellor**: "from your listening, try …", from open data only (`CLAUDE.md`, Spotify API limits) | 6 | high |

## Backlog (not planned yet)

1. **Music (audio) analysis** *(B)*, 2026-12-12: a possible side branch, to discuss. Find similarities between songs from the music itself, not the lyrics, e.g. with pathlet or other time-series clustering techniques (also a way for Bruno to learn them). First open point: where the audio or audio features come from.
   - *Variant, the score* *(B)*, 2026-12-19, not planned: cluster on the written music (*lo spartito*: chords, key, melody) instead of the sound. Needs symbolic sources (chord sheets, MIDI), not checked. For now the audio version goes ahead.
2. **Stopped following or no new episodes?** *(B)*, 2026-12-13 (from D5): for each show, tell apart the two where feasible. Needs each show's release dates from outside the export (to check: podcast RSS feeds and their terms).
3. ~~**Page structure** *(B)*, 2026-12-13: the site page is becoming very long. Reorganise it into subpages or grouped sections.~~ Done 2026-12-13: four tabs (decision `bzame-site/docs/decisions/spotify-page.md`).
4. **Genre level for music** *(B)*, 2026-12-13: music is split by artist and track only; add a genre level. Builds on D6 (genres and tags from open sources, step 5), which this would make a planned item.
5. **Themes for podcasts** *(B)*, 2026-12-13: podcasts are flat; if feasible, group shows by theme (news, geopolitics, history, …). The export has no category field. To check: the categories in the shows' RSS feeds, or a hand-made list (53 published shows).
6. **A more structured store for the private databases** *(B)*, 2026-12-13: the lyrics/sentiment database (B.4), and later genres (D6), are per-song files in `../earprint-data`. Should they move to something more structured? Options, Claude's first view:
   1. *Files in `../earprint-data`* (YAML now, as in B.4): hand-editable, diffable, synced with the existing tool, no third party. Weak at queries, and if both PCs edit the same file, the sync flags a conflict and Bruno merges it by hand.
   2. *A single SQLite or DuckDB file* in the same folder: real queries and joins (songs × genres × sentiment), still local. SQLite is in Python's standard library, so Smart App Control isn't an issue. It's binary, though, so a conflict between two PCs can't be merged line by line, and it can't be corrected by hand in an editor.
   3. *A free-tier hosted database* (hosted Postgres or SQLite services; current free tiers and terms to check): one copy that every device reaches, with no sync conflicts. On the other side: credentials to keep out of the public repo, a third party holding the full list of songs Bruno listened to, free tiers that change or expire, and builds that depend on the network.
   4. *A private artifact page with a database* (already used for review and picking in other repos): gives a review interface for wrong lyrics matches, but it isn't meant to be the main store for a pipeline.

   Claude's view: stay with 1 for step 4. Move to 2 when queries across several per-song databases begin (D6 + B, clustering C). Consider 3 only if editing from two PCs at once becomes a real need. Use 4 alongside, as the review interface for matches.
7. **Side stats in the chart tooltips** *(B)*, 2026-12-19: replace the plain tooltips with a richer balloon. In "Music against podcasts: share of each month's hours": the month, music and podcast hours as big numbers, a small chart of that month's music genres and one of its podcast themes (pie, radar or another form, to choose). The same approach for "Hours of music per month" and "Hours of podcast per month". Needs items 4 and 5 (genres, themes) for the small charts; the big numbers can come first. Claude's note: a radar needs a fixed set of at least three axes, so it fits only if genres are grouped into a few top-level families.
8. **Band DNA, music only** *(B)*, 2026-12-19, later: profiles of the artists I listen to, e.g. number of members per group, home cities as a heatmap or bubble map, and similar. Source to check: MusicBrainz (artist type, members, area and begin area), same open-data line as D6.
9. **Sentiment in the side stats and band DNA** *(B)*, 2026-12-19: use step 4's results to enrich items 7 and 8, e.g. each artist's most recurring sentiments (Queen's, the Rolling Stones'). Claude's note: the chosen model gives only negative / neutral / positive, so "most recurring sentiments" per artist would be thin; emotions (joy, anger, sadness, …) need a further model, an alternative already kept in `decisions/sentiment-model.md`. The song database keeps room for them.

## Development plan

| Step | Content | Done when |
|---|---|---|
| 0 | Tooling: `pyproject.toml`, venv, pytest, package skeleton, output paths (`EARPRINT_DATA`, `EARPRINT_SITE_DATA`) | `pytest` passes on an empty test |
| 1 | **Loader and cleaning**: read the JSON as UTF-8, drop `ip_addr` at load, coarse device type, UTC → Europe/Rome, music / podcast / video, counted play ≥ 30 s; synthetic sample generator | tests on `sample-data/` cover every rule; summary counts match the export's known totals |
| 2 | **Descriptive statistics** (A) → JSON in the site, `docs/outputs.md`, page section with year filter and delta mode | page renders in dark / light / sepia from real data |
| — | **Milestone: go public.** Licence decision, README for outside users, scan of the whole history for personal data, sample data complete | Bruno flips the repo to public |
| 3 | D1–D5 (same pipeline, cheap) | one page section each |
| 4 | **Lyrics sentiment** (B): decisions on source and model, fetch + score, YAML database, sentiment stats | coverage report (found / instrumental / not found) and page section |
| 5 | D6, genres and tags (optional, enriches C) | — |
| 6 | **Clustering** (C) | clusters described and shown |
| 7 | Part 2 (D7) | — |

## Open questions for Bruno

1. ~~The thin years and missing months~~: answered (free plan, little use until the paid plan around 2021; see A.6).
2. ~~Delta default~~: shares, and when the latest year is in the pair both years run 1 Jan → the export's end date, volumes included (2026-12-13).
3. ~~Lyrics: fetch for every track or only tracks with counted plays (or a minimum number of plays)?~~ Only tracks with at least one counted play (≥ 30 s), decided 2026-12-13.
4. ~~Sentiment database in `../earprint-data` (private) with only aggregates on the site, OK? Or should a per-song list be public too?~~ Private, aggregates only, decided 2026-12-13; a more structured store is backlog item 6.
5. ~~Licence for the public repo~~: MIT, decided 2026-12-06 (`docs/decisions/licence.md`).
