"""Executable unified workflow for Leica mesh gridded-inspection products."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any

from wheely_easy.config import ProjectConfig
from wheely_easy.inspection import (
    LeicaInspectionResult,
    analyze_leica_gridded_inspection,
)
from wheely_easy.io.mesh import MeshData, read_mesh
from wheely_easy.io.pointcloud import PointCloudMetadata, inspect_las
from wheely_easy.io.vector import (
    curb_segments_frame,
    dropped_curb_frames,
    notebook_sidewalk_frames,
    write_geopackage,
)
from wheely_easy.validation.manifest import (
    StageSummary,
    create_manifest,
    write_manifest,
)


@dataclass(frozen=True, slots=True)
class WorkflowRunResult:
    """Paths and counts produced by one unified mesh-inspection run."""

    input_kind: str
    mesh_vertex_count: int
    mesh_face_count: int
    inspection_point_count: int
    curb_segment_count: int
    dropped_curb_count: int
    sidewalk_anchor_segment_count: int
    sidewalk_sample_count: int
    scored_sidewalk_sample_count: int
    geopackage_path: Path
    manifest_path: Path
    report_path: Path | None
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_kind": self.input_kind,
            "mesh_vertex_count": self.mesh_vertex_count,
            "mesh_face_count": self.mesh_face_count,
            "inspection_point_count": self.inspection_point_count,
            "curb_segment_count": self.curb_segment_count,
            "dropped_curb_count": self.dropped_curb_count,
            "sidewalk_anchor_segment_count": self.sidewalk_anchor_segment_count,
            "sidewalk_sample_count": self.sidewalk_sample_count,
            "scored_sidewalk_sample_count": self.scored_sidewalk_sample_count,
            "geopackage_path": str(self.geopackage_path),
            "manifest_path": str(self.manifest_path),
            "report_path": None if self.report_path is None else str(self.report_path),
            "warnings": list(self.warnings),
        }


def _input_fingerprint(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        while block := stream.read(8 * 1024 * 1024):
            digest.update(block)
    return f"sha256:{digest.hexdigest()}"


def _combined_input_id(fingerprints: dict[str, str]) -> str:
    value = "|".join(f"{name}:{fingerprints[name]}" for name in sorted(fingerprints))
    return f"sha256:{sha256(value.encode('utf-8')).hexdigest()}"


def _ensure_outputs_available(paths: tuple[Path, ...], *, overwrite: bool) -> None:
    if overwrite:
        return
    existing = [path for path in paths if path.exists()]
    if existing:
        joined = ", ".join(str(path) for path in existing)
        raise FileExistsError(f"output already exists; use --overwrite to replace: {joined}")


def _validate_paired_coverage(mesh: MeshData, inspection: PointCloudMetadata) -> None:
    mesh_min_x, mesh_min_y, _, mesh_max_x, mesh_max_y, _ = mesh.bounds
    las_min_x, las_min_y, _, las_max_x, las_max_y, _ = inspection.bounds
    overlap_x = min(mesh_max_x, las_max_x) - max(mesh_min_x, las_min_x)
    overlap_y = min(mesh_max_y, las_max_y) - max(mesh_min_y, las_min_y)
    if overlap_x <= 0 or overlap_y <= 0:
        raise ValueError(
            "mesh and gridded-inspection LAS do not overlap in XY; confirm that they "
            "were exported from the same Leica road-corridor mesh and CRS"
        )


def _analyze(config: ProjectConfig) -> LeicaInspectionResult:
    curb = config.curb
    dropped = config.dropped_curb
    sidewalk = config.sidewalk
    scoring = config.scoring
    return analyze_leica_gridded_inspection(
        config.input.inspection_path,
        slope_attribute=config.input.slope_attribute,
        slope_invalid_values=config.input.slope_invalid_values,
        curb_slope_threshold_pct=curb.slope_threshold_pct,
        resolution_m=curb.grid_size_m,
        dilation_size_pixels=curb.dilation_size_pixels,
        component_pixel_threshold=curb.component_pixel_threshold,
        minimum_curb_length_m=curb.min_segment_length_m,
        minimum_endpoint_separation_m=curb.min_endpoint_separation_m,
        dropped_curb_minimum_bbox_m=dropped.min_segment_bbox_diagonal_m,
        dropped_curb_gap_min_m=dropped.gap_min_m,
        dropped_curb_gap_max_m=dropped.gap_max_m,
        sample_gap_coordinates=sidewalk.sample_gap_coordinates,
        local_window_points=sidewalk.local_window_points,
        near_probe_distance_m=sidewalk.near_probe_distance_m,
        long_probe_distance_m=sidewalk.long_probe_distance_m,
        probe_radius_m=sidewalk.probe_radius_m,
        rejection_ratio=sidewalk.rejection_ratio,
        side_vote_samples=sidewalk.side_vote_samples,
        side_probe_distance_m=sidewalk.side_probe_distance_m,
        maximum_width_m=sidewalk.max_search_width_m,
        strip_half_width_m=sidewalk.strip_half_width_m,
        slope_radius_m=sidewalk.slope_radius_m,
        width_zero_score_m=scoring.width_zero_score_m,
        width_full_score_m=scoring.width_full_score_m,
        slope_full_score_pct=scoring.slope_full_score_pct,
        slope_zero_score_pct=scoring.slope_zero_score_pct,
        random_seed=sidewalk.random_seed,
    )


def _write_report(
    path: Path,
    *,
    config: ProjectConfig,
    mesh: MeshData,
    analysis: LeicaInspectionResult,
    scored_samples: int,
    warnings: tuple[str, ...],
) -> Path:
    warning_lines = "\n".join(f"- {warning}" for warning in warnings)
    content = (
        "# Wheely Easy run summary\n\n"
        "- Input workflow: `leica-mesh-gridded-inspection`\n"
        f"- CRS: `{config.input.crs}`\n"
        f"- Mesh vertices: {len(mesh.vertices)}\n"
        f"- Mesh faces: {len(mesh.faces)}\n"
        f"- Gridded-inspection points: {analysis.source_point_count}\n"
        f"- Gridded-inspection step: {config.input.inspection_grid_step_m:.2f} m\n"
        f"- Curb components: {len(analysis.curb_segments)}\n"
        f"- Dropped-curb candidates: {len(analysis.dropped_curb_candidates)}\n"
        f"- Sidewalk anchor curb segments: {analysis.retained_segment_count}\n"
        f"- Sidewalk samples: {len(analysis.samples)}\n"
        f"- Scored sidewalk samples: {scored_samples}\n\n"
        f"## Warnings\n\n{warning_lines}\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def run_workflow(config: ProjectConfig, *, overwrite: bool = False) -> WorkflowRunResult:
    """Run curb and sidewalk stages from one paired Leica mesh product."""

    output_directory = config.output.directory
    geopackage_path = output_directory / config.output.geopackage_name
    manifest_path = output_directory / "run-manifest.json"
    report_path = output_directory / "run-summary.md"
    guarded_paths = (geopackage_path, manifest_path)
    if config.output.write_report:
        guarded_paths += (report_path,)
    _ensure_outputs_available(guarded_paths, overwrite=overwrite)

    mesh_started = perf_counter()
    mesh = read_mesh(config.input.mesh_path)
    inspection_metadata = inspect_las(config.input.inspection_path)
    _validate_paired_coverage(mesh, inspection_metadata)
    mesh_seconds = perf_counter() - mesh_started

    analysis_started = perf_counter()
    analysis = _analyze(config)
    analysis_seconds = perf_counter() - analysis_started
    scored_count = sum(
        sample.wheelability_score is not None for sample in analysis.samples
    )
    warnings = (
        "All active analysis stages use the same Leica gridded-inspection LAS "
        "derived from the configured combined road-corridor mesh.",
        f"Excluded {analysis.slope_invalid_point_count} configured Leica slope "
        "sentinel value(s) from slope statistics.",
        "Dropped-curb detection follows mesh_test.ipynb and does not add the "
        "EDA_Selected tangent-angle filter.",
    )

    candidate_frame, accepted_frame = dropped_curb_frames(
        analysis.dropped_curb_candidates,
        crs=config.input.crs,
    )
    sidewalk_frame, width_strip_frame = notebook_sidewalk_frames(
        analysis.samples,
        crs=config.input.crs,
    )
    layers = {
        "curb_segments": curb_segments_frame(
            analysis.curb_segments,
            crs=config.input.crs,
        ),
        "dropped_curb_candidates": candidate_frame,
        "dropped_curbs": accepted_frame,
        "sidewalk_samples": sidewalk_frame,
        "sidewalk_width_strips": width_strip_frame,
    }
    write_geopackage(
        geopackage_path,
        layers,
        overwrite=overwrite,
        write_empty_layers=True,
    )

    stage_summaries = (
        StageSummary(
            name="validate-mesh",
            status="completed",
            duration_seconds=mesh_seconds,
            record_count=len(mesh.faces),
        ),
        StageSummary(
            name="read-inspection",
            status="completed",
            record_count=analysis.source_point_count,
        ),
        StageSummary(
            name="curb-evidence",
            status="completed",
            duration_seconds=analysis_seconds,
            record_count=analysis.component_over_10_pixels_count,
        ),
        StageSummary(
            name="curb-segments",
            status="completed",
            record_count=len(analysis.curb_segments),
        ),
        StageSummary(
            name="dropped-curbs",
            status="completed",
            record_count=len(analysis.dropped_curb_candidates),
        ),
        StageSummary(
            name="sidewalks",
            status="completed",
            record_count=len(analysis.samples),
        ),
        StageSummary(
            name="wheelability",
            status="completed",
            record_count=scored_count,
        ),
        StageSummary(name="export", status="completed"),
    )

    actual_report_path = None
    if config.output.write_report:
        actual_report_path = _write_report(
            report_path,
            config=config,
            mesh=mesh,
            analysis=analysis,
            scored_samples=scored_count,
            warnings=warnings,
        )

    input_fingerprints = {
        "mesh": _input_fingerprint(config.input.mesh_path),
        "inspection": _input_fingerprint(config.input.inspection_path),
    }
    manifest = create_manifest(
        config,
        input_id=_combined_input_id(input_fingerprints),
        input_fingerprints=input_fingerprints,
        stages=stage_summaries,
        outputs={
            "geopackage": config.output.geopackage_name,
            "report": None if actual_report_path is None else actual_report_path.name,
        },
    )
    write_manifest(manifest, manifest_path, overwrite=overwrite)
    return WorkflowRunResult(
        input_kind="leica-mesh-gridded-inspection",
        mesh_vertex_count=len(mesh.vertices),
        mesh_face_count=len(mesh.faces),
        inspection_point_count=inspection_metadata.point_count,
        curb_segment_count=len(analysis.curb_segments),
        dropped_curb_count=len(analysis.dropped_curb_candidates),
        sidewalk_anchor_segment_count=analysis.retained_segment_count,
        sidewalk_sample_count=len(analysis.samples),
        scored_sidewalk_sample_count=scored_count,
        geopackage_path=geopackage_path,
        manifest_path=manifest_path,
        report_path=actual_report_path,
        warnings=warnings,
    )
