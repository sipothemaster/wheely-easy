from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import laspy
import numpy as np

from wheely_easy.curbs.extract import extract_curbs_from_las_bounds
from wheely_easy.surface.tiling import Bounds2D


class CurbExtractionTests(unittest.TestCase):
    def _write_step_las(self, directory: str) -> Path:
        samples = []
        # Use cell centres so the fixture does not depend on binary rounding at
        # exact grid boundaries.
        for x in np.arange(50) * 0.1 + 0.05:
            for y in (0.01, 0.04):
                samples.append((x, y, 0.00))
                samples.append((x, y, 0.10))
        points = np.asarray(samples)
        header = laspy.LasHeader(point_format=3, version="1.2")
        header.scales = np.asarray([0.001, 0.001, 0.001])
        las = laspy.LasData(header)
        las.x, las.y, las.z = points[:, 0], points[:, 1], points[:, 2]
        path = Path(directory) / "step.las"
        las.write(path)
        return path

    def test_bounded_streaming_extraction_finds_straight_curb(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_step_las(directory)
            result = extract_curbs_from_las_bounds(
                path,
                Bounds2D(0.0, 0.0, 5.0, 0.2),
                resolution_m=0.1,
                min_height_range_m=0.05,
                min_component_pixels=10,
                min_segment_length_m=3.0,
                chunk_size=25,
            )

        self.assertEqual(result.accepted_point_count, 200)
        self.assertEqual(len(result.segments), 1)
        self.assertGreater(result.segments[0].length_m, 4.0)

    def test_cell_guard_rejects_unbounded_dense_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_step_las(directory)
            with self.assertRaisesRegex(ValueError, "smaller tiles"):
                extract_curbs_from_las_bounds(
                    path,
                    Bounds2D(0.0, 0.0, 100.0, 100.0),
                    resolution_m=0.1,
                    min_height_range_m=0.05,
                    min_component_pixels=10,
                    min_segment_length_m=3.0,
                    max_cells=100,
                )


if __name__ == "__main__":
    unittest.main()
