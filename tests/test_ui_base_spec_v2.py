#!/usr/bin/env python3
"""TDD + adversarial red-team tests for S2: ui_base_spec.json v2.0.0 tokens."""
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

    def test_version_groups_and_governance(self):
        self.assertEqual(self.spec["version"], "2.0.0")
        self.assertIn("PENDING_EXTERNAL_BLIND_REVIEW", self.spec["review_status"])
        self.assertTrue(any("WCAG 2.2" in s["system"] for s in self.spec["sources"]))
        toks = self.spec["tokens"]
        for group in ("shell", "density_modes", "data_table", "elevation", "motion", "a11y", "states"):
            self.assertIn(group, toks, f"missing token group: {group}")
        vb_tokens = " ".join(v.get("token", "") for v in self.spec["verification_bindings"])
        for expected in ("shell.min_canvas_px", "density_modes", "data_table/states", "elevation.forbid_blur_in_dense_tables"):
            self.assertIn(expected, vb_tokens)

    def test_shell_and_layout_budget_reconciled(self):
        sh = self.spec["tokens"]["shell"]
        lay = self.spec["tokens"]["layout"]
        bud = self.l0["shell_width_budget"]
        self.assertEqual(sh["sidebar_expanded_px"], bud["default_sidebar_expanded_px"])
        self.assertEqual(sh["sidebar_fixed_px"], bud["default_sidebar_fixed_px"])
        self.assertEqual(sh["sidebar_collapsed_px"], bud["default_sidebar_collapsed_px"])
        self.assertEqual(sh["right_drawer_px"], bud["default_right_drawer_px"])
        self.assertEqual(lay["side_rail_min_width"], sh["right_drawer_px"])
        self.assertEqual(sh["min_canvas_px"], bud["min_canvas_px"])
        self.assertEqual(sh["top_bar_height_px"] % 4, 0)
        self.assertLessEqual(sh["top_bar_height_px"], 64)
        self.assertLessEqual(sh["sticky_filter_max_height_px"], 64)
        # Reconcile breakpoint math with min_canvas_px
        self.assertGreaterEqual(lay["breakpoints"]["two_col_above"] - sh["right_drawer_px"], sh["min_canvas_px"])
        self.assertGreaterEqual(lay["breakpoints"]["two_col_with_sidebar_above"] - sh["sidebar_fixed_px"] - sh["right_drawer_px"], sh["min_canvas_px"])
        # z-index strictly increasing
        zi = sh["z_index"]
        order = ["canvas", "sticky_filter", "dock", "drawer", "nav", "popover", "tooltip", "toast", "modal"]
        for a, b in zip(order, order[1:]):
            self.assertLess(zi[a], zi[b], (a, b))
        # Nav active contrast
        self.assertGreaterEqual(_cr(sh["nav_item_active_fg"], sh["nav_item_active_bg"]), 4.5)
        self.assertGreaterEqual(_cr(sh["nav_item_fg"], sh["nav_item_hover_bg"]), 4.5)
        self.assertGreaterEqual(_cr(sh["breadcrumb_fg"], self.spec["tokens"]["color"]["surface"]), 4.5)

    def test_density_modes_grid_scale_and_monotonicity(self):
        dm = self.spec["tokens"]["density_modes"]
        scale = set(self.spec["tokens"]["typography"]["scale_px"])
        min_lh = self.spec["tokens"]["typography"]["body_min_line_height"]
        self.assertEqual(set(dm.keys()), {"COMPACT", "STANDARD", "SPACIOUS"})
        for name, cfg in dm.items():
            self.assertIn(cfg["body_px"], scale, f"{name}.body_px={cfg['body_px']} not in scale_px")
            self.assertGreaterEqual(cfg["line_height_px"] / cfg["body_px"], min_lh, name)
            for k in ("row_height_px", "card_pad_px", "gap_px", "control_height_px"):
                self.assertEqual(cfg[k] % 4, 0, f"{name}.{k}={cfg[k]} not multiple of 4")
        for k in ("row_height_px", "card_pad_px", "gap_px", "body_px", "line_height_px", "control_height_px"):
            self.assertLess(dm["COMPACT"][k], dm["STANDARD"][k], k)
            self.assertLess(dm["STANDARD"][k], dm["SPACIOUS"][k], k)

    def test_data_table_states_and_focus_contrast_wcag_aa(self):
        dt = self.spec["tokens"]["data_table"]
        focus = self.spec["tokens"]["color"]["focus_outline"]
        self.assertEqual(dt["header_height_px"] % 4, 0)
        self.assertEqual(dt["cell_pad_x_px"] % 4, 0)
        self.assertGreaterEqual(_cr(dt["header_text"], dt["header_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["header_text"], dt["hover_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["selected_row_text"], dt["selected_row_bg"]), 4.5)
        self.assertGreaterEqual(_cr(focus, dt["header_bg"]), 3.0)
        self.assertEqual(dt["numeric_align"], "right")
        self.assertEqual(dt["numeric_font_variant"], "tabular-nums")

        st = self.spec["tokens"]["states"]
        self.assertEqual(st["border_role"], "decorative_only_with_text_and_icon")
        self.assertEqual(st["skeleton"]["reduced_motion"], "disable_shimmer_static_base")
        self.assertTrue(st["lazy_unloaded"]["forbids_empty_copy"])
        for name in ("true_empty", "success", "warning", "error", "permission_blocked", "stale_data_badge"):
            self.assertGreaterEqual(_cr(st[name]["fg"], st[name]["bg"]), 4.5, name)
            self.assertGreaterEqual(_cr(focus, st[name]["bg"]), 3.0, f"focus on {name}")

    def test_elevation_motion_and_a11y_rules(self):
        ev = self.spec["tokens"]["elevation"]
        self.assertTrue(ev["forbid_blur_in_dense_tables"])
        self.assertLessEqual(ev["backdrop_blur_max_px"], 16)
        self.assertEqual(self.spec["tokens"]["motion"]["reduced_motion"], "respect_prefers_reduced_motion")
        self.assertGreaterEqual(self.spec["tokens"]["a11y"]["target_size_min_px"], 24)
        self.assertTrue(self.spec["tokens"]["a11y"]["non_color_only_marker_required"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
