"""Generate the body PCB and its plugged-in mouth and ear boards."""

import re

from assembly_loader import Part
import parts as P
from parts import (
    PCB_T,
    W,
    board_plate,
    box,
    fp_nodes,
    fp_world_rect,
    load_board,
    pin_header,
    smd_socket,
)


SOCKET_LIFT, SOCKET_HEIGHT = 0.6, 8.5
HEADER_LIFT, HEADER_PLASTIC = 1.3, 2.0
PLUGGED_BOARD_Z = (
    PCB_T + SOCKET_LIFT + SOCKET_HEIGHT + HEADER_LIFT + HEADER_PLASTIC
)


def build_body_io() -> list[Part]:
    """Return the body, mouth and ears in the body-board lower-face frame."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    body, body_transform = P.body_board()
    add("body_board", board_plate(body, body_transform, 0), "body", "board")
    for footprint in fp_nodes(body["root"]):
        library, reference = footprint["lib"], footprint["ref"]
        if "PinSocket_2x" in library and "SMD" in library:
            count = int(re.search(r"2x(\d+)", library).group(1))
            rectangle = fp_world_rect(
                footprint,
                (-2.54, -count * 1.27, 2.54, count * 1.27),
                body_transform,
            )
            add(f"socket_{reference}", smd_socket(
                rectangle, PCB_T + SOCKET_LIFT, h=SOCKET_HEIGHT
            ), "body", "socket")
        elif "PinHeader_2x03_P2.54mm_Vertical" in library:
            rectangle = fp_world_rect(
                footprint, (-1.27, -1.27, 3.81, 6.35), body_transform
            )
            add(f"header_{reference}", pin_header(
                rectangle, PCB_T, True, plastic=2.54
            ), "body", "socket")
        elif "Connector_S4B-PH" in library:
            add(f"jst_{reference}", P.footprint_model(
                footprint, body_transform, PCB_T
            ), "body", "socket")

    mouth = load_board("mouth")
    mouth_transform = lambda point: W(
        124.5 + (151.4 - point[0]), 31 + (point[1] - 109.025)
    )
    add("mouth_board", board_plate(
        mouth, mouth_transform, PLUGGED_BOARD_Z
    ), "mouth", "board")
    for footprint in fp_nodes(mouth["root"]):
        if "PinHeader_2x03_P2.54mm_Vertical_SMD" in footprint["lib"]:
            rectangle = fp_world_rect(
                footprint, (-2.54, -3.81, 2.54, 3.81), mouth_transform
            )
            add(f'mouth_{footprint["ref"]}', pin_header(
                rectangle,
                PLUGGED_BOARD_Z - HEADER_LIFT,
                False,
                plastic=HEADER_PLASTIC,
            ), "mouth", "comp")
        elif "PinHeader_1x02_P2.54mm_Horizontal" in footprint["lib"]:
            add("mouth_J3", P.horizontal_header(
                footprint, mouth_transform, PLUGGED_BOARD_Z + PCB_T
            ), "mouth", "comp")
        elif "MAX98357" in footprint["lib"]:
            rectangle = fp_world_rect(
                footprint, (-1.55, -1.55, 1.55, 1.55), mouth_transform
            )
            add("mouth_amp", box(
                rectangle[0], rectangle[2], rectangle[1], rectangle[3],
                PLUGGED_BOARD_Z - 0.8, PLUGGED_BOARD_Z,
            ), "mouth", "comp")

    ear = load_board("ear")
    transforms = (
        ("L", lambda point: W(
            42.5 + (point[1] - 109.8), point[0] - 33.08
        )),
        ("R", lambda point: W(
            206.5 - (point[1] - 109.8), 269.08 - point[0]
        )),
    )
    for side, ear_transform in transforms:
        add(f"ear_board_{side}", board_plate(
            ear, ear_transform, PLUGGED_BOARD_Z
        ), f"ear_{side}", "board")
        for footprint in fp_nodes(ear["root"]):
            if "PinHeader_2x03_P2.54mm_Vertical_SMD" in footprint["lib"]:
                rectangle = fp_world_rect(
                    footprint, (-2.54, -3.81, 2.54, 3.81), ear_transform
                )
                add(f'ear_{side}_{footprint["ref"]}', pin_header(
                    rectangle,
                    PLUGGED_BOARD_Z - HEADER_LIFT,
                    False,
                    plastic=HEADER_PLASTIC,
                ), f"ear_{side}", "comp")
            elif "Mic_ICS" in footprint["lib"]:
                rectangle = fp_world_rect(
                    footprint, (-1.325, -1.75, 1.325, 1.75), ear_transform
                )
                add(f"ear_{side}_mic", box(
                    rectangle[0], rectangle[2], rectangle[1], rectangle[3],
                    PLUGGED_BOARD_Z - 0.98, PLUGGED_BOARD_Z,
                ), f"ear_{side}", "comp")

    return result
