#!/usr/bin/env python3
"""Comprehensive integrity, mutation, JSON-Schema, temporal, domain-boundary,
viewport-budget, and SVG-graph-export tests for the 4-layer AI-NIE ontology stack.
"""
from __future__ import annotations
import copy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

REPO = pathlib.Path(__file__).resolve().parents[1]
ONT_DIR = REPO / "kb/ontology"
sys.path.insert(0, str(ONT_DIR))
import build_layered_kg as blk


def _load(name: str) -> dict:
    return json.loads((ONT_DIR / name).read_text(encoding="utf-8"))


class TestLayeredOntology(unittest.TestCase):
    def test_four_layers_chain_and_disk_parity(self):
        l0, l1, l2 = _load("b2b_ui_ontology.json"), _load("fmcg_ontology.json"), _load("baijiu_extension.json")
        self.assertEqual(l0["ontology_id"], "AINIE-ONT-B2B-V1")
        self.assertEqual(l1["extends"], "AINIE-ONT-B2B-V1")
        self.assertEqual(l2["extends"], "AINIE-ONT-FMCG-V1")
        self.assertEqual(l0["mounted_sub_ontologies"][0]["ontology_id"], "AINIE-ONT-HEATMAP-V1")
        disk = _load("layered_knowledge_graph.json")
        self.assertEqual(disk, blk.build_layered_kg())

    def test_kg_integrity_and_no_unused_vocabulary(self):
        res = blk.validate_layered_kg(check_disk_parity=True, validate_adapters=True)
        self.assertEqual(res["verdict"], "PASS", res["problems"])
        self.assertEqual(res["orphan_nodes"], [])
        self.assertEqual(res["dangling_edges"], [])
        self.assertEqual(res["invalid_predicates"], [])
        self.assertEqual(res["reverse_cross_layer_edges"], [])
        self.assertEqual(res["anachronistic_edges"], [])
        self.assertEqual(res["rules_missing_evidence"], [])
        self.assertEqual(res["adapter_problems"], [])
        self.assertEqual(res["unused_node_types"], [])
        self.assertEqual(res["unused_predicates"], [])
        self.assertEqual(res["connected_components"], 1, f"expected 1 cohesive component, got {res['connected_components']}")

    def test_dois_and_evidence_class_honesty(self):
        kg = blk.build_layered_kg()
        ev_nodes = [n for n in kg["nodes"] if n["type"] == "EvidenceSource"]
        doi_nodes = [n for n in ev_nodes if n.get("doi") is not None]
        self.assertEqual(len(doi_nodes), 15)  # 1 L0 + 12 L1 + 2 L2
        for n in ev_nodes:
            ec = n["evidence_class"]
            if ec == "LITERATURE_VERIFIED_DOI":
                self.assertRegex(n["doi"], r"^10\.\d{4,9}/\S+$")
            elif ec in {"INDUSTRY_PRACTICE", "FOUNDATIONAL_TEXT_NO_DOI", "CASE_MEASURED_EVIDENCE"}:
                self.assertIsNone(n.get("doi"))

    def test_validator_rejects_mutations(self):
        base_l0 = _load("b2b_ui_ontology.json")
        base_l1 = _load("fmcg_ontology.json")
        base_l2 = _load("baijiu_extension.json")

        def run_with(m0, m1, m2):
            def fake_load(p: pathlib.Path):
                if p == blk.L0_PATH: return m0
                if p == blk.L1_PATH: return m1
                if p == blk.L2_PATH: return m2
                return json.loads(p.read_text(encoding="utf-8"))
            with patch.object(blk, "_load", side_effect=fake_load):
                return blk.validate_layered_kg(check_disk_parity=False, validate_adapters=False)

        # 1. Cycle in extends
        c0, c1, c2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        c0["extends"] = c1["ontology_id"]
        res = run_with(c0, c1, c2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("cycle" in p for p in res["problems"]))

        # 2. Reverse cross-layer edge (L0 -> L2)
        r0, r1, r2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        r0["edges"].append({"from": "MOD-L0-B2B", "predicate": "CONTAINS", "to": "DO-BJ-FIVE-CODE"})
        res = run_with(r0, r1, r2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(res["reverse_cross_layer_edges"])

        # 3. Anachronistic SUPPORTED_BY (1993 -> 2021)
        a0, a1, a2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        a0["edges"].append({"from": "EV-GRUBER-1993", "predicate": "SUPPORTED_BY", "to": "EV-ISO-BFO-2021"})
        res = run_with(a0, a1, a2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(res["anachronistic_edges"])

        # 4. Banned DOI inside INDUSTRY_PRACTICE
        b0, b1, b2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        b2["nodes"][3]["doi"] = "10.1287/mksc.1080.0436"
        res = run_with(b0, b1, b2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("banned/bad DOI" in p for p in res["problems"]))

        # 5. Invalid DesignRule necessity
        n0, n1, n2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        next(x for x in n0["nodes"] if x["id"] == "DR-B2B-WIDTH-BUDGET")["necessity"] = "PREFERS"
        res = run_with(n0, n1, n2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("necessity" in p for p in res["problems"]))

        # 6. Missing ref_path
        p0, p1, p2 = copy.deepcopy(base_l0), copy.deepcopy(base_l1), copy.deepcopy(base_l2)
        next(x for x in p0["nodes"] if x["id"] == "PRB-BLACKBOX-DOM")["ref_path"] = "no/such/file.js"
        res = run_with(p0, p1, p2)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("missing ref_path" in p for p in res["problems"]))

    def test_shell_viewport_conflict_and_bounds(self):
        # 1280px cannot fit even 56px rail + 332px drawer (892 < 900)
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_COLLAPSIBLE", 1280, 56, 332)["status"], "CONFLICT")
        # Exact boundary 899 vs 900
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_COLLAPSIBLE", 1287, 56, 332)["status"], "CONFLICT")
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_COLLAPSIBLE", 1288, 56, 332)["status"], "PASS")
        # 1366px: fixed 200px + 332px drawer fails; 56px rail passes; fixed + 0px drawer passes
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_FIXED", 1366, 200, 332)["status"], "CONFLICT")
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_COLLAPSIBLE", 1366, 56, 332)["status"], "PASS")
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_FIXED", 1366, 200, 0)["status"], "PASS")
        # 1440px: fixed 200px + 332px drawer = 908px PASS
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_FIXED", 1440, 200, 332)["status"], "PASS")
        # Mismatched sidebar width for FULL_FIXED & EMBEDDED_IN_PORTAL host_sidebar_px
        self.assertEqual(blk.check_shell_viewport_conflict("FULL_FIXED", 1366, 56, 0)["status"], "CONFLICT")
        self.assertEqual(blk.check_shell_viewport_conflict("EMBEDDED_IN_PORTAL", 1366, 0, 332, host_sidebar_px=200)["status"], "CONFLICT")
        # Invalid inputs rejected
        with self.assertRaises(ValueError):
            blk.check_shell_viewport_conflict("FAKE_MODE", 1366, 0, 0)
        with self.assertRaises(ValueError):
            blk.check_shell_viewport_conflict("FULL_FIXED", 1366, -10, 0)

    def test_adapter_schema_strict_draft202012(self):
        schema = _load("company_adapter.schema.json")
        jp = _load("adapters/jingpai_adapter.example.json")
        l1 = _load("fmcg_ontology.json")
        canonical = set(l1["canonical_lifecycle_tiers"])

        self.assertEqual(blk.validate_adapter(jp, schema, canonical), [])
        # Confirm 31 mainland provinces declared honestly
        provs = [p for t in jp["territory_mappings"] for p in t["provinces"]]
        self.assertEqual(len(provs), 31)
        self.assertEqual(len(jp["coverage_scope"]["excluded_regions"]), 3)

        # Negative: nested formula smuggling rejected
        smug = copy.deepcopy(jp)
        smug["shell_config"]["metric_formulas"] = {"x": "1+1"}
        self.assertTrue(blk.validate_adapter(smug, schema, canonical))

        # Negative: contradictory shell_mode + left_sidebar_default rejected
        contra = copy.deepcopy(jp)
        contra["shell_config"]["shell_mode"] = "FULL_FIXED"
        contra["shell_config"]["left_sidebar_default"] = "hidden_in_host"
        self.assertTrue(blk.validate_adapter(contra, schema, canonical))

        # Negative: duplicate province mapping rejected
        dup = copy.deepcopy(jp)
        dup["territory_mappings"].append({"code": 9999, "local_name": "重复办", "provinces": ["广东省"]})
        self.assertTrue(blk.validate_adapter(dup, schema, canonical))

        # Negative: invalid lifecycle enum rejected
        bad_lc = copy.deepcopy(jp)
        bad_lc["lifecycle_aliases"]["A2"] = "UNKNOWN_TIER"
        self.assertTrue(blk.validate_adapter(bad_lc, schema, canonical))

    def test_html_export_renders_svg_edges_and_nodes(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "layered_kg.html"
            blk.export_html(out)
            txt = out.read_text(encoding="utf-8")
            for marker in ("AINIE-KG-LAYERED-V1", "AINIE-ONT-HEATMAP-V1", "<svg", 'class="edge', 'class="node"'):
                self.assertIn(marker, txt)
            self.assertIn('id="edges"', txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
