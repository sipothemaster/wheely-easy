from __future__ import annotations

import unittest
from pathlib import Path

from wheely_easy.config import load_config
from wheely_easy.validation.manifest import create_manifest

ROOT = Path(__file__).resolve().parents[1]


class ManifestTests(unittest.TestCase):
    def test_private_absolute_paths_are_replaced(self) -> None:
        config = load_config(ROOT / "configs" / "default.toml")
        manifest = create_manifest(config, input_id="private-benchmark-200m")
        payload = manifest.to_dict()

        self.assertEqual(
            payload["configuration"]["input"]["inspection_path"],
            "private-benchmark-200m",
        )
        self.assertEqual(
            payload["configuration"]["input"]["mesh_path"],
            "configured-road-corridor-mesh",
        )
        self.assertEqual(payload["configuration"]["output"]["directory"], ".")
        self.assertNotIn(str(config.input.mesh_path), str(payload))
        self.assertNotIn(str(config.input.inspection_path), str(payload))


if __name__ == "__main__":
    unittest.main()
