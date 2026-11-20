"""Where earprint reads the export and writes its results.

Both folders are outside the repo (docs/decisions/data-location.md,
docs/decisions/outputs-location.md); environment variables override the defaults.
"""

import os
from pathlib import Path

# Repo root in a source checkout (src/earprint/paths.py -> repo).
REPO_ROOT = Path(__file__).resolve().parents[2]

DATA_ENV = "EARPRINT_DATA"
SITE_DATA_ENV = "EARPRINT_SITE_DATA"


def data_dir() -> Path:
    """Folder holding the Spotify export (`Streaming_History_*.json`)."""
    return _from_env(DATA_ENV, REPO_ROOT.parent / "earprint-data")


def site_data_dir() -> Path:
    """Folder receiving the aggregated JSON the site shows."""
    return _from_env(SITE_DATA_ENV, REPO_ROOT.parent / "bzame-site" / "data" / "earprint")


def _from_env(name: str, default: Path) -> Path:
    # abspath, not resolve(): keep junctions (e.g. ../earprint-data -> OneDrive) as written.
    value = os.environ.get(name)
    return Path(os.path.abspath(Path(value).expanduser() if value else default))
