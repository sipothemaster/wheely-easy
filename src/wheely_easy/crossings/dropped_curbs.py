"""Deterministic dropped-curb candidate generation from true endpoints."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import acos, degrees
from typing import Literal

import numpy as np
from scipy.spatial import cKDTree

from wheely_easy.models import Coordinate2D, CurbSegment, DroppedCurbCandidate

EndpointSide = Literal["start", "end"]


@dataclass(frozen=True, slots=True)
class SegmentEndpoint:
    segment_id: str
    side: EndpointSide
    coordinate: Coordinate2D
    tangent_x: float
    tangent_y: float


def _endpoint_tangent(
    coordinates: tuple[Coordinate2D, ...],
    side: EndpointSide,
    sample_points: int,
) -> tuple[float, float]:
    """Reproduce the notebook's local PCA tangent at one endpoint."""

    if sample_points < 1:
        raise ValueError("tangent_sample_points must be positive")
    points = np.asarray([(point.x, point.y) for point in coordinates], dtype=np.float64)
    anchor = points[0] if side == "start" else points[-1]
    distances = np.hypot(points[:, 0] - anchor[0], points[:, 1] - anchor[1])
    indices = np.argsort(distances)[: min(sample_points, len(points))]
    local = points[indices] - points[indices].mean(axis=0)
    if len(local) < 2:
        raise ValueError("cannot estimate a tangent from fewer than two coordinates")
    covariance = local.T @ local / (len(local) - 1)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    tangent = eigenvectors[:, np.argmax(eigenvalues)]
    norm = float(np.linalg.norm(tangent))
    if norm == 0:
        raise ValueError("cannot estimate a tangent from coincident endpoint coordinates")
    return float(tangent[0] / norm), float(tangent[1] / norm)


def segment_endpoints(
    segments: Iterable[CurbSegment], *, tangent_sample_points: int = 10
) -> tuple[SegmentEndpoint, ...]:
    """Return two stable endpoint records per ordered curb segment."""

    endpoints: list[SegmentEndpoint] = []
    for segment in segments:
        for side, coordinate in (
            ("start", segment.coordinates[0]),
            ("end", segment.coordinates[-1]),
        ):
            tangent_x, tangent_y = _endpoint_tangent(
                segment.coordinates,
                side,
                tangent_sample_points,
            )
            endpoints.append(
                SegmentEndpoint(
                    segment_id=segment.segment_id,
                    side=side,
                    coordinate=coordinate,
                    tangent_x=tangent_x,
                    tangent_y=tangent_y,
                )
            )
    return tuple(endpoints)


def _parallel_angle_deg(first: SegmentEndpoint, second: SegmentEndpoint) -> float:
    dot = abs(first.tangent_x * second.tangent_x + first.tangent_y * second.tangent_y)
    return degrees(acos(float(np.clip(dot, 0.0, 1.0))))


def _provisional_confidence(
    gap_m: float,
    angle_deg: float,
    *,
    gap_min_m: float,
    gap_max_m: float,
    max_angle_deg: float,
) -> float:
    """Return a transparent baseline score pending labelled calibration."""

    gap_mid = (gap_min_m + gap_max_m) / 2.0
    gap_half_range = (gap_max_m - gap_min_m) / 2.0
    gap_score = 1.0 - abs(gap_m - gap_mid) / gap_half_range
    angle_score = 1.0 if max_angle_deg == 0 else 1.0 - angle_deg / max_angle_deg
    return float(np.clip((gap_score + angle_score) / 2.0, 0.0, 1.0))


def detect_dropped_curb_candidates(
    segments: Iterable[CurbSegment],
    *,
    gap_min_m: float,
    gap_max_m: float,
    max_tangent_angle_deg: float,
    endpoint_neighbour_count: int = 1,
    tangent_sample_points: int = 10,
) -> tuple[DroppedCurbCandidate, ...]:
    """Reproduce the notebook endpoint-gap and tangent consistency method."""

    if not 0 < gap_min_m < gap_max_m:
        raise ValueError("gap bounds must satisfy 0 < gap_min_m < gap_max_m")
    if not 0 <= max_tangent_angle_deg <= 90:
        raise ValueError("max_tangent_angle_deg must be in [0, 90]")
    if endpoint_neighbour_count < 1:
        raise ValueError("endpoint_neighbour_count must be positive")

    endpoints = segment_endpoints(segments, tangent_sample_points=tangent_sample_points)
    if len(endpoints) < 2:
        return ()

    coordinates = np.asarray(
        [(endpoint.coordinate.x, endpoint.coordinate.y) for endpoint in endpoints],
        dtype=np.float64,
    )
    tree = cKDTree(coordinates)
    seen: set[tuple[int, int]] = set()
    candidates: list[DroppedCurbCandidate] = []

    for first_index, coordinate in enumerate(coordinates):
        neighbour_total = min(len(endpoints), endpoint_neighbour_count + 1)
        distances, indices = tree.query(coordinate, k=neighbour_total)
        ranked = [
            (float(distance), int(index))
            for distance, index in zip(
                np.atleast_1d(distances)[1:],
                np.atleast_1d(indices)[1:],
                strict=True,
            )
        ]

        for gap_m, second_index in ranked:
            pair = tuple(sorted((first_index, second_index)))
            if pair in seen:
                continue
            seen.add(pair)
            first, second = endpoints[pair[0]], endpoints[pair[1]]
            if first.segment_id == second.segment_id:
                continue
            if not gap_min_m <= gap_m <= gap_max_m:
                continue

            angle_deg = _parallel_angle_deg(first, second)
            if angle_deg > max_tangent_angle_deg:
                continue

            endpoint_names = sorted(
                (f"{first.segment_id}:{first.side}", f"{second.segment_id}:{second.side}")
            )
            candidate_id = f"drop:{endpoint_names[0]}--{endpoint_names[1]}"
            candidates.append(
                DroppedCurbCandidate(
                    candidate_id=candidate_id,
                    first_segment_id=first.segment_id,
                    second_segment_id=second.segment_id,
                    first_endpoint=first.coordinate,
                    second_endpoint=second.coordinate,
                    tangent_angle_deg=angle_deg,
                    confidence=_provisional_confidence(
                        gap_m,
                        angle_deg,
                        gap_min_m=gap_min_m,
                        gap_max_m=gap_max_m,
                        max_angle_deg=max_tangent_angle_deg,
                    ),
                )
            )

    return tuple(sorted(candidates, key=lambda candidate: candidate.candidate_id))
