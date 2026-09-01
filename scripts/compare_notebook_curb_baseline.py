"""Compare the current curb pipeline with the original notebook baseline.

The script reads a user-supplied LAS file and prints aggregate, non-spatial
metrics only. It does not write source points, coordinates, or derived files.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from skimage.measure import label, regionprops
from skimage.morphology import skeletonize

from wheely_easy.crossings.dropped_curbs import detect_dropped_curb_candidates
from wheely_easy.curbs.extract import extract_curbs_from_las_bounds
from wheely_easy.io.pointcloud import inspect_las, iter_las_xyz
from wheely_easy.surface.tiling import Bounds2D


@dataclass(frozen=True, slots=True)
class NotebookResult:
    raw_component_count: int
    retained_component_count: int
    long_segment_count: int
    dropped_centres: np.ndarray


def _local_tangent(points: np.ndarray, endpoint: np.ndarray, count: int) -> np.ndarray | None:
    if len(points) < 2:
        return None
    distances = np.hypot(points[:, 0] - endpoint[0], points[:, 1] - endpoint[1])
    indices = np.argsort(distances)[: min(count, len(points))]
    centred = points[indices] - points[indices].mean(axis=0)
    if len(centred) < 2:
        return None
    covariance = centred.T @ centred / (len(centred) - 1)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    tangent = eigenvectors[:, np.argmax(eigenvalues)]
    norm = float(np.linalg.norm(tangent))
    return None if norm == 0 else tangent / norm


def run_notebook_baseline(
    points: np.ndarray,
    *,
    resolution_m: float,
    threshold_m: float,
    min_component_pixels: int,
    min_segment_length_m: float,
    gap_min_m: float,
    gap_max_m: float,
    angle_threshold_deg: float,
    tangent_points: int,
) -> NotebookResult:
    """Reproduce the final EDA_Selected notebook cells as written."""

    x, y, z = points[:, 0], points[:, 1], points[:, 2]
    x_min, x_max = float(x.min()), float(x.max())
    y_min, y_max = float(y.min()), float(y.max())
    nx = int(np.floor((x_max - x_min) / resolution_m)) + 1
    ny = int(np.floor((y_max - y_min) / resolution_m)) + 1
    ix = np.clip(((x - x_min) / resolution_m).astype(int), 0, nx - 1)
    iy = np.clip(((y - y_min) / resolution_m).astype(int), 0, ny - 1)

    z_min = np.full((nx, ny), np.inf)
    z_max = np.full((nx, ny), -np.inf)
    np.minimum.at(z_min, (ix, iy), z)
    np.maximum.at(z_max, (ix, iy), z)
    z_range = z_max - z_min
    z_range[z_max == -np.inf] = np.nan
    mask = z_range > threshold_m

    regions = regionprops(label(skeletonize(mask), connectivity=2))
    retained = [region.coords for region in regions if len(region.coords) > min_component_pixels]

    endpoints: list[np.ndarray] = []
    tangents: list[np.ndarray] = []
    segment_ids: list[int] = []
    long_count = 0
    for segment_id, coordinates in enumerate(retained):
        xs, ys = coordinates[:, 0], coordinates[:, 1]
        world = np.column_stack(
            (
                x_min + (x_max - x_min) * (xs / mask.shape[0]),
                y_min + (y_max - y_min) * (ys / mask.shape[1]),
            )
        )
        length_m = float(
            np.hypot(world[:, 0].max() - world[:, 0].min(),
                     world[:, 1].max() - world[:, 1].min())
        )
        if length_m < min_segment_length_m:
            continue
        long_count += 1
        first, second = world[0], world[-1]
        first_tangent = _local_tangent(world, first, tangent_points)
        second_tangent = _local_tangent(world, second, tangent_points)
        if first_tangent is None or second_tangent is None:
            continue
        endpoints.extend((first, second))
        tangents.extend((first_tangent, second_tangent))
        segment_ids.extend((segment_id, segment_id))

    endpoint_array = np.asarray(endpoints)
    tangent_array = np.asarray(tangents)
    pairs: set[tuple[int, int]] = set()
    if len(endpoint_array) >= 2:
        tree = cKDTree(endpoint_array)
        parallel_minimum = np.cos(np.deg2rad(angle_threshold_deg))
        for first_index, (point, segment_id, tangent) in enumerate(
            zip(endpoint_array, segment_ids, tangent_array, strict=True)
        ):
            distances, indices = tree.query(point, k=2)
            gap_m = float(distances[1])
            second_index = int(indices[1])
            if segment_ids[second_index] == segment_id:
                continue
            if not gap_min_m <= gap_m <= gap_max_m:
                continue
            if abs(float(np.dot(tangent, tangent_array[second_index]))) < parallel_minimum:
                continue
            if first_index < second_index:
                pairs.add((first_index, second_index))

    centres = np.asarray(
        [(endpoint_array[first] + endpoint_array[second]) / 2.0 for first, second in pairs],
        dtype=np.float64,
    ).reshape((-1, 2))
    return NotebookResult(len(regions), len(retained), long_count, centres)


def _match_summary(first: np.ndarray, second: np.ndarray) -> str:
    if len(first) == 0 or len(second) == 0:
        return "no spatial matches"
    tree = cKDTree(second)
    distances, _ = tree.query(first, k=1)
    return ", ".join(
        f"within {radius:.1f} m={int(np.sum(distances <= radius))}/{len(first)}"
        for radius in (0.5, 1.0, 2.0)
    ) + f", max_nearest_m={float(distances.max()):.6f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("las", type=Path)
    parser.add_argument("--threshold", type=float, default=0.025)
    parser.add_argument(
        "--plot",
        type=Path,
        default=None,
        help="Write a private diagnostic comparison plot; do not publish without approval",
    )
    args = parser.parse_args()

    metadata = inspect_las(args.las)
    points = np.vstack(tuple(iter_las_xyz(args.las)))
    bounds = Bounds2D(
        metadata.bounds[0], metadata.bounds[1], metadata.bounds[3], metadata.bounds[4]
    )
    common = {
        "resolution_m": 0.10,
        "min_component_pixels": 10,
        "min_segment_length_m": 4.0,
    }
    notebook = run_notebook_baseline(
        points,
        threshold_m=args.threshold,
        gap_min_m=1.5,
        gap_max_m=5.0,
        angle_threshold_deg=10.0,
        tangent_points=10,
        **common,
    )
    current = extract_curbs_from_las_bounds(
        args.las,
        bounds,
        min_height_range_m=args.threshold,
        chunk_size=250_000,
        **common,
    )
    candidates = detect_dropped_curb_candidates(
        current.segments,
        gap_min_m=1.5,
        gap_max_m=5.0,
        max_tangent_angle_deg=10.0,
        endpoint_neighbour_count=1,
        tangent_sample_points=10,
    )
    current_centres = np.asarray(
        [(candidate.centre.x, candidate.centre.y) for candidate in candidates],
        dtype=np.float64,
    ).reshape((-1, 2))

    print(f"points={metadata.point_count:,}")
    print(f"threshold_m={args.threshold}")
    print(
        "notebook="
        f"components:{notebook.raw_component_count}, "
        f"components_gt_10px:{notebook.retained_component_count}, "
        f"segments_ge_4m:{notebook.long_segment_count}, "
        f"dropped_curbs:{len(notebook.dropped_centres)}"
    )
    print(
        "current="
        f"segments_ge_4m:{len(current.segments)}, "
        f"dropped_curbs:{len(candidates)}"
    )
    print("current_to_notebook=" + _match_summary(current_centres, notebook.dropped_centres))
    print("notebook_to_current=" + _match_summary(notebook.dropped_centres, current_centres))

    if args.plot is not None:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        figure, axis = plt.subplots(figsize=(12, 7))
        for index, segment in enumerate(current.segments):
            coordinates = np.asarray([(point.x, point.y) for point in segment.coordinates])
            axis.plot(
                coordinates[:, 0],
                coordinates[:, 1],
                color="0.65",
                linewidth=0.8,
                label="Current notebook-compatible curb components" if index == 0 else None,
            )
        if len(notebook.dropped_centres):
            axis.scatter(
                notebook.dropped_centres[:, 0],
                notebook.dropped_centres[:, 1],
                marker="x",
                s=80,
                linewidths=2,
                color="tab:red",
                label="Notebook dropped-curb candidates",
            )
            for index, centre in enumerate(notebook.dropped_centres, start=1):
                axis.annotate(
                    f"N{index}",
                    centre,
                    xytext=(5, 5),
                    textcoords="offset points",
                    color="tab:red",
                    fontsize=9,
                )
        if len(current_centres):
            axis.scatter(
                current_centres[:, 0],
                current_centres[:, 1],
                marker="o",
                s=90,
                facecolors="none",
                edgecolors="tab:blue",
                linewidths=2,
                label="Current dropped-curb candidates",
            )
            for index, centre in enumerate(current_centres, start=1):
                axis.annotate(
                    f"C{index}",
                    centre,
                    xytext=(5, -12),
                    textcoords="offset points",
                    color="tab:blue",
                    fontsize=9,
                )
        axis.set_aspect("equal", adjustable="box")
        axis.set_xlabel("Easting (m)")
        axis.set_ylabel("Northing (m)")
        axis.set_title(
            f"Private curb comparison (Z-range threshold {args.threshold:.3f} m)"
        )
        axis.legend()
        axis.grid(alpha=0.2)
        figure.tight_layout()
        plot_path = args.plot.expanduser().resolve()
        plot_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(plot_path, dpi=180)
        plt.close(figure)
        print(f"private_plot={plot_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
