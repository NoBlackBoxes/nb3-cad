"""Tests for the declarative assembly schema and loader."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from assembly_config import (  # noqa: E402
    ASSEMBLY_CONFIG,
    AssemblyConfigError,
    load_assembly_config,
)


class AssemblyConfigTests(unittest.TestCase):
    def load(self, source: str, *, files=("part.step",)):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for filename in files:
                (root / filename).touch()
            path = root / "assembly.toml"
            path.write_text(textwrap.dedent(source), encoding="utf-8")
            return load_assembly_config(path)

    def test_repository_config_contains_complete_assembly_metadata(self):
        result = load_assembly_config(ASSEMBLY_CONFIG)
        self.assertEqual(
            set(result.models),
            {
                "halfsize_breadboard", "mini_breadboard", "pololu_wheel_60x8",
                "raspberry_pi_4b_pcb", "raspberry_pi_4b_components",
            },
        )
        self.assertEqual(result.colors["pi"], "#2e8b57")
        self.assertEqual(
            set(result.subassemblies),
            {
                "body_io", "nano", "cortex_assembly", "caster",
                "compute_stack", "drive", "pi_rear_screws", "speaker",
            },
        )
        self.assertEqual(
            set(result.instances),
            {
                "halfsize_breadboard",
                "mini_breadboard_mid_L",
                "mini_breadboard_mid_R",
                "mini_breadboard_spinal_L",
                "mini_breadboard_spinal_R",
                "pi4_components",
                "pi4_pcb",
                "wheel_L",
                "wheel_R",
            },
        )
        self.assertEqual(
            result.subassemblies["drive"].position, (0.0, -70.8, -6.05)
        )
        self.assertEqual(result.instances["wheel_L"].position, (-106.5, 0.0, 0.0))
        self.assertEqual(result.instances["wheel_L"].subassembly, "drive")
        self.assertEqual(result.instances["wheel_R"].rotation, (0.0, 0.0, 180.0))

    def test_model_normalization_and_instance_placement_are_separate(self):
        result = self.load(
            """
            schema_version = 1

            [models.wheel]
            source = "part.step"
            scale = 0.1
            rotation = [90, 0, 180]
            translation = [1, 2, 3]

            [colors]
            wheel = "#AABBCC"

            [instances.left_wheel]
            model = "wheel"
            group = "wheel_L"
            kind = "comp"
            position = [-104, -76, -6]
            rotation = [0, 0, 0]
            """
        )

        self.assertEqual(result.models["wheel"].scale, 0.1)
        self.assertEqual(result.models["wheel"].rotation, (90.0, 0.0, 180.0))
        self.assertEqual(result.models["wheel"].translation, (1.0, 2.0, 3.0))
        self.assertEqual(result.colors, {"wheel": "#aabbcc"})
        self.assertEqual(result.instances["left_wheel"].model, "wheel")
        self.assertEqual(result.instances["left_wheel"].position, (-104.0, -76.0, -6.0))

    def test_defaults_are_identity_transforms(self):
        result = self.load(
            """
            schema_version = 1

            [models.part]
            source = "part.step"

            [instances.part]
            model = "part"
            group = "parts"
            """
        )

        self.assertEqual(result.models["part"].scale, 1.0)
        self.assertEqual(result.models["part"].rotation, (0.0, 0.0, 0.0))
        self.assertEqual(result.models["part"].translation, (0.0, 0.0, 0.0))
        self.assertEqual(result.instances["part"].position, (0.0, 0.0, 0.0))
        self.assertEqual(result.instances["part"].rotation, (0.0, 0.0, 0.0))
        self.assertEqual(result.instances["part"].kind, "misc")
        self.assertIsNone(result.instances["part"].subassembly)

    def test_instance_subassembly_must_be_defined(self):
        with self.assertRaisesRegex(AssemblyConfigError, "configured subassembly"):
            self.load(
                """
                schema_version = 1
                [models.part]
                source = "part.step"
                [instances.part]
                model = "part"
                subassembly = "missing"
                group = "parts"
                """
            )

    def test_instance_must_reference_a_defined_model(self):
        with self.assertRaisesRegex(AssemblyConfigError, "defined in \\[models\\]"):
            self.load(
                """
                schema_version = 1
                [models]
                [instances.part]
                model = "missing"
                group = "parts"
                """
            )

    def test_vectors_are_three_finite_numbers(self):
        for vector in ("[0, 0]", "[0, true, 0]", "[0, nan, 0]"):
            with self.subTest(vector=vector), self.assertRaises(AssemblyConfigError):
                self.load(
                    f"""
                    schema_version = 1
                    [models.part]
                    source = "part.step"
                    [instances.part]
                    model = "part"
                    group = "parts"
                    position = {vector}
                    """
                )

    def test_scale_must_be_positive_and_finite(self):
        for scale in ("0", "-1", "nan", "true"):
            with self.subTest(scale=scale), self.assertRaisesRegex(
                AssemblyConfigError, "positive and finite"
            ):
                self.load(
                    f"""
                    schema_version = 1
                    [models.part]
                    source = "part.step"
                    scale = {scale}
                    [instances]
                    """
                )

    def test_color_requires_hex_rgb(self):
        with self.assertRaisesRegex(AssemblyConfigError, "#RRGGBB"):
            self.load(
                """
                schema_version = 1
                [colors]
                body = "green"
                [models]
                [instances]
                """,
                files=(),
            )

    def test_source_must_be_an_existing_step_inside_nb3(self):
        for source, files in (
            ("missing.step", ()),
            ("part.obj", ("part.obj",)),
            ("../part.step", ("part.step",)),
        ):
            with self.subTest(source=source), self.assertRaises(AssemblyConfigError):
                self.load(
                    f"""
                    schema_version = 1
                    [models.part]
                    source = "{source}"
                    [instances]
                    """,
                    files=files,
                )

    def test_schema_version_and_unknown_fields_are_rejected(self):
        with self.assertRaisesRegex(AssemblyConfigError, "schema_version"):
            self.load("schema_version = 2\n[models]\n[instances]\n")
        with self.assertRaisesRegex(AssemblyConfigError, "Unknown field"):
            self.load(
                """
                schema_version = 1
                [models.part]
                source = "part.step"
                opacity = 0.5
                [instances]
                """
            )


if __name__ == "__main__":
    unittest.main()
