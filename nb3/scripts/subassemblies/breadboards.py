"""Generate the breadboards and Arduino Nano from the body-top datum."""

import os

import cadquery as cq
from cadquery import Vector as V

from assembly_loader import Part
import parts as P
from parts import PCB_T, box, cut, fuse


def mini_breadboard():
    length, width, height = 47.0, 35.0, 8.5
    base = box(-width / 2, width / 2, -length / 2, length / 2, 0, height)
    cuts = [box(-1.5, 1.5, -length / 2 + 1, length / 2 - 1, height - 1, height + 1)]
    for row in range(17):
        y = (row - 8) * 2.54
        for column in range(5):
            for side in (-1, 1):
                x = side * (3.81 + column * 2.54)
                if abs(x) >= 4:
                    cuts.append(box(x - 0.45, x + 0.45, y - 0.45, y + 0.45,
                                    height - 1.2, height + 1))
    return cut(base, *cuts)


def detailed_halfsize_breadboard(breadboard):
    """Cut the standard 400 socket pockets into the Adafruit STEP shell."""

    pitch, pocket_size, pocket_depth = 2.54, 0.9, 1.2
    bounds = breadboard.BoundingBox()
    x_mid = (bounds.xmin + bounds.xmax) / 2
    z_top = bounds.zmax
    pockets = []

    def pocket(x, y):
        half = pocket_size / 2
        pockets.append(box(x - half, x + half, y - half, y + half,
                           z_top - pocket_depth, z_top + 0.1))

    for row in range(30):
        x = x_mid + (row - 14.5) * pitch
        for strip_mid in (17.875, 37.125):
            for column in range(5):
                pocket(x, strip_mid + (column - 2) * pitch)
    for row in range(25):
        x = x_mid + (row - 12) * pitch
        for strip_mid in (3.875, 51.125):
            for rail in (-0.5, 0.5):
                pocket(x, strip_mid + rail * pitch)
    return breadboard.cut(cq.Compound.makeCompound(pockets))


def build_breadboards_nano() -> list[Part]:
    """Return all breadboards and Nano relative to the body PCB top."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    positions = {
        "mid_L": (-60.0, 10.25),
        "mid_R": (60.0, 10.25),
        "spinal_L": (-51.4, -69.35),
        "spinal_R": (51.4, -69.35),
    }
    for name, (x, y) in positions.items():
        add(
            f"mini_breadboard_{name}",
            mini_breadboard().translate(V(x, y, 0)),
            f"mini_{name}",
            "comp",
        )

    source = os.path.join(P.PARTS_DIR, "adafruit", "halfsize_breadboard.step")
    breadboard = detailed_halfsize_breadboard(cq.importers.importStep(source).val())
    breadboard = breadboard.translate(V(-42.5, -27.5, 0)).rotate(
        V(0, 0, 0), V(0, 0, 1), 90
    )
    centre_y = -56.25
    breadboard = breadboard.translate(V(0, centre_y, 0))
    add("halfsize_breadboard", breadboard, "halfboard", "comp")

    nano_z = 9.7 + 2.5
    pcb = box(-9.25, 9.25, centre_y - 21.6, centre_y + 21.6,
              nano_z, nano_z + 1.6)
    add("arduino_nano_pcb", pcb, "nano", "board")
    add("nano_usb", box(-3.7, 3.7, centre_y - 25, centre_y - 16,
                         nano_z + 1.6, nano_z + 5.5), "nano", "comp")
    add("nano_mcu", box(-3.5, 3.5, centre_y - 3.5, centre_y + 3.5,
                         nano_z + 1.6, nano_z + 2.8), "nano", "comp")
    add("nano_usb_serial", box(-2, 2, centre_y - 10.5, centre_y - 6.5,
                                nano_z + 1.6, nano_z + 2.6), "nano", "comp")
    add("nano_reset", box(-1.8, 1.8, centre_y + 14, centre_y + 18,
                           nano_z + 1.6, nano_z + 3.3), "nano", "comp")

    for x in (-7.62, 7.62):
        strip = box(x - 1.27, x + 1.27, centre_y - 19.05, centre_y + 19.05,
                    nano_z - 2.5, nano_z)
        lower = [box(x - 0.32, x + 0.32,
                     centre_y - 19.05 + index * 2.54 - 0.32,
                     centre_y - 19.05 + index * 2.54 + 0.32,
                     nano_z - 8.5, nano_z) for index in range(15)]
        upper = [box(x - 0.32, x + 0.32,
                     centre_y - 19.05 + index * 2.54 - 0.32,
                     centre_y - 19.05 + index * 2.54 + 0.32,
                     nano_z + PCB_T, nano_z + 3) for index in range(15)]
        side = "L" if x < 0 else "R"
        add(f"nano_header_{side}", fuse(strip, *lower), "nano", "comp")
        add(f"nano_pin_tops_{side}", cq.Compound.makeCompound(upper), "nano", "comp")

    return result
