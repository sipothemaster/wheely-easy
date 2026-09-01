# Cyclone 3DR adapter

The planned adapter is a thin JavaScript integration around the Python core.

Its responsibilities are limited to:

1. selecting an already classified `SCloud` or `SPoly`;
2. collecting user parameters through a Cyclone 3DR dialog;
3. exporting LAS/LAZ or OBJ into a run workspace;
4. invoking the packaged Wheely Easy executable with `Execute()`;
5. importing `.asc` polylines and result summaries into named document groups.

Scientific algorithms remain in Python. This prevents the command-line, notebook, and Cyclone 3DR workflows from diverging.

Relevant official references:

- <https://cyclone3dr.leica-geosystems.com/help/2026.0/Script/index.html>
- <https://cyclone3dr.leica-geosystems.com/help/2026.0/Script/namespace_script_util.html>
- <https://cyclone3dr.leica-geosystems.com/help/2026.0/Script/namespace_s_surveying_format.html>
- <https://cyclone3dr.leica-geosystems.com/help/2026.0/Script/class_s_multiline.html>
- <https://github.com/Cyclone3DR/Scripts>
