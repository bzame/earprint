# Outputs: structure of the site's JSON

`python -m earprint stats` writes three files to `../bzame-site/data/earprint/` (override `EARPRINT_SITE_DATA`; decision `decisions/outputs-location.md`). The real files live only in the site; this page documents their structure. To see an example, run the command on the synthetic export: `python -m earprint stats --data sample-data --out <folder>`.

Conventions, all files:

1. **Levels**: `music` and `podcasts`, kept apart. There is no "overall" level.
2. **Years** are calendar years in Rome local time, as strings in keys (`"2025"`); `"all"` is the whole export.
3. **plays** = counted plays (≥ 30 s); **hours** = all listening time, counted or not.
4. **Dates** are months (`YYYY-MM`); times only as hour of day. No IP, no device strings, no countries.
5. **Shares** are 0–1, rounded to 4 decimals; `null` means "not measurable" (e.g. too few plays, or not recorded that year).

Changing a field means updating the page that reads it (`../bzame-site/content/projects/spotify/` and its layout) in the same piece of work.

**Same dates** (`*_to_date`): the latest year stops at `meta.last_day_of_year`, so every year is also given cut at that day (1 January → `MM-DD`). The page uses these figures for both years whenever a comparison includes the latest one. A year with no plays in the window is absent. The first year starts mid-year, so comparisons with it stay uneven.

## `meta.json`

| Field | Meaning |
|---|---|
| `generated` | date the files were built |
| `first_month`, `last_month` | first and last month in the export |
| `last_day_of_year` | `MM-DD` of the last play: the latest year covers 1 Jan → this day (for same-window comparisons) |
| `years[]` | `{year, era, partial, months_active}`; `era` is `free` before `paid_from`, else `paid`; `partial` marks the first and last year of the export |
| `paid_from` | first year on the paid plan (Bruno: "likely 2021"; the music changepoint in May 2021 agrees) |
| `skips_recorded_from` | first month (`YYYY-MM`) in which the export records skips of music; earlier plays are left out of every skip figure, and earlier years' skip rates are `null` |
| `thresholds` | counted-play seconds, publication thresholds, rarefaction size, obsession window |

## `music.json`

`totals[year]` (and `totals.all`); `totals_to_date[year]` has the same fields over the same dates of each year:

| Field | Meaning |
|---|---|
| `plays`, `hours`, `tracks`, `artists`, `albums` | volume; distinct counts over counted plays |
| `skip_rate`, `shuffle_share` | share of plays skipped (from `skips_recorded_from` only) / on shuffle |
| `new_artists`, `new_artist_hours_share` | artists first heard (first counted play) that year, and the share of the year's hours they got; `null` in `all` |
| `top10_artist_share` | share of hours on the year's 10 most-listened artists (concentration) |
| `effective_artists` | exp(Shannon entropy) of hours by artist: how many equally-listened artists would give the same diversity |
| `rarefied_artists` | expected distinct artists in a random draw of `thresholds.rarefy_plays` counted plays (Hurlbert): diversity on the same footing whatever the year's volume; `null` if the year has fewer plays |
| `devices` | share of hours by `phone`, `computer`, `tablet`, `other` |

Tables, every entity with at least `thresholds.min_plays_published` counted plays:

| Field | Item fields |
|---|---|
| `artists[]` | `name`, `hours{year}`, `hours_to_date{year}`, `plays{year}`, `first`, `last` (months), `years_active`, `skip_rate` |
| `tracks[]` | `name`, `artist`, `hours{year}`, `hours_to_date{year}`, `plays{year}`, `first`, `last` |
| `obsessions[]` | top tracks by most counted plays inside any `obsession_window_days` window (≥ 5): `name`, `artist`, `plays`, `month` |

Skips (`skips`), over the months from `skips_recorded_from` only. `starts` are all plays of any length (most skips come before 30 s), so they are not the `plays` above:

| Field | Meaning |
|---|---|
| `from` | same month as `meta.skips_recorded_from`; `null` if skips are never recorded |
| `shuffle[key]` | `{on: {starts, skips}, off: {starts, skips}}`, `key` `"all"` or a year with recorded data |
| `tracks[]` | tracks with at least `thresholds.min_skips_published` skips: `name`, `artist`, `starts{year}`, `skips{year}` |

Series:

| Field | Meaning |
|---|---|
| `monthly` | `months[]`, `hours[]`, `plays[]` (every month of the export, zeros included), `onset` (first month with listening), `changepoints[]` |
| `monthly.changepoints[]` | `{month, level, hours_per_month_before, hours_per_month_after}`: two-level binary segmentation of monthly hours from `onset` (level 1 = strongest mean shift; level 2 = strongest inside each side) |
| `rhythm[year]` | 7 × 24 hours, weekday (Monday first) × hour of the play's start |
| `rhythm_to_date[year]` | the same, over the same dates of each year |

**Deltas** (what grew or shrank between two years) are computed by the page from the tables: share of year *y* = `hours[y] / totals[y].hours`; change = share(y2) − share(y1). Shares are of all listening at that level, so each year sums to 100% (the published items sum to less). With the latest year in the pair, the page uses `hours_to_date` and `totals_to_date`. `earprint.stats.delta` does the same in Python (`python -m earprint delta artists 2024 2025`).

## `podcasts.json`

`totals[year]` (and `totals.all`), `totals_to_date[year]`: `plays`, `hours`, `shows`, `episodes`, `video_hours_share`, `top_show_share`, `effective_shows`, `devices` (same meanings as above).

`shows[]` (shows with at least `thresholds.min_show_hours_published` hours and one counted play): `name`, `hours{year}`, `hours_to_date{year}`, `episodes{year}`, `first`, `last`, `months`.

**Show lifetime**: from `first` to `last`, the first and last months with a counted play of the show. `months` is `{YYYY-MM: hours}` for the months with a counted play (all of that month's listening time to the show), so its size is the number of months listened. An end says nothing about why: stopped following and no new episodes look the same.

`monthly`, `rhythm` and `rhythm_to_date`: as in `music.json`.

**Music vs podcast share** over time has no field of its own: the page divides the two levels' `monthly.hours` (and `totals[year].hours` for the yearly table).

Not published: a "finished episodes" share. In 2023 most podcast plays end with `endplay` instead of `trackdone` (an app change, not a habit), and the export has no episode lengths, so there is no reliable measure.

## `sessions.json`

The one file that spans music and podcasts (`docs/decisions/sessions.md`): sessions are about time, not content, and every figure is split by session type, so the two levels are never summed without the split being visible.

A **session** is a run of plays (music and podcast, sorted by start; start = `ts` − `ms_played`, assuming no pause) where no gap between the end of the listening so far and the next start exceeds `gap_minutes` (30). Its **type** is `music` (music plays only), `podcast` (podcast plays only) or `mixed`.

| Field | Meaning |
|---|---|
| `gap_minutes` | the split threshold (also in `meta.thresholds.session_gap_minutes`) |
| `length_bins_minutes` | upper edges of the length bins; the last bin is open (≥ the last edge) |
| `totals[key][type]` | `sessions`, `hours` (listening time, not span), `median_minutes` (span from first start to last end; `null` with no sessions) |
| `length[key][type]` | counts per length bin (`len(length_bins_minutes) + 1` values), by span |
| `start_hour[key][type]` | 24 counts, Rome local hour of the session's start |
| `starts[key][type]` | `{reason: sessions}`, the first play's `reason_start`, most frequent first |
| `ends[key][type]` | `{reason: sessions}`, the last play's `reason_end`, most frequent first |

`key` is `"all"` or a year (the year of the session's start); all three types are always present, with zeros.

Reasons are Spotify's raw codes (`trackdone`, `clickrow`, `appload`, `playbtn`, `fwdbtn`, `endplay`, `logout`, …); Spotify's ReadMe gives no definitions beyond a few examples, so the page shows the codes without inventing glosses. Two additions:

- `queued`: the session starts with one song, then a podcast whose `reason_start` is `trackdone` or `fwdbtn` (the podcast came from the queue; the song only filled the wait). A `clickrow` there is not counted.
- `unknown`: the code is missing in the export.

Caveat: a session that starts with `trackdone` usually means playback was paused for more than 30 minutes, so the computed start moved past the gap and the session split there; the true start was earlier.
