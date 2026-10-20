#!/usr/bin/env python3
"""Build the normalized indicator table from locally available source files."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from france_dashboard.pipeline import prepare_data  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-partial", action="store_true",
        help="Build incomplete local data without Camme, DREES barometer, or RSA (not for publishing).",
    )
    args = parser.parse_args()
    try:
        frame = prepare_data(
            require_camme=not args.allow_partial,
            require_drees=not args.allow_partial,
            require_rsa=not args.allow_partial,
        )
    except (FileNotFoundError, ValueError) as error:
        print(f"Unable to prepare data: {error}")
        return 1
    print(f"Prepared {len(frame):,} observations across {frame['indicator_id'].nunique()} indicators.")
    print("Gold output: data/gold/indicators.csv")
    print("Silver output: data/silver/observations.csv")
    print("Compatibility output: data/processed/indicators.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
