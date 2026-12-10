# CAD basics for this project

This guide introduces the CAD vocabulary used by the project. It assumes no
previous CAD experience.

## Solids, faces, edges, and surfaces

A CAD **solid** represents a closed physical volume. Its boundary is made of
**faces**; faces meet at **edges**; edges meet at vertices. A planar PCB top is
one or more faces. A cylindrical screw has curved faces and planar end faces.

CAD systems normally keep more structure than a rendered image. A cylinder can
remain an exact analytical cylinder rather than being stored merely as many
small triangles. This boundary representation is commonly shortened to
**B-rep**.[^cadquery-brep]

NB3 uses CadQuery on top of the Open CASCADE geometry kernel to create, import,
transform, combine, inspect, and export these solids.

## CAD geometry versus a mesh

A **mesh** approximates a surface with triangles. It is excellent for display,
3D printing, and many numerical tasks, but it has usually lost the exact circle,
plane, cylinder, and topology that a CAD model held.

| Format | Usually stores | Best suited to |
| --- | --- | --- |
| STEP | Exact CAD geometry and topology, with units and sometimes names, colors, or assembly structure | Exchanging editable engineering geometry |
| STL | A triangle surface mesh, with little design meaning | 3D printing and simple display |

NB3 prefers STEP for reusable parts because mounting holes, curved faces, and
dimensions survive the exchange more faithfully.

## What a STEP file is

STEP is a family of neutral product-data exchange standards, formally ISO
10303.[^step-iso] A `.step` or `.stp` file can carry precise geometry in a
coordinate frame, its unit system, topology, and—depending on the exporter and
application protocol—some product, color, or assembly information.

A STEP file does **not** normally answer NB3-specific questions such as:

- Which way is “front” on the robot?
- Which hole, shaft, or mating face should be its anchor?
- Where is it mounted in NB3?
- Which other pieces should move with it in an exploded illustration?
- Why was that placement chosen?

The source model's origin and axes are simply the frame used by its author.
They may be useful, arbitrary, or inconvenient. This repository therefore
normalizes a source model once, then places each physical instance separately.

### Is STEP like NIfTI?

Only loosely. Both are exchange formats with a coordinate interpretation. A
NIfTI header explicitly supports transforms from voxel indices into physical
space.[^nifti] STEP can describe geometry and units in its author's coordinates,
but it generally has no equivalent NB3 mounting transform or semantic “robot
front.” Treat the analogy as intuition, not as a shared data model.

### Can a STEP file be edited?

STEP is text, but hand-editing its geometry is neither practical nor safe. Open
it in a CAD application such as FreeCAD to inspect or modify it, or use
CadQuery to transform and combine it. In this project, do not rewrite a vendor
file just to move it: record normalization and placement in `assembly.toml`.

## Coordinate frames

A coordinate frame consists of an origin and three axes. NB3 has a **world
frame** for the complete robot. Every reusable model also has a **local frame**.

Think of a wheel whose local origin is its axle centre. The wheel's STEP model
is normalized so the axle lies on the intended local axis. An instance then
rotates that local frame and puts its origin at the correct axle position in
the robot.

This separation matters:

```mermaid
flowchart LR
    Source[Source STEP frame]
    Local[Normalized local frame]
    World[Assembled world frame]
    Rendered[Rendered position]

    Source -->|model normalization| Local
    Local -->|instance placement| World
    World -->|optional exploded offset| Rendered
```

- **Normalization** corrects a source file once.
- **Placement** says where a physical copy belongs.
- **Exploded offset** changes presentation, not physical truth.

## Scale and units

NB3 uses millimetres. A normal STEP model should import with the dimensions its
author intended. `scale = 1.0` is therefore the rule. Use another uniform scale
only to correct genuinely missing or incorrect unit metadata, never to make an
inaccurate model appear to fit.

## Generated geometry

Not every part should be a downloaded STEP. Python generation remains useful
when geometry is derived from KiCad or DXF sources, repeated from mounting
holes, modified for this illustration, or simpler to maintain parametrically.
Both configured STEP instances and generated subassemblies become the same
small `Part` record: a name, CadQuery shape, group, and kind. Everything after
assembly can therefore treat them alike.

The owner of a part's placement determines its route. A standalone vendor model
is placed by `assembly.toml`; a PCB-mounted vendor model is placed by its KiCad
footprint; a STEP that must be cut or split is handled by a generated
subassembly; and repeated fasteners remain parametric. A complete board STEP
exported by this project is a useful exchange file, but it is generated output,
not a replacement for the KiCad and Python sources that created it. The
[adding-parts decision table](adding-parts.md#choose-an-integration-route)
summarizes these routes.

[^cadquery-brep]: [CadQuery: 3D B-rep topology concepts](https://cadquery.readthedocs.io/en/latest/primer.html)
[^step-iso]: [ISO 10303 catalogue](https://www.iso.org/committee/54158/x/catalogue/p/1/u/0/w/0/d/0)
[^nifti]: [NIfTI-1 data format](https://nifti.nimh.nih.gov/nifti-1/index.html)

---

[Documentation index](README.md) · [Next: Coordinate system →](coordinate-system.md)
