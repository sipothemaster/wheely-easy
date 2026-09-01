"""Procedural fictional street geometry for public tests and demonstrations."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class SyntheticStreet:
    points_xyz: NDArray[np.float64]
    expected_gap_centre_xy: tuple[float, float]
    sidewalk_width_m: float
    longitudinal_grade_pct: float


def make_straight_street_with_dropped_curb_gap(
    *,
    length_m: float = 12.0,
    gap_start_m: float = 5.0,
    gap_end_m: float = 7.0,
    sidewalk_width_m: float = 2.0,
    longitudinal_grade_pct: float = 2.0,
    spacing_m: float = 0.10,
    curb_height_m: float = 0.10,
) -> SyntheticStreet:
    """Generate a road/sidewalk surface with a known gap in one curb line."""

    if not 0 < gap_start_m < gap_end_m < length_m:
        raise ValueError("gap bounds must lie strictly inside the street length")
    if spacing_m <= 0 or sidewalk_width_m <= 0 or curb_height_m <= 0:
        raise ValueError("street dimensions must be positive")

    x_values = np.arange(0.0, length_m, spacing_m) + spacing_m / 2.0
    road_y = np.arange(-1.0, 0.0, spacing_m) + spacing_m / 2.0
    sidewalk_y = np.arange(0.0, sidewalk_width_m, spacing_m) + spacing_m / 2.0
    grade = longitudinal_grade_pct / 100.0
    records: list[tuple[float, float, float]] = []

    for x in x_values:
        base_z = grade * x
        records.extend((x, float(y), base_z) for y in road_y)
        records.extend((x, float(y), base_z + curb_height_m) for y in sidewalk_y)
        if x < gap_start_m or x > gap_end_m:
            # Two elevations in the curb cell create an explicit local Z range.
            records.append((x, spacing_m / 2.0, base_z))
            records.append((x, spacing_m / 2.0, base_z + curb_height_m))

    return SyntheticStreet(
        points_xyz=np.asarray(records, dtype=np.float64),
        expected_gap_centre_xy=((gap_start_m + gap_end_m) / 2.0, spacing_m / 2.0),
        sidewalk_width_m=sidewalk_width_m,
        longitudinal_grade_pct=longitudinal_grade_pct,
    )
