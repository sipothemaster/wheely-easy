from __future__ import annotations

import unittest

from wheely_easy.crossings.dropped_curbs import detect_dropped_curb_candidates
from wheely_easy.curbs.skeleton import extract_curb_segments
from wheely_easy.surface.raster import compute_z_range
from wheely_easy.validation.synthetic import make_straight_street_with_dropped_curb_gap


class SyntheticStreetTests(unittest.TestCase):
    def test_known_gap_survives_curb_pipeline(self) -> None:
        street = make_straight_street_with_dropped_curb_gap()
        grid = compute_z_range(street.points_xyz, resolution_m=0.10)
        segments = extract_curb_segments(
            grid,
            threshold_m=0.05,
            min_pixels=10,
            min_length_m=3.0,
        )
        candidates = detect_dropped_curb_candidates(
            segments,
            gap_min_m=1.5,
            gap_max_m=5.0,
            max_tangent_angle_deg=10.0,
            tangent_sample_points=5,
        )

        self.assertEqual(len(segments), 2)
        self.assertEqual(len(candidates), 1)
        centre = candidates[0].centre
        self.assertAlmostEqual(centre.x, street.expected_gap_centre_xy[0], delta=0.2)
        self.assertAlmostEqual(centre.y, street.expected_gap_centre_xy[1], delta=0.2)


if __name__ == "__main__":
    unittest.main()
