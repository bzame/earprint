"""Command line: `python -m earprint <command>`.

summary      plays and hours by year and kind (printed, nothing written)
make-sample  regenerate the synthetic export in sample-data/
"""

import argparse
from pathlib import Path

import polars as pl

from earprint import load, paths, sample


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
    by_year = (
        df.pivot(on="kind", index="year", values="ms_played", aggregate_function="len")
        .sort("year")
    )
    print(by_year)
    print(df.group_by("device").len().sort("len", descending=True))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="earprint")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("summary", help="plays and hours by year and kind")
    s.add_argument("--data", type=Path, help=f"export folder (default: ${paths.DATA_ENV} or ../earprint-data)")
    m = sub.add_parser("make-sample", help="regenerate sample-data/")
    m.add_argument("--out", type=Path, default=paths.REPO_ROOT / "sample-data")
    args = parser.parse_args(argv)
    if args.command == "summary":
        summary(args.data)
    else:
        for p in sample.write(args.out):
            print(p)


if __name__ == "__main__":
    main()
