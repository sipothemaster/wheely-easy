# Contributing

Wheely Easy is in an early research-to-software migration phase. Contributions are welcome, but public issues and pull requests must not include restricted point clouds, meshes, trajectories, exact private input paths, or partner-confidential derived data.

By submitting a contribution, you agree that it may be distributed under the
repository's [MIT License](LICENSE). Contributors must have the right to submit
their code and must identify any third-party material and its license.

## Development setup

Create a Python 3.11 or 3.12 environment and install the project with development dependencies:

```text
python -m pip install -e ".[dev,geo,mesh,visualization]"
```

Run the checks before submitting a change:

```text
python -m pytest
ruff check .
```

## Design principles

- Keep scientific algorithms in `src/wheely_easy`, not in notebooks.
- Preserve raw measurements alongside any derived accessibility score.
- Include units in parameter and field names.
- Make missing data explicit; do not silently classify unknown values as inaccessible.
- Add deterministic synthetic tests for geometry changes.
- Keep Leica Cyclone 3DR integration in the adapter layer.

## Data and figures

Only procedurally generated fixtures and explicitly approved images may be committed. Before adding a figure, remove unnecessary metadata and confirm its attribution and publication status.
