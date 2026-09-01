from __future__ import annotations

import unittest
from pathlib import Path

from wheely_easy.config import load_config
from wheely_easy.pipeline import build_plan

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_mesh_inspection_plan_has_unified_stage_order(self) -> None:
        config = load_config(ROOT / "configs" / "default.toml")
        plan = build_plan(config)

        self.assertEqual(plan.input_kind, "leica-mesh-gridded-inspection")
        self.assertEqual(
            [stage.name for stage in plan.stages],
            [
                "validate-mesh",
                "read-inspection",
                "curb-evidence",
                "curb-segments",
                "dropped-curbs",
                "sidewalks",
                "wheelability",
                "export",
            ],
        )
        guidance = " ".join(plan.input_guidance)
        self.assertIn("Curbstone and RoadSurface", guidance)
        self.assertIn("single analysis source", guidance)


if __name__ == "__main__":
    unittest.main()
