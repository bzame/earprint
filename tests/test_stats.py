import json
import re
from datetime import datetime, timedelta

import polars as pl
import pytest

from earprint import load, paths, stats


@pytest.fixture(scope="module")
def out() -> dict:
    return stats.build(load.load(paths.REPO_ROOT / "sample-data"))


# --- helpers, on hand-computed values ----------------------------------------------------------


def test_rarefied():
    assert stats.rarefied([1, 1], 1) == 1.0
    assert stats.rarefied([2, 2], 4) == 2.0
    # [3, 1], 2 draws: P(see a) = 1, P(see b) = 1 - C(3,2)/C(4,2) = 0.5
    assert stats.rarefied([3, 1], 2) == 1.5
    assert stats.rarefied([1, 2], 4) is None  # fewer plays than the draw


def test_effective_number():
    assert stats.effective_number([1, 1, 1, 1]) == 4.0
    assert stats.effective_number([5]) == 1.0
    assert stats.effective_number([]) is None


def test_changepoint_finds_the_step():
    cp = stats.changepoint([1, 1, 1, 1, 9, 9, 9, 9])
    assert cp == {"index": 4, "mean_before": 1.0, "mean_after": 9.0}
    assert stats.changepoint([1, 2, 3]) is None  # too short for two segments


def test_changepoints_start_at_onset():
    months = [f"2020-{m:02d}" for m in range(1, 13)]
    hours = [0, 0, 0, 0, 2, 2, 2, 2, 10, 10, 10, 10]
    level1 = [c for c in stats.changepoints(months, hours) if c["level"] == 1]
    # Leading zeros are before the onset: the step is 2 -> 10, not 0 -> something.
    assert level1 == [{"month": "2020-09", "level": 1, "hours_per_month_before": 2.0, "hours_per_month_after": 10.0}]


def test_max_in_window():
    t0 = datetime(2025, 1, 1)
    times = [t0, t0 + timedelta(days=1), t0 + timedelta(days=2), t0 + timedelta(days=30)]
    assert stats.max_in_window(times, 7) == (3, t0)


def test_months_are_continuous():
    assert stats._months("2024-11", "2025-02") == ["2024-11", "2024-12", "2025-01", "2025-02"]


def _plays(rows: list[tuple]) -> pl.DataFrame:
    """Plays from (start, minutes, kind, reason_start, reason_end); start as "HH:MM" on 2025-03-01."""
    out = []
    for start, minutes, kind, rs, re_ in rows:
        t0 = datetime(2025, 3, 1, int(start[:2]), int(start[3:]))
        out.append({"start": t0, "end": t0 + timedelta(minutes=minutes), "ms_played": minutes * 60_000,
                    "kind": kind, "reason_start": rs, "reason_end": re_, "year": 2025})
    return pl.DataFrame(out)


def test_session_table():
    s = stats.session_table(_plays([
        # 1: one song, then a podcast from the queue, then the playlist fills the time
        ("08:00", 4, "music", "clickrow", "trackdone"),
        ("08:04", 40, "podcast", "trackdone", "trackdone"),
        ("08:44", 4, "music", "trackdone", "endplay"),
        # 2: 31 min later; a song, then a podcast tapped (not queued); gap of exactly 30 min stays inside
        ("09:19", 4, "music", "playbtn", "endplay"),
        ("09:53", 20, "podcast", "clickrow", "logout"),
        # 3: next session, podcast only
        ("12:00", 30, "podcast", "appload", "trackdone"),
    ]))
    assert s["type"].to_list() == ["mixed", "mixed", "podcast"]
    assert s["start_reason"].to_list() == ["queued", "playbtn", "appload"]
    assert s["end_reason"].to_list() == ["endplay", "logout", "trackdone"]
    assert s["minutes"].to_list() == [48.0, 54.0, 30.0]
    assert s["hour"].to_list() == [8, 9, 12]


def test_session_length_bins():
    assert stats._length_bin(0) == 0
    assert stats._length_bin(10) == 1  # upper edges are exclusive
    assert stats._length_bin(500) == len(stats.LENGTH_BINS)


# --- built output, on the synthetic sample -------------------------------------------------------


def test_levels_and_years(out):
    assert set(out) == {"meta", "music", "podcasts", "sessions"}  # no "overall" level
    years = [y["year"] for y in out["meta"]["years"]]
    assert years == [2024, 2025]
    assert all(y["era"] == "paid" for y in out["meta"]["years"])
    assert set(out["music"]["totals"]) == {"all", "2024", "2025"}


def test_music_totals_are_consistent(out):
    t = out["music"]["totals"]
    assert t["all"]["plays"] == t["2024"]["plays"] + t["2025"]["plays"]
    assert t["all"]["hours"] == pytest.approx(t["2024"]["hours"] + t["2025"]["hours"], abs=0.02)
    for y in ("2024", "2025"):
        assert 0 <= t[y]["new_artist_hours_share"] <= 1
        assert t[y]["effective_artists"] <= t[y]["artists"] + 1e-9


def test_monthly_series(out):
    mo = out["music"]["monthly"]
    assert len(mo["months"]) == len(mo["hours"]) == len(mo["plays"])
    assert mo["months"] == stats._months(mo["months"][0], mo["months"][-1])
    assert mo["onset"] == mo["months"][0]


def test_sessions_are_consistent(out):
    s = out["sessions"]
    for t in stats.SESSION_TYPES:
        assert s["totals"]["all"][t]["sessions"] == sum(s["totals"][y][t]["sessions"] for y in ("2024", "2025"))
        for k in s["totals"]:
            n = s["totals"][k][t]["sessions"]
            assert sum(s["length"][k][t]) == sum(s["start_hour"][k][t]) == n
            assert sum(s["starts"][k][t].values()) == sum(s["ends"][k][t].values()) == n
    music_h = out["music"]["totals"]["all"]["hours"] + out["podcasts"]["totals"]["all"]["hours"]
    assert sum(s["totals"]["all"][t]["hours"] for t in stats.SESSION_TYPES) == pytest.approx(music_h, abs=0.05)


def test_output_is_private(out):
    raw = json.dumps(out, ensure_ascii=False)
    assert "192.0.2." not in raw  # no IP
    assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}", raw)  # no timestamps
    for level in ("music", "podcasts"):
        for t in out[level]["totals"].values():
            assert "tv" not in t["devices"]  # folded into "other"
            assert set(t["devices"]) <= {"phone", "tablet", "computer", "other"}


def test_delta_on_shares(out):
    m = out["music"]
    rows = stats.delta(m["artists"], m["totals"], 2024, 2025)
    assert rows == sorted(rows, key=lambda r: -abs(r["change"]))
    for r in rows:
        assert r["change"] == pytest.approx(r["share_2"] - r["share_1"], abs=1e-4)


def test_up_to_keeps_the_same_dates_of_every_year():
    df = pl.DataFrame({"end": [datetime(2024, 9, 17, 23), datetime(2024, 9, 18), datetime(2025, 1, 1)]})
    assert stats.up_to(df, "09-17")["end"].to_list() == [datetime(2024, 9, 17, 23), datetime(2025, 1, 1)]


def test_same_dates_figures(out):
    last = str(out["meta"]["years"][-1]["year"])
    for level, key in (("music", "artists"), ("podcasts", "shows")):
        d = out[level]
        # the latest year ends on the cut-off day: cutting it changes nothing
        assert d["totals_to_date"][last] == d["totals"][last]
        assert d["rhythm_to_date"][last] == d["rhythm"][last]
        for y, t in d["totals_to_date"].items():
            assert t["hours"] <= d["totals"][y]["hours"]
        for e in d[key]:
            assert e["hours_to_date"].get(last) == e["hours"].get(last)
            assert all(h <= e["hours"][y] for y, h in e["hours_to_date"].items())
    rows = stats.delta(out["music"]["artists"], out["music"]["totals_to_date"], 2024, 2025, "hours_to_date")
    assert rows and all(0 <= r["share_1"] <= 1 and 0 <= r["share_2"] <= 1 for r in rows)


def test_show_lifetimes():
    def play(month, show, minutes):
        return {"end": datetime(2025, month, 1), "year": 2025, "show": show, "episode_uri": f"{show}{month}",
                "ms_played": int(minutes * 60_000), "counted": minutes >= 0.5, "kind": "podcast",
                "medium": "audio", "device": "phone", "start": datetime(2025, month, 1)}

    df = pl.DataFrame(
        # "a": a 10 s tap in January doesn't start its lifetime, nor fill a month
        [play(1, "a", 1 / 6), play(3, "a", 40), play(3, "a", 20), play(7, "a", 30)]
        + [play(5, "b", 30)]  # under MIN_SHOW_HOURS: not published
    )
    shows = stats.podcasts(df, stats._months("2025-01", "2025-07"), "07-01")["shows"]
    assert [s["name"] for s in shows] == ["a"]
    assert (shows[0]["first"], shows[0]["last"]) == ("2025-03", "2025-07")
    assert shows[0]["months"] == {"2025-03": 1.0, "2025-07": 0.5}


def test_write(tmp_path):
    written = stats.write(load.load(paths.REPO_ROOT / "sample-data"), tmp_path)
    assert sorted(p.name for p in written) == ["meta.json", "music.json", "podcasts.json", "sessions.json"]
    assert json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))["paid_from"] == stats.PAID_FROM


def _skip_frame(rows):
    """rows: (month, uri, skipped, shuffle)."""
    return pl.DataFrame(
        {
            "end": [datetime(int(m[:4]), int(m[5:]), 1) for m, *_ in rows],
            "year": [int(m[:4]) for m, *_ in rows],
            "track_uri": [u for _, u, _, _ in rows],
            "track": [u.upper() for _, u, _, _ in rows],
            "artist": ["x"] * len(rows),
            "skipped": [s for _, _, s, _ in rows],
            "shuffle": [sh for _, _, _, sh in rows],
        }
    )


def test_skips_count_from_the_first_recorded_month():
    df = _skip_frame(
        [("2022-01", "a", False, True)] * 5  # before skips are recorded: ignored
        + [("2022-10", "a", True, True), ("2022-10", "a", False, False)]
        + [("2023-02", "a", True, False), ("2023-02", "a", True, True), ("2023-02", "b", True, True)]
    )
    got = stats.skips(df)
    assert got["from"] == "2022-10"
    assert got["shuffle"]["2022"] == {"on": {"starts": 1, "skips": 1}, "off": {"starts": 1, "skips": 0}}
    assert got["shuffle"]["all"] == {"on": {"starts": 3, "skips": 3}, "off": {"starts": 2, "skips": 1}}
    # "b" has one skip, under the publication threshold
    assert got["tracks"] == [
        {"name": "A", "artist": "x", "starts": {"2022": 2, "2023": 2}, "skips": {"2022": 1, "2023": 2}}
    ]


def test_skips_never_recorded():
    got = stats.skips(_skip_frame([("2020-01", "a", False, True)]))
    assert got == {"from": None, "shuffle": {"all": {"on": {"starts": 0, "skips": 0}, "off": {"starts": 0, "skips": 0}}}, "tracks": []}
