# Lyrics source

Context (2026-12-13): step 4, analysis B (`docs/strategy.md`). Lyrics are fetched at run time, kept in memory only, scored, and dropped; only the derived results are kept (`CLAUDE.md`, "Lyrics"). The source must cover English and Italian songs and allow automated lookups.

Feasibility check, 2026-12-13: 200 of the 7,051 music tracks with a counted play (≥ 30 s), the 100 most played and 100 at random, searched on LRCLIB by title and artist, with the artist name required to match:

| ID | Sample | Found | Instrumental | Not found |
|---|---|---|---|---|
| 1 | Top 100 | 99 | 1 | 0 |
| 2 | Random 100 | 77 | 12 | 11 |

About 8 of the 11 not found are instrumental too (soundtracks, classical, ambient); only 2–3 songs with lyrics were missing. Every match had the expected artist. The language mix of the random sample was 65 English, 10 Italian, 1 French. Roughly a fifth of the tracks have no lyrics, so "instrumental" is a result category, not missing data.

## Options

### i. LRCLIB API (`https://lrclib.net/docs`)

- An open lyrics database with a public API, no key. Its docs ask clients to identify themselves in the `User-Agent` (name, version, link), to send requests one at a time with a short pause, and to honour `Retry-After` on HTTP 429; the limits are roughly 45–90 requests a minute per IP and are "not part of the API contract". Search returns plain lyrics and an `instrumental` flag.
- Pros: made for programmatic use; very good coverage in the check; tells instrumental tracks apart.
- Cons: no licence or terms for the lyrics are published (the database is user-contributed); a volunteer-run service that could change or go away.

### ii. STLyrics (`https://stlyrics.org`), scraping

- Terms (as of 2016-09-30): lyrics are their owners' property, provided "for educational purposes only"; nothing on automated access. `robots.txt` doesn't disallow lyrics pages.
- Pros: a second source for the few songs LRCLIB lacks.
- Cons: HTML scraping breaks when the site changes; no instrumental flag; matching by title is weaker than an API search.

### iii. AZLyrics (`https://www.azlyrics.com`), scraping

- Its terms and `robots.txt` couldn't be read from this environment (the fetch was refused), so its rules are unknown.
- Pros: large catalogue.
- Cons: unknown terms; it is widely reported to block automated clients (not verified here).

### iv. Musixmatch API

- Per the earlier notes in `docs/strategy.md`: partial lyrics only on the free plan (not re-checked).
- Cons: a partial text would bias the sentiment score.

### v. Genius

- Per the earlier notes: the API returns song pages, not lyrics; scraping the pages is against its terms (not re-checked).

## Choice

**2026-12-13: i, LRCLIB as the main source, with ii (STLyrics) as the fallback** (Bruno's call, on Claude's recommendation; Bruno's reading: scraping is not forbidden by these sites' terms).

- Client: `User-Agent: earprint/0.1 (https://github.com/bzame/earprint)`; requests one at a time with a pause of about 0.5 s; `Retry-After` always honoured. A full run is ~7,000 lookups, so about two hours.
- Matching: search by title and artist and accept a result only when the normalised artist name matches; the rest are marked `not_found`, or kept for review in the song database when the match is uncertain.
- Fallback: STLyrics only for tracks LRCLIB doesn't have and doesn't flag as instrumental, after a look at what those misses are (most are instrumental music that no source would have).
- Scope: music tracks with at least one counted play (≥ 30 s) (Bruno, 2026-12-13).

Alternatives kept: iii (AZLyrics) if its terms can be read and allow it; iv (Musixmatch) only with a plan that returns full lyrics.
