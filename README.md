# NB3 CAD and exploded-view renderer

![NB3 exploded technical illustration](docs/NB3_exploded_animation_4000.gif)

This repository contains the reproducible 3D assembly of NB3 and the tools that
turn it into assembled or exploded CAD models, technical illustrations, and an
optional animation.

The project combines three kinds of input:

- original KiCad boards and DXF drawings under [`nb3/src/`](nb3/src/);
- reusable vendor and third-party STEP models, such as the wheels and the
  Raspberry Pi;
- Python-generated geometry for parts that must be reconstructed, repeated, or
  derived from the source designs.

[`nb3/assembly.toml`](nb3/assembly.toml) says what is physically in the robot
and where it is assembled. [`nb3/exploded.toml`](nb3/exploded.toml)
adds illustration-only offsets. In other words, the assembled model is the
baseline and the exploded view is a presentation of that same model.

Three Python packages do most of the specialist geometry work:

- **CadQuery** constructs and transforms solid CAD geometry, imports STEP files,
  and exports the assembled models.[^cadquery]
- **ezdxf** reads the original DXF drawings that define laser-cut outlines,
  holes, and slots.[^ezdxf]
- **Shapely** clips and combines projected 2D polygons for the custom technical
  illustration renderer; it does not create the 3D model.[^shapely]

Python dependencies and their exact resolved versions are managed by **uv**.[^uv]

## Quick start

Install `uv`, then create the project environment:

```bash
uv sync
```

Validate the assembly and make a quick 1800-pixel render:

```bash
uv run nb3 validate
uv run nb3 build --layout exploded --resolution 1800
```

Build the assembled view or the default 7000-pixel exploded illustration:

```bash
uv run nb3 build --layout assembled --resolution 1800
uv run nb3 build --layout exploded
```

Outputs are written to `nb3/out/`:

- `NB3_<layout>.step` — the 3D CAD assembly;
- `NB3_<layout>.svg` — editable vector linework;
- `NB3_<layout>_<resolution>.png` — the raster illustration.

Rendering can take several minutes. See the complete
[`command reference`](docs/commands.md) for every command, option, default, and
generated filename.

## How it fits together

```mermaid
flowchart LR
    Sources[KiCad, DXF, STEP] --> Assembly[assembly.toml + generated subassemblies]
    Assembly --> Parts[Common Part list]
    Parts --> Assembled[Assembled STEP / SVG / PNG]
    Layout[exploded.toml] --> Exploded[Exploded transforms]
    Parts --> Exploded
    Exploded --> Outputs[Exploded STEP / SVG / PNG / animation]
```

The source files describe geometry. Python and `assembly.toml` normalize that
geometry into one coordinate system and place it in the robot. A selected
layout then controls which groups appear and how far they move for the drawing.

The [architecture guide](docs/architecture.md) contains the complete process
diagrams and explains which script owns each step.

## Adding a standalone STEP part

1. Copy the STEP file into a source-specific folder under `nb3/src/parts/`.
2. Add one `[models.<name>]` entry to `nb3/assembly.toml` to normalize its
   units, axes, and anchor.
3. Add one `[instances.<name>]` entry to place it in the robot.
4. Add its group to `nb3/exploded.toml` if it should appear in the
   exploded output.
5. Run `uv run nb3 validate`, then build an assembled 1800-pixel render.

A STEP file contains CAD geometry in the coordinate frame chosen by its author;
it usually does **not** know where it mounts in NB3. The model and instance
entries supply that missing meaning for a standalone part. PCB-mounted,
modified, and generated parts follow different routes; use the decision table
in the [adding-parts guide](docs/adding-parts.md) before importing a real model.

## Documentation

Start at the [documentation index](docs/README.md). It provides both a newcomer
reading order and direct routes for common tasks.

- [CAD basics and STEP files](docs/cad-basics.md)
- [Command reference](docs/commands.md)
- [Coordinate and transform conventions](docs/coordinate-system.md)
- [Architecture and complete process diagrams](docs/architecture.md)
- [Adding parts](docs/adding-parts.md)
- [Rendering and animation](docs/rendering.md)
- [Development and maintenance](docs/development.md)
- [Source provenance and approximations](nb3/SOURCES.md)

The guides are cross-referenced and can be used individually. If CAD and 3D
coordinate systems are unfamiliar, follow the reading order in the index.

[^cadquery]: [CadQuery documentation](https://cadquery.readthedocs.io/en/latest/)
[^ezdxf]: [ezdxf documentation](https://ezdxf.readthedocs.io/en/stable/)
[^shapely]: [Shapely documentation](https://shapely.readthedocs.io/en/stable/)
[^uv]: [uv project guide](https://docs.astral.sh/uv/guides/projects/)
