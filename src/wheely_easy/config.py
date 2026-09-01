"""Typed TOML configuration for the unified Leica mesh workflow."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 compatibility
    import tomli as tomllib

from wheely_easy.errors import ConfigurationError


def _section(data: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    value = data.get(name)
    if not isinstance(value, Mapping):
        raise ConfigurationError(f"missing TOML section [{name}]")
    return value


def _positive(name: str, value: float) -> float:
    if value <= 0:
        raise ConfigurationError(f"{name} must be greater than zero")
    return value


def _relative_path(config_path: Path, section: Mapping[str, Any], name: str) -> Path:
    value = str(section.get(name, "")).strip()
    if not value:
        raise ConfigurationError(f"input.{name} must not be empty")
    return (config_path.parent / value).resolve()


@dataclass(frozen=True, slots=True)
class InputConfig:
    """Paired outputs from one Leica road-corridor mesh processing run."""

    crs: str
    mesh_path: Path
    inspection_path: Path
    inspection_grid_step_m: float
    slope_attribute: str
    slope_unit: str
    slope_invalid_values: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class CurbConfig:
    grid_size_m: float
    slope_threshold_pct: float
    dilation_size_pixels: int
    component_pixel_threshold: int
    min_segment_length_m: float
    min_endpoint_separation_m: float


@dataclass(frozen=True, slots=True)
class DroppedCurbConfig:
    min_segment_bbox_diagonal_m: float
    gap_min_m: float
    gap_max_m: float
    endpoint_neighbour_count: int


@dataclass(frozen=True, slots=True)
class SidewalkConfig:
    sample_gap_coordinates: int
    local_window_points: int
    near_probe_distance_m: float
    long_probe_distance_m: float
    probe_radius_m: float
    rejection_ratio: float
    side_vote_samples: int
    side_probe_distance_m: float
    max_search_width_m: float
    strip_half_width_m: float
    slope_radius_m: float
    random_seed: int


@dataclass(frozen=True, slots=True)
class ScoringConfig:
    profile: str
    width_zero_score_m: float
    width_full_score_m: float
    slope_full_score_pct: float
    slope_zero_score_pct: float
    missing_policy: str


@dataclass(frozen=True, slots=True)
class OutputConfig:
    directory: Path
    geopackage_name: str
    write_graphml: bool
    write_report: bool


@dataclass(frozen=True, slots=True)
class ProjectConfig:
    schema_version: int
    project_name: str
    input: InputConfig
    curb: CurbConfig
    dropped_curb: DroppedCurbConfig
    sidewalk: SidewalkConfig
    scoring: ScoringConfig
    output: OutputConfig

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation suitable for manifests."""

        value = asdict(self)
        value["input"]["mesh_path"] = str(self.input.mesh_path)
        value["input"]["inspection_path"] = str(self.input.inspection_path)
        value["output"]["directory"] = str(self.output.directory)
        return value


def load_config(path: str | Path, *, check_paths: bool = False) -> ProjectConfig:
    """Load and validate a version-2 Wheely Easy TOML configuration."""

    config_path = Path(path).expanduser().resolve()
    if not config_path.is_file():
        raise ConfigurationError(f"configuration file does not exist: {config_path}")

    try:
        with config_path.open("rb") as stream:
            raw = tomllib.load(stream)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigurationError(f"invalid TOML in {config_path}: {exc}") from exc

    project = _section(raw, "project")
    input_data = _section(raw, "input")
    curb = _section(raw, "curb")
    dropped = _section(raw, "dropped_curb")
    sidewalk = _section(raw, "sidewalk")
    scoring = _section(raw, "scoring")
    output = _section(raw, "output")

    schema_version = int(project.get("schema_version", 0))
    if schema_version != 2:
        raise ConfigurationError(
            f"unsupported project.schema_version={schema_version}; expected 2"
        )

    crs = str(input_data.get("crs", "")).strip()
    if not crs:
        raise ConfigurationError("input.crs is required and must use projected metre units")
    slope_attribute = str(input_data.get("slope_attribute", "")).strip()
    if not slope_attribute:
        raise ConfigurationError("input.slope_attribute must not be empty")
    slope_unit = str(input_data.get("slope_unit", "")).strip().lower()
    if slope_unit != "percent":
        raise ConfigurationError(
            "input.slope_unit must be 'percent' for the mesh_test notebook baseline"
        )

    output_directory_value = str(output.get("directory", "")).strip()
    if not output_directory_value:
        raise ConfigurationError("output.directory must not be empty")

    config = ProjectConfig(
        schema_version=schema_version,
        project_name=str(project.get("name", "wheely-easy")),
        input=InputConfig(
            crs=crs,
            mesh_path=_relative_path(config_path, input_data, "mesh_path"),
            inspection_path=_relative_path(
                config_path,
                input_data,
                "inspection_path",
            ),
            inspection_grid_step_m=_positive(
                "input.inspection_grid_step_m",
                float(input_data["inspection_grid_step_m"]),
            ),
            slope_attribute=slope_attribute,
            slope_unit=slope_unit,
            slope_invalid_values=tuple(
                float(value) for value in input_data.get("slope_invalid_values", [])
            ),
        ),
        curb=CurbConfig(
            grid_size_m=_positive("curb.grid_size_m", float(curb["grid_size_m"])),
            slope_threshold_pct=_positive(
                "curb.slope_threshold_pct",
                float(curb["slope_threshold_pct"]),
            ),
            dilation_size_pixels=int(curb["dilation_size_pixels"]),
            component_pixel_threshold=int(curb["component_pixel_threshold"]),
            min_segment_length_m=_positive(
                "curb.min_segment_length_m",
                float(curb["min_segment_length_m"]),
            ),
            min_endpoint_separation_m=_positive(
                "curb.min_endpoint_separation_m",
                float(curb["min_endpoint_separation_m"]),
            ),
        ),
        dropped_curb=DroppedCurbConfig(
            min_segment_bbox_diagonal_m=_positive(
                "dropped_curb.min_segment_bbox_diagonal_m",
                float(dropped["min_segment_bbox_diagonal_m"]),
            ),
            gap_min_m=_positive(
                "dropped_curb.gap_min_m",
                float(dropped["gap_min_m"]),
            ),
            gap_max_m=_positive(
                "dropped_curb.gap_max_m",
                float(dropped["gap_max_m"]),
            ),
            endpoint_neighbour_count=int(dropped["endpoint_neighbour_count"]),
        ),
        sidewalk=SidewalkConfig(
            sample_gap_coordinates=int(sidewalk["sample_gap_coordinates"]),
            local_window_points=int(sidewalk["local_window_points"]),
            near_probe_distance_m=_positive(
                "sidewalk.near_probe_distance_m",
                float(sidewalk["near_probe_distance_m"]),
            ),
            long_probe_distance_m=_positive(
                "sidewalk.long_probe_distance_m",
                float(sidewalk["long_probe_distance_m"]),
            ),
            probe_radius_m=_positive(
                "sidewalk.probe_radius_m",
                float(sidewalk["probe_radius_m"]),
            ),
            rejection_ratio=float(sidewalk["rejection_ratio"]),
            side_vote_samples=int(sidewalk["side_vote_samples"]),
            side_probe_distance_m=_positive(
                "sidewalk.side_probe_distance_m",
                float(sidewalk["side_probe_distance_m"]),
            ),
            max_search_width_m=_positive(
                "sidewalk.max_search_width_m",
                float(sidewalk["max_search_width_m"]),
            ),
            strip_half_width_m=_positive(
                "sidewalk.strip_half_width_m",
                float(sidewalk["strip_half_width_m"]),
            ),
            slope_radius_m=_positive(
                "sidewalk.slope_radius_m",
                float(sidewalk["slope_radius_m"]),
            ),
            random_seed=int(sidewalk["random_seed"]),
        ),
        scoring=ScoringConfig(
            profile=str(scoring["profile"]),
            width_zero_score_m=float(scoring["width_zero_score_m"]),
            width_full_score_m=float(scoring["width_full_score_m"]),
            slope_full_score_pct=float(scoring["slope_full_score_pct"]),
            slope_zero_score_pct=float(scoring["slope_zero_score_pct"]),
            missing_policy=str(scoring["missing_policy"]),
        ),
        output=OutputConfig(
            directory=(config_path.parent / output_directory_value).resolve(),
            geopackage_name=str(output["geopackage_name"]),
            write_graphml=bool(output["write_graphml"]),
            write_report=bool(output["write_report"]),
        ),
    )

    _validate_cross_fields(config)
    if check_paths:
        for name, source_path in (
            ("input.mesh_path", config.input.mesh_path),
            ("input.inspection_path", config.input.inspection_path),
        ):
            if not source_path.is_file():
                raise ConfigurationError(f"{name} does not exist: {source_path}")
    return config


def _validate_cross_fields(config: ProjectConfig) -> None:
    if not abs(config.input.inspection_grid_step_m - config.curb.grid_size_m) < 1e-9:
        raise ConfigurationError(
            "input.inspection_grid_step_m must match curb.grid_size_m for the "
            "mesh_test.ipynb baseline"
        )
    if config.curb.dilation_size_pixels < 1:
        raise ConfigurationError("curb.dilation_size_pixels must be positive")
    if config.curb.component_pixel_threshold < 1:
        raise ConfigurationError("curb.component_pixel_threshold must be positive")
    if config.dropped_curb.gap_min_m >= config.dropped_curb.gap_max_m:
        raise ConfigurationError("dropped_curb.gap_min_m must be less than gap_max_m")
    if config.dropped_curb.endpoint_neighbour_count != 1:
        raise ConfigurationError(
            "dropped_curb.endpoint_neighbour_count must be 1 for mesh_test.ipynb"
        )
    if config.sidewalk.sample_gap_coordinates < 1:
        raise ConfigurationError("sidewalk.sample_gap_coordinates must be positive")
    if config.sidewalk.local_window_points < 1:
        raise ConfigurationError("sidewalk.local_window_points must be positive")
    if not 0 <= config.sidewalk.rejection_ratio <= 1:
        raise ConfigurationError("sidewalk.rejection_ratio must be in [0, 1]")
    if config.sidewalk.side_vote_samples < 1:
        raise ConfigurationError("sidewalk.side_vote_samples must be positive")
    if config.scoring.width_zero_score_m >= config.scoring.width_full_score_m:
        raise ConfigurationError(
            "scoring.width_zero_score_m must be less than width_full_score_m"
        )
    if config.scoring.slope_full_score_pct >= config.scoring.slope_zero_score_pct:
        raise ConfigurationError(
            "scoring.slope_full_score_pct must be less than slope_zero_score_pct"
        )
    if config.scoring.missing_policy not in {"unknown", "zero"}:
        raise ConfigurationError("scoring.missing_policy must be 'unknown' or 'zero'")
    if not config.output.geopackage_name.lower().endswith(".gpkg"):
        raise ConfigurationError("output.geopackage_name must end with .gpkg")
