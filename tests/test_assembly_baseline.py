"""Opt-in regression test for the complete assembled model.

Run with::

    NB3_RUN_ASSEMBLY_BASELINE=1 uv run python -m unittest \
        discover -s tests -p test_assembly_baseline.py -v

The full assembly takes substantially longer to construct than the focused unit
tests, so normal test discovery records this test as skipped.
"""

from collections import Counter
from dataclasses import replace
import csv
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "nb3" / "scripts"
BASELINE = Path(__file__).with_name("data") / "assembly_baseline.csv"
sys.path.insert(0, str(SCRIPTS))

import assemble as A  # noqa: E402
from assembly_config import SubassemblyDefinition, load_assembly_config  # noqa: E402


def record(part):
    """Return the stable assembly metadata captured by the baseline fixture."""

    bounds = part.shape.BoundingBox()
    return (
        part.group,
        part.kind,
        *(round(value, 2) for value in (
            bounds.xmin,
            bounds.xmax,
            bounds.ymin,
            bounds.ymax,
            bounds.zmin,
            bounds.zmax,
        )),
    )


@unittest.skipUnless(
    os.environ.get("NB3_RUN_ASSEMBLY_BASELINE") == "1",
    "set NB3_RUN_ASSEMBLY_BASELINE=1 to construct the complete CAD assembly",
)
class AssemblyBaselineTests(unittest.TestCase):
    maxDiff = None

    def test_complete_assembly_matches_baseline(self):
        with BASELINE.open(newline="", encoding="utf-8") as stream:
            expected = {
                row["name"]: (
                    row["group"],
                    row["kind"],
                    *(float(row[key]) for key in (
                        "xmin", "xmax", "ymin", "ymax", "zmin", "zmax"
                    )),
                )
                for row in csv.DictReader(stream)
            }

        # The baseline holds every part, including the optional charger, which
        # assembly.toml leaves commented out; enable it here.
        config = load_assembly_config()
        config = replace(config, subassemblies={
            **config.subassemblies,
            "charger": SubassemblyDefinition("charger", (0.0, 0.0, 1.6), (0.0, 0.0, 0.0)),
        })
        parts = A.build_all(config)
        names = [part.name for part in parts]
        self.assertEqual(len(names), len(set(names)), "part names must be unique")
        self.assertEqual([part.name for part in parts if not part.shape.isValid()], [])

        actual = {part.name: record(part) for part in parts}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 191)
        self.assertEqual(
            Counter(part.kind for part in parts),
            {
                "board": 9,
                "socket": 15,
                "comp": 70,
                "standoff": 22,
                "screw": 45,
                "nut": 21,
                "acrylic": 9,
            },
        )


if __name__ == "__main__":
    unittest.main()
