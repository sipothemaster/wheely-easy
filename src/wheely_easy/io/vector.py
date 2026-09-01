"""GeoPackage conversion and canonical layer writing."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, Point

from wheely_easy.models import CurbSegment, DroppedCurbCandidate, SidewalkSample
from wheely_easy.network.build import NetworkBuildResult
from wheely_easy.scoring.profiles import WheelabilityScore
from wheely_easy.sidewalks.notebook import LeicaInspectionSample


def curb_segments_frame(
    segments: Sequence[CurbSegment], *, crs: str
) -> gpd.GeoDataFrame:
    records = [
        {
            "segment_id": segment.segment_id,
            "length_m": segment.length_m,
            "length_method": segment.length_method,
            "geometry": LineString([(point.x, point.y) for point in segment.coordinates]),
        }
        for segment in segments
    ]
    if not records:
        return gpd.GeoDataFrame(
            {"segment_id": [], "length_m": [], "length_method": []},
            geometry=gpd.GeoSeries([], crs=crs),
            crs=crs,
        )
    return gpd.GeoDataFrame(records, geometry="geometry", crs=crs)


def dropped_curb_frames(
    candidates: Sequence[DroppedCurbCandidate], *, crs: str
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    candidate_records = []
    accepted_records = []
    for candidate in candidates:
        candidate_records.append(
            {
                "candidate_id": candidate.candidate_id,
                "first_segment_id": candidate.first_segment_id,
                "second_segment_id": candidate.second_segment_id,
                "gap_m": candidate.gap_m,
                "tangent_angle_deg": candidate.tangent_angle_deg,
                "confidence": candidate.confidence,
                "geometry": LineString(
                    [
                        (candidate.first_endpoint.x, candidate.first_endpoint.y),
                        (candidate.second_endpoint.x, candidate.second_endpoint.y),
                    ]
                ),
            }
        )
        centre = candidate.centre
        accepted_records.append(
            {
                "candidate_id": candidate.candidate_id,
                "gap_m": candidate.gap_m,
                "confidence": candidate.confidence,
                "geometry": Point(centre.x, centre.y),
            }
        )
    if not candidate_records:
        candidates = gpd.GeoDataFrame(
            {
                "candidate_id": [],
                "first_segment_id": [],
                "second_segment_id": [],
                "gap_m": [],
                "tangent_angle_deg": [],
                "confidence": [],
            },
            geometry=gpd.GeoSeries([], crs=crs),
            crs=crs,
        )
        accepted = gpd.GeoDataFrame(
            {"candidate_id": [], "gap_m": [], "confidence": []},
            geometry=gpd.GeoSeries([], crs=crs),
            crs=crs,
        )
        return candidates, accepted
    return (
        gpd.GeoDataFrame(candidate_records, geometry="geometry", crs=crs),
        gpd.GeoDataFrame(accepted_records, geometry="geometry", crs=crs),
    )


def sidewalk_samples_frame(
    samples: Sequence[SidewalkSample],
    *,
    crs: str,
    scores: Mapping[str, WheelabilityScore] | None = None,
) -> gpd.GeoDataFrame:
    records = []
    for sample in samples:
        score = None if scores is None else scores.get(sample.sample_id)
        records.append(
            {
            "sample_id": sample.sample_id,
            "width_m": sample.width_m,
            "longitudinal_grade_pct": sample.longitudinal_grade_pct,
            "crossfall_pct": sample.crossfall_pct,
            "coverage": sample.coverage,
            "width_score": None if score is None else score.width_score,
            "grade_score": None if score is None else score.grade_score,
            "composite_score": None if score is None else score.composite_score,
            "score_status": None if score is None else score.status,
            "geometry": Point(sample.coordinate.x, sample.coordinate.y),
            }
        )
    return gpd.GeoDataFrame(records, geometry="geometry", crs=crs)


def notebook_sidewalk_frames(
    samples: Sequence[LeicaInspectionSample],
    *,
    crs: str,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Convert the notebook curb samples and width strips to explicit layers."""

    sample_records = []
    strip_records = []
    for sample in samples:
        sample_records.append(
            {
                "sample_id": sample.sample_id,
                "segment_id": sample.segment_id,
                "width_m": sample.width_m,
                "slope_pct": sample.slope_pct,
                "width_score": sample.width_score,
                "slope_score": sample.slope_score,
                "wheelability_score": sample.wheelability_score,
                "geometry": Point(
                    sample.curb_coordinate.x,
                    sample.curb_coordinate.y,
                ),
            }
        )
        if sample.boundary_coordinate is not None:
            strip_records.append(
                {
                    "sample_id": sample.sample_id,
                    "segment_id": sample.segment_id,
                    "width_m": sample.width_m,
                    "geometry": LineString(
                        [
                            (sample.curb_coordinate.x, sample.curb_coordinate.y),
                            (
                                sample.boundary_coordinate.x,
                                sample.boundary_coordinate.y,
                            ),
                        ]
                    ),
                }
            )
    if sample_records:
        sample_frame = gpd.GeoDataFrame(sample_records, geometry="geometry", crs=crs)
    else:
        sample_frame = gpd.GeoDataFrame(
            {
                "sample_id": [],
                "segment_id": [],
                "width_m": [],
                "slope_pct": [],
                "width_score": [],
                "slope_score": [],
                "wheelability_score": [],
            },
            geometry=gpd.GeoSeries([], crs=crs),
            crs=crs,
        )
    if strip_records:
        strip_frame = gpd.GeoDataFrame(strip_records, geometry="geometry", crs=crs)
    else:
        strip_frame = gpd.GeoDataFrame(
            {"sample_id": [], "segment_id": [], "width_m": []},
            geometry=gpd.GeoSeries([], crs=crs),
            crs=crs,
        )
    return sample_frame, strip_frame


def network_frames(
    result: NetworkBuildResult, *, crs: str
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    node_records = [
        {
            "node_id": node_id,
            "geometry": Point(attributes["x"], attributes["y"]),
        }
        for node_id, attributes in result.graph.nodes(data=True)
    ]
    edge_records = []
    for source, target, key, attributes in result.graph.edges(keys=True, data=True):
        record = {
            name: value
            for name, value in attributes.items()
            if name != "coordinates"
        }
        record.update(
            {
                "source_node_id": source,
                "target_node_id": target,
                "edge_key": key,
                "geometry": LineString(attributes["coordinates"]),
            }
        )
        edge_records.append(record)
    return (
        gpd.GeoDataFrame(node_records, geometry="geometry", crs=crs),
        gpd.GeoDataFrame(edge_records, geometry="geometry", crs=crs),
    )


def write_geopackage(
    path: str | Path,
    layers: Mapping[str, gpd.GeoDataFrame],
    *,
    overwrite: bool = False,
    write_empty_layers: bool = False,
) -> Path:
    """Write canonical layers without silently replacing a prior run.

    Empty layers are skipped by default. A workflow run can preserve them to
    distinguish a valid zero-detection result from a missing processing stage.
    """

    output = Path(path).expanduser().resolve()
    if output.exists() and not overwrite:
        raise FileExistsError(f"GeoPackage already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    written = 0
    for layer_name, frame in layers.items():
        if frame.empty and not write_empty_layers:
            continue
        frame.to_file(
            output,
            layer=layer_name,
            driver="GPKG",
            engine="pyogrio",
            mode="w" if written == 0 else "a",
            index=False,
        )
        written += 1
    if written == 0:
        raise ValueError("at least one non-empty GeoPackage layer is required")
    return output
