"""Validate NB3 part solids and the exploded layout file."""

from __future__ import annotations

from collections import Counter

from assemble import load_assembly
from layout import report_layout


def main() -> None:
    config, parts, layout = load_assembly()
    invalid = [part.name for part in parts if not part.shape.isValid()]
    if invalid:
        raise SystemExit("Invalid part solids: " + ", ".join(invalid))

    print(f"Parts: {len(parts)}; all solids valid")
    print(
        f"Declarative assembly: {len(config.models)} models, "
        f"{len(config.subassemblies)} subassemblies, "
        f"{len(config.instances)} instances"
    )
    print("Kinds:", dict(Counter(part.kind for part in parts)))
    report_layout(layout)
    print(f"Enabled groups: {len(layout.groups)}")


if __name__ == "__main__":
    main()
