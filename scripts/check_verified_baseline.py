"""Check a private Wheely Easy GeoPackage against an accepted baseline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from wheely_easy.validation.baseline import (  # noqa: E402
    check_geopackage,
    summarise_geopackage,
)

DEFAULT_BASELINE = (
    ROOT
    / "tests"
    / "fixtures"
    / "verified"
    / "leica_mesh_inspection_2026-08-19.json"
)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--geopackage", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument(
        "--summarise-only",
        action="store_true",
        help="Print a privacy-safe summary without loading a baseline.",
    )
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    if args.summarise_only:
        print(json.dumps(summarise_geopackage(args.geopackage), indent=2))
        return 0

    mismatches = check_geopackage(args.geopackage, args.baseline)
    if mismatches:
        print("Verified baseline check failed:")
        for mismatch in mismatches:
            print(f"- {mismatch}")
        return 1
    print("Verified baseline check passed: all reviewed outputs match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
