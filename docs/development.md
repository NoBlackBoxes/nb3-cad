# Development and maintenance

This guide collects commands, dependencies, tests, output rules, maintenance,
and known limitations. The [architecture guide](architecture.md) provides the
corresponding pipeline context.

## Environment

Python 3.11–3.14 is supported. `uv` creates `.venv`, installs the direct and
transitive dependencies, and keeps them synchronized with `uv.lock`.[^uv]

```bash
uv sync
```

The principal direct dependencies are:

| Package | Job |
| --- | --- |
| CadQuery | Solid construction, STEP import/export, transforms, Open CASCADE access |
| ezdxf | DXF parsing |
| Shapely | Projected 2D clipping and union operations |
| CairoSVG | SVG-to-PNG conversion |
| NumPy | Projection vector and numeric operations |

FreeCAD and FFmpeg are optional system programs used only by animation. They
must be available on `PATH`.[^freecad][^ffmpeg]

## Commands

The standalone [command reference](commands.md) lists every `nb3` command,
option, default, dependency, and generated filename. Use it as the single
lookup page for running the project.

## Generated-output policy

All reproducible deliverables go under `nb3/out/`. The command reference lists
their exact names. `uv run nb3 clean` removes generated deliverables; files
under `nb3/src/` are source material and are never cleaned.

## Layout behavior

Only `build` has a layout option; `validate`, `parts`, and `animate` always use
`exploded.toml`.

`--layout exploded` loads `nb3/exploded.toml`. `--layout assembled`
synthesizes all built groups with zero offsets; it does not read an assembled
TOML file.

Layout validation rejects invalid TOML, malformed offsets, colors (set those in
`assembly.toml`), and unknown settings. A group absent from `exploded.toml` is
an intentional omission. An entry for an optional group not currently built is
reported as “Not built” and ignored.

## Where to make changes

- Shared CAD primitives, fasteners, board helpers, and footprint-to-component
  rules: `nb3/scripts/parts.py`.
- Generated geometry and mounting relationships:
  `nb3/scripts/subassemblies/`.
- Physical placement, imported models, parent frames, and colors:
  `nb3/assembly.toml`.
- Exploded offsets and omissions: `nb3/exploded.toml`.
- Static projection, line hierarchy, PCB fills, alignment lines, and SVG:
  `nb3/scripts/render.py`.
- Animation camera, framing, and material appearance:
  `nb3/scripts/animate_freecad.py`.
- Original KiCad/DXF and vendor sources: `nb3/src/` and `nb3/src/parts/`.
- Source attribution and approximations: `nb3/SOURCES.md`.

## Tests

After configuration or code changes:

```bash
uv run python -m unittest discover -s tests
```

The assembly parity test rebuilds the complete catalog, including the optional
charger, and compares each part with `tests/data/assembly_baseline.csv`. It is
slower and opt-in:

```bash
NB3_RUN_ASSEMBLY_BASELINE=1 uv run python -m unittest tests.test_assembly_baseline
```

After geometry or appearance changes, also make 1800-pixel assembled and
exploded review renders. Tests can verify transforms and solids; they cannot
decide whether a technical illustration reads clearly.

## Dependency maintenance

Upgrade deliberately, then run tests and review builds:

```bash
uv lock --upgrade
uv sync
```

To recreate the local environment, remove `.venv/` and run `uv sync` again.
`.venv/`, `.cache/`, Python bytecode, and generated output are ignored.

## Known limitations

- **Occasional hidden edges through holes.** Open CASCADE hidden-line removal
  can show an edge behind a hole when it grazes the rim. Slightly changing that
  group's exploded offset is the practical workaround.
- **Charger and rear Pi screws are mutually exclusive.** The comments document
  this, but configuration does not enforce it.
- **Simplified fasteners.** Threads are not modelled. The reconstructed servo
  spline has no screw hole, so the wheel-horn screw passes through it.
- **Approximated geometry.** Consult `nb3/SOURCES.md` for current details,
  including servo dimensions, caster spacer assumptions, and where the
  third-party Raspberry Pi model differs from its official drawing.
- **Two rendering implementations.** Static technical line art and FreeCAD
  animation share assembly data but maintain separate camera and appearance
  controls. See [Rendering](rendering.md) before changing either.

[^uv]: [uv project guide](https://docs.astral.sh/uv/guides/projects/)
[^freecad]: [FreeCAD documentation](https://www.freecad.org/manual/)
[^ffmpeg]: [FFmpeg documentation](https://ffmpeg.org/documentation.html)

---

[← Previous: Rendering](rendering.md) · [Documentation index](README.md)
