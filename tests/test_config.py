from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from wheely_easy.config import load_config
from wheely_easy.errors import ConfigurationError

ROOT = Path(__file__).resolve().parents[1]


class ConfigTests(unittest.TestCase):
    def test_default_config_describes_one_paired_leica_mesh_product(self) -> None:
        config = load_config(ROOT / "configs" / "default.toml")

        self.assertEqual(config.schema_version, 2)
        self.assertEqual(config.input.mesh_path.name, "road-corridor.obj")
        self.assertEqual(
            config.input.inspection_path.name,
            "road-corridor-slope-grid.laz",
        )
        self.assertEqual(config.input.crs, "EPSG:32630")
        self.assertEqual(config.input.slope_attribute, "intensity")
        self.assertEqual(config.input.slope_unit, "percent")
        self.assertEqual(config.input.inspection_grid_step_m, 0.10)
        self.assertEqual(config.curb.slope_threshold_pct, 40.0)
        self.assertEqual(config.dropped_curb.endpoint_neighbour_count, 1)
        self.assertEqual(config.scoring.missing_policy, "unknown")

    def test_path_check_fails_for_placeholder_mesh(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "input.mesh_path does not exist"):
            load_config(ROOT / "configs" / "default.toml", check_paths=True)

    def test_example_uses_explicit_leica_inspection_values(self) -> None:
        config = load_config(ROOT / "configs" / "example-mesh.toml")

        self.assertEqual(
            config.input.inspection_path.name,
            "example-road-corridor-slope-grid.laz",
        )
        self.assertEqual(config.input.slope_attribute, "intensity")
        self.assertEqual(config.input.slope_unit, "percent")
        self.assertEqual(config.input.slope_invalid_values, (65534.0,))

    def test_inverted_gap_range_is_rejected(self) -> None:
        source = (ROOT / "configs" / "default.toml").read_text(encoding="utf-8")
        invalid = source.replace("gap_min_m = 1.5", "gap_min_m = 7.0")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.toml"
            path.write_text(invalid, encoding="utf-8")
            with self.assertRaisesRegex(ConfigurationError, "gap_min_m"):
                load_config(path)

    def test_inspection_and_python_grid_steps_must_match(self) -> None:
        source = (ROOT / "configs" / "default.toml").read_text(encoding="utf-8")
        invalid = source.replace("inspection_grid_step_m = 0.10", "inspection_grid_step_m = 0.20")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid-grid.toml"
            path.write_text(invalid, encoding="utf-8")
            with self.assertRaisesRegex(ConfigurationError, "must match"):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
