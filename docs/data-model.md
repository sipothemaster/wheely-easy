# Data model and file contract

## Configuration version

The unified mesh workflow uses TOML configuration schema version 2. Version 1
described the superseded separate Curbstone/RoadSurface executable contract and
is intentionally rejected.

## Coordinate reference system

Every run requires a projected CRS whose horizontal unit is metres. It is
supplied explicitly and written to every spatial output. OBJ/PLY may not retain
reliable CRS metadata, so the user must confirm that the mesh and inspection LAS
use the configured CRS and coordinate units.

## Paired inputs

### `input.mesh_path`

OBJ or PLY triangle mesh built in Leica from the combined road-related geometry,
including `Curbstone` and `RoadSurface`. The executable reads its vertices,
faces, and bounds, checks overlap with the inspection LAS, and records a private
fingerprint. It does not currently recalculate slope from the mesh.

### `input.inspection_path`

LAS/LAZ gridded inspection produced from that same mesh after Leica slope
analysis. This is the single numerical/geometry analysis source for curb,
dropped-curb, sidewalk width/slope, and scoring.

The confirmed Leica gridded-inspection horizontal and vertical step is 0.10 m.
Configuration records it as `input.inspection_grid_step_m = 0.10`; schema
validation requires it to match the 0.10 m Python curb-evidence raster.

Required dimensions are X, Y, Z, and the configured slope attribute. In the
research baseline:

- `slope_attribute = "intensity"`;
- `slope_unit = "percent"`;
- `slope_invalid_values = [65534]`.

Here `intensity` is derived Leica slope magnitude, not raw laser-return
intensity. The value is unsigned.

## Canonical GeoPackage layers

| Layer | Geometry | Active content |
| --- | --- | --- |
| `curb_segments` | LineString | 3 m coordinate-order mesh-inspection curb segments |
| `dropped_curb_candidates` | LineString | Notebook nearest-endpoint gaps; angle/confidence are null |
| `dropped_curbs` | Point | Candidate gap centres |
| `sidewalk_samples` | Point | Curb anchors with width, unsigned slope, and scores |
| `sidewalk_width_strips` | LineString | Valid curb-to-boundary width measurements |

`sidewalk_samples` stores `width_m`, `slope_pct`, `width_score`, `slope_score`,
and `wheelability_score`. A separate sidewalk polygon/centreline is not claimed
by this notebook-compatible stage.

Network layers, `sidewalk_segments`, and `sidewalk_boundaries` are not generated
by the active workflow.

## Run manifest

Every completed run writes `run-manifest.json` with:

- package and schema version;
- normalized parameters and CRS;
- separate SHA-256 fingerprints for mesh and inspection inputs;
- one combined input identifier;
- stage durations and record counts;
- warnings and output file names.

Private filenames and absolute paths are replaced by logical identifiers.
