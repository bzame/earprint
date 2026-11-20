"""Synthetic export in Spotify's Extended streaming history format.

Every artist, track, show and value is invented; IP addresses come from the
documentation range 192.0.2.0/24. Deterministic for a given seed, so the files in
`sample-data/` can be regenerated: `python -m earprint make-sample`.
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARTISTS = {
    "Lucia Ferrà": ("Città di vetro", ["Perché no", "Luna sul porto", "Settembre"]),
    "The Paper Kites of Mars": ("Low Orbit", ["Gravity Well", "Blue Dust", "Long Night"]),
    "Ombre": ("Notturno", ["Già finito", "Più piano"]),
    "Kalle Ström": ("Fjord", ["Nordlys", "Øya"]),
}
SHOWS = {
    "Data per tutti": ["Ep. 1: medie e mediane", "Ep. 2: il p-value"],
    "Slow Science Hour": ["Bees", "Clouds", "Tides"],
}
PLATFORMS = [
    "Android OS 14 API 34 (Example, Phone-1)",
    "Windows 10 (10.0.19045; x64)",
    "android-tablet OS 13 (Example, Tab-2)",
    "iOS 17.2 (iPhone15,2)",
    "tizen",
    "web_player windows 10;chrome 120",
    "Linux",
]
REASONS_START = ["trackdone", "clickrow", "fwdbtn", "playbtn", "appload"]
REASONS_END = ["trackdone", "endplay", "fwdbtn", "logout"]


def _uri(kind: str, name: str) -> str:
    return f"spotify:{kind}:{hash_str(name):022d}"


def hash_str(s: str) -> int:
    """Stable string hash (Python's hash() is salted per process)."""
    h = 0
    for ch in s:
        h = (h * 131 + ord(ch)) % (10**22)
    return h


def _row(ts: datetime, ms: int, platform: str, rnd: random.Random, **content) -> dict:
    row = {
        "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": platform,
        "ms_played": ms,
        "conn_country": "IT",
        "ip_addr": f"192.0.2.{rnd.randint(1, 254)}",
        "master_metadata_track_name": None,
        "master_metadata_album_artist_name": None,
        "master_metadata_album_album_name": None,
        "spotify_track_uri": None,
        "episode_name": None,
        "episode_show_name": None,
        "spotify_episode_uri": None,
        "audiobook_title": None,
        "audiobook_uri": None,
        "audiobook_chapter_uri": None,
        "audiobook_chapter_title": None,
        "reason_start": rnd.choice(REASONS_START),
        "reason_end": rnd.choice(REASONS_END),
        "shuffle": rnd.random() < 0.6,
        "skipped": rnd.random() < 0.15,
        "offline": False,
        "offline_timestamp": int(ts.timestamp() * 1000) - ms,
        "incognito_mode": False,
    }
    row.update(content)
    return row


def _track(artist: str, idx: int) -> dict:
    album, tracks = ARTISTS[artist]
    t = tracks[idx % len(tracks)]
    return {
        "master_metadata_track_name": t,
        "master_metadata_album_artist_name": artist,
        "master_metadata_album_album_name": album,
        "spotify_track_uri": _uri("track", artist + t),
    }


def _episode(show: str, idx: int) -> dict:
    e = SHOWS[show][idx % len(SHOWS[show])]
    return {
        "episode_name": e,
        "episode_show_name": show,
        "spotify_episode_uri": _uri("episode", show + e),
    }


def edge_cases(rnd: random.Random) -> list[tuple[str, dict]]:
    """Hand-made rows the tests rely on, as (file kind, row)."""
    utc = timezone.utc
    phone = PLATFORMS[0]
    t = _track("Lucia Ferrà", 0)
    dup = _row(datetime(2025, 3, 3, 8, 0, tzinfo=utc), 180_000, phone, rnd, **t)
    return [
        ("Audio", dup),
        ("Audio", dict(dup)),  # exact duplicate: dropped by the loader
        ("Audio", _row(datetime(2025, 3, 4, 8, 0, tzinfo=utc), 0, phone, rnd, **_track("Ombre", 0))),
        ("Audio", _row(datetime(2025, 3, 5, 8, 0, tzinfo=utc), 29_999, phone, rnd, **_track("Ombre", 1))),
        ("Audio", _row(datetime(2025, 3, 6, 8, 0, tzinfo=utc), 30_000, phone, rnd, **_track("Kalle Ström", 1))),
        # 23:30 UTC = 00:30 next day in Rome, winter (UTC+1) and summer (UTC+2, 22:30 UTC)
        ("Audio", _row(datetime(2024, 12, 31, 23, 30, tzinfo=utc), 200_000, phone, rnd, **_track("Kalle Ström", 0))),
        ("Audio", _row(datetime(2025, 7, 1, 22, 30, tzinfo=utc), 200_000, phone, rnd, **_track("The Paper Kites of Mars", 2))),
        ("Audio", _row(datetime(2025, 5, 1, 9, 0, tzinfo=utc), 600_000, phone, rnd,
                       audiobook_title="Il libro inventato", audiobook_uri="spotify:show:audiobook0000000000001",
                       audiobook_chapter_uri="spotify:episode:chapter000000000000001", audiobook_chapter_title="Capitolo 1")),
        ("Audio", _row(datetime(2025, 5, 2, 9, 0, tzinfo=utc), 120_000, phone, rnd, offline=None, **_track("Ombre", 0))),
        ("Video", _row(datetime(2025, 6, 1, 20, 0, tzinfo=utc), 240_000, PLATFORMS[4], rnd, **_track("Lucia Ferrà", 1))),
        ("Video", _row(datetime(2025, 6, 2, 20, 0, tzinfo=utc), 1_800_000, PLATFORMS[4], rnd, **_episode("Slow Science Hour", 0))),
    ]


def generate(seed: int = 7, n_random: int = 160) -> dict[str, list[dict]]:
    """Rows grouped by export file name."""
    rnd = random.Random(seed)
    rows: list[tuple[str, dict]] = []
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    artists = list(ARTISTS)
    shows = list(SHOWS)
    for i in range(n_random):
        ts = start + timedelta(minutes=rnd.randint(0, 2 * 365 * 24 * 60 - 1))
        platform = rnd.choice(PLATFORMS)
        if rnd.random() < 0.8:
            content = _track(rnd.choice(artists), rnd.randint(0, 5))
            ms = rnd.choice([rnd.randint(0, 29_000), rnd.randint(30_000, 300_000), rnd.randint(150_000, 300_000)])
        else:
            content = _episode(rnd.choice(shows), rnd.randint(0, 5))
            ms = rnd.randint(60_000, 3_600_000)
        rows.append(("Audio", _row(ts, ms, platform, rnd, **content)))
    rows += edge_cases(rnd)
    files: dict[str, list[dict]] = {}
    for kind, row in rows:
        year = row["ts"][:4]
        files.setdefault(f"Streaming_History_{kind}_{year}.json", []).append(row)
    for v in files.values():
        v.sort(key=lambda r: r["ts"])
    return dict(sorted(files.items()))


def write(out: Path, seed: int = 7) -> list[Path]:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, rows in generate(seed).items():
        p = out / name
        p.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(p)
    return written
