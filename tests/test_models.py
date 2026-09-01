from __future__ import annotations

import unittest

from wheely_easy.models import Coordinate2D, CurbSegment, DroppedCurbCandidate, SidewalkSample


class ModelTests(unittest.TestCase):
    def test_curb_length_uses_ordered_polyline_edges(self) -> None:
        segment = CurbSegment(
            segment_id="curb-1",
            coordinates=(
                Coordinate2D(0.0, 0.0),
                Coordinate2D(3.0, 0.0),
                Coordinate2D(3.0, 4.0),
            ),
        )

        self.assertEqual(segment.length_m, 7.0)

    def test_dropped_curb_candidate_exposes_gap_and_centre(self) -> None:
        candidate = DroppedCurbCandidate(
            candidate_id="drop-1",
            first_segment_id="curb-a",
            second_segment_id="curb-b",
            first_endpoint=Coordinate2D(0.0, 0.0),
            second_endpoint=Coordinate2D(0.0, 2.0),
            tangent_angle_deg=5.0,
            confidence=0.8,
        )

        self.assertEqual(candidate.gap_m, 2.0)
        self.assertEqual(candidate.centre, Coordinate2D(0.0, 1.0))

    def test_unknown_sidewalk_measurements_are_valid(self) -> None:
        sample = SidewalkSample(
            sample_id="sample-1",
            coordinate=Coordinate2D(1.0, 1.0),
            width_m=None,
            longitudinal_grade_pct=None,
            crossfall_pct=None,
            coverage=0.0,
        )

        self.assertIsNone(sample.width_m)

    def test_invalid_coverage_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "coverage"):
            SidewalkSample(
                sample_id="sample-2",
                coordinate=Coordinate2D(1.0, 1.0),
                width_m=1.5,
                longitudinal_grade_pct=2.0,
                crossfall_pct=1.0,
                coverage=1.1,
            )


if __name__ == "__main__":
    unittest.main()
