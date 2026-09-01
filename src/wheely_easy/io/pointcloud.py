"""Chunked LAS/LAZ access without loading a full survey into memory."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

import laspy
import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class PointCloudMetadata:
    path: Path
    point_count: int
    bounds: tuple[float, float, float, float, float, float]
    crs: str | None
    dimensions: tuple[str, ...]


def inspect_las(path: str | Path) -> PointCloudMetadata:
    """Read metadata only; no point records are loaded."""

    las_path = Path(path).expanduser().resolve()
    if not las_path.is_file():
        raise FileNotFoundError(f"LAS/LAZ input does not exist: {las_path}")
    with laspy.open(las_path) as reader:
        header = reader.header
        crs = header.parse_crs()
        return PointCloudMetadata(
            path=las_path,
            point_count=int(header.point_count),
            bounds=(
                float(header.mins[0]),
                float(header.mins[1]),
                float(header.mins[2]),
                float(header.maxs[0]),
                float(header.maxs[1]),
                float(header.maxs[2]),
            ),
            crs=crs.to_string() if crs is not None else None,
            dimensions=tuple(str(name) for name in header.point_format.dimension_names),
        )


def iter_las_xyz(
    path: str | Path,
    *,
    chunk_size: int = 5_000_000,
    class_ids: Sequence[int] | None = None,
) -> Iterator[FloatArray]:
    """Yield finite XYZ chunks, optionally restricted to LAS class IDs."""

    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    las_path = Path(path).expanduser().resolve()
    if not las_path.is_file():
        raise FileNotFoundError(f"LAS/LAZ input does not exist: {las_path}")

    selected_classes = None
    if class_ids is not None:
        selected_classes = np.asarray(tuple(class_ids), dtype=np.uint8)
        if selected_classes.size == 0:
            selected_classes = None

    with laspy.open(las_path) as reader:
        for points in reader.chunk_iterator(chunk_size):
            if selected_classes is None:
                mask = np.ones(len(points), dtype=bool)
            else:
                mask = np.isin(np.asarray(points.classification), selected_classes)
            if not np.any(mask):
                continue
            xyz = np.column_stack(
                (
                    np.asarray(points.x)[mask],
                    np.asarray(points.y)[mask],
                    np.asarray(points.z)[mask],
                )
            ).astype(np.float64, copy=False)
            finite = np.all(np.isfinite(xyz), axis=1)
            if np.any(finite):
                yield xyz[finite]
