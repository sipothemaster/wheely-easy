from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pyogrio

from wheely_easy.io.vector import (
    curb_segments_frame,
    dropped_curb_frames,
    notebook_sidewalk_frames,
    sidewalk_samples_frame,
    write_geopackage,
)
from wheely_easy.models import (
    Coordinate2D,
    CurbSegment,
    DroppedCurbCandidate,
    SidewalkSample,
)
from wheely_easy.scoring.profiles import score_wheelability
from wheely_easy.sidewalks.notebook import NotebookSidewalkSample


class VectorOutputTests(unittest.TestCase):
    def test_notebook_sidewalk_samples_and_width_strips_are_explicit(self) -> None:
        sample = NotebookSidewalkSample(
            sample_id="sample-1",
            segment_id="segment-1",
            curb_coordinate=Coordinate2D(0.0, 0.0),
            boundary_coordinate=Coordinate2D(0.0, 2.0),
            width_m=2.0,
            slope_pct=5.0,
            width_score=1.0,
            slope_score=0.5,
            wheelability_score=0.5,
        )

        samples, strips = notebook_sidewalk_frames((sample,), crs="EPSG:32630")

        self.assertEqual(samples.loc[0, "slope_pct"], 5.0)
        self.assertEqual(samples.loc[0, "wheelability_score"], 0.5)
        self.assertAlmostEqual(strips.geometry.iloc[0].length, 2.0)

    def test_empty_curb_and_dropped_frames_preserve_geometry_schema(self) -> None:
        curbs = curb_segments_frame((), crs="EPSG:32630")
        candidates, accepted = dropped_curb_frames((), crs="EPSG:32630")

        self.assertTrue(curbs.empty)
        self.assertTrue(candidates.empty)
        self.assertTrue(accepted.empty)
        self.assertEqual(curbs.geometry.name, "geometry")
        self.assertEqual(candidates.geometry.name, "geometry")
        self.assertEqual(accepted.geometry.name, "geometry")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.gpkg"
            write_geopackage(
                path,
                {
                    "curb_segments": curbs,
                    "dropped_curb_candidates": candidates,
                    "dropped_curbs": accepted,
                },
                write_empty_layers=True,
            )
            layers = set(pyogrio.list_layers(path)[:, 0])

        self.assertEqual(
            layers,
            {"curb_segments", "dropped_curb_candidates", "dropped_curbs"},
        )

    def test_canonical_layers_are_written_to_one_geopackage(self) -> None:
        segment = CurbSegment(
            "curb-a",
            (Coordinate2D(0.0, 0.0), Coordinate2D(2.0, 0.0)),
        )
        candidate = DroppedCurbCandidate(
            "drop-a",
            "curb-a",
            "curb-b",
            Coordinate2D(2.0, 0.0),
            Coordinate2D(4.0, 0.0),
            tangent_angle_deg=0.0,
            confidence=0.9,
        )
        sample = SidewalkSample(
            sample_id="sidewalk-a",
            coordinate=Coordinate2D(1.0, 1.0),
            width_m=1.5,
            longitudinal_grade_pct=2.0,
            crossfall_pct=1.0,
            coverage=0.9,
        )
        score = score_wheelability(
            width_m=sample.width_m,
            longitudinal_grade_pct=sample.longitudinal_grade_pct,
            width_zero_m=1.0,
            width_full_m=2.0,
            grade_full_pct=2.0,
            grade_zero_pct=10.0,
        )
        candidate_frame, accepted_frame = dropped_curb_frames(
            (candidate,), crs="EPSG:32630"
        )
        sidewalk_frame = sidewalk_samples_frame(
            (sample,),
            crs="EPSG:32630",
            scores={sample.sample_id: score},
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.gpkg"
            write_geopackage(
                path,
                {
                    "curb_segments": curb_segments_frame((segment,), crs="EPSG:32630"),
                    "dropped_curb_candidates": candidate_frame,
                    "dropped_curbs": accepted_frame,
                    "sidewalk_samples": sidewalk_frame,
                },
            )
            layers = set(pyogrio.list_layers(path)[:, 0])

        self.assertEqual(
            layers,
            {
                "curb_segments",
                "dropped_curb_candidates",
                "dropped_curbs",
                "sidewalk_samples",
            },
        )
        self.assertEqual(sidewalk_frame.loc[0, "composite_score"], 0.5)

    def test_existing_output_is_not_replaced_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.gpkg"
            path.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                write_geopackage(path, {})


if __name__ == "__main__":
    unittest.main()
