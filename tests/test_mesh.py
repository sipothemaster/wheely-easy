from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import trimesh

from wheely_easy.curbs.extract import extract_curbs_from_mesh
from wheely_easy.io.mesh import read_mesh


class MeshTests(unittest.TestCase):
    def _write_step_mesh(self, directory: str) -> Path:
        vertices = []
        faces = []
        for index in range(50):
            x0 = index * 0.1 + 0.01
            x1 = x0 + 0.08
            base = len(vertices)
            vertices.extend(
                [
                    (x0, 0.01, 0.0),
                    (x1, 0.01, 0.0),
                    (x0, 0.01, 0.1),
                    (x1, 0.01, 0.1),
                ]
            )
            faces.extend([(base, base + 1, base + 2), (base + 1, base + 3, base + 2)])
        mesh = trimesh.Trimesh(
            vertices=np.asarray(vertices),
            faces=np.asarray(faces),
            process=False,
        )
        path = Path(directory) / "step.obj"
        mesh.export(path)
        return path

    def test_mesh_metadata_and_geometry_are_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_step_mesh(directory)
            mesh = read_mesh(path)

        self.assertEqual(mesh.vertices.shape, (200, 3))
        self.assertEqual(mesh.faces.shape, (100, 3))
        self.assertAlmostEqual(mesh.bounds[2], 0.0)
        self.assertAlmostEqual(mesh.bounds[5], 0.1)

    def test_mesh_vertices_feed_the_same_curb_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self._write_step_mesh(directory)
            result = extract_curbs_from_mesh(
                path,
                resolution_m=0.1,
                min_height_range_m=0.05,
                min_component_pixels=10,
                min_segment_length_m=3.0,
            )

        self.assertEqual(result.accepted_point_count, 200)
        self.assertEqual(len(result.segments), 1)
        self.assertGreater(result.segments[0].length_m, 4.0)


if __name__ == "__main__":
    unittest.main()
