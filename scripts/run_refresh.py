#!/usr/bin/env python3
"""Run the complete bronze -> silver -> gold refresh locally."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from france_dashboard.refresh import RefreshError, run_refresh  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("data"), help="Directory containing bronze, silver, and gold.")
    parser.add_argument("--log-file", type=Path, help="JSONL log path; defaults to data/logs/refresh.jsonl.")
    parser.add_argument("--refresh", action="store_true", help="Download and archive a new copy of each source release.")
    args = parser.parse_args()

    try:
        result = run_refresh(data_root=args.data_root, refresh=args.refresh, log_path=args.log_file)
    except (RefreshError, OSError, ValueError) as error:
        print(f"Refresh failed: {error}", file=sys.stderr)
        return 1

    print(json.dumps({
        "fetched": result.fetched,
        "rows": result.rows,
        "indicators": result.indicators,
        "dataset_version": result.dataset_version,
        "built_at": result.built_at,
        "log_path": str(result.log_path),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
