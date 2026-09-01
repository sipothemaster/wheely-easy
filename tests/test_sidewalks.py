from __future__ import annotations

import unittest

import numpy as np

from wheely_easy.models import Coordinate2D, CurbSegment
from wheely_easy.sidewalks.measure import (
    detect_sidewalk_side,
    measure_local_slope,
    measure_segment_widths,
)


def _straight_curb() -> CurbSegment:
    return CurbSegment(
        segment_id="curb",
        coordinates=tuple(Coordinate2D(float(x), 0.0) for x in np.arange(0.0, 10.1, 0.5)),
    )


def _road_and_sidewalk_points() -> np.ndarray:
    points = []
    for x in np.arange(0.0, 10.01, 0.1):
        for y in np.arange(-1.0, -0.09, 0.1):
            points.append((x, y, 0.0))
        for y in np.arange(0.1, 2.01, 0.1):
            points.append((x, y, 0.1))
    return np.asarray(points)


class SidewalkTests(unittest.TestCase):
    def test_higher_side_is_detected_deterministically(self) -> None:
        result = detect_sidewalk_side(
            _straight_curb(),
            _road_and_sidewalk_points(),
            probe_offset_m=0.3,
            probe_radius_m=0.12,
            sample_spacing_m=1.0,
            min_coverage=0.8,
        )

        self.assertEqual(result.side, 1)
        self.assertAlmostEqual(result.median_height_difference_m or 0.0, 0.1)
        self.assertEqual(result.coverage, 1.0)

    def test_width_uses_contiguous_supported_surface(self) -> None:
        measurements = measure_segment_widths(
            _straight_curb(),
            _road_and_sidewalk_points(),
            side=1,
            sample_spacing_m=2.0,
            strip_half_width_m=0.15,
            boundary_step_m=0.1,
            surface_radius_m=0.08,
            max_vertical_deviation_m=0.05,
            max_missing_samples=1,
            max_search_width_m=4.0,
        )

        widths = [measurement.width_m for measurement in measurements]
        self.assertTrue(all(width is not None for width in widths))
        self.assertTrue(all(1.9 <= float(width) <= 2.1 for width in widths))
        self.assertTrue(all(not measurement.reached_search_limit for measurement in measurements))

    def test_local_plane_is_resolved_into_grade_and_crossfall(self) -> None:
        points = []
        for x in np.arange(-1.0, 1.01, 0.1):
            for y in np.arange(-1.0, 1.01, 0.1):
                points.append((x, y, 5.0 + 0.02 * x + 0.01 * y))

        result = measure_local_slope(
            np.asarray(points),
            Coordinate2D(0.0, 0.0),
            tangent_xy=(1.0, 0.0),
            sidewalk_normal_xy=(0.0, 1.0),
            radius_m=0.75,
            min_points=20,
        )

        self.assertIsNotNone(result)
        assert result is not None
        self.assertAlmostEqual(result.longitudinal_grade_pct, 2.0, places=6)
        self.assertAlmostEqual(result.crossfall_pct, 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
