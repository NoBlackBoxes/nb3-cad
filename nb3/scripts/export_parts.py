"""Export every part as an individual STEP file plus a manifest CSV.

The STEP files keep the assembled position. The manifest adds each part's
exploded offset and color, which the animation uses.
"""
import glob, os, csv
import cadquery as cq
from assemble import load_assembly
from layout import report_layout

OUT = os.path.join(os.path.dirname(__file__), '..', 'out', 'parts')


def main() -> None:
    _, parts, layout = load_assembly()
    report_layout(layout)
    os.makedirs(OUT, exist_ok=True)
    # Remove earlier exports so parts no longer in the assembly do not linger.
    for old in glob.glob(os.path.join(OUT, '*.step')):
        os.remove(old)
    rows = []
    for p in parts:
        d = layout.groups.get(p.group, (0, 0, 0))
        fn = f'{p.name}.step'
        cq.exporters.export(cq.Workplane().add(p.shape), os.path.join(OUT, fn))
        b = p.shape.BoundingBox()
        rows.append([p.name, p.group, p.kind, fn,
                     p.group in layout.groups,
                     layout.colors.get(p.group, ''), *d,
                     round(b.xmin, 2), round(b.xmax, 2), round(b.ymin, 2), round(b.ymax, 2), round(b.zmin, 2), round(b.zmax, 2)])
    with open(os.path.join(OUT, 'manifest.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['name', 'group', 'kind', 'file', 'enabled', 'color',
                    'explode_dx', 'explode_dy', 'explode_dz',
                    'xmin', 'xmax', 'ymin', 'ymax', 'zmin', 'zmax'])
        w.writerows(rows)
    print(len(rows), 'parts exported')


if __name__ == '__main__':
    main()
