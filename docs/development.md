# Development and maintenance

> **Purpose:** Collect commands, dependencies, tests, output rules, maintenance,
> and known limitations away from the introductory README.
>
> **Assumes:** Familiarity with the [architecture](architecture.md).
>
> **Read first:** [Architecture](architecture.md).
>
> **Next:** Return to the [documentation index](README.md) for a task-specific guide.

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

```bash
uv run nb3 validate
uv run nb3 validate --layout assembled
uv run nb3 parts
uv run nb3 parts --layout assembled
uv run nb3 build --layout exploded
uv run nb3 build --layout assembled
uv run nb3 build --layout exploded --resolution 1800
uv run nb3 animate
uv run nb3 animate --format gif
uv run nb3 animate --format gif --duration 5 --resolution 1600
uv run nb3 clean
```

`uv run nb3 --help` and `uv run nb3 <command> --help` are authoritative for
available options.

### Defaults

| Command | Defaults |
| --- | --- |
| `validate` | exploded layout |
| `parts` | exploded layout |
| `build` | exploded layout, 7000-pixel PNG width |
| `animate` | MP4, 1200 × 900, 4 seconds, 30 fps |

Animation width must be even. Height is calculated at 4:3 and made even for
the video encoder.

## Generated outputs

All reproducible deliverables go under `nb3/out/`:

```text
NB3_<layout>.step
NB3_<layout>.svg
NB3_<layout>_<resolution>.png
NB3_exploded_animation_<resolution>.mp4
NB3_exploded_animation_<resolution>.gif
parts/<part>.step
parts/manifest.csv
```

`parts` exports every built part. The manifest records names, groups, kinds,
colors, exploded offsets, and whether each group is enabled by the selected
layout. The FreeCAD animation macro imports only rows marked as enabled.

`uv run nb3 clean` removes generated deliverables. Files under `nb3/src/` are
never generated and must not be cleaned.

## Layout behavior

`--layout exploded` loads `nb3/layouts/exploded.toml`. `--layout assembled`
synthesizes all built groups with zero offsets; it does not read an assembled
TOML file.

Layout validation rejects invalid TOML, malformed offsets, colors other than a
quoted `#RRGGBB`, and unknown settings. A group absent from `exploded.toml` is
an intentional omission. An entry for an optional group not currently built is
reported as “Not built” and ignored.

## Where to make changes

- Shared CAD primitives, fasteners, board helpers, and footprint-to-component
  rules: `nb3/scripts/parts.py`.
- Generated geometry and mounting relationships:
  `nb3/scripts/subassemblies/`.
- Physical placement, imported models, parent frames, and shared colors:
  `nb3/assembly.toml`.
- Exploded offsets, omissions, and illustration-only colors:
  `nb3/layouts/exploded.toml`.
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
  including servo dimensions and caster spacer assumptions.
- **Two rendering implementations.** Static technical line art and FreeCAD
  animation share assembly data but maintain separate camera and appearance
  controls. See [Rendering](rendering.md) before changing either.

[^uv]: [uv project guide](https://docs.astral.sh/uv/guides/projects/)
[^freecad]: [FreeCAD documentation](https://www.freecad.org/manual/)
[^ffmpeg]: [FFmpeg documentation](https://ffmpeg.org/documentation.html)
