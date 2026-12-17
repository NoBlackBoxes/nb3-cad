"""Generate the ball-caster assembly around its mounting-face centre."""

import os

import cadquery as cq
from cadquery import Vector as V

from assembly_loader import Part
import geom2d as g2
import parts as P
from parts import ACRYLIC_T, PCB_T, cut, cyl, nut, screw


CASTER_STEP = "pololu-ball-caster-with-0-750in-metal-ball.step"
BALL_RADIUS, BALL_CENTRE_Z, BASE_THICKNESS = 9.525, -11.42, 2.16
SPACER_COUNT = 3
SCREW_LENGTH = 25.4


def build_caster() -> list[Part]:
    """Return caster, spacers and fasteners in the mounting-face frame."""

    result = []

    def add(name, shape, group, kind="misc"):
        result.append(Part(name, shape, group, kind))

    _, circles = g2.dxf_segments(os.path.join(P.SRC, "NB3_spacer.dxf"))
    large = max(circles, key=lambda circle: circle[1])
    small = [circle for circle in circles if circle is not large]
    hole_midpoint = sum(circle[0][0] for circle in small) / len(small)
    transform = lambda point: (point[0] - hole_midpoint, point[1])

    disc = cq.Solid.makeCylinder(
        large[1], ACRYLIC_T, V(*transform(large[0]), 0)
    )
    holes = [
        cyl(
            circle[1],
            (*transform(circle[0]), -1),
            (0, 0, 1),
            ACRYLIC_T + 2,
        )
        for circle in small
    ]
    spacer = cut(disc, *holes)
    for index in range(SPACER_COUNT):
        z = (SPACER_COUNT - index - 1) * ACRYLIC_T
        add(
            f"caster_spacer_{index}",
            spacer.translate(V(0, 0, z)),
            "caster_spacer",
            "acrylic",
        )

    source = os.path.join(P.PARTS_DIR, "pololu", CASTER_STEP)
    caster = cq.importers.importStep(source).val()
    caster = caster.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    ball_centre = V(0, 0, BALL_CENTRE_Z)
    ball = cq.Solid.makeSphere(
        BALL_RADIUS, ball_centre, V(0, 0, 1), -90, 90, 360
    )
    clearance = cq.Solid.makeSphere(
        BALL_RADIUS + 0.05, ball_centre, V(0, 0, 1), -90, 90, 360
    )
    add("caster_body", cut(caster, clearance), "caster_body", "comp")
    add("caster_ball", ball, "caster_ball", "comp")

    for index, x in enumerate((-7.75, 7.75)):
        add(
            f"caster_screw_{index}",
            screw((x, 0, -BASE_THICKNESS), (0, 0, 1), SCREW_LENGTH, size="#2-56"),
            "caster_screw",
            "screw",
        )
        add(
            f"caster_nut_{index}",
            nut((x, 0, SPACER_COUNT * ACRYLIC_T + PCB_T), (0, 0, 1), size="#2-56"),
            "caster_nut",
            "nut",
        )

    return result
