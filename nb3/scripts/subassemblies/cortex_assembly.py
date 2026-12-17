"""Generate the cortex plate, camera and Coral in a local mounting frame."""

import os

import cadquery as cq
from cadquery import Vector as V

from assembly_loader import Part
import geom2d as g2
import parts as P
from parts import ACRYLIC_T, box, cut, cyl, fuse, nut, screw, square_nut


def build_cortex_assembly() -> list[Part]:
    """Return the camera/cortex assembly relative to the cortex front centre."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    segments, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_cortex_mount.dxf"))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segments))
    plate = g2.extrude_plate(outer, inner, circles, ACRYLIC_T, lambda p: p, z0=0)
    add("cortex_plate", plate, "cortex", "acrylic")

    segments, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_camera_mount.dxf"))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segments))
    mount = g2.extrude_plate(
        outer, inner, circles, ACRYLIC_T, lambda p: (p[0] - 15, p[1])
    )
    mount = mount.rotate(V(0, 0, 0), V(1, 0, 0), 90).translate(
        V(0, 1.5, ACRYLIC_T)
    )
    add("camera_mount_plate", mount, "camera_plate", "acrylic")

    front_y, board_z = 1.5, ACRYLIC_T
    pcb = box(-12.5, 12.5, front_y, front_y + 1, board_z + 10.5, board_z + 34.5)
    holes = [
        cyl(1.1, (u - 15, front_y - 1, board_z + v), (0, 1, 0), 3)
        for u, v in ((4.5, 32.5), (25.5, 32.5), (4.5, 20), (25.5, 20))
    ]
    add("camera_pcb", cut(pcb, *holes), "camera", "board")
    lens = box(-6, 6, front_y + 1, front_y + 9, board_z + 12.5, board_z + 24.5)
    barrel = cyl(4.2, (0, front_y + 9, board_z + 18.5), (0, 1, 0), 2.5)
    add("camera_lens", fuse(lens, barrel), "camera", "comp")

    locations = ((4.5, 32.5), (25.5, 32.5), (4.5, 20), (25.5, 20))
    for index, (u, v) in enumerate(locations):
        add(f"camera_screw_{index}", screw(
            (u - 15, front_y + 1, board_z + v), (0, -1, 0), 7, size="M2"
        ), "camera_screw", "screw")
        add(f"camera_nut_{index}", nut(
            (u - 15, front_y - ACRYLIC_T, board_z + v),
            (0, -1, 0), size="M2"
        ), "camera_nut", "nut")
    add("camera_clamp_screw", screw((0, 0, 0), (0, 0, 1), 10, size="M3"),
        "camera_clamp", "screw")
    add("camera_clamp_nut", square_nut(
        (0, 0, ACRYLIC_T + 5.2), (0, 0, 1), size="M3"
    ), "camera_clamp_nut", "nut")

    y0, y1 = -70, -5
    coral = cq.Workplane("XY").add(box(-15, 15, y0, y1, ACRYLIC_T,
                                            ACRYLIC_T + 8)).edges("|Z").fillet(3).val()
    cuts = [cyl(1.4, (x, y, ACRYLIC_T - 1), (0, 0, 1), 10)
            for x in (-11.5, 11.5) for y in (-8.5, -66.5)]
    cuts.append(box(-4.5, 4.5, y0 - 0.1, y0 + 8,
                    ACRYLIC_T + 2.4, ACRYLIC_T + 5.8))
    for index in range(10):
        groove_y = y0 + 9 + index * 5.2
        groove = cq.Workplane("XY").add(
            box(-19, 19, -0.6, 0.6, ACRYLIC_T + 6.4, ACRYLIC_T + 8.1)
        ).val().rotate(V(0, 0, 0), V(0, 0, 1), 60).translate(V(0, groove_y, 0))
        cuts.append(groove)
    add("coral_usb", cut(coral, *cuts), "coral", "comp")
    for index, (x, y) in enumerate(
        ((-11.5, -8.5), (11.5, -8.5), (-11.5, -66.5), (11.5, -66.5))
    ):
        add(f"coral_screw_{index}", screw((x, y, 0), (0, 0, 1), 14),
            "coral_screw", "screw")
        add(f"coral_nut_{index}", nut((x, y, ACRYLIC_T + 8), (0, 0, 1)),
            "coral_nut", "nut")
    return result
