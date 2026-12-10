"""Load and validate exploded or assembled output layouts."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
import tomllib
from typing import Iterable


LAYOUTS_DIR = Path(__file__).resolve().parent.parent / "layouts"
LAYOUT_NAMES = ("exploded", "assembled")
EXPLODED_LAYOUT = LAYOUTS_DIR / "exploded.toml"


class LayoutError(ValueError):
    """Raised when a layout file is missing or invalid."""


@dataclass(frozen=True)
class Layout:
    name: str
    path: Path | None
    groups: dict[str, tuple[float, float, float]]
    colors: dict[str, str]
    omitted_groups: tuple[str, ...]
    # Configured groups the assembly does not build, e.g. optional parts
    # commented out in assembly.toml. Skipped, and reported in case of typos.
    ignored_groups: tuple[str, ...] = ()


def load_layout(
    path: str | Path,
    known_groups: Iterable[str],
    base_colors: dict[str, str] | None = None,
) -> Layout:
    """Read a layout and validate it against the assembly's group names."""

    layout_path = Path(path).expanduser().resolve()
    try:
        with layout_path.open("rb") as stream:
            document = tomllib.load(stream)
    except FileNotFoundError as exc:
        raise LayoutError(f"Layout file does not exist: {layout_path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise LayoutError(f"Invalid TOML in {layout_path}: {exc}") from exc

    unexpected_sections = sorted(set(document) - {"groups"})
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
    colors = dict(base_colors or {})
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
    ignored = tuple(sorted((set(groups) | set(colors)) - known))
    return Layout(
        name=layout_path.stem,
        path=layout_path,
        groups={name: offset for name, offset in groups.items() if name in known},
        colors={name: color for name, color in colors.items() if name in known},
        omitted_groups=tuple(sorted(known - set(groups))),
        ignored_groups=ignored,
    )


def load_named_layout(
    name: str,
    known_groups: Iterable[str],
    base_colors: dict[str, str] | None = None,
) -> Layout:
    """Load the exploded layout or synthesize the assembled layout."""

    if name not in LAYOUT_NAMES:
        raise LayoutError(f"Unknown layout: {name}")
    known = set(known_groups)
    colors = dict(base_colors or {})
    if name == "exploded":
        return load_layout(EXPLODED_LAYOUT, known, colors)
    return Layout(
        name="assembled",
        path=None,
        groups={group: (0.0, 0.0, 0.0) for group in sorted(known)},
        colors={group: color for group, color in colors.items() if group in known},
        omitted_groups=(),
        ignored_groups=tuple(sorted(set(colors) - known)),
    )


def report_layout(layout: Layout) -> None:
    """Print the selected layout and any intentionally omitted groups."""

    source = layout.path if layout.path is not None else "assembled (assembly.toml)"
    print(f"Layout: {source}")
    if layout.omitted_groups:
        print("Omitted assembly groups:", ", ".join(layout.omitted_groups))
    if layout.ignored_groups:
        print("Not built, so ignored (check for typos):", ", ".join(layout.ignored_groups))
