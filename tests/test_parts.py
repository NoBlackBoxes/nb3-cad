"""Focused tests for reusable CAD primitives."""

from pathlib import Path
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from parts import male_female_standoff, square_nut  # noqa: E402


class PartsTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
