# Architecture

This guide shows how configuration, source geometry, Python, layouts, and
outputs form one pipeline. It assumes the local and world frames defined in
[Coordinate and transform conventions](coordinate-system.md).

## The short version

```mermaid
flowchart LR
    Sources[KiCad, DXF, STEP] --> Build[Configured instances + generated subassemblies]
    Config[assembly.toml] --> Build
    Build --> Parts[Common Part list]
    Parts --> Static[Static STEP / SVG / PNG]
    Layout[exploded.toml] --> Static
    Parts --> Animation[FreeCAD frames]
    Layout --> Animation
    Animation --> Media[FFmpeg MP4 / GIF]
```

There is one assembled model and two output paths:

1. The custom static renderer creates technical line art and exports STEP, SVG,
   and PNG.
2. FreeCAD renders shaded animation frames, which FFmpeg encodes as MP4 or GIF.

Both receive the same assembled `Part` list and exploded group offsets.

## Source of truth by concern

| Concern | Owner |
| --- | --- |
| Original board and plate designs | `nb3/src/` |
| Vendor models and datasheets | `nb3/src/parts/` |
| Imported model normalization | `[models.*]` in `nb3/assembly.toml` |
| Physical STEP instances | `[instances.*]` in `nb3/assembly.toml` |
| Generated subassembly placement | `[subassemblies.*]` in `nb3/assembly.toml` |
| Generated local geometry | `nb3/scripts/subassemblies/` |
| Colors | `[colors]` in `nb3/assembly.toml` |
| Exploded offsets and omissions | `nb3/exploded.toml` |
| Static drawing appearance | `nb3/scripts/render.py` |
| Animation camera and appearance | `nb3/scripts/animate_freecad.py` |
| Generated deliverables | `nb3/out/` |

## The common `Part` list

`assemble.py` deliberately joins two construction methods:

```text
configured STEP instances ─┐
                           ├─> Part(name, shape, group, kind)
generated subassemblies ───┘
```

Configured STEP instances can reuse one normalized model. Generated
subassemblies handle geometry derived from KiCad/DXF, repeated from mounting
holes, or tailored to NB3. Once constructed, renderers do not need to know
which path produced a part.

`group` controls layout offsets and color. `kind` describes the rendering role,
such as `board`, so a configured group color can affect only a PCB's visible
top rather than its pins and components.

## Static build, in detail

The `nb3` executable is registered in `pyproject.toml` and enters
`nb3_cli.py`.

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

    uv->>CLI: uv run nb3 build --layout NAME --resolution N
    Note over uv,CLI: Project command registered in pyproject.toml
    CLI->>Render: Run with selected layout and resolution
    Render->>Assembly: load_assembly(layout)
    Assembly->>Config: Load models, placements, and colors

    loop Each configured [subassemblies.*] block
        Assembly->>Subassembly: Build around its local origin
        Subassembly->>Geometry: Create boards, fasteners, and components
        Geometry->>Sources: Read KiCad, DXF, or STEP source
        Sources-->>Geometry: Source geometry
        Geometry-->>Subassembly: CadQuery solids
        Subassembly-->>Assembly: Local Part objects
        Assembly->>Loader: Apply subassembly transform
        Loader-->>Assembly: World Part objects
    end

    loop Each configured [instances.*] block
        Assembly->>Loader: Normalize model and place instance
        Loader->>Sources: Read STEP source
        Sources-->>Loader: Source geometry
        Loader-->>Assembly: World Part object
    end

    Assembly->>Layout: Load offsets and omissions
    Layout-->>Assembly: Validated group configuration
    Assembly-->>Render: Common Part list and layout
    Note over Assembly,Render: Part = name, shape, group, kind
    Render->>Render: Select groups and apply offsets
    Render->>Output: NB3_layout.step
    Render->>Render: Hidden-line removal and tessellation
    Render->>Render: PCB fills, colors, outlines, and alignment lines
    Render->>Output: NB3_layout.svg
    Render->>Output: NB3_layout_N.png
    Render-->>CLI: Complete
```

The assembled layout is synthesized as every built group with offset
`[0, 0, 0]`; there is no second assembled-layout file to maintain.

## Validation, part export, and cleanup

```mermaid
sequenceDiagram
    participant uv
    participant CLI as nb3_cli.py
    participant Validate as validate.py
    participant Export as export_parts.py
    participant Assembly as assemble.py
    participant Config as assembly.toml
    participant Layout as exploded.toml
    participant Output as nb3/out/

    uv->>CLI: uv run nb3 validate / parts / clean

    alt validate
        CLI->>Validate: Run validation
        Validate->>Assembly: load_assembly()
        Assembly->>Config: Load and validate schema
        Assembly->>Layout: Load and validate offsets and omissions
        Assembly-->>Validate: All Part objects and layout
        Validate->>Validate: Check every solid
        Validate-->>CLI: Part, kind, and group report
    else parts
        CLI->>Export: Run part export
        Export->>Assembly: load_assembly()
        Assembly->>Config: Load and validate schema
        Assembly->>Layout: Load and validate offsets and omissions
        Assembly-->>Export: All Part objects and layout
        Export->>Output: Remove earlier part STEP files
        Export->>Output: Part STEP files and manifest.csv
    else clean
        CLI->>Output: Remove reproducible generated files
        Output-->>CLI: Cleanup complete
    end
```

## Animation

Animation deliberately reuses exported part STEP files and a manifest rather
than importing the NB3 Python package into FreeCAD's bundled Python.

```mermaid
sequenceDiagram
    participant CLI as nb3_cli.py
    participant Export as export_parts.py
    participant Assembly as assemble.py
    participant Layout as exploded.toml
    participant Parts as out/parts/
    participant FreeCAD
    participant Frames as temporary PNG frames
    participant FFmpeg
    participant Output as nb3/out/

    CLI->>Export: Run the same export as nb3 parts
    Export->>Assembly: load_assembly()
    Assembly->>Layout: Load offsets and omissions
    Assembly-->>Export: Common Part list and layout
    Export->>Parts: STEP per part + manifest.csv
    CLI->>FreeCAD: Run temporary macro with manifest and frame settings
    loop Animation frames
        FreeCAD->>FreeCAD: Interpolate assembled -> exploded offset
        FreeCAD->>Frames: Save shaded PNG
    end
    CLI->>FFmpeg: Encode image sequence
    FFmpeg->>Output: MP4 or GIF
    CLI->>Frames: Temporary directory is removed
```

See [Rendering](rendering.md) for why static output and animation use different
renderers.

## Directory map

```text
.
├── README.md
├── docs/                       # explanations and maintenance guides
├── pyproject.toml              # package metadata, dependencies, nb3 entry point
├── uv.lock                     # exact resolved Python dependencies
├── nb3_cli.py                  # command dispatcher and animation orchestration
├── tests/                      # unit tests and assembly parity baseline
└── nb3/
    ├── assembly.toml           # normalization, physical placement, colors
    ├── exploded.toml           # exploded offsets and omissions
    ├── SOURCES.md              # source provenance and approximations
    ├── src/                    # authoritative KiCad/DXF and part sources
    ├── out/                    # reproducible generated output
    └── scripts/
        ├── assemble.py         # builds all parts and loads the layout
        ├── assembly_config.py  # strict assembly TOML schema
        ├── assembly_loader.py  # STEP normalization and transforms
        ├── layout.py           # strict layout loader
        ├── parts.py            # shared CAD primitives and source helpers
        ├── geom2d.py           # 2D source geometry
        ├── kicad_io.py         # KiCad parsing
        ├── render.py           # static STEP/SVG/PNG renderer
        ├── export_parts.py     # per-part STEP and animation manifest
        ├── animate_freecad.py  # FreeCAD frame renderer
        └── subassemblies/      # generated geometry in local frames
```

---

[← Previous: Coordinate system](coordinate-system.md) · [Documentation index](README.md) · [Next: Adding parts →](adding-parts.md)
