# Tooling: Python, environment, dataframes, workflow

Context (2026-11-20): first code of the project. Hosts are Windows 11 with **Smart App Control on**: it blocks executables and DLLs that lack a signature or reputation, so some compiled Python wheels fail at import ("An Application Control policy has blocked this file"). Tested on BRUNO-APP (Python 3.15.2 from python.org, no uv), wheels only:

| ID | Package | Result |
|---|---|---|
| 1 | polars 2.1.0 | works |
| 2 | pandas 3.1.1, 3.0.6 | blocked (`reshape`, `indexing` DLLs) |
| 3 | numpy 2.5.5 | `numpy.random`, `numpy.fft` blocked; **numpy 2.5.2 works** |
| 4 | scipy 1.18.1 (`scipy.cluster.vq`, `.hierarchy`, `.linalg`) | works (with numpy 2.5.2) |
| 5 | scikit-learn 1.9.1 (only cp315 wheel) | imports, `sklearn.cluster` blocked |
| 6 | PyYAML | no cp315 wheel; source build needs MSVC |
| 7 | ruamel.yaml, pytest, nbstripout | work (pure Python) |

Blocking seems to depend on how new a build is (numpy 2.5.2 passes, 2.5.5 does not), so results may change as wheels age. Re-test before relying on a package.

Re-test on BRUNO (Python 3.14.10, uv), 2026-12-13, for the sentiment model (`sentiment-model.md`), in a throwaway venv:

| ID | Package | Result |
|---|---|---|
| 1 | torch 2.15.0+cpu (from `https://download.pytorch.org/whl/cpu`) | works |
| 2 | transformers 5.27.1, tokenizers 0.23.3, safetensors 0.8.0, sentencepiece 0.2.3 | work; a model downloads and runs |
| 3 | numpy 2.5.5, including `numpy.random` and `numpy.fft` | works on this host (blocked on BRUNO-APP, 3.15) |

2026-12-19, BRUNO, project venv, for the emotion models (`sentiment-model.md`, reopened): the same torch / transformers versions, plus huggingface-hub 2.8.0, hf-xet 1.8.2, pydantic-core 2.50.5 and regex 2026.12.19, all work; `Horizon-Labs/multilingual-emotions-base` (ModernBERT architecture) and `tabularisai/multilingual-emotion-classification` (XLM-R) download and run.

BRUNO-APP (3.15) is not tested for these. Hugging Face warns that symlinks need Windows Developer Mode; the cache works without them (it copies files instead).

## A. Python and environment

### A1. Python 3.15 (installed) + `venv` + `pip`, `pyproject.toml`

- Pros: nothing to install; standard tools a reader of the public repo already knows. The same `pyproject.toml` works with `uv pip install -e .` on hosts that have uv.
- Cons: pandas and scikit-learn are unusable on this host today.

### A2. Add Python 3.14 side by side (`winget install Python.Python.3.14`)

- Pros: older wheels, more likely to pass Smart App Control; the other PC already runs 3.14.
- Cons: an extra install per host, and no guarantee pandas passes there either (not tested).

### A3. uv-managed environment

- Pros: fast, lockfile.
- Cons: uv is not installed on this host, and uv-downloaded Pythons are blocked by Smart App Control anyway.

## B. Dataframes

### B1. polars

- Pros: works here; fast; strict types and an expression API that read well in a public repo. No numpy needed for loading and descriptive statistics.
- Cons: fewer copy-paste examples than pandas; scikit-learn expects numpy/pandas (convert with `.to_numpy()`).

### B2. pandas

- Pros: the ecosystem default.
- Cons: blocked on this host.

### B3. DuckDB (SQL over the JSON)

- Pros: SQL is readable, a single DLL.
- Cons: not tested here; a second language in the codebase for a dataset small enough (~34k rows) for any dataframe library.

## C. Workflow

### C1. Package + command-line scripts + pytest, no notebooks for now

- Pros: reproducible runs (`python -m earprint ...`); nothing saves outputs into the repo by accident; Jupyter's compiled dependencies (pyzmq, etc.) are untested under Smart App Control.
- Cons: exploration happens in the terminal or in scratch scripts outside the repo.

### C2. Package + notebooks (stripped with `nbstripout`)

- Pros: convenient exploration and explanation.
- Cons: a notebook saved without the filter leaks data; one more install to test.

## D. Formats

- Site outputs: JSON (stdlib `json`, no dependency).
- YAML, if a step needs it (e.g. the sentiment database): `ruamel.yaml` (pure Python; PyYAML has no 3.15 wheel).

## Choice

**2026-11-20: A1 + B1 + C1** (Claude's recommendation, Bruno delegated it).

- Python ≥ 3.14 in `pyproject.toml` (3.15 on BRUNO-APP, 3.14 on the other PC), `python -m venv .venv`, `pip install -e .[dev]`.
- **polars** for loading and statistics: it is the only dataframe library tested that works on BRUNO-APP today (the other PC not tested yet), and it fits the size of the data.
- Scripts + pytest; no notebooks until a step needs them (then C2, with `nbstripout` installed as a git filter first).
- Compiled extras are added only when a step needs them, re-tested under Smart App Control, and pinned to a passing version (e.g. `numpy==2.5.2` for scipy). Clustering (later): `scipy.cluster` works; scikit-learn would need A2 or a newer passing wheel.

**2026-12-28: minimum lowered to Python 3.13** (Bruno), to match the minimum set for all his PCs. The code uses nothing newer: it parses with the 3.13 grammar, no type hint refers to a later definition, and the pinned polars has a wheel for 3.13. The tests have run on 3.14 only, so run them once on a 3.13 PC, where Smart App Control may also judge the compiled packages differently.

Alternatives kept: A2 is the fallback if a needed package stays blocked on 3.15; B2 (pandas) if it starts passing and a step needs its ecosystem.
