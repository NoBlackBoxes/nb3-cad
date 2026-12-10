# Rendering 101: the NB3 outputs

> **Purpose:** Explain how the 3D assembly becomes static illustrations and an
> animation, including the controls and trade-offs of each renderer.
>
> **Assumes:** The pipeline overview in [Architecture](architecture.md).
>
> **Read first:** [Architecture](architecture.md).
>
> **Next:** [Development](development.md) for commands, tests, and maintenance.

NB3 currently has two rendering paths because they serve different purposes:

- `render.py` creates repeatable technical line art with explicit hidden-line
  removal, silhouettes, object outlines, PCB-top fills, and alignment lines. It
  writes STEP, SVG, and PNG.
- FreeCAD renders shaded viewport frames for motion. FFmpeg joins those PNG
  frames into MP4 or GIF.

They share the same parts, groups, colors, and exploded offsets, but they are
not expected to look identical.

## 1. Projection: how 3D becomes 2D

| Projection | What happens | Typical use |
| --- | --- | --- |
| **Perspective** | Lines of sight meet at the eye. Distant objects appear smaller and parallel edges may converge. | Photo-like depth |
| **Orthographic** | Lines of sight are parallel. Size does not change with distance from the camera. | Technical comparison and diagrams |

Orthographic projection removes perspective scaling; it does not remove
foreshortening caused by rotating a face away from the viewer.

## 2. View angle

View angle is independent of projection:

- **Front, top, or side:** look straight along one axis. Two dimensions are
  shown directly and the third collapses into depth.
- **Axonometric:** tilt the object so all three axes are visible.
  - **Isometric:** all three axes are equally inclined and equally shortened.
  - **Dimetric/trimetric:** two/no axes have equal shortening.

NB3 uses an orthographic isometric view. In `render.py`, the vector
`(1, 1, 1) / sqrt(3)` points from the model towards the viewer. FreeCAD uses an
equivalent stored camera quaternion; its API expresses the convention
differently.

## 3. Static technical illustration

`render.py` does more than take a screenshot:

1. Build the assembled `Part` list.
2. Select a layout and translate enabled groups.
3. Export the selected 3D assembly as STEP.
4. Use Open CASCADE hidden-line removal for visible model edges.
5. Tessellate surfaces for projected visibility and color calculations.
6. Use Shapely to combine and clip 2D surfaces.
7. Draw PCB-top fills, visible object boundaries, fine internal lines, and
   dashed alignment lines into SVG.
8. Convert the SVG to PNG with CairoSVG.[^cairosvg]

This bespoke path exists because the desired drawing has exact line hierarchy
and illustration-only alignment lines. A normal shaded viewport does not
provide the same result automatically. It is complex, so replacing it with a
well-tested FreeCAD/TechDraw pipeline remains a reasonable future option; for
now it is retained because it is deterministic and already matches the target.

### Edges, object boundaries, and silhouettes

| Term | Meaning | Example |
| --- | --- | --- |
| **Model edge** | A topological boundary where CAD faces meet | Box corner, hole rim |
| **Object boundary** | The visible projected boundary of one part | PCB perimeter over another part |
| **Silhouette** | A view-dependent outline on a smooth face | Side of a sphere or cylinder |

The static renderer computes view-dependent visible boundaries. FreeCAD's
`Flat Lines` viewport mode shows shaded faces and model edges, but it does not
run NB3's custom hidden-line/silhouette-stroke pipeline; curved outlines
therefore depend much more on shading and contrast.

### Static appearance controls

The main constants are near the top of `nb3/scripts/render.py`:

| Setting | Role |
| --- | --- |
| `PCB_TOP_FILL` | Default visible PCB-top color |
| `PCB_PLANE_EPS` | Ignores blockers essentially coplanar with a PCB |
| `PCB_SURFACE_HEAL` | Closes hairline tessellation gaps |
| `OBJECT_OUTLINE_WIDTH` | Medium stroke for visible object boundaries |
| `OBJECT_OUTLINE_TOLERANCE` | Matches hidden-line edges to projected boundaries |
| `LINE_TOLERANCE` | Decides when fasteners share an alignment axis |

Projection vectors, the fine/heavy line widths, dash style, and SVG composition
also live in `render.py`.

## 4. FreeCAD animation

`uv run nb3 animate` first exports one STEP per enabled part plus
`manifest.csv`. A temporary FreeCAD macro then:

1. imports each part;
2. applies its configured color;
3. interpolates every group from zero to its exploded offset;
4. saves one PNG per frame.

FFmpeg encodes the image sequence and the temporary frames are removed.[^ffmpeg]
The animation is a separate optional dependency path; normal static builds do
not require FreeCAD or FFmpeg.

## 5. How FreeCAD colors a surface

A simple material combines several channels:

| Channel | Depends on light? | Role here |
| --- | --- | --- |
| **Emissive** | No | Self-lit contribution used to keep flat faces near their configured color |
| **Diffuse** | Yes, on face/light angle | Matte shading that reveals curved form |
| **Ambient** | Uniform scene contribution | Disabled by the macro |
| **Specular** | Yes, on light and view | Shiny highlight; disabled by the macro |

For ideal diffuse shading, brightness follows the cosine between the surface
normal and light direction. FreeCAD's headlight is aligned with the camera. In
an exact isometric view, world-axis-aligned top/front/side faces have the same
absolute cosine, `1 / sqrt(3)` (about 0.577). Arbitrarily angled and curved
faces do not.

The macro uses an emissive top-up plus diffuse shading. In simplified form for
the reference flat faces:

```text
displayed = (1 - SHADE * reference_light) * color
          + SHADE * color * actual_light
```

This keeps reference flat faces near their configured color while letting
curved faces darken towards their rim. RGB channels clip at their maximum, so
excessive combined light can wash pale colors towards white.

## 6. Animation controls

The appearance controls are near the top of
`nb3/scripts/animate_freecad.py`:

| Setting | Effect |
| --- | --- |
| `CAMERA` | `"Orthographic"` to match the drawing or `"Perspective"` for photographic depth |
| `VIEW` | Camera orientation quaternion |
| `MARGIN` | Empty border around the full assembled-to-exploded motion |
| `SHADE` | Curved-surface contrast; `0` is flat and `1` is strongest |
| `LineColor`, `LineWidth` | FreeCAD model-edge appearance |

The macro reads FreeCAD's headlight color/intensity preference to calculate the
reference light. Current project defaults are part of the code, while frame
width, duration, and file format are command options.

## 7. Colors and layouts

- Physical colors shared by assembled and exploded outputs belong in
  `[colors]` in `assembly.toml`.
- A fourth value in an `exploded.toml` group entry is an illustration-only
  override: `[dx, dy, dz, "#RRGGBB"]`.
- When a colored group contains a `kind = "board"` part, only visible PCB top
  surfaces receive that group color. This avoids coloring pins and connectors.
- A board with no configured color uses the static renderer's light-gray PCB
  fill; the animation uses the matching `#e6e6e6` default.

Opacity is intentionally unsupported to keep group compositing and STEP export
simple.

## 8. Troubleshooting

| Symptom | Likely cause | Adjustment |
| --- | --- | --- |
| Curved white parts lose their outline in animation | Too little shading/contrast | Raise `SHADE` carefully |
| Animation colors look too dark | Too much diffuse contrast or low headlight preference | Lower `SHADE` or inspect FreeCAD headlight settings |
| Pale animation colors wash out | Emissive and diffuse contributions clip | Lower `SHADE` or light strength |
| Static internal details look too heavy | Fine/object line hierarchy is unbalanced | Adjust widths in `render.py`, not group geometry |
| A static edge shows through a hole | Open CASCADE HLR grazing the rim | Slightly change the relevant exploded offset |
| Animation framing cuts a moving part | Margin/bounds no longer cover motion | Check `MARGIN` and full-motion framing code |
| Static and animation views disagree | Their camera conventions were changed separately | Update `D`/projection in `render.py` and `VIEW` together |

[^cairosvg]: [CairoSVG documentation](https://cairosvg.org/documentation/)
[^ffmpeg]: [FFmpeg documentation](https://ffmpeg.org/documentation.html)
