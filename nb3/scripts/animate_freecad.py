"""Render assembled-to-exploded PNG frames inside FreeCAD.

Configuration is passed by ``nb3_cli.py`` through environment variables so this
script can run in FreeCAD's bundled Python without importing the NB3 package.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui
import Part

# Lighting. HEADLIGHT is FreeCAD's camera light in percent (FreeCAD default 100;
# values above 100 brighten, below darken). EMISSIVE adds a shading-independent
# glow as a fraction of each part's own color (0 = off, 0.5 = strong lift).
HEADLIGHT = 120
EMISSIVE = 0.15
VIEW_PARAMS = "User parameter:BaseApp/Preferences/View"


def env_path(name: str) -> Path:
    return Path(os.environ[name]).resolve()


def rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def smoothstep(value: float) -> float:
    return value * value * (3.0 - 2.0 * value)


def main() -> None:
    manifest = env_path("NB3_ANIMATION_MANIFEST")
    frames_dir = env_path("NB3_ANIMATION_FRAMES")
    width = int(os.environ["NB3_ANIMATION_WIDTH"])
    height = int(os.environ["NB3_ANIMATION_HEIGHT"])
    frame_count = int(os.environ["NB3_ANIMATION_FRAME_COUNT"])

    with manifest.open(newline="", encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream) if row["enabled"] == "True"]

    board_groups = {row["group"] for row in rows if row["kind"] == "board"}
    # The headlight is read from user preferences when the 3D view is created, so
    # set it before newDocument() and restore the user's value afterwards.
    params = App.ParamGet(VIEW_PARAMS)
    had_headlight = "HeadlightIntensity" in params.GetInts()
    previous_headlight = params.GetInt("HeadlightIntensity", 100)
    params.SetInt("HeadlightIntensity", HEADLIGHT)
    try:
        render(manifest, rows, board_groups, frames_dir, width, height, frame_count)
    finally:
        if had_headlight:
            params.SetInt("HeadlightIntensity", previous_headlight)
        else:
            params.RemInt("HeadlightIntensity")
    Gui.getMainWindow().close()


def render(manifest, rows, board_groups, frames_dir, width, height, frame_count) -> None:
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
        if EMISSIVE:
            # FreeCAD 1.0: ShapeAppearance returns copies, so the edited material
            # must be assigned back (editing ShapeMaterial in place has no effect).
            material = obj.ViewObject.ShapeAppearance[0]
            material.EmissiveColor = tuple(
                channel * EMISSIVE for channel in obj.ViewObject.ShapeColor[:3]
            )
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
    view.setCameraType("Perspective")
    # Match render.py's front-right-above view, including its screen orientation.
    view.setCameraOrientation((0.1759199, 0.4247082, 0.8204732, 0.3398511))

    # Fit once to the largest, fully exploded state and keep that framing. FreeCAD's
    # default fit is very loose, so 0.75 fills the frame without clipping the top.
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

    App.closeDocument(document.Name)
    print(f"Rendered {frame_count} animation frames")


if __name__ == "__main__":
    main()
