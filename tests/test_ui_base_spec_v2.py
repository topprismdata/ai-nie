#!/usr/bin/env python3
"""TDD + pstack interrogate/blast-radius hardened tests for ui_base_spec.json v2.1.0."""
from __future__ import annotations
import json
import pathlib
import re
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "kb/ontology"))
import build_heatmap_kg as bkg

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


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
        self.assertEqual(self.spec["version"], "2.1.0")
        self.assertIn("PENDING_EXTERNAL_BLIND_REVIEW", self.spec["review_status"])
        self.assertIn("token internal consistency is not token reasonableness", self.spec["gpt_ruling"])
        self.assertIn("v1.2.0", self.spec["gpt_ruling"])
        self.assertTrue(any("WCAG 2.2" in s["system"] for s in self.spec["sources"]))
        self.assertTrue(any("Untitled UI 500" in s["system"] and "red9" in s["system"] for s in self.spec["sources"]))
        self.assertFalse(any(s["system"] == "Radix Colors v3" for s in self.spec["sources"]))
        toks = self.spec["tokens"]
        for group in ("shell", "density_modes", "data_table", "elevation", "motion", "a11y", "states"):
            self.assertIn(group, toks, f"missing token group: {group}")
        vb_tokens = " ".join(v.get("token", "") for v in self.spec["verification_bindings"])
        for expected in ("shell.min_canvas_px", "density_modes", "data_table/states", "elevation.forbid_blur_in_dense_tables"):
            self.assertIn(expected, vb_tokens)

    def test_shell_and_layout_budget_reconciled(self):
        sh = self.spec["tokens"]["shell"]
        lay = self.spec["tokens"]["layout"]
        surf = self.spec["tokens"]["color"]["surface"]
        bud = self.l0["shell_width_budget"]
        self.assertEqual(sh["sidebar_expanded_px"], bud["default_sidebar_expanded_px"])
        self.assertEqual(sh["sidebar_fixed_px"], bud["default_sidebar_fixed_px"])
        self.assertEqual(sh["sidebar_collapsed_px"], bud["default_sidebar_collapsed_px"])
        self.assertEqual(sh["right_drawer_px"], bud["default_right_drawer_px"])
        self.assertEqual(lay["side_rail_min_width"], sh["right_drawer_px"])
        self.assertEqual(sh["min_canvas_px"], bud["min_canvas_px"])
        self.assertGreater(sh["top_bar_height_px"], 0)
        self.assertEqual(sh["top_bar_height_px"] % 4, 0)
        self.assertLessEqual(sh["top_bar_height_px"], 64)
        self.assertLessEqual(sh["sticky_filter_max_height_px"], 64)
        # Reconcile breakpoint math with BOTH fixed & expanded sidebars
        self.assertGreaterEqual(lay["breakpoints"]["two_col_above"] - sh["right_drawer_px"], sh["min_canvas_px"])
        self.assertGreaterEqual(lay["breakpoints"]["two_col_with_sidebar_above"] - sh["sidebar_expanded_px"] - sh["right_drawer_px"], sh["min_canvas_px"])
        zi = sh["z_index"]
        order = ["canvas", "sticky_filter", "dock", "drawer", "nav", "popover", "tooltip", "toast", "modal"]
        for a, b in zip(order, order[1:]):
            self.assertLess(zi[a], zi[b], (a, b))
        # Nav & breadcrumb contrast (incl. secondary text on #E8F1FB!)
        self.assertGreaterEqual(_cr(sh["nav_item_active_fg"], sh["nav_item_active_bg"]), 4.5)
        self.assertGreaterEqual(_cr(sh["nav_item_active_secondary_fg"], sh["nav_item_active_bg"]), 4.5)
        self.assertGreaterEqual(_cr(sh["nav_item_fg"], sh["nav_item_hover_bg"]), 4.5)
        self.assertGreaterEqual(_cr(sh["breadcrumb_fg"], surf), 4.5)
        self.assertGreaterEqual(_cr(sh["breadcrumb_active_fg"], surf), 4.5)

    def test_density_modes_grid_scale_target_and_monotonicity(self):
        dm = self.spec["tokens"]["density_modes"]
        scale = set(self.spec["tokens"]["typography"]["scale_px"])
        min_lh = self.spec["tokens"]["typography"]["body_min_line_height"]
        min_target = self.spec["tokens"]["a11y"]["target_size_min_px"]
        self.assertEqual(set(dm.keys()), {"COMPACT", "STANDARD", "SPACIOUS"})
        for name, cfg in dm.items():
            self.assertIn(cfg["body_px"], scale, f"{name}.body_px={cfg['body_px']} not in scale_px")
            self.assertGreaterEqual(cfg["line_height_px"] / cfg["body_px"], min_lh, name)
            self.assertGreaterEqual(cfg["control_height_px"], min_target, name)
            for k in ("row_height_px", "card_pad_px", "gap_px", "control_height_px"):
                self.assertEqual(cfg[k] % 4, 0, f"{name}.{k}={cfg[k]} not multiple of 4")
        for k in ("row_height_px", "card_pad_px", "gap_px", "body_px", "line_height_px", "control_height_px"):
            self.assertLess(dm["COMPACT"][k], dm["STANDARD"][k], k)
            self.assertLess(dm["STANDARD"][k], dm["SPACIOUS"][k], k)

    def test_data_table_states_distinctness_and_wcag_aa(self):
        dt = self.spec["tokens"]["data_table"]
        focus = self.spec["tokens"]["color"]["focus_outline"]
        min_target = self.spec["tokens"]["a11y"]["target_size_min_px"]
        warm_soft = self.spec["tokens"]["color"]["heatmap_palettes"]["brand_theme_warm_crimson"]["surface_soft"]
        for k in ("header_bg", "header_text", "row_border", "hover_bg", "selected_row_bg", "selected_row_text", "selected_row_secondary_text"):
            self.assertRegex(dt[k], HEX_RE, f"data_table.{k} invalid hex: {dt[k]}")
        self.assertNotEqual(dt["hover_bg"].upper(), dt["header_bg"].upper(), "hover_bg must differ from header_bg")
        self.assertGreaterEqual(dt["header_height_px"], min_target)
        self.assertEqual(dt["header_height_px"] % 4, 0)
        self.assertEqual(dt["cell_pad_x_px"] % 4, 0)
        self.assertGreaterEqual(_cr(dt["header_text"], dt["header_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["header_text"], dt["hover_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["selected_row_text"], dt["selected_row_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["selected_row_secondary_text"], dt["selected_row_bg"]), 4.5)
        self.assertGreaterEqual(_cr(dt["selected_row_secondary_text"], warm_soft), 4.5)
        self.assertGreaterEqual(_cr(focus, dt["header_bg"]), 3.0)
        self.assertEqual(dt["numeric_align"], "right")
        self.assertEqual(dt["numeric_font_variant"], "tabular-nums")
        # Hover vs selected row must be perceptually distinct (ΔE00 >= 3.0)
        hs_de = bkg.ciede2000(
            bkg.rgb_to_lab(bkg.hex_to_rgb(dt["hover_bg"])),
            bkg.rgb_to_lab(bkg.hex_to_rgb(dt["selected_row_bg"])),
        )
        self.assertGreaterEqual(hs_de, 3.0, f"hover/selected ΔE00={hs_de:.2f} < 3.0")
        self.assertIn(32, self.spec["tokens"]["typography"]["scale_px"])
        div_m = self.spec["tokens"]["color"]["heatmap_palettes"]["diverging_blue_crimson"]["verified_metrics"]
        self.assertEqual(div_m["cvd_model"], "Machado 2009 (severity=1.0)")
        self.assertEqual(div_m["recommended_basemap_hex"], "#E2E8F0")
        seq_pol = self.spec["tokens"]["color"]["heatmap_palettes"]["sequential_warm_uniform"]["semantic_polarity"]
        self.assertEqual(seq_pol["type"], "magnitude_only")
        self.assertTrue(seq_pol["forbid_default_for_ratio_health"])
        div_pol = self.spec["tokens"]["color"]["heatmap_palettes"]["diverging_blue_crimson"]["semantic_polarity"]
        self.assertEqual(div_pol["higher_is_healthy_hex"], "#1E4E8C")
        self.assertEqual(div_pol["lower_is_risk_hex"], "#8B1E2D")
        for hx in div_pol["bar_safe_stops"]:
            self.assertGreaterEqual(_cr(hx, "#F8FAFC"), 3.0, hx)
            self.assertGreaterEqual(_cr(hx, "#F1F5F9"), 3.0, hx)

        st = self.spec["tokens"]["states"]
        self.assertEqual(st["border_role"], "decorative_only_with_text_and_icon_except_border_control")
        self.assertNotIn("border", st["error"])
        self.assertEqual(st["error"]["border_subtle"], "#FECACA")
        self.assertEqual(st["error"]["border_control"], "#DC2626")
        self.assertGreaterEqual(_cr(st["error"]["border_control"], st["error"]["bg"]), 3.0)
        self.assertGreaterEqual(_cr(st["error"]["border_control"], "#FFFFFF"), 3.0)
        for icon_state in ("true_empty", "success", "warning", "error", "permission_blocked", "stale_data_badge"):
            self.assertTrue(st[icon_state].get("icon"), f"{icon_state} missing non-color icon marker")
        self.assertEqual(st["skeleton"]["reduced_motion"], "disable_shimmer_static_base")
        self.assertNotEqual(st["skeleton"]["base"].upper(), st["skeleton"]["highlight"].upper())
        self.assertTrue(st["lazy_unloaded"]["forbids_empty_copy"])
        seen_palettes = set()
        for name in ("true_empty", "success", "warning", "error", "permission_blocked", "stale_data_badge"):
            self.assertRegex(st[name]["fg"], HEX_RE, f"{name}.fg")
            self.assertRegex(st[name]["bg"], HEX_RE, f"{name}.bg")
            self.assertGreaterEqual(_cr(st[name]["fg"], st[name]["bg"]), 4.5, name)
            self.assertGreaterEqual(_cr(focus, st[name]["bg"]), 3.0, f"focus on {name}")
            sig = (st[name]["fg"].upper(), st[name]["bg"].upper())
            self.assertNotIn(sig, seen_palettes, f"duplicate state palette on {name}")
            seen_palettes.add(sig)

    def test_elevation_motion_and_a11y_rules(self):
        ev = self.spec["tokens"]["elevation"]
        self.assertTrue(ev["forbid_blur_in_dense_tables"])
        self.assertLessEqual(ev["backdrop_blur_max_px"], 12)
        for k in ("flat", "raised", "overlay"):
            self.assertNotIn("blur(", str(ev[k]).lower(), f"elevation.{k} must not use blur()")
        mot = self.spec["tokens"]["motion"]
        self.assertGreater(mot["duration_fast_ms"], 0)
        self.assertLess(mot["duration_fast_ms"], mot["duration_base_ms"])
        self.assertEqual(mot["reduced_motion"], "respect_prefers_reduced_motion")
        self.assertGreaterEqual(self.spec["tokens"]["a11y"]["target_size_min_px"], 24)
        self.assertTrue(self.spec["tokens"]["a11y"]["non_color_only_marker_required"])

    def test_pr_d_css_and_attn_gate_hardening(self):
        import tempfile
        css = (REPO / "shared/ui/b2b_app_shell.css").read_text(encoding="utf-8")
        self.assertIn("--ainie-err-bd-subtle: #FECACA", css)
        self.assertIn("--ainie-err-bd-ctrl: #DC2626", css)
        self.assertIn("var(--ainie-err-bd-subtle)", css)
        self.assertIn("var(--ainie-err-bd-ctrl)", css)
        self.assertIn("--ainie-tbl-sel-bg: #DCEBFC", css)
        self.assertIn("tbody tr:hover .ainie-tbl-secondary", css)
        self.assertNotIn("border: 1px solid #FECACA;", css)

        sys.path.insert(0, str(REPO / "shared/cli"))
        import ainie_attn_gate as gate
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "spoof.html"
            p.write_text(
                '/* html,body{overflow:hidden} */ <!-- <div id="main"></div> -->'
                '<script>const h = \'<div id="main"></div>\'; const s = "/*";</script>'
                '<noscript><div id="main"></div></noscript>'
                '<div data-id="main" data-class="conclusion-card" class="conclusion-card-2"></div>',
                encoding="utf-8",
            )
            self.assertFalse(gate.probe_template(p)["viewport_fixed_workbench"])
            self.assertFalse(gate.container_exists(p, "#main"))
            self.assertFalse(gate.container_exists(p, ".conclusion-card"))
            self.assertIsNone(gate.container_exists(p, "#"))

        # NaN / Inf / negative / float truncation / uppercase form bypasses fail closed
        base_facts = {
            "facts": {
                "attention_contract": {
                    "encoding": {"color_semantics": "state", "category_carrier": "label", "quantitative_charts": [{"id": "c1", "purpose": "precise_comparison", "form": "PIE"}]},
                    "fold": {"primary_task_container": "#main", "layout_strategy": "viewport_fixed_workbench", "min_viewport": {"width": float("nan"), "height": 720}},
                    "working_memory": {"simultaneous_unsupported_units": 4.9},
                }
            }
        }
        bad_spec = json.loads(json.dumps(self.spec))
        bad_spec["tokens"]["focus"]["outline_width_px"] = float("nan")
        rep = gate.evaluate_must_gates(base_facts, bad_spec, {"CAP-UIV-003", "CAP-UIV-004", "CAP-UIV-006", "CAP-UIV-007"})
        self.assertEqual(rep["verdict"], "REFUSE")
        failed_ids = {v["gate_id"] for v in rep["violations"]}
        self.assertIn("ATTN-M04-PRIMARY-TASK-IN-FOLD", failed_ids)
        self.assertIn("ATTN-M08-FOCUS-VISIBLE", failed_ids)
        self.assertIn("ATTN-M09-WORKING-MEMORY-LOAD", failed_ids)
        self.assertIn("ATTN-M11-QUANTITATIVE-ENCODING", failed_ids)

        # Verify diverging/sequential honest metrics (no mislabeled Viénot 1999)
        hp = self.spec["tokens"]["color"]["heatmap_palettes"]
        self.assertNotIn("cvd_vienot1999_min_deutan_E00", hp["sequential_warm_uniform"]["verified_metrics"])
        self.assertEqual(hp["sequential_warm_uniform"]["verified_metrics"]["gray_basemap_hex_used"], "#E9ECEF")
        self.assertEqual(hp["diverging_blue_crimson"]["verified_metrics"]["stop_c1_gray_basemap_delta_E00"], 24.09)
        self.assertEqual(hp["diverging_blue_crimson"]["verified_metrics"]["midpoint_gray_basemap_delta_E00"], 3.85)

        # Execute hasVisibleBoxShadow directly in Node against real CSS focus rings & invisible shadows
        import subprocess
        probe_uri = (REPO / "tests" / "attention_probes_src.js").as_uri()
        node_script = f"""
import {{ ATTENTION_PROBES_SRC }} from {json.dumps(probe_uri)};
const m = ATTENTION_PROBES_SRC.match(/const hasVisibleBoxShadow = function \\(raw\\) \\{{[\\s\\S]*?\\n    \\}};/);
if (!m) throw new Error("hasVisibleBoxShadow missing");
const fn = new Function(m[0] + "\\nreturn hasVisibleBoxShadow;")();
const cases = [
  ["0 0 0 3px #175CD3", true],
  ["0px 0px 0px 3px rgb(23, 92, 211)", true],
  ["0 0 0 3px rgba(23, 92, 211, 0.5)", true],
  ["0 0 0 3px #175CD3, 0 0 0 0 transparent", true],
  ["inset 0 0 0 2px #175CD3", true],
  ["rgb(23, 92, 211) 0px 0px 0px 3px", true],
  ["0 0 4px 0 #175CD3", true],
  ["0 0 0 0 #175CD3", false],
  ["0 0 0 3px transparent", false],
  ["0 0 0 3px rgba(0, 0, 0, 0)", false],
  ["0 0 0 2px rgb(23 92 211 / 0)", false],
  ["none", false],
];
const bad = cases.filter(([s, exp]) => fn(s) !== exp).map(([s, exp]) => ({{ s, got: fn(s), exp }}));
if (bad.length) {{ console.error(JSON.stringify(bad)); process.exit(1); }}
console.log("OK " + cases.length);
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", node_script], capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)

        # Dead ternary fixed & lowercase 'a' arc check present in attention_probes_src.js
        js = (REPO / "tests/attention_probes_src.js").read_text(encoding="utf-8")
        self.assertIn("declaredBad.length > 0 || (hasPrecise && arcs > 0)", js)
        self.assertIn("path[d*='A'], path[d*='a']", js)


if __name__ == "__main__":
    unittest.main(verbosity=2)
