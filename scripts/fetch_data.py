#!/usr/bin/env python3
"""Download source releases listed in the project's source registry."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from france_dashboard.fetch import fetch_all  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download a new archived copy of each source.")
    args = parser.parse_args()
    fetched, failed = fetch_all(refresh=args.refresh)
    print(f"Finished: {fetched} downloaded, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
