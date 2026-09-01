"""Mesh input adapter with explicit vertices, faces, and bounds."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class MeshData:
    path: Path
    vertices: NDArray[np.float64]
    faces: NDArray[np.int64]

    @property
    def bounds(self) -> tuple[float, float, float, float, float, float]:
        minimum = self.vertices.min(axis=0)
        maximum = self.vertices.max(axis=0)
        return (
            float(minimum[0]),
            float(minimum[1]),
            float(minimum[2]),
            float(maximum[0]),
            float(maximum[1]),
            float(maximum[2]),
        )


def read_mesh(path: str | Path) -> MeshData:
    """Read an OBJ/PLY mesh and concatenate scene geometry if necessary."""

    try:
        import trimesh
    except ImportError as exc:  # pragma: no cover - depends on optional environment
        raise RuntimeError(
            "mesh support requires the optional dependency: pip install wheely-easy[mesh]"
        ) from exc

    mesh_path = Path(path).expanduser().resolve()
    if not mesh_path.is_file():
        raise FileNotFoundError(f"mesh input does not exist: {mesh_path}")
    loaded = trimesh.load(mesh_path, process=False)
    if isinstance(loaded, trimesh.Scene):
        geometries = [
            geometry
            for geometry in loaded.geometry.values()
            if isinstance(geometry, trimesh.Trimesh)
        ]
        if not geometries:
            raise ValueError(f"mesh scene contains no triangle geometry: {mesh_path}")
        loaded = trimesh.util.concatenate(geometries)
    if not isinstance(loaded, trimesh.Trimesh):
        raise ValueError(f"input is not a triangle mesh: {mesh_path}")

    vertices = np.asarray(loaded.vertices, dtype=np.float64)
    faces = np.asarray(loaded.faces, dtype=np.int64)
    if vertices.ndim != 2 or vertices.shape[1] != 3 or len(vertices) == 0:
        raise ValueError("mesh must contain XYZ vertices")
    if faces.ndim != 2 or faces.shape[1] != 3 or len(faces) == 0:
        raise ValueError("mesh must contain triangular faces")
    if not np.all(np.isfinite(vertices)):
        raise ValueError("mesh contains non-finite vertices")
    return MeshData(path=mesh_path, vertices=vertices, faces=faces)
