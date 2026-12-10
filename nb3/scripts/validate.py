"""Validate NB3 part solids and the selected output layout."""

from __future__ import annotations

import argparse
from collections import Counter

import assemble as A
from assembly_config import ASSEMBLY_CONFIG, AssemblyConfigError, load_assembly_config
from layout import LAYOUT_NAMES, LayoutError, load_named_layout, report_layout


def main(layout_name) -> None:
    try:
        assembly_config = load_assembly_config(ASSEMBLY_CONFIG)
    except AssemblyConfigError as exc:
        raise SystemExit(f"Assembly configuration error: {exc}") from exc

    parts = A.build_all(assembly_config)
    invalid = [part.name for part in parts if not part.shape.isValid()]
    if invalid:
        raise SystemExit("Invalid part solids: " + ", ".join(invalid))

    try:
        selected_layout = load_named_layout(
            layout_name, (part.group for part in parts), assembly_config.colors
        )
    except LayoutError as exc:
        raise SystemExit(f"Layout error: {exc}") from exc

    print(f"Parts: {len(parts)}; all solids valid")
    print(
        f"Declarative assembly: {len(assembly_config.models)} models, "
        f"{len(assembly_config.subassemblies)} subassemblies, "
        f"{len(assembly_config.instances)} instances"
    )
    print("Kinds:", dict(Counter(part.kind for part in parts)))
    report_layout(selected_layout)
    print(f"Enabled groups: {len(selected_layout.groups)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--layout', choices=LAYOUT_NAMES, default='exploded')
    args = parser.parse_args()
    main(args.layout)
