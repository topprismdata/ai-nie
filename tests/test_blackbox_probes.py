#!/usr/bin/env python3
"""Integrity and behavioral tests for tests/blackbox_dom_probes_src.js.

Covers the real enterprise BI failure modes found during live auditing (nested
same-origin iframes, canvas charts, lazy-load false empty states, TTFB-bound
slow APIs, dirty query params like ?mapCode=undefined, duplicate API/bundle
loads, and missing :focus-visible rules).
"""
from __future__ import annotations
import json, pathlib, subprocess, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
PROBE_FILE = REPO / "tests/blackbox_dom_probes_src.js"


def load_probe_source() -> str:
    code = f"import {{BLACKBOX_PROBES_SRC as S}} from '{PROBE_FILE}'; process.stdout.write(S);"
    r = subprocess.run(["node", "--input-type=module", "-e", code],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:400])
    return r.stdout


def run_probe_in_mock_dom() -> dict:
    harness = f"""
import {{ BLACKBOX_PROBES_SRC }} from '{PROBE_FILE}';

function makeEl(opts = {{}}) {{
  return {{
    textContent: opts.text || "",
    children: opts.children || [],
    parentElement: opts.parentElement || null,
    style: opts.style || {{}},
    getBoundingClientRect: () => opts.rect || {{ left: 0, right: 200, top: 0, bottom: 40, width: 200, height: 40 }},
  }};
}}

function makeWindow(cfg) {{
  const doc = {{
    documentElement: {{ scrollWidth: cfg.sw || cfg.vw, scrollHeight: cfg.sh || cfg.vh }},
    scrollingElement: {{ scrollWidth: cfg.sw || cfg.vw, scrollHeight: cfg.sh || cfg.vh }},
    body: {{ innerText: cfg.innerText || "" }},
    styleSheets: cfg.styleSheets || [],
    querySelector: (sel) => (cfg.qs && cfg.qs[sel]) || null,
    querySelectorAll: (sel) => (cfg.qsa && cfg.qsa[sel]) || [],
  }};
  return {{
    innerWidth: cfg.vw,
    innerHeight: cfg.vh,
    location: {{ href: cfg.url }},
    document: doc,
    getComputedStyle: (el) => ({{
      color: el.style.color || "rgb(20, 20, 20)",
      backgroundColor: el.style.backgroundColor || "rgb(255, 255, 255)",
      fontSize: el.style.fontSize || "14px",
      fontWeight: el.style.fontWeight || "400",
      position: el.style.position || "static",
    }}),
    performance: {{
      getEntriesByType: (t) => (t === "resource" ? (cfg.resources || []) : []),
    }},
  }};
}}

const childWin = makeWindow({{
  url: "https://example.test/bi/share.html",
  vw: 800, vh: 500, sw: 800, sh: 2800,
  innerText: "暂无数据 暂无数据 暂无数据 暂无数据 暂无数据",
  styleSheets: [{{ cssRules: [{{ selectorText: "a", style: {{ outlineStyle: "none" }} }}] }}],
  qsa: {{
    "canvas": [1,2,3,4,5,6],
    "body *": [makeEl({{ text: "暂无数据", style: {{ color: "rgb(150, 150, 150)", backgroundColor: "rgb(255, 255, 255)", fontSize: "14px" }} }})],
    "*": [makeEl({{ style: {{ position: "sticky" }}, rect: {{ top: 0, bottom: 98, left: 0, right: 800, width: 800, height: 98 }} }})],
    "iframe": [],
  }},
  resources: [
    {{ name: "https://example.test/api/share/data/1?mapCode=undefined", initiatorType: "xmlhttprequest", duration: 6741, requestStart: 100, responseStart: 6817, transferSize: 920 }},
    {{ name: "https://example.test/api/share/data/1?mapCode=undefined", initiatorType: "xmlhttprequest", duration: 1100, requestStart: 10, responseStart: 1090, transferSize: 640 }},
    {{ name: "https://example.test/js/chunk-commons.js", initiatorType: "script", duration: 20, decodedBodySize: 1750000 }},
  ],
}});

const topWin = makeWindow({{
  url: "https://example.test/app",
  vw: 360, vh: 640, sw: 360, sh: 640,
  styleSheets: [{{ cssRules: [{{ selectorText: "button:focus-visible", style: {{ outlineStyle: "solid" }} }}] }}],
  qs: {{
    "form": makeEl({{ rect: {{ left: 740, right: 980, top: 200, bottom: 450, width: 240, height: 250 }} }}),
  }},
  qsa: {{
    "iframe": [{{ contentWindow: childWin }}],
    "body *": [],
    "*": [],
  }},
  resources: [
    {{ name: "https://example.test/js/chunk-commons.js", initiatorType: "script", duration: 30, decodedBodySize: 1750000 }},
  ],
}});

globalThis.window = topWin;
const result = eval(BLACKBOX_PROBES_SRC);
process.stdout.write(JSON.stringify(result));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", harness],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:600])
    return json.loads(r.stdout)


class TestBlackboxProbes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = load_probe_source()

    def test_source_parses_as_expression(self):
        code = (
            f"import {{BLACKBOX_PROBES_SRC as S}} from '{PROBE_FILE}';"
            "new Function('return (' + S.trim() + ');');"
            "console.log('OK');"
        )
        r = subprocess.run(["node", "--input-type=module", "-e", code],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[:400])
        self.assertIn("OK", r.stdout)

    def test_no_bare_backtick_inside_template(self):
        raw = PROBE_FILE.read_text()
        body = raw.split("export const BLACKBOX_PROBES_SRC = `", 1)[1].rsplit("`;", 1)[0]
        self.assertNotIn("`", body)

    def test_mock_bi_dashboard_detects_all_failure_modes(self):
        res = run_probe_in_mock_dom()
        self.assertEqual(res["mode"], "BLACKBOX_DOM_AUDIT")
        self.assertFalse(res["contract_required"])
        self.assertEqual(res["counts"]["frames"], 2)
        by_id = {p["probe"]: p for p in res["probes"]}
        self.assertEqual(by_id["blackbox.contrast_floor"]["status"], "FAIL")
        self.assertEqual(by_id["blackbox.focus_visible"]["status"], "FAIL")
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["status"], "WARN")
        self.assertTrue(by_id["blackbox.loading_vs_empty"]["measured"]["lazy_load_empty_risk"])
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["measured"]["slow_ge_3s"], 1)
        self.assertEqual(by_id["blackbox.multi_frame_duplication"]["status"], "WARN")
        self.assertEqual(len(by_id["blackbox.multi_frame_duplication"]["measured"]["dirty_query_params"]), 2)
        self.assertEqual(len(by_id["blackbox.multi_frame_duplication"]["measured"]["duplicate_heavy_bundles"]), 1)
        self.assertEqual(by_id["blackbox.responsive_clipping"]["status"], "FAIL")
        self.assertEqual(by_id["blackbox.canvas_inventory"]["measured"]["total_canvases"], 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
