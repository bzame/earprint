import json
import re
from datetime import datetime, timedelta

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


# --- built output, on the synthetic sample -------------------------------------------------------


def test_levels_and_years(out):
    assert set(out) == {"meta", "music", "podcasts"}  # no "overall" level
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


def test_write(tmp_path):
    written = stats.write(load.load(paths.REPO_ROOT / "sample-data"), tmp_path)
    assert sorted(p.name for p in written) == ["meta.json", "music.json", "podcasts.json"]
    assert json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))["paid_from"] == stats.PAID_FROM
