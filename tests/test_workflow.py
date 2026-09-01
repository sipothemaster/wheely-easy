from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pyogrio

from wheely_easy.config import load_config
from wheely_easy.io.mesh import MeshData
from wheely_easy.io.pointcloud import PointCloudMetadata
from wheely_easy.models import Coordinate2D, CurbSegment, DroppedCurbCandidate
from wheely_easy.sidewalks.notebook import (
    NotebookSidewalkResult,
    NotebookSidewalkSample,
)
from wheely_easy.workflow import run_workflow

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def test_one_inspection_result_drives_all_output_layers(self) -> None:
        first = CurbSegment(
            "mesh-curb:0001",
            tuple(Coordinate2D(float(x), 0.0) for x in range(5)),
            measured_length_m=4.0,
        )
        second = CurbSegment(
            "mesh-curb:0002",
            tuple(Coordinate2D(float(x), 0.0) for x in range(7, 12)),
            measured_length_m=4.0,
        )
        dropped = DroppedCurbCandidate(
            candidate_id="mesh-drop:0001-0002",
            first_segment_id=first.segment_id,
            second_segment_id=second.segment_id,
            first_endpoint=first.coordinates[-1],
            second_endpoint=second.coordinates[0],
            tangent_angle_deg=None,
            confidence=None,
        )
        sample = NotebookSidewalkSample(
            sample_id="mesh-curb:0001:0000",
            segment_id=first.segment_id,
            curb_coordinate=Coordinate2D(1.0, 1.0),
            boundary_coordinate=Coordinate2D(1.0, 3.0),
            width_m=2.0,
            slope_pct=5.0,
            width_score=1.0,
            slope_score=0.5,
            wheelability_score=0.5,
        )
        analysis = NotebookSidewalkResult(
            samples=(sample,),
            source_point_count=10,
            slope_valid_point_count=9,
            slope_invalid_point_count=1,
            connected_component_count=3,
            component_over_10_pixels_count=2,
            valid_segment_count=2,
            rejected_near_edge_count=0,
            rejected_central_island_count=1,
            retained_segment_count=1,
            curb_segments=(first, second),
            dropped_curb_candidates=(dropped,),
            dropped_curb_eligible_segment_count=2,
        )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mesh_path = root / "private.obj"
            inspection_path = root / "private.las"
            mesh_path.write_bytes(b"private mesh fixture")
            inspection_path.write_bytes(b"private inspection fixture")
            mesh = MeshData(
                path=mesh_path,
                vertices=np.asarray(
                    [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0]]
                ),
                faces=np.asarray([[0, 1, 2]]),
            )
            metadata = PointCloudMetadata(
                path=inspection_path,
                point_count=10,
                bounds=(0.0, 0.0, 0.0, 10.0, 10.0, 1.0),
                crs=None,
                dimensions=("X", "Y", "Z", "intensity"),
            )
            config = load_config(ROOT / "configs" / "default.toml")
            config = replace(
                config,
                input=replace(
                    config.input,
                    mesh_path=mesh_path,
                    inspection_path=inspection_path,
                ),
                output=replace(config.output, directory=root / "output"),
            )
            with (
                patch("wheely_easy.workflow.read_mesh", return_value=mesh),
                patch("wheely_easy.workflow.inspect_las", return_value=metadata),
                patch("wheely_easy.workflow._analyze", return_value=analysis),
            ):
                result = run_workflow(config)

            layers = set(pyogrio.list_layers(result.geopackage_path)[:, 0])
            manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
            statuses = {stage["name"]: stage["status"] for stage in manifest["stages"]}

        self.assertEqual(result.curb_segment_count, 2)
        self.assertEqual(result.dropped_curb_count, 1)
        self.assertEqual(result.sidewalk_anchor_segment_count, 1)
        self.assertEqual(result.sidewalk_sample_count, 1)
        self.assertEqual(result.scored_sidewalk_sample_count, 1)
        self.assertEqual(
            layers,
            {
                "curb_segments",
                "dropped_curb_candidates",
                "dropped_curbs",
                "sidewalk_samples",
                "sidewalk_width_strips",
            },
        )
        self.assertTrue(all(status == "completed" for status in statuses.values()))
        self.assertNotIn("private.obj", json.dumps(manifest))
        self.assertNotIn("private.las", json.dumps(manifest))


if __name__ == "__main__":
    unittest.main()
