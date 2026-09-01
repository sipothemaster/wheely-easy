"""Privacy-safe regression summaries for verified GeoPackage outputs."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from pathlib import Path
from typing import Any

REQUIRED_LAYERS = (
    "curb_segments",
    "dropped_curb_candidates",
    "dropped_curbs",
    "sidewalk_samples",
    "sidewalk_width_strips",
)


def _normalise_value(value: Any, decimal_places: int) -> int | float | str | None:
    if value is None or isinstance(value, (int, str)):
        return value
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Regression summaries cannot contain non-finite values")
    return round(number, decimal_places)


def _numeric_signature(rows: list[tuple[Any, ...]], decimal_places: int) -> str:
    normalised = [
        [_normalise_value(value, decimal_places) for value in row]
        for row in rows
    ]
    payload = json.dumps(normalised, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _scalar(connection: sqlite3.Connection, query: str) -> Any:
    row = connection.execute(query).fetchone()
    if row is None:
        raise ValueError(f"Query returned no result: {query}")
    return row[0]


def summarise_geopackage(
    path: str | Path,
    *,
    decimal_places: int = 6,
) -> dict[str, Any]:
    """Return a coordinate-free summary of the validated output layers."""

    geopackage = Path(path)
    if not geopackage.is_file():
        raise FileNotFoundError(f"GeoPackage does not exist: {geopackage}")
    if decimal_places < 0:
        raise ValueError("decimal_places must not be negative")

    with sqlite3.connect(geopackage) as connection:
        available = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        missing = sorted(set(REQUIRED_LAYERS) - available)
        if missing:
            raise ValueError(
                "GeoPackage is missing required output layers: " + ", ".join(missing)
            )

        feature_counts = {
            layer: int(_scalar(connection, f'SELECT COUNT(*) FROM "{layer}"'))
            for layer in REQUIRED_LAYERS
        }
        derived_counts = {
            "sidewalk_anchor_segments": int(
                _scalar(
                    connection,
                    "SELECT COUNT(DISTINCT segment_id) FROM sidewalk_samples",
                )
            ),
            "valid_sidewalk_widths": int(
                _scalar(connection, "SELECT COUNT(width_m) FROM sidewalk_samples")
            ),
            "valid_sidewalk_slopes": int(
                _scalar(connection, "SELECT COUNT(slope_pct) FROM sidewalk_samples")
            ),
            "scored_sidewalk_samples": int(
                _scalar(
                    connection,
                    "SELECT COUNT(wheelability_score) FROM sidewalk_samples",
                )
            ),
        }
        rounded_sums = {
            "curb_length_m": round(
                float(_scalar(connection, "SELECT SUM(length_m) FROM curb_segments")),
                decimal_places,
            ),
            "dropped_curb_gap_m": round(
                float(
                    _scalar(
                        connection,
                        "SELECT SUM(gap_m) FROM dropped_curb_candidates",
                    )
                ),
                decimal_places,
            ),
            "sidewalk_width_m": round(
                float(_scalar(connection, "SELECT SUM(width_m) FROM sidewalk_samples")),
                decimal_places,
            ),
            "sidewalk_slope_pct": round(
                float(_scalar(connection, "SELECT SUM(slope_pct) FROM sidewalk_samples")),
                decimal_places,
            ),
            "wheelability_score": round(
                float(
                    _scalar(
                        connection,
                        "SELECT SUM(wheelability_score) FROM sidewalk_samples",
                    )
                ),
                decimal_places,
            ),
        }
        signature_queries = {
            "curb_length_m": (
                "SELECT length_m FROM curb_segments ORDER BY segment_id"
            ),
            "dropped_curb_gap_m": (
                "SELECT gap_m FROM dropped_curb_candidates ORDER BY candidate_id"
            ),
            "sidewalk_measurements": (
                "SELECT width_m, slope_pct, width_score, slope_score, "
                "wheelability_score FROM sidewalk_samples ORDER BY sample_id"
            ),
            "sidewalk_width_strips": (
                "SELECT width_m FROM sidewalk_width_strips ORDER BY sample_id"
            ),
        }
        signatures = {
            name: _numeric_signature(
                connection.execute(query).fetchall(),
                decimal_places,
            )
            for name, query in signature_queries.items()
        }

    return {
        "feature_counts": feature_counts,
        "derived_counts": derived_counts,
        "rounded_sums": rounded_sums,
        "numeric_signatures_sha256": signatures,
    }


def load_baseline(path: str | Path) -> dict[str, Any]:
    """Load and minimally validate a versioned regression baseline."""

    baseline = json.loads(Path(path).read_text(encoding="utf-8"))
    if baseline.get("schema_version") != 1:
        raise ValueError("Unsupported verified-baseline schema version")
    if baseline.get("manual_review", {}).get("status") != "accepted":
        raise ValueError("The baseline has not been accepted by manual review")
    if not isinstance(baseline.get("expected"), dict):
        raise ValueError("Verified baseline is missing its expected summary")
    return baseline


def compare_summaries(
    expected: dict[str, Any],
    actual: dict[str, Any],
    *,
    absolute_tolerance: float = 1e-6,
) -> list[str]:
    """Return readable mismatches, treating expected as a required subset."""

    mismatches: list[str] = []

    def compare(expected_value: Any, actual_value: Any, key: str) -> None:
        if isinstance(expected_value, dict):
            if not isinstance(actual_value, dict):
                mismatches.append(f"{key}: expected an object")
                return
            for child_key, child_expected in expected_value.items():
                child_path = f"{key}.{child_key}" if key else child_key
                if child_key not in actual_value:
                    mismatches.append(f"{child_path}: missing")
                else:
                    compare(child_expected, actual_value[child_key], child_path)
            return
        if isinstance(expected_value, float):
            try:
                matches = math.isclose(
                    expected_value,
                    float(actual_value),
                    rel_tol=0.0,
                    abs_tol=absolute_tolerance,
                )
            except (TypeError, ValueError):
                matches = False
        else:
            matches = expected_value == actual_value
        if not matches:
            mismatches.append(
                f"{key}: expected {expected_value!r}, got {actual_value!r}"
            )

    compare(expected, actual, "")
    return mismatches


def check_geopackage(
    geopackage_path: str | Path,
    baseline_path: str | Path,
) -> list[str]:
    """Compare a private run with an accepted, coordinate-free baseline."""

    baseline = load_baseline(baseline_path)
    comparison = baseline.get("comparison", {})
    actual = summarise_geopackage(
        geopackage_path,
        decimal_places=int(comparison.get("decimal_places", 6)),
    )
    return compare_summaries(
        baseline["expected"],
        actual,
        absolute_tolerance=float(comparison.get("absolute_tolerance", 1e-6)),
    )
