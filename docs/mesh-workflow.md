# Mesh-first workflow and provenance

This document records the actual research processing chain behind the
`mesh_test.ipynb` workflow. The Leica mesh and its gridded inspection are now
the only active CLI input route. Python mesh construction is deferred and is
not implemented.

## Research rationale

The source data are mobile-mapping point clouds classified in Leica software.
The project hypothesis is that a pretrained road classifier developed mainly
from United States road environments may not transfer perfectly to United
Kingdom street geometry. This is a research motivation supplied by the project,
not a measured claim about the proprietary training dataset.

For that reason, the Leica preparation does not mesh an isolated
`RoadSurface` class alone. The road-corridor model combines all road-related
geometry needed to preserve boundaries and level changes, explicitly including
both `Curbstone` and `RoadSurface`. The resulting mesh is referred to as the
road-related or road-corridor mesh even where an existing filename contains
`RS`.

## Current Leica processing chain

The notebook inputs were produced through the following chain:

1. Register and classify the source mobile-mapping point cloud in Leica.
2. Select the road-related classes required for the model, including
   `Curbstone` and `RoadSurface`.
3. Reconstruct a single mesh from those combined classes. The mesh retains the
   curb geometry that would be lost if only a smoothed road surface were kept.
4. Run Leica surface slope analysis on the mesh, using percent as the unit.
5. Run gridded inspection with a confirmed 0.10 m horizontal and vertical step.
   This reduces the
   amount and spatial precision of the inspected data and produces a regular
   sample that is practical to analyse in Python.
6. Export the inspected samples as LAS. In the current research export, the
   Leica inspection value is stored in the LAS `intensity` field. Wheely Easy
   therefore interprets `intensity` as unsigned slope magnitude in percent for
   this specific derived product, not as raw laser-return intensity.
7. Treat `65534` as the confirmed abnormal/sentinel value. Exclude it from
   slope statistics while preserving other high values unless validation shows
   that they are invalid.

Leica documents slope analysis as an angle between the local surface normal and
the horizontal, with percentage output available. It also documents gridded
inspection as creating a gridded point cloud carrying inspection information.
Those behaviours explain the provenance of `slope_test.las`; the exact choice
to map the exported scalar value into LAS `intensity` remains a property of this
project's export procedure.

## Notebook interpretation

`mesh_test.ipynb` is a mesh-based curb workflow, not a dedicated sidewalk
extraction notebook:

- the first experiments use `Selected_RS_Mesh_02.obj` and local height range to
  derive curb evidence and skeletonized curb lines;
- the inspected `slope_test.las` experiments use high slope values to derive
  and filter curb segments;
- later cells start from those curb segments to estimate the sidewalk side,
  width, local slope, and wheelability;
- the final cells use curb-segment endpoints to investigate dropped curbs.

The width strips and sample scores are downstream measurements anchored on a
curb. They must not be described as an independently extracted sidewalk
geometry. `EDA_Sidewalk.ipynb` is the separate relative-height experiment that
uses `RoadSurface_selected.las` and `track.asc` to distinguish road and sidewalk
elevations.

## Active unified workflow

The active workflow uses the road-corridor mesh and its inspected grid as the
common geometric source:

```text
Leica classified road-related point clouds
  (including Curbstone + RoadSurface)
                       |
                       v
             combined road-corridor mesh
                       |
              Leica slope analysis
                       |
            coarser gridded inspection
                       |
             LAS slope samples in percent
                       |
                       v
      curb extraction and curb-segment filtering
                       |
             dropped-curb detection
                       |
      sidewalk side, width, and slope sampling
                       |
               wheelability scoring
```

The mesh and inspected grid form one paired input product. They must share a
CRS, horizontal/vertical units, coverage, and source run identifier. A manifest
retains their separate file fingerprints. Follow
[`leica-preparation.md`](leica-preparation.md) to create the pair.

## Deferred Python preprocessing

It may be feasible to reproduce the preprocessing in Python, but this is not
part of the current workflow. Any future proposal would require these stages:

1. Read classified LAS/LAZ and select a configured set of road-related classes.
2. Merge the selected classes without discarding class labels from provenance.
3. Check CRS, scale, duplicates, density, missing areas, and outliers.
4. Split the corridor into overlapping spatial tiles. Retain the original points
   and use a separate, controlled downsample only for reconstruction.
5. Estimate and consistently orient surface normals.
6. Reconstruct candidate meshes using methods suited to different geometry:
   - XY Delaunay/TIN as the computationally efficient road-surface baseline;
   - ball-pivoting as a candidate for preserving sharper curb faces when point
     density and normals are reliable;
   - Poisson only as a comparison, because its smooth, watertight result may
     bridge gaps or soften curb and dropped-curb geometry.
7. Remove implausible long/sliver triangles, reconcile tile overlaps, retain
   relevant connected components, and optionally simplify the mesh under a
   measured error tolerance.
8. Compute slope magnitude from mesh normals in percent.
9. Sample the inspected mesh on a configurable XY grid. Store the result in an
   explicit `slope_pct` extra dimension when possible and optionally mirror a
   documented, range-checked value into `intensity` for notebook compatibility.
10. Run the same curb, dropped-curb, width, slope, and scoring stages used for
    the Leica-derived products.

Open3D provides alpha-shape, ball-pivoting, and Poisson reconstruction. PDAL
provides 2D Delaunay, greedy-projection, and Poisson meshing pipelines. The
initial benchmark should compare methods rather than selecting one by visual
appearance alone.

## Expected resource use

Classical reconstruction is primarily CPU- and memory-bound; a GPU is not a
requirement for the proposed Open3D/PDAL baseline. Resource use depends strongly
on point density, normal estimation, tile size, and Poisson depth.

The current private sample provides a useful scale reference:

- `slope_test.las`: 478,862 points over approximately 200 m by 99 m, about
  9.6 MB;
- `Selected_RS_Mesh_02.obj`: 356,802 vertices and 118,934 faces, about 21.9 MB.

This sample is practical on an ordinary workstation. A tiled Delaunay/TIN test
should be relatively modest. Ball-pivoting requires more neighbourhood work.
Poisson can use several hundred megabytes for a cloud under one million points
even in a documentation example, and memory rises quickly with octree depth and
scene complexity. Full survey corridors should therefore never be assumed to
fit in memory as one object. The benchmark must record peak memory and elapsed
time before hardware recommendations are fixed; 16 GB RAM is a reasonable
minimum test target, while larger surveys may require 32 GB or more unless
tiling/downsampling is effective.

## Approval and validation gate

Python meshing remains pending review. It cannot replace the Leica-derived mesh
until a private benchmark compares:

- mesh coverage, holes, and invalid triangles;
- point-to-mesh vertical residuals on held-out points;
- curb geometry and curb continuity;
- dropped-curb locations;
- gridded slope error against the Leica percent-slope product;
- downstream width and wheelability differences;
- elapsed time, peak memory, and output size.

The Leica mesh remains the reference route during this comparison. A Python
method becomes the default only after its parameters and tolerances are frozen
and approved.

## Technical references

- [Leica Cyclone 3DR: Slope Analysis](https://cyclone3dr.leica-geosystems.com/help/2024.1/SurfaceSlopeAnalysisC.html)
- [Leica Cyclone 3DR: Gridded Inspection](https://cyclone3dr.leica-geosystems.com/help/2025.1/GriddedInspectionC.html)
- [Leica Cyclone 3DR: Export](https://cyclone3dr.leica-geosystems.com/help/2025.1/ExportC.html)
- [Open3D: Surface reconstruction](https://www.open3d.org/docs/latest/tutorial/geometry/surface_reconstruction.html)
- [PDAL: Creating surface meshes](https://pdal.io/en/stable/workshop/generation/meshing/meshing.html)
- [PDAL: 2D Delaunay filter](https://pdal.io/en/stable/stages/filters.delaunay.html)
