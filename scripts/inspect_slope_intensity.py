"""Summarize Leica-exported LAS intensity without exposing point coordinates."""

from __future__ import annotations

import argparse
from pathlib import Path

import laspy
import numpy as np

PERCENTILES = (0, 1, 5, 25, 50, 75, 90, 95, 99, 99.5, 99.9, 100)
THRESHOLDS = (0, 2, 10, 20, 40, 100, 255, 1_000, 10_000, 65_000, 65_533)


def _histogram(path: Path) -> tuple[np.ndarray, int]:
    histogram = np.zeros(65_536, dtype=np.int64)
    point_count = 0
    with laspy.open(path) as reader:
        if "intensity" not in reader.header.point_format.dimension_names:
            raise ValueError(f"LAS has no intensity dimension: {path}")
        for points in reader.chunk_iterator(5_000_000):
            values = np.asarray(points.intensity, dtype=np.uint16)
            histogram += np.bincount(values, minlength=65_536)
            point_count += len(values)
    return histogram, point_count


def _percentile_from_histogram(histogram: np.ndarray, percentile: float) -> int:
    cumulative = np.cumsum(histogram)
    if cumulative[-1] == 0:
        raise ValueError("cannot calculate a percentile for an empty LAS")
    rank = percentile / 100.0 * (cumulative[-1] - 1)
    return int(np.searchsorted(cumulative, rank + 1, side="left"))


def _print_summary(path: Path, histogram: np.ndarray, point_count: int) -> None:
    nonzero_values = np.flatnonzero(histogram)
    print(f"file={path.name}")
    print(f"points={point_count:,}")
    print(
        "percentiles="
        + ", ".join(
            f"p{percentile:g}:{_percentile_from_histogram(histogram, percentile)}"
            for percentile in PERCENTILES
        )
    )
    print(
        "counts_above="
        + ", ".join(
            f">{threshold}:{int(histogram[threshold + 1 :].sum()):,}"
            for threshold in THRESHOLDS
        )
    )
    print(f"count_65534={int(histogram[65_534]):,}")
    top_by_frequency = sorted(
        ((int(histogram[value]), int(value)) for value in nonzero_values),
        reverse=True,
    )[:15]
    print(
        "most_frequent="
        + ", ".join(f"{value}:{count:,}" for count, value in top_by_frequency)
    )
    high_values = nonzero_values[nonzero_values > 100]
    print(
        "observed_above_100="
        + ("none" if len(high_values) == 0 else ",".join(map(str, high_values[:40])))
    )
    if len(high_values) > 40:
        print(f"observed_above_100_tail={','.join(map(str, high_values[-20:]))}")
    print()


def _plot(
    results: list[tuple[Path, np.ndarray, int]],
    output: Path,
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(1, 2, figsize=(13, 5))
    for path, histogram, point_count in results:
        values = np.arange(101)
        axes[0].step(
            values,
            histogram[:101] / point_count * 100.0,
            where="mid",
            label=path.name,
        )
        nonzero = np.flatnonzero(histogram)
        axes[1].scatter(
            nonzero,
            histogram[nonzero],
            s=8,
            alpha=0.65,
            label=path.name,
        )
    axes[0].axvspan(2, 10, color="tab:green", alpha=0.12, label="notebook 2–10%")
    axes[0].axvline(40, color="tab:red", linestyle="--", label="notebook curb >40")
    axes[0].set(xlabel="Leica intensity", ylabel="Points (%)", xlim=(0, 100))
    axes[1].set(
        xlabel="Leica intensity (full uint16 range)",
        ylabel="Point count (log scale)",
        xscale="symlog",
        yscale="log",
    )
    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    figure.suptitle("Leica-exported intensity distribution")
    figure.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output, dpi=180)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("las", type=Path, nargs="+")
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()

    results = []
    for path in args.las:
        resolved = path.expanduser().resolve()
        histogram, point_count = _histogram(resolved)
        _print_summary(resolved, histogram, point_count)
        results.append((resolved, histogram, point_count))
    if args.plot is not None:
        output = args.plot.expanduser().resolve()
        _plot(results, output)
        print(f"plot={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
