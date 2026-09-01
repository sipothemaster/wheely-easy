from __future__ import annotations

import unittest

from wheely_easy.surface.tiling import Bounds2D, iter_tiles


class TilingTests(unittest.TestCase):
    def test_tiles_cover_bounds_and_clip_overlap(self) -> None:
        bounds = Bounds2D(0.0, 0.0, 250.0, 120.0)
        tiles = list(iter_tiles(bounds, tile_size_m=100.0, overlap_m=5.0))

        self.assertEqual(len(tiles), 6)
        self.assertEqual(tiles[0].tile_id, "tile-r0000-c0000")
        self.assertEqual(tiles[0].core, Bounds2D(0.0, 0.0, 100.0, 100.0))
        self.assertEqual(tiles[0].buffered, Bounds2D(0.0, 0.0, 105.0, 105.0))
        self.assertEqual(tiles[-1].core, Bounds2D(200.0, 100.0, 250.0, 120.0))
        self.assertEqual(tiles[-1].buffered, Bounds2D(195.0, 95.0, 250.0, 120.0))

    def test_overlap_must_be_less_than_half_tile(self) -> None:
        with self.assertRaisesRegex(ValueError, "half"):
            list(
                iter_tiles(
                    Bounds2D(0.0, 0.0, 10.0, 10.0),
                    tile_size_m=10.0,
                    overlap_m=5.0,
                )
            )


if __name__ == "__main__":
    unittest.main()
