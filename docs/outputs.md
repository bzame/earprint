# Outputs: structure of the site's JSON

`python -m earprint stats` writes three files to `../bzame-site/data/earprint/` (override `EARPRINT_SITE_DATA`; decision `decisions/outputs-location.md`). The real files live only in the site; this page documents their structure. To see an example, run the command on the synthetic export: `python -m earprint stats --data sample-data --out <folder>`.

Conventions, all files:

1. **Levels**: `music` and `podcasts`, kept apart. There is no "overall" level.
2. **Years** are calendar years in Rome local time, as strings in keys (`"2025"`); `"all"` is the whole export.
3. **plays** = counted plays (≥ 30 s); **hours** = all listening time, counted or not.
4. **Dates** are months (`YYYY-MM`); times only as hour of day. No IP, no device strings, no countries.
5. **Shares** are 0–1, rounded to 4 decimals; `null` means "not measurable" (e.g. too few plays, or not recorded that year).

Changing a field means updating the page that reads it (`../bzame-site/content/projects/spotify/` and its layout) in the same piece of work.

## `meta.json`

| Field | Meaning |
|---|---|
| `generated` | date the files were built |
| `first_month`, `last_month` | first and last month in the export |
| `last_day_of_year` | `MM-DD` of the last play: the latest year covers 1 Jan → this day (for same-window comparisons) |
| `years[]` | `{year, era, partial, months_active}`; `era` is `free` before `paid_from`, else `paid`; `partial` marks the first and last year of the export |
| `paid_from` | first year on the paid plan (Bruno: "likely 2021"; the music changepoint in May 2021 agrees) |
| `skips_recorded_from` | first year in which the export records skips; earlier skip rates are `null` |
| `thresholds` | counted-play seconds, publication thresholds, rarefaction size, obsession window |

## `music.json`

`totals[year]` (and `totals.all`):

| Field | Meaning |
|---|---|
| `plays`, `hours`, `tracks`, `artists`, `albums` | volume; distinct counts over counted plays |
| `skip_rate`, `shuffle_share` | share of plays skipped / on shuffle |
| `new_artists`, `new_artist_hours_share` | artists first heard (first counted play) that year, and the share of the year's hours they got; `null` in `all` |
| `top10_artist_share` | share of hours on the year's 10 most-listened artists (concentration) |
| `effective_artists` | exp(Shannon entropy) of hours by artist: how many equally-listened artists would give the same diversity |
| `rarefied_artists` | expected distinct artists in a random draw of `thresholds.rarefy_plays` counted plays (Hurlbert): diversity on the same footing whatever the year's volume; `null` if the year has fewer plays |
| `devices` | share of hours by `phone`, `computer`, `tablet`, `other` |

Tables, every entity with at least `thresholds.min_plays_published` counted plays:

| Field | Item fields |
|---|---|
| `artists[]` | `name`, `hours{year}`, `plays{year}`, `first`, `last` (months), `years_active`, `skip_rate` |
| `tracks[]` | `name`, `artist`, `hours{year}`, `plays{year}`, `first`, `last` |
| `obsessions[]` | top tracks by most counted plays inside any `obsession_window_days` window (≥ 5): `name`, `artist`, `plays`, `month` |

Series:

| Field | Meaning |
|---|---|
| `monthly` | `months[]`, `hours[]`, `plays[]` (every month of the export, zeros included), `onset` (first month with listening), `changepoints[]` |
| `monthly.changepoints[]` | `{month, level, hours_per_month_before, hours_per_month_after}`: two-level binary segmentation of monthly hours from `onset` (level 1 = strongest mean shift; level 2 = strongest inside each side) |
| `rhythm[year]` | 7 × 24 hours, weekday (Monday first) × hour of the play's start |

**Deltas** (what grew or shrank between two years) are computed by the page from the tables: share of year *y* = `hours[y] / totals[y].hours`; change = share(y2) − share(y1). `earprint.stats.delta` does the same in Python (`python -m earprint delta artists 2024 2025`).

## `podcasts.json`

`totals[year]`: `plays`, `hours`, `shows`, `episodes`, `video_hours_share`, `top_show_share`, `effective_shows`, `devices` (same meanings as above).

`shows[]` (shows with at least `thresholds.min_show_hours_published` hours): `name`, `hours{year}`, `episodes{year}`, `first`, `last`.

`monthly` and `rhythm`: as in `music.json`.

Not published: a "finished episodes" share. In 2023 most podcast plays end with `endplay` instead of `trackdone` (an app change, not a habit), and the export has no episode lengths, so there is no reliable measure.
