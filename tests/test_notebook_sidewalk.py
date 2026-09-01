from __future__ import annotations

import unittest

import numpy as np

from wheely_easy.sidewalks.notebook import (
    _curb_segment,
    _detect_notebook_dropped_curbs,
    _estimate_width_strip,
    _local_normal_smooth,
)


class NotebookSidewalkTests(unittest.TestCase):
    def test_curb_segment_preserves_component_identity(self) -> None:
        segment = _curb_segment(
            7,
            np.asarray([[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]]),
        )

        self.assertEqual(segment.segment_id, "mesh-curb:0007")
        self.assertEqual(segment.length_m, 2.0)
        self.assertEqual(segment.length_method, "regionprops-coordinate-order-polyline")

    def test_mesh_notebook_dropped_curb_uses_gap_without_angle_filter(self) -> None:
        first = _curb_segment(
            1,
            np.asarray([[-4.0, 0.0], [-2.0, 0.0], [0.0, 0.0]]),
        )
        perpendicular = _curb_segment(
            2,
            np.asarray([[2.0, 0.0], [2.0, 2.0], [2.0, 4.0]]),
        )

        candidates = _detect_notebook_dropped_curbs(
            [first, perpendicular],
            gap_min_m=1.5,
            gap_max_m=5.0,
        )

        self.assertEqual(len(candidates), 1)
        self.assertIsNone(candidates[0].tangent_angle_deg)
        self.assertIsNone(candidates[0].confidence)

    def test_local_frame_matches_notebook_rotation(self) -> None:
        segment = np.asarray([[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]])

        normal, tangent = _local_normal_smooth(segment, 1, window=1)

        np.testing.assert_allclose(tangent, [1.0, 0.0])
        np.testing.assert_allclose(normal, [0.0, 1.0])

    def test_width_is_furthest_point_in_notebook_strip(self) -> None:
        points = np.asarray(
            [
                [0.0, 0.5, 0.0],
                [0.1, 2.0, 0.0],
                [0.4, 4.0, 0.0],
                [0.1, 3.0, 0.0],
            ]
        )

        width, boundary = _estimate_width_strip(
            np.asarray([0.0, 0.0]),
            np.asarray([1.0, 0.0]),
            np.asarray([0.0, 1.0]),
            1,
            points,
            maximum_width_m=5.0,
            strip_half_width_m=0.3,
        )

        self.assertEqual(width, 3.0)
        self.assertIsNotNone(boundary)
        self.assertEqual((boundary.x, boundary.y), (0.1, 3.0))


if __name__ == "__main__":
    unittest.main()
