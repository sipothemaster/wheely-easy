# Methodology contract

## Scope

Wheely Easy uses a unified mesh-first workflow. Users first build a combined
road-corridor mesh in Leica from the road-related classified geometry required
to retain curb boundaries, explicitly including `Curbstone` and `RoadSurface`.
They then run Leica slope analysis in percent and create a coarser gridded
inspection. The exported gridded-inspection LAS is the single analysis source
for all active Python stages.

The project concern is that a pretrained road classifier developed mainly for
United States road environments may not transfer perfectly to United Kingdom
streets. This is a research hypothesis supplied by the project, not an
independently verified description of Leica's proprietary training corpus.

Python mesh construction, directed-network generation, and Cyclone 3DR plugin
work are outside the active workflow.

## Active stage order

1. Read the paired OBJ/PLY mesh and gridded-inspection LAS/LAZ.
2. Confirm that their XY bounds overlap and retain privacy-safe fingerprints.
3. Read the configured unsigned percent-slope attribute from the inspection
   LAS; the current research export stores it in `intensity`. The confirmed
   Leica inspection step is 0.10 m in both grid directions.
4. Build the curb-evidence raster and extract its skeleton components.
5. Export length-filtered curb segments.
6. Detect dropped-curb candidates from nearest curb-segment endpoints.
7. Filter curb anchors, select the sidewalk side, and measure width and local
   slope.
8. Calculate width, slope, and composite wheelability scores.
9. Write GeoPackage layers, a manifest, and a run summary.

See [`leica-preparation.md`](leica-preparation.md) for the required upstream
Leica operations.

## Curb evidence and curb segments

The active curb implementation applies the following operations:

- exclude configured invalid slope values such as `65534`;
- retain slope values strictly greater than 40%;
- rasterize them at 0.10 m;
- dilate with a 2 by 2 footprint;
- skeletonize and label with eight-neighbour connectivity;
- retain components containing more than 10 pixels;
- convert `regionprops` coordinates into the configured world-coordinate system;
- retain coordinate-order polylines at least 3 m long whose first/last points
  are at least 1 m apart.

The private sample produces 353 connected components, 58 components over the
pixel threshold, and 41 exported curb segments.

## Dropped-curb candidates

Dropped-curb candidates are generated as follows:

- start from the 58 curb components over the pixel threshold;
- retain components whose world-coordinate bounding-box diagonal is at least
  3 m (34 components in the private sample);
- use the first and last `regionprops` coordinates as endpoints;
- query only the single nearest other endpoint;
- reject the pair if that endpoint belongs to the same component;
- retain gaps from 1.5 m to 5.0 m inclusive;
- deduplicate pairs using `first_index < second_index`.

The active method does not calculate or filter by tangent angle and does not
calculate confidence. Those exported attributes therefore remain null. The
private sample produces 13 dropped-curb candidates.

## Curb-anchored sidewalk measurements

Sidewalk measurements are anchored on the retained curb segments:

- reject curb segments when more than 40% of 1 m probes lack grid support on
  either side;
- reject central-island-like segments when more than 40% of 10 m probes have
  support on both sides;
- choose the sidewalk side using a 15-sample elevation vote at 0.3 m;
- sample every fifth curb coordinate;
- measure width as the furthest gridded point in the selected 10 m by 0.3 m
  strip;
- take median Leica slope within 0.2 m of the curb-boundary midpoint;
- calculate the width score over 1–2 m and the slope score over 2–10%;
- multiply the two component scores for wheelability.

The side-selection vote uses a fixed seed of zero for reproducibility. The
private sample retains 25 sidewalk-anchor curb segments, 654 sample locations,
650 valid width strips, and 620 valid slope/wheelability measurements.

The measured slope is unsigned. The workflow does not invent a direction or
separate longitudinal grade from crossfall. Unknown measurements remain null.

## Validation requirements

Validation combines:

- public unit and synthetic tests;
- the private reviewed 200 m sample;
- manual curb, dropped-curb, width, and slope checks;
- a future larger-area performance/generalisation benchmark.

All stochastic operations must accept a seed. Changes to the Leica preparation,
inspection grid, thresholds, coordinate conversion, or segment ordering require
an explicit comparison with the accepted baseline before becoming defaults.
