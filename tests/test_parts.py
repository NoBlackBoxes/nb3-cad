"""Focused tests for reusable CAD primitives."""

from pathlib import Path
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from parts import CX, CY0, W, male_female_standoff, nut, screw, square_nut  # noqa: E402


class PartsTests(unittest.TestCase):
    def test_world_frame_uses_right_forward_up_convention(self):
        self.assertEqual(W(CX, CY0), (0.0, 0.0))
        self.assertEqual(W(CX + 1.0, CY0), (1.0, 0.0))
        self.assertEqual(W(CX, CY0 - 1.0), (0.0, 1.0))

    def test_square_nut_fits_camera_mount_capture_slot(self):
        nut = square_nut((0, 0, 0), (0, 0, 1))
        bounds = nut.BoundingBox()

        self.assertAlmostEqual(bounds.xlen, 5.5)
        self.assertAlmostEqual(bounds.ylen, 5.5)
        self.assertAlmostEqual(bounds.zlen, 2.0)
        self.assertTrue(nut.isValid())

    def test_male_female_standoff_has_body_and_stud_length(self):
        post = male_female_standoff((0, 0, 0), (0, 0, 1), 20.0, stud=6.0)
        bounds = post.BoundingBox()

        self.assertAlmostEqual(bounds.zmin, 0.0)
        self.assertAlmostEqual(bounds.zmax, 26.0)
        self.assertTrue(post.isValid())

    def test_screw_size_sets_head_dimensions(self):
        for size, head_d, head_h in (("M2", 4.0, 1.6), ("M2.5", 5.0, 1.7), ("M3", 5.6, 2.4)):
            with self.subTest(size=size):
                bounds = screw((0, 0, 0), (0, 0, 1), 6.0, size=size).BoundingBox()

                self.assertAlmostEqual(bounds.xlen, head_d, places=3)
                self.assertAlmostEqual(bounds.zmin, -head_h, places=3)
                self.assertAlmostEqual(bounds.zmax, 6.0, places=3)

    def test_m2_nut_is_thinner_and_narrower_than_m2_5(self):
        small = nut((0, 0, 0), (0, 0, 1), size="M2").BoundingBox()
        default = nut((0, 0, 0), (0, 0, 1)).BoundingBox()

        self.assertAlmostEqual(small.zlen, 1.6)
        self.assertAlmostEqual(default.zlen, 2.0)
        self.assertLess(small.ylen, default.ylen)


if __name__ == "__main__":
    unittest.main()
