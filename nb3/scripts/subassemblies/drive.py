"""Generate the servo drive assembly around the local axle midpoint."""

import os

from cadquery import Vector as V

from assembly_loader import Part
import geom2d as g2
import parts as P
from parts import ACRYLIC_T, PCB_T, box, cyl, fuse, screw, standoff


# FEETECH FT90R dimensions from src/parts/pololu/FT90R.pdf. The output shaft is
# the local origin in Y/Z; X=0 is midway between the two output faces.
SERVO_W, SERVO_T, SERVO_TAB_SPAN = 22.9, 12.1, 32.5
SERVO_CASE_L = 22.2
SERVO_BOSS_H, SERVO_SPLINE_H = 2.5, 1.8
CASE_Y = -5.95
WHEEL_SEAT = SERVO_BOSS_H
WHEEL_SCREW_SEAT = 1.45


def build_drive() -> list[Part]:
    """Return servos and their mount hardware in the drive-local frame."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    # Construct the right servo with its output face at X=100 and shaft on the
    # local X axis. The left servo is the same physical part turned about Y.
    x_face = 100.0
    case = box(
        x_face - SERVO_CASE_L,
        x_face,
        CASE_Y - SERVO_W / 2,
        CASE_Y + SERVO_W / 2,
        -SERVO_T / 2,
        SERVO_T / 2,
    )
    tabs = box(
        x_face - 7.0,
        x_face - 4.5,
        CASE_Y - SERVO_TAB_SPAN / 2,
        CASE_Y + SERVO_TAB_SPAN / 2,
        -SERVO_T / 2,
        SERVO_T / 2,
    )
    boss = cyl(5.9, (x_face, 0, 0), (1, 0, 0), SERVO_BOSS_H)
    spline = cyl(
        2.4,
        (x_face + SERVO_BOSS_H, 0, 0),
        (1, 0, 0),
        SERVO_SPLINE_H,
    )
    servo_right = fuse(case, tabs, boss, spline)
    servo_left = servo_right.rotate(V(0, 0, 0), V(0, 1, 0), 180)

    segments, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_servo_mount.dxf"))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segments))
    strap_z = -SERVO_T / 2 - ACRYLIC_T

    for side, sign in (("L", -1), ("R", 1)):
        x_face = sign * 100.0
        add(
            f"servo_FT90R_{side}",
            servo_left if sign < 0 else servo_right,
            f"servo_{side}",
            "comp",
        )

        transform = lambda point: (
            sign * 90.0 - sign * point[1],
            CASE_Y + point[0],
        )
        strap = g2.extrude_plate(
            outer, inner, circles, ACRYLIC_T, transform, z0=strap_z
        )
        add(f"servo_strap_{side}", strap, f"servo_strap_{side}", "acrylic")

        for index, offset_y in enumerate((-14.0, 14.0)):
            x = sign * 90.0
            y = CASE_Y + offset_y
            add(
                f"servo_standoff_{side}{index}",
                standoff((x, y, -SERVO_T / 2), (0, 0, 1), SERVO_T),
                f"servo_standoff_{side}",
                "standoff",
            )
            add(
                f"strap_screw_{side}{index}",
                screw((x, y, strap_z), (0, 0, 1), 6.0),
                f"strap_screw_{side}",
                "screw",
            )
            add(
                f"strap_screw_top_{side}{index}",
                screw(
                    (x, y, SERVO_T / 2 + PCB_T),
                    (0, 0, -1),
                    6.0,
                ),
                f"strap_screw_top_{side}",
                "screw",
            )

        screw_x = x_face + sign * (WHEEL_SEAT + 4.0 + WHEEL_SCREW_SEAT)
        add(
            f"wheel_screw_{side}",
            screw((screw_x, 0, 0), (-sign, 0, 0), 5.0),
            f"wheel_screw_{side}",
            "screw",
        )

    return result
