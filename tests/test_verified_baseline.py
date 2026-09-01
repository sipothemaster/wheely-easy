from __future__ import annotations

import os
import unittest
from copy import deepcopy
from pathlib import Path

from wheely_easy.validation.baseline import (
    check_geopackage,
    compare_summaries,
    load_baseline,
)

ROOT = Path(__file__).resolve().parents[1]
BASELINE = (
    ROOT
    / "tests"
    / "fixtures"
    / "verified"
    / "leica_mesh_inspection_2026-08-19.json"
)


class VerifiedBaselineTests(unittest.TestCase):
    def test_baseline_is_privacy_safe_and_manually_accepted(self) -> None:
        baseline = load_baseline(BASELINE)

        self.assertEqual(baseline["manual_review"]["status"], "accepted")
        self.assertFalse(baseline["privacy"]["contains_coordinates"])
        self.assertFalse(baseline["privacy"]["contains_source_paths"])
        self.assertNotIn(":\\", BASELINE.read_text(encoding="utf-8"))

    def test_comparison_detects_output_drift(self) -> None:
        baseline = load_baseline(BASELINE)
        changed = deepcopy(baseline["expected"])
        changed["feature_counts"]["curb_segments"] += 1

        mismatches = compare_summaries(baseline["expected"], changed)

        self.assertEqual(len(mismatches), 1)
        self.assertIn("curb_segments", mismatches[0])

    def test_private_verified_sample_when_available(self) -> None:
        geopackage = os.environ.get("WHEELY_EASY_VERIFIED_GPKG")
        if not geopackage:
            self.skipTest("WHEELY_EASY_VERIFIED_GPKG is not set")

        self.assertEqual(check_geopackage(geopackage, BASELINE), [])


if __name__ == "__main__":
    unittest.main()
