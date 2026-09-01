"""Run a public end-to-end Wheely Easy demonstration without private data."""

from __future__ import annotations

import argparse
from pathlib import Path

from wheely_easy.crossings.dropped_curbs import detect_dropped_curb_candidates
from wheely_easy.curbs.skeleton import extract_curb_segments
from wheely_easy.io.vector import (
    curb_segments_frame,
    dropped_curb_frames,
    sidewalk_samples_frame,
    write_geopackage,
)
from wheely_easy.models import SidewalkSample
from wheely_easy.scoring.profiles import score_wheelability
from wheely_easy.sidewalks.measure import detect_sidewalk_side, measure_segment_widths
from wheely_easy.surface.raster import compute_z_range
from wheely_easy.validation.synthetic import make_straight_street_with_dropped_curb_gap


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    street = make_straight_street_with_dropped_curb_gap()
    grid = compute_z_range(street.points_xyz, resolution_m=0.10)
    curbs = extract_curb_segments(
        grid,
        threshold_m=0.025,
        min_pixels=10,
        min_length_m=4.0,
    )
    dropped = detect_dropped_curb_candidates(
        curbs,
        gap_min_m=1.5,
        gap_max_m=5.0,
        max_tangent_angle_deg=10.0,
        endpoint_neighbour_count=1,
        tangent_sample_points=10,
    )

    sidewalk_samples = []
    scores = {}
    for curb in curbs:
        side = detect_sidewalk_side(
            curb,
            street.points_xyz,
            probe_offset_m=0.30,
            probe_radius_m=0.12,
            sample_spacing_m=1.0,
            min_coverage=0.60,
        )
        if side.side is None:
            continue
        widths = measure_segment_widths(
            curb,
            street.points_xyz,
            side=side.side,
            sample_spacing_m=1.0,
            strip_half_width_m=0.15,
            boundary_step_m=0.10,
            surface_radius_m=0.08,
            max_vertical_deviation_m=0.08,
            max_missing_samples=1,
            max_search_width_m=4.0,
        )
        for index, width in enumerate(widths):
            sample_id = f"sidewalk:{curb.segment_id}:{index}"
            sample = SidewalkSample(
                sample_id=sample_id,
                coordinate=width.curb_coordinate,
                width_m=width.width_m,
                longitudinal_grade_pct=street.longitudinal_grade_pct,
                crossfall_pct=0.0,
                coverage=width.coverage,
            )
            sidewalk_samples.append(sample)
            scores[sample_id] = score_wheelability(
                width_m=sample.width_m,
                longitudinal_grade_pct=sample.longitudinal_grade_pct,
                width_zero_m=1.0,
                width_full_m=2.0,
                grade_full_pct=2.0,
                grade_zero_pct=10.0,
            )

    print(f"Synthetic points: {len(street.points_xyz):,}")
    print(f"Curb segments: {len(curbs)}")
    print(f"Dropped-curb candidates: {len(dropped)}")
    print(f"Sidewalk samples: {len(sidewalk_samples)}")
    scored_count = sum(score.composite_score is not None for score in scores.values())
    print(f"Scored sidewalk samples: {scored_count}")

    if args.output is not None:
        candidate_frame, accepted_frame = dropped_curb_frames(dropped, crs="EPSG:32630")
        output = write_geopackage(
            args.output,
            {
                "curb_segments": curb_segments_frame(curbs, crs="EPSG:32630"),
                "dropped_curb_candidates": candidate_frame,
                "dropped_curbs": accepted_frame,
                "sidewalk_samples": sidewalk_samples_frame(
                    sidewalk_samples,
                    crs="EPSG:32630",
                    scores=scores,
                ),
            },
        )
        print(f"GeoPackage: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
