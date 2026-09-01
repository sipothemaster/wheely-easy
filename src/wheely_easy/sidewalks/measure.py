"""Deterministic curb-driven sidewalk side, width, and slope measurement."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from scipy.spatial import cKDTree

from wheely_easy.models import Coordinate2D, CurbSegment

FloatArray = NDArray[np.float64]
Side = Literal[-1, 1]


@dataclass(frozen=True, slots=True)
class SidewalkSideResult:
    side: Side | None
    median_height_difference_m: float | None
    valid_probe_count: int
    requested_probe_count: int

    @property
    def coverage(self) -> float:
        if self.requested_probe_count == 0:
            return 0.0
        return self.valid_probe_count / self.requested_probe_count


@dataclass(frozen=True, slots=True)
class WidthMeasurement:
    curb_coordinate: Coordinate2D
    boundary_coordinate: Coordinate2D | None
    width_m: float | None
    coverage: float
    reached_search_limit: bool


@dataclass(frozen=True, slots=True)
class SlopeMeasurement:
    longitudinal_grade_pct: float
    crossfall_pct: float
    supporting_point_count: int


def _xyz(points_xyz: FloatArray) -> FloatArray:
    points = np.asarray(points_xyz, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] < 3:
        raise ValueError("points_xyz must have shape (N, 3) or (N, >=3)")
    finite = np.all(np.isfinite(points[:, :3]), axis=1)
    points = points[finite, :3]
    if len(points) == 0:
        raise ValueError("points_xyz contains no finite XYZ coordinates")
    return points


def _segment_xy(segment: CurbSegment) -> FloatArray:
    return np.asarray([(point.x, point.y) for point in segment.coordinates], dtype=np.float64)


def _local_frame(
    segment_xy: FloatArray,
    index: int,
    window_points: int,
) -> tuple[FloatArray, FloatArray]:
    if window_points < 1:
        raise ValueError("window_points must be positive")
    first = max(0, index - window_points)
    last = min(len(segment_xy) - 1, index + window_points)
    direction = segment_xy[last] - segment_xy[first]
    norm = float(np.linalg.norm(direction))
    if norm == 0:
        raise ValueError("cannot estimate local frame from coincident curb coordinates")
    tangent = direction / norm
    normal = np.asarray([-tangent[1], tangent[0]])
    return tangent, normal


def _sample_indices(segment_xy: FloatArray, spacing_m: float) -> NDArray[np.int64]:
    if spacing_m <= 0:
        raise ValueError("spacing_m must be greater than zero")
    edge_lengths = np.linalg.norm(np.diff(segment_xy, axis=0), axis=1)
    cumulative = np.concatenate(([0.0], np.cumsum(edge_lengths)))
    total = float(cumulative[-1])
    if total == 0:
        return np.asarray([0], dtype=np.int64)
    targets = np.arange(0.0, total + spacing_m * 0.5, spacing_m)
    indices = np.searchsorted(cumulative, np.clip(targets, 0.0, total), side="left")
    return np.unique(np.clip(indices, 0, len(segment_xy) - 1)).astype(np.int64)


def _median_z_in_radius(
    tree: cKDTree,
    points: FloatArray,
    coordinate_xy: FloatArray,
    radius_m: float,
) -> float | None:
    indices = tree.query_ball_point(coordinate_xy, r=radius_m)
    if not indices:
        return None
    return float(np.median(points[np.asarray(indices), 2]))


def detect_sidewalk_side(
    segment: CurbSegment,
    points_xyz: FloatArray,
    *,
    probe_offset_m: float,
    probe_radius_m: float,
    sample_spacing_m: float,
    min_height_difference_m: float = 0.02,
    min_coverage: float = 0.60,
    frame_window_points: int = 5,
) -> SidewalkSideResult:
    """Choose the consistently higher curb side using deterministic samples."""

    if probe_offset_m <= 0 or probe_radius_m <= 0:
        raise ValueError("probe distances must be greater than zero")
    if min_height_difference_m < 0:
        raise ValueError("min_height_difference_m must not be negative")
    if not 0 <= min_coverage <= 1:
        raise ValueError("min_coverage must be in [0, 1]")

    points = _xyz(points_xyz)
    tree = cKDTree(points[:, :2])
    segment_xy = _segment_xy(segment)
    sample_indices = _sample_indices(segment_xy, sample_spacing_m)
    differences: list[float] = []

    for index in sample_indices:
        _, normal = _local_frame(segment_xy, int(index), frame_window_points)
        curb = segment_xy[index]
        plus_z = _median_z_in_radius(tree, points, curb + normal * probe_offset_m, probe_radius_m)
        minus_z = _median_z_in_radius(tree, points, curb - normal * probe_offset_m, probe_radius_m)
        if plus_z is not None and minus_z is not None:
            differences.append(plus_z - minus_z)

    valid_count = len(differences)
    result_without_side = SidewalkSideResult(
        side=None,
        median_height_difference_m=None if not differences else float(np.median(differences)),
        valid_probe_count=valid_count,
        requested_probe_count=len(sample_indices),
    )
    if result_without_side.coverage < min_coverage or not differences:
        return result_without_side

    positive = sum(value >= min_height_difference_m for value in differences)
    negative = sum(value <= -min_height_difference_m for value in differences)
    if positive == negative:
        median_difference = float(np.median(differences))
        if abs(median_difference) < min_height_difference_m:
            return result_without_side
        side: Side = 1 if median_difference > 0 else -1
    else:
        side = 1 if positive > negative else -1
    return SidewalkSideResult(
        side=side,
        median_height_difference_m=float(np.median(differences)),
        valid_probe_count=valid_count,
        requested_probe_count=len(sample_indices),
    )


def _strip_median_z(
    tree: cKDTree,
    points: FloatArray,
    centre: FloatArray,
    tangent: FloatArray,
    normal: FloatArray,
    *,
    strip_half_width_m: float,
    surface_radius_m: float,
) -> float | None:
    query_radius = float(np.hypot(strip_half_width_m, surface_radius_m))
    indices = tree.query_ball_point(centre, r=query_radius)
    if not indices:
        return None
    local = points[np.asarray(indices)]
    offsets = local[:, :2] - centre
    along = np.abs(offsets @ tangent)
    across = np.abs(offsets @ normal)
    supported = (along <= strip_half_width_m) & (across <= surface_radius_m)
    if not np.any(supported):
        return None
    return float(np.median(local[supported, 2]))


def measure_segment_widths(
    segment: CurbSegment,
    points_xyz: FloatArray,
    *,
    side: Side,
    sample_spacing_m: float,
    strip_half_width_m: float,
    boundary_step_m: float,
    surface_radius_m: float,
    max_vertical_deviation_m: float,
    max_missing_samples: int,
    max_search_width_m: float,
    frame_window_points: int = 5,
) -> tuple[WidthMeasurement, ...]:
    """Measure the longest continuously supported sidewalk surface prefix."""

    if side not in {-1, 1}:
        raise ValueError("side must be -1 or 1")
    for name, value in (
        ("strip_half_width_m", strip_half_width_m),
        ("boundary_step_m", boundary_step_m),
        ("surface_radius_m", surface_radius_m),
        ("max_vertical_deviation_m", max_vertical_deviation_m),
        ("max_search_width_m", max_search_width_m),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be greater than zero")
    if max_missing_samples < 0:
        raise ValueError("max_missing_samples must not be negative")

    points = _xyz(points_xyz)
    tree = cKDTree(points[:, :2])
    segment_xy = _segment_xy(segment)
    sample_indices = _sample_indices(segment_xy, sample_spacing_m)
    distances = np.arange(
        boundary_step_m,
        max_search_width_m + boundary_step_m * 0.5,
        boundary_step_m,
    )
    measurements: list[WidthMeasurement] = []

    for index in sample_indices:
        tangent, unsigned_normal = _local_frame(segment_xy, int(index), frame_window_points)
        normal = unsigned_normal * side
        curb = segment_xy[index]
        initial_z = _strip_median_z(
            tree,
            points,
            curb + normal * distances[0],
            tangent,
            normal,
            strip_half_width_m=strip_half_width_m,
            surface_radius_m=surface_radius_m,
        )
        if initial_z is None:
            measurements.append(
                WidthMeasurement(
                    curb_coordinate=Coordinate2D(*curb),
                    boundary_coordinate=None,
                    width_m=None,
                    coverage=0.0,
                    reached_search_limit=False,
                )
            )
            continue

        good_count = 0
        tested_count = 0
        missing_run = 0
        last_good_distance: float | None = None
        for distance in distances:
            tested_count += 1
            local_z = _strip_median_z(
                tree,
                points,
                curb + normal * distance,
                tangent,
                normal,
                strip_half_width_m=strip_half_width_m,
                surface_radius_m=surface_radius_m,
            )
            supported = (
                local_z is not None
                and abs(local_z - initial_z) <= max_vertical_deviation_m
            )
            if supported:
                good_count += 1
                missing_run = 0
                last_good_distance = float(distance)
            else:
                missing_run += 1
                if missing_run > max_missing_samples:
                    break

        width_m = last_good_distance
        boundary = None if width_m is None else curb + normal * width_m
        measurements.append(
            WidthMeasurement(
                curb_coordinate=Coordinate2D(*curb),
                boundary_coordinate=None if boundary is None else Coordinate2D(*boundary),
                width_m=width_m,
                coverage=0.0 if tested_count == 0 else good_count / tested_count,
                reached_search_limit=(
                    width_m is not None
                    and width_m >= max_search_width_m - boundary_step_m * 0.5
                ),
            )
        )
    return tuple(measurements)


def measure_local_slope(
    points_xyz: FloatArray,
    coordinate: Coordinate2D,
    *,
    tangent_xy: tuple[float, float],
    sidewalk_normal_xy: tuple[float, float],
    radius_m: float,
    min_points: int = 6,
) -> SlopeMeasurement | None:
    """Fit ``z = a*x + b*y + c`` and resolve grade into local axes."""

    if radius_m <= 0:
        raise ValueError("radius_m must be greater than zero")
    if min_points < 3:
        raise ValueError("min_points must be at least 3")
    points = _xyz(points_xyz)
    tree = cKDTree(points[:, :2])
    centre = np.asarray([coordinate.x, coordinate.y])
    indices = tree.query_ball_point(centre, r=radius_m)
    if len(indices) < min_points:
        return None

    local = points[np.asarray(indices)]
    offsets = local[:, :2] - centre
    design = np.column_stack((offsets[:, 0], offsets[:, 1], np.ones(len(local))))
    coefficients, _, rank, _ = np.linalg.lstsq(design, local[:, 2], rcond=None)
    if rank < 3:
        return None

    tangent = np.asarray(tangent_xy, dtype=np.float64)
    normal = np.asarray(sidewalk_normal_xy, dtype=np.float64)
    tangent_norm = float(np.linalg.norm(tangent))
    normal_norm = float(np.linalg.norm(normal))
    if tangent_norm == 0 or normal_norm == 0:
        raise ValueError("local slope axes must be non-zero")
    tangent /= tangent_norm
    normal /= normal_norm
    gradient = coefficients[:2]
    return SlopeMeasurement(
        longitudinal_grade_pct=float(100.0 * np.dot(gradient, tangent)),
        crossfall_pct=float(100.0 * np.dot(gradient, normal)),
        supporting_point_count=len(local),
    )
