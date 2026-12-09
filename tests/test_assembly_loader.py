"""Tests for importing and placing declarative STEP instances."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

import cadquery as cq
from cadquery import Vector


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "nb3" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from assembly_config import load_assembly_config  # noqa: E402
from assembly_loader import build_configured_parts  # noqa: E402


class AssemblyLoaderTests(unittest.TestCase):
    def configured_parts(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        cq.exporters.export(
            cq.Solid.makeBox(1, 2, 3, Vector()), str(root / "box.step")
        )
        config_path = root / "assembly.toml"
        config_path.write_text(
            textwrap.dedent(
                """
                schema_version = 1

                [models.box]
                source = "box.step"
                scale = 2
                rotation = [0, 0, 90]
                translation = [10, 0, 0]

                [instances.first]
                model = "box"
                group = "test"
                kind = "comp"
                position = [0, 5, 0]
                rotation = [180, 0, 0]

                [instances.second]
                model = "box"
                group = "test"
                position = [20, 0, 0]
                """
            ),
            encoding="utf-8",
        )
        return load_assembly_config(config_path)

    def test_normalization_then_instance_transform_matches_coordinate_contract(self):
        first = build_configured_parts(self.configured_parts())[0]
        bounds = first.shape.BoundingBox()

        self.assertEqual(first.name, "first")
        self.assertEqual(first.group, "test")
        self.assertEqual(first.kind, "comp")
        self.assertAlmostEqual(bounds.xmin, 6.0)
        self.assertAlmostEqual(bounds.xmax, 10.0)
        self.assertAlmostEqual(bounds.ymin, 3.0)
        self.assertAlmostEqual(bounds.ymax, 5.0)
        self.assertAlmostEqual(bounds.zmin, -6.0)
        self.assertAlmostEqual(bounds.zmax, 0.0)

    def test_reused_model_is_imported_once(self):
        config = self.configured_parts()
        original_import = cq.importers.importStep
        with patch(
            "assembly_loader.cq.importers.importStep", wraps=original_import
        ) as importer:
            parts = build_configured_parts(config)

        self.assertEqual([part.name for part in parts], ["first", "second"])
        self.assertEqual(importer.call_count, 1)

    def test_instance_can_use_a_parent_subassembly_transform(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        cq.exporters.export(
            cq.Solid.makeBox(1, 2, 3, Vector()), str(root / "box.step")
        )
        config_path = root / "assembly.toml"
        config_path.write_text(
            textwrap.dedent(
                """
                schema_version = 1
                [models.box]
                source = "box.step"
                [subassemblies.parent]
                position = [10, 20, 30]
                rotation = [0, 0, 90]
                [instances.box]
                model = "box"
                subassembly = "parent"
                group = "test"
                position = [5, 0, 0]
                """
            ),
            encoding="utf-8",
        )

        part = build_configured_parts(load_assembly_config(config_path))[0]
        bounds = part.shape.BoundingBox()
        self.assertAlmostEqual(bounds.xmin, 8.0)
        self.assertAlmostEqual(bounds.xmax, 10.0)
        self.assertAlmostEqual(bounds.ymin, 25.0)
        self.assertAlmostEqual(bounds.ymax, 26.0)
        self.assertAlmostEqual(bounds.zmin, 30.0)
        self.assertAlmostEqual(bounds.zmax, 33.0)


if __name__ == "__main__":
    unittest.main()
