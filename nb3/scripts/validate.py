"""Validate NB3 part solids and an exploded-view layout."""

from __future__ import annotations

import argparse
from collections import Counter

import assemble as A
from layout import DEFAULT_LAYOUT, LayoutError, load_layout, report_layout


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout", default=str(DEFAULT_LAYOUT))
    args = parser.parse_args()

    parts = A.build_all()
    invalid = [part.name for part in parts if not part.shape.isValid()]
    if invalid:
        raise SystemExit("Invalid part solids: " + ", ".join(invalid))

    try:
        selected_layout = load_layout(args.layout, (part.group for part in parts))
    except LayoutError as exc:
        raise SystemExit(f"Layout error: {exc}") from exc

    print(f"Parts: {len(parts)}; all solids valid")
    print("Kinds:", dict(Counter(part.kind for part in parts)))
    report_layout(selected_layout)
    print(f"Enabled groups: {len(selected_layout.groups)}")


if __name__ == "__main__":
    main()
