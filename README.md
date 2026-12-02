# NB3 CAD and exploded-view renderer

This repository contains a reproducible CadQuery model of the NB3 educational
robot and the renderer used to generate its assembled and exploded technical
illustrations.

The maintained project lives in [`nb3/`](nb3/). Source CAD and reference images
are kept separate from scripts and generated outputs. Python dependencies and
their exact resolved versions are managed by `uv`.

## Quick start

Install [`uv`](https://docs.astral.sh/uv/) if it is not already available, then
create the environment and install the locked dependencies:

```bash
uv sync
```

Run a quick review build:

```bash
uv run nb3 preview
```

Run the full 7000-pixel build:

```bash
uv run nb3 build
```

The first build can take several minutes. Results are written to `nb3/out/`:

- `NB3_assembled.step` — named assembled CAD model
- `NB3_exploded.step` — named exploded CAD model
- `NB3_exploded.svg` — editable monochrome vector illustration
- `NB3_exploded.png` — high-resolution raster illustration
- `preview.png` — 1800-pixel review image

## Commands

```bash
uv run nb3 validate                 # construct parts and check solid validity
uv run nb3 parts                    # export every part plus manifest.csv
uv run nb3 preview                  # 1800-pixel review build
uv run nb3 preview --resolution 2400
uv run nb3 preview --layout nb3/layouts/full.toml
uv run nb3 build                    # 7000-pixel full build
uv run nb3 build --resolution 5000
uv run nb3 clean                    # remove reproducible files from nb3/out/
uv run nb3 rebuild                  # clean and perform a full build
```

`uv run nb3 --help` and `uv run nb3 <command> --help` show all options.

## Project layout

```text
.
├── pyproject.toml         # project metadata and direct dependencies
├── uv.lock                # exact resolved dependency versions
├── nb3_cli.py             # maintenance command used by `uv run nb3`
└── nb3/
    ├── scripts/
    │   ├── assemble.py    # assembly coordinates and mounting relationships
    │   ├── parts.py       # CAD primitives and component geometry
    │   ├── layout.py      # strict TOML layout loader and validator
    │   ├── render.py      # HLR renderer and final exports
    │   ├── validate.py
    │   ├── export_parts.py
    │   ├── geom2d.py
    │   └── kicad_io.py
    ├── layouts/
    │   └── full.toml      # default exploded offsets and output policy
    ├── src/               # authoritative KiCad, DXF and photo inputs
    ├── models/            # retained external CAD models
    ├── out/               # generated deliverables
    └── SOURCES.md         # provenance and documented approximations
```

## Where to make changes

- Change reusable CAD primitives, fasteners, board-outline helpers, and KiCad
  footprint-to-component rules in `nb3/scripts/parts.py`.
- Change reconstructed component geometry, dimensions, physical positions,
  orientations, mounting relationships, and imported-model selection in
  `nb3/scripts/assemble.py`.
- Change exploded spacing, omit groups, or assign optional opaque group colors
  in `nb3/layouts/full.toml`. Copy that file to create alternate layouts and
  select one with `--layout`.
- Change projection, default PCB surface color, line weights, alignment lines,
  or SVG composition in `nb3/scripts/render.py`.
- Keep authoritative KiCad, DXF, and photographic inputs in `nb3/src/`.
- Keep downloaded third-party CAD models in `nb3/models/`. Currently, only the
  Adafruit half-size breadboard STEP is imported by the assembly.
- Treat files under `nb3/out/` as reproducible generated output, not source
  files. `nb3/scripts/export_parts.py` generates the individual part STEP files
  and `manifest.csv`.

Run `uv run nb3 validate` after geometry changes and `uv run nb3 preview` before
committing a full-resolution render.

## Exploded-view layouts

Layouts use TOML so offsets can be maintained without editing renderer code.
Each enabled group has an `[dx, dy, dz]` offset in millimetres. Add an optional
quoted `#RRGGBB` value to color the complete group:

```toml
[output]
assembled_step = "selected" # or "all"

[groups]
body = [0, 0, 0]
charger = [0, 0, -52]
pi = [0, 0, 60, "#b8d8ff"]  # optional opaque group color
# speaker = [0, 62, 34]     # omitted from selected outputs
```

With `assembled_step = "selected"`, omitted groups are absent from every
generated model and illustration. Use `"all"` to keep the complete assembly in
`NB3_assembled.step` while the exploded STEP, SVG, and PNG remain selected.

`validate`, `preview`, `build`, `parts`, and `rebuild` accept `--layout`. Layout
validation rejects missing files, invalid TOML, offsets other than three finite
numbers, configured names that match no assembly group, and invalid output
settings. Assembly groups absent from the file are intentional omissions and
are reported when the command runs. Optional fourth values must use quoted
`#RRGGBB`; groups without one keep white surfaces and PCBs keep light-gray tops.

## Environment maintenance

Update and re-lock dependencies deliberately:

```bash
uv lock --upgrade
uv sync
```

Recreate the local environment at any time:

```bash
rm -rf .venv
uv sync
```

`.venv/`, `.cache/`, and Python bytecode are ignored. See
[`nb3/SOURCES.md`](nb3/SOURCES.md) for component provenance and remaining
geometric approximations.
