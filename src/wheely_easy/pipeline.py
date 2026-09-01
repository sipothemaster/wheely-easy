"""Inspectable stage order for the unified Leica mesh workflow."""

from __future__ import annotations

from dataclasses import dataclass

from wheely_easy.config import ProjectConfig


@dataclass(frozen=True, slots=True)
class PipelineStage:
    name: str
    description: str


@dataclass(frozen=True, slots=True)
class PipelinePlan:
    input_kind: str
    stages: tuple[PipelineStage, ...]
    input_guidance: tuple[str, ...]


def build_plan(config: ProjectConfig) -> PipelinePlan:
    """Build the stable, inspectable stage order for a run."""

    return PipelinePlan(
        input_kind="leica-mesh-gridded-inspection",
        input_guidance=(
            "The mesh and gridded-inspection LAS must come from the same Leica "
            "road-corridor mesh built from road-related classes including Curbstone "
            "and RoadSurface.",
            "Run Leica slope analysis in percent, create the 0.10 m gridded inspection, "
            f"and export its scalar slope value as {config.input.slope_attribute!r}.",
            "The gridded-inspection LAS is the single analysis source for curb, "
            "dropped-curb, sidewalk width, slope, and wheelability outputs.",
        ),
        stages=(
            PipelineStage(
                "validate-mesh",
                "Read mesh metadata and confirm it overlaps the inspection grid",
            ),
            PipelineStage(
                "read-inspection",
                "Read the Leica gridded-inspection LAS and percent-slope values",
            ),
            PipelineStage(
                "curb-evidence",
                "Create the mesh_test slope-threshold raster and skeleton",
            ),
            PipelineStage(
                "curb-segments",
                "Export mesh_test coordinate-order curb segments",
            ),
            PipelineStage(
                "dropped-curbs",
                "Apply the mesh_test nearest-endpoint gap method",
            ),
            PipelineStage(
                "sidewalks",
                "Filter curb anchors and measure sidewalk side, width, and local slope",
            ),
            PipelineStage(
                "wheelability",
                "Apply the notebook width and unsigned-slope smoothsteps",
            ),
            PipelineStage(
                "export",
                "Write GeoPackage, manifest, run summary, and QA counts",
            ),
        ),
    )
