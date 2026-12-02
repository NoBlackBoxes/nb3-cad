"""Focused tests for reusable CAD primitives."""

from pathlib import Path
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from parts import square_nut  # noqa: E402


class PartsTests(unittest.TestCase):
    def test_square_nut_fits_camera_mount_capture_slot(self):
        nut = square_nut((0, 0, 0), (0, 0, 1))
        bounds = nut.BoundingBox()

        self.assertAlmostEqual(bounds.xlen, 5.5)
        self.assertAlmostEqual(bounds.ylen, 5.5)
        self.assertAlmostEqual(bounds.zlen, 2.0)
        self.assertTrue(nut.isValid())


if __name__ == "__main__":
    unittest.main()
