from __future__ import annotations

import unittest

import numpy as np

from wheely_easy.surface.raster import ZRangeAccumulator, compute_z_range


class RasterTests(unittest.TestCase):
    def test_z_range_and_support_are_aggregated_by_cell(self) -> None:
        points = np.asarray(
            [
                [0.01, 0.01, 10.00],
                [0.02, 0.02, 10.08],
                [1.01, 0.01, 20.00],
            ]
        )

        grid = compute_z_range(points, resolution_m=1.0)

        self.assertEqual(grid.shape, (1, 2))
        self.assertAlmostEqual(grid.values[0, 0], 0.08)
        self.assertEqual(grid.values[0, 1], 0.0)
        np.testing.assert_array_equal(grid.support_count, [[2, 1]])

    def test_pixel_conversion_uses_exact_resolution_and_cell_centres(self) -> None:
        points = np.asarray([[100.0, 200.0, 1.0], [101.0, 201.0, 2.0]])
        grid = compute_z_range(points, resolution_m=1.0)

        self.assertEqual(grid.pixel_centre(0, 0), (100.5, 200.5))
        self.assertEqual(grid.world_to_pixel(101.0, 201.0), (1, 1))

    def test_non_finite_points_are_ignored(self) -> None:
        points = np.asarray([[0.0, 0.0, 1.0], [np.nan, 0.0, 5.0]])
        grid = compute_z_range(points, resolution_m=0.1)

        self.assertEqual(grid.support_count[0, 0], 1)

    def test_accumulator_matches_one_shot_raster(self) -> None:
        first = np.asarray([[0.0, 0.0, 1.0], [0.0, 0.0, 1.1]])
        second = np.asarray([[1.0, 0.0, 2.0], [1.0, 0.0, 2.2]])
        accumulator = ZRangeAccumulator((0.0, 0.0, 1.0, 0.0), resolution_m=1.0)

        accumulator.update(first)
        accumulator.update(second)
        streamed = accumulator.finalize()
        one_shot = compute_z_range(np.vstack((first, second)), resolution_m=1.0)

        np.testing.assert_allclose(streamed.values, one_shot.values)
        np.testing.assert_array_equal(streamed.support_count, one_shot.support_count)

    def test_decimal_grid_centres_do_not_fragment_from_float_rounding(self) -> None:
        x_values = np.arange(0.05, 1.0, 0.1)
        points = np.asarray(
            [(x, 0.05, z) for x in x_values for z in (0.0, 0.1)]
        )

        grid = compute_z_range(points, resolution_m=0.1)

        self.assertEqual(np.count_nonzero(grid.support_count), len(x_values))
        self.assertTrue(np.allclose(grid.values[np.isfinite(grid.values)], 0.1))


if __name__ == "__main__":
    unittest.main()
