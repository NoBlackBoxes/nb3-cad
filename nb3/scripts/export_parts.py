"""Export every part as an individual STEP file (assembled position) plus a manifest CSV."""
import argparse
import os, csv
import cadquery as cq
import assemble as A
from assembly_config import load_assembly_config
from layout import LAYOUT_NAMES, LayoutError, load_named_layout, report_layout

OUT = os.path.join(os.path.dirname(__file__), '..', 'out', 'parts')


def main(layout_name) -> None:
    os.makedirs(OUT, exist_ok=True)
    config = load_assembly_config()
    parts = A.build_all(config)
    try:
        selected_layout = load_named_layout(
            layout_name, (part.group for part in parts), config.colors
        )
    except LayoutError as exc:
        raise SystemExit(f'Layout error: {exc}') from exc
    report_layout(selected_layout)
    rows = []
    for p in parts:
        d = selected_layout.groups.get(p.group, (0, 0, 0))
        fn = f'{p.name}.step'
        cq.exporters.export(cq.Workplane().add(p.shape), os.path.join(OUT, fn))
        b = p.shape.BoundingBox()
        rows.append([p.name, p.group, p.kind, fn,
                     p.group in selected_layout.groups,
                     selected_layout.colors.get(p.group, ''), *d,
                     round(b.xmin, 2), round(b.xmax, 2), round(b.ymin, 2), round(b.ymax, 2), round(b.zmin, 2), round(b.zmax, 2)])
    with open(os.path.join(OUT, 'manifest.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['name', 'group', 'kind', 'file', 'enabled', 'color',
                    'explode_dx', 'explode_dy', 'explode_dz',
                    'xmin', 'xmax', 'ymin', 'ymax', 'zmin', 'zmax'])
        w.writerows(rows)
    print(len(rows), 'parts exported')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--layout', choices=LAYOUT_NAMES, default='exploded')
    args = parser.parse_args()
    main(args.layout)
