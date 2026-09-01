"""Create private manual-review figures from a Wheely Easy run."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import geopandas as gpd
import laspy
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspection", type=Path, required=True)
    parser.add_argument("--geopackage", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--slope-attribute", default="intensity")
    parser.add_argument("--invalid-value", type=float, default=65534.0)
    parser.add_argument(
        "--coordinate-mode",
        choices=("project", "local"),
        default="project",
        help="Use project coordinates or shift all outputs to a local zero origin.",
    )
    parser.add_argument(
        "--publication-only",
        action="store_true",
        help="Create lower-resolution, coordinate-safe case-study figures only.",
    )
    return parser.parse_args()


def _load_points(
    path: Path,
    slope_attribute: str,
    invalid_value: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    las = laspy.read(path)
    x = np.asarray(las.x, dtype=np.float64)
    y = np.asarray(las.y, dtype=np.float64)
    slope = np.asarray(getattr(las, slope_attribute), dtype=np.float64)
    slope[slope == invalid_value] = np.nan
    return x, y, slope


def _plot_background(
    axis: plt.Axes,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    *,
    bounds: tuple[float, float, float, float] | None = None,
    point_size: float = 0.35,
) -> None:
    if bounds is None:
        mask = np.isfinite(slope)
    else:
        min_x, min_y, max_x, max_y = bounds
        mask = (
            np.isfinite(slope)
            & (x >= min_x)
            & (x <= max_x)
            & (y >= min_y)
            & (y <= max_y)
        )
    axis.scatter(
        x[mask],
        y[mask],
        c=np.clip(slope[mask], 0, 40),
        s=point_size,
        cmap="viridis",
        vmin=0,
        vmax=40,
        linewidths=0,
        rasterized=True,
    )


def _plot_lines(
    axis: plt.Axes,
    frame: gpd.GeoDataFrame,
    *,
    color: str,
    width: float,
    alpha: float = 1.0,
) -> None:
    for geometry in frame.geometry:
        if geometry is None or geometry.is_empty:
            continue
        coordinates = np.asarray(geometry.coords)
        axis.plot(
            coordinates[:, 0],
            coordinates[:, 1],
            color=color,
            linewidth=width,
            alpha=alpha,
        )


def _finish_map(axis: plt.Axes) -> None:
    axis.set_aspect("equal", adjustable="box")
    axis.ticklabel_format(style="plain", useOffset=False)
    axis.grid(False)


def _overview(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    curbs: gpd.GeoDataFrame,
    drops: gpd.GeoDataFrame,
    drop_centres: gpd.GeoDataFrame,
    width_strips: gpd.GeoDataFrame,
    *,
    local_coordinates: bool = False,
    dpi: int = 220,
    facecolor: str = "#202020",
) -> None:
    figure, axis = plt.subplots(figsize=(18, 10), constrained_layout=True)
    _plot_background(axis, x, y, slope)
    _plot_lines(axis, width_strips, color="#38d66b", width=0.45, alpha=0.35)
    _plot_lines(axis, curbs, color="white", width=1.15, alpha=0.95)
    _plot_lines(axis, drops, color="#ff3030", width=2.4)
    axis.scatter(
        drop_centres.geometry.x,
        drop_centres.geometry.y,
        marker="*",
        s=80,
        c="#ffd43b",
        edgecolors="black",
        linewidths=0.5,
        zorder=10,
    )
    title = (
        "Reviewed case-study output"
        if local_coordinates
        else "Wheely Easy manual review overview"
    )
    axis.set_title(
        title
        + "\nLeica slope grid (0–40%) + 41 curbs + 13 dropped-curb gaps + width strips",
        fontsize=15,
    )
    axis.set_xlabel("Local x (m)" if local_coordinates else "Easting (m)")
    axis.set_ylabel("Local y (m)" if local_coordinates else "Northing (m)")
    axis.legend(
        handles=[
            Line2D([0], [0], color="white", linewidth=2, label="Curb segment"),
            Line2D([0], [0], color="#ff3030", linewidth=2, label="Dropped-curb gap"),
            Line2D(
                [0],
                [0],
                marker="*",
                color="#ffd43b",
                markersize=10,
                linewidth=0,
                label="Gap centre",
            ),
            Line2D([0], [0], color="#38d66b", linewidth=2, label="Sidewalk width strip"),
        ],
        loc="upper right",
        framealpha=0.9,
    )
    _finish_map(axis)
    figure.savefig(output, dpi=dpi, facecolor=facecolor)
    plt.close(figure)


def _dropped_curbs(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    curbs: gpd.GeoDataFrame,
    drops: gpd.GeoDataFrame,
    *,
    radius_m: float = 5.0,
    dpi: int = 210,
    facecolor: str = "#202020",
) -> None:
    columns = 3
    rows = math.ceil(len(drops) / columns)
    figure, axes = plt.subplots(rows, columns, figsize=(16, 4.9 * rows), constrained_layout=True)
    axes_array = np.atleast_1d(axes).ravel()
    for number, (_, candidate) in enumerate(drops.iterrows(), start=1):
        axis = axes_array[number - 1]
        centre = candidate.geometry.interpolate(0.5, normalized=True)
        bounds = (
            centre.x - radius_m,
            centre.y - radius_m,
            centre.x + radius_m,
            centre.y + radius_m,
        )
        _plot_background(axis, x, y, slope, bounds=bounds, point_size=2.2)
        local_curbs = curbs.cx[bounds[0] : bounds[2], bounds[1] : bounds[3]]
        _plot_lines(axis, local_curbs, color="white", width=1.8)
        coordinates = np.asarray(candidate.geometry.coords)
        axis.plot(
            coordinates[:, 0],
            coordinates[:, 1],
            color="#ff3030",
            linewidth=3.0,
            linestyle="--",
        )
        axis.scatter(
            [centre.x],
            [centre.y],
            marker="*",
            s=120,
            c="#ffd43b",
            edgecolors="black",
            linewidths=0.6,
            zorder=10,
        )
        axis.set_xlim(bounds[0], bounds[2])
        axis.set_ylim(bounds[1], bounds[3])
        axis.set_title(
            f"#{number:02d}  {candidate['candidate_id']}\n"
            f"gap = {candidate['gap_m']:.2f} m",
            fontsize=10,
        )
        _finish_map(axis)
    for axis in axes_array[len(drops) :]:
        axis.axis("off")
    figure.suptitle(
        "Dropped-curb candidate review — red dashed line is the detected gap",
        fontsize=16,
    )
    figure.savefig(output, dpi=dpi, facecolor=facecolor)
    plt.close(figure)


def _curb_pages(
    directory: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    curbs: gpd.GeoDataFrame,
    *,
    per_page: int = 9,
    padding_m: float = 2.5,
) -> list[Path]:
    outputs = []
    page_count = math.ceil(len(curbs) / per_page)
    for page in range(page_count):
        subset = curbs.iloc[page * per_page : (page + 1) * per_page]
        figure, axes = plt.subplots(3, 3, figsize=(15, 15), constrained_layout=True)
        axes_array = axes.ravel()
        for axis, (_, curb) in zip(axes_array, subset.iterrows(), strict=False):
            min_x, min_y, max_x, max_y = curb.geometry.bounds
            bounds = (
                min_x - padding_m,
                min_y - padding_m,
                max_x + padding_m,
                max_y + padding_m,
            )
            _plot_background(axis, x, y, slope, bounds=bounds, point_size=1.6)
            coordinates = np.asarray(curb.geometry.coords)
            axis.plot(
                coordinates[:, 0],
                coordinates[:, 1],
                color="#ffef3a",
                linewidth=2.6,
            )
            axis.scatter(
                [coordinates[0, 0], coordinates[-1, 0]],
                [coordinates[0, 1], coordinates[-1, 1]],
                c=["#ff3030", "#42a5ff"],
                s=35,
                edgecolors="black",
                linewidths=0.4,
                zorder=10,
            )
            axis.set_xlim(bounds[0], bounds[2])
            axis.set_ylim(bounds[1], bounds[3])
            axis.set_title(
                f"{curb['segment_id']}  |  {curb['length_m']:.2f} m",
                fontsize=10,
            )
            _finish_map(axis)
        for axis in axes_array[len(subset) :]:
            axis.axis("off")
        figure.suptitle(
            f"Curb segment review — page {page + 1}/{page_count}\n"
            "yellow = curb; red/blue = regionprops first/last coordinate",
            fontsize=15,
        )
        output = directory / f"manual_review_curbs_{page + 1:02d}.png"
        figure.savefig(output, dpi=190, facecolor="#202020")
        plt.close(figure)
        outputs.append(output)
    return outputs


def _sidewalk_scores(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    curbs: gpd.GeoDataFrame,
    samples: gpd.GeoDataFrame,
    width_strips: gpd.GeoDataFrame,
    *,
    local_coordinates: bool = False,
    dpi: int = 220,
) -> None:
    figure, axis = plt.subplots(figsize=(18, 10), constrained_layout=True)
    valid = samples["wheelability_score"].notna()
    axis.scatter(x, y, c="#d9d9d9", s=0.15, alpha=0.18, linewidths=0, rasterized=True)
    _plot_lines(axis, width_strips, color="#6f6f6f", width=0.45, alpha=0.35)
    _plot_lines(axis, curbs, color="black", width=0.8, alpha=0.8)
    scatter = axis.scatter(
        samples.loc[valid].geometry.x,
        samples.loc[valid].geometry.y,
        c=samples.loc[valid, "wheelability_score"],
        s=12,
        cmap="RdYlGn",
        vmin=0,
        vmax=1,
        edgecolors="none",
        zorder=5,
    )
    colorbar = figure.colorbar(scatter, ax=axis, fraction=0.025, pad=0.02)
    colorbar.set_label("Wheelability score (0–1)")
    axis.set_title(
        "Sidewalk measurement review\n"
        "650 valid width strips; 620 samples with width and slope scores",
        fontsize=15,
    )
    axis.set_xlabel("Local x (m)" if local_coordinates else "Easting (m)")
    axis.set_ylabel("Local y (m)" if local_coordinates else "Northing (m)")
    _finish_map(axis)
    figure.savefig(output, dpi=dpi, facecolor="white")
    plt.close(figure)


def main() -> None:
    args = _arguments()
    args.output_directory.mkdir(parents=True, exist_ok=True)
    x, y, slope = _load_points(
        args.inspection,
        args.slope_attribute,
        args.invalid_value,
    )
    curbs = gpd.read_file(args.geopackage, layer="curb_segments")
    drops = gpd.read_file(args.geopackage, layer="dropped_curb_candidates")
    drop_centres = gpd.read_file(args.geopackage, layer="dropped_curbs")
    samples = gpd.read_file(args.geopackage, layer="sidewalk_samples")
    width_strips = gpd.read_file(args.geopackage, layer="sidewalk_width_strips")

    local_coordinates = args.coordinate_mode == "local"
    if local_coordinates:
        origin_x = float(np.nanmin(x))
        origin_y = float(np.nanmin(y))
        x = x - origin_x
        y = y - origin_y
        frames = [curbs, drops, drop_centres, samples, width_strips]
        shifted = [
            frame.set_geometry(
                frame.geometry.translate(xoff=-origin_x, yoff=-origin_y)
            )
            for frame in frames
        ]
        curbs, drops, drop_centres, samples, width_strips = shifted

    prefix = "case_study" if args.publication_only else "manual_review"
    dpi = 150 if args.publication_only else 220

    _overview(
        args.output_directory / f"{prefix}_overview.png",
        x,
        y,
        slope,
        curbs,
        drops,
        drop_centres,
        width_strips,
        local_coordinates=local_coordinates,
        dpi=dpi,
        facecolor="white" if args.publication_only else "#202020",
    )
    _dropped_curbs(
        args.output_directory / f"{prefix}_dropped_curbs.png",
        x,
        y,
        slope,
        curbs,
        drops,
        dpi=145 if args.publication_only else 210,
        facecolor="white" if args.publication_only else "#202020",
    )
    if not args.publication_only:
        _curb_pages(args.output_directory, x, y, slope, curbs)
    _sidewalk_scores(
        args.output_directory / f"{prefix}_sidewalk_scores.png",
        x,
        y,
        slope,
        curbs,
        samples,
        width_strips,
        local_coordinates=local_coordinates,
        dpi=dpi,
    )


if __name__ == "__main__":
    main()
