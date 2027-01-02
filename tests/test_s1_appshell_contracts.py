#!/usr/bin/env python3
"""Comprehensive TDD + adversarial red-team regression tests for S1:
AppShell & 4-layer ontology contract wiring into ainie_kb.py.
"""
from __future__ import annotations
import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb

BASE_TASK = REPO / "shared/fixtures/TaskContract.example.json"
BASE_SPEC = REPO / "shared/fixtures/InteractionSpec.example.json"


def _write_pair(td: str, task: dict, spec: dict) -> tuple[pathlib.Path, pathlib.Path]:
    tp = pathlib.Path(td) / "task.json"
    sp = pathlib.Path(td) / "spec.json"
    tp.write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
    sp.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    return tp, sp


def _jingpai_s1_pair() -> tuple[dict, dict]:
    task = json.loads(BASE_TASK.read_text(encoding="utf-8"))
    spec = json.loads(BASE_SPEC.read_text(encoding="utf-8"))
    task["ontology_ref"] = {
        "adapter_path": "kb/ontology/adapters/jingpai_adapter.example.json",
        "domain_module": "AINIE-ONT-BAIJIU-V1",
        "actor_role_ref": "ROLE-REGIONAL-DIR",
        "decision_question_refs": ["DQ-FMCG-ROI-PRIORITY", "DQ-BJ-INVENTORY-RISK"],
    }
    task["app_shell"] = {
        "shell_mode": "FULL_COLLAPSIBLE",
        "left_sidebar_default": "collapsed",
        "viewport_width": 1366,
        "left_sidebar_px": 56,
        "host_sidebar_px": 0,
        "persistent_right_drawer_px": 332,
        "breadcrumb_root": ["生意洞察", "用户热力分布"],
    }
    spec["app_shell_contract"] = {
        "shell_mode": "FULL_COLLAPSIBLE",
        "floorplan_ref": "FP-ANALYTICAL-MAP",
        "viewport_width": 1366,
        "left_sidebar_px": 56,
        "host_sidebar_px": 0,
        "persistent_right_drawer_px": 332,
        "active_nav_path": ["生意洞察", "用户热力分布"],
    }
    spec["ontology_bindings"] = {
        "module_id": "AINIE-ONT-BAIJIU-V1",
        "metric_refs": ["MET-FMCG-PENETRATION", "MET-BJ-CAP-SCAN-RATE"],
        "rule_refs": ["DR-B2B-SHELL-REQUIRED", "DR-B2B-WIDTH-BUDGET", "DR-BJ-SCAN-NOT-EQUAL-OFFTAKE"],
        "caveat_gates": ["CAV-JP-UNATTRIBUTED", "CAV-JP-INCOME-OVERLAP", "CAV-JP-PROFILE-SAMPLE"],
    }
    return task, spec


class TestS1AppShellContracts(unittest.TestCase):
    def _run(self, task: dict, spec: dict) -> dict:
        with tempfile.TemporaryDirectory() as td:
            tp, sp = _write_pair(td, task, spec)
            return ainie_kb.validate_contracts(tp, sp)

    def test_existing_fixtures_remain_valid(self):
        res = ainie_kb.validate_contracts(BASE_TASK, BASE_SPEC)
        self.assertEqual(res["verdict"], "PASS", res["findings"])

    def test_valid_jingpai_s1_contract_passes(self):
        res = self._run(*_jingpai_s1_pair())
        self.assertEqual(res["verdict"], "PASS", res["findings"])
        self.assertTrue(res.get("ontology_checked"))
        self.assertEqual(res["shell_budget"]["status"], "PASS")

    def test_1366_fixed_sidebar_plus_drawer_and_standalone_task_shell_fail(self):
        t, s = _jingpai_s1_pair()
        t["app_shell"].update({"shell_mode": "FULL_FIXED", "left_sidebar_default": "expanded", "left_sidebar_px": 200})
        s["app_shell_contract"].update({"shell_mode": "FULL_FIXED", "left_sidebar_px": 200})
        res = self._run(t, s)
        self.assertIn("SHELL-WIDTH-BUDGET", {f["rule_id"] for f in res["findings"]})

        # Standalone TaskContract.app_shell conflict (no InteractionSpec.app_shell_contract)
        t2 = json.loads(BASE_TASK.read_text(encoding="utf-8"))
        s2 = json.loads(BASE_SPEC.read_text(encoding="utf-8"))
        t2["app_shell"] = {"shell_mode": "FULL_FIXED", "left_sidebar_default": "expanded",
                           "viewport_width": 1366, "left_sidebar_px": 240, "persistent_right_drawer_px": 400}
        res2 = self._run(t2, s2)
        self.assertIn("SHELL-WIDTH-BUDGET", {f["rule_id"] for f in res2["findings"]})

    def test_cross_contract_and_adapter_mismatches_fail(self):
        t, s = _jingpai_s1_pair()
        s["app_shell_contract"]["shell_mode"] = "STANDALONE_WALL"
        s["app_shell_contract"]["left_sidebar_px"] = 0
        s["ontology_bindings"]["module_id"] = "AINIE-ONT-B2B-V1"
        res = self._run(t, s)
        rids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("SHELL-CONTRACT-MISMATCH", rids)
        self.assertIn("ONTOLOGY-MODULE-MISMATCH", rids)
        self.assertIn("ADAPTER-MISMATCH", rids)

        # Illegal task.app_shell combo caught by schema allOf if/then
        t2, s2 = _jingpai_s1_pair()
        t2["app_shell"]["shell_mode"] = "FULL_FIXED"
        t2["app_shell"]["left_sidebar_default"] = "none"
        res2 = self._run(t2, s2)
        self.assertIn("SCHEMA-TASK", {f["rule_id"] for f in res2["findings"]})

        # expanded sidebar with 56px width caught
        t3, s3 = _jingpai_s1_pair()
        t3["app_shell"]["left_sidebar_default"] = "expanded"
        t3["app_shell"]["left_sidebar_px"] = 56
        res3 = self._run(t3, s3)
        self.assertIn("SHELL-CONTRACT-MISMATCH", {f["rule_id"] for f in res3["findings"]})

    def test_wrong_node_types_and_layer_leak_fail(self):
        t, s = _jingpai_s1_pair()
        s["app_shell_contract"]["floorplan_ref"] = "EV-GRUBER-1993"
        s["ontology_bindings"]["metric_refs"] = ["SH-FULL-FIXED"]
        s["ontology_bindings"]["rule_refs"] = ["DO-FMCG-SKU"]
        t["ontology_ref"]["actor_role_ref"] = "AP-B2B-01-DROPPED-SIDEBAR"
        t["ontology_ref"]["decision_question_refs"] = ["MET-FMCG-PENETRATION"]
        res = self._run(t, s)
        self.assertIn("ONTOLOGY-REF-TYPE", {f["rule_id"] for f in res["findings"]})

        # L0 contract referencing L2 node fails ONTOLOGY-LAYER-LEAK
        t2, s2 = _jingpai_s1_pair()
        t2["ontology_ref"].pop("adapter_path")
        t2["ontology_ref"]["domain_module"] = "AINIE-ONT-B2B-V1"
        t2["ontology_ref"]["decision_question_refs"] = []
        s2["ontology_bindings"] = {"module_id": "AINIE-ONT-B2B-V1", "metric_refs": ["MET-BJ-CAP-SCAN-RATE"]}
        res2 = self._run(t2, s2)
        self.assertIn("ONTOLOGY-LAYER-LEAK", {f["rule_id"] for f in res2["findings"]})

    def test_caveat_gates_enforced(self):
        t, s = _jingpai_s1_pair()
        s["ontology_bindings"]["caveat_gates"] = ["CAV-FAKE-999"]
        res = self._run(t, s)
        rids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("CAVEAT-GATE-INVALID", rids)
        self.assertIn("CAVEAT-GATE-MISSING", rids)

    def test_schema_failure_never_crashes_and_adapter_containment(self):
        # Missing required key, bool width, non-dict sub-object, non-list refs
        cases = [
            lambda t, s: s["app_shell_contract"].pop("viewport_width"),
            lambda t, s: s["app_shell_contract"].__setitem__("viewport_width", True),
            lambda t, s: s.__setitem__("app_shell_contract", "invalid"),
            lambda t, s: s["ontology_bindings"].__setitem__("metric_refs", "MET-FMCG-PENETRATION"),
            lambda t, s: t["ontology_ref"].__setitem__("adapter_path", 123),
        ]
        for mut in cases:
            t, s = _jingpai_s1_pair()
            mut(t, s)
            res = self._run(t, s)
            self.assertEqual(res["verdict"], "FAIL")

        # Adapter path edge cases: directory, README.md, absolute in-repo path, escaping path
        for bad_path in (
            "kb/ontology/adapters",
            "README.md",
            str((REPO / "README.md").resolve()),
            "../../etc/passwd",
        ):
            t, s = _jingpai_s1_pair()
            t["ontology_ref"]["adapter_path"] = bad_path
            res = self._run(t, s)
            self.assertEqual(res["verdict"], "FAIL", bad_path)
            self.assertIn("ADAPTER-INVALID", {f["rule_id"] for f in res["findings"]}, bad_path)

    def test_host_sidebar_px_mode_invariants(self):
        sys.path.insert(0, str(REPO / "kb/ontology"))
        import build_layered_kg as blk
        self.assertEqual(blk.check_shell_viewport_conflict("STANDALONE_WALL", 1366, 0, 0, host_sidebar_px=200)["status"], "CONFLICT")
        self.assertEqual(blk.check_shell_viewport_conflict("EMBEDDED_IN_PORTAL", 1366, 0, 0, host_sidebar_px=0)["status"], "CONFLICT")
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_COLLAPSIBLE", 1366, 0, 0)["status"], "CONFLICT")

    def test_ontology_query_edge_cases_and_cli(self):
        # JSON key name must NOT match every node
        key_hit = ainie_kb.query_layered_ontology(q="source_ontology")
        self.assertEqual(key_hit["count"], 0)

        # Unknown layer warns with available_layers
        bad = ainie_kb.query_layered_ontology(layer="L99_FAKE")
        self.assertEqual(bad["count"], 0)
        self.assertTrue(bad.get("warnings"))
        self.assertIn("L2_SUBINDUSTRY_BAIJIU", bad["available_layers"])

        # Whitespace stripped + induced vs incident edge mode
        inc = ainie_kb.query_layered_ontology(layer=" L2_SUBINDUSTRY_BAIJIU ", node_type=" DesignRule ", edge_mode="incident")
        ind = ainie_kb.query_layered_ontology(layer="L2_SUBINDUSTRY_BAIJIU", node_type="DesignRule", edge_mode="induced")
        self.assertEqual(inc["count"], 2)
        self.assertGreater(len(inc["edges"]), len(ind["edges"]))
        self.assertEqual(len(ind["edges"]), 0)

        cli = subprocess.check_output(
            [sys.executable, str(REPO / "shared/cli/ainie_kb.py"),
             "ontology-query", "--layer", "L1_INDUSTRY_FMCG", "--q", "DSI", "--edge-mode", "incident"],
            text=True,
        )
        self.assertTrue(any(n["id"] == "MET-FMCG-DSI" for n in json.loads(cli)["nodes"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
