from __future__ import annotations

import unittest

from wheely_easy.models import Coordinate2D
from wheely_easy.network.build import (
    NetworkScoringProfile,
    TraversableLink,
    build_directed_network,
)

PROFILE = NetworkScoringProfile(
    width_zero_m=1.0,
    width_full_m=2.0,
    grade_full_pct=2.0,
    grade_zero_pct=10.0,
)


class NetworkTests(unittest.TestCase):
    def test_nearby_endpoints_snap_into_one_node(self) -> None:
        links = (
            TraversableLink(
                "sidewalk-a",
                "sidewalk",
                (Coordinate2D(0.0, 0.0), Coordinate2D(5.0, 0.0)),
                width_m=1.5,
                longitudinal_grade_pct=2.0,
            ),
            TraversableLink(
                "sidewalk-b",
                "sidewalk",
                (Coordinate2D(5.04, 0.0), Coordinate2D(10.0, 0.0)),
                width_m=2.0,
                longitudinal_grade_pct=4.0,
            ),
        )

        result = build_directed_network(links, snap_tolerance_m=0.05, scoring=PROFILE)

        self.assertEqual(result.snapped_node_count, 3)
        self.assertEqual(result.directed_edge_count, 4)

    def test_reverse_edge_flips_signed_longitudinal_grade(self) -> None:
        link = TraversableLink(
            "slope",
            "sidewalk",
            (Coordinate2D(0.0, 0.0), Coordinate2D(2.0, 0.0)),
            width_m=1.5,
            longitudinal_grade_pct=6.0,
        )

        result = build_directed_network((link,), snap_tolerance_m=0.0, scoring=PROFILE)
        grades = sorted(
            edge["longitudinal_grade_pct"]
            for _, _, edge in result.graph.edges(data=True)
        )

        self.assertEqual(grades, [-6.0, 6.0])

    def test_unknown_measurements_remain_unknown_on_edges(self) -> None:
        crossing = TraversableLink(
            "crossing",
            "crossing",
            (Coordinate2D(0.0, 0.0), Coordinate2D(3.0, 0.0)),
            confidence=0.8,
        )

        result = build_directed_network((crossing,), snap_tolerance_m=0.0, scoring=PROFILE)
        statuses = {
            edge["score_status"] for _, _, edge in result.graph.edges(data=True)
        }

        self.assertEqual(statuses, {"unknown"})


if __name__ == "__main__":
    unittest.main()
