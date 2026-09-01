# Copyright, data, and release governance

This document records the project's current release decisions and material boundaries. It is not itself a license or legal advice.

## Software copyright

Wheely Easy was developed by a University of Leeds employee as part of their employment or research duties, with supervision and support from a University of Leeds team. The University of Leeds is recorded as the software copyright holder.

Release under the OSI-approved MIT License was confirmed by the project maintainer on 1 September 2026. The MIT License applies to the software and project documentation except where a file or directory carries a separate notice. It does not apply to the GISRUK presentation or the separately licensed case-study figures.

OpenAI Codex has been used as an AI-assisted development tool. It is not listed as an author, contributor, or copyright holder. Human maintainers remain responsible for reviewing, testing, and accepting all generated code.

## Research data

The case-study point clouds, meshes, and related source data were provided by
the Visualising Heritage team at the University of Bradford, using
infrastructure funded by AHRC CapCo AH/V01255X/1. They are not part of the
software distribution and must not be committed to this repository.

The restriction also applies to derived material unless separately approved, including:

- cropped or downsampled point clouds and meshes;
- coordinates and identifiable site geometry;
- screenshots, renders, and notebook outputs based on the source data;
- manual labels and private validation benchmarks.

Public demonstrations use procedurally generated synthetic data or material already approved for publication. The static Bradford case-study figures in `examples/assets/` were published in the CC BY 4.0 GISRUK 2026 conference record at <https://doi.org/10.5281/zenodo.19390694>. They retain that separate license and are not covered by MIT.

## Recorded release decision

The first public alpha records the following decisions:

1. University of Leeds is the software copyright holder;
2. the software is released under the MIT License;
3. Bradford source data and downloadable derived geospatial data are excluded;
4. approved public figures retain their separate CC BY 4.0 license and attribution;
5. third-party Python dependencies are used under licenses compatible with distribution of this project under MIT;
6. no Leica proprietary code, binaries, SDK files, or data are distributed.

The MIT License does not grant rights in University of Bradford source data, Leica software, third-party trademarks, or material identified under a separate license.

Direct dependency licenses and non-MIT repository material are summarised in [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

Software authorship and scholarly citation are separate from copyright ownership. They are documented in [`../AUTHORS.md`](../AUTHORS.md) and [`../CITATION.cff`](../CITATION.cff).
