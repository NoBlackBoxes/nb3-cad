"""Focused tests for projected PCB fill geometry."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import cadquery as cq
from shapely.geometry import box as polygon_box


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from render import (  # noqa: E402
    ZBuf,
    alignment_stacks,
    clipped_silhouette,
    png_data_uri,
    pcb_top_surface,
    part_color_owner,
    projected_silhouette,
    tess,
    visible_object_outlines,
    visible_pcb_surface,
    whole_object_colors,
)


class RenderGeometryTests(unittest.TestCase):
    def test_pcb_group_colors_are_not_applied_to_whole_objects(self):
        parts = [
            SimpleNamespace(group="pi", kind="board"),
            SimpleNamespace(group="pi", kind="comp"),
            SimpleNamespace(group="wheel", kind="comp"),
        ]

        result = whole_object_colors(
            parts, {"pi": "#b8d8ff", "wheel": "#353839"}
        )

        self.assertEqual(result, {"wheel": "#353839"})

    def test_uncolored_components_mask_pcb_fills_without_masking_boards(self):
        colored_group_owners = {"wheel": 1}
        mask_owner = 2

        self.assertEqual(
            part_color_owner(
                SimpleNamespace(group="nano", kind="board"),
                colored_group_owners,
                mask_owner,
            ),
            0,
        )
        self.assertEqual(
            part_color_owner(
                SimpleNamespace(group="nano", kind="comp"),
                colored_group_owners,
                mask_owner,
            ),
            mask_owner,
        )
        self.assertEqual(
            part_color_owner(
                SimpleNamespace(group="wheel", kind="comp"),
                colored_group_owners,
                mask_owner,
            ),
            colored_group_owners["wheel"],
        )

    def test_clipped_silhouette_omits_geometry_behind_board_plane(self):
        triangle = ((0, 0, -1), (3, 0, 1), (0, 3, 1))

        whole = projected_silhouette([triangle])
        clipped = clipped_silhouette([triangle], axis=2, plane=0, eps=0)

        self.assertFalse(clipped.is_empty)
        self.assertLess(clipped.area, whole.area)

    def test_clipped_silhouette_omits_fully_hidden_triangle(self):
        triangle = ((0, 0, -2), (3, 0, -1), (0, 3, -1))

        clipped = clipped_silhouette([triangle], axis=2, plane=0, eps=0)

        self.assertTrue(clipped.is_empty)

    def test_clipped_silhouette_preserves_foreground_triangle(self):
        triangle = ((0, 0, 1), (3, 0, 1), (0, 3, 1))

        whole = projected_silhouette([triangle])
        clipped = clipped_silhouette([triangle], axis=2, plane=0, eps=0)

        self.assertAlmostEqual(clipped.area, whole.area)

    def test_default_clip_keeps_component_face_on_board_plane(self):
        component = cq.Workplane("XY").box(
            10, 6, 4, centered=(True, True, False)
        ).val()
        triangles = tess(component)

        whole = projected_silhouette(triangles)
        clipped = clipped_silhouette(triangles, axis=2, plane=0)

        self.assertAlmostEqual(clipped.area, whole.area)

    def test_pcb_surface_uses_main_board_plane_when_components_are_fused(self):
        board = cq.Workplane("XY").box(20, 10, 1, centered=(True, True, False))
        component = cq.Workplane("XY").box(2, 2, 3, centered=(True, True, False))
        fused_shape = board.union(component).val()

        surface, axis, plane = pcb_top_surface(fused_shape)

        self.assertEqual(axis, 2)
        self.assertAlmostEqual(plane, 1.0)
        self.assertFalse(surface.is_empty)

    def test_pcb_fill_excludes_area_hidden_by_blocker(self):
        surface = polygon_box(0, 0, 10, 10)
        blocker = polygon_box(4, -1, 6, 2)

        visible = visible_pcb_surface(surface, [blocker])

        self.assertAlmostEqual(visible.area, 96.0)

    def test_object_outlines_exclude_internal_edges(self):
        silhouette = polygon_box(0, 0, 10, 10)
        edges = [
            [(0, 0), (10, 0)],
            [(2, 2), (8, 2)],
        ]

        outlines = visible_object_outlines(edges, [silhouette])

        self.assertEqual(outlines, [[(0, 0), (10, 0)]])

    def test_zbuffer_colors_only_the_visible_triangle_owner(self):
        triangles = [
            ((0, 0, 0), (8, 0, 0), (0, 8, 0)),
            ((2, 2, 2), (10, 2, 2), (2, 10, 2)),
        ]
        zbuffer = ZBuf(triangles, owners=[1, 2])

        image = zbuffer.color_image({1: "#ff0000", 2: "#123456"})

        opaque = image[image[..., 3] == 255]
        self.assertGreater(len(opaque), 0)
        self.assertTrue((opaque[:, :3] == (0x12, 0x34, 0x56)).all())
        self.assertTrue(png_data_uri(image).startswith("data:image/png;base64,"))

    def test_drive_alignment_connects_servo_wheel_and_screw_on_axle(self):
        def part(name, kind, x0, x1):
            shape = cq.Solid.makeBox(
                x1 - x0, 4, 4, cq.Vector(x0, 8, 18)
            )
            return SimpleNamespace(name=name, kind=kind), shape, (0, 0, 0)

        items = [
            part("servo_FT90R_R", "comp", 0, 10),
            part("wheel_R", "comp", 20, 25),
            part("wheel_screw_R", "screw", 30, 35),
        ]

        segments = alignment_stacks(items)

        self.assertEqual(
            [(tuple(start), tuple(end)) for start, end in segments],
            [
                ((10, 10, 20), (20, 10, 20)),
                ((25, 10, 20), (30, 10, 20)),
            ],
        )


if __name__ == "__main__":
    unittest.main()
