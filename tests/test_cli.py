"""Tests for command-line layout selection."""

import argparse
import unittest

from nb3_cli import animation_height, animation_resolution, parser, positive_float


class CliTests(unittest.TestCase):
    def test_exploded_is_the_default_layout(self):
        self.assertEqual(parser().parse_args(["build"]).layout, "exploded")

    def test_assembled_layout_can_be_selected(self):
        self.assertEqual(
            parser().parse_args(["build", "--layout", "assembled"]).layout,
            "assembled",
        )

    def test_animation_defaults_are_small_and_simple(self):
        args = parser().parse_args(["animate"])

        self.assertEqual(args.format, "mp4")
        self.assertEqual(args.duration, 4.0)
        self.assertEqual(args.resolution, 1200)

    def test_animation_dimensions_are_even(self):
        self.assertEqual(animation_resolution("1200"), 1200)
        self.assertEqual(animation_height(1200), 900)
        self.assertEqual(animation_height(1202) % 2, 0)

        with self.assertRaisesRegex(argparse.ArgumentTypeError, "must be even"):
            animation_resolution("1201")

    def test_animation_duration_must_be_finite(self):
        for value in ("nan", "inf", "-inf"):
            with self.subTest(value=value), self.assertRaisesRegex(
                argparse.ArgumentTypeError, "positive finite"
            ):
                positive_float(value)


if __name__ == "__main__":
    unittest.main()
