"""Build CadQuery parts from the declarative assembly configuration."""

from __future__ import annotations

from dataclasses import dataclass

import cadquery as cq
from cadquery import Vector

from assembly_config import (
    AssemblyConfig,
    InstanceDefinition,
    ModelDefinition,
    SubassemblyDefinition,
)


ORIGIN = Vector(0, 0, 0)
AXES = (Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1))


class AssemblyBuildError(ValueError):
    """Raised when configured geometry cannot be constructed."""


@dataclass
class Part:
    name: str
    shape: cq.Shape
    group: str
    kind: str = "misc"


def _rotate(shape: cq.Shape, angles: tuple[float, float, float]) -> cq.Shape:
    """Apply fixed-axis X, Y, then Z rotations around the local origin."""

    for axis, angle in zip(AXES, angles):
        if angle:
            shape = shape.rotate(ORIGIN, axis, angle)
    return shape


def normalize_model(model: ModelDefinition) -> cq.Shape:
    """Import a STEP model and normalize it into the NB3 local part frame."""

    try:
        shape = cq.importers.importStep(str(model.source), unit="MM").val()
        if model.scale != 1.0:
            shape = shape.scale(model.scale)
        shape = _rotate(shape, model.rotation)
        shape = shape.translate(Vector(*model.translation))
    except Exception as exc:
        raise AssemblyBuildError(
            f"Could not import or normalize model {model.name!r}: {model.source}"
        ) from exc
    if not shape.isValid():
        raise AssemblyBuildError(f"Normalized model {model.name!r} is not a valid solid")
    return shape


def _place(
    shape: cq.Shape,
    rotation: tuple[float, float, float],
    position: tuple[float, float, float],
) -> cq.Shape:
    placed = _rotate(shape, rotation)
    return placed.translate(Vector(*position))


def place_instance(
    shape: cq.Shape,
    instance: InstanceDefinition,
    subassembly: SubassemblyDefinition | None = None,
) -> cq.Shape:
    """Place an instance locally, then apply its optional parent placement."""

    placed = _place(shape, instance.rotation, instance.position)
    if subassembly is not None:
        placed = _place(placed, subassembly.rotation, subassembly.position)
    return placed


def place_subassembly(
    parts: list[Part], subassembly: SubassemblyDefinition
) -> list[Part]:
    """Place locally generated parts into the world as one subassembly."""

    return [
        Part(
            part.name,
            _place(part.shape, subassembly.rotation, subassembly.position),
            part.group,
            part.kind,
        )
        for part in parts
    ]


def build_configured_parts(config: AssemblyConfig) -> list[Part]:
    """Construct configured instances, importing each referenced model once."""

    normalized: dict[str, cq.Shape] = {}
    parts = []
    for instance in config.instances.values():
        if instance.model not in normalized:
            normalized[instance.model] = normalize_model(config.models[instance.model])
        parent = (
            config.subassemblies[instance.subassembly]
            if instance.subassembly is not None
            else None
        )
        shape = place_instance(normalized[instance.model], instance, parent)
        parts.append(Part(instance.name, shape, instance.group, instance.kind))
    return parts
