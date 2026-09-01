"""Bounded point-cloud curb extraction composed from tested core functions."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from wheely_easy.curbs.skeleton import extract_curb_segments
from wheely_easy.io.mesh import read_mesh
from wheely_easy.io.pointcloud import iter_las_xyz
from wheely_easy.models import CurbSegment
from wheely_easy.surface.raster import RasterGrid, ZRangeAccumulator
from wheely_easy.surface.tiling import Bounds2D


@dataclass(frozen=True, slots=True)
class CurbExtractionResult:
    grid: RasterGrid
    segments: tuple[CurbSegment, ...]
    accepted_point_count: int


def extract_curbs_from_mesh(
    path: str | Path,
    *,
    resolution_m: float,
    min_height_range_m: float,
    min_component_pixels: int,
    min_segment_length_m: float,
    max_cells: int = 25_000_000,
) -> CurbExtractionResult:
    """Extract curb evidence from mesh vertices.

    This is the initial mesh baseline. A later evidence provider will sample
    triangle interiors when vertex density is insufficient.
    """

    mesh = read_mesh(path)
    x_min, y_min, _, x_max, y_max, _ = mesh.bounds
    accumulator = ZRangeAccumulator(
        bounds=(x_min, y_min, x_max, y_max),
        resolution_m=resolution_m,
    )
    if accumulator.cell_count > max_cells:
        raise ValueError(
            f"requested raster has {accumulator.cell_count:,} cells; "
            f"maximum is {max_cells:,}. Process the mesh as smaller tiles."
        )
    accepted_point_count = accumulator.update(mesh.vertices)
    grid = accumulator.finalize()
    segments = extract_curb_segments(
        grid,
        threshold_m=min_height_range_m,
        min_pixels=min_component_pixels,
        min_length_m=min_segment_length_m,
        x_max=x_max,
        y_max=y_max,
    )
    return CurbExtractionResult(grid, segments, accepted_point_count)


def extract_curbs_from_las_bounds(
    path: str | Path,
    bounds: Bounds2D,
    *,
    resolution_m: float,
    min_height_range_m: float,
    min_component_pixels: int,
    min_segment_length_m: float,
    chunk_size: int = 5_000_000,
    class_ids: Sequence[int] | None = None,
    max_cells: int = 25_000_000,
) -> CurbExtractionResult:
    """Extract curbs from one bounded tile while streaming the source file.

    ``max_cells`` prevents accidental construction of survey-wide dense arrays.
    Whole surveys are handled by the tiling orchestrator and overlap merge.
    """

    accumulator = ZRangeAccumulator(bounds=bounds.as_tuple(), resolution_m=resolution_m)
    if accumulator.cell_count > max_cells:
        raise ValueError(
            f"requested raster has {accumulator.cell_count:,} cells; "
            f"maximum is {max_cells:,}. Process the input as smaller tiles."
        )

    accepted_point_count = 0
    for points in iter_las_xyz(path, chunk_size=chunk_size, class_ids=class_ids):
        accepted_point_count += accumulator.update(points)
    if accepted_point_count == 0:
        raise ValueError("the selected LAS/LAZ bounds contain no usable points")

    grid = accumulator.finalize()
    segments = extract_curb_segments(
        grid,
        threshold_m=min_height_range_m,
        min_pixels=min_component_pixels,
        min_length_m=min_segment_length_m,
        x_max=bounds.x_max,
        y_max=bounds.y_max,
    )
    return CurbExtractionResult(
        grid=grid,
        segments=segments,
        accepted_point_count=accepted_point_count,
    )
