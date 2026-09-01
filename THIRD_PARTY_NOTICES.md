# Third-party notices and non-MIT material

The MIT License in [`LICENSE`](LICENSE) covers Wheely Easy source code and
project documentation unless a file or directory states otherwise. It does not
replace the licenses or permissions that apply to dependencies, research data,
published figures, presentation material, names, or trademarks.

## Python dependencies

Wheely Easy does not vendor dependency source code or binaries. Dependencies
are installed separately by the user and retain their own licenses. The direct
dependencies declared in `pyproject.toml` were reviewed for the alpha release:

| Package | Role | Upstream license |
| --- | --- | --- |
| setuptools | build backend | MIT |
| laspy | LAS/LAZ access | BSD-2-Clause |
| lazrs | optional LAZ codec installed by `laspy[lazrs]` | MIT |
| networkx | graph data structures for the reserved network module | BSD-3-Clause |
| numpy | array processing | BSD-3-Clause and bundled component notices |
| pyproj | coordinate reference systems | MIT |
| scikit-image | raster and skeleton processing | BSD-3-Clause |
| scipy | scientific algorithms | BSD-3-Clause and bundled component notices |
| shapely | geometry operations | BSD-3-Clause |
| geopandas | optional geospatial tables | BSD-3-Clause |
| pyogrio | optional vector I/O | MIT |
| trimesh | optional mesh loading | MIT |
| matplotlib | optional visualisation | PSF-based, BSD-compatible license |
| pytest | development tests | MIT |
| pytest-cov | development coverage | MIT |
| Ruff | development linting | MIT |

This table is an informational summary, not a substitute for the license files
distributed by each dependency. Installed binary packages can include further
libraries and notices; users who redistribute an environment or executable
must preserve and review those notices.

## Case-study method figures

The result figures in `examples/assets/` and the case-study method figures in
`docs/assets/` retain the CC BY 4.0 license and attribution described in their
directory notices. They are not covered by MIT.

## Presentation

`GISRUK_slides.pptx` is scholarly presentation material and is not included in
the repository's MIT software-license grant. Its embedded figures, logos, map
content, and other attributed material may carry separate rights. The related
conference paper and its reuse terms are available from
<https://doi.org/10.5281/zenodo.19390694>.

## Research data and third-party products

University of Bradford source and derived geospatial data are not distributed.
No Leica Geosystems code, SDK, binaries, or proprietary data are included.
References to organisations, products, and file formats do not grant trademark
or other third-party rights.
