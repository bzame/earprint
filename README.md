# earprint

Your listening fingerprint: analyses of a Spotify extended streaming history.

1. **My listening, in data**: descriptive statistics and NLP on what, when and how I listen.
2. **Counsellor** (later): listening findings + open external data → "from your listening, you should give a try to …".

Code only. No personal data is stored here: the pipeline reads a Spotify export from a folder outside the repo and writes small aggregated JSON files to a folder outside it (by default the data folder of the site that shows them, `../bzame-site/data/earprint`; set `EARPRINT_SITE_DATA` to change it). The results are published on https://bzame.github.io, not here: this repo documents their structure only.

## Layout

| Path | Content |
|---|---|
| `src/earprint/` | Python package (parsing, statistics, NLP, later the counsellor) |
| `sample-data/` | small **synthetic** export in Spotify's format, for tests and for anyone without their own data |
| `docs/strategy.md` | analyses planned and development plan |
| `docs/decisions/` | decisions, with the alternatives considered |

## Your own data

Request the **Extended streaming history** from Spotify (Account → Privacy settings → Download your data). Put the `Streaming_History_*.json` files in a folder outside this repo; by default the code looks in `../earprint-data`, or set `EARPRINT_DATA` to another path.

## Setup

Python ≥ 3.14 (Windows, PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

Status: descriptive statistics, listening sessions, skips and podcast show lifetimes are done and [live on the site](https://bzame.github.io/projects/spotify/); lyrics sentiment comes next (plan in `docs/strategy.md`). `python -m earprint stats --data sample-data --out <folder>` writes the site's JSON from the synthetic export.

Try it without your own data:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m earprint summary --data sample-data
```

## Licence

MIT (`LICENSE`): code, docs and the synthetic sample. The results shown on the site are not in this repo and not covered by it. Not affiliated with Spotify; "Spotify" is a trademark of Spotify AB.
