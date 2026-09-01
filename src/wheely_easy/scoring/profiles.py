"""Transparent, versioned accessibility component scoring."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WheelabilityScore:
    width_score: float | None
    grade_score: float | None
    composite_score: float | None
    status: str


def smoothstep(value: float, lower: float, upper: float) -> float:
    """Map a value smoothly from zero at ``lower`` to one at ``upper``."""

    if lower >= upper:
        raise ValueError("lower must be less than upper")
    fraction = min(1.0, max(0.0, (value - lower) / (upper - lower)))
    return 3.0 * fraction**2 - 2.0 * fraction**3


def score_width(width_m: float | None, *, zero_m: float, full_m: float) -> float | None:
    if width_m is None:
        return None
    if width_m < 0:
        raise ValueError("width_m must not be negative")
    return smoothstep(width_m, zero_m, full_m)


def score_grade(
    longitudinal_grade_pct: float | None,
    *,
    full_pct: float,
    zero_pct: float,
) -> float | None:
    if longitudinal_grade_pct is None:
        return None
    return 1.0 - smoothstep(abs(longitudinal_grade_pct), full_pct, zero_pct)


def score_wheelability(
    *,
    width_m: float | None,
    longitudinal_grade_pct: float | None,
    width_zero_m: float,
    width_full_m: float,
    grade_full_pct: float,
    grade_zero_pct: float,
    missing_policy: str = "unknown",
) -> WheelabilityScore:
    """Score width and grade while preserving explicit missingness."""

    if missing_policy not in {"unknown", "zero"}:
        raise ValueError("missing_policy must be 'unknown' or 'zero'")
    width = score_width(width_m, zero_m=width_zero_m, full_m=width_full_m)
    grade = score_grade(
        longitudinal_grade_pct,
        full_pct=grade_full_pct,
        zero_pct=grade_zero_pct,
    )
    if width is None or grade is None:
        if missing_policy == "unknown":
            return WheelabilityScore(width, grade, None, "unknown")
        width = 0.0 if width is None else width
        grade = 0.0 if grade is None else grade
        return WheelabilityScore(width, grade, width * grade, "scored-with-missing-as-zero")
    return WheelabilityScore(width, grade, width * grade, "scored")
