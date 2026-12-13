"""Descriptive statistics on the cleaned plays, at two levels: music and podcasts.

There is no "overall" level (Bruno's call): music and podcasts are listened to
differently, so their sums say little. Output structure: docs/outputs.md.

Conventions:
- plays = counted plays (>= 30 s); hours = all listening time, counted or not.
- dates are published at month resolution (YYYY-MM), times as hour of day only.
- no podcast "finished" share: in 2023 most podcast plays end with `endplay` instead of
  `trackdone` (app behaviour), and episode lengths are not in the export.
- skips only from the first month with any skip (`skipped` is always false before).
- devices: `tv` is folded into `other` (Bruno's call: devices beyond phone /
  computer / tablet stay private).
- same-dates figures (`*_to_date`): every year cut at the export's last day of the year, so the
  partial latest year can be compared like with like.
- show lifetimes come from counted plays only: the months a show was listened to.
- sessions are the one table across both levels (decision `docs/decisions/sessions.md`):
  a session is about time, not content, so each one is labelled music / podcast / mixed
  and every figure is split by that label.
"""

import json
import math
import statistics
from datetime import date
from pathlib import Path

import polars as pl

from earprint import paths

PAID_FROM = 2021  # Bruno: paid plan "likely in 2021"; earlier years are the free plan era
MIN_PLAYS = 10  # artists / tracks published in the per-entity tables
MIN_SHOW_HOURS = 1.0  # podcast shows published in the per-entity table
MIN_SKIPS = 3  # tracks published in the most-skipped table
RAREFY_N = 150  # plays per year for the volume-independent artist count
BURST_DAYS = 7  # window for "obsessions"
TOP_BURSTS = 20
MIN_SEGMENT = 3  # months on each side of a changepoint
SESSION_GAP_MINUTES = 30  # a longer gap between two plays starts a new session
LENGTH_BINS = [10, 20, 30, 45, 60, 90, 120, 180]  # session length bins, upper edges in minutes
QUEUED_FROM = ("trackdone", "fwdbtn")  # a podcast reached from the queue, not tapped
SESSION_TYPES = ("music", "podcast", "mixed")

H = 3_600_000  # ms per hour


# --- small helpers -------------------------------------------------------------------------


def _h(ms: float) -> float:
    return round(ms / H, 2)


def _share(part: float, whole: float) -> float | None:
    return round(part / whole, 4) if whole else None


def rarefied(counts: list[int], n: int) -> float | None:
    """Expected number of distinct items in a random draw of `n` plays (Hurlbert 1971).

    `counts` are plays per item. None when there are fewer than `n` plays: the point is to
    compare years on the same footing, whatever their volume.
    """
    total = sum(counts)
    if total < n:
        return None

    def lncomb(a: int, b: int) -> float:
        return math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)

    base = lncomb(total, n)
    return round(sum(1 - (math.exp(lncomb(total - c, n) - base) if total - c >= n else 0) for c in counts), 1)


def effective_number(weights: list[float]) -> float | None:
    """exp(Shannon entropy): the number of equally-listened items giving the same diversity."""
    total = sum(weights)
    if not total:
        return None
    ps = [w / total for w in weights if w > 0]
    return round(math.exp(-sum(p * math.log(p) for p in ps)), 1)


def changepoint(values: list[float], min_segment: int = MIN_SEGMENT) -> dict | None:
    """Single mean shift minimizing the squared error of a two-level step (index of the first 'after')."""
    n = len(values)
    if n < 2 * min_segment:
        return None
    best = None
    for k in range(min_segment, n - min_segment + 1):
        a, b = values[:k], values[k:]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        sse = sum((v - ma) ** 2 for v in a) + sum((v - mb) ** 2 for v in b)
        if best is None or sse < best[0]:
            best = (sse, k, ma, mb)
    _, k, ma, mb = best
    return {"index": k, "mean_before": round(ma, 2), "mean_after": round(mb, 2)}


def max_in_window(times: list, days: int) -> tuple[int, object]:
    """Most plays inside any `days`-long window, and the window's first play."""
    best, start, j = 0, None, 0
    for i, t in enumerate(times):
        while (t - times[j]).total_seconds() > days * 86400:
            j += 1
        if i - j + 1 > best:
            best, start = i - j + 1, times[j]
    return best, start


def _months(first: str, last: str) -> list[str]:
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _by_year(df: pl.DataFrame, key: str) -> dict[str, dict]:
    """{entity: {"hours": {year: h}, "plays": {year: n}}} for one key column."""
    g = (
        df.group_by(key, "year")
        .agg(ms=pl.col("ms_played").sum(), plays=pl.col("counted").sum())
        .sort(key, "year")
    )
    out: dict[str, dict] = {}
    for r in g.iter_rows(named=True):
        e = out.setdefault(r[key], {"hours": {}, "plays": {}})
        e["hours"][str(r["year"])] = _h(r["ms"])
        e["plays"][str(r["year"])] = r["plays"]
    return out


def _span(df: pl.DataFrame, key: str) -> dict[str, tuple[str, str, int]]:
    g = df.group_by(key).agg(
        first=pl.col("end").min().dt.strftime("%Y-%m"),
        last=pl.col("end").max().dt.strftime("%Y-%m"),
        years=pl.col("year").n_unique(),
    )
    return {r[key]: (r["first"], r["last"], r["years"]) for r in g.iter_rows(named=True)}


def _rhythm(df: pl.DataFrame) -> dict[str, list[list[float]]]:
    """Hours by weekday (Mon..Sun) x hour of day (start, local time), per year and for all years."""
    g = (
        df.with_columns(wd=pl.col("start").dt.weekday() - 1, hr=pl.col("start").dt.hour())
        .group_by("year", "wd", "hr")
        .agg(ms=pl.col("ms_played").sum())
    )
    out: dict[str, list[list[float]]] = {}
    for r in g.iter_rows(named=True):
        for k in (str(r["year"]), "all"):
            m = out.setdefault(k, [[0.0] * 24 for _ in range(7)])
            m[r["wd"]][r["hr"]] += r["ms"] / H
    return {k: [[round(v, 2) for v in row] for row in m] for k, m in sorted(out.items())}


def changepoints(months: list[str], hours: list[float]) -> list[dict]:
    """Two-level binary segmentation of monthly hours, from the first active month.

    Level 1 is the strongest mean shift; level 2 the strongest shift inside each side of it.
    """
    active = [i for i, h in enumerate(hours) if h > 0]
    if not active:
        return []
    i0 = active[0]
    out = []

    def split(lo: int, hi: int, level: int) -> None:
        cp = changepoint(hours[lo:hi])
        if not cp:
            return
        k = lo + cp["index"]
        out.append(
            {"month": months[k], "level": level,
             "hours_per_month_before": cp["mean_before"], "hours_per_month_after": cp["mean_after"]}
        )
        if level == 1:
            split(lo, k, 2)
            split(k, hi, 2)

    split(i0, len(hours), 1)
    return sorted(out, key=lambda c: c["month"])


def _monthly(df: pl.DataFrame, months: list[str]) -> dict:
    g = df.group_by(m=pl.col("end").dt.strftime("%Y-%m")).agg(ms=pl.col("ms_played").sum(), plays=pl.col("counted").sum())
    ms = {r["m"]: r["ms"] for r in g.iter_rows(named=True)}
    plays = {r["m"]: r["plays"] for r in g.iter_rows(named=True)}
    hours = [_h(ms.get(m, 0)) for m in months]
    onset = next((m for m, h in zip(months, hours) if h > 0), None)
    return {
        "months": months,
        "hours": hours,
        "plays": [plays.get(m, 0) for m in months],
        "onset": onset,
        "changepoints": changepoints(months, hours),
    }


def _devices(df: pl.DataFrame) -> dict[str, float]:
    d = df.with_columns(device=pl.when(pl.col("device") == "tv").then(pl.lit("other")).otherwise(pl.col("device")))
    g = d.group_by("device").agg(ms=pl.col("ms_played").sum())
    total = g["ms"].sum()
    return {r["device"]: _share(r["ms"], total) for r in g.sort("ms", descending=True).iter_rows(named=True)}


def skips_recorded_from(df: pl.DataFrame) -> str | None:
    """First month with any skipped play: before it the export leaves `skipped` false, not unknown."""
    skipped = df.filter(pl.col("skipped"))["end"]
    return skipped.min().strftime("%Y-%m") if skipped.len() else None


def _recorded(df: pl.DataFrame, skips_from: str | None) -> pl.DataFrame:
    """The plays of the months in which skips are recorded (none if they never are)."""
    if not skips_from:
        return df.clear()
    return df.filter(pl.col("end").dt.strftime("%Y-%m") >= skips_from)


def _skip_rate(part: pl.DataFrame, skips_from: str | None) -> float | None:
    """Share of skipped plays, over the months where skips are recorded only (None if none)."""
    rec = _recorded(part, skips_from)
    return _share(rec["skipped"].sum(), rec.height) if rec.height else None


def skips(df: pl.DataFrame) -> dict:
    """Skips of music plays: shuffle on against off, and the most-skipped tracks.

    `starts` are all plays, of any length (most skips come before 30 s), in the months where
    skips are recorded.
    """
    skips_from = skips_recorded_from(df)
    rec = _recorded(df, skips_from)

    def count(part: pl.DataFrame) -> dict:
        return {"starts": part.height, "skips": int(part["skipped"].sum())}

    shuffle = {}
    for key, part in [("all", rec)] + [(str(y), rec.filter(pl.col("year") == y)) for y in _years(rec)]:
        shuffle[key] = {
            "on": count(part.filter(pl.col("shuffle"))),
            "off": count(part.filter(~pl.col("shuffle"))),
        }

    g = (
        rec.group_by("track_uri", "year")
        .agg(
            name=pl.col("track").first(),
            artist=pl.col("artist").first(),
            starts=pl.len(),
            skips=pl.col("skipped").sum(),
        )
        .sort("track_uri", "year")
    )
    tracks: dict[str, dict] = {}
    for r in g.iter_rows(named=True):
        e = tracks.setdefault(r["track_uri"], {"name": r["name"], "artist": r["artist"], "starts": {}, "skips": {}})
        e["starts"][str(r["year"])] = r["starts"]
        e["skips"][str(r["year"])] = r["skips"]
    kept = [e for e in tracks.values() if sum(e["skips"].values()) >= MIN_SKIPS]
    kept.sort(key=lambda e: (-sum(e["skips"].values()), sum(e["starts"].values()), e["name"]))

    return {"from": skips_from, "shuffle": shuffle, "tracks": kept}


def _years(df: pl.DataFrame) -> list[int]:
    return sorted(df["year"].unique().to_list())


def up_to(df: pl.DataFrame, last_day: str) -> pl.DataFrame:
    """Every year's plays from 1 January to `last_day` ("MM-DD", local time)."""
    return df.filter(pl.col("end").dt.strftime("%m-%d") <= last_day)


def _rhythm_by_year(df: pl.DataFrame) -> dict[str, list[list[float]]]:
    return {k: v for k, v in _rhythm(df).items() if k != "all"}


# --- levels --------------------------------------------------------------------------------


def _music_totals(part: pl.DataFrame, year: int | None, first_of: dict, skips_from: str | None) -> dict:
    """Totals of one set of music plays: a year's (`year`), or the whole export's (None)."""
    cp = part.filter(pl.col("counted"))
    ms = part["ms_played"].sum()
    by_artist = part.group_by("artist").agg(ms=pl.col("ms_played").sum()).sort("ms", descending=True)
    artist_plays = cp.group_by("artist").len()["len"].to_list()
    new = [a for a in cp["artist"].unique().to_list() if first_of.get(a) == year] if year else []
    new_ms = part.filter(pl.col("artist").is_in(new))["ms_played"].sum() if new else 0
    return {
        "plays": cp.height,
        "hours": _h(ms),
        "tracks": cp["track_uri"].n_unique(),
        "artists": cp["artist"].n_unique(),
        "albums": cp.select(pl.struct("artist", "album")).n_unique(),
        "skip_rate": _skip_rate(part, skips_from),
        "shuffle_share": _share(part["shuffle"].sum(), part.height),
        "new_artists": len(new) if year else None,
        "new_artist_hours_share": _share(new_ms, ms) if year else None,
        "top10_artist_share": _share(by_artist["ms"].head(10).sum(), ms),
        "effective_artists": effective_number(by_artist["ms"].to_list()),
        "rarefied_artists": rarefied(artist_plays, RAREFY_N),
        "devices": _devices(part),
    }


def music(df: pl.DataFrame, months: list[str], last_day: str) -> dict:
    m = df.filter(pl.col("kind") == "music")
    c = m.filter(pl.col("counted"))
    first_year = c.group_by("artist").agg(first=pl.col("year").min())
    first_of = dict(first_year.iter_rows())
    skips_from = skips_recorded_from(m)

    totals = {"all": _music_totals(m, None, first_of, skips_from)}
    for y in _years(m):
        totals[str(y)] = _music_totals(m.filter(pl.col("year") == y), y, first_of, skips_from)

    sd = up_to(m, last_day)
    totals_to_date = {
        str(y): _music_totals(sd.filter(pl.col("year") == y), y, first_of, skips_from) for y in _years(sd)
    }

    plays_total = c.group_by("artist").len()
    keep_artists = set(plays_total.filter(pl.col("len") >= MIN_PLAYS)["artist"].to_list())
    art_year = _by_year(m.filter(pl.col("artist").is_in(keep_artists)), "artist")
    art_sd = _by_year(sd.filter(pl.col("artist").is_in(keep_artists)), "artist")
    art_span = _span(c, "artist")
    art_skip = dict(
        _recorded(m, skips_from).group_by("artist").agg(s=pl.col("skipped").mean()).iter_rows()
    )
    artists = [
        {
            "name": a,
            "hours": v["hours"],
            "plays": v["plays"],
            "hours_to_date": art_sd.get(a, {}).get("hours", {}),
            "first": art_span[a][0],
            "last": art_span[a][1],
            "years_active": art_span[a][2],
            "skip_rate": round(art_skip[a], 3) if a in art_skip else None,
        }
        for a, v in art_year.items()
    ]
    artists.sort(key=lambda e: -sum(e["hours"].values()))

    track_plays = c.group_by("track_uri").len()
    keep_tracks = set(track_plays.filter(pl.col("len") >= MIN_PLAYS)["track_uri"].to_list())
    names = dict(
        (r["track_uri"], (r["track"], r["artist"]))
        for r in m.select("track_uri", "track", "artist").unique("track_uri").iter_rows(named=True)
    )
    tr_year = _by_year(m.filter(pl.col("track_uri").is_in(keep_tracks)), "track_uri")
    tr_sd = _by_year(sd.filter(pl.col("track_uri").is_in(keep_tracks)), "track_uri")
    tr_span = _span(c, "track_uri")
    tracks = [
        {
            "name": names[u][0],
            "artist": names[u][1],
            "hours": v["hours"],
            "plays": v["plays"],
            "hours_to_date": tr_sd.get(u, {}).get("hours", {}),
            "first": tr_span[u][0],
            "last": tr_span[u][1],
        }
        for u, v in tr_year.items()
    ]
    tracks.sort(key=lambda e: -sum(e["plays"].values()))

    bursts = []
    for (uri,), g in c.sort("end").group_by(["track_uri"], maintain_order=True):
        n, start = max_in_window(g["end"].to_list(), BURST_DAYS)
        if n >= 5:
            bursts.append({"name": names[uri][0], "artist": names[uri][1], "plays": n, "month": start.strftime("%Y-%m")})
    bursts.sort(key=lambda b: (-b["plays"], b["month"]))

    return {
        "totals": totals,
        "totals_to_date": totals_to_date,
        "artists": artists,
        "tracks": tracks,
        "obsessions": bursts[:TOP_BURSTS],
        "skips": skips(m),
        "monthly": _monthly(m, months),
        "rhythm": _rhythm(m),
        "rhythm_to_date": _rhythm_by_year(sd),
    }


def _podcast_totals(part: pl.DataFrame) -> dict:
    cp = part.filter(pl.col("counted"))
    ms = part["ms_played"].sum()
    by_show = part.group_by("show").agg(ms=pl.col("ms_played").sum()).sort("ms", descending=True)
    return {
        "plays": cp.height,
        "hours": _h(ms),
        "shows": part["show"].n_unique(),
        "episodes": part["episode_uri"].n_unique(),
        "video_hours_share": _share(part.filter(pl.col("medium") == "video")["ms_played"].sum(), ms),
        "top_show_share": _share(by_show["ms"].head(1).sum(), ms),
        "effective_shows": effective_number(by_show["ms"].to_list()),
        "devices": _devices(part),
    }


def _show_months(df: pl.DataFrame) -> dict[str, dict[str, float]]:
    """{show: {month: hours}}, for the months with a counted play of that show."""
    g = (
        df.group_by("show", m=pl.col("end").dt.strftime("%Y-%m"))
        .agg(ms=pl.col("ms_played").sum(), plays=pl.col("counted").sum())
        .filter(pl.col("plays") > 0)
        .sort("show", "m")
    )
    out: dict[str, dict[str, float]] = {}
    for r in g.iter_rows(named=True):
        out.setdefault(r["show"], {})[r["m"]] = _h(r["ms"])
    return out


def podcasts(df: pl.DataFrame, months: list[str], last_day: str) -> dict:
    p = df.filter(pl.col("kind") == "podcast")
    sd = up_to(p, last_day)
    totals = {"all": _podcast_totals(p)}
    for y in _years(p):
        totals[str(y)] = _podcast_totals(p.filter(pl.col("year") == y))
    totals_to_date = {str(y): _podcast_totals(sd.filter(pl.col("year") == y)) for y in _years(sd)}

    show_ms = p.group_by("show").agg(ms=pl.col("ms_played").sum())
    keep = set(show_ms.filter(pl.col("ms") >= MIN_SHOW_HOURS * H)["show"].to_list())
    keep &= set(p.filter(pl.col("counted"))["show"].to_list())
    kept = p.filter(pl.col("show").is_in(keep))
    sh_year = _by_year(kept, "show")
    sh_sd = _by_year(sd.filter(pl.col("show").is_in(keep)), "show")
    sh_span = _span(kept.filter(pl.col("counted")), "show")
    sh_months = _show_months(kept)
    eps_year = kept.group_by("show", "year").agg(n=pl.col("episode_uri").n_unique())
    episodes: dict[str, dict] = {}
    for r in eps_year.iter_rows(named=True):
        episodes.setdefault(r["show"], {})[str(r["year"])] = r["n"]
    shows = [
        {
            "name": s,
            "hours": v["hours"],
            "hours_to_date": sh_sd.get(s, {}).get("hours", {}),
            "episodes": dict(sorted(episodes[s].items())),
            "first": sh_span[s][0],
            "last": sh_span[s][1],
            "months": sh_months[s],
        }
        for s, v in sh_year.items()
    ]
    shows.sort(key=lambda e: -sum(e["hours"].values()))

    return {
        "totals": totals,
        "totals_to_date": totals_to_date,
        "shows": shows,
        "monthly": _monthly(p, months),
        "rhythm": _rhythm(p),
        "rhythm_to_date": _rhythm_by_year(sd),
    }


# --- sessions (across levels) --------------------------------------------------------------


def session_table(df: pl.DataFrame) -> pl.DataFrame:
    """One row per session: music and podcast plays split where a gap exceeds SESSION_GAP_MINUTES.

    Columns: `year` (of the first play), `hour` (start hour, local), `minutes` (first start ->
    last end), `ms` (listening time), `type` (music / podcast / mixed), `start_reason`,
    `end_reason`. A session opened by a single song followed by a podcast reached from the
    queue counts as started by that podcast: `start_reason` is `queued` (Bruno's habit: queue
    a podcast behind a playlist, which then fills the remaining time).
    """
    p = df.filter(pl.col("kind").is_in(["music", "podcast"])).sort("start", maintain_order=True)
    gap = pl.col("start") - pl.col("end").shift(1).cum_max()
    p = p.with_columns(sid=(gap.is_null() | (gap > pl.duration(minutes=SESSION_GAP_MINUTES))).cum_sum())
    s = p.group_by("sid", maintain_order=True).agg(
        year=pl.col("year").first(),
        first=pl.col("start").first(),
        last=pl.col("end").max(),
        ms=pl.col("ms_played").sum(),
        n_music=(pl.col("kind") == "music").sum(),
        n_podcast=(pl.col("kind") == "podcast").sum(),
        kind_0=pl.col("kind").first(),
        kind_1=pl.col("kind").slice(1, 1).first(),
        reason_0=pl.col("reason_start").first(),
        reason_1=pl.col("reason_start").slice(1, 1).first(),
        end_reason=pl.col("reason_end").last(),
    )
    queued = (pl.col("kind_0") == "music") & (pl.col("kind_1") == "podcast") & pl.col("reason_1").is_in(QUEUED_FROM)
    return s.select(
        "year",
        hour=pl.col("first").dt.hour(),
        minutes=(pl.col("last") - pl.col("first")).dt.total_seconds() / 60,
        ms="ms",
        type=pl.when(pl.col("n_podcast") == 0)
        .then(pl.lit("music"))
        .when(pl.col("n_music") == 0)
        .then(pl.lit("podcast"))
        .otherwise(pl.lit("mixed")),
        start_reason=pl.when(queued).then(pl.lit("queued")).otherwise(pl.col("reason_0").fill_null("unknown")),
        end_reason=pl.col("end_reason").fill_null("unknown"),
    )


def _length_bin(minutes: float) -> int:
    return next((i for i, edge in enumerate(LENGTH_BINS) if minutes < edge), len(LENGTH_BINS))


def sessions(df: pl.DataFrame) -> dict:
    s = session_table(df)
    keys = ["all"] + [str(y) for y in _years(s)]
    acc = {k: {t: {"ms": 0, "minutes": [], "length": [0] * (len(LENGTH_BINS) + 1), "hour": [0] * 24,
                   "starts": {}, "ends": {}} for t in SESSION_TYPES} for k in keys}
    for r in s.iter_rows(named=True):
        for k in ("all", str(r["year"])):
            a = acc[k][r["type"]]
            a["ms"] += r["ms"]
            a["minutes"].append(r["minutes"])
            a["length"][_length_bin(r["minutes"])] += 1
            a["hour"][r["hour"]] += 1
            a["starts"][r["start_reason"]] = a["starts"].get(r["start_reason"], 0) + 1
            a["ends"][r["end_reason"]] = a["ends"].get(r["end_reason"], 0) + 1

    def ranked(d: dict) -> dict:
        return dict(sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))

    return {
        "gap_minutes": SESSION_GAP_MINUTES,
        "length_bins_minutes": LENGTH_BINS,
        "totals": {
            k: {
                t: {
                    "sessions": len(a["minutes"]),
                    "hours": _h(a["ms"]),
                    "median_minutes": round(statistics.median(a["minutes"]), 1) if a["minutes"] else None,
                }
                for t, a in acc[k].items()
            }
            for k in keys
        },
        "length": {k: {t: a["length"] for t, a in acc[k].items()} for k in keys},
        "start_hour": {k: {t: a["hour"] for t, a in acc[k].items()} for k in keys},
        "starts": {k: {t: ranked(a["starts"]) for t, a in acc[k].items()} for k in keys},
        "ends": {k: {t: ranked(a["ends"]) for t, a in acc[k].items()} for k in keys},
    }


def meta(df: pl.DataFrame) -> dict:
    first, last = df["end"].min(), df["end"].max()
    years = []
    for y in _years(df):
        part = df.filter(pl.col("year") == y)
        years.append(
            {
                "year": y,
                "era": "free" if y < PAID_FROM else "paid",
                "partial": y in (first.year, last.year),
                "months_active": part["end"].dt.month().n_unique(),
            }
        )
    return {
        "generated": date.today().isoformat(),
        "first_month": first.strftime("%Y-%m"),
        "last_month": last.strftime("%Y-%m"),
        "last_day_of_year": last.strftime("%m-%d"),
        "years": years,
        "paid_from": PAID_FROM,
        "skips_recorded_from": skips_recorded_from(df.filter(pl.col("kind") == "music")),
        "thresholds": {
            "counted_play_seconds": 30,
            "min_plays_published": MIN_PLAYS,
            "min_show_hours_published": MIN_SHOW_HOURS,
            "min_skips_published": MIN_SKIPS,
            "rarefy_plays": RAREFY_N,
            "obsession_window_days": BURST_DAYS,
            "session_gap_minutes": SESSION_GAP_MINUTES,
        },
    }


def build(df: pl.DataFrame) -> dict[str, dict]:
    mo = _months(df["end"].min().strftime("%Y-%m"), df["end"].max().strftime("%Y-%m"))
    last_day = df["end"].max().strftime("%m-%d")
    return {
        "meta": meta(df),
        "music": music(df, mo, last_day),
        "podcasts": podcasts(df, mo, last_day),
        "sessions": sessions(df),
    }


def write(df: pl.DataFrame, out: Path | None = None) -> list[Path]:
    out = Path(out) if out is not None else paths.site_data_dir()
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, data in build(df).items():
        p = out / f"{name}.json"
        p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        written.append(p)
    return written


# --- deltas (the page computes them in the browser; this mirrors it for checks) -------------


def delta(entities: list[dict], totals: dict, y1: int, y2: int, field: str = "hours") -> list[dict]:
    """Change in each entity's share of the year's listening, y1 -> y2, largest moves first.

    For a same-dates comparison pass the level's `totals_to_date` and `field="hours_to_date"`.
    """
    total = field.removesuffix("_to_date")
    t1, t2 = totals[str(y1)][total], totals[str(y2)][total]
    rows = []
    for e in entities:
        s1 = e[field].get(str(y1), 0) / t1 if t1 else 0
        s2 = e[field].get(str(y2), 0) / t2 if t2 else 0
        if s1 or s2:
            rows.append({"name": e["name"], "share_1": round(s1, 4), "share_2": round(s2, 4), "change": round(s2 - s1, 4)})
    return sorted(rows, key=lambda r: -abs(r["change"]))
