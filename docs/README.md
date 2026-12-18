# NB3 CAD documentation

This index describes how the guides relate and where to find specific topics.
Start with the project [README](../README.md) if you have not yet installed or
run the project.

The guides are useful independently, but they also form a deliberate learning
path. Cross-references are enough when you already know the subject; newcomers
should read them in this order:

1. [CAD basics](cad-basics.md) — what solids, STEP files, origins, and local
   coordinate frames are.
2. [Coordinate system](coordinate-system.md) — the exact NB3 units, axes,
   anchors, rotations, and transform order.
3. [Architecture](architecture.md) — how sources, configuration, Python, layouts,
   renderers, and outputs fit together.
4. [Adding parts](adding-parts.md) — the workflow for a new STEP model
   or generated subassembly.
5. [Rendering](rendering.md) — projection, hidden lines, surfaces, FreeCAD
   shading, animation, and why the project has two rendering paths.
6. [Development](development.md) — testing expectations, dependencies,
   generated-file policy, maintenance, and known limitations.

The [command reference](commands.md) is a standalone lookup page rather than a
step in that reading order.

## Find a task

| I want to… | Read |
| --- | --- |
| Run the project for the first time | [README: Quick start](../README.md#quick-start) |
| See every command and option | [Command reference](commands.md) |
| Understand what a STEP file contains | [CAD basics: STEP](cad-basics.md#what-a-step-file-is) |
| Add or replace a vendor STEP model | [Adding parts](adding-parts.md) |
| Change where a part is physically mounted | [Coordinate system](coordinate-system.md), then [Adding parts](adding-parts.md) |
| Change only the exploded spacing | [Adding parts: exploded layout](adding-parts.md#5-add-the-exploded-layout-entry) |
| Change a part's color | [Adding parts: color](adding-parts.md#color) |
| Understand which script calls which | [Architecture](architecture.md) |
| Change the drawing appearance or animation camera | [Rendering](rendering.md) |
| Run tests or clean generated output | [Command reference](commands.md) |
| Check the origin of a source model | [Source provenance](../nb3/SOURCES.md) |

## What is authoritative?

- `nb3/src/` and `nb3/src/parts/` contain the source design files and imported
  models.
- `nb3/assembly.toml` defines physical model normalization, instances,
  subassembly placement, and colors.
- `nb3/exploded.toml` defines exploded-view omissions and offsets.
- Python under `nb3/scripts/subassemblies/` defines generated geometry in local
  frames.
- `nb3/out/` is reproducible output and is not a source of truth.
