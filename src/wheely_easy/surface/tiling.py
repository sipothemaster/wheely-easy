"""Deterministic projected-metre processing tiles and overlap halos."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True, slots=True)
class Bounds2D:
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def __post_init__(self) -> None:
        if self.x_min > self.x_max or self.y_min > self.y_max:
            raise ValueError("bounds must satisfy min <= max")

    @property
    def width_m(self) -> float:
        return self.x_max - self.x_min

    @property
    def height_m(self) -> float:
        return self.y_max - self.y_min

    def as_tuple(self) -> tuple[float, float, float, float]:
        return self.x_min, self.y_min, self.x_max, self.y_max


@dataclass(frozen=True, slots=True)
class ProcessingTile:
    tile_id: str
    row: int
    column: int
    core: Bounds2D
    buffered: Bounds2D


def iter_tiles(
    bounds: Bounds2D,
    *,
    tile_size_m: float,
    overlap_m: float,
) -> Iterator[ProcessingTile]:
    """Partition bounds into stable row/column tiles with clipped halos."""

    if tile_size_m <= 0:
        raise ValueError("tile_size_m must be greater than zero")
    if overlap_m < 0:
        raise ValueError("overlap_m must not be negative")
    if overlap_m >= tile_size_m / 2:
        raise ValueError("overlap_m must be less than half tile_size_m")

    columns = max(1, ceil(bounds.width_m / tile_size_m))
    rows = max(1, ceil(bounds.height_m / tile_size_m))
    for row in range(rows):
        core_y_min = bounds.y_min + row * tile_size_m
        core_y_max = min(core_y_min + tile_size_m, bounds.y_max)
        for column in range(columns):
            core_x_min = bounds.x_min + column * tile_size_m
            core_x_max = min(core_x_min + tile_size_m, bounds.x_max)
            core = Bounds2D(core_x_min, core_y_min, core_x_max, core_y_max)
            buffered = Bounds2D(
                max(bounds.x_min, core.x_min - overlap_m),
                max(bounds.y_min, core.y_min - overlap_m),
                min(bounds.x_max, core.x_max + overlap_m),
                min(bounds.y_max, core.y_max + overlap_m),
            )
            yield ProcessingTile(
                tile_id=f"tile-r{row:04d}-c{column:04d}",
                row=row,
                column=column,
                core=core,
                buffered=buffered,
            )
