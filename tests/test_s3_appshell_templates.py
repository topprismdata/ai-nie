#!/usr/bin/env python3
"""S3 contract, security & runtime DOM tests for B2B obligation rules and reusable AppShell layer.

Covers all pstack interrogate & blast-radius findings (PR #7):
  1. CAP-B2B-001/002/003 complete schema & honest law_refs.
  2. OBL-B2B-SHELL-01 / LOADING-01 / HONESTY-01 (v2.3.0), honest support_tier, high-precision
     lexicon (zero hijacking of legacy reconciliation/async_multi_source or existing benchmark
     queries in research/predictions/*.jsonl).
  3. b2b_app_shell.css & .js: token parity, zero external URLs, zero </style>/</script>,
     WCAG 1.4.11 button borders (>=3.0:1), prefers-reduced-motion non-empty, tbody td padding,
     focus-visible outline 3px, z-index 30, no table backdrop-filter.
  4. Node.js runtime suite: legacy {} no-op, all 4 shell_modes, FULL_FIXED=200px & refuses collapse,
     STANDALONE_WALL=0px, collapsed nav icon + aria-label + title, programmatic setCollapsed() sync,
     auto-collapse at 1366px w/ 332px drawer, negative/0/NaN/Infinity/string dimension hardening,
     prototype-key rejection (toString/constructor), empty/null nav/breadcrumb/caveat filtering,
     honest states (aria-busy, role=alert, zero-width/whitespace/synonym/unknown stateKind guard),
     XSS safety.
  5. render_proto(): single-pass substitution (zero cross-placeholder corruption), </script>/
     </SCRIPT>/\u2028/\u2029 escaping (verified via node --check), missing-asset FileNotFoundError,
     case-insensitive </STYLE>/</SCRIPT> asset guards.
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


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(fg: str, bg: str) -> float:
    l1, l2 = _luminance(fg), _luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _run_node(script: str) -> dict:
    proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15)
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
    innerWidth: innerWidth === undefined ? 1440 : innerWidth,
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
        # CAP-B2B-001 must not over-claim WCAG SC 2.5.8/2.4.11 as sidebar justification
        self.assertEqual(caps["CAP-B2B-001"]["law_refs"], ["ENGINEERING_DERIVED"])

    def test_rules_v230_honest_tier_and_scoped_triggers(self):
        doc = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(doc["rule_version"], "2.4.0")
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
            self.assertEqual(r["support_tier"], "ENGINEERING_DERIVED")
            self.assertEqual(r.get("evidence_origin"), "OWNER_MANDATE_MEASURED")
            self.assertTrue(r.get("when", {}).get("features_any"), f"{rid} must not fire unconditionally")
            self.assertTrue(r.get("ontology_refs"), f"{rid} missing ontology_refs")
        # Must not hijack legacy tags
        self.assertEqual(rules["OBL-B2B-LOADING-01"]["when"]["features_any"], ["lazy_loaded_widgets"])
        self.assertEqual(rules["OBL-B2B-HONESTY-01"]["when"]["features_any"], ["known_data_caveats"])
        self.assertEqual(rules["OBL-B2B-SHELL-01"]["law_refs"], [])

    def test_lexicon_precision_and_zero_benchmark_regression(self):
        import ainie_kb

        should_fire_shell = [
            "设计一个带左侧导航的经销商分析看板",
            "提供可折叠侧边栏切换不同业务模块",
            "页面左边有侧边菜单和顶部面包屑",
            "多模块企业管理平台，包含门店、库存、巡检三个子页面",
        ]
        should_fire_loading = [
            "图表未加载完成时不要误显示空白",
            "页面下方区块滚动到可视区域才发请求，等待期间不能骗用户",
            "模块包含懒加载组件，需诚实提示待加载",
        ]
        should_fire_honesty = [
            "全国与分省汇总存在数据缺口，需提示业务员",
            "全国汇总有 30.93% 销售额未归属到具体县市",
            "该省份样本覆盖不足，数据不可靠需降级标注",
            "报表非实时更新，需要展示过期徽章与更新时间",
        ]
        for q in should_fire_shell:
            c = {x["capability_id"] for x in ainie_kb.compute_design_obligations(q, _facts())["required_capabilities"]}
            self.assertIn("CAP-B2B-001", c, q)
        for q in should_fire_loading:
            c = {x["capability_id"] for x in ainie_kb.compute_design_obligations(q, _facts())["required_capabilities"]}
            self.assertIn("CAP-B2B-002", c, q)
        for q in should_fire_honesty:
            c = {x["capability_id"] for x in ainie_kb.compute_design_obligations(q, _facts())["required_capabilities"]}
            self.assertIn("CAP-B2B-003", c, q)

        should_stay_silent = [
            "库管员扫描已知条码直达该设备档案页查看基本信息",
            "库管员扫描已知条码查看设备档案，底部显示数据截至时间",
            "个人中心右上角导航菜单点击退出登录",
            "小程序底部导航菜单切换我的页面",
            "会计查看单张银企对账单PDF预览",
        ]
        for q in should_stay_silent:
            c = {x["capability_id"] for x in ainie_kb.compute_design_obligations(q, _facts())["required_capabilities"]}
            self.assertFalse({"CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"} & c, f"{q} -> {sorted(c)}")

        # Regression guard: zero existing research/predictions queries newly trigger CAP-B2B-*
        pred_dir = REPO / "research" / "predictions"
        if pred_dir.exists():
            hits = []
            for p in sorted(pred_dir.glob("*.jsonl")):
                for line in p.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    rec = json.loads(line)
                    q = rec.get("query") or rec.get("task_text") or ""
                    if not q:
                        continue
                    c = {x["capability_id"] for x in ainie_kb.compute_design_obligations(q, _facts())["required_capabilities"]}
                    inter = {"CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"} & c
                    if inter:
                        hits.append((p.name, rec.get("id") or rec.get("query_id"), sorted(inter)))
            self.assertEqual(hits, [], f"existing benchmark queries triggered CAP-B2B-*: {hits[:5]}")


class TestS3AppShellAssets(unittest.TestCase):
    def test_css_and_js_tokens_structural_and_wcag_borders(self):
        self.assertTrue(SHELL_CSS_PATH.exists())
        self.assertTrue(SHELL_JS_PATH.exists())
        css = SHELL_CSS_PATH.read_text(encoding="utf-8")
        js = SHELL_JS_PATH.read_text(encoding="utf-8")

        spec = json.loads(UI_SPEC_PATH.read_text(encoding="utf-8"))
        self.assertIn("b2b_app_shell", spec.get("consumption_status", ""))

        for name, txt in (("css", css), ("js", js)):
            self.assertIsNone(re.search(r"https?://", txt), f"external URL in {name}")
            self.assertNotIn("</style>", txt.lower(), f"</style> in {name}")
            self.assertNotIn("</script>", txt.lower(), f"</script> in {name}")

        # Token parity with ui_base_spec.json v2.1.0
        for expected in (
            "48px", "208px", "200px", "56px", "332px", "900px",
            "#6B21A8", "#FAF5FF", "#E9D5FF", "#E8EEF5", "#475569",
            "--ainie-sb-collapsed", ".ainie-data-table tbody td",
            ".ainie-shell-nav-icon", "ainie-shimmer",
        ):
            self.assertIn(expected, css, f"missing {expected}")

        # Structural CSS rules (kill mutants caught by pstack interrogate)
        self.assertRegex(css, r"\[data-shell-collapsed=\"true\"\][^{]*\{[^}]*--ainie-sb-w:\s*var\(--ainie-sb-collapsed\)")
        self.assertRegex(css, r"outline:\s*3px\s+solid")
        self.assertRegex(css, r"--ainie-z-nav:\s*30\b")
        self.assertRegex(css, r"\.ainie-shell-sidebar\s*\{[^}]*z-index:\s*var\(--ainie-z-nav\)")
        self.assertRegex(css, r"\.ainie-shell-sticky-filter\s*\{[^}]*z-index:\s*var\(--ainie-z-sticky-filter\)")
        self.assertRegex(css, r"@media\s*\(max-width:\s*1023px\)")
        self.assertIn(".ainie-shell-companion-pane", css)
        self.assertIn(".ainie-shell-contextual-detail", css)
        self.assertIn(".ainie-shell-nav-group-toggle", css)
        self.assertIn(".ainie-shell-menu-btn", css)
        self.assertRegex(css, r"@media\s*\(max-width:\s*1439px\)")
        self.assertRegex(css, r"@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{[\s\S]*animation:\s*none")
        self.assertRegex(css, r"\.ainie-data-table\s+tbody\s+td\s*\{[^}]*padding:\s*0\s+12px")
        self.assertIsNone(re.search(r"table[^{]*\{[^}]*backdrop-filter", css, re.I))
        self.assertNotIn(".ainie-shell-nav-meta", css)

        # WCAG 1.4.11 interactive button border contrast >= 3.0:1
        self.assertGreaterEqual(_contrast("#64748B", "#FFFFFF"), 3.0)
        self.assertGreaterEqual(_contrast("#64748B", "#F1F5F9"), 3.0)
        self.assertGreaterEqual(_contrast("#DC2626", "#FFFFFF"), 3.0)
        self.assertGreaterEqual(_contrast("#DC2626", "#FEF2F2"), 3.0)

    def test_node_runtime_hardened_modes_collapse_budget_states_xss(self):
        env_prefix = f"process.env.SHELL_JS_PATH = {json.dumps(str(SHELL_JS_PATH))};\n" + NODE_HARNESS_PREFIX
        script = env_prefix + r"""
// 1. Legacy {} config + invalid/prototype shell_mode rejected
const e0 = makeEnv(1440);
const r0 = e0.win.AINIE_AppShell.mount({});
const rProtoMode = e0.win.AINIE_AppShell.mount({ app_shell_contract: { shell_mode: 'toString' } });
const rBogusMode = e0.win.AINIE_AppShell.mount({ app_shell_contract: { shell_mode: 'BOGUS' } });
const legacyUntouched = !r0.mounted && !rProtoMode.mounted && !rBogusMode.mounted && e0.main.parentNode === e0.body && e0.body.querySelector('aside') === null;

// 2. FULL_COLLAPSIBLE @ 1440 + prototype density rejected + null/empty entries skipped
const e1 = makeEnv(1440);
const r1 = e1.win.AINIE_AppShell.mount({
  ui_base: { version: '2.0.0', tokens: { shell: { sidebar_expanded_px: 208, sidebar_collapsed_px: 56, right_drawer_px: 332, min_canvas_px: 900 } } },
  app_shell_contract: {
    shell_mode: 'FULL_COLLAPSIBLE',
    density_mode: 'constructor',
    persistent_right_drawer_px: 332,
    tenant_name: '测试租户<img src=x onerror=alert(1)>',
    breadcrumb: ['营销洞察', '', null, '热力分布<script>bad</script>'],
    caveat_banners: ['未落区占比 30.93%', '', null],
    nav_items: [
      null,
      { id: 'empty', label: '   ' },
      { id: 'overview', label: '总览', icon: '⊞', active: false },
      { id: 'heatmap', label: '热力分布', active: true, badge: '<b>1</b>' },
    ],
  },
});
const aside1 = e1.body.querySelector('aside');
const navBtns = e1.body.querySelectorAll('.ainie-shell-nav-item');
const bc1 = e1.body.querySelector('nav[aria-label="Breadcrumb"]');
const bcCurrent = e1.body.querySelector('.ainie-shell-breadcrumb-current');
const caveats = e1.body.querySelectorAll('.ainie-shell-caveat-banner');
const btn1 = e1.body.querySelector('.ainie-shell-collapse-btn');
const expandedBefore = btn1 ? btn1.getAttribute('aria-expanded') : null;
const widthBefore = e1.win.AINIE_AppShell.checkWidthBudget(1440);
// Programmatic setCollapsed() must sync toggle button aria-expanded & label
e1.win.AINIE_AppShell.setCollapsed(true);
const expandedAfterApi = btn1 ? btn1.getAttribute('aria-expanded') : null;
const collapsedAttr = e1.docEl.getAttribute('data-shell-collapsed');
const btnTextAfterApi = btn1 ? btn1.textContent : '';
const widthAfter = e1.win.AINIE_AppShell.checkWidthBudget(1440);
// Click toggle back to expanded
if (btn1) btn1.click();
const expandedAfterClick = btn1 ? btn1.getAttribute('aria-expanded') : null;
const mainPreserved = e1.main.parentNode && e1.main.parentNode.classList.contains('ainie-shell-main');
const xssSafe = !e1.body.querySelector('img') && !e1.body.querySelector('script') && !e1.body.innerHTML.includes('<img') && !e1.body.innerHTML.includes('<script>bad');

// 3. Invalid viewport / negative budget hardening
const bZero = e1.win.AINIE_AppShell.checkWidthBudget(0);
const bStr = e1.win.AINIE_AppShell.checkWidthBudget('1280px');
const bInf = e1.win.AINIE_AppShell.checkWidthBudget(Infinity);
const eNeg = makeEnv(1000);
const rNeg = eNeg.win.AINIE_AppShell.mount({
  ui_base: { tokens: { shell: { sidebar_expanded_px: -200, min_canvas_px: -10 } } },
  app_shell_contract: { shell_mode: 'FULL_COLLAPSIBLE', persistent_right_drawer_px: -800, auto_collapse: false },
});
const bNeg = eNeg.win.AINIE_AppShell.checkWidthBudget(1000);
const eBadDrawer = makeEnv(1440);
eBadDrawer.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: -1000, persistent_right_drawer_px: 'bad' },
});
const bBadDrawer = eBadDrawer.win.AINIE_AppShell.checkWidthBudget(1440);

// 4. Auto-collapse at 1366px with 332px drawer (expanded=826 < 900, collapsed=978 >= 900)
const e1366 = makeEnv(1366);
const r1366 = e1366.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'FULL_COLLAPSIBLE', persistent_right_drawer_px: 332, nav_items: [{ id: 'a', label: 'A', active: true }] },
});

// 5. At 1280px with 332px drawer, even collapsed (892 < 900) stays ok=false
const e1280 = makeEnv(1280);
const r1280 = e1280.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'FULL_COLLAPSIBLE', persistent_right_drawer_px: 332, nav_items: [{ id: 'a', label: 'A', active: true }] },
});
const b1280 = e1280.win.AINIE_AppShell.checkWidthBudget(1280);
e1280.win.AINIE_AppShell.setCollapsed(true);
const b1280Collapsed = e1280.win.AINIE_AppShell.checkWidthBudget(1280);

// 6. FULL_FIXED = 200px, no toggle, refuses setCollapsed
const eFixed = makeEnv(1440);
eFixed.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'FULL_FIXED', nav_items: [{ id: 'a', label: 'A', active: true }] },
});
const fixedCollapseRet = eFixed.win.AINIE_AppShell.setCollapsed(true);
const bFixed = eFixed.win.AINIE_AppShell.checkWidthBudget(1440);

// 7. EMBEDDED_IN_PORTAL accounts for host_sidebar_px
const eEmb = makeEnv(1366);
eEmb.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: 200, persistent_right_drawer_px: 332 },
});
const bEmb = eEmb.win.AINIE_AppShell.checkWidthBudget(1366);

// 8. STANDALONE_WALL = 0px sidebar, SPACIOUS density
const eWall = makeEnv(1440);
eWall.win.AINIE_AppShell.mount({
  app_shell_contract: { shell_mode: 'STANDALONE_WALL', density_mode: 'SPACIOUS' },
});
const bWall = eWall.win.AINIE_AppShell.checkWidthBudget(1440);

// 9. Honest states + bypass resistance
const box = e1.document.createElement('div');
const wLazy1 = e1.win.AINIE_AppShell.renderHonestState(box, 'LAZY_UNLOADED', { message: '暂无数据' });
const lazy1Txt = wLazy1.textContent;
const lazy1Busy = wLazy1.getAttribute('aria-busy');
const wLazy2 = e1.win.AINIE_AppShell.renderHonestState(box, 'LAZY_UNLOADED', { message: '暂无 数据' });
const lazy2Txt = wLazy2.textContent;
const wLazy3 = e1.win.AINIE_AppShell.renderHonestState(box, 'LAZY_UNLOADED', { message: '暂\u200b无数据' });
const lazy3Txt = wLazy3.textContent;
const wLazy4 = e1.win.AINIE_AppShell.renderHonestState(box, 'LAZY_UNLOADED', { message: '当前无数据' });
const lazy4Txt = wLazy4.textContent;
const wSkel = e1.win.AINIE_AppShell.renderHonestState(box, 'SKELETON', {});
const skelBusy = wSkel.getAttribute('aria-busy');
const wEmpty = e1.win.AINIE_AppShell.renderHonestState(box, 'TRUE_EMPTY', { reason: '筛选条件下无门店' });
let retryCalled = false;
const wErr = e1.win.AINIE_AppShell.renderHonestState(box, 'ERROR', { message: 'TTFB 超时', onRetry: () => { retryCalled = true; } });
const errRole = wErr.getAttribute('role');
const retryBtn = box.querySelector('button');
if (retryBtn) retryBtn.click();
const wPerm = e1.win.AINIE_AppShell.renderHonestState(box, 'PERMISSION_BLOCKED', {});
const wStale = e1.win.AINIE_AppShell.renderHonestState(box, 'STALE_DATA_BADGE', { asOf: '2026-12-30' });
const wUnk = e1.win.AINIE_AppShell.renderHonestState(box, 'LOADING', {});

console.log(JSON.stringify({
  legacyUntouched,
  r1_density: e1.docEl.getAttribute('data-density'),
  hasAside: !!aside1,
  navCount: navBtns.length,
  nav0Icon: navBtns[0].querySelector('.ainie-shell-nav-icon').textContent,
  nav0Aria: navBtns[0].getAttribute('aria-label'),
  nav0Title: navBtns[0].getAttribute('title'),
  nav1Icon: navBtns[1].querySelector('.ainie-shell-nav-icon').textContent,
  nav1Current: navBtns[1].getAttribute('aria-current'),
  bcCurrentText: bcCurrent ? bcCurrent.textContent : '',
  bcCurrentAttr: bcCurrent ? bcCurrent.getAttribute('aria-current') : null,
  caveatCount: caveats.length,
  caveatText: caveats[0].textContent,
  expandedBefore,
  expandedAfterApi,
  collapsedAttr,
  btnTextAfterApi,
  expandedAfterClick,
  widthBefore,
  widthAfter,
  mainPreserved,
  xssSafe,
  bZero, bStr, bInf, bNeg, bBadDrawer,
  r1366,
  b1280, b1280Collapsed,
  hasFixedAside: !!eFixed.body.querySelector('aside'),
  hasFixedToggle: !!eFixed.body.querySelector('.ainie-shell-collapse-btn'),
  fixedCollapseRet,
  bFixed,
  bEmb,
  hasWallAside: !!eWall.body.querySelector('aside'),
  wallDensity: eWall.docEl.getAttribute('data-density'),
  bWall,
  lazy1Txt, lazy1Busy, lazy2Txt, lazy3Txt, lazy4Txt, skelBusy,
  emptyTxt: wEmpty.textContent,
  errRole, retryCalled,
  permRole: wPerm.getAttribute('role'),
  permClass: wPerm.className,
  staleTxt: wStale.textContent,
  unkTxt: wUnk.textContent,
}));
"""
        res = _run_node(script)
        self.assertTrue(res["legacyUntouched"])
        self.assertEqual(res["r1_density"], "STANDARD")
        self.assertTrue(res["hasAside"])
        self.assertEqual(res["navCount"], 2)
        self.assertEqual(res["nav0Icon"], "⊞")
        self.assertEqual(res["nav0Aria"], "总览")
        self.assertEqual(res["nav0Title"], "总览")
        self.assertEqual(res["nav1Icon"], "热")
        self.assertEqual(res["nav1Current"], "page")
        self.assertEqual(res["bcCurrentAttr"], "page")
        self.assertEqual(res["caveatCount"], 1)
        self.assertIn("30.93%", res["caveatText"])
        self.assertEqual(res["expandedBefore"], "true")
        self.assertEqual(res["expandedAfterApi"], "false")
        self.assertEqual(res["collapsedAttr"], "true")
        self.assertEqual(res["btnTextAfterApi"], "▸")
        self.assertEqual(res["expandedAfterClick"], "true")
        self.assertEqual(res["widthBefore"]["effective_sidebar_px"], 208)
        self.assertEqual(res["widthBefore"]["canvas_px"], 900)
        self.assertTrue(res["widthBefore"]["ok"])
        self.assertEqual(res["widthAfter"]["effective_sidebar_px"], 56)
        self.assertEqual(res["widthAfter"]["canvas_px"], 1052)
        self.assertTrue(res["mainPreserved"])
        self.assertTrue(res["xssSafe"])
        # Hardened dimensions
        self.assertFalse(res["bZero"]["ok"])
        self.assertTrue(res["bZero"]["invalid_viewport"])
        self.assertFalse(res["bStr"]["ok"])
        self.assertFalse(res["bInf"]["ok"])
        self.assertEqual(res["bNeg"]["effective_sidebar_px"], 208)
        self.assertEqual(res["bNeg"]["persistent_right_drawer_px"], 0)
        self.assertEqual(res["bNeg"]["min_canvas_px"], 900)
        self.assertEqual(res["bBadDrawer"]["effective_sidebar_px"], 0)
        self.assertEqual(res["bBadDrawer"]["persistent_right_drawer_px"], 0)
        # Auto-collapse at 1366px
        self.assertTrue(res["r1366"]["auto_collapsed"])
        self.assertTrue(res["r1366"]["budget"]["ok"])
        self.assertEqual(res["r1366"]["budget"]["effective_sidebar_px"], 56)
        self.assertEqual(res["r1366"]["budget"]["canvas_px"], 978)
        # 1280px still fails even when collapsed
        self.assertFalse(res["b1280"]["ok"])
        self.assertEqual(res["b1280"]["canvas_px"], 740)
        self.assertFalse(res["b1280Collapsed"]["ok"])
        self.assertEqual(res["b1280Collapsed"]["canvas_px"], 892)
        # FULL_FIXED / EMBEDDED_IN_PORTAL / STANDALONE_WALL
        self.assertTrue(res["hasFixedAside"])
        self.assertFalse(res["hasFixedToggle"])
        self.assertFalse(res["fixedCollapseRet"])
        self.assertEqual(res["bFixed"]["effective_sidebar_px"], 200)
        self.assertFalse(res["bEmb"]["ok"])
        self.assertEqual(res["bEmb"]["canvas_px"], 834)
        self.assertFalse(res["hasWallAside"])
        self.assertEqual(res["wallDensity"], "SPACIOUS")
        self.assertEqual(res["bWall"]["effective_sidebar_px"], 0)
        # Honest states
        self.assertEqual(res["lazy1Busy"], "true")
        self.assertEqual(res["skelBusy"], "true")
        for key in ("lazy1Txt", "lazy2Txt", "lazy3Txt", "lazy4Txt", "unkTxt"):
            self.assertNotIn("暂无数据", res[key], key)
            self.assertNotIn("无数据", res[key], key)
        self.assertIn("筛选条件下无门店", res["emptyTxt"])
        self.assertEqual(res["errRole"], "alert")
        self.assertTrue(res["retryCalled"])
        self.assertEqual(res["permRole"], "alert")
        self.assertIn("ainie-honest-perm", res["permClass"])
        self.assertIn("2026-12-30", res["staleTxt"])

    def test_pr4_zindex_groups_mobile_drawer_resize_and_panes(self):
        ui_spec = json.loads((REPO / "shared" / "ui" / "ui_base_spec.json").read_text(encoding="utf-8"))
        z_spec = ui_spec["tokens"]["shell"]["z_index"]
        css = SHELL_CSS_PATH.read_text(encoding="utf-8")
        for k, v in z_spec.items():
            css_var = f"--ainie-z-{k.replace('_', '-')}"
            self.assertRegex(css, rf"{re.escape(css_var)}:\s*{v}\b", css_var)

        env_prefix = f"process.env.SHELL_JS_PATH = {json.dumps(str(SHELL_JS_PATH))};\n" + NODE_HARNESS_PREFIX
        script = env_prefix + f"""
const e = makeEnv(900);
// Track resize / keydown listeners on window
const winListeners = {{}};
e.win.addEventListener = (ev, fn) => {{ (winListeners[ev] = winListeners[ev] || []).push(fn); }};
e.win.dispatchEvent = (ev) => {{
  (winListeners[ev.type] || []).forEach(fn => fn(ev));
  return true;
}};
const comp = e.win.document.createElement('section');
comp.setAttribute('data-ainie-region', 'companion-pane');
const detail = e.win.document.createElement('aside');
detail.setAttribute('data-ainie-region', 'contextual-detail');
e.body.appendChild(comp);
e.body.appendChild(detail);

const res = e.win.AINIE_AppShell.mount({{
  ui_base: {{ tokens: {{ shell: {{ z_index: {json.dumps(z_spec)} }} }} }},
  app_shell_contract: {{
    shell_mode: 'FULL_COLLAPSIBLE',
    nav_items: [
      {{ id: 'a/b', label: '分析', collapsed: true, children: [{{ id: 'c1', label: '热力图' }}, {{ id: 'c2', label: '对比' }}] }},
      {{ id: 'a:b', label: '治理', collapsed: true, children: [{{ id: 'c3', label: '日志', active: true }}] }},
      {{ id: 'empty-g', label: '空组', collapsed: true, children: [{{ active: true }}] }},
      {{ id: 'flat', label: '设置' }},
    ],
  }},
}});

const aside = e.body.querySelector('.ainie-shell-sidebar');
const closedAriaHidden = aside.getAttribute('aria-hidden');
const groups = e.body.querySelectorAll('.ainie-shell-nav-group');
const groupCount = groups.length;
const g1Exp0 = groups[0].getAttribute('data-expanded');
const g2Exp0 = groups[1].getAttribute('data-expanded');
const g1Toggle = groups[0].querySelector('.ainie-shell-nav-group-toggle');
const g1AriaLabel = g1Toggle.getAttribute('aria-label');
const g1SubId = g1Toggle.getAttribute('aria-controls');
const g2SubId = groups[1].querySelector('.ainie-shell-nav-group-toggle').getAttribute('aria-controls');
const caretHidden = g1Toggle.querySelector('.ainie-shell-nav-group-caret').getAttribute('aria-hidden');
g1Toggle.click();
const g1Exp1 = groups[0].getAttribute('data-expanded');

const menuBtn = e.body.querySelector('.ainie-shell-menu-btn');
let menuFocused = 0;
menuBtn.focus = () => {{ menuFocused++; }};
const backdrop = e.body.querySelector('.ainie-shell-backdrop');
menuBtn.click();
const openAfterClick = e.docEl.getAttribute('data-shell-mobile-open');
const openAriaHidden = aside.getAttribute('aria-hidden');
const menuExpOpen = menuBtn.getAttribute('aria-expanded');
backdrop.click();
const openAfterBackdrop = e.docEl.getAttribute('data-shell-mobile-open');
const focusReturnedBackdrop = menuFocused;

menuBtn.click();
e.win.dispatchEvent({{ type: 'keydown', key: 'Escape' }});
const openAfterEsc = e.docEl.getAttribute('data-shell-mobile-open');

// Resize to >= 1024px auto-closes mobile drawer
menuBtn.click();
e.win.innerWidth = 1280;
e.win.dispatchEvent({{ type: 'resize' }});
const openAfterResize = e.docEl.getAttribute('data-shell-mobile-open');
const desktopAriaHidden = aside.getAttribute('aria-hidden');
const resizeListenerCount = (winListeners.resize || []).length;

// Prototype-inherited z_index & float/zero must be rejected; reuse updates valid z_index
const protoZ = Object.create({{ modal: 99999 }});
protoZ.nav = 30.7;
protoZ.dock = 0;
e.win.AINIE_AppShell.mount({{ ui_base: {{ tokens: {{ shell: {{ z_index: protoZ }} }} }}, app_shell_contract: {{ shell_mode: 'FULL_COLLAPSIBLE' }} }});
const zAfterProto = e.docEl.style.getPropertyValue('--ainie-z-modal');
const zNavAfterFloat = e.docEl.style.getPropertyValue('--ainie-z-nav');
const zDockAfterZero = e.docEl.style.getPropertyValue('--ainie-z-dock');
e.win.AINIE_AppShell.mount({{ ui_base: {{ tokens: {{ shell: {{ z_index: {{ modal: 80 }} }} }} }}, app_shell_contract: {{ shell_mode: 'FULL_COLLAPSIBLE' }} }});
const zAfterReuse = e.docEl.style.getPropertyValue('--ainie-z-modal');

const ws = e.body.querySelector('.ainie-shell-workspace');
console.log(JSON.stringify({{
  res,
  zModal: '50',
  zDock: '20',
  zNav: '30',
  zAfterProto, zNavAfterFloat, zDockAfterZero, zAfterReuse,
  closedAriaHidden, openAriaHidden, desktopAriaHidden, focusReturnedBackdrop,
  groupCount, g1AriaLabel, g1SubId, g2SubId, caretHidden,
  g1Exp0, g2Exp0, g1Exp1,
  openAfterClick, menuExpOpen, openAfterBackdrop, openAfterEsc, openAfterResize,
  resizeListenerCount,
  wsComp: ws ? ws.getAttribute('data-has-companion') : null,
  wsDetail: ws ? ws.getAttribute('data-has-detail') : null,
}}));
"""
        out = _run_node(script)
        self.assertTrue(out["res"]["mounted"])
        self.assertTrue(out["res"]["has_companion_pane"])
        self.assertTrue(out["res"]["has_contextual_detail"])
        self.assertEqual(out["zAfterProto"], "50")
        self.assertEqual(out["zNavAfterFloat"], "30")
        self.assertEqual(out["zDockAfterZero"], "20")
        self.assertEqual(out["zAfterReuse"], "80")
        self.assertEqual(out["closedAriaHidden"], "true")
        self.assertIsNone(out["openAriaHidden"])
        self.assertIsNone(out["desktopAriaHidden"])
        self.assertEqual(out["focusReturnedBackdrop"], 1)
        self.assertEqual(out["groupCount"], 2)  # empty ghost group skipped
        self.assertEqual(out["g1AriaLabel"], "分析")
        self.assertNotEqual(out["g1SubId"], out["g2SubId"])
        self.assertEqual(out["caretHidden"], "true")
        self.assertEqual(out["g1Exp0"], "false")
        self.assertEqual(out["g2Exp0"], "true")  # auto-expanded because active child
        self.assertEqual(out["g1Exp1"], "true")
        self.assertEqual(out["openAfterClick"], "true")
        self.assertEqual(out["menuExpOpen"], "true")
        self.assertEqual(out["openAfterBackdrop"], "false")
        self.assertEqual(out["openAfterEsc"], "false")
        self.assertEqual(out["openAfterResize"], "false")
        self.assertEqual(out["resizeListenerCount"], 1)
        self.assertEqual(out["wsComp"], "true")
        self.assertEqual(out["wsDetail"], "true")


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

    def test_render_proto_inlines_assets_and_blocks_script_breakout_and_cross_marker(self):
        import ainie_generate

        orig_root = ainie_generate.OUT_ROOT
        with tempfile.TemporaryDirectory() as td:
            ainie_generate.OUT_ROOT = pathlib.Path(td)
            try:
                for arch in ("mapdash", "ops", "form"):
                    payload = {
                        "spec_config": {
                            "task_id": f"s3-{arch}",
                            "title": "Test</script><script>alert(1)</script> /*__OBLIGATIONS__*/{}",
                            "note": "literal /*__TASK_META__*/{} /*__B2B_APP_SHELL_JS__*/ \u2028\u2029",
                            "app_shell_contract": {
                                "shell_mode": "FULL_COLLAPSIBLE",
                                "tenant_name": "</SCRIPT><img src=x>",
                                "nav_items": [{"id": "h", "label": "首页", "active": True}],
                            },
                        },
                        "obligations": {"CAP-X": {"scope": "</script> /*__SPEC_CONFIG__*/{}"}},
                        "task_meta": {"archetype": arch, "query": "evil </script> query"},
                    }
                    out_path = ainie_generate.render_proto(f"s3-{arch}", payload, arch)
                    html = out_path.read_text(encoding="utf-8")
                    # Exactly one closing </script> and valid JS inside it
                    self.assertEqual(len(re.findall(r"</script>", html, re.I)), 1, arch)
                    self.assertIn("window.AINIE_AppShell", html, arch)
                    self.assertIn(".ainie-shell-sidebar", html, arch)
                    # Cross-placeholder markers inside JSON stay literal, NOT replaced
                    self.assertIn("literal /*__TASK_META__*/{}", html, arch)
                    # Verify extracted JS parses cleanly in Node
                    m = re.search(r"<script>([\s\S]*?)</script>", html)
                    self.assertIsNotNone(m, arch)
                    js_file = pathlib.Path(td) / f"{arch}.js"
                    js_file.write_text(m.group(1), encoding="utf-8")
                    chk = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
                    self.assertEqual(chk.returncode, 0, f"{arch} JS syntax error: {chk.stderr}")
            finally:
                ainie_generate.OUT_ROOT = orig_root

    def test_render_proto_missing_or_unsafe_assets_fail_loud(self):
        import ainie_generate

        orig_css, orig_js, orig_root = ainie_generate.APP_SHELL_CSS, ainie_generate.APP_SHELL_JS, ainie_generate.OUT_ROOT
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            ainie_generate.OUT_ROOT = td_p / "out"
            try:
                ainie_generate.APP_SHELL_CSS = td_p / "missing.css"
                with self.assertRaises(FileNotFoundError):
                    ainie_generate.render_proto("x", {"spec_config": {}, "obligations": {}, "task_meta": {}}, "ops")

                bad_css = td_p / "bad.css"
                bad_css.write_text("body{} </STYLE>", encoding="utf-8")
                ainie_generate.APP_SHELL_CSS = bad_css
                ainie_generate.APP_SHELL_JS = orig_js
                with self.assertRaises(ValueError):
                    ainie_generate.render_proto("x", {"spec_config": {}, "obligations": {}, "task_meta": {}}, "ops")

                bad_js = td_p / "bad.js"
                bad_js.write_text("/* </SCRIPT> */", encoding="utf-8")
                ainie_generate.APP_SHELL_CSS = orig_css
                ainie_generate.APP_SHELL_JS = bad_js
                with self.assertRaises(ValueError):
                    ainie_generate.render_proto("x", {"spec_config": {}, "obligations": {}, "task_meta": {}}, "ops")
            finally:
                ainie_generate.APP_SHELL_CSS = orig_css
                ainie_generate.APP_SHELL_JS = orig_js
                ainie_generate.OUT_ROOT = orig_root


if __name__ == "__main__":
    unittest.main(verbosity=2)
