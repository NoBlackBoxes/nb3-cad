# NB3 CAD and exploded-view renderer

This repository contains the reproducible CadQuery assembly of NB3 and the
renderer used to generate its exploded technical illustrations. It combines
the original KiCad boards and DXF plates with maintained component geometry to
produce STEP models, SVG linework, and high-resolution PNG output.

Three Python packages do most of the specialist geometry work:

- **CadQuery** is a Python CAD library. The scripts use it to construct solid
  parts, place them in the assembly, and export the assembled and exploded STEP
  models.
- **ezdxf** reads the original DXF drawings. Those drawings define the 2D
  outlines, holes, and slots of the laser-cut acrylic parts before CadQuery
  turns them into 3D plates.
- **Shapely** performs 2D computational geometry for the illustration renderer.
  It combines and clips projected polygons to determine visible surfaces,
  fills, and outlines in the final SVG; it does not create the 3D CAD model.

![NB3 exploded technical illustration](docs/nb3-exploded.png)

Source CAD and reference images live under [`nb3/`](nb3/), separate from scripts
and generated outputs. Python dependencies and their exact resolved versions
are managed by `uv`.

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

Rendering can take several minutes. Shared outputs are written to `nb3/out/`:

- `NB3_assembled.step` — named assembled CAD model
- `NB3_exploded.step` — named exploded CAD model
- `NB3_exploded.svg` — editable SVG with vector linework and embedded group colors

`build` also writes `NB3_exploded.png` at the requested resolution. `preview`
instead writes only `preview.png` at a fixed width of 1800 pixels.

## Commands

```bash
uv run nb3 validate                 # construct parts and check solid validity
uv run nb3 parts                    # export every part plus manifest.csv
uv run nb3 preview                  # 1800-pixel review build
uv run nb3 build                    # 7000-pixel full build
uv run nb3 build --resolution 5000
uv run nb3 clean                    # remove reproducible files from nb3/out/
```

`uv run nb3 --help` and `uv run nb3 <command> --help` show all options.

## Project layout

```text
.
├── docs/
│   └── nb3-exploded.png  # README illustration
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
    │   └── full.toml      # exploded offsets, omissions, and group colors
    ├── src/               # authoritative KiCad, DXF and photo inputs
    ├── models/            # retained external CAD models
    ├── out/               # generated deliverables
    └── SOURCES.md         # provenance and documented approximations
```

## How the commands run

The main rendering path starts at the `nb3` project command registered in
`pyproject.toml`:

```mermaid
sequenceDiagram
    actor Developer
    participant uv
    participant CLI as nb3_cli.py
    participant Render as render.py
    participant Assembly as assemble.py
    participant Geometry as parts.py / geom2d.py / kicad_io.py
    participant Sources as src/ and models/
    participant Layout as layouts/full.toml
    participant Output as nb3/out/

    Developer->>uv: uv run nb3 preview/build
    uv->>CLI: nb3_cli.main()
    Note over uv,CLI: Registered in pyproject.toml

    CLI->>Render: Run preview or build mode
    Render->>Assembly: build_all()

    loop Build each robot subsystem
        Assembly->>Geometry: Create boards, fasteners and components
        Geometry->>Sources: Read KiCad, DXF or STEP source
        Sources-->>Geometry: Source geometry
        Geometry-->>Assembly: CadQuery solid
    end

    Assembly-->>Render: Part objects
    Note over Assembly,Render: name, shape, group and kind

    Render->>Layout: Load offsets, omissions and colors
    Layout-->>Render: Validated group configuration
    Render->>Render: Select groups and apply offsets
    Render->>Output: NB3_assembled.step
    Render->>Output: NB3_exploded.step
    Render->>Render: Hidden-line removal and tessellation
    Render->>Render: PCB fills, colors and object outlines
    Render->>Output: NB3_exploded.svg

    alt preview
        Render->>Output: preview.png at 1800 px
    else build
        Render->>Output: NB3_exploded.png at requested resolution
    end

    Render-->>CLI: Complete
    CLI-->>Developer: Command finished
```

The maintenance commands reuse the same assembly and layout code:

```mermaid
sequenceDiagram
    actor Developer
    participant uv
    participant CLI as nb3_cli.py
    participant Validate as validate.py
    participant Export as export_parts.py
    participant Assembly as assemble.py
    participant Layout as layouts/full.toml
    participant Output as nb3/out/

    Developer->>uv: uv run nb3 validate/parts/clean
    uv->>CLI: nb3_cli.main()

    alt validate
        CLI->>Validate: Run validation
        Validate->>Assembly: build_all()
        Assembly-->>Validate: All Part objects
        Validate->>Layout: Load and validate layout
        Validate-->>Developer: Solid, kind and group report
    else parts
        CLI->>Export: Run part export
        Export->>Assembly: build_all()
        Assembly-->>Export: All Part objects
        Export->>Layout: Load offsets
        Export->>Output: Part STEP files and manifest.csv
    else clean
        CLI->>Output: Remove reproducible generated files
        Output-->>Developer: Cleanup complete
    end
```

## Where to make changes

- Change reusable CAD primitives, fasteners, board-outline helpers, and KiCad
  footprint-to-component rules in `nb3/scripts/parts.py`.
- Change reconstructed component geometry, dimensions, physical positions,
  orientations, mounting relationships, and imported-model selection in
  `nb3/scripts/assemble.py`.
- Change exploded spacing, omit groups, or assign optional opaque group colors
  in `nb3/layouts/full.toml`.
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

## Exploded-view layout

The layout uses TOML so offsets can be maintained without editing renderer code.
Each enabled group has an `[dx, dy, dz]` offset in millimetres. Add an optional
quoted `#RRGGBB` value. For groups containing a PCB, it colors only the visible
PCB top; for other groups, it colors the complete visible object:

```toml
[groups]
body = [0, 0, 0]
charger = [0, 0, -52]
pi = [0, 0, 60, "#b8d8ff"]  # optional opaque group color
# speaker = [0, 62, 34]     # omitted from exploded outputs
```

Commented groups are omitted from the exploded STEP, SVG, and PNG. The assembled
STEP always contains the complete assembly.

Every command uses `nb3/layouts/full.toml`. Layout validation rejects missing
files, invalid TOML, offsets other than three finite numbers, configured names
that match no assembly group, and unknown settings. Assembly groups absent from
the file are intentional omissions and are reported when the command runs.
Optional fourth values must use quoted `#RRGGBB`; groups without one keep white
surfaces and PCBs keep light-gray tops.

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
