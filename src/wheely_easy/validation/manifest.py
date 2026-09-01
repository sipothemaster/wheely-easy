"""Privacy-aware run manifest creation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from wheely_easy import __version__
from wheely_easy.config import ProjectConfig


@dataclass(frozen=True, slots=True)
class StageSummary:
    name: str
    status: str
    duration_seconds: float | None = None
    record_count: int | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RunManifest:
    project_name: str
    config_schema_version: int
    package_version: str
    created_at_utc: str
    input_id: str
    crs: str
    configuration: Mapping[str, Any]
    input_fingerprints: Mapping[str, str] = field(default_factory=dict)
    stages: tuple[StageSummary, ...] = ()
    outputs: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_name": self.project_name,
            "config_schema_version": self.config_schema_version,
            "package_version": self.package_version,
            "created_at_utc": self.created_at_utc,
            "input_id": self.input_id,
            "input_fingerprints": dict(self.input_fingerprints),
            "crs": self.crs,
            "configuration": dict(self.configuration),
            "stages": [
                {
                    "name": stage.name,
                    "status": stage.status,
                    "duration_seconds": stage.duration_seconds,
                    "record_count": stage.record_count,
                    "warnings": list(stage.warnings),
                }
                for stage in self.stages
            ],
            "outputs": dict(self.outputs),
        }


def create_manifest(
    config: ProjectConfig,
    *,
    input_id: str,
    input_fingerprints: Mapping[str, str] | None = None,
    stages: tuple[StageSummary, ...] = (),
    outputs: Mapping[str, Any] | None = None,
) -> RunManifest:
    """Create a manifest that omits the private absolute input path."""

    configuration = config.to_dict()
    configuration["input"]["mesh_path"] = "configured-road-corridor-mesh"
    configuration["input"]["inspection_path"] = input_id
    configuration["output"]["directory"] = "."
    return RunManifest(
        project_name=config.project_name,
        config_schema_version=config.schema_version,
        package_version=__version__,
        created_at_utc=datetime.now(UTC).isoformat(),
        input_id=input_id,
        input_fingerprints=(
            {"inspection": input_id}
            if input_fingerprints is None
            else input_fingerprints
        ),
        crs=config.input.crs,
        configuration=configuration,
        stages=stages,
        outputs={} if outputs is None else outputs,
    )


def write_manifest(
    manifest: RunManifest,
    path: str | Path,
    *,
    overwrite: bool = False,
) -> Path:
    output = Path(path).expanduser().resolve()
    if output.exists() and not overwrite:
        raise FileExistsError(f"manifest already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output
