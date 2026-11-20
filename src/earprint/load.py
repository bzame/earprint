"""Load and clean a Spotify Extended streaming history export.

One row per play. Privacy at load time: `ip_addr` is never read into the table,
`platform` is reduced to a coarse device type, `offline_timestamp` is dropped.
"""

import json
import re
from pathlib import Path

import polars as pl

from earprint import paths

TIME_ZONE = "Europe/Rome"
COUNTED_MS = 30_000  # a play "counts" from 30 s, like Spotify's own stream count

# Export field -> column name in the cleaned table (ip_addr, platform, offline_timestamp
# and the audiobook chapter fields are deliberately absent).
_FIELDS = {
    "ts": "ts",
    "ms_played": "ms_played",
    "conn_country": "country",
    "master_metadata_track_name": "track",
    "master_metadata_album_artist_name": "artist",
    "master_metadata_album_album_name": "album",
    "spotify_track_uri": "track_uri",
    "episode_name": "episode",
    "episode_show_name": "show",
    "spotify_episode_uri": "episode_uri",
    "audiobook_title": "audiobook",
    "audiobook_uri": "audiobook_uri",
    "reason_start": "reason_start",
    "reason_end": "reason_end",
    "shuffle": "shuffle",
    "skipped": "skipped",
    "offline": "offline",
    "incognito_mode": "incognito",
}

_SCHEMA = {
    "ts": pl.String,
    "ms_played": pl.Int64,
    "country": pl.String,
    "track": pl.String,
    "artist": pl.String,
    "album": pl.String,
    "track_uri": pl.String,
    "episode": pl.String,
    "show": pl.String,
    "episode_uri": pl.String,
    "audiobook": pl.String,
    "audiobook_uri": pl.String,
    "reason_start": pl.String,
    "reason_end": pl.String,
    "shuffle": pl.Boolean,
    "skipped": pl.Boolean,
    "offline": pl.Boolean,
    "incognito": pl.Boolean,
    "device": pl.String,
    "medium": pl.String,
}

# First match wins; tested on the lower-cased platform string.
_DEVICES = [
    (r"tablet|ipad", "tablet"),
    (r"^android|^ios|iphone", "phone"),
    (r"^windows|^os x|^macos|web_player|^web", "computer"),
    (r"^tizen|webos|tv|cast", "tv"),  # tizen: Tizen OS (smart TVs; also some watches)
]

_FILE_RE = re.compile(r"Streaming_History_(Audio|Video)_.*\.json$")


def device_type(platform: str | None) -> str:
    """Coarse device type from a raw `platform` string: phone, tablet, computer, tv, other."""
    p = (platform or "").strip().lower()
    for pattern, device in _DEVICES:
        if re.search(pattern, p):
            return device
    return "other"


def export_files(folder: Path) -> list[Path]:
    """The export's history files, audio and video, in name order."""
    return sorted(f for f in Path(folder).iterdir() if _FILE_RE.search(f.name))


def _records(folder: Path):
    for f in export_files(folder):
        medium = "video" if "_Video_" in f.name else "audio"
        for row in json.loads(f.read_text(encoding="utf-8")):
            rec = {col: row.get(field) for field, col in _FIELDS.items()}
            rec["device"] = device_type(row.get("platform"))
            rec["medium"] = medium
            yield rec


def load(folder: Path | None = None) -> pl.DataFrame:
    """Cleaned plays, one row each, sorted by time.

    Columns added: `end` / `start` (local time, Europe/Rome; `ts` in the export is
    the end of the play), `year`, `kind` (music / podcast / audiobook / unknown),
    `medium` (audio / video), `device`, `counted` (played >= 30 s).
    Exact duplicate rows are dropped.
    """
    folder = Path(folder) if folder is not None else paths.data_dir()
    records = list(_records(folder))
    if not records:
        raise FileNotFoundError(f"No Streaming_History_*.json files in {folder}")
    df = pl.DataFrame(records, schema=_SCHEMA)
    end_utc = pl.col("ts").str.to_datetime("%Y-%m-%dT%H:%M:%SZ", time_zone="UTC")
    end = end_utc.dt.convert_time_zone(TIME_ZONE)
    return (
        df.unique(maintain_order=True)
        .with_columns(end=end)
        .with_columns(
            start=pl.col("end") - pl.duration(milliseconds=pl.col("ms_played")),
            year=pl.col("end").dt.year(),
            kind=pl.when(pl.col("track_uri").is_not_null())
            .then(pl.lit("music"))
            .when(pl.col("episode_uri").is_not_null())
            .then(pl.lit("podcast"))
            .when(pl.col("audiobook_uri").is_not_null())
            .then(pl.lit("audiobook"))
            .otherwise(pl.lit("unknown")),
            counted=pl.col("ms_played") >= COUNTED_MS,
        )
        .drop("ts")
        .sort("end", maintain_order=True)
    )
