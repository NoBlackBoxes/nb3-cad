# Adding parts

This guide describes the supported ways to add a model and how to choose among
them. It assumes familiarity with the NB3
[coordinate contract](coordinate-system.md) and [architecture](architecture.md).

## Choose an integration route

Having a STEP file does not automatically mean the part belongs in
`assembly.toml`. Use the system that already owns its physical placement:

| Part situation | Route | Why |
| --- | --- | --- |
| Standalone, unchanged commercial STEP model | Add a model and instances to `assembly.toml` | Its mounting position belongs to the robot assembly; wheels follow this route. |
| Commercial component mounted by a PCB footprint | Select its STEP through `parts.py`; let the KiCad footprint supply position and rotation | Copying footprint coordinates into TOML would duplicate the board design and allow it to drift. |
| PCB outline, holes, and footprint population | Generate the board subassembly from its KiCad source | KiCad remains authoritative for the board. |
| Fixed project-maintained STEP model | Define it under `[models]` and `[instances]` in `assembly.toml` | The half-size and mini breadboards and the Raspberry Pi follow this route. |
| STEP model that must be cut, modified, or split into separately moving pieces | Import and transform it inside the relevant subassembly builder | The caster follows this route. |
| Repeated screws, nuts, standoffs, or spacers derived from mounting holes | Use the parametric helpers in `parts.py` from the owning subassembly | This is smaller and more maintainable than importing or listing every fastener. |
| Complete board or subassembly STEP produced by this project | Treat it as an output for exchange, not as an input source | Reimporting it would replace live KiCad/Python derivation with a frozen generated snapshot. |

A simple missing shape can also be generated directly when maintaining a
parametric model is clearer than sourcing an external file.

The rest of this guide covers the first route: a standalone STEP model whose
position is not already defined by KiCad or another source design.

### PCB-mounted commercial models

Commercial STEP models used by KiCad footprints live under their source folder
in `nb3/src/parts/`. `COMP_RULES` and `footprint_model()` in `parts.py` select
the appropriate model, while the KiCad footprint supplies its board-relative
position and rotation. Add a new rule there rather than creating a manual
`[instances.*]` entry for every fitted component.

## 1. Store and document the source

Put the unmodified source under a supplier or project folder:

```text
nb3/src/parts/<source>/<part-name>.step
```

Keep relevant datasheets beside it. Record its origin, URL, license when known,
what the model is used for, and any approximation in `nb3/SOURCES.md`.

Do not put source models in `nb3/out/`; that directory is reproducible output.

## 2. Inspect the STEP model

Open it in FreeCAD or another CAD viewer and establish:

- its overall dimensions and unit interpretation;
- the direction of its local X, Y, and Z axes;
- the location of the source origin;
- the physical feature that should become the NB3 anchor;
- the orientation required when its instance rotation is zero.

Good anchors are shaft centres, mounting-hole centres, mating-face centres, and
PCB datums. An arbitrary corner makes later placement harder to understand.

The source file need not already match NB3. The model entry performs that
normalization once.

## 3. Define the normalized model

Add a model to `nb3/assembly.toml`:

```toml
[models.example]
source = "src/parts/vendor/example.step"
scale = 1.0
rotation = [0, 0, 0]
translation = [0, 0, 0]
```

- `source` is relative to `nb3/`.
- `scale` should normally remain `1.0`.
- `rotation` turns the source axes into the canonical local axes.
- `translation` moves the selected anchor to local `(0, 0, 0)` after the
  normalization rotation.

This transform belongs to the model, not to any one physical copy. Never use
scale to make inaccurate geometry fit.

## 4. Place a physical instance

Add an instance:

```toml
[instances.example_front]
model = "example"
group = "example"
kind = "comp"
position = [0, 0, 0]
rotation = [0, 0, 0]
```

- `model` selects the normalized model.
- `group` is the unit moved and colored by a layout.
- `kind` describes the renderer role. Use `board` for a PCB and `comp` for a
  normal component. A group color on a PCB applies only to the `board` part's
  top, so a STEP that holds a populated board is stored as two models, the
  bare PCB and its components, as the Raspberry Pi is.
- `position` and `rotation` place the normalized anchor in the assembly.

To place the instance relative to an existing generated subassembly, add:

```toml
subassembly = "drive"
```

Its instance transform is then interpreted in that subassembly's local frame,
and the parent transform is applied afterward. The two wheels (in `drive`) and
the Raspberry Pi (in `compute_stack`) use this pattern.

Several `[instances.*]` tables can reuse the same model.

### Color

Add a group color under `[colors]` in `assembly.toml`. It is the only place
colors are set, and it applies to both assembled and exploded output:

```toml
[colors]
example = "#2e8b57"
```

For a group containing a `kind = "board"` part, this colors the visible PCB top
only. Other parts in that group retain their material appearance. For groups
without a board, the color applies to the complete visible objects.

## 5. Add the exploded-layout entry

Add the group to `[groups]` in `nb3/exploded.toml`:

```toml
[groups]
example = [0, 0, 40]
```

The three values are `[dx, dy, dz]` millimetres added after physical assembly.
They do not change the assembled model.

Commenting out or omitting a built group removes it from exploded outputs. It
remains in the assembled output because `assembly.toml` is authoritative there.

The assembled layout needs no file: the program includes every built group at
zero exploded offset.

## 6. Validate and inspect

```bash
uv run nb3 validate
uv run nb3 build --layout assembled --resolution 1800
uv run nb3 build --layout exploded --resolution 1800
```

Check more than whether the command succeeds:

- dimensions are correct;
- the anchor reaches the intended mounting point;
- axes and handedness are correct;
- connected holes, faces, and shafts align;
- the group moves coherently in the exploded view;
- board-only coloring behaves as intended.

Then run the unit tests described in [Development](development.md#tests).

## Optional hardware

Generated hardware is enabled by the presence of its
`[subassemblies.<name>]` block. Commenting out a block removes that subassembly
from every output. A block name for which `assemble.py` has no registered
builder is an error.

The charger is shipped commented out. When enabling it, disable
`pi_rear_screws`; the charger rear standoffs replace those screws. This
mutual-exclusion rule is documented but not enforced automatically.

## When configuration is not enough

Add a generated subassembly when a part is usefully defined from project data
or contains many derived pieces. The pattern is:

1. Create or update a module under `nb3/scripts/subassemblies/`.
2. Build all geometry around a meaningful local origin.
3. Return `Part(name, shape, group, kind)` objects.
4. Register the builder in `GENERATED_BUILDERS` in `assemble.py`.
5. Add `[subassemblies.<name>]` to `assembly.toml` to place its local frame.
6. Keep fasteners derived from its holes inside the subassembly rather than
   listing every screw as a manual TOML instance.

Use existing modules as examples:

- `drive.py` for generated hardware plus configured wheel instances;
- `body_io.py` for KiCad-driven boards;
- `cortex_assembly.py` and `speaker.py` for multi-part mounted assemblies;
- `electronics_stack.py` for the power board, the Pi's standoffs and screws
  (with configured Pi instances), and the optional charger;
- `nano.py` for the Arduino Nano, reconstructed from Arduino's board file.

## Common mistakes

- **Moving the source STEP to place one copy:** normalize once; move instances.
- **Using scale as a fitting control:** correct dimensions or placement instead.
- **Confusing assembly and explosion:** physical position belongs in
  `assembly.toml`; visual separation belongs in `exploded.toml`.
- **Choosing a weak anchor:** use a mounting feature that survives model edits.
- **Making hundreds of TOML entries:** generate repeated or derived fasteners in
  their owning subassembly.
- **Editing generated STEP files:** change their source/configuration and rebuild.

---

[← Previous: Architecture](architecture.md) · [Documentation index](README.md) · [Next: Rendering →](rendering.md)
