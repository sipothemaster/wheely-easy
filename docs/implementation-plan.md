# Implementation plan

## Phase 1 — specification and scaffold

- [x] Define package boundary and stage order.
- [x] Define versioned configuration schema.
- [x] Document point-cloud, mesh, vector, and manifest contracts.
- [x] Establish private-data exclusions and synthetic-fixture policy.
- [x] Add dependency-free CLI validation and dry-run planning.
- [ ] Confirm public terminology.
- [x] Record provisional copyright, data-rights, and AI-assistance governance.
- [x] Confirm release authority and select the MIT License.

## Phase 2 — curb and dropped-curb core

- [x] Implement chunked LAS/LAZ reading.
- [x] Implement bounded tiled Z-range rasterization.
- [x] Reproduce the notebook skeleton-component and `regionprops` coordinate method.
- [x] Keep the ordered-graph alternative outside the active workflow.
- [ ] Reconcile segments across tile overlaps.
- [x] Generate and score dropped-curb candidates.
- [x] Export curb and candidate vector layers.
- [x] Freeze synthetic and private 200 m regression baselines.

## Phase 2b — unify the validated mesh-first workflow

- [x] Record that the Leica mesh combines road-related geometry including
  `Curbstone` and `RoadSurface`.
- [x] Record Leica slope-analysis, gridded-inspection, and LAS `intensity`
  provenance.
- [x] Replace the incorrect assumption that mesh selection cannot change curb
  extraction.
- [x] Expose the `mesh_test.ipynb` curb output as the primary curb segments for
  a mesh run.
- [x] Apply dropped-curb detection to those mesh-derived curb segments.
- [x] Relabel the currently migrated 25 filtered segments as curb segments, not
  independently extracted sidewalk segments.
- [x] Re-run the private notebook comparison and freeze mesh-first output counts.
- [x] Replace configuration version 1 with one paired Leica mesh/inspection
  input contract.
- [x] Make the gridded-inspection LAS the single active source for curb,
  dropped-curb, sidewalk, and scoring stages.
- [x] Add mesh/inspection overlap checks and separate private fingerprints.
- [x] Document the required upstream Leica operations for users.

## Phase 3 — curb-anchored sidewalk measurements and scoring

- [x] Migrate the downstream `mesh_test.ipynb` sidewalk-side selection method.
- [x] Migrate and freeze the notebook boundary and width method.
- [x] Read Leica-exported intensity as unsigned percent slope and exclude sentinel 65534.
- [x] Implement the notebook width/slope smoothsteps and null handling.
- [x] Complete visual researcher review of the current private sample.
- [ ] Validate numeric width and slope values against independent field/manual measurements.

## Deferred module — Python point-cloud-to-mesh preprocessing

This work is intentionally paused. Users currently prepare the combined mesh,
slope analysis, and gridded inspection in Leica. Leica-derived products remain
the only active input route.

- [ ] Define the configurable road-related class set; it must include the
  project mappings for `Curbstone` and `RoadSurface`.
- [ ] Add tiled cleaning, controlled downsampling, and normal estimation.
- [ ] Benchmark XY Delaunay/TIN, ball-pivoting, and Poisson reconstruction on
  the private 200 m sample.
- [ ] Add mesh cleanup and overlap reconciliation without smoothing away curb
  and dropped-curb geometry.
- [ ] Compute unsigned mesh slope in percent and create a configurable gridded
  inspection equivalent.
- [ ] Write an explicit `slope_pct` dimension and a documented notebook-
  compatibility mapping to LAS `intensity`.
- [ ] Compare geometry, curb/drop outputs, slope error, elapsed time, peak
  memory, and output size against Leica.
- [ ] Seek approval before enabling this phase in the default workflow.

## Deferred module — wheelability network

- [x] Segment sidewalks into directed edges.
- [x] Remove network generation from the active pipeline and public demonstration.
- [ ] Future: add dropped-curb transition nodes and crossing edges.
- [x] Preserve raw measures, confidence, and connectivity separately.
- [x] Retain the tested network module without calling it from the active workflow.
- [ ] Future: export optional GraphML.

## Phase 5 — public demonstration and release

- [x] Generate a procedural street fixture.
- [ ] Publish a clean end-to-end demonstration notebook.
- [x] Add CI, coverage, and linting checks.
- [ ] Add a documentation build.
- [x] Add approved case-study figures and accessibility text.
- [ ] Publish the first reproducible alpha release after maintainer review.

## Deferred module — Cyclone 3DR adapter

The adapter directory is retained, but implementation is paused and outside the current delivery scope.

- [ ] Select a classified `SCloud` or `SPoly` in Cyclone 3DR.
- [ ] Export a temporary LAS/LAZ or OBJ input.
- [ ] invoke the packaged Python CLI with `Execute()`.
- [ ] Import result polylines and points into named result groups.
- [ ] Add parameter dialog, progress reporting, and error handling.
- [ ] Test against supported Cyclone 3DR versions and license levels.
