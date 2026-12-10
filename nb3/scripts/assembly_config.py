"""Load declarative STEP models, physical placements, and group colors."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
import tomllib


ASSEMBLY_CONFIG = Path(__file__).resolve().parent.parent / "assembly.toml"
SCHEMA_VERSION = 1


class AssemblyConfigError(ValueError):
    """Raised when the declarative assembly configuration is invalid."""


@dataclass(frozen=True)
class ModelDefinition:
    name: str
    source: Path
    scale: float
    rotation: tuple[float, float, float]
    translation: tuple[float, float, float]


@dataclass(frozen=True)
class SubassemblyDefinition:
    name: str
    position: tuple[float, float, float]
    rotation: tuple[float, float, float]


@dataclass(frozen=True)
class InstanceDefinition:
    name: str
    model: str
    group: str
    kind: str
    position: tuple[float, float, float]
    rotation: tuple[float, float, float]
    subassembly: str | None


@dataclass(frozen=True)
class AssemblyConfig:
    path: Path
    colors: dict[str, str]
    models: dict[str, ModelDefinition]
    subassemblies: dict[str, SubassemblyDefinition]
    instances: dict[str, InstanceDefinition]


def _vector(raw, field: str) -> tuple[float, float, float]:
    if not isinstance(raw, list) or len(raw) != 3:
        raise AssemblyConfigError(f"{field} must contain three numbers")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        for value in raw
    ):
        raise AssemblyConfigError(f"{field} must contain three numbers")
    result = tuple(float(value) for value in raw)
    if not all(math.isfinite(value) for value in result):
        raise AssemblyConfigError(f"{field} must contain finite numbers")
    return result


def _table(document: dict, name: str, path: Path) -> dict:
    value = document.get(name)
    if not isinstance(value, dict):
        raise AssemblyConfigError(f"Assembly must contain a [{name}] table: {path}")
    return value


def _fields(raw: object, section: str, allowed: set[str]) -> dict:
    if not isinstance(raw, dict):
        raise AssemblyConfigError(f"{section} must be a TOML table")
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise AssemblyConfigError(
            f"Unknown field(s) in {section}: " + ", ".join(unknown)
        )
    return raw


def _source_path(raw: object, config_path: Path, model_name: str) -> Path:
    if not isinstance(raw, str) or not raw:
        raise AssemblyConfigError(f"models.{model_name}.source must be a path")
    source = Path(raw)
    if source.is_absolute():
        raise AssemblyConfigError(
            f"models.{model_name}.source must stay inside the nb3 directory"
        )
    resolved = (config_path.parent / source).resolve()
    try:
        resolved.relative_to(config_path.parent)
    except ValueError as exc:
        raise AssemblyConfigError(
            f"models.{model_name}.source must stay inside the nb3 directory"
        ) from exc
    if resolved.suffix.lower() not in {".step", ".stp"}:
        raise AssemblyConfigError(
            f"models.{model_name}.source must be a STEP file"
        )
    if not resolved.is_file():
        raise AssemblyConfigError(
            f"models.{model_name}.source does not exist: {resolved}"
        )
    return resolved


def _color(raw: object, field: str) -> str:
    if not isinstance(raw, str) or re.fullmatch(r"#[0-9A-Fa-f]{6}", raw) is None:
        raise AssemblyConfigError(f"{field} must use #RRGGBB format")
    return raw.lower()


def load_assembly_config(path: str | Path = ASSEMBLY_CONFIG) -> AssemblyConfig:
    """Read the versioned assembly schema without constructing CAD geometry."""

    config_path = Path(path).expanduser().resolve()
    try:
        with config_path.open("rb") as stream:
            document = tomllib.load(stream)
    except FileNotFoundError as exc:
        raise AssemblyConfigError(
            f"Assembly configuration does not exist: {config_path}"
        ) from exc
    except tomllib.TOMLDecodeError as exc:
        raise AssemblyConfigError(f"Invalid TOML in {config_path}: {exc}") from exc

    unexpected = sorted(
        set(document)
        - {"schema_version", "colors", "models", "subassemblies", "instances"}
    )
    if unexpected:
        raise AssemblyConfigError(
            "Unknown top-level assembly section(s): " + ", ".join(unexpected)
        )
    version = document.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        raise AssemblyConfigError(
            f"schema_version must be {SCHEMA_VERSION}; got {version!r}"
        )

    raw_colors = document.get("colors", {})
    if not isinstance(raw_colors, dict):
        raise AssemblyConfigError(f"colors must be a TOML table: {config_path}")
    colors = {
        name: _color(value, f"colors.{name}")
        for name, value in raw_colors.items()
    }

    raw_models = _table(document, "models", config_path)
    models: dict[str, ModelDefinition] = {}
    for name, value in raw_models.items():
        section = f"models.{name}"
        raw = _fields(
            value,
            section,
            {"source", "scale", "rotation", "translation"},
        )
        source = _source_path(raw.get("source"), config_path, name)
        scale = raw.get("scale", 1.0)
        if (
            isinstance(scale, bool)
            or not isinstance(scale, (int, float))
            or not math.isfinite(scale)
            or scale <= 0
        ):
            raise AssemblyConfigError(f"{section}.scale must be positive and finite")
        models[name] = ModelDefinition(
            name=name,
            source=source,
            scale=float(scale),
            rotation=_vector(raw.get("rotation", [0, 0, 0]), f"{section}.rotation"),
            translation=_vector(
                raw.get("translation", [0, 0, 0]), f"{section}.translation"
            ),
        )

    raw_subassemblies = document.get("subassemblies", {})
    if not isinstance(raw_subassemblies, dict):
        raise AssemblyConfigError(
            f"subassemblies must be a TOML table: {config_path}"
        )
    subassemblies: dict[str, SubassemblyDefinition] = {}
    for name, value in raw_subassemblies.items():
        section = f"subassemblies.{name}"
        raw = _fields(value, section, {"position", "rotation"})
        subassemblies[name] = SubassemblyDefinition(
            name=name,
            position=_vector(raw.get("position", [0, 0, 0]), f"{section}.position"),
            rotation=_vector(raw.get("rotation", [0, 0, 0]), f"{section}.rotation"),
        )

    raw_instances = _table(document, "instances", config_path)
    instances: dict[str, InstanceDefinition] = {}
    for name, value in raw_instances.items():
        section = f"instances.{name}"
        raw = _fields(
            value,
            section,
            {"model", "group", "kind", "position", "rotation", "subassembly"},
        )
        model = raw.get("model")
        group = raw.get("group")
        kind = raw.get("kind", "misc")
        subassembly = raw.get("subassembly")
        if not isinstance(model, str) or model not in models:
            raise AssemblyConfigError(
                f"{section}.model must name a model defined in [models]"
            )
        if not isinstance(group, str) or not group:
            raise AssemblyConfigError(f"{section}.group must be a non-empty string")
        if not isinstance(kind, str) or not kind:
            raise AssemblyConfigError(f"{section}.kind must be a non-empty string")
        if subassembly is not None and (
            not isinstance(subassembly, str) or subassembly not in subassemblies
        ):
            raise AssemblyConfigError(
                f"{section}.subassembly must name a configured subassembly"
            )
        instances[name] = InstanceDefinition(
            name=name,
            model=model,
            group=group,
            kind=kind,
            position=_vector(raw.get("position", [0, 0, 0]), f"{section}.position"),
            rotation=_vector(raw.get("rotation", [0, 0, 0]), f"{section}.rotation"),
            subassembly=subassembly,
        )

    return AssemblyConfig(
        path=config_path,
        colors=colors,
        models=models,
        subassemblies=subassemblies,
        instances=instances,
    )
