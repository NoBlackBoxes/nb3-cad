"""Tests for the loading step shared by every command."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "nb3" / "scripts"))

import assemble  # noqa: E402
from assembly_config import AssemblyConfigError  # noqa: E402
from layout import LayoutError  # noqa: E402


class LoadAssemblyTests(unittest.TestCase):
    def test_assembly_mistake_stops_with_a_short_message(self):
        with patch.object(
            assemble, "load_assembly_config", side_effect=AssemblyConfigError("bad block")
        ), self.assertRaisesRegex(SystemExit, "Assembly configuration error: bad block"):
            assemble.load_assembly()

    def test_layout_mistake_stops_with_a_short_message(self):
        with patch.object(assemble, "build_all", return_value=[]), patch.object(
            assemble, "load_named_layout", side_effect=LayoutError("bad offset")
        ), self.assertRaisesRegex(SystemExit, "Layout error: bad offset"):
            assemble.load_assembly()


if __name__ == "__main__":
    unittest.main()
