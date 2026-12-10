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


Source design files, part models and datasheets live under [`nb3/src/`](nb3/src/),
separate from scripts and generated outputs. Python dependencies and their exact resolved versions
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

### Adding a standalone STEP part

Put the source STEP under `nb3/src/parts/`, then add one normalized model and
one or more physical instances to `nb3/assembly.toml`. Model transforms correct
the source frame once; instance transforms place reusable copies in the robot:

```toml
[models.example]
source = "src/parts/vendor/example.step"
scale = 1.0
rotation = [0, 0, 0]
translation = [0, 0, 0]

[instances.example]
model = "example"
group = "example"
kind = "comp"
position = [0, 0, 0]
rotation = [0, 0, 0]
```

Add the instance group to `nb3/layouts/exploded.toml` with its desired exploded
offset. The assembled output needs no layout entry because it comes directly
from `assembly.toml`. Then run `uv run nb3 validate`. The coordinate and transform contract is documented in
[`docs/coordinate-system.md`](docs/coordinate-system.md).

`assembly.toml` defines physical placements and shared group colors for both
configured STEP instances and generated subassemblies. PCB components remain
driven by their KiCad footprints. The half-size breadboard and ball caster
remain procedural because their source STEPs are respectively cut with socket
pockets and split into independently exploded solids.

**Optional parts.** Every `[subassemblies.*]` block in `assembly.toml` is
built only while it is present, so commenting a block out removes that
hardware from every output. The charger is shipped commented out;
to fit it, uncomment `[subassemblies.charger]` and comment out
`[subassemblies.pi_rear_screws]`, whose two screws its rear standoffs replace.
A block that matches no builder (a typo) is an error.

### Animation

Animation is optional and requires `FreeCAD` and `ffmpeg` on `PATH`. It uses
the enabled groups, colors, and offsets in `nb3/layouts/exploded.toml`:

```bash
uv run nb3 animate
uv run nb3 animate --format gif --duration 5 --resolution 1600
```

The command exports the individual parts, briefly opens FreeCAD to render a
fixed orthographic view as temporary PNG frames, then uses FFmpeg to encode
`NB3_exploded_animation_<resolution>.mp4` or `.gif` under `nb3/out/`. The
temporary frames are removed automatically. Animation resolutions must be even.

## Project layout

```text
.
├── docs/
│   ├── coordinate-system.md # world frame and transform conventions
│   ├── NB3_exploded_animation_4000.gif # README animation
│   └── NB3_assembled_1800.png           # static illustration
├── pyproject.toml         # project metadata and direct dependencies
├── uv.lock                # exact resolved dependency versions
├── nb3_cli.py             # maintenance command used by `uv run nb3`
├── tests/                 # unit tests; data/ holds the assembly parity baseline
└── nb3/
    ├── assembly.toml      # models, physical placements, and shared colors
    ├── scripts/
    │   ├── assembly_config.py # strict assembly TOML loader and validator
    │   ├── assembly_loader.py # STEP normalization and instance placement
    │   ├── subassemblies/     # generated geometry in local frames
    │   │   ├── body_io.py     # body PCB, mouth and ears from the body datum
    │   │   ├── breadboards.py # breadboards and Nano from the body-top datum
    │   │   ├── camera.py      # cortex plate, camera and Coral
    │   │   ├── caster.py      # caster, spacers and mounting hardware
    │   │   ├── compute_stack.py # Pi and power stack; optional charger and rear Pi screws
    │   │   ├── drive.py       # servos and mounting hardware around the axle
    │   │   └── speaker.py     # speaker and acrylic mounting assembly
    │   ├── assemble.py    # combines configured and generated subassemblies
    │   ├── parts.py       # CAD primitives and component geometry
    │   ├── layout.py      # strict TOML layout loader and validator
    │   ├── render.py      # HLR renderer and final exports
    │   ├── validate.py
    │   ├── export_parts.py
    │   ├── animate_freecad.py # FreeCAD viewport animation frames
    │   ├── geom2d.py
    │   └── kicad_io.py
    ├── layouts/
    │   └── exploded.toml  # exploded offsets, omissions, and color overrides
    ├── src/               # authoritative KiCad boards, DXF plates, KiCad STEP exports
    │   └── parts/         # part models and datasheets: lastblackbox/, pololu/, adafruit/
    ├── out/               # generated deliverables
    └── SOURCES.md         # provenance and documented approximations
```

The project-wide units, axes, anchors, transform order, and STEP normalization
rules are defined in [`docs/coordinate-system.md`](docs/coordinate-system.md).
`nb3/assembly.toml` places both configured STEP instances and generated
subassemblies. The drive entry positions locally generated servos and hardware
alongside two wheel instances from one normalized Pololu STEP model.

## How the commands run

The main rendering path starts at the `nb3` project command registered in
`pyproject.toml`:

```mermaid
sequenceDiagram
    participant uv
    participant CLI as nb3_cli.py
    participant Render as render.py
    participant Assembly as assemble.py
    participant Subassembly as scripts/subassemblies/
    participant Loader as assembly_loader.py
    participant Config as assembly.toml
    participant Geometry as parts.py / geom2d.py / kicad_io.py
    participant Sources as src/ and src/parts/
    participant Layout as exploded.toml / assembled layout
    participant Output as nb3/out/

    uv->>CLI: uv run nb3 build [--resolution N]
    Note over uv,CLI: Registered in pyproject.toml

    CLI->>Render: Run with selected resolution and layout
    Render->>Config: Load models, placements, and physical colors
    Render->>Assembly: build_all(config)

    loop Each [subassemblies.*] block present in assembly.toml
        Assembly->>Subassembly: Build in its local frame
        Subassembly->>Geometry: Create boards, fasteners and components
        Geometry->>Sources: Read KiCad, DXF or STEP source
        Sources-->>Geometry: Source geometry
        Geometry-->>Subassembly: CadQuery solid
        Subassembly-->>Assembly: Local Part objects
        Assembly->>Loader: Place at the block's position and rotation
        Loader-->>Assembly: World Part objects
    end

    Assembly->>Loader: Build each [instances.*] STEP model
    Loader->>Sources: Read STEP source
    Sources-->>Loader: Source geometry
    Loader-->>Assembly: Normalized and placed Part objects

    Assembly-->>Render: Part objects
    Note over Assembly,Render: name, shape, group and kind

    Render->>Layout: Load offsets, omissions and colors
    Layout-->>Render: Validated group configuration
    Render->>Render: Select groups and apply offsets
    Render->>Output: NB3_layout.step
    Render->>Render: Hidden-line removal and tessellation
    Render->>Render: PCB fills, colors, object outlines and dashed alignment lines
    Render->>Output: NB3_layout.svg

    Render->>Output: NB3_layout_N.png at requested resolution

    Render-->>CLI: Complete
```

The maintenance commands reuse the same assembly and layout code:

```mermaid
sequenceDiagram
    participant uv
    participant CLI as nb3_cli.py
    participant Validate as validate.py
    participant Export as export_parts.py
    participant Assembly as assemble.py
    participant Config as assembly.toml
    participant Layout as exploded.toml / assembled layout
    participant Output as nb3/out/

    uv->>CLI: uv run nb3 validate/parts/clean

    alt validate
        CLI->>Validate: Run validation
        Validate->>Config: Load and validate assembly schema
        Validate->>Assembly: build_all(config)
        Assembly-->>Validate: All Part objects
        Validate->>Validate: Check every solid is valid
        Validate->>Layout: Load and validate layout
        Validate-->>CLI: Part, kind and group report
    else parts
        CLI->>Export: Run part export
        Export->>Config: Load assembly schema
        Export->>Assembly: build_all(config)
        Assembly-->>Export: All Part objects
        Export->>Layout: Load offsets, enabled groups and colors
        Export->>Output: Part STEP files and manifest.csv
    else clean
        CLI->>Output: Remove reproducible generated files
        Output-->>CLI: Cleanup complete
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
- Change generated component geometry and mounting relationships in the
  relevant module under `nb3/scripts/subassemblies/`.
- Change physical placements, normalized STEP instances, or shared physical
  group colors in `nb3/assembly.toml`.
- Change exploded spacing, omit groups, or assign illustration-only color
  overrides in `nb3/layouts/exploded.toml`.
- Change projection, default PCB surface color, line weights, alignment lines,
  or SVG composition in `nb3/scripts/render.py`.
- Change the animation camera, framing, or FreeCAD appearance in
  `nb3/scripts/animate_freecad.py`.
- Keep the authoritative KiCad and DXF design files in `nb3/src/`, unchanged
  from LastBlackBox.
- Keep part models and datasheets in `nb3/src/parts/`, one folder per source:
  `lastblackbox/` (from the boards' KiCad part libraries), `pololu/` and
  `adafruit/`. See `nb3/SOURCES.md` for what each file is used for.
- Treat files under `nb3/out/` as reproducible generated output, not source
  files. `nb3/scripts/export_parts.py` generates the individual part STEP files
  and `manifest.csv`.

Run `uv run nb3 validate` after geometry changes and
`uv run nb3 build --resolution 1800` before committing a full-resolution render.
`uv run python -m unittest discover -s tests` runs the unit tests. The
assembly parity test, which rebuilds the whole robot (about 2 minutes) and
compares every part with `tests/data/assembly_baseline.csv`, runs only on
request:

```bash
NB3_RUN_ASSEMBLY_BASELINE=1 uv run python -m unittest tests.test_assembly_baseline
```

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

Commented groups are omitted from exploded STEP, SVG, and PNG outputs. Colors
come from `assembly.toml` unless an enabled group supplies a fourth value here.

Commands use `nb3/layouts/exploded.toml` by default. Pass `--layout assembled`
to `build`, `validate`, or `parts` to use every built assembly group with no
exploded transform. Layout validation rejects missing files, invalid TOML,
offsets other than three finite numbers, and unknown settings. Assembly groups
absent from `exploded.toml` are intentional omissions and are reported when the
command runs. Entries for groups the assembly does not build, such as the
charger while it is commented out of `assembly.toml`, are ignored and listed as
"Not built"; check that list for typos. Colors must use quoted
`#RRGGBB`; groups without one inherit their assembly color, or keep white
surfaces and light-gray PCB tops when no assembly color is configured.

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
- **Charger and rear Pi screws are mutually exclusive.** Their blocks in
  `assembly.toml` say so, but nothing enforces it; enabling both puts the
  charger's rear standoffs and the two screws in the same place.
- **Simplified fasteners.** Threads are not modelled, and the reconstructed
  servo spline has no screw hole, so the wheel horn screw passes through it.
- **Approximated dimensions.** The servo's boss/spline split is scaled from
  its datasheet drawing. The caster sits on 3–5 acrylic spacers depending on
  the robot; the model uses three, which leaves the ball about 6 mm above the
  wheels' ground plane.
