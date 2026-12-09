"""Generate the speaker and acrylic mounting assembly in local coordinates."""

import os

import cadquery as cq
from cadquery import Vector as V

from assembly_loader import Part
import geom2d as g2
import parts as P
from parts import ACRYLIC_T, PCB_T, box, cut, cyl, fuse, male_female_standoff, nut, screw, square_nut


STANDOFF_LENGTH = 15.0


def build_speaker() -> list[Part]:
    """Return the speaker assembly relative to its body mounting line."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    segments, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_speaker_mount.dxf"))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segments))
    bracket = g2.extrude_plate(
        outer, inner, circles, ACRYLIC_T,
        lambda point: (point[1] - 39, 16.7 - point[0]), z0=0
    )
    add("speaker_bracket", bracket, "spk_bracket", "acrylic")
    for index, x in enumerate((-30, 30)):
        add(f"spk_screw_{index}", screw((x, 0, ACRYLIC_T), (0, 0, -1), 6),
            "spk_screw", "screw")
        add(f"spk_nut_bot_{index}", nut((x, 0, -PCB_T), (0, 0, -1)),
            "spk_nut_bot", "nut")

    front_y = 16.7
    back_y = front_y + STANDOFF_LENGTH
    axis_z = ACRYLIC_T / 2
    segments, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_speaker_frame.dxf"))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segments))
    frame = g2.extrude_plate(
        outer, inner, circles, ACRYLIC_T, lambda point: (point[1], point[0] - 16)
    )
    frame = frame.rotate(V(0, 0, 0), V(1, 0, 0), 90).translate(
        V(0, back_y + ACRYLIC_T, axis_z)
    )
    add("speaker_frame", frame, "spk_frame", "acrylic")
    for index, x in enumerate((-31.5, 31.5)):
        add(f"spk_hexstand_{index}", male_female_standoff(
            (x, back_y, axis_z), (0, -1, 0), STANDOFF_LENGTH, size="M3"
        ), "spk_hexstand", "standoff")
        add(f"spk_hexscrew_{index}", screw(
            (x, back_y + ACRYLIC_T, axis_z), (0, -1, 0), 6, size="M3"
        ), "spk_hexscrew", "screw")
        add(f"spk_square_nut_{index}", square_nut(
            (x, front_y - 5, axis_z), (0, 1, 0), size="M3"
        ), "spk_square_nut", "nut")

    speaker_y = back_y + ACRYLIC_T
    body = box(-14.5, 14.5, speaker_y - 15, speaker_y, axis_z - 16, axis_z + 16)
    flange = box(-14.5, 14.5, speaker_y, speaker_y + 1.5, axis_z - 16, axis_z + 16)
    tabs = [cyl(4, (x, speaker_y, axis_z), (0, 1, 0), 1.5) for x in (-18.25, 18.25)]
    bridge = box(-18.25, 18.25, speaker_y, speaker_y + 1.5, axis_z - 4, axis_z + 4)
    cone = cq.Workplane("XY").add(cq.Solid.makeSphere(
        16, V(0, speaker_y - 11.5, axis_z), V(0, 1, 0), -90, 90, 360
    )).intersect(cq.Workplane("XY").add(
        cyl(11.5, (0, speaker_y + 1.5, axis_z), (0, 1, 0), 4)
    )).val()
    dot = cyl(2.6, (0, speaker_y + 3.6, axis_z), (0, 1, 0), 0.4)
    holes = [cyl(1.05, (x, speaker_y - 0.1, axis_z), (0, 1, 0), 1.7)
             for x in (-18.25, 18.25)]
    add("speaker", cut(fuse(body, flange, bridge, *tabs, cone, dot), *holes),
        "speaker", "comp")
    for index, x in enumerate((-18.25, 18.25)):
        add(f"spk_mount_screw_{index}", screw(
            (x, speaker_y + 1.5, axis_z), (0, -1, 0), 8, size="M2"
        ), "spk_mount_screw", "screw")
        nut_t = P.FASTENER_SIZES["M2"]["nut_t"]
        add(f"spk_mount_nut_{index}", nut(
            (x, back_y - nut_t, axis_z), (0, 1, 0), size="M2"
        ), "spk_mount_nut", "nut")
    return result
