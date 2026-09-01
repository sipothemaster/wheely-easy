from __future__ import annotations

import unittest

from wheely_easy.crossings.dropped_curbs import detect_dropped_curb_candidates
from wheely_easy.models import Coordinate2D, CurbSegment


def _segment(segment_id: str, coordinates: list[tuple[float, float]]) -> CurbSegment:
    return CurbSegment(
        segment_id=segment_id,
        coordinates=tuple(Coordinate2D(x, y) for x, y in coordinates),
    )


class DroppedCurbTests(unittest.TestCase):
    def test_parallel_segments_with_valid_gap_are_detected(self) -> None:
        segments = (
            _segment("left", [(0, 0), (1, 0), (2, 0)]),
            _segment("right", [(4, 0), (5, 0), (6, 0)]),
        )

        candidates = detect_dropped_curb_candidates(
            segments,
            gap_min_m=1.5,
            gap_max_m=3.0,
            max_tangent_angle_deg=10.0,
            tangent_sample_points=2,
        )

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].gap_m, 2.0)
        self.assertEqual(candidates[0].centre, Coordinate2D(3.0, 0.0))

    def test_perpendicular_segments_are_rejected(self) -> None:
        segments = (
            _segment("horizontal", [(0, 0), (1, 0), (2, 0)]),
            _segment("vertical", [(4, 0), (4, 1), (4, 2)]),
        )

        candidates = detect_dropped_curb_candidates(
            segments,
            gap_min_m=1.5,
            gap_max_m=3.0,
            max_tangent_angle_deg=10.0,
            tangent_sample_points=2,
        )

        self.assertEqual(candidates, ())

    def test_more_than_one_neighbour_is_evaluated(self) -> None:
        segments = (
            _segment("source", [(0, 0), (1, 0), (2, 0)]),
            _segment("too-close", [(2.5, 0), (3.0, 0), (3.5, 0)]),
            _segment("valid", [(4.0, 0), (5.0, 0), (6.0, 0)]),
        )

        candidates = detect_dropped_curb_candidates(
            segments,
            gap_min_m=1.5,
            gap_max_m=3.0,
            max_tangent_angle_deg=10.0,
            endpoint_neighbour_count=8,
            tangent_sample_points=2,
        )

        pairs = {
            frozenset((candidate.first_segment_id, candidate.second_segment_id))
            for candidate in candidates
        }
        self.assertIn(frozenset(("source", "valid")), pairs)


if __name__ == "__main__":
    unittest.main()
