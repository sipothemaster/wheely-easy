# Examples

## Reviewed private case study

The public repository may include approved static figures from the Bradford
case study, but never the underlying LAS/LAZ, mesh, GeoPackage, absolute source
paths, or coordinates. Publication figures use a local coordinate origin.

The accepted output is protected by a coordinate-free regression fixture in
`tests/fixtures/verified/`. See `docs/validation.md` for its scope and limits.

- `assets/case_study_overview.png` shows curb, dropped-curb, and width outputs;
- `assets/case_study_dropped_curbs.png` shows all 13 accepted candidates;
- `assets/case_study_sidewalk_scores.png` shows the wheelability distribution.

`synthetic_demo.py` generates a fictional straight street in memory and runs curb extraction, dropped-curb candidate detection, sidewalk measurement, scoring, and optional GeoPackage export. It does not generate a network.

From the repository root using the development environment:

```powershell
$env:PYTHONPATH = "src"
python examples/synthetic_demo.py
python examples/synthetic_demo.py --output outputs/synthetic/wheely_easy.gpkg
```

No Bradford source data or derived coordinates are embedded in this example.
