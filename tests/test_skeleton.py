from __future__ import annotations

import unittest

import numpy as np

from wheely_easy.curbs.skeleton import extract_ordered_paths, paths_to_curb_segments
from wheely_easy.surface.raster import RasterGrid


class SkeletonTests(unittest.TestCase):
    def test_straight_skeleton_has_true_ordered_endpoints(self) -> None:
        skeleton = np.zeros((5, 7), dtype=bool)
        skeleton[2, 1:6] = True

        paths = extract_ordered_paths(skeleton)

        self.assertEqual(len(paths), 1)
        self.assertEqual(paths[0].pixels[0], (2, 1))
        self.assertEqual(paths[0].pixels[-1], (2, 5))

    def test_branch_is_split_at_graph_junction(self) -> None:
        skeleton = np.zeros((7, 7), dtype=bool)
        skeleton[1:6, 3] = True
        skeleton[3, 1:6] = True

        paths = extract_ordered_paths(skeleton)

        self.assertGreaterEqual(len(paths), 4)
        degrees_at_centre = sum((3, 3) in path.pixels for path in paths)
        self.assertGreaterEqual(degrees_at_centre, 4)

    def test_world_conversion_preserves_polyline_length(self) -> None:
        skeleton = np.zeros((3, 5), dtype=bool)
        skeleton[1, 1:4] = True
        grid = RasterGrid(
            values=np.zeros((3, 5)),
            support_count=np.ones((3, 5), dtype=int),
            x_min=100.0,
            y_min=200.0,
            resolution_m=0.5,
        )

        segments = paths_to_curb_segments(extract_ordered_paths(skeleton), grid)

        self.assertEqual(len(segments), 1)
        self.assertAlmostEqual(segments[0].length_m, 1.0)


if __name__ == "__main__":
    unittest.main()
