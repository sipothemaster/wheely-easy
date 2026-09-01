"""Convert curb-evidence rasters into ordered graph segments."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import count

import numpy as np
from numpy.typing import NDArray
from skimage.measure import label, regionprops
from skimage.morphology import skeletonize

from wheely_easy.models import Coordinate2D, CurbSegment
from wheely_easy.surface.raster import RasterGrid

Pixel = tuple[int, int]
BoolArray = NDArray[np.bool_]


@dataclass(frozen=True, slots=True)
class SkeletonPath:
    """An ordered route between graph endpoints or junctions."""

    pixels: tuple[Pixel, ...]
    closed: bool = False


_OFFSETS = tuple(
    (row_offset, column_offset)
    for row_offset in (-1, 0, 1)
    for column_offset in (-1, 0, 1)
    if (row_offset, column_offset) != (0, 0)
)


def skeletonize_evidence(values: NDArray[np.floating], threshold_m: float) -> BoolArray:
    """Threshold finite curb evidence and return a one-pixel skeleton."""

    if values.ndim != 2:
        raise ValueError("curb evidence must be a two-dimensional raster")
    if threshold_m <= 0:
        raise ValueError("threshold_m must be greater than zero")
    evidence = np.isfinite(values) & (values >= threshold_m)
    return skeletonize(evidence).astype(bool, copy=False)


def _adjacency(skeleton: BoolArray) -> dict[Pixel, tuple[Pixel, ...]]:
    pixels = {tuple(pixel) for pixel in np.argwhere(skeleton)}
    return {
        pixel: tuple(
            sorted(
                candidate
                for row_offset, column_offset in _OFFSETS
                if (
                    candidate := (pixel[0] + row_offset, pixel[1] + column_offset)
                )
                in pixels
            )
        )
        for pixel in pixels
    }


def _edge(first: Pixel, second: Pixel) -> frozenset[Pixel]:
    return frozenset((first, second))


def _walk_from_special_node(
    start: Pixel,
    neighbour: Pixel,
    graph: dict[Pixel, tuple[Pixel, ...]],
    visited: set[frozenset[Pixel]],
) -> SkeletonPath:
    path = [start, neighbour]
    visited.add(_edge(start, neighbour))
    previous, current = start, neighbour

    while len(graph[current]) == 2:
        next_pixel = graph[current][0] if graph[current][1] == previous else graph[current][1]
        next_edge = _edge(current, next_pixel)
        if next_edge in visited:
            break
        visited.add(next_edge)
        path.append(next_pixel)
        previous, current = current, next_pixel

    return SkeletonPath(tuple(path), closed=path[0] == path[-1])


def _walk_residual_cycle(
    start: Pixel,
    graph: dict[Pixel, tuple[Pixel, ...]],
    visited: set[frozenset[Pixel]],
) -> SkeletonPath:
    available = [node for node in graph[start] if _edge(start, node) not in visited]
    if not available:
        return SkeletonPath((start,), closed=False)

    path = [start, available[0]]
    visited.add(_edge(start, available[0]))
    previous, current = start, available[0]
    while current != start:
        candidates = [node for node in graph[current] if node != previous]
        if not candidates:
            break
        unvisited = [node for node in candidates if _edge(current, node) not in visited]
        next_pixel = unvisited[0] if unvisited else candidates[0]
        next_edge = _edge(current, next_pixel)
        if next_edge in visited:
            break
        visited.add(next_edge)
        path.append(next_pixel)
        previous, current = current, next_pixel
    return SkeletonPath(tuple(path), closed=path[-1] == start)


def extract_ordered_paths(skeleton: BoolArray) -> tuple[SkeletonPath, ...]:
    """Split a skeleton graph into ordered endpoint-to-junction paths.

    Pixels of degree one are true endpoints, degree-two pixels are path
    interiors, and all other degrees are explicit terminals/junctions. Pure
    cycles are retained as closed paths.
    """

    if skeleton.ndim != 2:
        raise ValueError("skeleton must be a two-dimensional array")
    graph = _adjacency(skeleton)
    if not graph:
        return ()

    visited: set[frozenset[Pixel]] = set()
    paths: list[SkeletonPath] = []
    special_nodes = sorted(pixel for pixel, neighbours in graph.items() if len(neighbours) != 2)

    for start in special_nodes:
        for neighbour in graph[start]:
            if _edge(start, neighbour) in visited:
                continue
            paths.append(_walk_from_special_node(start, neighbour, graph, visited))

    for start in sorted(graph):
        while any(_edge(start, neighbour) not in visited for neighbour in graph[start]):
            paths.append(_walk_residual_cycle(start, graph, visited))

    return tuple(path for path in paths if len(path.pixels) >= 2)


def paths_to_curb_segments(
    paths: Iterable[SkeletonPath],
    grid: RasterGrid,
    *,
    min_pixels: int = 2,
    min_length_m: float = 0.0,
) -> tuple[CurbSegment, ...]:
    """Convert ordered pixel paths to exact projected cell-centre coordinates."""

    if min_pixels < 2:
        raise ValueError("min_pixels must be at least 2")
    if min_length_m < 0:
        raise ValueError("min_length_m must not be negative")

    segments: list[CurbSegment] = []
    identifiers = count(1)
    for path in paths:
        if len(path.pixels) < min_pixels:
            continue
        coordinates = tuple(
            Coordinate2D(*grid.pixel_centre(row, column)) for row, column in path.pixels
        )
        candidate = CurbSegment(
            segment_id=f"curb-{next(identifiers):06d}",
            coordinates=coordinates,
        )
        if candidate.length_m >= min_length_m:
            segments.append(candidate)
    return tuple(segments)


def extract_ordered_curb_segments(
    grid: RasterGrid,
    *,
    threshold_m: float,
    min_pixels: int = 2,
    min_length_m: float = 0.0,
) -> tuple[CurbSegment, ...]:
    """Run the retained experimental ordered-graph extraction method."""

    skeleton = skeletonize_evidence(grid.values, threshold_m)
    paths = extract_ordered_paths(skeleton)
    return paths_to_curb_segments(
        paths,
        grid,
        min_pixels=min_pixels,
        min_length_m=min_length_m,
    )


def extract_curb_segments(
    grid: RasterGrid,
    *,
    threshold_m: float,
    min_pixels: int = 10,
    min_length_m: float = 4.0,
    x_max: float | None = None,
    y_max: float | None = None,
) -> tuple[CurbSegment, ...]:
    """Reproduce the curb-component method used by ``EDA_Selected.ipynb``.

    The notebook stores the raster as ``(x, y)``, applies a strict height
    threshold, labels eight-connected skeleton components, keeps components
    with more than ``min_pixels`` pixels, and measures length as the diagonal
    of each component's world-coordinate bounding box. The region coordinate
    order is preserved because the dropped-curb notebook uses its first and
    last entries as endpoints.
    """

    if threshold_m <= 0:
        raise ValueError("threshold_m must be greater than zero")
    if min_pixels < 1:
        raise ValueError("min_pixels must be positive")
    if min_length_m < 0:
        raise ValueError("min_length_m must not be negative")

    # RasterGrid is row-major (y, x); the notebook arrays are (x, y).
    evidence_xy = (
        np.isfinite(grid.values.T) & (grid.values.T > threshold_m)
    )
    skeleton_xy = skeletonize(evidence_xy)
    regions = regionprops(label(skeleton_xy, connectivity=2))

    nx, ny = evidence_xy.shape
    effective_x_max = (
        grid.x_min + (nx - 1) * grid.resolution_m if x_max is None else x_max
    )
    effective_y_max = (
        grid.y_min + (ny - 1) * grid.resolution_m if y_max is None else y_max
    )
    segments: list[CurbSegment] = []
    for region in regions:
        coordinates_xy = region.coords
        if len(coordinates_xy) <= min_pixels:
            continue
        xs, ys = coordinates_xy[:, 0], coordinates_xy[:, 1]
        world_x = grid.x_min + (effective_x_max - grid.x_min) * (xs / nx)
        world_y = grid.y_min + (effective_y_max - grid.y_min) * (ys / ny)
        length_m = float(
            np.hypot(world_x.max() - world_x.min(), world_y.max() - world_y.min())
        )
        if length_m < min_length_m:
            continue
        coordinates = tuple(
            Coordinate2D(float(x), float(y)) for x, y in zip(world_x, world_y, strict=True)
        )
        segments.append(
            CurbSegment(
                segment_id=f"curb-{len(segments) + 1:06d}",
                coordinates=coordinates,
                measured_length_m=length_m,
                length_method="notebook_bbox_diagonal",
            )
        )
    return tuple(segments)
