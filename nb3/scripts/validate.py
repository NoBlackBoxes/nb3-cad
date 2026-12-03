"""Validate NB3 part solids and an exploded-view layout."""

from __future__ import annotations

import argparse
from collections import Counter

import assemble as A
from layout import LAYOUT_NAMES, LAYOUTS, LayoutError, load_layout, report_layout


def main(layout_path) -> None:
    parts = A.build_all()
    invalid = [part.name for part in parts if not part.shape.isValid()]
    if invalid:
        raise SystemExit("Invalid part solids: " + ", ".join(invalid))

    try:
        selected_layout = load_layout(layout_path, (part.group for part in parts))
    except LayoutError as exc:
        raise SystemExit(f"Layout error: {exc}") from exc

    print(f"Parts: {len(parts)}; all solids valid")
    print("Kinds:", dict(Counter(part.kind for part in parts)))
    report_layout(selected_layout)
    print(f"Enabled groups: {len(selected_layout.groups)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--layout', choices=LAYOUT_NAMES, default='exploded')
    args = parser.parse_args()
    main(LAYOUTS[args.layout])
