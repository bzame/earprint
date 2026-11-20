# Where results live (statistics, sentiment results, chart data)

Context (2026-11-20): `data-location.md` put the aggregates a page shows in `site-data/` in this repo, mounted by Hugo. The repo will be public, history included: anything committed here stays published even if a page later stops showing it.

## Options

### i. `site-data/` in this repo (current plan), mounted by `bzame-site`

- Pros: code and outputs side by side; the mount pattern already works for `bz-quotes-crunch`.
- Cons: every output version goes into public history, including aggregates later judged too revealing. The repo mixes "how" (code) with "what" (my listening).

### ii. In the site's data, `../bzame-site/data/earprint/`; this repo documents the structure only

- Pros: this repo shares the method and the schemas, not the results. The results are published only through the built site, page by page, and can be withdrawn there. `bzame-site/data/` is already mounted, so no new Hugo mount is needed.
- Cons: the pipeline writes into another repo (output path must be configurable); tests need their own outputs (generated from `sample-data/`, not committed).

### iii. In the `cv` knowledge base (`../cv/data/earprint/`)

- Pros: one knowledge base for everything the site shows about me.
- Cons: `cv` holds CV facts that also feed the Typst PDFs; listening statistics have nothing to do with it.

## Choice

**2026-11-20: ii** (Bruno's call). Statistics, results and chart data belong to the site: the pipeline writes them to `../bzame-site/data/earprint/` (override `EARPRINT_SITE_DATA`). This repo documents each output's structure (`docs/outputs.md`, once outputs exist) but never commits real outputs; tests write to a temporary folder from `sample-data/`. Replaces the `site-data/` part of `data-location.md`.

Alternative kept: i, if the site ever reads data from several analysis repos and a uniform mount per repo is simpler.
