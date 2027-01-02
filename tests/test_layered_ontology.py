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

    def test_pr_c_hardened_mutations_and_federation(self):
        base_l0 = _load("b2b_ui_ontology.json")
        base_l1 = _load("fmcg_ontology.json")
        base_l2 = _load("baijiu_extension.json")
        hm_kg = _load("heatmap_knowledge_graph.json")
        schema = _load("company_adapter.schema.json")
        jp = _load("adapters/jingpai_adapter.example.json")
        canonical = set(base_l1["canonical_lifecycle_tiers"])
        kg = blk.build_layered_kg()
        kg_node_types = {n["id"]: n["type"] for n in kg["nodes"]}

        # Federation parity & shared canonical EV-WCAG-22
        fed = kg["mounted_sub_ontologies"]["AINIE-ONT-HEATMAP-V1"]
        self.assertEqual(fed["federated_node_count"], 70)
        self.assertEqual(fed["federated_edge_count"], 70)
        self.assertEqual(fed["shared_canonical_nodes"], ["EV-WCAG-22"])
        self.assertIn("ENGINEERING_PROXY", kg["support_tier_enum"])
        self.assertIn("UNVALIDATED_HYPOTHESIS", kg["support_tier_enum"])

        # Adapter honesty checks
        cav_lc = next(c for c in jp["known_data_caveats"] if c["id"] == "CAV-JP-LIFECYCLE-DEF")
        self.assertEqual(cav_lc["severity"], "HIGH")
        scan_thr = next(t for t in jp["owner_thresholds"] if t["metric_ref"] == "MET-BJ-CAP-SCAN-RATE")
        self.assertEqual(scan_thr["status"], "PROVISIONAL_P75_TRIAL")
        self.assertIn("80.55%", scan_thr["denominator_note"])
        self.assertEqual(jp["scale_split_reference"]["object_ref"], "DO-FMCG-TERRITORY")
        self.assertEqual(blk.validate_adapter(jp, schema, canonical, kg_node_types=kg_node_types), [])

        def run_with(m0, m1, m2, mhm=hm_kg):
            hm_kg_p = REPO / "kb/ontology/heatmap_knowledge_graph.json"
            def fake_load(p: pathlib.Path):
                if p == blk.L0_PATH: return m0
                if p == blk.L1_PATH: return m1
                if p == blk.L2_PATH: return m2
                if p == hm_kg_p: return mhm
                return json.loads(p.read_text(encoding="utf-8"))
            with patch.object(blk, "_load", side_effect=fake_load):
                return blk.validate_layered_kg(check_disk_parity=False, validate_adapters=False)

        # Self-loop
        s0 = copy.deepcopy(base_l0)
        s0["edges"].append({"from": "MOD-L0-B2B", "predicate": "CONTAINS", "to": "MOD-L0-B2B"})
        self.assertIn("self-loop", " ".join(run_with(s0, base_l1, base_l2)["problems"]))

        # Duplicate parallel edge
        d0 = copy.deepcopy(base_l0)
        d0["edges"].append(copy.deepcopy(d0["edges"][0]))
        self.assertIn("duplicate parallel edge", " ".join(run_with(d0, base_l1, base_l2)["problems"]))

        # Predicate domain/range violation
        dr0 = copy.deepcopy(base_l0)
        dr0["edges"].append({"from": "MOD-L0-B2B", "predicate": "SUPPORTED_BY", "to": "ROLE-EXEC-RGM"})
        self.assertIn("range violation", " ".join(run_with(dr0, base_l1, base_l2)["problems"]))

        # Directed cycle on CONTAINS
        cy0 = copy.deepcopy(base_l0)
        cy0["edges"].append({"from": "SH-FULL-FIXED", "predicate": "CONTAINS", "to": "MOD-L0-B2B"})
        self.assertIn("directed cycle", " ".join(run_with(cy0, base_l1, base_l2)["problems"]))

        # Absolute / traversal ref_path
        rp0 = copy.deepcopy(base_l0)
        next(x for x in rp0["nodes"] if x["id"] == "PRB-BLACKBOX-DOM")["ref_path"] = "/etc/hosts"
        self.assertIn("escapes repository", " ".join(run_with(rp0, base_l1, base_l2)["problems"]))

        # String / bool year
        y0 = copy.deepcopy(base_l0)
        next(x for x in y0["nodes"] if x["id"] == "EV-GRUBER-1993")["year"] = "1993"
        self.assertIn("invalid EvidenceSource year", " ".join(run_with(y0, base_l1, base_l2)["problems"]))
        y0b = copy.deepcopy(base_l0)
        next(x for x in y0b["nodes"] if x["id"] == "EV-GRUBER-1993")["year"] = True
        self.assertIn("invalid EvidenceSource year", " ".join(run_with(y0b, base_l1, base_l2)["problems"]))

        # L2 skipping L1
        sk2 = copy.deepcopy(base_l2)
        sk2["extends"] = "AINIE-ONT-B2B-V1"
        self.assertIn("layer jump", " ".join(run_with(base_l0, base_l1, sk2)["problems"]))

        # Tampered federated heatmap KG fails layered validator
        bad_hm = copy.deepcopy(hm_kg)
        bad_hm["edges"].append({"src": "HF-MATRIX", "pred": "APPLIES_TO", "dst": "HF-MATRIX"})
        self.assertEqual(run_with(base_l0, base_l1, base_l2, mhm=bad_hm)["verdict"], "FAIL")

        # Adapter semantic mutations
        bad_m = copy.deepcopy(jp)
        bad_m["owner_thresholds"][0]["metric_ref"] = "DO-FMCG-TERRITORY"
        self.assertTrue(any("CommercialMetric" in p for p in blk.validate_adapter(bad_m, schema, canonical, kg_node_types)))

        bad_pl = copy.deepcopy(jp)
        bad_pl["owner_thresholds"][0]["product_line"] = "不存在的品类"
        self.assertTrue(any("product_line" in p for p in blk.validate_adapter(bad_pl, schema, canonical, kg_node_types)))

        bad_neg = copy.deepcopy(jp)
        bad_neg["owner_thresholds"][0]["value"] = -1.5
        self.assertTrue(any("negative" in p for p in blk.validate_adapter(bad_neg, schema, canonical, kg_node_types)))

        bad_dt = copy.deepcopy(jp)
        bad_dt["as_of_date"] = "2026-02-31"
        self.assertTrue(any("as_of_date" in p for p in blk.validate_adapter(bad_dt, schema, canonical, kg_node_types)))

        bad_dt2 = copy.deepcopy(jp)
        bad_dt2["as_of_date"] = "2099-99"
        self.assertTrue(any("as_of_date" in p for p in blk.validate_adapter(bad_dt2, schema, canonical, kg_node_types)))

        bad_miss = copy.deepcopy(jp)
        bad_miss["territory_mappings"] = bad_miss["territory_mappings"][:-2]
        self.assertTrue(any("missing mainland provinces" in p for p in blk.validate_adapter(bad_miss, schema, canonical, kg_node_types)))

        bad_hmt = copy.deepcopy(jp)
        bad_hmt["territory_mappings"].append({"code": 9998, "local_name": "测试办", "provinces": ["香港特别行政区"]})
        self.assertTrue(any("excluded region" in p for p in blk.validate_adapter(bad_hmt, schema, canonical, kg_node_types)))

        bad_cav = copy.deepcopy(jp)
        bad_cav["known_data_caveats"].append(copy.deepcopy(bad_cav["known_data_caveats"][0]))
        self.assertTrue(any("duplicate caveat" in p for p in blk.validate_adapter(bad_cav, schema, canonical, kg_node_types)))

        bad_role = copy.deepcopy(jp)
        bad_role["decision_roles"].append(copy.deepcopy(bad_role["decision_roles"][0]))
        self.assertTrue(any("duplicate decision_role" in p for p in blk.validate_adapter(bad_role, schema, canonical, kg_node_types)))

        # Symlink adapter escaping adapters/ refused
        with tempfile.TemporaryDirectory() as td:
            fake_dir = pathlib.Path(td) / "adapters"
            fake_dir.mkdir()
            outside = pathlib.Path(td) / "outside.json"
            outside.write_text(json.dumps(jp), encoding="utf-8")
            (fake_dir / "link.json").symlink_to(outside)
            with patch.object(blk, "ADAPTERS_DIR", fake_dir):
                res = blk.validate_layered_kg(check_disk_parity=False, validate_adapters=True)
            self.assertEqual(res["verdict"], "FAIL")
            self.assertTrue(any("symlink" in p for p in res["adapter_problems"]))

        # PR-C pstack fixes: DOI trailing newline, ssr NaN/Inf, unit normalization, alias collision,
        # shared canonical type/metadata mismatch, missing mounted path crash, and live ontology-query
        doi_nl = copy.deepcopy(base_l0)
        next(x for x in doi_nl["nodes"] if x["id"] == "EV-GRUBER-1993")["doi"] = "10.1287/mksc.1080.0436\n"
        self.assertEqual(run_with(doi_nl, base_l1, base_l2)["verdict"], "FAIL")

        bad_ssr_nan = copy.deepcopy(jp)
        bad_ssr_nan["scale_split_reference"]["value"] = float("nan")
        self.assertTrue(any("scale_split_reference" in p for p in blk.validate_adapter(bad_ssr_nan, schema, canonical, kg_node_types)))
        bad_ssr_inf = copy.deepcopy(jp)
        bad_ssr_inf["scale_split_reference"]["value"] = float("inf")
        self.assertTrue(any("scale_split_reference" in p for p in blk.validate_adapter(bad_ssr_inf, schema, canonical, kg_node_types)))

        bad_unit = copy.deepcopy(jp)
        bad_unit["owner_thresholds"][0]["unit"] = " PCT "
        bad_unit["owner_thresholds"][0]["value"] = -5
        self.assertTrue(any("negative" in p for p in blk.validate_adapter(bad_unit, schema, canonical, kg_node_types)))
        bad_pct = copy.deepcopy(jp)
        bad_pct["owner_thresholds"][0]["unit"] = "%"
        bad_pct["owner_thresholds"][0]["value"] = -1
        self.assertTrue(any("negative" in p for p in blk.validate_adapter(bad_pct, schema, canonical, kg_node_types)))

        bad_ws = copy.deepcopy(jp)
        bad_ws["company_name"] = "   "
        self.assertTrue(any("company_name" in p for p in blk.validate_adapter(bad_ws, schema, canonical, kg_node_types)))

        bad_dup_pl = copy.deepcopy(jp)
        bad_dup_pl["product_lines"].append(bad_dup_pl["product_lines"][0])
        self.assertTrue(any("duplicate product_line" in p for p in blk.validate_adapter(bad_dup_pl, schema, canonical, kg_node_types)))

        bad_hm_type = copy.deepcopy(hm_kg)
        next(n for n in bad_hm_type["nodes"] if n["id"] == "EV-WCAG-22")["type"] = "AntiPattern"
        self.assertTrue(any("type mismatch" in p for p in run_with(base_l0, base_l1, base_l2, mhm=bad_hm_type)["problems"]))

        bad_alias_col = copy.deepcopy(base_l0)
        bad_alias_col["mounted_sub_ontologies"][0]["node_aliases"] = {"HF-MATRIX": "HF-KDE"}
        self.assertTrue(any("alias collisions" in p for p in run_with(bad_alias_col, base_l1, base_l2)["problems"]))

        bad_mp = copy.deepcopy(base_l0)
        bad_mp["mounted_sub_ontologies"][0]["path"] = ""
        self.assertEqual(run_with(bad_mp, base_l1, base_l2)["verdict"], "FAIL")

        self.assertIsNone(blk._safe_repo_path("..\\..\\etc\\hosts"))
        self.assertIsNone(blk._safe_repo_path("~/foo"))

        # Verify ainie_kb.ontology-query sees federated heatmap nodes & live adapter passes kg_node_types
        import importlib.util as _ilu
        kb_spec = _ilu.spec_from_file_location("ainie_kb_prc", REPO / "shared/cli/ainie_kb.py")
        kb_mod = _ilu.module_from_spec(kb_spec)
        kb_spec.loader.exec_module(kb_mod)
        qres = kb_mod.query_layered_ontology(q="HF-CHOROPLETH")
        self.assertGreaterEqual(qres["count"], 1)
        self.assertTrue(any(n["id"] == "HF-CHOROPLETH" for n in qres["nodes"]))
        qwcag = kb_mod.query_layered_ontology(q="EV-WCAG-22")
        self.assertTrue(any(e.get("from") == "HR-03-ADAPTIVE-LABEL" for e in qwcag["edges"]))

        # PR-E: Domain depth & CI-grade ontology_refs -> DesignRule wiring verification
        node_map = {n["id"]: n for n in kg["nodes"]}
        for required_id in (
            "MET-FMCG-NRR", "MET-FMCG-PVM", "MET-FMCG-REBATE-ACCRUAL-GAP", "MET-FMCG-GHOST-INVENTORY",
            "AP-FMCG-BLIND-SELLIN", "AP-FMCG-SCALE-ONLY-RANK", "PRB-FMCG-SELLIN-GAP",
            "EV-STD-GBT-27588-2011", "EV-STD-GBT-15109-2021", "EV-STD-GB-16740-2014",
            "DO-BJ-EXCISE-TAX", "DQ-BJ-PRICE-VOLUME-TRADEOFF", "MET-BJ-BOX-TO-CAP-GAP",
            "AP-BJ-MIXED-SCAN-OFFTAKE", "AP-BJ-DUAL-AXIS-BASE-BLIND", "PRB-BJ-CODE-RECON",
        ):
            self.assertIn(required_id, node_map, f"missing PR-E node {required_id}")
        self.assertEqual(node_map["DQ-BJ-PRICE-VOLUME-TRADEOFF"]["type"], "DecisionQuestion")
        self.assertNotIn("CON-BJ-PRICE-VOLUME-TRADEOFF", node_map)
        self.assertIn("8 层", node_map["DO-BJ-PRICE-HIERARCHY"]["name_zh"])
        self.assertNotIn("六层价格盘", node_map["DO-BJ-PRICE-HIERARCHY"]["name_zh"])
        for ch in ("KA商超", "连锁酒行", "即时零售", "直播", "私域"):
            self.assertIn(ch, node_map["DO-BJ-DIST-HIERARCHY"]["name_zh"])

        # C2C decomp must NOT contain B2B commercial waterfall GTN/NRR
        c2c_targets = {e["to"] for e in kg["edges"] if e["from"] == "DQ-FMCG-C2C-DECOMP" and e["predicate"] == "DECOMPOSES_INTO"}
        b2b_targets = {e["to"] for e in kg["edges"] if e["from"] == "DQ-FMCG-B2B-DECOMP" and e["predicate"] == "DECOMPOSES_INTO"}
        self.assertNotIn("MET-FMCG-GTN-NRR", c2c_targets)
        self.assertNotIn("MET-FMCG-NRR", c2c_targets)
        self.assertIn("MET-FMCG-GTN-NRR", b2b_targets)
        self.assertIn("MET-FMCG-NRR", b2b_targets)

        rules_doc = json.loads((REPO / "kb/rules/design_obligation_rules.json").read_text(encoding="utf-8"))
        ont_ref_count = 0
        for r in rules_doc["rules"]:
            for oref in r.get("ontology_refs", []):
                ont_ref_count += 1
                self.assertIn(oref, node_map, f"{r['rule_id']} cites unknown ontology_ref {oref}")
                self.assertEqual(node_map[oref]["type"], "DesignRule", f"{oref} must be DesignRule")
                self.assertEqual(
                    r.get("necessity"), node_map[oref].get("necessity"),
                    f"{r['rule_id']} necessity mismatch vs {oref}",
                )
        self.assertGreaterEqual(ont_ref_count, 7)

        # Runtime tests: case-insensitivity, negation guards, dual-fire ontology_refs union & MUST-absorbs-SHOULD
        t_low, _ = kb_mod.derive_context_tags("展示季度 sell-in 出货报告", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("sell_in_reporting", t_low)
        t_neg1, _ = kb_mod.derive_context_tags("不涉及出货业绩，仅做门店考勤", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertNotIn("sell_in_reporting", t_neg1)
        t_neg2, _ = kb_mod.derive_context_tags("非压货风险评估页面", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertNotIn("sell_in_reporting", t_neg2)
        t_neg3, _ = kb_mod.derive_context_tags("非酒类，不需要五码关联和盖内码", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertNotIn("spirit_scan_rate", t_neg3)
        dual_doc = {
            "facts_version": "1.1.0",
            "task_text_ref": "test-pr-e-dual",
            "actor": "rgm_dir",
            "requested_action": "view_dashboard",
            "extraction": {"extractor": "HUMAN", "extractor_version": "1", "evidence_snippets": []},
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
            },
        }
        ob = kb_mod.compute_design_obligations("Sell-In 出货业绩与盖内码扫码动销看板", dual_doc)
        evl2 = next(o for o in ob["required_capabilities"] if o["capability_id"] == "CAP-EVL-002")
        self.assertIn("OBL-FMCG-SELLIN-01", evl2["fired_by"])
        self.assertIn("OBL-BJ-SCAN-01", evl2["fired_by"])
        self.assertIn("DR-FMCG-SELLIN-SELLOUT-GAP", evl2["ontology_refs"])
        self.assertIn("DR-BJ-SCAN-NOT-EQUAL-OFFTAKE", evl2["ontology_refs"])

        # Verify PR-E cartography nodes in federated heatmap KG
        hm_ids = {n["id"] for n in kg["mounted_sub_ontologies"]["AINIE-ONT-HEATMAP-V1"]["federated_nodes"]}
        for hid in ("HR-10-MAUP-AWARE", "HR-11-ZERO-VS-MISSING", "HR-12-DIVERGING-MIDPOINT", "AP-HM-08-AREA-ILLUSION"):
            self.assertIn(hid, hm_ids, hid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
