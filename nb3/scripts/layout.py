"""Load and validate the exploded-view layout."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
import tomllib
from typing import Iterable


DEFAULT_LAYOUT = Path(__file__).resolve().parent.parent / "layouts" / "full.toml"


class LayoutError(ValueError):
    """Raised when a layout file is missing or invalid."""


@dataclass(frozen=True)
class Layout:
    path: Path
    groups: dict[str, tuple[float, float, float]]
    colors: dict[str, str]
    assembled_step: str
    omitted_groups: tuple[str, ...]


def load_layout(path: str | Path, known_groups: Iterable[str]) -> Layout:
    """Read a layout and validate it against the assembly's group names."""

    layout_path = Path(path).expanduser().resolve()
    try:
        with layout_path.open("rb") as stream:
            document = tomllib.load(stream)
    except FileNotFoundError as exc:
        raise LayoutError(f"Layout file does not exist: {layout_path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise LayoutError(f"Invalid TOML in {layout_path}: {exc}") from exc

    unexpected_sections = sorted(set(document) - {"groups", "output"})
    if unexpected_sections:
        raise LayoutError(
            "Unknown top-level layout section(s): " + ", ".join(unexpected_sections)
        )

    raw_groups = document.get("groups")
    if not isinstance(raw_groups, dict):
        raise LayoutError(f"Layout must contain a [groups] table: {layout_path}")
    if not raw_groups:
        raise LayoutError(f"Layout must enable at least one group: {layout_path}")

    groups: dict[str, tuple[float, float, float]] = {}
    colors: dict[str, str] = {}
    for name, raw_group in raw_groups.items():
        if not isinstance(raw_group, list) or len(raw_group) not in (3, 4):
            raise LayoutError(
                f"Layout group {name!r} must contain three offsets and an optional color"
            )
        raw_offset = raw_group[:3]
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            for value in raw_offset
        ):
            raise LayoutError(f"Layout group {name!r} contains a non-numeric offset")
        offset = tuple(float(value) for value in raw_offset)
        if not all(math.isfinite(value) for value in offset):
            raise LayoutError(f"Layout group {name!r} contains a non-finite offset")
        groups[name] = offset
        if len(raw_group) == 4:
            color = raw_group[3]
            if (
                not isinstance(color, str)
                or re.fullmatch(r"#[0-9A-Fa-f]{6}", color) is None
            ):
                raise LayoutError(f"Layout color {name!r} must use #RRGGBB format")
            colors[name] = color.lower()

    known = set(known_groups)
    unknown = sorted(set(groups) - known)
    if unknown:
        raise LayoutError(
            "Layout group(s) match no assembly group: " + ", ".join(unknown)
        )

    raw_output = document.get("output", {})
    if not isinstance(raw_output, dict):
        raise LayoutError("[output] must be a TOML table")
    unexpected_output = sorted(set(raw_output) - {"assembled_step"})
    if unexpected_output:
        raise LayoutError(
            "Unknown [output] setting(s): " + ", ".join(unexpected_output)
        )
    assembled_step = raw_output.get("assembled_step", "selected")
    if assembled_step not in ("selected", "all"):
        raise LayoutError("output.assembled_step must be either 'selected' or 'all'")

    return Layout(
        path=layout_path,
        groups=groups,
        colors=colors,
        assembled_step=assembled_step,
        omitted_groups=tuple(sorted(known - set(groups))),
    )


def report_layout(layout: Layout) -> None:
    """Print the selected layout and any intentionally omitted groups."""

    print(f"Layout: {layout.path}")
    if layout.omitted_groups:
        print("Omitted assembly groups:", ", ".join(layout.omitted_groups))
