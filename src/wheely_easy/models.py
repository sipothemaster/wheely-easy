"""Small dependency-free domain records used across pipeline stages."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot, isfinite


def _validate_finite(name: str, value: float) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")


@dataclass(frozen=True, slots=True)
class Coordinate2D:
    """A projected two-dimensional coordinate in the run CRS."""

    x: float
    y: float

    def __post_init__(self) -> None:
        _validate_finite("x", self.x)
        _validate_finite("y", self.y)

    def distance_to(self, other: Coordinate2D) -> float:
        """Return planar distance in the units of the configured CRS."""

        return hypot(other.x - self.x, other.y - self.y)


@dataclass(frozen=True, slots=True)
class CurbSegment:
    """A curb component using the active extraction method's coordinate order."""

    segment_id: str
    coordinates: tuple[Coordinate2D, ...]
    measured_length_m: float | None = None
    length_method: str = "polyline"

    def __post_init__(self) -> None:
        if not self.segment_id:
            raise ValueError("segment_id must not be empty")
        if len(self.coordinates) < 2:
            raise ValueError("a curb segment requires at least two coordinates")
        if self.measured_length_m is not None:
            _validate_finite("measured_length_m", self.measured_length_m)
            if self.measured_length_m < 0:
                raise ValueError("measured_length_m must not be negative")
        if not self.length_method:
            raise ValueError("length_method must not be empty")

    @property
    def length_m(self) -> float:
        """Return polyline length; the run CRS contract requires metres."""

        if self.measured_length_m is not None:
            return self.measured_length_m
        return sum(
            start.distance_to(end)
            for start, end in zip(self.coordinates, self.coordinates[1:], strict=False)
        )


@dataclass(frozen=True, slots=True)
class DroppedCurbCandidate:
    """A scored gap between two curb-segment endpoints."""

    candidate_id: str
    first_segment_id: str
    second_segment_id: str
    first_endpoint: Coordinate2D
    second_endpoint: Coordinate2D
    tangent_angle_deg: float | None
    confidence: float | None

    def __post_init__(self) -> None:
        if self.first_segment_id == self.second_segment_id:
            raise ValueError("a dropped-curb candidate must join distinct segments")
        if self.tangent_angle_deg is not None:
            _validate_finite("tangent_angle_deg", self.tangent_angle_deg)
            if not 0.0 <= self.tangent_angle_deg <= 90.0:
                raise ValueError("tangent_angle_deg must be between 0 and 90")
        if self.confidence is not None:
            _validate_finite("confidence", self.confidence)
            if not 0.0 <= self.confidence <= 1.0:
                raise ValueError("confidence must be between 0 and 1")

    @property
    def gap_m(self) -> float:
        return self.first_endpoint.distance_to(self.second_endpoint)

    @property
    def centre(self) -> Coordinate2D:
        return Coordinate2D(
            x=(self.first_endpoint.x + self.second_endpoint.x) / 2.0,
            y=(self.first_endpoint.y + self.second_endpoint.y) / 2.0,
        )


@dataclass(frozen=True, slots=True)
class SidewalkSample:
    """Raw and derived accessibility measures at one sidewalk location."""

    sample_id: str
    coordinate: Coordinate2D
    width_m: float | None
    longitudinal_grade_pct: float | None
    crossfall_pct: float | None
    coverage: float

    def __post_init__(self) -> None:
        for name in ("width_m", "longitudinal_grade_pct", "crossfall_pct"):
            value = getattr(self, name)
            if value is not None:
                _validate_finite(name, value)
        _validate_finite("coverage", self.coverage)
        if self.width_m is not None and self.width_m < 0:
            raise ValueError("width_m must not be negative")
        if not 0.0 <= self.coverage <= 1.0:
            raise ValueError("coverage must be between 0 and 1")
