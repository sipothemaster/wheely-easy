# Changelog

All notable changes to Wheely Easy will be documented in this file.

The project follows [Semantic Versioning](https://semver.org/), using Python's
PEP 440 form in package metadata where required.

## [0.1.0-alpha.1] - 2026-09-01

First public alpha release candidate.

### Added

- A reusable Python package and command-line interface for the unified Leica
  mesh/gridded-inspection workflow.
- Notebook-faithful curb and dropped-curb extraction.
- Curb-anchored sidewalk-side selection, width and unsigned slope sampling,
  and wheelability scoring.
- GeoPackage outputs, versioned configuration, run manifests, and private-safe
  input fingerprints.
- Synthetic tests and a coordinate-free regression record for the manually
  reviewed private 200 m case study.
- Documentation for Leica preparation, methodology, parameters, validation,
  data governance, and deferred modules.

### Known limitations

- Users must currently prepare the combined road-corridor mesh and 0.10 m
  gridded slope inspection in Leica Cyclone 3DR.
- The active workflow does not build or export a wheelability network.
- Slope is an unsigned surface-slope magnitude; direction, longitudinal grade,
  and crossfall are not inferred.
- The private case study establishes reproducibility for one corridor, not
  accuracy or transferability to other streets.
