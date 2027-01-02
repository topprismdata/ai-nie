#!/usr/bin/env python3
"""TDD tests for S2: shared/ui/ui_base_spec.json v2.0.0 B2B enterprise tokens."""
from __future__ import annotations
import json
import pathlib
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "kb/ontology"))
import build_heatmap_kg as bkg


def _cr(h1: str, h2: str) -> float:
    def lum(h: str) -> float:
        r, g, b = (bkg._srgb_to_lin(v) for v in bkg.hex_to_rgb(h))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    l1, l2 = lum(h1), lum(h2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


class TestUIBaseSpecV2(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((REPO / "shared/ui/ui_base_spec.json").read_text(encoding="utf-8"))
        self.l0 = json.loads((REPO / "kb/ontology/b2b_ui_ontology.json").read_text(encoding="utf-8"))

    def test_version_and_required_v2_groups(self):
        self.assertEqual(self.spec["version"], "2.0.0")
        toks = self.spec["tokens"]
        for group in ("shell", "density_modes", "data_table", "elevation", "states"):
            self.assertIn(group, toks, f"missing token group: {group}")

    def test_shell_tokens_match_l0_ontology_budget(self):
        sh = self.spec["tokens"]["shell"]
        bud = self.l0["shell_width_budget"]
        self.assertEqual(sh["sidebar_expanded_px"], bud["default_sidebar_expanded_px"])
        self.assertEqual(sh["sidebar_fixed_px"], bud["default_sidebar_fixed_px"])
        self.assertEqual(sh["sidebar_collapsed_px"], bud["default_sidebar_collapsed_px"])
        self.assertEqual(sh["right_drawer_px"], bud["default_right_drawer_px"])
        self.assertEqual(sh["min_canvas_px"], bud["min_canvas_px"])
        self.assertLessEqual(sh["sticky_filter_max_height_px"], 64)
        # z-index strictly increasing
        zi = sh["z_index"]
        self.assertLess(zi["canvas"], zi["dock"])
        self.assertLess(zi["dock"], zi["drawer"])
        self.assertLess(zi["drawer"], zi["nav"])
        self.assertLess(zi["nav"], zi["tooltip"])
        self.assertLess(zi["tooltip"], zi["modal"])

    def test_density_modes_are_multiple_of_4_and_ordered(self):
        dm = self.spec["tokens"]["density_modes"]
        self.assertEqual(set(dm.keys()), {"COMPACT", "STANDARD", "SPACIOUS"})
        for name, cfg in dm.items():
            for k in ("row_height_px", "card_pad_px", "gap_px", "control_height_px"):
                self.assertEqual(cfg[k] % 4, 0, f"{name}.{k}={cfg[k]} not multiple of 4")
        self.assertLess(dm["COMPACT"]["row_height_px"], dm["STANDARD"]["row_height_px"])
        self.assertLess(dm["STANDARD"]["card_pad_px"], dm["SPACIOUS"]["card_pad_px"])

    def test_data_table_and_state_tokens_pass_wcag_aa(self):
        dt = self.spec["tokens"]["data_table"]
        self.assertGreaterEqual(_cr(dt["header_text"], dt["header_bg"]), 4.5)
        self.assertEqual(dt["numeric_align"], "right")
        self.assertEqual(dt["numeric_font_variant"], "tabular-nums")

        st = self.spec["tokens"]["states"]
        self.assertTrue(st["lazy_unloaded"]["forbids_empty_copy"])
        for name in ("true_empty", "error", "permission_blocked", "stale_data_badge"):
            self.assertGreaterEqual(_cr(st[name]["fg"], st[name]["bg"]), 4.5, name)

    def test_elevation_restrains_blur_for_dense_tables(self):
        ev = self.spec["tokens"]["elevation"]
        self.assertTrue(ev["forbid_blur_in_dense_tables"])
        self.assertLessEqual(ev["backdrop_blur_max_px"], 16)


if __name__ == "__main__":
    unittest.main(verbosity=2)
