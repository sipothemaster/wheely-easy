# Validation log

This log records reproducible public checks and non-sensitive summaries of private tests. It contains no private paths or source coordinates.

## 2026-08-18 — public synthetic street

- 3,800 procedurally generated XYZ points;
- 0.10 m raster resolution and the notebook-compatible method;
- two expected curb components separated by one 2 m class break;
- result: 2 curb components and 1 dropped-curb candidate;
- retained network-module contract: 4 nodes and 4 directed sidewalk edges, tested separately and excluded from the active workflow;
- complete unit suite: 49 passing tests after migration of the mesh notebook's
  curb-anchored measurement cells.

## 2026-08-18 — private selected curb subset

- 637,249 input points, read from the existing private workspace without copying them into the repository;
- 200.0 m by 102.85 m extent; the LAS header contains no CRS, so the established project CRS must be supplied explicitly;
- 0.10 m raster resolution, 0.025 m strict Z-range threshold, more than 10 pixels per component, and minimum notebook bounding-box length of 4 m;
- dropped-curb gap of 1.5–5.0 m, one nearest endpoint, local PCA over 10 component coordinates, and maximum tangent angle of 10 degrees;
- `EDA_Selected.ipynb` baseline: 390 connected components, 51 components over 10 pixels, 20 long curb components, and 6 dropped-curb pairs;
- regression-only package result: the same 20 long curb components and 6 dropped-curb pairs;
- all 6 package candidates matched the 6 notebook candidates spatially.

This remains a regression reference for `EDA_Selected.ipynb`; it is no longer
the active CLI input route. The unified executable baseline is the Leica
mesh/gridded-inspection result recorded below.

The comparison is reproducible with `scripts/compare_notebook_curb_baseline.py`. The script accepts a private LAS path and emits aggregate counts and match distances only; it does not write coordinates or derived data unless the optional private diagnostic plot is requested.

## 2026-08-18 — private selected road-surface subset

- 33,002,838 points over an approximately 200 m by 101 m extent;
- `EDA_Sidewalk.ipynb` reports a corrected road-height mean of 0.002314 m and sigma of 0.025560 m, then defines road and sidewalk masks relative to that sigma;
- the notebook does not record reference sidewalk widths, longitudinal grades, crossfalls, or wheelability scores.

The road-surface notebook supplies classification provenance but not a quantitative baseline for the sidewalk-measurement and scoring modules. Its method will be migrated directly before any alternative approach is introduced.

## 2026-08-18 – historical executable point-cloud workflow

- the real CLI completed on the private selected curb subset;
- output: 20 curb components and 6 dropped-curb candidates;
- GeoPackage layers: `curb_segments`, `dropped_curb_candidates`, and `dropped_curbs`;
- sidewalk and wheelability stages were recorded as `not-run` rather than invoking unvalidated package prototypes;
- the manifest stores a SHA-256 input fingerprint and does not contain the private input filename or absolute path.

## 2026-08-18 – superseded single-input mesh check

- the available selected road-surface mesh covers approximately the same 200 m by 100 m area;
- 356,802 vertices and 118,934 faces;
- vertex-only rasterization populated 60,863 cells at 0.10 m resolution;
- 1,119 cells exceeded the strict 0.025 m Z-range threshold, but none formed a notebook component containing more than 10 pixels;
- result: 0 retained curb components and 0 dropped-curb candidates.

The interpretation originally attached to this check was incorrect. The OBJ
was produced in Leica from combined road-related geometry including Curbstone
and RoadSurface, not from an isolated RoadSurface class. The zero-component
result shows only that this vertex-only application of the
`EDA_Selected.ipynb` raster did not reproduce the `mesh_test.ipynb` mesh route;
it does not justify keeping mesh out of curb extraction. The check is retained
as a negative result, and the separate-input conclusion is superseded by the
mesh-first contract in `docs/mesh-workflow.md`.

## 2026-08-19 – private Leica inspected-mesh migration

- selected Leica surface sample: 478,862 points;
- intensity percentiles: 1% = 1, median = 6, 75% = 10, 95% = 22, 99% = 80;
- the confirmed sentinel 65534 occurs once and is excluded exactly; other high values are retained because the notebook uses values above 40% as curb/step evidence;
- saved notebook intermediates: 353 connected components, 58 components over 10 pixels, and 41 length-filtered segments;
- package result: the same 353, 58, and 41 counts, with the saved first-segment coordinates also reproduced;
- deterministic side vote result: 25 retained curb segments, 654 curb-anchored
  sample locations, 650 valid width strips, and 620 valid slope/wheelability
  values;
- width median 4.1476 m, valid range 0.0910–9.9989 m;
- slope median 7%, valid range 1–155%;
- wheelability median 0.3164, valid range 0–1.

The notebook did not save its final width/slope arrays, so the final sample counts and distributions are a new deterministic regression baseline rather than a claim of comparison with previously stored outputs.

## 2026-08-19 – unified Leica mesh/gridded-inspection workflow

- configuration schema version 2 requires one combined road-corridor OBJ/PLY
  mesh and its paired Leica gridded-inspection LAS/LAZ;
- private mesh: 356,802 vertices and 118,934 faces;
- paired gridded inspection: 478,862 points;
- confirmed Leica gridded-inspection horizontal and vertical step: 0.10 m,
  matching the Python curb-evidence raster;
- all curb, dropped-curb, sidewalk, and scoring stages read the same inspection
  LAS; the mesh supplies paired-product validation and provenance;
- notebook-compatible curb result: 353 connected components, 58 components over
  10 pixels, and 41 exported coordinate-order curb segments;
- dropped-curb input: 34 components with bounding-box diagonal at least 3 m;
- dropped-curb result: 13 candidates, matching the saved `mesh_test.ipynb`
  output count without importing the separate tangent-angle rule;
- sidewalk result: 25 retained curb anchors, 654 samples, 650 valid width strips,
  and 620 scored samples;
- GeoPackage layers: `curb_segments`, `dropped_curb_candidates`,
  `dropped_curbs`, `sidewalk_samples`, and `sidewalk_width_strips`;
- the manifest records separate SHA-256 fingerprints for mesh and inspection
  inputs and contains no private absolute paths;
- complete suite: 49 passing tests, including validation that the Leica
  inspection step and Python curb raster remain aligned at 0.10 m.

## 2026-08-19 – researcher manual review and frozen baseline

- the researcher reviewed the full overview, all 41 curb-segment panels, all
  13 dropped-curb candidate panels, and the sidewalk score overview;
- curb, dropped-curb, width, slope, and wheelability outputs were all accepted
  as matching the expected result for this sample;
- the accepted regression record is stored as a coordinate-free JSON fixture;
- it contains feature counts, rounded aggregate sums, and SHA-256 signatures of
  numeric result sequences rounded to six decimal places;
- it contains no coordinates, source paths, input fingerprints, LAS, mesh, or
  GeoPackage data;
- `scripts/check_verified_baseline.py` compares any local private run with this
  accepted result and returns a non-zero status if an output changes.
- with the private baseline enabled, the complete suite currently reports 52
  passing tests with no skips.

Run the private regression check locally with:

```powershell
python scripts/check_verified_baseline.py `
  --geopackage path/to/private/wheely_easy.gpkg
```

This validates reproducibility for the reviewed sample. It does not establish
accuracy or transferability for other streets, acquisition conditions, or
Leica processing settings.
