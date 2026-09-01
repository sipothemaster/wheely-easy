"""Exact, vectorized XY rasterization of surface elevations."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.floating]
IntArray = NDArray[np.integer]


@dataclass(frozen=True, slots=True)
class RasterGrid:
    """A row-major raster whose rows are Y cells and columns are X cells."""

    values: FloatArray
    support_count: IntArray
    x_min: float
    y_min: float
    resolution_m: float

    def __post_init__(self) -> None:
        if self.values.ndim != 2:
            raise ValueError("values must be a two-dimensional array")
        if self.support_count.shape != self.values.shape:
            raise ValueError("support_count must have the same shape as values")
        if self.resolution_m <= 0:
            raise ValueError("resolution_m must be greater than zero")

    @property
    def shape(self) -> tuple[int, int]:
        return self.values.shape

    def pixel_centre(self, row: int, column: int) -> tuple[float, float]:
        """Convert a pixel index to the exact world-coordinate cell centre."""

        if not 0 <= row < self.values.shape[0] or not 0 <= column < self.values.shape[1]:
            raise IndexError("raster pixel is outside the grid")
        x = self.x_min + (column + 0.5) * self.resolution_m
        y = self.y_min + (row + 0.5) * self.resolution_m
        return x, y

    def world_to_pixel(self, x: float, y: float) -> tuple[int, int]:
        """Convert a world coordinate to a containing row and column."""

        epsilon = self.resolution_m * 1e-9
        column = int(np.floor((x - self.x_min + epsilon) / self.resolution_m))
        row = int(np.floor((y - self.y_min + epsilon) / self.resolution_m))
        if not 0 <= row < self.values.shape[0] or not 0 <= column < self.values.shape[1]:
            raise IndexError("world coordinate is outside the grid")
        return row, column


@dataclass(slots=True)
class ZRangeAccumulator:
    """Incrementally aggregate one bounded raster from any number of chunks."""

    bounds: tuple[float, float, float, float]
    resolution_m: float
    _z_min: FloatArray = field(init=False, repr=False)
    _z_max: FloatArray = field(init=False, repr=False)
    _support: IntArray = field(init=False, repr=False)
    _nx: int = field(init=False, repr=False)
    _ny: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        x_min, y_min, x_max, y_max = self.bounds
        if self.resolution_m <= 0:
            raise ValueError("resolution_m must be greater than zero")
        if x_min > x_max or y_min > y_max:
            raise ValueError("bounds must satisfy min <= max")
        epsilon = self.resolution_m * 1e-9
        self._nx = int(np.floor((x_max - x_min + epsilon) / self.resolution_m)) + 1
        self._ny = int(np.floor((y_max - y_min + epsilon) / self.resolution_m)) + 1
        cells = self._nx * self._ny
        self._z_min = np.full(cells, np.inf, dtype=np.float64)
        self._z_max = np.full(cells, -np.inf, dtype=np.float64)
        self._support = np.zeros(cells, dtype=np.int64)

    @property
    def cell_count(self) -> int:
        return self._nx * self._ny

    def update(self, points_xyz: FloatArray | Iterable[Iterable[float]]) -> int:
        """Add finite in-bounds points and return the accepted point count."""

        points = np.asarray(points_xyz, dtype=np.float64)
        if points.ndim != 2 or points.shape[1] < 3:
            raise ValueError("points_xyz must have shape (N, 3) or (N, >=3)")
        if len(points) == 0:
            return 0

        x_min, y_min, x_max, y_max = self.bounds
        finite = np.all(np.isfinite(points[:, :3]), axis=1)
        within = (
            finite
            & (points[:, 0] >= x_min)
            & (points[:, 0] <= x_max)
            & (points[:, 1] >= y_min)
            & (points[:, 1] <= y_max)
        )
        points = points[within, :3]
        if len(points) == 0:
            return 0

        epsilon = self.resolution_m * 1e-9
        columns = np.floor(
            (points[:, 0] - x_min + epsilon) / self.resolution_m
        ).astype(np.int64)
        rows = np.floor(
            (points[:, 1] - y_min + epsilon) / self.resolution_m
        ).astype(np.int64)
        columns = np.clip(columns, 0, self._nx - 1)
        rows = np.clip(rows, 0, self._ny - 1)
        flat_indices = rows * self._nx + columns
        np.minimum.at(self._z_min, flat_indices, points[:, 2])
        np.maximum.at(self._z_max, flat_indices, points[:, 2])
        np.add.at(self._support, flat_indices, 1)
        return len(points)

    def finalize(self) -> RasterGrid:
        """Create a snapshot with NaN values for unsupported cells."""

        populated = self._support > 0
        values = np.full(self.cell_count, np.nan, dtype=np.float64)
        values[populated] = self._z_max[populated] - self._z_min[populated]
        return RasterGrid(
            values=values.reshape(self._ny, self._nx),
            support_count=self._support.reshape(self._ny, self._nx).copy(),
            x_min=self.bounds[0],
            y_min=self.bounds[1],
            resolution_m=self.resolution_m,
        )


def compute_z_range(
    points_xyz: FloatArray | Iterable[Iterable[float]],
    *,
    resolution_m: float,
    bounds: tuple[float, float, float, float] | None = None,
) -> RasterGrid:
    """Aggregate local elevation range without a Python loop over points.

    Args:
        points_xyz: An ``(N, >=3)`` array containing X, Y, and Z.
        resolution_m: Square cell size in projected metres.
        bounds: Optional inclusive ``(x_min, y_min, x_max, y_max)`` tile bounds.

    Empty cells are represented by NaN and have a support count of zero.
    """

    if resolution_m <= 0:
        raise ValueError("resolution_m must be greater than zero")

    points = np.asarray(points_xyz, dtype=np.float64)
    if points.ndim != 2 or points.shape[1] < 3:
        raise ValueError("points_xyz must have shape (N, 3) or (N, >=3)")
    if len(points) == 0:
        raise ValueError("points_xyz must contain at least one point")

    finite = np.all(np.isfinite(points[:, :3]), axis=1)
    points = points[finite, :3]
    if len(points) == 0:
        raise ValueError("points_xyz contains no finite XYZ coordinates")

    if bounds is None:
        x_min = float(points[:, 0].min())
        y_min = float(points[:, 1].min())
        x_max = float(points[:, 0].max())
        y_max = float(points[:, 1].max())
    else:
        x_min, y_min, x_max, y_max = (float(value) for value in bounds)
        if x_min > x_max or y_min > y_max:
            raise ValueError("bounds must satisfy min <= max")

    accumulator = ZRangeAccumulator(
        bounds=(x_min, y_min, x_max, y_max),
        resolution_m=resolution_m,
    )
    if accumulator.update(points) == 0:
        raise ValueError("no points fall inside the requested bounds")
    return accumulator.finalize()
