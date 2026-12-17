"""Generate the Arduino Nano from the body-top datum."""

import cadquery as cq

from assembly_loader import Part
from parts import PCB_T, box, fuse


def build_nano() -> list[Part]:
    """Return the Arduino Nano relative to the body PCB top."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    centre_y = -56.25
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
