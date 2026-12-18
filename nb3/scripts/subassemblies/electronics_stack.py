"""Generate the electronic board stack from the body-PCB top datum."""

from assembly_loader import Part
from parts import (
    ACRYLIC_T,
    PCB_T,
    W,
    board_components,
    board_plate,
    load_board,
    male_female_standoff,
    nut,
    screw,
    standoff,
)


PI_HOLES = [(100, 45), (149, 45), (100, 103), (149, 103)]
POWER_HOLES = [(91, 56.5), (135.5, 56.5), (91, 96), (135.5, 96)]
CHARGER_HOLES = [(100, 103), (149, 103), (100, 219.5), (149, 219.5)]
SO7, SO20 = 7.0, 20.0
PI_Z, PI_T = SO20, 1.6     # PI_T: board thickness of src/parts/custom/raspberry_pi_4b_pcb.step
CORTEX_Z = PI_Z + PI_T + SO20
CHARGER_TOP_Z = -SO20 - PCB_T


def build_compute_stack() -> list[Part]:
    """Return the power board and the Pi's standoffs and screws in body-top
    coordinates. The Pi boards are STEP instances placed in this frame."""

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

    # The Pi itself is two STEP instances in assembly.toml (pi4_pcb and
    # pi4_components), placed in this subassembly's frame on the lower standoffs.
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
