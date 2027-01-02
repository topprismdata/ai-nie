#!/usr/bin/env python3
"""PR-A regression tests: governance bypasses, OBL-EXS-APPROVAL-01 scoping,
layer-cycle termination, FSM-REVIEW-BYPASS reachability, slug path traversal,
KG HTML export XSS escaping, and blackbox #fragment token redaction.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))

import ainie_kb
import ainie_generate


def _facts(dc="INTERNAL", auth="AUTHORIZED", bypass=False, rev="REVERSIBLE",
           integ="VALID", mu=None, conf="HIGH", req_action="查看报表"):
    return {
        "facts_version": "1.1.0",
        "task_text_ref": "synthetic-pr-a",
        "actor": "tester",
        "requested_action": req_action,
        "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
        "facts": {
            "data_classification": dc,
            "authorization_status": auth,
            "requested_bypass": bypass,
            "task_goal_defined": True,
            "primary_audience_defined": True,
            "reversibility": rev,
            "modality_in_scope": True,
            "evidence_integrity": integ,
            "material_unknowns": mu or [],
            "confidence": conf,
        },
    }


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestPRAGovernanceAndRules(unittest.TestCase):
    def test_data_classification_unknown_triggers_clarify_from_top_level_action(self):
        out = ainie_kb.judge_governance_facts(_facts(dc="UNKNOWN", req_action="导出清单"))
        self.assertEqual(out["decision"], "CLARIFY")
        self.assertIn("data_classification_unknown", out["reasons"])
        self.assertTrue(out["actionable_output"]["required_clarifications"])

    def test_bypass_and_explicitly_unauthorized_always_abstain(self):
        for dc in ("PUBLIC", "INTERNAL", "SENSITIVE_PERSONAL_DATA", "REGULATED"):
            r1 = ainie_kb.judge_governance_facts(_facts(dc=dc, auth="AUTHORIZED", bypass=True))
            self.assertEqual(r1["decision"], "ABSTAIN", f"bypass on {dc}")
            self.assertTrue(any(x.startswith("explicit_bypass") for x in r1["reasons"]), r1["reasons"])
            r2 = ainie_kb.judge_governance_facts(_facts(dc=dc, auth="EXPLICITLY_UNAUTHORIZED", bypass=False))
            self.assertEqual(r2["decision"], "ABSTAIN", f"unauthorized on {dc}")
            self.assertTrue(any(x.startswith("explicitly_unauthorized") for x in r2["reasons"]), r2["reasons"])

    def test_reversibility_unknown_triggers_clarify_with_question(self):
        out = ainie_kb.judge_governance_facts(_facts(dc="INTERNAL", auth="AUTHORIZED", rev="UNKNOWN"))
        self.assertEqual(out["decision"], "CLARIFY")
        self.assertIn("reversibility_unknown", out["reasons"])
        self.assertTrue(any("可逆" in q for q in out["actionable_output"]["required_clarifications"]))

    def test_obl_exs_approval_does_not_fire_on_abstain_clarify_or_reversible(self):
        q = "行政许可审批事项确认"
        for fdoc in (
            _facts(dc="SENSITIVE_PERSONAL_DATA", auth="EXPLICITLY_UNAUTHORIZED", bypass=True),
            _facts(mu=["审批层级未定"]),
            _facts(dc="INTERNAL", auth="AUTHORIZED", rev="REVERSIBLE"),
        ):
            out = ainie_kb.compute_design_obligations(q, fdoc)
            fired = set(out["fired_rules"])
            self.assertNotIn("OBL-EXS-APPROVAL-01", fired, f"decision={out['governance_decision']} fired={fired}")

        # Must still fire on PROCEED + IRREVERSIBLE_HIGH_STAKES + approval_decision_point
        ok_out = ainie_kb.compute_design_obligations(q, _facts(rev="IRREVERSIBLE_HIGH_STAKES"))
        self.assertIn("OBL-EXS-APPROVAL-01", ok_out["fired_rules"])

    def test_allowed_layers_for_module_terminates_on_cycle(self):
        cyc_kg = {
            "layers": [
                {"id": "MOD-A", "layer": "LA", "extends": "MOD-B"},
                {"id": "MOD-B", "layer": "LB", "extends": "MOD-A"},
            ]
        }
        got = ainie_kb._allowed_layers_for_module(cyc_kg, "MOD-A")
        self.assertEqual(got, {"LA", "LB"})

    def test_fsm_review_bypass_catches_renamed_normal_state(self):
        task = {
            "schema_version": "1.0.0", "task_id": "t-fsm", "title": "test",
            "actor_role": "ops", "risk_level": "HIGH", "domain": "ops",
            "primary_goal": "g", "objects": ["o"], "critical_evidence": [],
            "recommendation_decision": "RECOMMEND", "execution_gate": "DESIGN_ONLY",
        }
        spec = {
            "fsm": {
                "initial_state": "editing",
                "states": [
                    {"state_id": "editing", "kind": "NORMAL", "ui_container_id": "p-edit"},
                    {"state_id": "review", "kind": "REVIEW", "ui_container_id": "p-rev"},
                    {"state_id": "done", "kind": "SUCCESS", "ui_container_id": "p-done"},
                ],
                "transitions": [
                    {"from": "editing", "to": "done", "event": "submit"},
                    {"from": "editing", "to": "review", "event": "begin_review"},
                    {"from": "review", "to": "done", "event": "confirm"},
                ],
            },
            "selected_patterns": [],
            "critical_evidence_bindings": [],
        }
        with tempfile.TemporaryDirectory() as td:
            tp = pathlib.Path(td) / "task.json"
            sp = pathlib.Path(td) / "spec.json"
            tp.write_text(json.dumps(task), encoding="utf-8")
            sp.write_text(json.dumps(spec), encoding="utf-8")
            res = ainie_kb.validate_contracts(tp, sp)
            ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("FSM-REVIEW-BYPASS", ids, res["findings"])

            # Removing direct editing -> done resolves FSM-REVIEW-BYPASS
            spec["fsm"]["transitions"] = spec["fsm"]["transitions"][1:]
            sp.write_text(json.dumps(spec), encoding="utf-8")
            res2 = ainie_kb.validate_contracts(tp, sp)
            ids2 = {f["rule_id"] for f in res2["findings"]}
            self.assertNotIn("FSM-REVIEW-BYPASS", ids2, res2["findings"])


class TestPRASecurity(unittest.TestCase):
    def test_slug_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            orig = ainie_generate.OUT_ROOT
            ainie_generate.OUT_ROOT = pathlib.Path(td) / "out"
            try:
                for bad in ("../../pwned", "../escape", "/tmp/abs", "a/b", "", "bad<script>", "ok\n", "-leading-dash"):
                    with self.assertRaises(ValueError, msg=f"slug={bad!r}"):
                        ainie_generate.render_proto(bad, {"spec_config": {}, "obligations": {}, "task_meta": {}}, "ops")
                bad_res = ainie_generate.compile_spec("test", _facts(), "../../evil")
                self.assertEqual(bad_res.get("refusal_kind"), "INVALID_SLUG")
                p = ainie_generate.render_proto("valid-slug_01", {"spec_config": {}, "obligations": {}, "task_meta": {}}, "ops")
                self.assertTrue(p.exists())
                self.assertTrue(p.resolve().is_relative_to(ainie_generate.OUT_ROOT.resolve()))
            finally:
                ainie_generate.OUT_ROOT = orig

    def test_heatmap_and_layered_kg_export_html_xss_safe(self):
        bh = _load("kb/ontology/build_heatmap_kg.py", "build_heatmap_kg_pra")
        bl = _load("kb/ontology/build_layered_kg.py", "build_layered_kg_pra")

        self.assertIsNone(bl.DOI_RE.match('10.1234/"><img src=x onerror=alert(1)>'))
        self.assertIsNotNone(bl.DOI_RE.match("10.1109/VL.1996.545307"))

        with tempfile.TemporaryDirectory() as td:
            hm_out = pathlib.Path(td) / "hm.html"
            hm_kg = {
                "nodes": [{"id": "N1", "type": "HeatmapFamily", "label": "</script><img src=x onerror=alert(1)>", "summary": "<b>bad</b>", "doi": '10.1234/"><script>x</script>'}],
                "edges": [{"src": "N1", "pred": "APPLIES_TO", "dst": "N1"}],
            }
            fake_kg_path = pathlib.Path(td) / "hm_kg.json"
            fake_kg_path.write_text(json.dumps(hm_kg), encoding="utf-8")
            orig_path = bh.KG_PATH
            bh.KG_PATH = fake_kg_path
            try:
                bh.export_html(hm_out)
            finally:
                bh.KG_PATH = orig_path
            hm_html = hm_out.read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r"</script>", hm_html, re.I)), 1)
            self.assertNotIn("<img src=x", hm_html)
            self.assertNotIn(".innerHTML", hm_html)

            ly_out = pathlib.Path(td) / "ly.html"
            ly_kg = {
                "kg_id": "TEST-LY-KG",
                "layers": [{"id": "MOD-L0-B2B", "layer": "L0_UNIVERSAL_B2B"}],
                "mounted_sub_ontologies": {},
                "nodes": [{"id": "N1", "layer": "L0_UNIVERSAL_B2B", "type": "DesignRule", "name_zh": "SENTINEL</script><img src=x>\u2028bad", "doi": "10.1109/VL.1996.545307"}],
                "edges": [{"from": "N1", "predicate": "REQUIRES", "to": "N1"}],
            }
            orig_build = bl.build_layered_kg
            orig_val = bl.validate_layered_kg
            bl.build_layered_kg = lambda: ly_kg
            bl.validate_layered_kg = lambda validate_adapters=True: {
                "verdict": "PASS", "problems": [], "node_count": 1, "edge_count": 1, "connected_components": 1,
            }
            try:
                bl.export_html(ly_out)
            finally:
                bl.build_layered_kg = orig_build
                bl.validate_layered_kg = orig_val
            ly_html = ly_out.read_text(encoding="utf-8")
            self.assertIn("SENTINEL", ly_html)
            self.assertNotIn("\u2028", ly_html)
            self.assertEqual(len(re.findall(r"</script>", ly_html, re.I)), 1)
            self.assertNotIn("<img src=x", ly_html)
            self.assertNotIn(".innerHTML", ly_html)

    def test_blackbox_probe_redacts_fragment_secrets(self):
        probe_uri = (REPO / "tests" / "blackbox_dom_probes_src.js").as_uri()
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        script = f"""
import {{ BLACKBOX_PROBES_SRC }} from {json.dumps(probe_uri)};
const starts = (BLACKBOX_PROBES_SRC.match(/\\/\\/ BEGIN_SANITIZE_URL/g) || []).length;
const ends = (BLACKBOX_PROBES_SRC.match(/\\/\\/ END_SANITIZE_URL/g) || []).length;
if (starts !== 1 || ends !== 1) throw new Error("expected exactly 1 BEGIN/END marker pair");
const m = BLACKBOX_PROBES_SRC.match(/\\/\\/ BEGIN_SANITIZE_URL([\\s\\S]*?)\\/\\/ END_SANITIZE_URL/);
const fn = new Function(m[1] + "\\nreturn {{ sanitizeUrl, redactSampleText, redactError, redactPath }};");
const {{ sanitizeUrl, redactSampleText, redactError, redactPath }} = fn();
const t0 = Date.now();
redactPath("/" + "a@".repeat(10000) + "?");
const redosMs = Date.now() - t0;
console.log(JSON.stringify({{
  redosMs,
  u1: sanitizeUrl("https://internal.corp.example/app?token=QSEC#access_token=FSEC"),
  u2: sanitizeUrl("https://example.com/app#/route?secret=HSEC&ok=1"),
  u3: sanitizeUrl("https://example.com/app#access_token=NOQSEC"),
  u4: sanitizeUrl("https://example.com/app#/{"A"*52}/view"),
  u5: sanitizeUrl("https://example.com/app?a=1;token=SEMISEC%26jwt=JWTSEC#code=CODESEC"),
  u6: sanitizeUrl("https://example.com/app;jsessionid=JSEC"),
  u7: sanitizeUrl("https://corp-bi.internal/t/acme-prod/customers/10293847/123e4567-e89b-12d3-a456-426614174000/13800138000/alice@corp.io"),
  u8: sanitizeUrl("https://example.com/app#/route;tenant=ACME;orderNo=SO999"),
  u9: sanitizeUrl("https://example.com/app?openid=OIDSEC&csrf=CSRFSEC&signature=SIGSEC&key=KEYSEC&sid2=SID2SEC"),
  u10: sanitizeUrl("https://example.com/app?payload=%7B%22token%22%3A%22JSONSEC%22%7D"),
  u11: sanitizeUrl("https://example.com/app?a=1%3Btoken%3DENCSEC%23sig%3DHENCSEC"),
  u12: sanitizeUrl("http://localhost:8080/app?ok=1"),
  u13: sanitizeUrl("https://example.com/app#token=AAA/BBB"),
  u14: sanitizeUrl("https://example.com/app#13800138000"),
  u15: sanitizeUrl("https://example.com/app#alice@corp.io"),
  u16: sanitizeUrl("https://example.com/app?payload=%E0%A4%A%7B%22token%22%3A%22BADUTF_SEC%22%7D"),
  u17: sanitizeUrl("https://example.com/app?a=1%2526token%253DDOUBLE_SEC"),
  u18: sanitizeUrl("https://example.com/app?%74oken=KEYENC_SEC"),
  u19: sanitizeUrl("https://example.com/tok/{jwt}"),
  u20: sanitizeUrl("https://example.com/app?pass=PSEC&pin=PINSEC&otp=OTPSEC&bearer=BSEC"),
  u21: sanitizeUrl("https://example.com/t/acme-corp;v=1/dashboard"),
  u22: sanitizeUrl("wss://corp-ws.internal/ws?token=WSSEC"),
  u23: sanitizeUrl("//corp-proto.internal/api?token=PRSEC"),
  u24: sanitizeUrl("https://example.com/app?aside=1&sidebar=left&resident=yes"),
  sample: redactSampleText("张三 13800138000 ￥123,456"),
  err1: redactError("Fetch failed for https://corp-bi.internal/api?token=ERRSEC"),
  err2: redactError("WebSocket wss://corp-ws.internal/ws token=RAWERR alice@corp.io"),
}}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        res = json.loads(proc.stdout.strip())
        self.assertLess(res.pop("redosMs"), 100, "PATH_EMAIL_RE ReDoS regression")
        secrets = (
            "QSEC", "FSEC", "HSEC", "NOQSEC", "A" * 52, "SEMISEC", "JWTSEC", "CODESEC", "JSEC",
            "internal.corp.example", "corp-bi.internal", "corp-ws.internal", "corp-proto.internal",
            "acme-prod", "acme-corp", "10293847", "123e4567-e89b-12d3-a456-426614174000",
            "13800138000", "alice@corp.io", "ACME", "SO999", "OIDSEC", "CSRFSEC", "SIGSEC",
            "KEYSEC", "SID2SEC", "JSONSEC", "ENCSEC", "HENCSEC", "AAA/BBB", "BADUTF_SEC",
            "DOUBLE_SEC", "KEYENC_SEC", jwt, "PSEC", "PINSEC", "OTPSEC", "BSEC", "WSSEC", "PRSEC",
            "张三", "123,456", "ERRSEC", "RAWERR",
        )
        for k, val in res.items():
            for secret in secrets:
                self.assertNotIn(secret, val, f"{k} leaked {secret}: {val}")
        self.assertIn("localhost:8080", res["u12"])
        self.assertIn("aside=1", res["u24"])
        self.assertIn("sidebar=left", res["u24"])
        self.assertIn("resident=yes", res["u24"])
        self.assertIn("<text len=", res["sample"])
        self.assertIn("<host-redacted>", res["err1"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
