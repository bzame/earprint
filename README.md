# earprint

Your listening fingerprint: analyses of a Spotify extended streaming history.

1. **My listening, in data**: descriptive statistics and NLP on what, when and how I listen.
2. **Counsellor** (later): listening findings + open external data → "from your listening, you should give a try to …".

Code only. No personal data is stored here: the pipeline reads a Spotify export from a folder outside the repo and writes small aggregated files to `site-data/`.

## Layout

| Path | Content |
|---|---|
| `src/earprint/` | Python package (parsing, statistics, NLP, later the counsellor) |
| `sample-data/` | small **synthetic** export in Spotify's format, for tests and for anyone without their own data |
| `site-data/` | aggregated JSON shown on https://bzame.github.io (public by design) |
| `docs/decisions/` | decisions, with the alternatives considered |

## Your own data

Request the **Extended streaming history** from Spotify (Account → Privacy settings → Download your data). Put the `Streaming_History_*.json` files in a folder outside this repo; by default the code looks in `../earprint-data`, or set `EARPRINT_DATA` to another path.

Status: setup only, no code yet.
