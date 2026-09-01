"""Curb filtering and curb-anchored measurements from ``mesh_test.ipynb``.

The legacy module path is retained for compatibility. The active workflow calls
it through :mod:`wheely_easy.inspection`. Its extracted segments are curb
segments, not independently extracted sidewalk geometry.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

import laspy
import numpy as np
from numpy.typing import NDArray
from scipy.spatial import cKDTree
from skimage.measure import label, regionprops
from skimage.morphology import dilation, skeletonize

from wheely_easy.models import Coordinate2D, CurbSegment, DroppedCurbCandidate
from wheely_easy.scoring.profiles import smoothstep

FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class LeicaInspectionSample:
    """One width/slope sample produced by the notebook method."""

    sample_id: str
    segment_id: str
    curb_coordinate: Coordinate2D
    boundary_coordinate: Coordinate2D | None
    width_m: float | None
    slope_pct: float | None
    width_score: float | None
    slope_score: float | None
    wheelability_score: float | None


@dataclass(frozen=True, slots=True)
class LeicaInspectionResult:
    samples: tuple[LeicaInspectionSample, ...]
    source_point_count: int
    slope_valid_point_count: int
    slope_invalid_point_count: int
    connected_component_count: int
    component_over_10_pixels_count: int
    valid_segment_count: int
    rejected_near_edge_count: int
    rejected_central_island_count: int
    retained_segment_count: int
    curb_segments: tuple[CurbSegment, ...] = ()
    dropped_curb_candidates: tuple[DroppedCurbCandidate, ...] = ()
    dropped_curb_eligible_segment_count: int = 0


# Compatibility names retained for the pre-schema-2 Python API.
NotebookSidewalkSample = LeicaInspectionSample
NotebookSidewalkResult = LeicaInspectionResult


def _local_normal_smooth(
    segment_xy: FloatArray,
    index: int,
    *,
    window: int = 10,
) -> tuple[FloatArray, FloatArray]:
    count = len(segment_xy)
    first = segment_xy[max(0, index - window)]
    last = segment_xy[min(count - 1, index + window)]
    dx, dy = last - first
    magnitude = float(np.sqrt(dx * dx + dy * dy) + 1e-12)
    tangent = np.asarray([dx / magnitude, dy / magnitude])
    normal = np.asarray([-tangent[1], tangent[0]])
    return normal, tangent


def _sample_local_z(
    tree: cKDTree,
    points_xyz: FloatArray,
    coordinate_xy: FloatArray,
    *,
    radius_m: float = 0.15,
) -> float:
    indices = tree.query_ball_point(coordinate_xy, r=radius_m)
    if not indices:
        _, nearest = tree.query(coordinate_xy, k=1)
        return float(points_xyz[int(nearest), 2])
    return float(np.median(points_xyz[np.asarray(indices), 2]))


def _segment_pixels_to_world(
    coordinates: NDArray[np.int64],
    *,
    mask_shape: tuple[int, int],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
) -> FloatArray:
    xs = coordinates[:, 0]
    ys = coordinates[:, 1]
    x_coordinates = x_min + (x_max - x_min) * (xs / mask_shape[0])
    y_coordinates = y_min + (y_max - y_min) * (ys / mask_shape[1])
    return np.column_stack((x_coordinates, y_coordinates))


def _segment_length(segment_xy: FloatArray) -> float:
    return float(np.sqrt(np.sum(np.diff(segment_xy, axis=0) ** 2, axis=1)).sum())


def _bbox_diagonal(segment_xy: FloatArray) -> float:
    return float(
        np.hypot(
            segment_xy[:, 0].max() - segment_xy[:, 0].min(),
            segment_xy[:, 1].max() - segment_xy[:, 1].min(),
        )
    )


def _curb_segment(component_number: int, segment_xy: FloatArray) -> CurbSegment:
    return CurbSegment(
        segment_id=f"mesh-curb:{component_number:04d}",
        coordinates=tuple(
            Coordinate2D(float(coordinate[0]), float(coordinate[1]))
            for coordinate in segment_xy
        ),
        measured_length_m=_segment_length(segment_xy),
        length_method="regionprops-coordinate-order-polyline",
    )


def _detect_notebook_dropped_curbs(
    segments: list[CurbSegment],
    *,
    gap_min_m: float = 1.5,
    gap_max_m: float = 5.0,
) -> tuple[DroppedCurbCandidate, ...]:
    """Reproduce ``mesh_test.ipynb`` cells 65-66 without adding angle filtering."""

    if len(segments) < 2:
        return ()
    endpoints: list[Coordinate2D] = []
    segment_ids: list[str] = []
    for segment in segments:
        endpoints.extend((segment.coordinates[0], segment.coordinates[-1]))
        segment_ids.extend((segment.segment_id, segment.segment_id))

    coordinates = np.asarray([(point.x, point.y) for point in endpoints])
    tree = cKDTree(coordinates)
    candidates: list[DroppedCurbCandidate] = []
    for first_index, coordinate in enumerate(coordinates):
        distances, indices = tree.query(coordinate, k=2)
        gap_m = float(distances[1])
        second_index = int(indices[1])
        if not np.isfinite(gap_m) or second_index >= len(endpoints):
            continue
        if segment_ids[second_index] == segment_ids[first_index]:
            continue
        if not gap_min_m <= gap_m <= gap_max_m or first_index >= second_index:
            continue
        candidates.append(
            DroppedCurbCandidate(
                candidate_id=f"mesh-drop:{first_index:04d}-{second_index:04d}",
                first_segment_id=segment_ids[first_index],
                second_segment_id=segment_ids[second_index],
                first_endpoint=endpoints[first_index],
                second_endpoint=endpoints[second_index],
                tangent_angle_deg=None,
                confidence=None,
            )
        )
    return tuple(candidates)


def _probe_invalidity(
    segment_xy: FloatArray,
    tree: cKDTree,
    *,
    sample_gap: int = 5,
    window: int = 10,
    probe_distance_m: float = 1.0,
    probe_radius_m: float = 0.2,
) -> FloatArray:
    invalid = []
    for index in range(0, len(segment_xy), sample_gap):
        normal, _ = _local_normal_smooth(segment_xy, index, window=window)
        curb = segment_xy[index]
        left = tree.query_ball_point(curb + probe_distance_m * normal, r=probe_radius_m)
        right = tree.query_ball_point(curb - probe_distance_m * normal, r=probe_radius_m)
        invalid.append(not left or not right)
    return np.asarray(invalid, dtype=bool)


def _central_island_mask(
    segment_xy: FloatArray,
    tree: cKDTree,
    *,
    sample_gap: int = 5,
    window: int = 10,
    probe_distance_m: float = 10.0,
    probe_radius_m: float = 0.2,
) -> FloatArray:
    central = []
    for index in range(0, len(segment_xy), sample_gap):
        normal, _ = _local_normal_smooth(segment_xy, index, window=window)
        curb = segment_xy[index]
        left = tree.query_ball_point(curb + probe_distance_m * normal, r=probe_radius_m)
        right = tree.query_ball_point(curb - probe_distance_m * normal, r=probe_radius_m)
        central.append(bool(left) and bool(right))
    return np.asarray(central, dtype=bool)


def _decide_sidewalk_side(
    segment_xy: FloatArray,
    tree: cKDTree,
    points_xyz: FloatArray,
    rng: random.Random,
    *,
    sample_count: int = 15,
    probe_distance_m: float = 0.3,
    window: int = 10,
) -> int:
    indices = rng.sample(range(len(segment_xy)), min(sample_count, len(segment_xy)))
    votes = []
    for index in indices:
        normal, _ = _local_normal_smooth(segment_xy, index, window=window)
        curb = segment_xy[index]
        plus_z = _sample_local_z(
            tree,
            points_xyz,
            curb + normal * probe_distance_m,
        )
        minus_z = _sample_local_z(
            tree,
            points_xyz,
            curb - normal * probe_distance_m,
        )
        votes.append(1 if plus_z >= minus_z else -1)
    return 1 if sum(votes) >= 0 else -1


def _estimate_width_strip(
    curb_xy: FloatArray,
    tangent_xy: FloatArray,
    normal_xy: FloatArray,
    side: int,
    points_xyz: FloatArray,
    *,
    maximum_width_m: float = 10.0,
    strip_half_width_m: float = 0.3,
) -> tuple[float | None, Coordinate2D | None]:
    direction = normal_xy * side
    vectors = points_xyz[:, :2] - curb_xy
    distance = vectors @ direction
    lateral = vectors @ tangent_xy
    mask = (
        (distance > 0)
        & (distance < maximum_width_m)
        & (np.abs(lateral) < strip_half_width_m)
    )
    if not np.any(mask):
        return None, None
    accepted_distances = distance[mask]
    accepted_points = points_xyz[mask]
    maximum_index = int(np.argmax(accepted_distances))
    boundary = accepted_points[maximum_index, :2]
    return (
        float(accepted_distances[maximum_index]),
        Coordinate2D(float(boundary[0]), float(boundary[1])),
    )


def analyze_leica_gridded_inspection(
    path: str | Path,
    *,
    slope_attribute: str = "intensity",
    slope_invalid_values: tuple[float, ...] = (65_534.0,),
    curb_slope_threshold_pct: float = 40.0,
    resolution_m: float = 0.10,
    dilation_size_pixels: int = 2,
    component_pixel_threshold: int = 10,
    minimum_curb_length_m: float = 3.0,
    minimum_endpoint_separation_m: float = 1.0,
    dropped_curb_minimum_bbox_m: float = 3.0,
    dropped_curb_gap_min_m: float = 1.5,
    dropped_curb_gap_max_m: float = 5.0,
    sample_gap_coordinates: int = 5,
    local_window_points: int = 10,
    near_probe_distance_m: float = 1.0,
    long_probe_distance_m: float = 10.0,
    probe_radius_m: float = 0.2,
    rejection_ratio: float = 0.4,
    side_vote_samples: int = 15,
    side_probe_distance_m: float = 0.3,
    maximum_width_m: float = 10.0,
    strip_half_width_m: float = 0.3,
    slope_radius_m: float = 0.2,
    width_zero_score_m: float = 1.0,
    width_full_score_m: float = 2.0,
    slope_full_score_pct: float = 2.0,
    slope_zero_score_pct: float = 10.0,
    random_seed: int = 0,
) -> LeicaInspectionResult:
    """Execute the notebook curb, dropped-curb, and measurement cells literally.

    The only data-cleaning rule not present in the notebook is replacement of
    explicitly configured Leica sentinel values with NaN. Such points remain
    available as XYZ surface support but are excluded from slope statistics.
    """

    las_path = Path(path).expanduser().resolve()
    las = laspy.read(las_path)
    dimension_names = tuple(str(name) for name in las.point_format.dimension_names)
    if slope_attribute not in dimension_names:
        raise ValueError(f"LAS has no slope attribute {slope_attribute!r}: {las_path}")

    x = np.asarray(las.x, dtype=np.float64)
    y = np.asarray(las.y, dtype=np.float64)
    z = np.asarray(las.z, dtype=np.float64)
    slope = np.asarray(getattr(las, slope_attribute), dtype=np.float64)
    points_xyz = np.column_stack((x, y, z))
    invalid_slope = np.isin(slope, np.asarray(slope_invalid_values, dtype=np.float64))
    valid_slope = ~invalid_slope & np.isfinite(slope)

    curb_mask = valid_slope & (slope > curb_slope_threshold_pct)
    curb_x = x[curb_mask]
    curb_y = y[curb_mask]
    if len(curb_x) == 0:
        raise ValueError("surface LAS contains no valid slope values above the curb threshold")

    x_min, x_max = float(curb_x.min()), float(curb_x.max())
    y_min, y_max = float(curb_y.min()), float(curb_y.max())
    nx = int((x_max - x_min) / resolution_m) + 1
    ny = int((y_max - y_min) / resolution_m) + 1
    mask = np.zeros((nx, ny), dtype=np.uint8)
    ix = ((curb_x - x_min) / resolution_m).astype(int)
    iy = ((curb_y - y_min) / resolution_m).astype(int)
    mask[ix, iy] = 1
    thick_mask = dilation(
        mask,
        footprint=np.ones((dilation_size_pixels, dilation_size_pixels), dtype=bool),
    )
    skeleton = skeletonize(thick_mask)
    regions = regionprops(label(skeleton, connectivity=2))
    components = [
        region.coords
        for region in regions
        if len(region.coords) > component_pixel_threshold
    ]

    component_segments: list[tuple[int, FloatArray]] = []
    valid_segments: list[tuple[int, FloatArray]] = []
    for component_number, coordinates in enumerate(components):
        segment_xy = _segment_pixels_to_world(
            coordinates,
            mask_shape=thick_mask.shape,
            x_min=x_min,
            x_max=x_max,
            y_min=y_min,
            y_max=y_max,
        )
        component_segments.append((component_number, segment_xy))
        if _segment_length(segment_xy) < minimum_curb_length_m:
            continue
        if (
            float(np.linalg.norm(segment_xy[0] - segment_xy[-1]))
            < minimum_endpoint_separation_m
        ):
            continue
        valid_segments.append((component_number, segment_xy))

    curb_segments = tuple(
        _curb_segment(component_number, segment_xy)
        for component_number, segment_xy in valid_segments
    )
    dropped_curb_segments = [
        _curb_segment(component_number, segment_xy)
        for component_number, segment_xy in component_segments
        if _bbox_diagonal(segment_xy) >= dropped_curb_minimum_bbox_m
    ]
    dropped_curb_candidates = _detect_notebook_dropped_curbs(
        dropped_curb_segments,
        gap_min_m=dropped_curb_gap_min_m,
        gap_max_m=dropped_curb_gap_max_m,
    )

    tree = cKDTree(points_xyz[:, :2])
    rng = random.Random(random_seed)
    rejected_near_edge = 0
    rejected_central_island = 0
    retained_segments = 0
    samples: list[LeicaInspectionSample] = []

    for component_number, segment_xy in valid_segments:
        invalid = _probe_invalidity(
            segment_xy,
            tree,
            sample_gap=sample_gap_coordinates,
            window=local_window_points,
            probe_distance_m=near_probe_distance_m,
            probe_radius_m=probe_radius_m,
        )
        if float(np.mean(invalid)) > rejection_ratio:
            rejected_near_edge += 1
            continue

        central = _central_island_mask(
            segment_xy,
            tree,
            sample_gap=sample_gap_coordinates,
            window=local_window_points,
            probe_distance_m=long_probe_distance_m,
            probe_radius_m=probe_radius_m,
        )
        if float(np.mean(central)) > rejection_ratio:
            rejected_central_island += 1
            continue

        side = _decide_sidewalk_side(
            segment_xy,
            tree,
            points_xyz,
            rng,
            sample_count=side_vote_samples,
            probe_distance_m=side_probe_distance_m,
            window=local_window_points,
        )
        segment_id = f"mesh-curb:{component_number:04d}"
        retained_segments += 1
        for sample_number, index in enumerate(
            range(0, len(segment_xy), sample_gap_coordinates)
        ):
            curb = segment_xy[index]
            normal, tangent = _local_normal_smooth(
                segment_xy,
                index,
                window=local_window_points,
            )
            width, boundary = _estimate_width_strip(
                curb,
                tangent,
                normal,
                side,
                points_xyz,
                maximum_width_m=maximum_width_m,
                strip_half_width_m=strip_half_width_m,
            )

            local_slope = None
            if boundary is not None:
                midpoint = (curb + np.asarray([boundary.x, boundary.y])) / 2.0
                local_indices = tree.query_ball_point(midpoint, r=slope_radius_m)
                if local_indices:
                    values = slope[np.asarray(local_indices)]
                    values = values[np.isfinite(values) & ~np.isin(values, slope_invalid_values)]
                    if len(values):
                        local_slope = float(np.median(values))

            width_score = (
                None
                if width is None
                else smoothstep(width, width_zero_score_m, width_full_score_m)
            )
            slope_score = (
                None
                if local_slope is None
                else 1.0
                - smoothstep(local_slope, slope_full_score_pct, slope_zero_score_pct)
            )
            wheelability = (
                None
                if width_score is None or slope_score is None
                else width_score * slope_score
            )
            samples.append(
                LeicaInspectionSample(
                    sample_id=f"{segment_id}:{sample_number:04d}",
                    segment_id=segment_id,
                    curb_coordinate=Coordinate2D(float(curb[0]), float(curb[1])),
                    boundary_coordinate=boundary,
                    width_m=width,
                    slope_pct=local_slope,
                    width_score=width_score,
                    slope_score=slope_score,
                    wheelability_score=wheelability,
                )
            )

    return LeicaInspectionResult(
        samples=tuple(samples),
        source_point_count=len(points_xyz),
        slope_valid_point_count=int(np.sum(valid_slope)),
        slope_invalid_point_count=int(np.sum(invalid_slope)),
        connected_component_count=len(regions),
        component_over_10_pixels_count=len(components),
        valid_segment_count=len(valid_segments),
        rejected_near_edge_count=rejected_near_edge,
        rejected_central_island_count=rejected_central_island,
        retained_segment_count=retained_segments,
        curb_segments=curb_segments,
        dropped_curb_candidates=dropped_curb_candidates,
        dropped_curb_eligible_segment_count=len(dropped_curb_segments),
    )


def extract_notebook_sidewalks_from_las(
    path: str | Path,
    **kwargs: object,
) -> LeicaInspectionResult:
    """Compatibility alias for the unified gridded-inspection analysis."""

    return analyze_leica_gridded_inspection(path, **kwargs)
