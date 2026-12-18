"""Generate the Arduino Nano from the body-top datum."""

import os

import cadquery as cq

from assembly_loader import Part
import parts as P
from parts import PCB_T, box, cut, cyl, pin_header


# Positions and outlines come from Arduino's board file NanoV3.3.brd, in its own
# coordinates: origin at a board corner, X away from the USB end, Y across, mm.
# Z = 0 is the board's underside. Component heights are not in that file; see
# nb3/SOURCES.md.
LENGTH, WIDTH = 43.18, 17.78
PIN_X = [3.81 + 2.54 * index for index in range(15)]
PIN_ROWS = {"L": 16.51, "R": 1.27}
MOUNTING_HOLES = [(x, y) for x in (1.27, 41.91) for y in (1.27, 16.51)]
USB_PEGS = [(4.16, 6.69), (4.16, 11.09)]
USB_STEP = "USB_Mini-B_Lumberg_2486_01_Horizontal.step"

# name: (centre x, centre y, size x, size y, height, rotation in degrees)
TOP_PARTS = {
    "nano_mcu": (15.494, 8.839, 5, 5, 0.9, 45),              # IC3 ATmega328P
    "nano_resonator": (20.853, 13.206, 2.8, 1.6, 1.0, -45),  # Y1
    "nano_reset": (24.511, 8.922, 2.54, 3.99, 1.7, 0),       # SW1
    "nano_led_tx": (28.956, 13.462, 2, 1.25, 0.8, 0),
    "nano_led_rx": (28.956, 10.414, 2, 1.25, 0.8, 0),
    "nano_led_pwr": (28.956, 7.366, 2, 1.25, 0.8, 0),
    "nano_led_l": (28.956, 4.318, 2, 1.25, 0.8, 0),
}
BOTTOM_PARTS = {
    "nano_usb_serial": (10.415, 8.925, 10.2, 5.3, 1.75, 0),  # IC1 FT232RL
    "nano_regulator": (33.147, 6.477, 3.55, 6.55, 1.6, 0),   # IC2 LM1117
    "nano_cap_c2": (2.54, 6.223, 1.6, 3.2, 1.6, 0),
    "nano_cap_c5": (32.918, 11.151, 3.2, 1.6, 1.6, 0),
    "nano_diode": (28.575, 12.319, 2.2, 4, 1.0, 0),          # D1
}

# Placement: USB to the rear, header plastic resting on the breadboard (9.7 mm
# tall), and the pins in the breadboard's hole pitch (first pin at y = -75.3).
NANO_Z = 9.7 + 2.5
REAR_Y = -75.3 - PIN_X[0]
# The pin rows are 15.24 mm apart, so on a breadboard they fit only half a hole
# pitch off its centre line: in the rows at x = -6.35 and 8.89.
CENTRE_X = 1.27


def build_nano() -> list[Part]:
    """Return the Arduino Nano relative to the body PCB top."""

    result = []

    def add(name, shape, kind="comp"):
        shape = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90)
        shape = shape.translate(cq.Vector(CENTRE_X + WIDTH / 2, REAR_Y, NANO_Z))
        result.append(Part(name, shape, "nano", kind))

    def chip(x, y, size_x, size_y, z0, z1, angle):
        shape = box(x - size_x / 2, x + size_x / 2, y - size_y / 2, y + size_y / 2, z0, z1)
        return shape.rotate(cq.Vector(x, y, 0), cq.Vector(x, y, 1), angle)

    holes = [cyl(1.651 / 2, (x, y, -1), (0, 0, 1), PCB_T + 2) for x, y in MOUNTING_HOLES]
    holes += [cyl(0.95 / 2, (x, y, -1), (0, 0, 1), PCB_T + 2) for x, y in USB_PEGS]
    add("arduino_nano_pcb", cut(box(0, LENGTH, 0, WIDTH, 0, PCB_T), *holes), "board")

    # The connector STEP has its origin between the two pegs, opening towards -Y.
    usb = cq.importers.importStep(os.path.join(P.PARTS_DIR, "kicad", USB_STEP)).val()
    usb = usb.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90)
    add("nano_usb", usb.translate(cq.Vector(USB_PEGS[0][0], WIDTH / 2, PCB_T)))

    for name, (x, y, size_x, size_y, height, angle) in TOP_PARTS.items():
        add(name, chip(x, y, size_x, size_y, PCB_T, PCB_T + height, angle))
    for name, (x, y, size_x, size_y, height, angle) in BOTTOM_PARTS.items():
        add(name, chip(x, y, size_x, size_y, -height, 0, angle))
    add("nano_icsp", pin_header((38.0, 5.08, 43.08, 12.7), PCB_T))      # J4

    for side, y in PIN_ROWS.items():
        add(f"nano_header_{side}", pin_header(
            (PIN_X[0] - 1.27, y - 1.27, PIN_X[-1] + 1.27, y + 1.27), 0, up=False
        ))
        add(f"nano_pin_tops_{side}", cq.Compound.makeCompound([
            box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, PCB_T, 3) for x in PIN_X
        ]))

    return result
