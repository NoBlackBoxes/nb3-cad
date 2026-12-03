"""Tests for command-line layout selection."""

import unittest

from nb3_cli import parser


class CliTests(unittest.TestCase):
    def test_exploded_is_the_default_layout(self):
        self.assertEqual(parser().parse_args(["build"]).layout, "exploded")

    def test_assembled_layout_can_be_selected(self):
        self.assertEqual(
            parser().parse_args(["build", "--layout", "assembled"]).layout,
            "assembled",
        )


if __name__ == "__main__":
    unittest.main()
