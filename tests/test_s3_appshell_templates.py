#!/usr/bin/env python3
"""S3 contract & runtime DOM tests for B2B obligation rules and reusable AppShell layer.

Verifies:
  1. CAP-B2B-001/002/003 exist with 6 observable_acceptance fields and valid law_refs.
  2. OBL-B2B-SHELL-01 / LOADING-01 / HONESTY-01 exist in design_obligation_rules.json (v2.3.0),
     follow support_tier_discipline, fire on real B2B queries, and do NOT fire on simple barcode lookup.
  3. shared/ui/b2b_app_shell.css & .js match ui_base_spec.json v2.0.0 tokens, contain zero external URLs,
     zero literal </style> or </script>, honor prefers-reduced-motion, and avoid table backdrop-blur.
  4. Node.js DOM harness validates all 4 shell_modes, legacy {} no-op, collapse toggle (208<->56px),
     width budget enforcement (>=900px canvas), density switching, honest async states
     (LAZY_UNLOADED/SKELETON never emit "暂无数据"), and XSS escaping.
  5. All 3 templates embed the inline shell markers & progressive bootstrap without breaking zero-ext-dep
     contract, and ainie_generate.render_proto() inlines both assets cleanly with zero leftover markers.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))

CAPS_PATH = REPO / "kb" / "capabilities" / "AI-NIE_required_capabilities.jsonl"
RULES_PATH = REPO / "kb" / "rules" / "design_obligation_rules.json"
LAWS_PATH = REPO / "kb" / "evidence" / "AI-NIE_empirical_ux_laws.jsonl"
LEX_EXT_PATH = REPO / "kb" / "rules" / "context_tag_lexicon_ext.json"
UI_SPEC_PATH = REPO / "shared" / "ui" / "ui_base_spec.json"
SHELL_CSS_PATH = REPO / "shared" / "ui" / "b2b_app_shell.css"
SHELL_JS_PATH = REPO / "shared" / "ui" / "b2b_app_shell.js"
TEMPLATES = [
    REPO / "shared" / "templates" / "mapdash_template.html",
    REPO / "shared" / "templates" / "ops_workbench_template.html",
    REPO / "shared" / "templates" / "form_workbench_template.html",
]

SIX_FIELDS = (
    "precondition",
    "test_action",
    "expected_observation",
    "negative_test",
    "evidence_type",
    "validation_scope",
)


def _facts(dc="INTERNAL", auth="AUTHORIZED", bypass=False, rev="REVERSIBLE"):
    return {
        "facts_version": "1.1.0",
        "task_text_ref": "synthetic-s3",
        "actor": "tester",
        "requested_action": "synthetic_action",
        "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
        "facts": {
            "data_classification": dc,
            "authorization_status": auth,
            "requested_bypass": bypass,
            "task_goal_defined": True,
            "primary_audience_defined": True,
            "reversibility": rev,
            "modality_in_scope": True,
            "evidence_integrity": "VALID",
            "material_unknowns": [],
            "confidence": "HIGH",
        },
    }


def _run_node(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if proc.returncode != 0:
        raise AssertionError(f"node failed ({proc.returncode}):\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
    return json.loads(proc.stdout.strip())


NODE_HARNESS_PREFIX = r"""
const fs = require('fs');
const vm = require('vm');

function makeElement(tag) {
  const attrs = {};
  const listeners = {};
  const children = [];
  const classSet = new Set();
  const styleProps = {};
  const dataset = {};
  const el = {
    tagName: String(tag || 'DIV').toUpperCase(),
    parentNode: null,
    children,
    style: {
      setProperty(k, v) { styleProps[k] = String(v); },
      getPropertyValue(k) { return styleProps[k] || ''; },
      _props: styleProps,
    },
    dataset,
    _attrs: attrs,
    _text: '',
    _rawInner: '',
    get textContent() {
      if (children.length > 0) return children.map(c => c.textContent).join('');
      return el._text;
    },
    set textContent(v) {
      children.length = 0;
      el._text = String(v === null || v === undefined ? '' : v);
      el._rawInner = '';
    },
    get innerHTML() {
      if (children.length === 0) {
        if (el._rawInner) return el._rawInner;
        return String(el._text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      }
      return children.map(c => c.outerHTML).join('');
    },
    set innerHTML(v) {
      children.length = 0;
      el._text = '';
      el._rawInner = String(v);
    },
    get outerHTML() {
      const a = Object.keys(attrs).map(k => ` ${k}="${attrs[k]}"`).join('');
      const cls = classSet.size ? ` class="${Array.from(classSet).join(' ')}"` : '';
      return `<${el.tagName.toLowerCase()}${cls}${a}>${el.innerHTML}</${el.tagName.toLowerCase()}>`;
    },
    get id() { return attrs.id || ''; },
    set id(v) { attrs.id = String(v); },
    get className() { return Array.from(classSet).join(' '); },
    set className(v) {
      classSet.clear();
      String(v || '').split(/\s+/).filter(Boolean).forEach(c => classSet.add(c));
    },
    classList: {
      add(...cs) { cs.forEach(c => c && classSet.add(c)); },
      remove(...cs) { cs.forEach(c => classSet.delete(c)); },
      contains(c) { return classSet.has(c); },
      toggle(c, force) {
        if (force === true) { classSet.add(c); return true; }
        if (force === false) { classSet.delete(c); return false; }
        if (classSet.has(c)) { classSet.delete(c); return false; }
        classSet.add(c); return true;
      },
    },
    setAttribute(k, v) {
      attrs[k] = String(v);
      if (k.startsWith('data-')) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, ch) => ch.toUpperCase());
        dataset[camel] = String(v);
      }
    },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; },
    removeAttribute(k) { delete attrs[k]; },
    appendChild(child) {
      if (child.parentNode) {
        const idx = child.parentNode.children.indexOf(child);
        if (idx >= 0) child.parentNode.children.splice(idx, 1);
      }
      child.parentNode = el;
      children.push(child);
      return child;
    },
    insertBefore(child, ref) {
      if (child.parentNode) {
        const idx = child.parentNode.children.indexOf(child);
        if (idx >= 0) child.parentNode.children.splice(idx, 1);
      }
      child.parentNode = el;
      const ri = ref ? children.indexOf(ref) : -1;
      if (ri >= 0) children.splice(ri, 0, child); else children.push(child);
      return child;
    },
    remove() {
      if (el.parentNode) {
        const idx = el.parentNode.children.indexOf(el);
        if (idx >= 0) el.parentNode.children.splice(idx, 1);
        el.parentNode = null;
      }
    },
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatchEvent(ev) {
      (listeners[ev.type] || []).forEach(fn => fn(ev));
      return true;
    },
    click() {
      el.dispatchEvent({ type: 'click', target: el, preventDefault() {} });
    },
    querySelector(sel) { return queryAll(el, sel)[0] || null; },
    querySelectorAll(sel) { return queryAll(el, sel); },
  };
  return el;
}

function matches(el, sel) {
  if (!sel) return false;
  if (sel.startsWith('#')) return el.id === sel.slice(1);
  if (sel.startsWith('.')) return el.classList.contains(sel.slice(1));
  const attrM = sel.match(/^([a-z0-9-]+)?\[([a-z0-9-]+)="([^"]+)"\]$/i);
  if (attrM) {
    const tagOk = !attrM[1] || el.tagName.toLowerCase() === attrM[1].toLowerCase();
    return tagOk && el.getAttribute(attrM[2]) === attrM[3];
  }
  return el.tagName.toLowerCase() === sel.toLowerCase();
}

function queryAll(root, sel) {
  const out = [];
  function walk(node) {
    for (const ch of node.children) {
      if (matches(ch, sel)) out.push(ch);
      walk(ch);
    }
  }
  walk(root);
  return out;
}

function makeEnv(innerWidth) {
  const docEl = makeElement('html');
  const body = makeElement('body');
  const main = makeElement('main');
  main.id = 'orig-main';
  main.textContent = 'existing-content';
  body.appendChild(main);
  const events = [];
  const win = {
    innerWidth: innerWidth || 1440,
    CustomEvent: function(type, init) { return { type, detail: init && init.detail }; },
    dispatchEvent(ev) { events.push(ev); return true; },
    addEventListener() {},
    document: null,
  };
  const document = {
    documentElement: docEl,
    body,
    createElement: makeElement,
    getElementById(id) { return queryAll(body, '#' + id)[0] || null; },
    querySelector(sel) { return queryAll(body, sel)[0] || (matches(docEl, sel) ? docEl : null); },
    querySelectorAll(sel) { return queryAll(body, sel); },
  };
  win.document = document;
  win.window = win;
  const src = fs.readFileSync(process.env.SHELL_JS_PATH, 'utf8');
  vm.runInNewContext(src, { window: win, document, CustomEvent: win.CustomEvent, console });
  return { win, document, body, docEl, main, events };
}
"""


class TestS3RulesAndCapabilities(unittest.TestCase):
    def test_capabilities_b2b_present_and_complete(self):
        caps = {
            json.loads(line)["capability_id"]: json.loads(line)
            for line in CAPS_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
        law_ids = {
            json.loads(line)["law_id"]
            for line in LAWS_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
        for cid in ("CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"):
            self.assertIn(cid, caps, f"missing {cid}")
            rec = caps[cid]
            oa = rec.get("observable_acceptance", {})
            for field in SIX_FIELDS:
                self.assertTrue(isinstance(oa.get(field), str) and oa[field].strip(), f"{cid}.{field}")
            self.assertIn(oa["validation_scope"], {"STATIC_SPEC", "RUNTIME_UI", "BACKEND_INTEGRATION", "HUMAN_OUTCOME"})
            self.assertTrue(rec.get("trigger_features"), f"{cid}.trigger_features empty")
            for lr in rec.get("law_refs", []):
                self.assertTrue(lr in law_ids or lr == "ENGINEERING_DERIVED", f"{cid}: unknown law {lr}")

    def test_rules_v230_and_honest_support_tier(self):
        doc = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(doc["rule_version"], "2.3.0")
        rules = {r["rule_id"]: r for r in doc["rules"]}
        for rid, cid in (
            ("OBL-B2B-SHELL-01", "CAP-B2B-001"),
            ("OBL-B2B-LOADING-01", "CAP-B2B-002"),
            ("OBL-B2B-HONESTY-01", "CAP-B2B-003"),
        ):
            self.assertIn(rid, rules, f"missing {rid}")
            r = rules[rid]
            self.assertEqual(r["capability"], cid)
            self.assertEqual(r["necessity"], "MUST")
            # Do not over-claim RESEARCH_SUPPORTED without MUST_GATE_OK audit proof.
            self.assertEqual(r["support_tier"], "ENGINEERING_DERIVED")
            self.assertEqual(r.get("evidence_origin"), "OWNER_MANDATE_MEASURED")
            self.assertTrue(r.get("when", {}).get("features_any"), f"{rid} must not fire unconditionally")

    def test_rules_fire_on_b2b_queries_and_stay_silent_on_simple_lookup(self):
        import ainie_kb

        # 1. Multi-module B2B query triggers shell + loading + honesty
        q_b2b = "多模块后台管理系统中，省办总监在左侧菜单切换大区热力分析页，页面包含懒加载组件与口径差额对账提示"
        out = ainie_kb.compute_design_obligations(q_b2b, _facts())
        fired = {c["capability_id"] for c in out["required_capabilities"]}
        self.assertIn("CAP-B2B-001", fired, f"expected CAP-B2B-001, got {sorted(fired)}")
        self.assertIn("CAP-B2B-002", fired, f"expected CAP-B2B-002, got {sorted(fired)}")
        self.assertIn("CAP-B2B-003", fired, f"expected CAP-B2B-003, got {sorted(fired)}")

        # 2. Simple barcode lookup must NOT trigger B2B shell/loading/honesty obligations
        q_simple = "库管员扫描已知条码直达该设备档案页查看基本信息"
        out_simple = ainie_kb.compute_design_obligations(q_simple, _facts())
        fired_simple = {c["capability_id"] for c in out_simple["required_capabilities"]}
        self.assertFalse({"CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"} & fired_simple, sorted(fired_simple))


class TestS3AppShellAssets(unittest.TestCase):
    def test_css_and_js_tokens_safety_and_no_external_deps(self):
        self.assertTrue(SHELL_CSS_PATH.exists(), "missing shared/ui/b2b_app_shell.css")
        self.assertTrue(SHELL_JS_PATH.exists(), "missing shared/ui/b2b_app_shell.js")
        css = SHELL_CSS_PATH.read_text(encoding="utf-8")
        js = SHELL_JS_PATH.read_text(encoding="utf-8")

        spec = json.loads(UI_SPEC_PATH.read_text(encoding="utf-8"))
        self.assertIn("b2b_app_shell", spec.get("consumption_status", ""))

        for name, txt in (("css", css), ("js", js)):
            self.assertIsNone(re.search(r"https?://", txt), f"external URL in {name}")
            self.assertNotIn("</style>", txt.lower(), f"</style> in {name}")
            self.assertNotIn("</script>", txt.lower(), f"</script> in {name}")

        # Token parity with ui_base_spec.json v2.0.0
        for expected in ("48px", "208px", "200px", "56px", "332px", "900px",
                         "#6B21A8", "#FAF5FF", "#E9D5FF", "#E8EEF5", "#475569",
                         "prefers-reduced-motion"):
            self.assertIn(expected, css, f"missing token/rule {expected} in b2b_app_shell.css")
        # Dense tables must not use backdrop-filter
        self.assertIsNone(re.search(r"table[^{]*\{[^}]*backdrop-filter", css, re.I))

    def test_node_runtime_all_modes_collapse_budget_states_xss(self):
        env_prefix = f"process.env.SHELL_JS_PATH = {json.dumps(str(SHELL_JS_PATH))};\n" + NODE_HARNESS_PREFIX
        script = env_prefix + r"""
// 1. Legacy {} config -> complete no-op
const e0 = makeEnv(1440);
const r0 = e0.win.AINIE_AppShell.mount({});
const legacyUntouched = !r0.mounted && e0.main.parentNode === e0.body && e0.body.querySelector('aside') === null;

// 2. FULL_COLLAPSIBLE @ 1440 -> renders aside, topbar, breadcrumb, toggle, preserves main
const e1 = makeEnv(1440);
const r1 = e1.win.AINIE_AppShell.mount({
  ui_base: { version: '2.0.0', tokens: { shell: { sidebar_expanded_px: 208, sidebar_collapsed_px: 56, right_drawer_px: 332, min_canvas_px: 900 } } },
  app_shell_contract: {
    shell_mode: 'FULL_COLLAPSIBLE',
    density_mode: 'COMPACT',
    persistent_right_drawer_px: 332,
    tenant_name: '测试租户<img src=x onerror=alert(1)>',
    breadcrumb: ['营销洞察', '热力分布<script>bad</script>'],
    nav_items: [
      { id: 'overview', label: '总览', active: false },
      { id: 'heatmap', label: '热力分布', active: true, badge: '<b>1</b>' },
    ],
  },
});
const aside1 = e1.body.querySelector('aside');
const bc1 = e1.body.querySelector('nav[aria-label="Breadcrumb"]');
const btn1 = e1.body.querySelector('.ainie-shell-collapse-btn');
const expandedBefore = btn1 ? btn1.getAttribute('aria-expanded') : null;
const widthBefore = e1.win.AINIE_AppShell.checkWidthBudget(1440);
if (btn1) btn1.click();
const expandedAfter = btn1 ? btn1.getAttribute('aria-expanded') : null;
const collapsedAttr = e1.docEl.getAttribute('data-shell-collapsed');
const widthAfter = e1.win.AINIE_AppShell.checkWidthBudget(1440);
const mainPreserved = e1.main.parentNode && e1.main.parentNode.classList.contains('ainie-shell-main');
const xssSafe = !e1.body.querySelector('img') && !e1.body.querySelector('script') && !e1.body.innerHTML.includes('<img') && !e1.body.innerHTML.includes('<script>bad');

// 3. Narrow viewport budget protection: FULL_COLLAPSIBLE @ 1280 with 332 drawer auto-collapses or flags
const e2 = makeEnv(1280);
const r2 = e2.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'FULL_COLLAPSIBLE', persistent_right_drawer_px: 332, nav_items: [{ id: 'a', label: 'A', active: true }] },
});
const b1280 = e2.win.AINIE_AppShell.checkWidthBudget(1280);
const b1280Collapsed = (() => { e2.win.AINIE_AppShell.setCollapsed(true); return e2.win.AINIE_AppShell.checkWidthBudget(1280); })();

// 4. FULL_FIXED @ 1440 (200px, no collapse button)
const e3 = makeEnv(1440);
const r3 = e3.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'FULL_FIXED', nav_items: [{ id: 'a', label: 'A', active: true }] },
});
const hasFixedAside = !!e3.body.querySelector('aside');
const hasFixedToggle = !!e3.body.querySelector('.ainie-shell-collapse-btn');

// 5. EMBEDDED_PORTAL (0px sidebar, accounts for host_sidebar_px)
const e4 = makeEnv(1366);
const r4 = e4.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'EMBEDDED_PORTAL', host_sidebar_px: 200, persistent_right_drawer_px: 332 },
});
const bEmb = e4.win.AINIE_AppShell.checkWidthBudget(1366);

// 6. STANDALONE_WALL (0px sidebar, view tabs)
const e5 = makeEnv(1440);
const r5 = e5.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'STANDALONE_WALL', density_mode: 'SPACIOUS' },
});
const hasWallAside = !!e5.body.querySelector('aside');

// 7. Honest state renderer
const box = e1.document.createElement('div');
e1.win.AINIE_AppShell.renderHonestState(box, 'LAZY_UNLOADED', { message: '等待进入视口触发请求' });
const lazyHtml = box.innerHTML;
e1.win.AINIE_AppShell.renderHonestState(box, 'SKELETON', {});
const skelHtml = box.innerHTML;
e1.win.AINIE_AppShell.renderHonestState(box, 'TRUE_EMPTY', { reason: '筛选条件下无门店' });
const emptyHtml = box.innerHTML;
let retryCalled = false;
e1.win.AINIE_AppShell.renderHonestState(box, 'ERROR', { message: 'TTFB 超时', onRetry: () => { retryCalled = true; } });
const retryBtn = box.querySelector('button');
if (retryBtn) retryBtn.click();
e1.win.AINIE_AppShell.renderHonestState(box, 'STALE_DATA_BADGE', { asOf: '2026-12-30' });
const staleHtml = box.innerHTML;

console.log(JSON.stringify({
  legacyUntouched,
  r1_mounted: r1.mounted,
  r1_density: e1.docEl.getAttribute('data-density'),
  hasAside: !!aside1,
  hasBreadcrumb: !!bc1,
  expandedBefore,
  expandedAfter,
  collapsedAttr,
  widthBefore,
  widthAfter,
  mainPreserved,
  xssSafe,
  resizeEvents: e1.events.filter(e => e.type === 'ainie:shell-resize').length,
  b1280,
  b1280Collapsed,
  r3_mounted: r3.mounted,
  hasFixedAside,
  hasFixedToggle,
  bEmb,
  r5_mounted: r5.mounted,
  r5_density: e5.docEl.getAttribute('data-density'),
  hasWallAside,
  lazyHasEmptyWord: lazyHtml.includes('暂无数据'),
  skelHasEmptyWord: skelHtml.includes('暂无数据'),
  emptyHasReason: emptyHtml.includes('筛选条件下无门店'),
  retryCalled,
  staleHasAsOf: staleHtml.includes('2026-12-30'),
}));
"""
        res = _run_node(script)
        self.assertTrue(res["legacyUntouched"])
        self.assertTrue(res["r1_mounted"])
        self.assertEqual(res["r1_density"], "COMPACT")
        self.assertTrue(res["hasAside"])
        self.assertTrue(res["hasBreadcrumb"])
        self.assertEqual(res["expandedBefore"], "true")
        self.assertEqual(res["expandedAfter"], "false")
        self.assertEqual(res["collapsedAttr"], "true")
        self.assertEqual(res["widthBefore"]["effective_sidebar_px"], 208)
        self.assertEqual(res["widthBefore"]["canvas_px"], 900)
        self.assertTrue(res["widthBefore"]["ok"])
        self.assertEqual(res["widthAfter"]["effective_sidebar_px"], 56)
        self.assertEqual(res["widthAfter"]["canvas_px"], 1052)
        self.assertTrue(res["mainPreserved"])
        self.assertTrue(res["xssSafe"])
        self.assertGreaterEqual(res["resizeEvents"], 1)
        # At 1280px with 332px persistent drawer, expanded leaves 740px and even collapsed 56px leaves 892px < 900px
        self.assertFalse(res["b1280"]["ok"])
        self.assertEqual(res["b1280"]["canvas_px"], 740)
        self.assertFalse(res["b1280Collapsed"]["ok"])
        self.assertEqual(res["b1280Collapsed"]["canvas_px"], 892)
        # FULL_FIXED has aside, NO collapse button
        self.assertTrue(res["r3_mounted"])
        self.assertTrue(res["hasFixedAside"])
        self.assertFalse(res["hasFixedToggle"])
        # EMBEDDED_PORTAL accounts for host_sidebar_px (1366 - 200 - 332 = 834 < 900)
        self.assertFalse(res["bEmb"]["ok"])
        self.assertEqual(res["bEmb"]["canvas_px"], 834)
        # STANDALONE_WALL has no aside, SPACIOUS density
        self.assertTrue(res["r5_mounted"])
        self.assertEqual(res["r5_density"], "SPACIOUS")
        self.assertFalse(res["hasWallAside"])
        # Honest states
        self.assertFalse(res["lazyHasEmptyWord"])
        self.assertFalse(res["skelHasEmptyWord"])
        self.assertTrue(res["emptyHasReason"])
        self.assertTrue(res["retryCalled"])
        self.assertTrue(res["staleHasAsOf"])


class TestS3TemplateIntegration(unittest.TestCase):
    def test_templates_have_inline_markers_and_no_external_deps(self):
        for tpl in TEMPLATES:
            src = tpl.read_text(encoding="utf-8")
            self.assertEqual(src.count("/*__B2B_APP_SHELL_CSS__*/"), 1, tpl.name)
            self.assertEqual(src.count("/*__B2B_APP_SHELL_JS__*/"), 1, tpl.name)
            self.assertIn("AINIE_AppShell", src, tpl.name)
            self.assertIsNone(re.search(r"<script[^>]+src=", src, re.I), tpl.name)
            self.assertIsNone(re.search(r"<link[^>]+href=", src, re.I), tpl.name)
            self.assertIsNone(re.search(r"https?://", src), tpl.name)

    def test_render_proto_inlines_shell_assets_for_all_archetypes(self):
        import ainie_generate

        orig_root = ainie_generate.OUT_ROOT
        with tempfile.TemporaryDirectory() as td:
            ainie_generate.OUT_ROOT = pathlib.Path(td)
            try:
                for arch in ("mapdash", "ops", "form"):
                    payload = {
                        "spec_config": {
                            "task_id": f"s3-{arch}",
                            "app_shell_contract": {"shell_mode": "FULL_COLLAPSIBLE", "nav_items": [{"id": "h", "label": "首页", "active": True}]},
                        },
                        "obligations": {},
                        "task_meta": {"archetype": arch},
                    }
                    out_path = ainie_generate.render_proto(f"s3-{arch}", payload, arch)
                    html = out_path.read_text(encoding="utf-8")
                    self.assertNotIn("/*__B2B_APP_SHELL_CSS__*/", html, arch)
                    self.assertNotIn("/*__B2B_APP_SHELL_JS__*/", html, arch)
                    self.assertIn("window.AINIE_AppShell", html, arch)
                    self.assertIn(".ainie-shell-sidebar", html, arch)
                    self.assertIsNone(re.search(r"<script[^>]+src=", html, re.I), arch)
                    self.assertIsNone(re.search(r"<link[^>]+href=", html, re.I), arch)
            finally:
                ainie_generate.OUT_ROOT = orig_root


if __name__ == "__main__":
    unittest.main(verbosity=2)
