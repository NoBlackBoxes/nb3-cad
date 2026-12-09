# Coordinate and transform conventions

This document defines the coordinate system already used by the NB3 model and
the transform rules that the configuration-driven assembly must preserve.

## Units and world frame

All internal geometry and translations use millimetres. The world frame is
right-handed:

- `+X` points towards the robot's right.
- `+Y` points towards the front of the robot.
- `+Z` points upwards.

The world origin is on the lower face of the body PCB at the body-board KiCad
reference point `(124.5, 123.25)`. The body PCB therefore occupies
`z = 0.0 .. 1.6` mm. The current KiCad-to-world mapping is:

```text
x = kicad_x - 124.5
y = 123.25 - kicad_y
z = height above the lower face of the body PCB
```

The reversed KiCad Y coordinate is intentional: KiCad Y increases towards the
rear of this board, while NB3 world `+Y` points forward.

## Part frames and normalization

Every reusable model has a local part frame. A source STEP file may use any
origin or orientation, but it must be normalized once before it is placed in
the assembly:

1. Convert the source units to millimetres.
2. Apply any exceptional uniform scale correction about the source origin.
3. Apply the normalization rotation about the source origin.
4. Apply the normalization translation so the chosen assembly anchor is at the
   local origin `(0, 0, 0)`.

The normalized local axes must point in the same directions as the world axes
when the part has zero instance rotation. The local origin should be a stable,
physical mounting reference such as a hole centre, shaft centre, mating face,
or PCB datum—not a bounding-box corner chosen only for visual convenience.

Normalizing a model and placing an instance are separate operations. Multiple
instances may reuse one normalized model with different assembly placements.

## Assembly placement

An instance placement is applied to normalized geometry in this order:

1. Rotate around the instance's local origin.
2. Translate the local origin to its world position.

The instance position is therefore the world coordinate of the model's chosen
assembly anchor.

## Rotation convention

Rotations are expressed in degrees as `[rx, ry, rz]`. Positive angles follow
the right-hand rule. Apply rotations sequentially around the fixed X, Y, and Z
axes, in that order, before translation.

For column-vector notation, the resulting transform is:

```text
world_point = translation + Rz(rz) * Ry(ry) * Rx(rx) * local_point
```

This order is implemented once in `nb3/scripts/assembly_loader.py` rather than
repeated as model-specific rotation code.

The declarative representation keeps these two transforms separate:

```toml
[models.example]
source = "src/parts/example.step"
scale = 1.0
rotation = [0, 0, 0]       # source normalization
translation = [0, 0, 0]    # source anchor -> local origin

[instances.example]
model = "example"
subassembly = "example_parent" # optional parent frame
group = "example"
kind = "comp"
position = [0, 0, 0]       # local origin -> assembled world position
rotation = [0, 0, 0]       # local axes -> assembled world axes
```

Procedurally generated parts use the same parent transform. Their builder
returns `Part` objects in a local frame, and a `[subassemblies.<name>]` table
places that complete list in the world:

```toml
[subassemblies.example_parent]
position = [0, 0, 0]
rotation = [0, 0, 0]
```

Transforms therefore run from model-local to instance-local, then from
subassembly-local to world coordinates. Generated parts begin directly in the
subassembly-local frame.

## Scale

The canonical scale is `1.0`. STEP files should declare their source units and
be imported in millimetres. A scale correction is allowed only when a source
file has incorrect or missing unit metadata; it must be uniform, positive, and
documented beside that model. Scale must not be used to make inaccurate geometry
fit photographs or mounting points.

## Exploded layouts

Assembly placement defines physical truth. An exploded layout is a separate
translation applied after assembly placement:

```text
rendered_point = assembled_point + exploded_group_offset
```

Layout offsets do not change a model's normalization or assembled coordinates.
The assembled output uses no exploded-layout transform.

## Import checklist

Before accepting a new STEP model:

1. Confirm its declared units and resulting dimensions.
2. Identify a stable mounting anchor.
3. Normalize its axes and anchor into the local part frame.
4. Define its assembled position and rotation independently.
5. Check its mounting faces, holes, or shaft against the connected parts.
6. Run `uv run nb3 validate` and check the assembled and exploded renders.
