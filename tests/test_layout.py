"""Tests for exploded-view layout loading and validation."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import textwrap
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from layout import LayoutError, load_layout  # noqa: E402


class LayoutTests(unittest.TestCase):
    def load(self, source: str, known_groups=("body", "speaker")):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "layout.toml"
            path.write_text(textwrap.dedent(source), encoding="utf-8")
            return load_layout(path, known_groups)

    def test_valid_partial_layout_reports_omissions(self):
        result = self.load(
            """
            [output]
            assembled_step = "all"

            [groups]
            body = [0, 1.5, -2, "#B8D8FF"]
            """
        )

        self.assertEqual(result.assembled_step, "all")
        self.assertEqual(result.groups["body"], (0.0, 1.5, -2.0))
        self.assertEqual(result.colors, {"body": "#b8d8ff"})
        self.assertEqual(result.omitted_groups, ("speaker",))

    def test_unknown_configured_group_is_an_error(self):
        with self.assertRaisesRegex(LayoutError, "match no assembly group"):
            self.load(
                """
                [groups]
                typo = [0, 0, 0]
                """
            )

    def test_offset_requires_three_finite_numbers(self):
        for offset in ("[0, 0]", "[0, true, 2]", "[0, nan, 2]", "[0, 0, 0, 0, 0]"):
            with self.subTest(offset=offset), self.assertRaises(LayoutError):
                self.load(f"[groups]\nbody = {offset}\n")

    def test_at_least_one_group_is_required(self):
        with self.assertRaisesRegex(LayoutError, "at least one group"):
            self.load("[groups]\n")

    def test_assembled_step_value_is_strict(self):
        with self.assertRaisesRegex(LayoutError, "either 'selected' or 'all'"):
            self.load(
                """
                [output]
                assembled_step = ["all"]

                [groups]
                body = [0, 0, 0]
                """
            )

    def test_color_requires_hex_rgb(self):
        for color in ('"red"', '"#12345"', '"#12345678"', "123456"):
            with self.subTest(color=color), self.assertRaisesRegex(
                LayoutError, "#RRGGBB"
            ):
                self.load(f"[groups]\nbody = [0, 0, 0, {color}]\n")


if __name__ == "__main__":
    unittest.main()
