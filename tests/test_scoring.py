from __future__ import annotations

import unittest

from wheely_easy.scoring.profiles import score_wheelability, smoothstep


class ScoringTests(unittest.TestCase):
    def test_smoothstep_bounds_and_midpoint(self) -> None:
        self.assertEqual(smoothstep(0.0, 1.0, 2.0), 0.0)
        self.assertEqual(smoothstep(3.0, 1.0, 2.0), 1.0)
        self.assertEqual(smoothstep(1.5, 1.0, 2.0), 0.5)

    def test_composite_preserves_components(self) -> None:
        score = score_wheelability(
            width_m=1.5,
            longitudinal_grade_pct=6.0,
            width_zero_m=1.0,
            width_full_m=2.0,
            grade_full_pct=2.0,
            grade_zero_pct=10.0,
        )

        self.assertEqual(score.width_score, 0.5)
        self.assertEqual(score.grade_score, 0.5)
        self.assertEqual(score.composite_score, 0.25)
        self.assertEqual(score.status, "scored")

    def test_missing_is_unknown_by_default(self) -> None:
        score = score_wheelability(
            width_m=None,
            longitudinal_grade_pct=2.0,
            width_zero_m=1.0,
            width_full_m=2.0,
            grade_full_pct=2.0,
            grade_zero_pct=10.0,
        )

        self.assertIsNone(score.composite_score)
        self.assertEqual(score.status, "unknown")


if __name__ == "__main__":
    unittest.main()
