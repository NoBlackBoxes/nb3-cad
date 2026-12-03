# NB3 CAD and exploded-view renderer

![NB3 exploded technical illustration](docs/NB3_exploded_animation_4000.gif)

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


Source CAD and reference images live under [`nb3/`](nb3/), separate from scripts
and generated outputs. Python dependencies and their exact resolved versions
are managed by `uv`.

## Quick start

Install [`uv`](https://docs.astral.sh/uv/) if it is not already available, then
create the environment and install the locked dependencies:

```bash
uv sync
```

Run a smaller exploded or assembled review build:

```bash
uv run nb3 build --layout exploded --resolution 1800
uv run nb3 build --layout assembled --resolution 1800
```

Run the full 7000-pixel exploded build:

```bash
uv run nb3 build --layout exploded
```

Rendering can take several minutes. Outputs are written to `nb3/out/` and use
the selected layout name:

- `NB3_<layout>.step` — named CAD model in the selected layout
- `NB3_<layout>.svg` — editable SVG with vector linework and embedded colors
- `NB3_<layout>_<resolution>.png` — raster image at the requested pixel width

For example, an 1800-pixel assembled build writes `NB3_assembled.step`,
`NB3_assembled.svg`, and `NB3_assembled_1800.png`.

## Commands

```bash
uv run nb3 validate                 # construct parts and check solid validity
uv run nb3 parts                    # export every part plus manifest.csv
uv run nb3 build --layout exploded  # 7000-pixel exploded build
uv run nb3 build --layout assembled # 7000-pixel assembled build
uv run nb3 build --layout exploded --resolution 1800
uv run nb3 build --layout assembled --resolution 1800
uv run nb3 build --layout exploded --resolution 5000
uv run nb3 animate                  # assembled-to-exploded MP4
uv run nb3 animate --format gif     # assembled-to-exploded GIF
uv run nb3 clean                    # remove reproducible files from nb3/out/
```

`uv run nb3 --help` and `uv run nb3 <command> --help` show all options.

### Animation

Animation is optional and requires `FreeCAD` and `ffmpeg` on `PATH`. It uses
the enabled groups, colors, and offsets in `nb3/layouts/exploded.toml`:

```bash
uv run nb3 animate
uv run nb3 animate --format gif --duration 5 --resolution 1600
```

The command exports the individual parts, briefly opens FreeCAD to render a
fixed perspective view as temporary PNG frames, then uses FFmpeg to encode
`NB3_exploded_animation_<resolution>.mp4` or `.gif` under `nb3/out/`. The
temporary frames are removed automatically. Animation resolutions must be even.

## Project layout

```text
.
├── docs/
│   ├── NB3_exploded_animation_4000.gif # README animation
│   └── NB3_assembled_1800.png           # static illustration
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
    │   ├── animate_freecad.py # FreeCAD viewport animation frames
    │   ├── geom2d.py
    │   └── kicad_io.py
    ├── layouts/
    │   ├── exploded.toml  # exploded offsets, omissions, and group colors
    │   └── assembled.toml # zero offsets with the same color controls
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
    participant Layout as layouts/exploded.toml or assembled.toml
    participant Output as nb3/out/

    Developer->>uv: uv run nb3 build [--resolution N]
    uv->>CLI: nb3_cli.main()
    Note over uv,CLI: Registered in pyproject.toml

    CLI->>Render: Run with selected resolution and layout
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
    Render->>Output: NB3_layout.step
    Render->>Render: Hidden-line removal and tessellation
    Render->>Render: PCB fills, colors and object outlines
    Render->>Output: NB3_layout.svg

    Render->>Output: NB3_layout_N.png at requested resolution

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
    participant Layout as layouts/exploded.toml or assembled.toml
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

The optional animation follows a separate, deliberately small pipeline:

```mermaid
flowchart LR
    CLI[uv run nb3 animate] --> Export[export_parts.py]
    Export --> Parts[Part STEP files and manifest.csv]
    Parts --> FreeCAD[FreeCAD macro]
    FreeCAD --> Frames[Temporary PNG frames]
    Frames --> FFmpeg[FFmpeg]
    FFmpeg --> Animation[MP4 or GIF in nb3/out/]
```

## Where to make changes

- Change reusable CAD primitives, fasteners, board-outline helpers, and KiCad
  footprint-to-component rules in `nb3/scripts/parts.py`.
- Change reconstructed component geometry, dimensions, physical positions,
  orientations, mounting relationships, and imported-model selection in
  `nb3/scripts/assemble.py`.
- Change exploded spacing, omit groups, or assign optional opaque group colors
  in `nb3/layouts/exploded.toml`. Maintain the zero-offset assembled view in
  `nb3/layouts/assembled.toml`.
- Change projection, default PCB surface color, line weights, alignment lines,
  or SVG composition in `nb3/scripts/render.py`.
- Change the animation camera, framing, or FreeCAD appearance in
  `nb3/scripts/animate_freecad.py`.
- Keep authoritative KiCad, DXF, and photographic inputs in `nb3/src/`.
- Keep downloaded third-party CAD models and datasheets in `nb3/models/`, one
  folder per supplier. The assembly imports the Adafruit half-size breadboard
  and the Pololu ball caster and 60 × 8 mm wheel STEPs; see `nb3/SOURCES.md`.
- Treat files under `nb3/out/` as reproducible generated output, not source
  files. `nb3/scripts/export_parts.py` generates the individual part STEP files
  and `manifest.csv`.

Run `uv run nb3 validate` after geometry changes and
`uv run nb3 build --resolution 1800` before committing a full-resolution render.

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

Commented groups are omitted from that layout's STEP, SVG, and PNG. Enabled
groups use the offsets and colors from the selected file.

Commands use `nb3/layouts/exploded.toml` by default. Pass `--layout assembled`
to `build`, `validate`, or `parts` to use
`nb3/layouts/assembled.toml` instead. Layout validation rejects missing files,
invalid TOML, offsets other than three finite numbers, configured names that
match no assembly group, and unknown settings. Assembly groups absent from the
selected file are intentional omissions and are reported when the command
runs. Optional fourth values must use quoted `#RRGGBB`; groups without one keep
white surfaces and PCBs keep light-gray tops.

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

## Known limitations

- **Stray hidden edges through holes.** OpenCascade's hidden-line removal can
  occasionally draw an edge of a part that sits behind a hole in another part
  as if it were visible beyond the hole, across the solid surface. It appears
  to happen when the edge grazes the hole's rim. Workaround: change that
  group's offset in the layout so the part no longer lies behind the hole in
  the drawing.
- **Charger and rear Pi screws are mutually exclusive.** Enabling the charger
  groups requires commenting out `pi_screw_bot_rear`; nothing enforces this.
- **Simplified fasteners.** Threads are not modelled, and the reconstructed
  servo spline has no screw hole, so the wheel horn screw passes through it.
- **Approximated dimensions.** The servo's boss/spline split is scaled from
  its datasheet drawing. The caster sits on 3–5 acrylic spacers depending on
  the robot; the model uses three, which leaves the ball about 6 mm above the
  wheels' ground plane.
