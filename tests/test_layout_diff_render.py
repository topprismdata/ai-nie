#!/usr/bin/env python3
"""Tests for PR-1c: render-html (wireframe/orca-inline/bundle) and layout_snapshot_probe_src.js."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))
import ainie_layout_diff as ald  # noqa: E402

BEFORE_FIXTURE = REPO / "tests" / "fixtures" / "layout_diff_synthetic_before.json"
AFTER_FIXTURE = REPO / "tests" / "fixtures" / "layout_diff_synthetic_after.json"
PROBE_FILE = REPO / "tests" / "layout_snapshot_probe_src.js"


class TestRenderHtmlModes(unittest.TestCase):
    def setUp(self):
        self.before = json.loads(BEFORE_FIXTURE.read_text(encoding="utf-8"))
        self.after = json.loads(AFTER_FIXTURE.read_text(encoding="utf-8"))
        self.xss_ann = [
            {
                "id": "A1",
                "title": "SENTINEL</script><img src=x onerror=alert(1)>\u2028\u2029",
                "problem": "p<b>x</b>",
                "change": "c",
                "impact": "i",
            }
        ]

    def test_wireframe_mode_zero_bitmaps_xss_safe_under_512kb(self):
        report = ald.compute_diff(self.before, self.after, annotations=self.xss_ann)
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "wf.html"
            ald.render_html(report, self.before, self.after, mode="wireframe", out_path=out)
            html = out.read_text(encoding="utf-8")
            self.assertLess(len(html.encode("utf-8")), 512 * 1024)
            self.assertNotIn("<img ", html)
            self.assertNotIn("data:image", html)
            self.assertNotIn(".innerHTML", html)
            self.assertNotIn("<img src=x", html)
            self.assertNotIn("\u2028", html)
            self.assertNotIn("\u2029", html)
            self.assertIn("SENTINEL", html)
            self.assertEqual(len(re.findall(r"</script>", html, re.I)), 2)  # json block + runtime block

    def test_orca_inline_has_zero_script_tags(self):
        report = ald.compute_diff(self.before, self.after, annotations=self.xss_ann)
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "orca.html"
            ald.render_html(report, self.before, self.after, mode="orca-inline", out_path=out)
            html = out.read_text(encoding="utf-8")
            self.assertLess(len(html.encode("utf-8")), 512 * 1024)
            self.assertNotIn("<script", html.lower())
            self.assertNotIn("<img src=x", html)
            self.assertNotIn("data:image", html)

    def test_bundle_refuses_unredacted_bitmap_without_override(self):
        b = copy.deepcopy(self.before)
        b["screenshot_ref"] = "before.png"
        b["share_safe"] = False
        report = ald.compute_diff(b, self.after)
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            (tdir / "before.png").write_bytes(b"\x89PNG\r\n\x1a\nFAKE")
            with self.assertRaises(ValueError):
                ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / "out", assets_root=tdir)
            idx = ald.render_html(
                report, b, self.after,
                mode="bundle", out_path=tdir / "out",
                assets_root=tdir, allow_unredacted_internal=True,
            )
            html = idx.read_text(encoding="utf-8")
            self.assertIn("内部评审专用（未脱敏截图）", html)
            self.assertIn('src="assets/before.png"', html)
            self.assertNotIn("data:image", html)
            self.assertTrue((tdir / "out" / "assets" / "before.png").exists())
            self.assertTrue((tdir / "out" / "report.json").exists())

    def test_bundle_rejects_symlink_asset(self):
        b = copy.deepcopy(self.before)
        b["screenshot_ref"] = "link.png"
        b["share_safe"] = True
        report = ald.compute_diff(b, self.after)
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            real = tdir / "real.png"
            real.write_bytes(b"\x89PNG\r\n\x1a\n")
            os.symlink(real, tdir / "link.png")
            with self.assertRaises(ValueError):
                ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / "out", assets_root=tdir)

    def test_bundle_rejects_bad_ext_and_bad_magic(self):
        cases = [
            ("evil.html", b"<html><script>alert(1)</script></html>"),
            ("evil.svg", b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"),
            ("noext", b"\x89PNG\r\n\x1a\n"),
            ("spoof.png", b"<html>not a png</html>"),
            ("spoof.jpg", b"\x89PNG\r\n\x1a\n"),
        ]
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            for name, payload in cases:
                with self.subTest(name=name):
                    (tdir / name).write_bytes(payload)
                    b = copy.deepcopy(self.before)
                    b["screenshot_ref"] = name
                    b["share_safe"] = True
                    report = ald.compute_diff(b, self.after)
                    with self.assertRaises(ValueError):
                        ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / f"out-{name}", assets_root=tdir)

    def test_bundle_accepts_valid_png_gif_jpg_webp(self):
        cases = [
            ("ok.png", b"\x89PNG\r\n\x1a\n1234"),
            ("ok.jpg", b"\xff\xd8\xff\xe01234"),
            ("ok.gif", b"GIF89a1234"),
            ("ok.webp", b"RIFF\x00\x00\x00\x00WEBP"),
        ]
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            for name, payload in cases:
                with self.subTest(name=name):
                    (tdir / name).write_bytes(payload)
                    b = copy.deepcopy(self.before)
                    b["screenshot_ref"] = name
                    b["share_safe"] = True
                    report = ald.compute_diff(b, self.after)
                    idx = ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / f"out-{name}", assets_root=tdir)
                    self.assertTrue(idx.exists())

    def test_bundle_rejects_parent_dir_symlink_and_dest_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            real_dir = tdir / "real_dir"
            real_dir.mkdir()
            (real_dir / "before.png").write_bytes(b"\x89PNG\r\n\x1a\nOK")
            os.symlink(real_dir, tdir / "sym_dir")
            b = copy.deepcopy(self.before)
            b["screenshot_ref"] = "sym_dir/before.png"
            b["share_safe"] = True
            report = ald.compute_diff(b, self.after)
            with self.assertRaises(ValueError):
                ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / "out1", assets_root=tdir)

            # Destination symlink must NOT be overwritten
            (tdir / "src.png").write_bytes(b"\x89PNG\r\n\x1a\nNEW")
            victim = tdir / "victim.png"
            victim.write_bytes(b"KEEP_ME")
            out2 = tdir / "out2"
            (out2 / "assets").mkdir(parents=True)
            os.symlink(victim, out2 / "assets" / "before.png")
            b2 = copy.deepcopy(self.before)
            b2["screenshot_ref"] = "src.png"
            b2["share_safe"] = True
            r2 = ald.compute_diff(b2, self.after)
            with self.assertRaises(ValueError):
                ald.render_html(r2, b2, self.after, mode="bundle", out_path=out2, assets_root=tdir)
            self.assertEqual(victim.read_bytes(), b"KEEP_ME")

            # Destination bundle root as symlink rejected
            sym_out = tdir / "sym_out"
            os.symlink(real_dir, sym_out)
            with self.assertRaises(ValueError):
                ald.render_html(r2, b2, self.after, mode="bundle", out_path=sym_out, assets_root=tdir)

    def test_bundle_rejects_file_as_out_dir(self):
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            f = tdir / "existing.txt"
            f.write_text("hi", encoding="utf-8")
            report = ald.compute_diff(self.before, self.after)
            with self.assertRaises(ValueError):
                ald.render_html(report, self.before, self.after, mode="bundle", out_path=f, assets_root=tdir)

    def test_spoofed_report_share_safe_is_rechecked(self):
        b = copy.deepcopy(self.before)
        b["screenshot_ref"] = "before.png"
        b["share_safe"] = False
        report = ald.compute_diff(b, self.after)
        report["share_safe"] = True  # spoofed!
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            (tdir / "before.png").write_bytes(b"\x89PNG\r\n\x1a\nOK")
            with self.assertRaises(ValueError):
                ald.render_html(report, b, self.after, mode="bundle", out_path=tdir / "out", assets_root=tdir)
            idx = ald.render_html(
                report, b, self.after,
                mode="bundle", out_path=tdir / "out",
                assets_root=tdir, allow_unredacted_internal=True,
            )
            html = idx.read_text(encoding="utf-8")
            self.assertIn("内部评审专用（未脱敏截图）", html)
            self.assertIn('"effective_share_safe": false', html)

    def test_orca_inline_rejects_screenshot_ref(self):
        b = copy.deepcopy(self.before)
        b["screenshot_ref"] = "before.png"
        b["share_safe"] = True
        report = ald.compute_diff(b, self.after)
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            (tdir / "before.png").write_bytes(b"\x89PNG\r\n\x1a\nOK")
            with self.assertRaises(ValueError):
                ald.render_html(report, b, self.after, mode="orca-inline", out_path=tdir / "orca.html", assets_root=tdir)

    def test_svg_truncates_before_escaping_and_strips_line_separators(self):
        b = copy.deepcopy(self.before)
        b["label"] = "Before\u2028Line\u2029End"
        b["aois"][0]["label"] = "A" * 25 + "<script>"
        a = copy.deepcopy(self.after)
        a["label"] = "After\u2028\u2029"
        report = ald.compute_diff(b, a)
        report["limitations"].append("lim\u2028\u2029")
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "wf.html"
            ald.render_html(report, b, a, mode="wireframe", out_path=out)
            html = out.read_text(encoding="utf-8")
            self.assertNotIn("\u2028", html)
            self.assertNotIn("\u2029", html)
            # First 28 chars of "A"*25 + "<script>" is "A"*25 + "<sc" -> escaped "&lt;sc", never truncated "&l"
            self.assertIn("A" * 25 + "&lt;sc</text>", html)
            self.assertNotIn("&lt</text>", html)
            self.assertNotIn("&l</text>", html)

            out_orca = pathlib.Path(td) / "orca.html"
            ald.render_html(report, b, a, mode="orca-inline", out_path=out_orca)
            o_html = out_orca.read_text(encoding="utf-8")
            self.assertNotIn("\u2028", o_html)
            self.assertNotIn("\u2029", o_html)

    def test_pr_a_responsive_wireframe_pins_and_baseline_kind(self):
        b = copy.deepcopy(self.before)
        a = copy.deepcopy(self.after)
        b["aois"][0]["bbox"]["w"] = 56  # narrow sidebar: must suppress horizontal text overflow
        b["aois"][0]["label"] = "Flat 7-Item Sidebar"
        anns = [{
            "id": "A1",
            "title": "Narrow sidebar",
            "problem": "clips text",
            "change": "fold into drawer",
            "impact": "clean canvas",
            "before_aoi_id": b["aois"][0]["aoi_id"],
            "after_aoi_id": a["aois"][0]["aoi_id"],
        }]
        report = ald.compute_diff(b, a, annotations=anns, baseline_kind="LIVE_SYSTEM")
        self.assertEqual(report["baseline_kind"], "LIVE_SYSTEM")
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "wf.html"
            ald.render_html(report, b, a, mode="wireframe", out_path=out)
            html = out.read_text(encoding="utf-8")
            self.assertNotIn("max-width:420px", html)
            self.assertIn("<title>Flat 7-Item Sidebar</title>", html)
            self.assertNotIn(">Flat 7-Item Sidebar</text>", html)
            self.assertIn("基准=线上现有系统", html)
            self.assertIn('class="wf-pin"', html)
            self.assertIn('id="note-before"', html)
            self.assertIn('aria-pressed="true"', html)
        with self.assertRaises(ValueError):
            ald.compute_diff(b, a, baseline_kind="INVALID")


class TestLayoutSnapshotProbe(unittest.TestCase):
    def test_no_bare_backtick_or_interpolation(self):
        raw = PROBE_FILE.read_text(encoding="utf-8")
        body = raw.split("export const LAYOUT_SNAPSHOT_PROBE_SRC = `", 1)[1].rsplit("`;", 1)[0]
        self.assertNotIn("`", body)
        self.assertNotIn("${", body)

    def test_probe_zero_contract_and_data_attr_modes(self):
        js = f"""
import {{ LAYOUT_SNAPSHOT_PROBE_SRC }} from {json.dumps(PROBE_FILE.as_uri())};
function makeEl(attrs, rect, text) {{
  return {{
    textContent: text || "",
    children: [],
    parentElement: null,
    getAttribute: (k) => attrs[k] || null,
    getBoundingClientRect: () => rect,
  }};
}}
function makeWin(qsaMap, innerText, frames) {{
  const doc = {{
    documentElement: {{ scrollWidth: 1280, scrollHeight: 720, clientWidth: 1265 }},
    scrollingElement: {{ scrollWidth: 1280, scrollHeight: 720 }},
    body: {{ innerText: innerText || "" }},
    styleSheets: [],
    querySelector: () => null,
    querySelectorAll: (sel) => sel === "iframe" ? (frames || []) : (qsaMap[sel] || []),
  }};
  return {{
    innerWidth: 1280,
    innerHeight: 720,
    scrollY: 0,
    devicePixelRatio: 1,
    location: {{ href: "https://internal.corp.example/app?token=SECRET123#sid=S1" }},
    document: doc,
    getComputedStyle: () => ({{
      color: "rgb(20, 20, 20)",
      backgroundColor: "rgb(255, 255, 255)",
      backgroundImage: "none",
      fontSize: "14px",
      fontWeight: "400",
      position: "static",
    }}),
  }};
}}
// 1. Zero-contract with cross-origin iframe and zero-width empty bypass
const xWin = {{ get document() {{ throw new Error("cross-origin"); }} }};
globalThis.window = makeWin({{}}, "暂\\u200b无数据  本月无数据异常", [{{ contentWindow: xWin }}]);
globalThis.document = globalThis.window.document;
const snap1 = eval(LAYOUT_SNAPSHOT_PROBE_SRC);

// 2. Explicit data-ainie-aoi attributes
const kpiEl = makeEl({{ "data-ainie-aoi": "PRIMARY_KPI", "data-ainie-aoi-id": "kpi-1", "data-ainie-aoi-label": "Headline" }}, {{ left: 16, top: 80, width: 1200, height: 50 }});
const mapEl = makeEl({{ "data-ainie-aoi": "PRIMARY_VISUAL", "data-ainie-aoi-id": "map-1" }}, {{ left: 16, top: 140, width: 640, height: 500 }});
const barEl = makeEl({{ "data-ainie-aoi": "COMPANION_VIEW", "data-ainie-aoi-id": "bar-1" }}, {{ left: 668, top: 140, width: 540, height: 500 }});
globalThis.window = makeWin({{ "[data-ainie-aoi]": [kpiEl, mapEl, barEl] }}, "", []);
globalThis.document = globalThis.window.document;
const snap2 = eval(LAYOUT_SNAPSHOT_PROBE_SRC);

console.log(JSON.stringify({{ snap1, snap2 }}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        s1, s2 = data["snap1"], data["snap2"]

        # Both snapshots must pass LayoutSnapshot Draft 2020-12 schema!
        self.assertEqual(ald.validate_snapshot(s1, "snap1"), [])
        self.assertEqual(ald.validate_snapshot(s2, "snap2"), [])

        dumped = json.dumps(data)
        self.assertNotIn("SECRET123", dumped)
        self.assertNotIn("internal.corp.example", dumped)

        # s1: zero-contract -> NONE, all tier_1b null, cross-origin recorded, zero-width empty caught
        self.assertEqual(s1["tier_1b_anchored_dom"]["anchor_source"], "NONE")
        self.assertTrue(all(v is None for v in s1["tier_1b_anchored_dom"]["metrics"].values()))
        self.assertEqual(s1["tier_1a_zero_contract"]["false_empty_count"], 1)
        self.assertEqual(s1["inaccessible_frames"][0]["status"], "CROSS_ORIGIN_UNREACHABLE")

        # s2: DATA_ATTR -> exact measured distances
        self.assertEqual(s2["tier_1b_anchored_dom"]["anchor_source"], "DATA_ATTR")
        m = s2["tier_1b_anchored_dom"]["metrics"]
        self.assertEqual(m["primary_kpi_y_px"], 80)
        self.assertEqual(m["scroll_to_primary_px"], 0)
        self.assertEqual(m["cross_view_distance_px"], 12)
        self.assertEqual(m["primary_views_in_fold"], 3)

    def test_probe_edge_cases_url_redaction_dup_ids_fixed_pos(self):
        js = f"""
import {{ LAYOUT_SNAPSHOT_PROBE_SRC }} from {json.dumps(PROBE_FILE.as_uri())};
function makeEl(attrs, rect, pos) {{
  return {{
    textContent: "",
    children: [],
    parentElement: null,
    _pos: pos || "static",
    getAttribute: (k) => attrs[k] || null,
    getBoundingClientRect: () => rect,
  }};
}}
function runCase(href, innerText, scrollY, aois, aoiMap) {{
  const doc = {{
    documentElement: {{ scrollWidth: 1280, scrollHeight: 2000, clientWidth: 1265 }},
    scrollingElement: {{ scrollWidth: 1280, scrollHeight: 2000 }},
    body: {{ innerText: innerText || "" }},
    styleSheets: [],
    querySelector: (sel) => {{
      if (sel === "[invalid") throw new SyntaxError("bad selector");
      return aoiMap && aoiMap[sel] ? aoiMap[sel] : null;
    }},
    querySelectorAll: (sel) => sel === "[data-ainie-aoi]" ? (aois || []) : [],
  }};
  globalThis.window = {{
    innerWidth: 1280,
    innerHeight: 720,
    scrollY: scrollY || 0,
    devicePixelRatio: 1,
    location: {{ href }},
    document: doc,
    __AINIE_AOI_MAP__: aoiMap ? Object.keys(aoiMap).map((k) => ({{ selector: k, aoi_id: "x", role: "PRIMARY_KPI" }})) : undefined,
    getComputedStyle: (el) => ({{
      color: "rgb(20, 20, 20)",
      backgroundColor: "rgb(255, 255, 255)",
      backgroundImage: "none",
      fontSize: "14px",
      fontWeight: "400",
      position: (el && el._pos) || "static",
    }}),
  }};
  globalThis.document = doc;
  return eval(LAYOUT_SNAPSHOT_PROBE_SRC);
}}
const dupId = "a".repeat(64);
const out = {{
  fileUrl: runCase("file:///tmp/demo/secret.html", ""),
  jsUrl: runCase("javascript:alert(1)", ""),
  blobUrl: runCase("blob:https://internal.corp.example/12345", ""),
  blobFileUrl: runCase("blob:file:///etc/passwd", ""),
  pathToken: runCase("https://internal.corp.example/app/token=SECRET999/has space\\u0007here", ""),
  zwConsec: runCase("https://localhost:3000/app", "no\\u200b\\u200bdata"),
  dupIds: runCase("https://localhost:3000/app", "", 0, [
    makeEl({{ "data-ainie-aoi": "PRIMARY_KPI", "data-ainie-aoi-id": dupId }}, {{ left: 0, top: 0, width: 100, height: 40 }}),
    makeEl({{ "data-ainie-aoi": "PRIMARY_VISUAL", "data-ainie-aoi-id": dupId }}, {{ left: 0, top: 50, width: 100, height: 40 }}),
    makeEl({{ "data-ainie-aoi": "COMPANION_VIEW", "data-ainie-aoi-id": dupId }}, {{ left: 0, top: 100, width: 100, height: 40 }}),
  ]),
  fixedScrolled: runCase("https://localhost:3000/app", "", 500, [
    makeEl({{ "data-ainie-aoi": "PRIMARY_KPI", "data-ainie-aoi-id": "fx-1" }}, {{ left: 0, top: 10, width: 200, height: 40 }}, "fixed"),
    makeEl({{ "data-ainie-aoi": "PRIMARY_VISUAL", "data-ainie-aoi-id": "neg-1" }}, {{ left: 0, top: -12, width: 200, height: 40 }}, "fixed"),
  ]),
  negKpi: runCase("https://localhost:3000/app", "", 0, [
    makeEl({{ "data-ainie-aoi": "PRIMARY_KPI", "data-ainie-aoi-id": "neg-kpi" }}, {{ left: 0, top: -12, width: 200, height: 40 }}, "fixed"),
  ]),
  badSel: runCase("https://localhost:3000/app", "", 0, [], {{ "[invalid": null }}),
}};
console.log(JSON.stringify(out));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)

        for name, snap in data.items():
            with self.subTest(case=name):
                self.assertEqual(ald.validate_snapshot(snap, name), [])

        self.assertEqual(data["fileUrl"]["sanitized_url"], "local://<file-redacted>")
        self.assertNotIn("demo", data["fileUrl"]["sanitized_url"])
        self.assertEqual(data["jsUrl"]["sanitized_url"], "/<scheme-redacted>")
        self.assertNotIn("internal.corp.example", data["blobUrl"]["sanitized_url"])
        self.assertTrue(data["blobUrl"]["sanitized_url"].startswith("blob:https://<host-redacted>"))
        self.assertEqual(data["blobFileUrl"]["sanitized_url"], "blob:local://<file-redacted>")
        self.assertNotIn("SECRET999", data["pathToken"]["sanitized_url"])
        self.assertIn("%20", data["pathToken"]["sanitized_url"])
        self.assertEqual(data["zwConsec"]["tier_1a_zero_contract"]["false_empty_count"], 1)

        ids = [a["aoi_id"] for a in data["dupIds"]["aois"]]
        self.assertEqual(len(set(ids)), 3)
        self.assertTrue(all(len(i) <= 64 for i in ids))

        fx = data["fixedScrolled"]["aois"][0]
        self.assertEqual(fx["bbox"]["y"], 10)
        self.assertTrue(fx["in_fold"])
        self.assertEqual(fx["scroll_y_to_view"], 0)
        self.assertEqual(data["negKpi"]["tier_1b_anchored_dom"]["metrics"]["primary_kpi_y_px"], 0)
        self.assertEqual(data["badSel"]["aois"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
