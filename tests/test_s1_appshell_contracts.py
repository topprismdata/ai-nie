#!/usr/bin/env python3
"""TDD tests for S1: AppShell & 4-layer ontology contract wiring into ainie_kb.py."""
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
        "left_sidebar_default": "expanded",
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
        "caveat_gates": ["CAV-JP-UNATTRIBUTED", "CAV-JP-PROFILE-SAMPLE"],
    }
    return task, spec


class TestS1AppShellContracts(unittest.TestCase):
    def test_existing_fixtures_remain_valid(self):
        res = ainie_kb.validate_contracts(BASE_TASK, BASE_SPEC)
        self.assertEqual(res["verdict"], "PASS", res["findings"])

    def test_valid_jingpai_s1_contract_passes(self):
        task, spec = _jingpai_s1_pair()
        with tempfile.TemporaryDirectory() as td:
            tp, sp = _write_pair(td, task, spec)
            res = ainie_kb.validate_contracts(tp, sp)
            self.assertEqual(res["verdict"], "PASS", res["findings"])
            self.assertTrue(res.get("ontology_checked"))
            self.assertEqual(res["shell_budget"]["status"], "PASS")

    def test_1366_fixed_sidebar_plus_drawer_fails(self):
        task, spec = _jingpai_s1_pair()
        spec["app_shell_contract"]["shell_mode"] = "FULL_FIXED"
        spec["app_shell_contract"]["left_sidebar_px"] = 200
        spec["app_shell_contract"]["persistent_right_drawer_px"] = 332
        with tempfile.TemporaryDirectory() as td:
            tp, sp = _write_pair(td, task, spec)
            res = ainie_kb.validate_contracts(tp, sp)
            self.assertEqual(res["verdict"], "FAIL")
            rule_ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("SHELL-WIDTH-BUDGET", rule_ids)

    def test_dangling_ontology_refs_fail(self):
        task, spec = _jingpai_s1_pair()
        spec["app_shell_contract"]["floorplan_ref"] = "FP-DOES-NOT-EXIST"
        spec["ontology_bindings"]["metric_refs"].append("MET-FAKE-999")
        spec["ontology_bindings"]["rule_refs"].append("DR-FAKE-999")
        with tempfile.TemporaryDirectory() as td:
            tp, sp = _write_pair(td, task, spec)
            res = ainie_kb.validate_contracts(tp, sp)
            self.assertEqual(res["verdict"], "FAIL")
            rule_ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("ONTOLOGY-REF-INVALID", rule_ids)

    def test_invalid_adapter_path_fails(self):
        task, spec = _jingpai_s1_pair()
        task["ontology_ref"]["adapter_path"] = "kb/ontology/adapters/nonexistent.json"
        with tempfile.TemporaryDirectory() as td:
            tp, sp = _write_pair(td, task, spec)
            res = ainie_kb.validate_contracts(tp, sp)
            self.assertEqual(res["verdict"], "FAIL")
            rule_ids = {f["rule_id"] for f in res["findings"]}
            self.assertIn("ADAPTER-INVALID", rule_ids)

    def test_ontology_query_function_and_cli(self):
        out = ainie_kb.query_layered_ontology(layer="L2_SUBINDUSTRY_BAIJIU", node_type="DesignRule")
        ids = {n["id"] for n in out["nodes"]}
        self.assertIn("DR-BJ-SCAN-NOT-EQUAL-OFFTAKE", ids)
        self.assertIn("DR-BJ-BASE-EFFECT-CHECK", ids)
        self.assertGreaterEqual(len(out["edges"]), 2)

        cli = subprocess.check_output(
            [sys.executable, str(REPO / "shared/cli/ainie_kb.py"),
             "ontology-query", "--layer", "L1_INDUSTRY_FMCG", "--q", "DSI"],
            text=True,
        )
        parsed = json.loads(cli)
        self.assertTrue(any(n["id"] == "MET-FMCG-DSI" for n in parsed["nodes"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
