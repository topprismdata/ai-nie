#!/usr/bin/env python3
"""Integrity and behavioral tests for tests/blackbox_dom_probes_src.js.

Covers real enterprise BI failure modes found during live auditing (nested
same-origin iframes, cross-origin iframe isolation, canvas/ECharts charts,
per-frame lazy-load false empty states, TTFB-bound slow APIs, >10s Nielsen
limit, dirty query params like ?mapCode=undefined, token/PII URL redaction,
duplicate API/bundle loads, nested @media CSS focus rules, gradient contrast
skips, multiple forms, and offscreen fixed elements).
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


def run_node_harness(js_body: str) -> dict:
    harness = f"import {{ BLACKBOX_PROBES_SRC }} from '{PROBE_FILE}';\n" + js_body
    r = subprocess.run(["node", "--input-type=module", "-e", harness],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:600])
    return json.loads(r.stdout)


MOCK_HELPERS = """
function makeEl(opts = {}) {
  return {
    tagName: opts.tagName || "DIV",
    textContent: opts.text || "",
    children: opts.children || [],
    parentElement: opts.parentElement || null,
    style: opts.style || {},
    getBoundingClientRect: () => opts.rect || { left: 0, right: 200, top: 0, bottom: 40, width: 200, height: 40 },
  };
}
function makeWindow(cfg) {
  const doc = {
    documentElement: { scrollWidth: cfg.sw || cfg.vw, scrollHeight: cfg.sh || cfg.vh },
    scrollingElement: { scrollWidth: cfg.sw || cfg.vw, scrollHeight: cfg.sh || cfg.vh },
    body: { innerText: cfg.innerText || "" },
    styleSheets: cfg.styleSheets || [],
    querySelector: (sel) => (cfg.qs && cfg.qs[sel]) || null,
    querySelectorAll: (sel) => (cfg.qsa && cfg.qsa[sel]) || [],
  };
  return {
    innerWidth: cfg.vw,
    innerHeight: cfg.vh,
    location: { href: cfg.url },
    document: doc,
    getComputedStyle: (el) => ({
      color: el.style.color || "rgb(20, 20, 20)",
      backgroundColor: el.style.backgroundColor || "rgb(255, 255, 255)",
      backgroundImage: el.style.backgroundImage || "none",
      fontSize: el.style.fontSize || "14px",
      fontWeight: el.style.fontWeight || "400",
      position: el.style.position || "static",
    }),
    performance: {
      getEntriesByType: (t) => (t === "resource" ? (cfg.resources || []) : []),
    },
  };
}
"""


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
        self.assertNotIn("${", body)

    def test_bi_dashboard_with_cross_frame_api_dilution_and_secret_redaction(self):
        res = run_node_harness(MOCK_HELPERS + """
const xOriginWin = { get document() { throw new Error("SecurityError: blocked cross-origin frame"); } };
const biWin = makeWindow({
  url: "https://example.test/bi/share.html?shareToken=SECRET123&goGeoToken=GOGEO789&geoUserAccount=ACCT555&geoUserName=admin",
  vw: 800, vh: 500, sw: 800, sh: 2800,
  innerText: "No data 暂无数据 no data 暂无数据",
  styleSheets: [{ cssRules: [{ selectorText: "a", style: { outlineStyle: "none" } }] }],
  qsa: {
    "canvas": [1,2,3,4,5,6,7,8],
    "[_echarts_instance_]": [1,2,3],
    "body *": [
      makeEl({ text: "暂无数据", style: { color: "rgb(150, 150, 150)", backgroundColor: "transparent", fontSize: "14px" } }),
      makeEl({ text: "梯度按钮", style: { color: "rgb(255, 255, 255)", backgroundImage: "linear-gradient(#111,#222)", fontSize: "14px" } }),
    ],
    "*": [
      makeEl({ style: { position: "sticky" }, rect: { top: 0, bottom: 98, left: 0, right: 800, width: 800, height: 98 } }),
      makeEl({ tagName: "CANVAS", style: { position: "fixed" }, rect: { top: 2838, bottom: 2988, left: 0, right: 300, width: 300, height: 150 } }),
    ],
    "iframe": [{ contentWindow: xOriginWin }],
  },
  resources: [
    { name: "https://example.test/api/share/data/eNoVkLkBwDAIA1fiM08Jxuw_UkgpNbpTQFfwK6KLhoP6Xs49bmGZ9RRLiy?mapCode=undefined#x", initiatorType: "xmlhttprequest", duration: 6741, requestStart: 100, responseStart: 6817, transferSize: 920 },
    { name: "https://example.test/api/share/data/1?mapCode=undefined", initiatorType: "xmlhttprequest", duration: 1100, requestStart: 10, responseStart: 1090, transferSize: 640 },
    { name: "https://example.test/api/share/data/2?token=ABC", initiatorType: "fetch", duration: 200, requestStart: 10, responseStart: 190, transferSize: 500 },
    { name: "https://example.test/js/chunk-commons.js", initiatorType: "script", duration: 20, decodedBodySize: 1750000 },
  ],
});
// Simulate 20 metadata calls in top frame so naive global apiCount < canvasCount would fail
const topMeta = Array.from({length: 20}, (_, i) => ({
  name: `https://example.test/api/tag/list/${i}`, initiatorType: "fetch", duration: 50, requestStart: 0, responseStart: 40, transferSize: 200
}));
const topWin = makeWindow({
  url: "https://example.test/app?access_token=TOK999",
  vw: 360, vh: 640, sw: 360, sh: 640,
  styleSheets: [{ cssRules: [{ cssRules: [{ selectorText: "button:focus-visible", style: { outlineStyle: "solid" } }] }] }],
  qsa: {
    "iframe": [{ contentWindow: biWin }],
    "form": [
      makeEl({ rect: { left: 10, right: 300, top: 10, bottom: 100, width: 290, height: 90 } }),
      makeEl({ rect: { left: 740, right: 980, top: 200, bottom: 450, width: 240, height: 250 } }),
    ],
    "body *": [],
    "*": [],
  },
  resources: [
    ...topMeta,
    { name: "https://example.test/js/chunk-commons.js", initiatorType: "script", duration: 30, decodedBodySize: 1750000 },
  ],
});
globalThis.window = topWin;
process.stdout.write(JSON.stringify(eval(BLACKBOX_PROBES_SRC)));
""")
        self.assertEqual(res["mode"], "BLACKBOX_DOM_AUDIT")
        self.assertFalse(res["contract_required"])
        self.assertEqual(res["counts"]["frames"], 3)
        self.assertTrue(res["frames"][2]["inaccessible"])
        # Secret redaction check (query substrings + long path tokens)
        dumped = json.dumps(res)
        for leak in ("SECRET123", "GOGEO789", "ACCT555", "TOK999", "admin", "eNoVkLkBwDAIA1"):
            self.assertNotIn(leak, dumped)
        self.assertIn("<redacted>", res["frames"][1]["url"])
        self.assertIn("<path-token-redacted>", dumped)

        by_id = {p["probe"]: p for p in res["probes"]}
        self.assertEqual(by_id["blackbox.contrast_floor"]["status"], "FAIL")
        self.assertEqual(by_id["blackbox.contrast_floor"]["measured"]["skipped_gradient"], 1)
        self.assertEqual(by_id["blackbox.contrast_floor"]["measured"]["violations"], 1)
        # Nested @media :focus-visible in top passes; bi frame fails
        self.assertEqual(by_id["blackbox.focus_visible"]["status"], "FAIL")
        self.assertEqual(len(by_id["blackbox.focus_visible"]["measured"]["failing_frames"]), 1)
        # Per-frame lazy-load risk catches the bug even with 20 metadata calls in top frame
        lm = by_id["blackbox.loading_vs_empty"]["measured"]
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["status"], "WARN")
        self.assertTrue(lm["lazy_load_empty_risk"])
        self.assertEqual(lm["empty_placeholder_hits"], 4)
        self.assertEqual(lm["slow_ge_3s"], 1)
        # Dirty query param caught before # and end-of-string
        mm = by_id["blackbox.multi_frame_duplication"]["measured"]
        self.assertEqual(len(mm["dirty_query_params"]), 2)
        self.assertEqual(len(mm["duplicate_heavy_bundles"]), 1)
        # Second form clipped unscrollably + sticky bar + offscreen fixed canvas
        kinds = {i["kind"] for i in by_id["blackbox.responsive_clipping"]["measured"]["issues"]}
        self.assertIn("form_clipped_unscrollable", kinds)
        self.assertIn("tall_sticky_bar", kinds)
        self.assertIn("offscreen_fixed_element", kinds)
        # ECharts instances counted alongside canvas
        self.assertEqual(by_id["blackbox.canvas_inventory"]["measured"]["total_canvases"], 8)
        self.assertEqual(by_id["blackbox.canvas_inventory"]["measured"]["total_echarts_instances"], 3)

    def test_latency_ge_10s_fails_nielsen_limit(self):
        res = run_node_harness(MOCK_HELPERS + """
const topWin = makeWindow({
  url: "https://example.test/slow",
  vw: 1366, vh: 768,
  resources: [
    { name: "https://example.test/api/query", initiatorType: "fetch", duration: 12500, requestStart: 100, responseStart: 12550, transferSize: 400 },
  ],
});
globalThis.window = topWin;
process.stdout.write(JSON.stringify(eval(BLACKBOX_PROBES_SRC)));
""")
        by_id = {p["probe"]: p for p in res["probes"]}
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["status"], "FAIL")
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["measured"]["slow_ge_10s"], 1)
        self.assertEqual(res["verdict"], "FAIL")

    def test_empty_re_zero_width_and_benign_negative_cases(self):
        res = run_node_harness(MOCK_HELPERS + """
const topWin = makeWindow({
  url: "https://internal.example.test/dashboard",
  vw: 1366, vh: 768,
  innerText: "暂\\u200b无\\u200f数据  暂无 数据  当\\u200b前 无 数据  本月无数据异常  暂无数据异常  当前无数据异常  无数据延迟  本模块无数据\\n异常告警如下  piano data  no\\u200bdata  No  data",
  qsa: {
    "body *": [
      makeEl({ text: "敏感金额 987654", style: { color: "rgb(180, 180, 180)", backgroundColor: "rgb(255, 255, 255)", fontSize: "14px" } }),
    ],
  },
  resources: [
    { name: "https://internal.example.test/js/" + "Z".repeat(52) + ".min.js#token=FRAGSEC", initiatorType: "script", duration: 10, decodedBodySize: 600000 },
  ],
});
globalThis.window = topWin;
process.stdout.write(JSON.stringify(eval(BLACKBOX_PROBES_SRC)));
""")
        dumped = json.dumps(res)
        self.assertNotIn("987654", dumped)
        self.assertNotIn("Z" * 52, dumped)
        self.assertNotIn("FRAGSEC", dumped)
        self.assertNotIn("internal.example.test", dumped)
        by_id = {p["probe"]: p for p in res["probes"]}
        # Should match: 暂\u200b无\u200f数据, 暂无 数据, 当\u200b前 无 数据, 本模块无数据 (cross-line), no\u200bdata, No  data = 6
        # Should NOT match: 本月无数据异常, 暂无数据异常, 当前无数据异常, 无数据延迟, piano data
        self.assertEqual(by_id["blackbox.loading_vs_empty"]["measured"]["empty_placeholder_hits"], 6)
        self.assertIn("<text len=", by_id["blackbox.contrast_floor"]["measured"]["samples"][0]["text"])
        self.assertIn("<path-token-redacted>", by_id["blackbox.multi_frame_duplication"]["measured"]["oversized_assets_ge_500kb"][0]["file"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
