"""Command line: `python -m earprint <command>`.

summary      plays and hours by year and kind (printed, nothing written)
stats        write the site's JSON (default: ../bzame-site/data/earprint)
delta        biggest movers between two years (default: the last two)
make-sample  regenerate the synthetic export in sample-data/
"""

import argparse
from pathlib import Path

import polars as pl

from earprint import load, paths, sample, stats


def summary(folder: Path | None) -> None:
    df = load.load(folder)
    print(f"plays: {df.height}  (counted >= 30 s: {df['counted'].sum()})")
    by_kind = (
        df.group_by("kind", "medium")
        .agg(plays=pl.len(), hours=(pl.col("ms_played").sum() / 3.6e6).round(1))
        .sort("kind", "medium")
    )
    print(by_kind)
    music = df.filter(pl.col("kind") == "music")
    print(f"music: {music['track_uri'].n_unique()} tracks, {music['artist'].n_unique()} artists")
    by_year = df.pivot(on="kind", index="year", values="ms_played", aggregate_function="len").sort("year")
    print(by_year)


def delta(folder: Path | None, table: str, y1: int | None, y2: int | None, n: int) -> None:
    data = stats.build(load.load(folder))
    level, key = {"artists": ("music", "artists"), "tracks": ("music", "tracks"), "shows": ("podcasts", "shows")}[table]
    years = [y["year"] for y in data["meta"]["years"]]
    y1, y2 = y1 or years[-2], y2 or years[-1]
    # a year cut short by the export's end is compared over the same dates in both years
    same_dates = max(y1, y2) == years[-1]
    totals, field = ("totals_to_date", "hours_to_date") if same_dates else ("totals", "hours")
    until = f", 1 Jan to {data['meta']['last_day_of_year']} (MM-DD) in both" if same_dates else ""
    print(f"{table}: share of {level} hours, {y1} -> {y2}{until}")
    for r in stats.delta(data[level][key], data[level][totals], y1, y2, field)[:n]:
        print(f"  {r['change']:+.1%}  {r['share_1']:6.1%} -> {r['share_2']:6.1%}  {r['name']}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="earprint")
    sub = parser.add_subparsers(dest="command", required=True)
    data_help = f"export folder (default: ${paths.DATA_ENV} or ../earprint-data)"
    s = sub.add_parser("summary", help="plays and hours by year and kind")
    s.add_argument("--data", type=Path, help=data_help)
    st = sub.add_parser("stats", help="write the site's JSON")
    st.add_argument("--data", type=Path, help=data_help)
    st.add_argument("--out", type=Path, help=f"output folder (default: ${paths.SITE_DATA_ENV} or ../bzame-site/data/earprint)")
    d = sub.add_parser("delta", help="biggest movers between two years")
    d.add_argument("table", choices=["artists", "tracks", "shows"])
    d.add_argument("years", type=int, nargs="*", help="two years (default: the last two)")
    d.add_argument("-n", type=int, default=15)
    d.add_argument("--data", type=Path, help=data_help)
    m = sub.add_parser("make-sample", help="regenerate sample-data/")
    m.add_argument("--out", type=Path, default=paths.REPO_ROOT / "sample-data")
    args = parser.parse_args(argv)
    if args.command == "summary":
        summary(args.data)
    elif args.command == "stats":
        for p in stats.write(load.load(args.data), args.out):
            print(f"{p}  ({p.stat().st_size // 1024} KB)")
    elif args.command == "delta":
        y = args.years + [None] * (2 - len(args.years))
        delta(args.data, args.table, y[0], y[1], args.n)
    else:
        for p in sample.write(args.out):
            print(p)


if __name__ == "__main__":
    main()
