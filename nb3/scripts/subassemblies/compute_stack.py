"""Generate the Pi and power stack, and the optional charger, from the body-PCB top datum."""

import cadquery as cq

from assembly_loader import Part
from parts import (
    ACRYLIC_T,
    PCB_T,
    W,
    board_components,
    board_plate,
    box,
    cut,
    cyl,
    load_board,
    male_female_standoff,
    nut,
    pin_header,
    screw,
    standoff,
)


PI_HOLES = [(100, 45), (149, 45), (100, 103), (149, 103)]
POWER_HOLES = [(91, 56.5), (135.5, 56.5), (91, 96), (135.5, 96)]
CHARGER_HOLES = [(100, 103), (149, 103), (100, 219.5), (149, 219.5)]
SO7, SO20 = 7.0, 20.0
PI_Z, PI_T = SO20, 1.4
CORTEX_Z = PI_Z + PI_T + SO20
CHARGER_TOP_Z = -SO20 - PCB_T


def build_compute_stack() -> list[Part]:
    """Return the Pi and power stack in body-top coordinates."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    power = load_board("power")
    power_transform = lambda point: W(point[0] - 42.25, point[1] - 31.5)
    add("power_board", board_plate(power, power_transform, SO7), "power", "board")
    for ref, shape in board_components(power, power_transform, SO7 + PCB_T):
        add(f"power_{ref}", shape, "power", "comp")
    for index, hole in enumerate(POWER_HOLES):
        x, y = W(*hole)
        add(f"pwr_standoff7_{index}", male_female_standoff(
            (x, y, 0), (0, 0, 1), SO7
        ), "pwr_standoff", "standoff")
        add(f"pwr_screw_bot_{index}", screw(
            (x, y, -PCB_T), (0, 0, 1), 6
        ), "pwr_screw_bot", "screw")
        add(f"pwr_nut_top_{index}", nut(
            (x, y, SO7 + PCB_T), (0, 0, 1)
        ), "pwr_nut_top", "nut")

    def pi_xy(u, v):
        return v - 28, 81.75 - u

    def pi_box(u0, u1, v0, v1, z0, z1):
        (xa, ya), (xb, yb) = pi_xy(u0, v0), pi_xy(u1, v1)
        return box(min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1)

    pcb = pi_box(0, 85, 0, 56, PI_Z, PI_Z + PI_T)
    pcb = cq.Workplane("XY").add(pcb).edges("|Z").fillet(3).val()
    holes = [cyl(1.375, (*pi_xy(u, v), PI_Z - 1), (0, 0, 1), PI_T + 2)
             for u, v in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))]
    add("pi4_pcb", cut(pcb, *holes), "pi", "board")
    top = PI_Z + PI_T
    components = (
        ("pi4_eth", (66, 87, 37.8, 53.7, top, top + 13.5)),
        ("pi4_usb_a", (69.5, 87, 20.45, 33.55, top, top + 16)),
        ("pi4_usb_b", (69.5, 87, 2.45, 15.55, top, top + 16)),
        ("pi4_usbc", (6.7, 15.7, -0.5, 6.8, top, top + 3.2)),
        ("pi4_hdmi0", (22.5, 29.5, -0.5, 5.5, top, top + 3)),
        ("pi4_hdmi1", (36, 43, -0.5, 5.5, top, top + 3)),
        ("pi4_audio", (50, 57, -1.5, 13.5, top, top + 5.6)),
        ("pi4_soc", (26, 41, 17, 32, top, top + 2.4)),
        ("pi4_sd", (-2, 11, 22, 34, PI_Z - 1.5, PI_Z)),
    )
    for name, dimensions in components:
        add(name, pi_box(*dimensions), "pi", "comp")
    gpio = pi_box(7.1, 57.9, 49.96, 55.04, top, top + 2.5).BoundingBox()
    add("pi4_gpio", pin_header(
        (gpio.xmin, gpio.ymin, gpio.xmax, gpio.ymax), top, True
    ), "pi", "comp")

    for index, hole in enumerate(PI_HOLES):
        x, y = W(*hole)
        add(f"pi_lower20_{index}", male_female_standoff(
            (x, y, 0), (0, 0, 1), SO20
        ), "pi_lower", "standoff")
        add(f"pi_upper20_{index}", standoff(
            (x, y, PI_Z + PI_T), (0, 0, 1), SO20
        ), "pi_upper", "standoff")
        add(f"cortex_screw_{index}", screw(
            (x, y, CORTEX_Z + ACRYLIC_T), (0, 0, -1), 6
        ), "cortex_screw", "screw")
        if hole not in CHARGER_HOLES:      # the rear two: see build_pi_rear_screws
            add(f"pi_screw_bot_{index}", screw(
                (x, y, -PCB_T), (0, 0, 1), 6
            ), "pi_screw_bot", "screw")

    return result


def build_pi_rear_screws() -> list[Part]:
    """The two screws holding the rear lower Pi standoffs from under the body.
    The charger's rear standoffs take their place when it is fitted."""

    return [
        Part(f"pi_screw_bot_{index}", screw((*W(*hole), -PCB_T), (0, 0, 1), 6),
             "pi_screw_bot_rear", "screw")
        for index, hole in enumerate(PI_HOLES)
        if hole in CHARGER_HOLES
    ]


def build_charger() -> list[Part]:
    """The battery-holder board hanging under the body, with its standoffs and
    screws. Its rear standoffs screw into the lower Pi standoffs."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    charger = load_board("charger")
    charger_transform = lambda point: W(point[0] + 16, point[1] + 48.37)
    charger_bottom = CHARGER_TOP_Z - PCB_T
    add("charger_board", board_plate(
        charger, charger_transform, charger_bottom
    ), "charger", "board")
    for ref, shape in board_components(charger, charger_transform, CHARGER_TOP_Z):
        add(f"charger_{ref}", shape, "charger", "comp")
    for index, hole in enumerate(CHARGER_HOLES):
        x, y = W(*hole)
        shared = hole in PI_HOLES
        post = male_female_standoff if shared else standoff
        add(f"chg_standoff20_{index}", post(
            (x, y, -SO20 - PCB_T), (0, 0, 1), SO20
        ), "chg_standoff", "standoff")
        add(f"chg_screw_{index}", screw(
            (x, y, charger_bottom), (0, 0, 1), 6
        ), "chg_screw", "screw")
        if not shared:
            add(f"chg_screw_top_{index}", screw(
                (x, y, 0), (0, 0, -1), 6
            ), "chg_screw_top", "screw")

    return result
