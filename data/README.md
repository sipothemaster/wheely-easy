# Local data layout

This directory documents local inputs but does not contain public research data. The case-study data were provided by the University of Bradford and remain subject to the provider's data ownership, collaboration, and publication conditions.

Suggested untracked layout:

```text
data/
├── raw/          # original exports from Cyclone 3DR or other preprocessing
├── interim/      # tiles, rasters, and cached representations
├── processed/    # local vector and network outputs
└── private/      # manual labels and restricted benchmark material
```

The active workflow expects two paired Leica exports under `data/raw/` (or an
equivalent private location):

- a combined road-corridor OBJ/PLY mesh containing road-related geometry,
  including Curbstone and RoadSurface;
- the matching slope-analysis gridded-inspection LAS/LAZ, with unsigned percent
  slope in the configured scalar field (`intensity` in the research baseline).

See [`../docs/leica-preparation.md`](../docs/leica-preparation.md) before
preparing a new study area.

The repository `.gitignore` excludes these directories and common point-cloud, mesh, and geospatial output formats. Do not use `git add -f` for research data.

Public test data belong under `tests/fixtures/synthetic/` and must be generated procedurally or separately approved for redistribution.

Screenshots, rendered point clouds, cropped samples, derived coordinates, and other case-study outputs must also be treated as restricted unless their public use and license are documented. The approved static figures in `examples/assets/` are covered by the separate notice in [`../examples/assets/README.md`](../examples/assets/README.md); that permission does not extend to new or higher-resolution exports.
