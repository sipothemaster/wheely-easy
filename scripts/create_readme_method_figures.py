"""Create coordinate-local methodology figures for the public README."""

from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import laspy
import matplotlib
import matplotlib.image as mpimg
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from wheely_easy.scoring.profiles import score_grade, score_width


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspection", type=Path, required=True)
    parser.add_argument("--geopackage", type=Path, required=True)
    parser.add_argument("--sidewalk-schematic", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--slope-attribute", default="intensity")
    parser.add_argument("--invalid-value", type=float, default=65534.0)
    parser.add_argument("--slope-threshold", type=float, default=40.0)
    return parser.parse_args()


def _load_local_data(
    inspection: Path,
    geopackage: Path,
    *,
    slope_attribute: str,
    invalid_value: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, gpd.GeoDataFrame]]:
    las = laspy.read(inspection)
    x = np.asarray(las.x, dtype=np.float64)
    y = np.asarray(las.y, dtype=np.float64)
    slope = np.asarray(getattr(las, slope_attribute), dtype=np.float64)
    slope[slope == invalid_value] = np.nan

    origin_x = float(np.nanmin(x))
    origin_y = float(np.nanmin(y))
    x -= origin_x
    y -= origin_y

    frames = {}
    for layer in (
        "curb_segments",
        "dropped_curb_candidates",
        "dropped_curbs",
        "sidewalk_samples",
        "sidewalk_width_strips",
    ):
        frame = gpd.read_file(geopackage, layer=layer)
        frames[layer] = frame.set_geometry(
            frame.geometry.translate(xoff=-origin_x, yoff=-origin_y)
        )
    return x, y, slope, frames


def _plot_lines(
    axis: plt.Axes,
    frame: gpd.GeoDataFrame,
    *,
    color: str,
    width: float,
    alpha: float = 1.0,
    linestyle: str = "-",
    zorder: int = 3,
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
            linestyle=linestyle,
            zorder=zorder,
        )


def _style_map(axis: plt.Axes, x: np.ndarray, y: np.ndarray) -> None:
    axis.set_xlim(float(np.nanmin(x)), float(np.nanmax(x)))
    axis.set_ylim(float(np.nanmin(y)), float(np.nanmax(y)))
    axis.set_aspect("equal", adjustable="box")
    axis.set_xlabel("Local x (m)")
    axis.set_ylabel("Local y (m)")
    axis.grid(False)


def _step_title(axis: plt.Axes, number: int, title: str) -> None:
    axis.set_title(f"{number}  {title}", loc="left", fontsize=13, weight="bold")


def _dropped_curb_pipeline(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    frames: dict[str, gpd.GeoDataFrame],
    *,
    slope_threshold: float,
) -> None:
    curbs = frames["curb_segments"]
    drops = frames["dropped_curb_candidates"]
    valid = np.isfinite(slope)
    evidence = valid & (slope > slope_threshold)

    figure, axes = plt.subplots(1, 3, figsize=(19, 5.8), constrained_layout=True)

    axes[0].scatter(
        x[valid],
        y[valid],
        c="#dce3e8",
        s=0.18,
        linewidths=0,
        rasterized=True,
    )
    axes[0].scatter(
        x[evidence],
        y[evidence],
        c="#ef476f",
        s=0.75,
        linewidths=0,
        rasterized=True,
    )
    _step_title(axes[0], 1, f"Slope threshold > {slope_threshold:g}%")
    axes[0].legend(
        handles=[
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor="#ef476f",
                markeredgecolor="none",
                markersize=7,
                label="Curb evidence",
            )
        ],
        loc="upper right",
        frameon=False,
    )
    _style_map(axes[0], x, y)

    axes[1].scatter(
        x[evidence],
        y[evidence],
        c="#c8d0d6",
        s=0.7,
        linewidths=0,
        rasterized=True,
    )
    _plot_lines(axes[1], curbs, color="#1565c0", width=1.3, zorder=4)
    _step_title(axes[1], 2, "Dilate, skeletonise and filter")
    axes[1].legend(
        handles=[
            Line2D(
                [0],
                [0],
                color="#1565c0",
                linewidth=2.2,
                label=f"{len(curbs)} curb segments",
            )
        ],
        loc="upper right",
        frameon=False,
    )
    _style_map(axes[1], x, y)

    _plot_lines(axes[2], curbs, color="#aeb7bd", width=1.0, alpha=0.9)
    _plot_lines(
        axes[2],
        drops,
        color="#d62828",
        width=2.0,
        linestyle="--",
        zorder=5,
    )
    endpoint_x = []
    endpoint_y = []
    for geometry in drops.geometry:
        coordinates = np.asarray(geometry.coords)
        endpoint_x.extend([coordinates[0, 0], coordinates[-1, 0]])
        endpoint_y.extend([coordinates[0, 1], coordinates[-1, 1]])
    axes[2].scatter(
        endpoint_x,
        endpoint_y,
        c="#111111",
        s=11,
        linewidths=0,
        zorder=6,
    )
    _step_title(axes[2], 3, "Match nearest endpoints 1.5–5.0 m apart")
    axes[2].legend(
        handles=[
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                markerfacecolor="#111111",
                markersize=6,
                label="Matched endpoints",
            ),
            Line2D(
                [0],
                [0],
                color="#d62828",
                linestyle="--",
                linewidth=2,
                label=f"{len(drops)} dropped-curb candidates",
            ),
        ],
        loc="upper right",
        frameon=False,
    )
    _style_map(axes[2], x, y)

    figure.suptitle("Curb and dropped-curb extraction", fontsize=18, weight="bold")
    figure.savefig(output, dpi=180, facecolor="white")
    plt.close(figure)


def _sidewalk_pipeline(
    output: Path,
    schematic: Path,
    x: np.ndarray,
    y: np.ndarray,
    frames: dict[str, gpd.GeoDataFrame],
) -> None:
    curbs = frames["curb_segments"]
    strips = frames["sidewalk_width_strips"]

    figure = plt.figure(figsize=(21, 6.2), constrained_layout=True)
    outer = figure.add_gridspec(
        2,
        3,
        height_ratios=(0.12, 0.88),
        width_ratios=(1.39, 1.0, 1.0),
        hspace=0.02,
    )
    title_axes = [figure.add_subplot(outer[0, index]) for index in range(3)]
    for axis, title in zip(
        title_axes,
        (
            "1  Select the sidewalk side",
            "2  Measure width and local slope",
            "3  Score width and slope",
        ),
        strict=True,
    ):
        axis.axis("off")
        axis.text(0.0, 0.15, title, fontsize=13, weight="bold", ha="left", va="bottom")

    schematic_axis = figure.add_subplot(outer[1, 0])
    map_axis = figure.add_subplot(outer[1, 1])
    score_axis = figure.add_subplot(outer[1, 2])

    schematic_image = mpimg.imread(schematic)
    schematic_axis.imshow(schematic_image)
    schematic_axis.set_box_aspect(
        schematic_image.shape[0] / schematic_image.shape[1]
    )
    schematic_axis.set_anchor("N")
    schematic_axis.axis("off")

    map_axis.scatter(
        x,
        y,
        c="#e1e5e8",
        s=0.16,
        alpha=0.55,
        linewidths=0,
        rasterized=True,
    )
    _plot_lines(map_axis, strips, color="#2a9d55", width=0.55, alpha=0.45)
    _plot_lines(map_axis, curbs, color="#3d3d3d", width=0.9, alpha=0.9)
    map_axis.legend(
        handles=[
            Line2D([0], [0], color="#3d3d3d", linewidth=2, label="Curb anchor"),
            Line2D([0], [0], color="#2a9d55", linewidth=2, label="Width strip"),
        ],
        loc="upper right",
        frameon=False,
    )
    _style_map(map_axis, x, y)
    map_axis.set_anchor("N")

    widths = np.linspace(1.0, 2.0, 300)
    width_scores = np.array(
        [score_width(value, zero_m=1.0, full_m=2.0) for value in widths]
    )
    width_line = score_axis.plot(
        width_scores,
        widths,
        color="#1976d2",
        linewidth=2.8,
        label="Width score",
    )[0]
    score_axis.set_xlim(-0.03, 1.03)
    score_axis.set_ylim(0.9, 2.1)
    score_axis.set_xlabel("Component score (0–1)")
    score_axis.set_ylabel("Width (m)", color="#1976d2", weight="bold")
    score_axis.tick_params(axis="y", colors="#1976d2")
    score_axis.grid(alpha=0.25)
    score_axis.set_box_aspect(0.5)
    score_axis.set_anchor("N")

    slopes = np.linspace(2.0, 10.0, 300)
    slope_scores = np.array(
        [score_grade(value, full_pct=2.0, zero_pct=10.0) for value in slopes]
    )
    slope_axis = score_axis.twinx()
    slope_axis.set_box_aspect(0.5)
    slope_axis.set_anchor("N")
    slope_line = slope_axis.plot(
        slope_scores,
        slopes,
        color="#d62828",
        linewidth=2.8,
        label="Slope score",
    )[0]
    slope_axis.set_ylim(1.2, 10.8)
    slope_axis.set_ylabel(
        "Unsigned slope (%)",
        color="#d62828",
        weight="bold",
    )
    slope_axis.tick_params(axis="y", colors="#d62828")
    score_axis.legend(
        handles=[width_line, slope_line],
        loc="center right",
        frameon=False,
    )
    score_axis.text(
        0.5,
        0.05,
        "Wheelability = width score × slope score",
        transform=score_axis.transAxes,
        ha="center",
        va="bottom",
        fontsize=10,
        weight="bold",
    )

    figure.suptitle(
        "Curb-anchored sidewalk measurement and scoring",
        fontsize=18,
        weight="bold",
    )
    figure.savefig(output, dpi=180, facecolor="white")
    plt.close(figure)


def _method_output_overview(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    slope: np.ndarray,
    frames: dict[str, gpd.GeoDataFrame],
) -> None:
    curbs = frames["curb_segments"]
    drops = frames["dropped_curb_candidates"]
    centres = frames["dropped_curbs"]
    strips = frames["sidewalk_width_strips"]
    valid = np.isfinite(slope)

    figure, axis = plt.subplots(figsize=(18, 9), constrained_layout=True)
    axis.scatter(
        x[valid],
        y[valid],
        c=np.clip(slope[valid], 0, 40),
        s=0.35,
        cmap="viridis",
        vmin=0,
        vmax=40,
        linewidths=0,
        rasterized=True,
    )
    _plot_lines(axis, strips, color="#38d66b", width=0.45, alpha=0.35)
    _plot_lines(axis, curbs, color="white", width=1.15, alpha=0.95)
    _plot_lines(axis, drops, color="#ff3030", width=2.4)
    axis.scatter(
        centres.geometry.x,
        centres.geometry.y,
        marker="*",
        s=80,
        c="#ffd43b",
        edgecolors="black",
        linewidths=0.5,
        zorder=10,
    )
    axis.set_title(
        "Extracted curb and sidewalk accessibility features\n"
        "41 curb segments · 13 dropped-curb candidates · 650 width strips",
        fontsize=15,
    )
    axis.legend(
        handles=[
            Line2D([0], [0], color="white", linewidth=2, label="Curb segment"),
            Line2D(
                [0],
                [0],
                color="#ff3030",
                linewidth=2,
                label="Dropped-curb gap",
            ),
            Line2D(
                [0],
                [0],
                marker="*",
                color="#ffd43b",
                markersize=10,
                linewidth=0,
                label="Gap centre",
            ),
            Line2D(
                [0],
                [0],
                color="#38d66b",
                linewidth=2,
                label="Sidewalk width strip",
            ),
        ],
        loc="upper right",
        framealpha=0.9,
    )
    _style_map(axis, x, y)
    figure.savefig(output, dpi=160, facecolor="white")
    plt.close(figure)


def _method_wheelability_result(
    output: Path,
    x: np.ndarray,
    y: np.ndarray,
    frames: dict[str, gpd.GeoDataFrame],
) -> None:
    curbs = frames["curb_segments"]
    samples = frames["sidewalk_samples"]
    strips = frames["sidewalk_width_strips"]
    valid = samples["wheelability_score"].notna()

    figure, axis = plt.subplots(figsize=(18, 9), constrained_layout=True)
    axis.scatter(
        x,
        y,
        c="#d9d9d9",
        s=0.15,
        alpha=0.18,
        linewidths=0,
        rasterized=True,
    )
    _plot_lines(axis, strips, color="#6f6f6f", width=0.45, alpha=0.35)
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
        "Wheelability scores\n"
        "620 sidewalk samples with complete width and slope measurements",
        fontsize=15,
    )
    _style_map(axis, x, y)
    figure.savefig(output, dpi=160, facecolor="white")
    plt.close(figure)


def main() -> None:
    args = _arguments()
    args.output_directory.mkdir(parents=True, exist_ok=True)
    x, y, slope, frames = _load_local_data(
        args.inspection,
        args.geopackage,
        slope_attribute=args.slope_attribute,
        invalid_value=args.invalid_value,
    )
    _dropped_curb_pipeline(
        args.output_directory / "method_dropped_curb_pipeline.png",
        x,
        y,
        slope,
        frames,
        slope_threshold=args.slope_threshold,
    )
    _sidewalk_pipeline(
        args.output_directory / "method_sidewalk_pipeline.png",
        args.sidewalk_schematic,
        x,
        y,
        frames,
    )
    _method_output_overview(
        args.output_directory / "method_extracted_features.png",
        x,
        y,
        slope,
        frames,
    )
    _method_wheelability_result(
        args.output_directory / "method_wheelability_scores.png",
        x,
        y,
        frames,
    )


if __name__ == "__main__":
    main()
