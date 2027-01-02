#!/usr/bin/env python3
"""Unit tests for PR-1b: LayoutSnapshot/LayoutDiffReport schemas and ainie_layout_diff.py."""
from __future__ import annotations

import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))
import ainie_layout_diff as ald  # noqa: E402

BEFORE_FIXTURE = REPO / "tests" / "fixtures" / "layout_diff_synthetic_before.json"
AFTER_FIXTURE = REPO / "tests" / "fixtures" / "layout_diff_synthetic_after.json"


class TestLayoutDiffCore(unittest.TestCase):
    def setUp(self):
        self.before = json.loads(BEFORE_FIXTURE.read_text(encoding="utf-8"))
        self.after = json.loads(AFTER_FIXTURE.read_text(encoding="utf-8"))

    def test_fixtures_pass_schema_and_invariants(self):
        self.assertEqual(ald.validate_snapshot(self.before, "before"), [])
        self.assertEqual(ald.validate_snapshot(self.after, "after"), [])

    def test_compute_diff_happy_path_and_schema(self):
        annotations = [
            {
                "id": "A1",
                "title": "Move KPI strip to top-left",
                "problem": "Primary KPIs sit below the fold at y=860px.",
                "change": "Introduce top-left KPI strip above primary visual.",
                "impact": "Eliminates scrolling for headline metrics (hypothesis).",
                "law_refs": ["EMP-YANG-2025-DASHVISION"],
                "before_aoi_id": "aoi-kpi-old",
                "after_aoi_id": "aoi-kpi-new",
            }
        ]
        tasks = [
            {
                "task_id": "T1",
                "title": "Read headline KPI",
                "before_steps": ["Scroll down 240px", "Locate KPI card"],
                "after_steps": ["Read top-left KPI strip (0px scroll)"],
            }
        ]
        report = ald.compute_diff(
            self.before,
            self.after,
            before_ref=BEFORE_FIXTURE.name,
            after_ref=AFTER_FIXTURE.name,
            annotations=annotations,
            tasks=tasks,
        )
        self.assertEqual(ald.validate_diff_report(report), [])
        self.assertTrue(report["share_safe"])
        self.assertFalse(report["requires_internal_override"])
        self.assertEqual(len(report["cross_origin_gaps"]), 1)
        self.assertEqual(report["cross_origin_gaps"][0]["status"], "CROSS_ORIGIN_UNREACHABLE")

        t1a = {r["metric"]: r for r in report["tier_1a_deltas"]}
        self.assertEqual(t1a["sticky_bar_height_px"]["direction"], "IMPROVED")
        self.assertEqual(t1a["sticky_bar_height_px"]["delta"], -60.0)
        self.assertEqual(t1a["false_empty_count"]["direction"], "IMPROVED")
        self.assertEqual(t1a["contrast_violations"]["delta"], -5.0)
        self.assertEqual(t1a["iframe_depth"]["delta"], -2.0)
        self.assertEqual(t1a["canvas_count"]["direction"], "NEUTRAL")
        self.assertEqual(t1a["canvas_count"]["delta"], -4.0)
        self.assertEqual(t1a["svg_count"]["direction"], "NEUTRAL")
        self.assertEqual(t1a["svg_count"]["delta"], 2.0)

        t1b = {r["metric"]: r for r in report["tier_1b_deltas"]}
        self.assertEqual(t1b["primary_kpi_y_px"]["direction"], "IMPROVED")
        self.assertEqual(t1b["scroll_to_primary_px"]["delta"], -240.0)
        self.assertEqual(t1b["cross_view_distance_px"]["delta"], -1232.0)
        self.assertEqual(t1b["primary_views_in_fold"]["direction"], "IMPROVED")
        self.assertEqual(t1b["primary_views_in_fold"]["delta"], 2.0)

        self.assertEqual(report["geometry_checks"][0]["status"], "PASS")
        self.assertEqual(report["geometry_checks"][1]["status"], "PASS")
        self.assertEqual(report["tier_3_annotations"][0]["tier"], "TIER_3_CONCEPTUAL_HYPOTHESIS")
        self.assertFalse(report["tier_2_saliency_status"]["available"])

    def test_screenshot_only_refuses_fabricated_tier_1a(self):
        bad = copy.deepcopy(self.before)
        bad["source_kind"] = "SCREENSHOT_ONLY"
        # Leaves tier_1a_zero_contract populated -> must be rejected
        with self.assertRaises(ValueError):
            ald.compute_diff(bad, self.after)

        valid_shot = copy.deepcopy(self.before)
        valid_shot["source_kind"] = "SCREENSHOT_ONLY"
        valid_shot["tier_1a_zero_contract"] = None
        valid_shot["screenshot_ref"] = "assets/before.png"
        valid_shot["share_safe"] = False
        self.assertEqual(ald.validate_snapshot(valid_shot), [])
        report = ald.compute_diff(valid_shot, self.after)
        self.assertEqual(ald.validate_diff_report(report), [])
        self.assertTrue(report["requires_internal_override"])
        self.assertFalse(report["share_safe"])
        self.assertTrue(all(r["status"] == "NOT_APPLICABLE" for r in report["tier_1a_deltas"]))

    def test_missing_anchor_refuses_guessed_tier_1b(self):
        bad = copy.deepcopy(self.before)
        bad["tier_1b_anchored_dom"]["anchor_source"] = "NONE"
        with self.assertRaises(ValueError):
            ald.compute_diff(bad, self.after)

        clean = copy.deepcopy(self.before)
        clean["tier_1b_anchored_dom"] = {
            "anchor_source": "NONE",
            "metrics": {k: None for k in ald.TIER_1B_POLARITY},
        }
        report = ald.compute_diff(clean, self.after)
        self.assertTrue(all(r["status"] == "NOT_APPLICABLE" for r in report["tier_1b_deltas"]))

    def test_annotation_cannot_spoof_tier_1_or_tier_2(self):
        for fake_tier in ("TIER_1A_ZERO_CONTRACT", "TIER_1B_ANCHORED_DOM", "TIER_2_MODEL_SALIENCY"):
            with self.assertRaises(ValueError):
                ald.compute_diff(
                    self.before,
                    self.after,
                    annotations=[
                        {
                            "tier": fake_tier,
                            "id": "X1",
                            "title": "Spoof",
                            "problem": "p",
                            "change": "c",
                            "impact": "i",
                        }
                    ],
                )

    def test_rejects_data_uri_screenshot_and_saliency(self):
        bad = copy.deepcopy(self.before)
        bad["screenshot_ref"] = "data:image/png;base64,iVBORw0KGgo="
        self.assertTrue(any("scheme" in e or "data URI" in e for e in ald.validate_snapshot(bad)))

        bad_sal = copy.deepcopy(self.before)
        bad_sal["saliency_ref"] = {
            "tier": "TIER_2_MODEL_SALIENCY",
            "model_id": "test-umsi",
            "dataset_domain": "ui",
            "artifact_path": "data:image/png;base64,AAAA",
        }
        self.assertTrue(any("scheme" in e or "data URI" in e for e in ald.validate_snapshot(bad_sal)))

    def test_geometry_budget_tolerance(self):
        within = copy.deepcopy(self.after)
        within["geometry_budget"]["segments"][1]["px"] += 1.5  # diff = +1.5 <= 2.0
        report = ald.compute_diff(self.before, within)
        self.assertEqual(report["geometry_checks"][1]["status"], "PASS")
        self.assertEqual(report["geometry_checks"][1]["diff_px"], 1.5)

        over = copy.deepcopy(self.after)
        over["geometry_budget"]["segments"][1]["px"] += 5.0  # diff = +5.0 > 2.0
        report2 = ald.compute_diff(self.before, over)
        self.assertEqual(report2["geometry_checks"][1]["status"], "FAIL")

    def test_safe_inline_json_escapes_script_and_line_separators(self):
        s = ald._safe_inline_json({"x": "</script><img src=x>\u2028\u2029-->"})
        self.assertNotIn("</script>", s)
        self.assertNotIn(">", s)
        self.assertNotIn("\u2028", s)
        self.assertNotIn("\u2029", s)
        with self.assertRaises(ValueError):
            ald._safe_inline_json({"x": float("nan")})

    def test_rejects_path_traversal_and_unsafe_schemes(self):
        bad_paths = [
            "../../etc/passwd",
            "file:///etc/passwd",
            "https://evil.com/x.png",
            "//evil.com/x.png",
            "/abs/path.png",
            r"C:\Windows\System32\cmd.exe",
            "javascript:alert(1)",
            "assets/../../secret.png",
            "assets/a.png\x00.png",
            "assets/a.png?token=secret",
            "assets/a.png#frag",
            "   ",
            "",
        ]
        for p in bad_paths:
            snap = copy.deepcopy(self.before)
            snap["screenshot_ref"] = p
            self.assertTrue(ald.validate_snapshot(snap), f"screenshot_ref allowed: {p!r}")
            with self.assertRaises(ValueError, msg=f"compute_diff allowed: {p!r}"):
                ald.compute_diff(snap, self.after)

    def test_rejects_nan_inf_bool_and_non_bool_share_safe(self):
        bad_nan = copy.deepcopy(self.before)
        bad_nan["tier_1a_zero_contract"]["sticky_bar_height_px"] = float("nan")
        self.assertTrue(ald.validate_snapshot(bad_nan))
        with self.assertRaises(ValueError):
            ald.compute_diff(bad_nan, self.after)

        bad_bool = copy.deepcopy(self.before)
        bad_bool["tier_1a_zero_contract"]["sticky_bar_height_px"] = True
        with self.assertRaises(ValueError):
            ald.compute_diff(bad_bool, self.after)

        bad_share = copy.deepcopy(self.before)
        bad_share["share_safe"] = "false"
        with self.assertRaises(ValueError):
            ald.compute_diff(bad_share, self.after)

        bad_anchor = copy.deepcopy(self.before)
        bad_anchor["tier_1b_anchored_dom"]["anchor_source"] = "none"
        with self.assertRaises(ValueError):
            ald.compute_diff(bad_anchor, self.after)

    def test_rejects_duplicates_dangling_refs_and_unredacted_url(self):
        dup_aoi = copy.deepcopy(self.before)
        dup_aoi["aois"].append(copy.deepcopy(dup_aoi["aois"][0]))
        self.assertTrue(ald.validate_snapshot(dup_aoi))

        bad_url = copy.deepcopy(self.before)
        bad_url["sanitized_url"] = "https://bi.real.example/x?token=SECRET"
        self.assertTrue(ald.validate_snapshot(bad_url))

        with self.assertRaises(ValueError):
            ald.compute_diff(
                self.before, self.after,
                annotations=[{"id": "A1", "title": "t", "problem": "p", "change": "c", "impact": "i", "law_refs": "EMP-1"}],
            )
        with self.assertRaises(ValueError):
            ald.compute_diff(
                self.before, self.after,
                annotations=[{"id": "A1", "title": "t", "problem": "p", "change": "c", "impact": "i", "before_aoi_id": "aoi-kpi-new"}],
            )
        with self.assertRaises(ValueError):
            ald.compute_diff(
                self.before, self.after,
                annotations=[
                    {"id": "A1", "title": "t", "problem": "p", "change": "c", "impact": "i"},
                    {"id": "A1", "title": "t2", "problem": "p2", "change": "c2", "impact": "i2"},
                ],
            )
        with self.assertRaises(ValueError):
            ald.compute_diff(self.before, self.after, annotations={"not": "a list"})  # type: ignore[arg-type]

        # Long IDs must not collide after truncation
        b1 = copy.deepcopy(self.before)
        a1 = copy.deepcopy(self.after)
        a2 = copy.deepcopy(self.after)
        b1["snapshot_id"] = "a" * 40
        a1["snapshot_id"] = "b" * 40
        a2["snapshot_id"] = "b" * 39 + "c"
        r1 = ald.compute_diff(b1, a1)
        r2 = ald.compute_diff(b1, a2)
        self.assertNotEqual(r1["diff_id"], r2["diff_id"])
        self.assertLessEqual(len(r1["diff_id"]), 64)

        self.assertTrue(ald.validate_diff_report([]))

    def test_cli_handles_nan_and_dir_out_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "nan.json"
            bad.write_text(BEFORE_FIXTURE.read_text(encoding="utf-8").replace("96", "NaN", 1), encoding="utf-8")
            p = subprocess.run(
                [sys.executable, str(REPO / "shared" / "cli" / "ainie_layout_diff.py"), "diff", "--before", str(bad), "--after", str(AFTER_FIXTURE)],
                capture_output=True, text=True,
            )
            self.assertEqual(p.returncode, 1)
            self.assertNotIn("Traceback", p.stderr)

            p_dir = subprocess.run(
                [sys.executable, str(REPO / "shared" / "cli" / "ainie_layout_diff.py"), "diff", "--before", str(BEFORE_FIXTURE), "--after", str(AFTER_FIXTURE), "--out", td],
                capture_output=True, text=True,
            )
            self.assertEqual(p_dir.returncode, 1)
            self.assertNotIn("Traceback", p_dir.stderr)

    def test_cli_diff_and_validate_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "report.json"
            p1 = subprocess.run(
                [
                    sys.executable,
                    str(REPO / "shared" / "cli" / "ainie_layout_diff.py"),
                    "diff",
                    "--before", str(BEFORE_FIXTURE),
                    "--after", str(AFTER_FIXTURE),
                    "--out", str(out),
                ],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(p1.returncode, 0)
            p2 = subprocess.run(
                [
                    sys.executable,
                    str(REPO / "shared" / "cli" / "ainie_layout_diff.py"),
                    "validate",
                    "--kind", "diff",
                    "--input", str(out),
                ],
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(json.loads(p2.stdout)["verdict"], "PASS")

    def test_diff_command_runs_with_jsonschema_blocked(self):
        """Proves `diff` subcommand stays strictly Python stdlib only."""
        code = (
            "import sys; sys.modules['jsonschema'] = None; "
            f"sys.path.insert(0, {str(REPO / 'shared' / 'cli')!r}); "
            "import ainie_layout_diff as ald, json; "
            f"b=json.load(open({str(BEFORE_FIXTURE)!r})); a=json.load(open({str(AFTER_FIXTURE)!r})); "
            "r=ald.compute_diff(b, a); assert r['share_safe'] is True; print('STDLIB_OK')"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("STDLIB_OK", proc.stdout)

    def test_direction_consistency_warning_on_regressed_metric(self):
        b = copy.deepcopy(self.before)
        a = copy.deepcopy(self.after)
        b["tier_1b_anchored_dom"]["metrics"]["primary_kpi_y_px"] = 108.8
        a["tier_1b_anchored_dom"]["metrics"]["primary_kpi_y_px"] = 154.0
        b["tier_1a_zero_contract"]["nontext_contrast_violations"] = 3
        a["tier_1a_zero_contract"]["nontext_contrast_violations"] = 0
        b["tier_1a_zero_contract"]["small_target_count"] = 2
        a["tier_1a_zero_contract"]["small_target_count"] = 0
        anns = [{
            "id": "C2",
            "title": "KPI 条",
            "problem": "太低",
            "change": "重新排布",
            "impact": "实测 DOM：primary_kpi_y_px 上移且首屏零滚动",
        }]
        self.assertEqual(ald.validate_snapshot(b, "before"), [])
        self.assertEqual(ald.validate_snapshot(a, "after"), [])
        report = ald.compute_diff(b, a, annotations=anns)
        self.assertTrue(any("DIRECTION_WARNING" in lim and "primary_kpi_y_px" in lim for lim in report["limitations"]))
        # Negated honest caveat must NOT trigger false positive DIRECTION_WARNING
        neg_anns = [{
            "id": "C2",
            "title": "KPI 条",
            "problem": "太低",
            "change": "重新排布",
            "impact": "实测 DOM：primary_kpi_y_px 没有上移（+45.2px 取舍）",
        }]
        neg_report = ald.compute_diff(b, a, annotations=neg_anns)
        self.assertFalse(any("DIRECTION_WARNING" in lim for lim in neg_report["limitations"]))
        self.assertEqual(ald.validate_diff_report(report), [])
        t1a = {r["metric"]: r for r in report["tier_1a_deltas"]}
        self.assertEqual(t1a["nontext_contrast_violations"]["direction"], "IMPROVED")
        self.assertEqual(t1a["small_target_count"]["direction"], "IMPROVED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
