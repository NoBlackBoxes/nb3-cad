"""Render assembled-to-exploded PNG frames inside FreeCAD.

Configuration is passed by ``nb3_cli.py`` through environment variables so this
script can run in FreeCAD's bundled Python without importing the NB3 package.
"""

# The FreeCAD modules exist only in FreeCAD's own Python, not in the project
# environment the editor checks this file against.
# pyright: reportMissingImports=false

from __future__ import annotations

import csv
import os
import traceback
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
import Part

# "Orthographic" matches render.py's parallel projection; "Perspective" adds depth.
CAMERA = "Orthographic"
# render.py's front-right-above view, as a quaternion (x, y, z, w).
VIEW = App.Rotation(0.1759199, 0.4247082, 0.8204732, 0.3398511)
# Empty border around the model (orthographic only), as a fraction of the frame.
MARGIN = 0.04
# Outline strength of curved parts: how much darker a curved surface gets towards
# its edge than a flat face. 0 = none (curved outlines vanish), 1 = strongest.
# Flat faces always keep their exact color.
SHADE = 0.8


def env_path(name: str) -> Path:
    return Path(os.environ[name]).resolve()


def rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def smoothstep(value: float) -> float:
    return value * value * (3.0 - 2.0 * value)


def face_light() -> float:
    """Light a flat face gets from FreeCAD's headlight in this view (0..1).

    The headlight shines along the view, so a face gets the headlight's strength
    (from FreeCAD's preferences) times the cosine of its angle to the view. The
    cosine is averaged over top, front and side faces (all 0.577 when isometric).
    """
    prefs = App.ParamGet("User parameter:BaseApp/Preferences/View")
    packed = prefs.GetUnsigned("HeadlightColor", 0xFFFFFFFF)          # 0xRRGGBBAA
    color = sum((packed >> shift) & 0xFF for shift in (24, 16, 8)) / (3 * 255)
    intensity = prefs.GetInt("HeadlightIntensity", 100) / 100
    view = VIEW.multVec(App.Vector(0, 0, -1))
    cosine = (abs(view.x) + abs(view.y) + abs(view.z)) / 3
    return intensity * color * cosine


def camera(kind: str, extra: str = "") -> str:
    # view.setCamera() takes an Open Inventor camera and applies it immediately
    # (view.setCameraOrientation() would only apply after the framing below).
    axis = VIEW.Axis
    return (f"#Inventor V2.1 ascii\n{kind}Camera {{ "
            f"orientation {axis.x} {axis.y} {axis.z} {VIEW.Angle} {extra} }}")


def main() -> None:
    try:
        render()
    except Exception:
        # On an error FreeCAD would stay open and nb3_cli.py would wait forever.
        # Print it and quit instead; nb3_cli.py then reports the missing frames.
        traceback.print_exc()
    finally:
        for name in list(App.listDocuments()):
            App.closeDocument(name)
        Gui.getMainWindow().close()


def render() -> None:
    manifest = env_path("NB3_ANIMATION_MANIFEST")
    frames_dir = env_path("NB3_ANIMATION_FRAMES")
    width = int(os.environ["NB3_ANIMATION_WIDTH"])
    height = int(os.environ["NB3_ANIMATION_HEIGHT"])
    frame_count = int(os.environ["NB3_ANIMATION_FRAME_COUNT"])

    with manifest.open(newline="", encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream) if row["enabled"] == "True"]

    board_groups = {row["group"] for row in rows if row["kind"] == "board"}
    flat_light = face_light()
    document = App.newDocument("NB3Animation")
    objects = []
    for index, row in enumerate(rows):
        shape = Part.read(str(manifest.parent / row["file"]))
        obj = document.addObject("Part::Feature", f"Part{index:03d}")
        obj.Label = row["name"]
        obj.Shape = shape

        color = row["color"]
        if color and (row["group"] not in board_groups or row["kind"] == "board"):
            obj.ViewObject.ShapeColor = rgb(color)
        elif row["kind"] == "board":
            obj.ViewObject.ShapeColor = rgb("#e6e6e6")
        else:
            obj.ViewObject.ShapeColor = (1.0, 1.0, 1.0)
        # Nearly flat fills like render.py. FreeCAD draws no silhouette lines,
        # so a little lighting (SHADE) darkens curved surfaces towards their
        # outline; otherwise a white sphere vanishes on the white background.
        # The self-lit (emissive) part tops flat faces up to their exact color.
        # ShapeAppearance returns a copy, so the material is assigned back.
        material = obj.ViewObject.ShapeAppearance[0]
        color = obj.ViewObject.ShapeColor[:3]
        material.EmissiveColor = tuple((1 - SHADE * flat_light) * c for c in color)
        material.DiffuseColor = tuple(SHADE * c for c in color)
        material.AmbientColor = material.SpecularColor = (0, 0, 0)
        obj.ViewObject.ShapeAppearance = [material]
        obj.ViewObject.LineColor = (0.08, 0.08, 0.08)
        obj.ViewObject.LineWidth = 1.0
        try:
            obj.ViewObject.DisplayMode = "Flat Lines"
        except Exception:
            pass

        offset = tuple(float(row[key]) for key in ("explode_dx", "explode_dy", "explode_dz"))
        objects.append((obj, offset))

    document.recompute()
    view = Gui.activeDocument().activeView()
    if CAMERA == "Orthographic":
        # Fit the screen-space box around every part's bounding box, assembled
        # and exploded. Parts move in straight lines, so every frame fits too.
        right, up = VIEW.multVec(App.Vector(1, 0, 0)), VIEW.multVec(App.Vector(0, 1, 0))
        xs, ys = [], []
        for obj, offset in objects:
            box = obj.Shape.BoundBox
            for shift in (App.Vector(), App.Vector(*offset)):
                for corner in range(8):
                    point = box.getPoint(corner) + shift
                    xs.append(point.dot(right))
                    ys.append(point.dot(up))
        centre = right * (min(xs) + max(xs)) / 2 + up * (min(ys) + max(ys)) / 2
        size = max(max(ys) - min(ys), (max(xs) - min(xs)) * height / width) / (1 - 2 * MARGIN)
        # Back the camera away from the centre along the view axis, clear of the model.
        position = centre + VIEW.multVec(App.Vector(0, 0, 1)) * 2 * size
        view.setCamera(camera(
            "Orthographic",
            f"position {position.x} {position.y} {position.z} "
            f"height {size} focalDistance {2 * size}",
        ))
    else:
        # Fit once to the fully exploded state and keep that framing. FreeCAD's
        # default fit is very loose, so 0.75 fills the frame more tightly.
        view.setCamera(camera("Perspective"))
        for obj, offset in objects:
            obj.Placement.Base = App.Vector(*offset)
        document.recompute()
        view.fitAll(0.75)
    Gui.updateGui()

    frames_dir.mkdir(parents=True, exist_ok=True)
    for index in range(frame_count):
        progress = smoothstep(index / (frame_count - 1))
        for obj, offset in objects:
            obj.Placement.Base = App.Vector(*(value * progress for value in offset))
        document.recompute()
        Gui.updateGui()
        view.saveImage(
            str(frames_dir / f"frame_{index:04d}.png"),
            width,
            height,
            "White",
        )

    print(f"Rendered {frame_count} animation frames")


if __name__ == "__main__":
    main()
