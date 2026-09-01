"""Directed wheelability graph construction from measured traversable links."""

from __future__ import annotations

from dataclasses import dataclass
from math import floor
from typing import Literal

import networkx as nx

from wheely_easy.models import Coordinate2D
from wheely_easy.scoring.profiles import score_wheelability

LinkKind = Literal["sidewalk", "crossing", "transition"]


@dataclass(frozen=True, slots=True)
class TraversableLink:
    """A measured link before endpoint snapping and directional expansion."""

    link_id: str
    kind: LinkKind
    coordinates: tuple[Coordinate2D, ...]
    width_m: float | None = None
    longitudinal_grade_pct: float | None = None
    crossfall_pct: float | None = None
    confidence: float = 1.0
    bidirectional: bool = True

    def __post_init__(self) -> None:
        if not self.link_id:
            raise ValueError("link_id must not be empty")
        if len(self.coordinates) < 2:
            raise ValueError("a traversable link requires at least two coordinates")
        if self.width_m is not None and self.width_m < 0:
            raise ValueError("width_m must not be negative")
        if not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be in [0, 1]")


@dataclass(frozen=True, slots=True)
class NetworkScoringProfile:
    width_zero_m: float
    width_full_m: float
    grade_full_pct: float
    grade_zero_pct: float
    missing_policy: str = "unknown"


@dataclass(frozen=True, slots=True)
class NetworkBuildResult:
    graph: nx.MultiDiGraph
    source_link_count: int
    snapped_node_count: int
    directed_edge_count: int


class _NodeSnapper:
    def __init__(self, tolerance_m: float) -> None:
        if tolerance_m < 0:
            raise ValueError("snap_tolerance_m must not be negative")
        self.tolerance_m = tolerance_m
        self.coordinates: dict[str, Coordinate2D] = {}
        self._exact: dict[tuple[float, float], str] = {}
        self._buckets: dict[tuple[int, int], list[str]] = {}

    def _bucket(self, coordinate: Coordinate2D) -> tuple[int, int]:
        return (
            floor(coordinate.x / self.tolerance_m),
            floor(coordinate.y / self.tolerance_m),
        )

    def add(self, coordinate: Coordinate2D) -> str:
        if self.tolerance_m == 0:
            key = (coordinate.x, coordinate.y)
            existing = self._exact.get(key)
            if existing is not None:
                return existing
            node_id = f"node-{len(self.coordinates) + 1:06d}"
            self.coordinates[node_id] = coordinate
            self._exact[key] = node_id
            return node_id

        bucket = self._bucket(coordinate)
        candidates: list[str] = []
        for row_offset in (-1, 0, 1):
            for column_offset in (-1, 0, 1):
                candidates.extend(
                    self._buckets.get(
                        (bucket[0] + column_offset, bucket[1] + row_offset),
                        (),
                    )
                )
        nearby = [
            node_id
            for node_id in candidates
            if coordinate.distance_to(self.coordinates[node_id]) <= self.tolerance_m
        ]
        if nearby:
            return min(nearby)

        node_id = f"node-{len(self.coordinates) + 1:06d}"
        self.coordinates[node_id] = coordinate
        self._buckets.setdefault(bucket, []).append(node_id)
        return node_id


def _edge_attributes(
    link: TraversableLink,
    *,
    direction: str,
    grade_pct: float | None,
    coordinates: tuple[Coordinate2D, ...],
    scoring: NetworkScoringProfile,
) -> dict[str, object]:
    score = score_wheelability(
        width_m=link.width_m,
        longitudinal_grade_pct=grade_pct,
        width_zero_m=scoring.width_zero_m,
        width_full_m=scoring.width_full_m,
        grade_full_pct=scoring.grade_full_pct,
        grade_zero_pct=scoring.grade_zero_pct,
        missing_policy=scoring.missing_policy,
    )
    return {
        "edge_id": f"{link.link_id}:{direction}",
        "source_link_id": link.link_id,
        "kind": link.kind,
        "direction": direction,
        "coordinates": tuple((point.x, point.y) for point in coordinates),
        "width_m": link.width_m,
        "longitudinal_grade_pct": grade_pct,
        "crossfall_pct": link.crossfall_pct,
        "confidence": link.confidence,
        "width_score": score.width_score,
        "grade_score": score.grade_score,
        "wheelability_score": score.composite_score,
        "score_status": score.status,
    }


def build_directed_network(
    links: tuple[TraversableLink, ...],
    *,
    snap_tolerance_m: float,
    scoring: NetworkScoringProfile,
) -> NetworkBuildResult:
    """Snap link endpoints and create direction-aware graph edges."""

    snapper = _NodeSnapper(snap_tolerance_m)
    endpoints: dict[tuple[str, str], str] = {}
    for link in sorted(links, key=lambda item: item.link_id):
        endpoints[(link.link_id, "start")] = snapper.add(link.coordinates[0])
        endpoints[(link.link_id, "end")] = snapper.add(link.coordinates[-1])

    graph = nx.MultiDiGraph()
    for node_id, coordinate in snapper.coordinates.items():
        graph.add_node(node_id, x=coordinate.x, y=coordinate.y)

    for link in sorted(links, key=lambda item: item.link_id):
        start = endpoints[(link.link_id, "start")]
        end = endpoints[(link.link_id, "end")]
        forward = _edge_attributes(
            link,
            direction="forward",
            grade_pct=link.longitudinal_grade_pct,
            coordinates=link.coordinates,
            scoring=scoring,
        )
        graph.add_edge(start, end, key=forward["edge_id"], **forward)

        if link.bidirectional:
            reverse_grade = (
                None
                if link.longitudinal_grade_pct is None
                else -link.longitudinal_grade_pct
            )
            reverse = _edge_attributes(
                link,
                direction="reverse",
                grade_pct=reverse_grade,
                coordinates=tuple(reversed(link.coordinates)),
                scoring=scoring,
            )
            graph.add_edge(end, start, key=reverse["edge_id"], **reverse)

    return NetworkBuildResult(
        graph=graph,
        source_link_count=len(links),
        snapped_node_count=graph.number_of_nodes(),
        directed_edge_count=graph.number_of_edges(),
    )
