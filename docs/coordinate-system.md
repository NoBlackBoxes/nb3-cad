# Coordinate and transform conventions

> **Purpose:** Define the exact coordinate contract used throughout NB3.
>
> **Assumes:** Origins, axes, and local frames from [CAD basics](cad-basics.md).
>
> **Read first:** [CAD basics](cad-basics.md).
>
> **Next:** [Architecture](architecture.md) or the practical [adding-parts guide](adding-parts.md).

This contract applies equally to imported STEP instances and Python-generated
subassemblies.

## Units and world frame

All geometry and translations use millimetres. The world frame is right-handed:

- `+X` points towards the robot's right.
- `+Y` points towards the front of the robot.
- `+Z` points upwards.

The world origin is on the lower face of the body PCB at the body-board KiCad
reference point `(124.5, 123.25)`. The body PCB therefore occupies
`z = 0.0 .. 1.6` mm. The KiCad-to-world mapping is:

```text
x = kicad_x - 124.5
y = 123.25 - kicad_y
z = height above the lower face of the body PCB
```

KiCad Y is reversed intentionally: KiCad Y increases towards this board's rear,
while NB3 world `+Y` points forward.

## Part frames and normalization

Every reusable model has a local part frame. A source STEP may use any origin
or orientation, but it is normalized once before assembly placement:

1. Read the source in its declared units and work in millimetres.
2. Apply any exceptional uniform scale correction about the source origin.
3. Apply the model normalization rotation about the source origin.
4. Apply the model normalization translation so the chosen anchor is at local
   origin `(0, 0, 0)`.

At zero instance rotation, normalized local axes point in the same directions
as world axes. Choose a stable physical anchor—a hole centre, shaft centre,
mating face, or PCB datum—not a visually convenient bounding-box corner.

Normalization and instance placement are separate. Multiple instances can
reuse one normalized model with different placements.

## Assembly placement

Placement is applied to normalized geometry in this order:

1. Rotate around the instance's local origin.
2. Translate the local origin to its configured position.

The instance `position` is therefore the world coordinate of its chosen anchor,
or its coordinate in the parent subassembly when `subassembly` is set.

## Rotation convention

Rotations are degrees in `[rx, ry, rz]`. Positive angles follow the right-hand
rule. Rotations are sequential around the fixed X, Y, and Z axes, in that
order, before translation.

For column-vector notation:

```text
world_point = translation + Rz(rz) * Ry(ry) * Rx(rx) * local_point
```

`nb3/scripts/assembly_loader.py` implements this order once.

```toml
[models.example]
source = "src/parts/vendor/example.step"
scale = 1.0
rotation = [0, 0, 0]       # source normalization
translation = [0, 0, 0]    # source anchor -> local origin

[instances.example]
model = "example"
subassembly = "example_parent" # optional parent frame
group = "example"
kind = "comp"
position = [0, 0, 0]       # local origin -> parent/world position
rotation = [0, 0, 0]       # local axes -> parent/world axes
```

## Subassembly frames

A generated builder returns `Part` objects around its local origin. A
`[subassemblies.<name>]` table places that entire list in the world:

```toml
[subassemblies.example_parent]
position = [0, 0, 0]
rotation = [0, 0, 0]
```

Configured STEP instances can name the same subassembly as a parent. Transform
order is then:

```text
model-local -> instance-local -> subassembly-local -> world
```

Generated parts begin directly in the subassembly-local frame.

## Scale

Canonical scale is `1.0`. A correction is allowed only when source unit metadata
is missing or wrong; it must be uniform, positive, and documented beside the
model. Scale must not compensate for inaccurate geometry or placement.

## Exploded layouts

Assembly placement is physical truth. An exploded layout adds a translation
after assembly:

```text
rendered_point = assembled_point + exploded_group_offset
```

It does not change normalization or assembled coordinates. The assembled output
uses no exploded transform.

## Import checklist

Before accepting a STEP model:

1. Confirm its units and dimensions.
2. Identify a stable mounting anchor.
3. Normalize its axes and anchor into the local part frame.
4. Define assembled placement independently.
5. Check mounting faces, holes, or shafts against connected parts.
6. Run `uv run nb3 validate` and inspect assembled and exploded renders.
