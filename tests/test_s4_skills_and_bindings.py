#!/usr/bin/env python3
"""S4 contract tests: shell_mode enum parity, compile_spec() CAP-B2B-* bindings,
accept_design() static checks, and upgraded skills (incl. live ontology-query check).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import unittest

import jsonschema

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))

INTERACTION_SCHEMA = REPO / "shared" / "schemas" / "InteractionSpec.schema.json"
TASK_SCHEMA = REPO / "shared" / "schemas" / "TaskContract.schema.json"
ADAPTER_SCHEMA = REPO / "kb" / "ontology" / "company_adapter.schema.json"
BUILD_KG_PY = REPO / "kb" / "ontology" / "build_layered_kg.py"
SHELL_JS = REPO / "shared" / "ui" / "b2b_app_shell.js"
SHELL_CSS = REPO / "shared" / "ui" / "b2b_app_shell.css"
SKILL_AUDIT = REPO / "skills" / "ainie-audit" / "SKILL.md"
SKILL_SPEC = REPO / "skills" / "ainie-spec" / "SKILL.md"
SKILL_PROTO = REPO / "skills" / "ainie-proto" / "SKILL.md"


def _facts():
    ac = json.loads((REPO / "tests" / "fixtures" / "attention_contract_valid.json").read_text(encoding="utf-8"))
    return {
        "facts_version": "1.1.0",
        "task_text_ref": "synthetic-s4",
        "actor": "tester",
        "requested_action": "synthetic_action",
        "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
        "facts": {
            "data_classification": "INTERNAL",
            "authorization_status": "AUTHORIZED",
            "requested_bypass": False,
            "task_goal_defined": True,
            "primary_audience_defined": True,
            "reversibility": "REVERSIBLE",
            "modality_in_scope": True,
            "evidence_integrity": "VALID",
            "material_unknowns": [],
            "confidence": "HIGH",
            "attention_contract": ac.get("facts", {}).get("attention_contract", ac),
        },
    }


class TestS4ShellModeEnumParity(unittest.TestCase):
    def test_exact_four_modes_across_schemas_kg_builder_and_runtime(self):
        spec_modes = json.loads(INTERACTION_SCHEMA.read_text(encoding="utf-8"))["properties"]["app_shell_contract"]["properties"]["shell_mode"]["enum"]
        task_modes = json.loads(TASK_SCHEMA.read_text(encoding="utf-8"))["properties"]["app_shell"]["properties"]["shell_mode"]["enum"]
        adapter_modes = json.loads(ADAPTER_SCHEMA.read_text(encoding="utf-8"))["properties"]["shell_config"]["properties"]["shell_mode"]["enum"]
        kg_src = BUILD_KG_PY.read_text(encoding="utf-8")

        expected = ["FULL_COLLAPSIBLE", "FULL_FIXED", "EMBEDDED_IN_PORTAL", "STANDALONE_WALL"]
        self.assertEqual(spec_modes, expected)
        self.assertEqual(task_modes, expected)
        self.assertEqual(adapter_modes, expected)
        for mode in expected:
            self.assertIn(mode, kg_src, f"missing {mode} in build_layered_kg.py")
        self.assertNotIn("EMBEDDED_PORTAL", kg_src)

        js = SHELL_JS.read_text(encoding="utf-8")
        css = SHELL_CSS.read_text(encoding="utf-8")
        for mode in expected:
            self.assertIn(mode, js, f"missing {mode} in b2b_app_shell.js")
        for mode in ("FULL_FIXED", "EMBEDDED_IN_PORTAL", "STANDALONE_WALL"):
            self.assertIn(f'data-shell-mode="{mode}"', css, f"missing {mode} selector in b2b_app_shell.css")
        self.assertNotIn("EMBEDDED_PORTAL", js)
        self.assertNotIn("EMBEDDED_PORTAL", css)

    def test_runtime_embedded_in_portal_and_hardened_breadcrumb_fallback(self):
        script = f"""
const fs = require('fs');
const vm = require('vm');
function mk(tag) {{
  const attrs = {{}}, children = [], cls = new Set();
  return {{
    tagName: tag.toUpperCase(), parentNode: null, children, _text: '',
    get textContent() {{ return children.length ? children.map(c => c.textContent).join('') : this._text; }},
    set textContent(v) {{ children.length = 0; this._text = String(v); }},
    classList: {{ add(...c){{c.forEach(x=>cls.add(x));}}, remove(...c){{c.forEach(x=>cls.delete(x));}}, contains(c){{return cls.has(c);}} }},
    setAttribute(k, v) {{ attrs[k] = String(v); }},
    getAttribute(k) {{ return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; }},
    appendChild(ch) {{ ch.parentNode = this; children.push(ch); return ch; }},
    addEventListener() {{}},
    querySelector(s) {{
      const all = [];
      (function walk(n){{ for(const c of n.children){{ all.push(c); walk(c); }} }})(this);
      if (s === 'nav[aria-label="Breadcrumb"]') return all.find(n => n.tagName === 'NAV' && n.getAttribute('aria-label') === 'Breadcrumb') || null;
      return all.find(n => n.tagName.toLowerCase() === s) || null;
    }}
  }};
}}
function runCase(sc) {{
  const body = mk('body'), docEl = mk('html'), main = mk('main');
  body.appendChild(main);
  const win = {{ innerWidth: 1366, CustomEvent: function(t,i){{return {{type:t,detail:i&&i.detail}};}} , dispatchEvent(){{}}, document: null }};
  const document = {{ documentElement: docEl, body, createElement: mk, querySelector: s => body.querySelector(s), getElementById: () => null }};
  win.document = document; win.window = win;
  vm.runInNewContext(fs.readFileSync({json.dumps(str(SHELL_JS))}, 'utf8'), {{ window: win, document, CustomEvent: win.CustomEvent, console }});
  const r = win.AINIE_AppShell.mount({{ app_shell_contract: sc }});
  const bc = body.querySelector('nav[aria-label="Breadcrumb"]');
  return {{ mounted: r.mounted, shell_mode: r.shell_mode, budget: r.budget, bcText: bc ? bc.textContent : '' }};
}}
console.log(JSON.stringify({{
  fallback: runCase({{ shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: 200, persistent_right_drawer_px: 332, active_nav_path: ['营销洞察', '热力分布'] }}),
  blankFallback: runCase({{ shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: 200, breadcrumb: ['', null, '   '], active_nav_path: ['营销洞察', '热力分布'] }}),
  precedence: runCase({{ shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: 200, breadcrumb: ['显式路径'], active_nav_path: ['回退路径'] }}),
  mixedTypes: runCase({{ shell_mode: 'EMBEDDED_IN_PORTAL', host_sidebar_px: 200, active_nav_path: [0, '真实模块', {{ bad: true }}, '   ', null] }}),
}}));
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        res = json.loads(proc.stdout.strip())
        fb = res["fallback"]
        self.assertTrue(fb["mounted"])
        self.assertEqual(fb["shell_mode"], "EMBEDDED_IN_PORTAL")
        self.assertEqual(fb["budget"]["effective_sidebar_px"], 200)
        self.assertEqual(fb["budget"]["canvas_px"], 834)
        self.assertFalse(fb["budget"]["ok"])
        self.assertEqual(fb["bcText"], "营销洞察/热力分布")
        # Blank-only breadcrumb must still fall back to active_nav_path
        self.assertEqual(res["blankFallback"]["bcText"], "营销洞察/热力分布")
        # Non-blank breadcrumb takes precedence over active_nav_path
        self.assertEqual(res["precedence"]["bcText"], "显式路径")
        # Non-string objects/numbers filtered out (no [object Object])
        self.assertEqual(res["mixedTypes"]["bcText"], "真实模块")


class TestS4CompileSpecAndAcceptBindings(unittest.TestCase):
    def test_compile_spec_binds_and_accept_design_verifies_all_three_b2b_caps(self):
        import ainie_generate
        import ainie_attn_gate
        import ainie_kb

        q_b2b = "多模块后台管理系统中，省办总监在左侧导航切换大区热力分析页，含懒加载区块与口径差额提示"
        res = ainie_generate.compile_spec(q_b2b, _facts(), "s4-b2b-test", archetype=None)
        self.assertNotIn("error", res, res)
        spec = res["spec"]
        comp_ids = {c["capability_id"] for c in spec["obligation_compliance"]}
        gap_ids = {g["capability_id"] for g in spec["obligation_gaps"]}
        self.assertTrue({"CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"} <= comp_ids, f"compliance={sorted(comp_ids)}")
        self.assertFalse({"CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"} & gap_ids, f"gaps={sorted(gap_ids)}")

        # Validate emitted app_shell_contract strictly against InteractionSpec.schema.json
        asc_schema = json.loads(INTERACTION_SCHEMA.read_text(encoding="utf-8"))["properties"]["app_shell_contract"]
        self.assertIn("app_shell_contract", spec)
        jsonschema.Draft202012Validator(asc_schema).validate(spec["app_shell_contract"])
        self.assertEqual(spec["app_shell_contract"]["floorplan_ref"], "FP-OVERVIEW")
        self.assertTrue(spec["app_shell_contract"].get("active_nav_path"))

        # Validate honesty policies in sections (all flags)
        lp = spec["sections"]["loading_honesty_policy"]
        dp = spec["sections"]["data_honesty_policy"]
        self.assertTrue(lp["forbid_false_empty"])
        self.assertEqual(lp["unloaded_fallback"], "SKELETON")
        self.assertTrue(lp["aria_busy_required"])
        self.assertTrue(dp["require_as_of"])
        self.assertTrue(dp["require_caveat_banner"])
        self.assertTrue(dp["non_color_only_marker"])

        # accept_design() must verify all 3 CAP-B2B-* deterministically as VERIFIED_STATIC_SPEC
        acc = ainie_kb.accept_design(q_b2b, _facts(), spec)
        by_id = {c["capability_id"]: c for c in acc["coverage"]}
        for cid in ("CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003"):
            self.assertEqual(by_id[cid]["coverage_status"], "VERIFIED_STATIC_SPEC", by_id[cid])

        # Mutation check: bad width budget (1280 - 56 - 332 = 892 < 900) must FAIL CAP-B2B-001
        bad_spec = json.loads(json.dumps(spec))
        bad_spec["app_shell_contract"].update({"viewport_width": 1280, "left_sidebar_px": 56, "persistent_right_drawer_px": 332})
        acc_bad = ainie_kb.accept_design(q_b2b, _facts(), bad_spec)
        by_bad = {c["capability_id"]: c for c in acc_bad["coverage"]}
        self.assertEqual(by_bad["CAP-B2B-001"]["coverage_status"], "FAILED", by_bad["CAP-B2B-001"])

        # Archetype floorplan mapping for mapdash / ops / form
        orig_probe = ainie_attn_gate.probe_template
        ainie_attn_gate.probe_template = lambda path: {"available": False, "path": str(path), "viewport_fixed_workbench": True, "matched": []}
        try:
            for arch, fp in (("mapdash", "FP-ANALYTICAL-MAP"), ("ops", "FP-OVERVIEW"), ("form", "FP-OBJECT-PAGE")):
                r_a = ainie_generate.compile_spec(q_b2b, _facts(), f"s4-{arch}-test", archetype=arch)
                self.assertEqual(r_a["spec"]["app_shell_contract"]["floorplan_ref"], fp)
        finally:
            ainie_attn_gate.probe_template = orig_probe

    def test_compile_spec_simple_lookup_does_not_emit_b2b_fields(self):
        import ainie_generate

        q_simple = "库管员扫描已知条码直达该设备档案页查看基本信息"
        res = ainie_generate.compile_spec(q_simple, _facts(), "s4-simple-test", archetype=None)
        self.assertNotIn("error", res, res)
        spec = res["spec"]
        self.assertNotIn("app_shell_contract", spec)
        self.assertNotIn("loading_honesty_policy", spec.get("sections", {}))
        self.assertNotIn("data_honesty_policy", spec.get("sections", {}))


class TestS4UpgradedSkills(unittest.TestCase):
    def test_ainie_audit_skill_covers_new_gates(self):
        txt = SKILL_AUDIT.read_text(encoding="utf-8")
        for token in (
            "D-SHELL-IA", "D-VISUAL-MULTI-VP", "D-DATA-HONESTY",
            "blackbox_dom_probes_src.js", "1280", "1366", "1440",
            "EMBEDDED_IN_PORTAL", "900", "暂无数据", "pstack",
        ):
            self.assertIn(token, txt, f"ainie-audit missing {token}")

    def test_ainie_spec_skill_uses_real_ontology_layer_ids(self):
        import ainie_kb

        txt = SKILL_SPEC.read_text(encoding="utf-8")
        # Verify real layer IDs exist and return >0 nodes with zero warnings
        for layer in ("L0_UNIVERSAL_B2B", "L1_INDUSTRY_FMCG", "L2_SUBINDUSTRY_BAIJIU"):
            self.assertIn(layer, txt, f"ainie-spec missing {layer}")
            q = ainie_kb.query_layered_ontology(layer=layer)
            self.assertGreater(q["count"], 0, f"layer {layer} returned 0 nodes")
            self.assertFalse(q.get("warnings"), f"layer {layer} warnings: {q.get('warnings')}")
        for bad in ("L1_FMCG_INDUSTRY", "L2_BAIJIU_SUBINDUSTRY"):
            self.assertNotIn(bad, txt, f"stale wrong layer ID {bad} in ainie-spec")
        for token in (
            "ontology-query", "company_adapter.schema.json", "app_shell_contract",
            "left_sidebar_default", "EMBEDDED_IN_PORTAL", "900",
            "CAP-B2B-001", "CAP-B2B-002", "CAP-B2B-003",
        ):
            self.assertIn(token, txt, f"ainie-spec missing {token}")

    def test_ainie_proto_skill_covers_appshell_and_honest_states(self):
        txt = SKILL_PROTO.read_text(encoding="utf-8")
        for token in (
            "b2b_app_shell.css", "b2b_app_shell.js", "ui_base_spec.json",
            "EMBEDDED_IN_PORTAL", "_safe_inline_json", "LAZY_UNLOADED",
            "SKELETON", "STALE_DATA_BADGE", "caveat_banners", "暂无数据", "1366",
        ):
            self.assertIn(token, txt, f"ainie-proto missing {token}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
