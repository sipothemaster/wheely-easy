# Preparing Wheely Easy inputs in Leica Cyclone 3DR

Wheely Easy does not currently construct a mesh in Python. Users must first
prepare one combined road-corridor mesh and one matching gridded-inspection
LAS/LAZ in Leica Cyclone 3DR. Both files must come from the same processing run.

Command names can vary slightly between Cyclone 3DR versions and licence
editions. The steps below follow the 2024.1/2025.1 documentation and the
research procedure used for `mesh_test.ipynb`.

## 1. Prepare the classified road data

1. Open the registered mobile-mapping point cloud and confirm the project CRS,
   horizontal units, vertical units, and Z-up direction.
2. Review the Leica classification rather than assuming that every pretrained
   class transfers perfectly to the UK road environment. This is a project
   research concern, not a verified statement about Leica's proprietary
   training corpus.
3. Select the road-related geometry required to preserve the complete road
   boundary. The selection must include both `Curbstone` and `RoadSurface` and
   may include other road-related classes when they contain relevant surface
   geometry.
4. Do not create the Wheely Easy mesh from an isolated `RoadSurface` class. That
   would remove some of the geometry used to identify curb faces and breaks.
5. Record the source dataset identifier, Cyclone 3DR version, selected classes,
   CRS, units, and any manual classification corrections.

## 2. Build one combined road-corridor mesh

1. Select the road-related points/clouds together.
2. Run **3D Mesh**. Leica documents that this command can mesh several selected
   clouds at the same time.
3. Choose meshing/noise-reduction settings that preserve curb faces. Excessive
   regular sampling, triangle size, deviation error, or smoothing can erase
   dropped-curb detail. The repository deliberately does not prescribe values
   that have not yet been frozen by the research benchmark.
4. Inspect the mesh for holes, long triangles crossing missing areas, spikes,
   disconnected pieces, and reversed normals. Check several known curb and
   dropped-curb locations visually.
5. Save/export the combined mesh as OBJ or PLY without changing coordinates.
6. Record every mesh parameter used, including regular-sampling distance,
   triangle/hole options, refinement, smoothing, and any manual cleaning.

Do not use **Spherical Mesh** unless the data and scanner geometry actually
meet that command's assumptions. The workflow needs a road-corridor surface,
not a presentation mesh.

## 3. Run slope analysis

1. Select the combined road-corridor mesh.
2. Run **Slope Analysis**.
3. Use the project Z/up direction and choose **percentage** as the slope unit.
4. Keep the slope as an unsigned magnitude. The current workflow does not infer
   uphill/downhill direction, longitudinal grade, or crossfall from this value.
5. Inspect the colour map and verify that curb faces appear as high-slope areas
   while ordinary road and sidewalk surfaces are lower.

Cyclone 3DR defines the analysis from the angle between the local surface normal
and the horizontal and supports percentage output.

## 4. Create the gridded inspection

1. From the slope-inspected mesh, run or enable **Gridded Inspection**.
2. Use a stable grid orientation, horizontal axis, origin, and projection
   direction for all comparable runs.
3. Set both the horizontal and vertical gridded-inspection step to **0.10 m**.
   This is the confirmed research baseline and must not be changed between study
   areas without a new validation. The Python `curb.grid_size_m = 0.10` raster
   intentionally uses the same resolution.
4. Preview the grid and check that it covers the same XY extent as the mesh and
   that curb areas still contain inspected points.
5. Record the grid origin, axes, horizontal/vertical step, projection direction,
   and any interpolation/localisation settings.

## 5. Export the paired files

Export two files from the same Leica result:

- `road-corridor.obj` or `road-corridor.ply`: the combined road-related mesh;
- `road-corridor-slope-grid.las` or `.laz`: the gridded inspection points.

For the research export used by Wheely Easy:

- X, Y, and Z are the gridded sample coordinates;
- the gridded slope value is exported into LAS `intensity`;
- the value is interpreted as unsigned percent slope, not raw laser-return
  intensity;
- `65534` is treated as the confirmed abnormal/sentinel value;
- other high values remain valid because values above 40% supply curb evidence.

After export, inspect the LAS dimensions and a slope histogram. Confirm that the
field is populated and that mesh and LAS bounds overlap. If a different scalar
field is used, set `input.slope_attribute` explicitly rather than renaming data
silently.

## 6. Configure and run Wheely Easy

Copy `configs/default.toml` and edit at least:

```toml
[project]
schema_version = 2
name = "my-study-area"

[input]
crs = "EPSG:32630"
mesh_path = "path/to/road-corridor.obj"
inspection_path = "path/to/road-corridor-slope-grid.laz"
inspection_grid_step_m = 0.10
slope_attribute = "intensity"
slope_unit = "percent"
slope_invalid_values = [65534]
```

Then validate and run:

```powershell
wheely-easy config validate path/to/project.toml --check-paths
wheely-easy run path/to/project.toml --dry-run
wheely-easy run path/to/project.toml
```

The executable checks that the mesh and inspection LAS overlap in XY. It then
uses the inspection LAS as the single analysis source for curb, dropped-curb,
sidewalk width/slope, and wheelability outputs. The mesh is retained and
fingerprinted as the parent geometry/provenance source.

## 7. Required QA record

Keep a non-public processing record containing:

- source cloud/job identifier and date;
- Cyclone 3DR version and licence edition;
- selected road-related classes;
- mesh parameters and any manual edits;
- slope unit and up direction;
- gridded-inspection origin, axes, direction, and steps;
- export format and scalar-to-`intensity` mapping;
- CRS and coordinate units;
- screenshots of at least one ordinary curb, one dropped curb, and one known
  problematic area.

## Leica references

- [3D Mesh](https://cyclone3dr.leica-geosystems.com/help/2025.1/3DMeshC.html)
- [Slope Analysis](https://cyclone3dr.leica-geosystems.com/help/2024.1/SurfaceSlopeAnalysisC.html)
- [Gridded Inspection](https://cyclone3dr.leica-geosystems.com/help/2025.1/GriddedInspectionC.html)
- [Export](https://cyclone3dr.leica-geosystems.com/help/2025.1/ExportC.html)
