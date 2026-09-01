from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import laspy
import numpy as np

from wheely_easy.io.pointcloud import inspect_las, iter_las_xyz


class PointCloudTests(unittest.TestCase):
    def _write_las(self, directory: str) -> Path:
        header = laspy.LasHeader(point_format=3, version="1.2")
        header.scales = np.asarray([0.01, 0.01, 0.01])
        header.offsets = np.asarray([100.0, 200.0, 0.0])
        las = laspy.LasData(header)
        las.x = np.asarray([100.0, 101.0, 102.0, 103.0, 104.0])
        las.y = np.asarray([200.0, 200.0, 200.0, 200.0, 200.0])
        las.z = np.asarray([1.0, 2.0, 3.0, 4.0, 5.0])
        las.classification = np.asarray([1, 2, 2, 1, 2], dtype=np.uint8)
        path = Path(directory) / "synthetic.las"
        las.write(path)
        return path

    def test_metadata_does_not_load_point_records(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_las(directory)
            metadata = inspect_las(path)

        self.assertEqual(metadata.point_count, 5)
        self.assertIn("classification", metadata.dimensions)
        self.assertEqual(metadata.bounds[:2], (100.0, 200.0))

    def test_chunks_and_class_filter_are_respected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_las(directory)
            chunks = list(iter_las_xyz(path, chunk_size=2, class_ids=[2]))

        merged = np.vstack(chunks)
        np.testing.assert_allclose(merged[:, 0], [101.0, 102.0, 104.0])
        self.assertLessEqual(max(len(chunk) for chunk in chunks), 2)


if __name__ == "__main__":
    unittest.main()
