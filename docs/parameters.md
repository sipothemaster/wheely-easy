# Parameter registry

Configuration schema version 2 preserves the executable values in
`mesh_test.ipynb`. The Leica gridded-inspection horizontal and vertical step is
confirmed as 0.10 m. These are research parameters, not universal definitions.

## Curb extraction

| Parameter | Baseline | Notebook meaning |
| --- | ---: | --- |
| `grid_size_m` | 0.10 | Raster used for high-slope curb evidence |
| `slope_threshold_pct` | 40 | Keep valid Leica slope values strictly above this value |
| `dilation_size_pixels` | 2 | Square dilation footprint size |
| `component_pixel_threshold` | 10 | Keep components containing more than 10 pixels |
| `min_segment_length_m` | 3.0 | Minimum coordinate-order polyline length |
| `min_endpoint_separation_m` | 1.0 | Reject near-closed components |

The 0.10 m Python raster intentionally matches the confirmed 0.10 m Leica
gridded-inspection step. Both values are recorded separately so provenance and
analysis resolution remain explicit.

## Dropped-curb detection

| Parameter | Baseline | Notebook meaning |
| --- | ---: | --- |
| `min_segment_bbox_diagonal_m` | 3.0 | Endpoint-eligible component size |
| `gap_min_m` | 1.5 | Minimum retained endpoint gap |
| `gap_max_m` | 5.0 | Maximum retained endpoint gap |
| `endpoint_neighbour_count` | 1 | Query only the single nearest endpoint |

This branch has no tangent-angle threshold and no confidence model because
`mesh_test.ipynb` does not use them.

## Sidewalk measurement

| Parameter | Baseline | Notebook meaning |
| --- | ---: | --- |
| `sample_gap_coordinates` | 5 | Sample every fifth curb coordinate |
| `local_window_points` | 10 | Local curb direction window |
| `near_probe_distance_m` | 1.0 | Two-sided support probe distance |
| `long_probe_distance_m` | 10.0 | Central-island probe distance |
| `probe_radius_m` | 0.20 | Support query radius |
| `rejection_ratio` | 0.40 | Segment rejection threshold |
| `side_vote_samples` | 15 | Random locations used for the side vote |
| `side_probe_distance_m` | 0.30 | Elevation side-vote offset |
| `max_search_width_m` | 10.0 | Width-strip search limit |
| `strip_half_width_m` | 0.30 | Tangential half-width of the strip |
| `slope_radius_m` | 0.20 | Midpoint slope query radius |
| `random_seed` | 0 | Reproducible replacement for unseeded notebook voting |

## Scoring

- width score transitions from 0 at 1.0 m to 1 at 2.0 m;
- slope score transitions from 1 at 2% to 0 at 10%;
- wheelability is their product;
- missing measurements remain unknown;
- raw measurements and component scores are always exported.
