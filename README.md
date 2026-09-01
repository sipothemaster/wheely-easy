# Wheely Easy

Wheely Easy is an MIT-licensed Python research workflow for extracting and scoring wheelchair-accessibility features from classified road point clouds and meshes.

The target workflow turns detailed 3D street geometry into three linked outputs:

- curb and dropped-curb locations;
- sidewalk sampling geometry, width, and Leica surface-slope magnitude;
- sidewalk-level component and composite wheelability scores.

A directed-network module is retained for future work but is not run or
exported by the current workflow. The active executable now uses one paired
Leica mesh/gridded-inspection product for curb, dropped-curb, sidewalk, and
wheelability analysis.

> **Project status:** alpha. The research workflow is available as a tested, reusable Python package. The public repository does not contain the underlying Bradford point-cloud data. The current validation establishes reproducibility for one reviewed corridor; it does not yet establish accuracy or transferability to other streets.

## Research background

Street conditions that may be manageable for an able-bodied pedestrian can be
decisive barriers for a wheelchair user. Pavement width and slope affect
whether a route is usable, while a high curb can prevent movement between the
pavement and road altogether.

![Conceptual comparison showing that narrow pavements, steep slopes, and high curbs create greater barriers for wheelchair users than for able-bodied pedestrians](docs/assets/wheelchair-accessibility-context.png)

*Figure 1. Accessibility challenges faced by wheelchair users compared with
able-bodied pedestrians.*

Conventional pedestrian networks can therefore appear connected even where a
wheelchair user cannot move between the road and sidewalk. Wheely Easy treats
accessibility as a network problem: sidewalk quality matters, but dropped curbs
determine whether otherwise usable links connect.

![Conceptual street crossing showing how sidewalk width, slope, and dropped curbs can form the basis of a wheelability network](docs/assets/wheelability-network-concept.png)

*Figure 2. Conceptual framework linking sidewalk condition and dropped curbs to
a future wheelability network.

The workflow was presented at **GISRUK 2026** and received the **GISRUK & OSGeo:UK GoFundGeo Award**.

- [Wheely Easy: Creating a Wheelability Network for Bradford](https://zenodo.org/records/19390694)
- [Presentation slides](GISRUK_slides.pptx)

## Method overview

Wheely Easy starts from a combined road-corridor mesh prepared in Leica from
road-related geometry, including both `Curbstone` and `RoadSurface`.

![Combined road-corridor mesh showing the road surface and retained curb geometry](docs/assets/method_input_mesh.png)

Leica slope analysis is applied to the mesh, followed by a 0.10 m gridded
inspection. The exported LAS stores unsigned slope magnitude in percent in its
`intensity` field.

### Curb and dropped-curb extraction

Slope samples above 40% provide curb evidence. Wheely Easy rasterises, dilates,
skeletonises, and filters that evidence into curb segments, then identifies
dropped-curb candidates from nearest segment endpoints separated by 1.5–5.0 m.

![Three-stage method showing slope thresholding, skeletonised curb extraction, and dropped-curb detection from nearby endpoints](docs/assets/method_dropped_curb_pipeline.png)

![Extracted road-corridor features showing the Leica slope grid, curb segments, dropped-curb gaps, and sidewalk width strips](docs/assets/method_extracted_features.png)

### Sidewalk measurement and wheelability

Retained curb segments anchor the sidewalk measurements. The workflow selects
the higher sidewalk side, constructs curb-normal sampling strips, and measures
local width and unsigned slope. It converts both measurements into component
scores and multiplies them to calculate wheelability.

![Three-stage method showing sidewalk-side selection, curb-anchored width and slope measurements, and the width and slope scoring functions](docs/assets/method_sidewalk_pipeline.png)

*Curb-anchored sidewalk workflow: select the sidewalk side, measure local width
and unsigned slope, then combine the two component scores.*

![Wheelability scores along sidewalk samples, from red at zero to green at one](docs/assets/method_wheelability_scores.png)

Users must first build and inspect the combined mesh in Leica. Follow the
step-by-step [Leica preparation guide](docs/leica-preparation.md) and the full
[`methodology contract`](docs/methodology.md).

## Reviewed case-study result

The method was run on a Leica-prepared Bradford road-corridor sample. The
researcher reviewed all 41 curb outputs, all 13 dropped-curb candidates, and
the sidewalk width, slope, and wheelability results; every displayed result
matched the expected interpretation for this sample.

[Review all 13 accepted dropped-curb candidates](examples/assets/case_study_dropped_curbs.png).
The accepted regression record and its limitations are documented in
[`docs/validation.md`](docs/validation.md).

## Installation

The package currently targets Python 3.11 and 3.12. Install it in a virtual environment, or inspect it directly from the repository during development:

```powershell
python -m pip install -e ".[geo,mesh,visualization]"

# Inspect the configured Leica mesh workflow
wheely-easy run configs/default.toml --dry-run

# Execute curb, dropped-curb, sidewalk, and scoring stages
wheely-easy run path/to/project.toml
```

Without installation, use:

```powershell
$env:PYTHONPATH = "src"
python -m wheely_easy --version
python -m wheely_easy config validate configs/default.toml
python -m unittest discover -s tests -v
```

## Repository layout

- `src/wheely_easy/` — reusable Python package and CLI
- `configs/` — explicit, version-controlled processing parameters
- `docs/` — methodology and input/output contracts
- `examples/` — public demonstrations and approved static images with separate licensing
- `tests/` — unit, integration, and synthetic-data tests
- `adapters/cyclone3dr/` — future Leica Cyclone 3DR integration
- `data/` — local-only data layout documentation; raw research data are ignored

The network package and Cyclone 3DR adapter directory are retained for possible future work, but neither is part of the current delivery scope.

## Data policy

No source point clouds, meshes, scanner trajectories, or derived geospatial datasets are published in this repository. Public examples use procedurally generated synthetic fixtures and approved static figures with local rather than source coordinates. See [`data/README.md`](data/README.md) and the separate [`examples/assets/README.md`](examples/assets/README.md) figure notice.

## Terminology

The Python API currently uses `curb` and `sidewalk` to remain consistent with the existing research materials. Documentation may also use the UK terms **kerb** and **footway/pavement**. A terminology decision will be finalized before the stable public API.

## Acknowledgements

This research is funded by the **Healthy Urban Places (HUP)** consortium through
the **Data Scientist Development Programme (DSDP)** at the **Leeds Institute for
Data Analytics (LIDA)**. The study uses high-resolution mobile mapping data
provided by the **Visualising Heritage** team at the University of Bradford,
using infrastructure funded by **AHRC CapCo AH/V01255X/1**.

## License and third-party material

The software and software documentation are released under the [MIT License](LICENSE). Copyright is held by the University of Leeds. See [`AUTHORS.md`](AUTHORS.md) for software authorship and research contributions.

University of Bradford research data are not distributed and are not covered by the MIT License. Approved case-study figures are licensed separately under CC BY 4.0 as described in the [`examples/assets`](examples/assets/README.md) and [`docs/assets`](docs/assets/README.md) notices. The GISRUK presentation is also outside the MIT software-license grant. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and [`docs/governance.md`](docs/governance.md) for the complete code, dependency, data, figure, and presentation boundary.
