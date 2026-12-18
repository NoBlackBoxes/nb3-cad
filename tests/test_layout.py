"""Tests for exploded-view layout loading and validation."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import textwrap
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from layout import LayoutError, load_layout, load_named_layout  # noqa: E402


class LayoutTests(unittest.TestCase):
    def load(self, source: str, known_groups=("body", "speaker")):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "layout.toml"
            path.write_text(textwrap.dedent(source), encoding="utf-8")
            return load_layout(path, known_groups)

    def test_valid_partial_layout_reports_omissions(self):
        result = self.load(
            """
            [groups]
            body = [0, 1.5, -2]
            """
        )

        self.assertEqual(result.groups["body"], (0.0, 1.5, -2.0))
        self.assertEqual(result.omitted_groups, ("speaker",))

    def test_group_not_built_is_ignored_and_reported(self):
        # e.g. an optional part commented out in assembly.toml, or a typo
        result = self.load(
            """
            [groups]
            body = [0, 0, 0]
            charger = [0, 0, -52]
            """
        )

        self.assertEqual(result.groups, {"body": (0.0, 0.0, 0.0)})
        self.assertEqual(result.ignored_groups, ("charger",))

    def test_offset_requires_three_finite_numbers(self):
        for offset in ("[0, 0]", "[0, true, 2]", "[0, nan, 2]", "[0, 0, 0, 0]"):
            with self.subTest(offset=offset), self.assertRaises(LayoutError):
                self.load(f"[groups]\nbody = {offset}\n")

    def test_at_least_one_group_is_required(self):
        with self.assertRaisesRegex(LayoutError, "at least one group"):
            self.load("[groups]\n")

    def test_unknown_top_level_section_is_an_error(self):
        with self.assertRaisesRegex(LayoutError, "Unknown top-level"):
            self.load(
                """
                [output]
                obsolete = true

                [groups]
                body = [0, 0, 0]
                """
            )

    def test_color_is_rejected(self):
        with self.assertRaisesRegex(LayoutError, "colors are set in assembly.toml"):
            self.load('[groups]\nbody = [0, 0, 0, "#123456"]\n')

    def test_assembled_layout_is_synthesized_from_the_assembly(self):
        result = load_named_layout(
            "assembled", ("speaker", "body"), {"body": "#123456"}
        )

        self.assertEqual(result.name, "assembled")
        self.assertIsNone(result.path)
        self.assertEqual(
            result.groups,
            {"body": (0.0, 0.0, 0.0), "speaker": (0.0, 0.0, 0.0)},
        )
        self.assertEqual(result.colors, {"body": "#123456"})
        self.assertEqual(result.omitted_groups, ())

    def test_exploded_layout_uses_the_assembly_colors(self):
        result = load_named_layout(
            "exploded", ("body",), {"body": "#123456", "typo": "#123456"}
        )

        self.assertEqual(result.colors, {"body": "#123456"})
        self.assertIn("typo", result.ignored_groups)


if __name__ == "__main__":
    unittest.main()
