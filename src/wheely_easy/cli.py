"""Dependency-free command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from wheely_easy import __version__
from wheely_easy.config import load_config
from wheely_easy.errors import WheelyEasyError
from wheely_easy.pipeline import build_plan
from wheely_easy.workflow import run_workflow


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wheely-easy",
        description="Extract and score pedestrian-accessibility features from 3D road data.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    config_parser = commands.add_parser("config", help="Inspect project configuration")
    config_commands = config_parser.add_subparsers(dest="config_command", required=True)
    validate = config_commands.add_parser("validate", help="Validate a TOML configuration")
    validate.add_argument("path", type=Path)
    validate.add_argument("--check-paths", action="store_true")
    validate.add_argument("--json", action="store_true", dest="as_json")

    run = commands.add_parser("run", help="Run or inspect the configured workflow")
    run.add_argument("config", type=Path)
    run.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the pipeline without processing data",
    )
    run.add_argument("--json", action="store_true", dest="as_json")
    run.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace outputs from a previous run",
    )
    return parser


def _print_config(path: Path, check_paths: bool, as_json: bool) -> int:
    config = load_config(path, check_paths=check_paths)
    if as_json:
        print(json.dumps(config.to_dict(), indent=2, sort_keys=True))
    else:
        path_note = "including input paths" if check_paths else "schema and parameters"
        print(f"Valid Wheely Easy configuration ({path_note}): {path.resolve()}")
        print(
            "Input: Leica combined road-corridor mesh + gridded-inspection LAS "
            f"| CRS: {config.input.crs}"
        )
    return 0


def _run(config_path: Path, dry_run: bool, as_json: bool, overwrite: bool) -> int:
    config = load_config(config_path, check_paths=not dry_run)
    plan = build_plan(config)
    payload = {
        "input_kind": plan.input_kind,
        "input_guidance": list(plan.input_guidance),
        "stages": [
            {"name": stage.name, "description": stage.description} for stage in plan.stages
        ],
    }
    if dry_run:
        if as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"Pipeline for {config.project_name} ({plan.input_kind}):"
            )
            for guidance in plan.input_guidance:
                print(f"Input guidance: {guidance}")
            for number, stage in enumerate(plan.stages, start=1):
                print(f"{number}. {stage.name}: {stage.description}")
        return 0

    result = run_workflow(config, overwrite=overwrite)
    if as_json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(
            f"Completed validated stages for {config.project_name} "
            f"({result.input_kind})."
        )
        print(f"Mesh vertices/faces: {result.mesh_vertex_count}/{result.mesh_face_count}")
        print(f"Gridded-inspection points: {result.inspection_point_count}")
        print(f"Curb components: {result.curb_segment_count}")
        print(f"Dropped-curb candidates: {result.dropped_curb_count}")
        print(f"Sidewalk anchor curb segments: {result.sidewalk_anchor_segment_count}")
        print(f"Sidewalk samples: {result.sidewalk_sample_count}")
        print(f"Scored sidewalk samples: {result.scored_sidewalk_sample_count}")
        print(f"GeoPackage: {result.geopackage_path}")
        print(f"Manifest: {result.manifest_path}")
        if result.report_path is not None:
            print(f"Report: {result.report_path}")
        for warning in result.warnings:
            print(f"Warning: {warning}", file=sys.stderr)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the CLI and return a process exit code."""

    args = _parser().parse_args(argv)
    try:
        if args.command == "config" and args.config_command == "validate":
            return _print_config(args.path, args.check_paths, args.as_json)
        if args.command == "run":
            return _run(args.config, args.dry_run, args.as_json, args.overwrite)
    except (WheelyEasyError, FileExistsError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
