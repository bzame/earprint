import json
from datetime import datetime

import polars as pl
import pytest

from earprint import load, paths, sample

SAMPLE = paths.REPO_ROOT / "sample-data"


@pytest.fixture(scope="module")
def df() -> pl.DataFrame:
    return load.load(SAMPLE)


def _one(df: pl.DataFrame, **eq) -> dict:
    rows = df.filter(*[pl.col(k) == v for k, v in eq.items()]).to_dicts()
    assert len(rows) == 1, rows
    return rows[0]


def test_committed_sample_matches_generator(tmp_path):
    sample.write(tmp_path)
    for f in tmp_path.iterdir():
        assert f.read_text(encoding="utf-8") == (SAMPLE / f.name).read_text(encoding="utf-8"), (
            f"{f.name} is stale: run python -m earprint make-sample"
        )
    assert {f.name for f in tmp_path.iterdir()} == {f.name for f in load.export_files(SAMPLE)}


def test_private_fields_never_loaded(df):
    for col in ("ip_addr", "platform", "offline_timestamp", "ts"):
        assert col not in df.columns
    raw = json.dumps(df.to_dicts(), default=str)
    assert "192.0.2." not in raw  # no IP survives anywhere
    assert "Android OS" not in raw and "iPhone" not in raw  # no device strings either


def test_one_row_per_play_and_duplicates_dropped(df):
    rows = sum(len(r) for r in sample.generate().values())
    assert df.height == rows - 1  # exactly one exact duplicate in the sample
    assert df.filter(pl.col("track") == "Perché no", pl.col("ms_played") == 180_000).height == 1


@pytest.mark.parametrize(
    "platform, device",
    [
        ("Android OS 14 API 34 (Example, Phone-1)", "phone"),
        ("iOS 17.2 (iPhone15,2)", "phone"),
        ("android-tablet OS 13 (Example, Tab-2)", "tablet"),
        ("iOS 17 (iPad13,1)", "tablet"),
        ("Windows 10 (10.0.19045; x64)", "computer"),
        ("web_player windows 10;chrome 120", "computer"),
        ("tizen", "tv"),
        ("Linux", "other"),
        ("", "other"),
        (None, "other"),
    ],
)
def test_device_type(platform, device):
    assert load.device_type(platform) == device


def test_local_time_across_midnight_and_dst(df):
    winter = _one(df, track="Nordlys", ms_played=200_000)  # 2024-12-31 23:30 UTC
    assert winter["end"].replace(tzinfo=None) == datetime(2025, 1, 1, 0, 30)
    assert winter["year"] == 2025  # year follows local time
    summer = _one(df, track="Long Night", ms_played=200_000)  # 2025-07-01 22:30 UTC
    assert summer["end"].replace(tzinfo=None) == datetime(2025, 7, 2, 0, 30)
    assert str(df.schema["end"].time_zone) == load.TIME_ZONE


def test_start_is_end_minus_duration(df):
    r = _one(df, track="Long Night", ms_played=200_000)
    assert (r["end"] - r["start"]).total_seconds() == 200


def test_kind_and_medium(df):
    assert _one(df, audiobook="Il libro inventato")["kind"] == "audiobook"
    video_ep = _one(df, medium="video", kind="podcast")
    assert video_ep["show"] == "Slow Science Hour"
    assert _one(df, medium="video", kind="music")["artist"] == "Lucia Ferrà"
    assert df.filter(pl.col("kind") == "unknown").height == 0


def test_counted_threshold(df):
    assert _one(df, ms_played=29_999)["counted"] is False
    assert _one(df, ms_played=30_000)["counted"] is True
    assert _one(df, ms_played=0)["counted"] is False


def test_missing_offline_flag_stays_null(df):
    assert df["offline"].null_count() == 1


def test_utf8_names(df):
    assert {"Lucia Ferrà", "Kalle Ström"} <= set(df["artist"].drop_nulls())
    assert "Già finito" in set(df["track"].drop_nulls())


def test_sorted_by_time(df):
    assert df["end"].is_sorted()


def test_missing_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load.load(tmp_path)
