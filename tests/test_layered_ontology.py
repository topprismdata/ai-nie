#!/usr/bin/env python3
"""Integrity, DOI, inheritance, conflict-rule, and L3-adapter tests for the
4-layer AI-NIE ontology stack (L0 B2B UI -> L1 FMCG -> L2 Baijiu -> L3 Company Adapter).
"""
from __future__ import annotations
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
ONT_DIR = REPO / "kb/ontology"
sys.path.insert(0, str(ONT_DIR))

# Reuse KNOWN_BAD_DOIS from repository reference integrity suite.
spec = importlib.util.spec_from_file_location("tri", REPO / "tests/test_reference_integrity.py")
tri = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tri)

# Explicitly ban the 2 bad snippet DOIs caught during live Crossref verification on 2027-01-02.
SESSION_CAUGHT_BAD_DOIS = {
    "10.1287/mksc.1080.0436",
    "10.1287/mksc.19.3.274.11797",
}


def _load_builder():
    import build_layered_kg as blk
    return blk


class TestLayeredOntology(unittest.TestCase):
    def test_all_four_layers_and_adapter_exist_and_chain(self):
        l0 = json.loads((ONT_DIR / "b2b_ui_ontology.json").read_text(encoding="utf-8"))
        l1 = json.loads((ONT_DIR / "fmcg_ontology.json").read_text(encoding="utf-8"))
        l2 = json.loads((ONT_DIR / "baijiu_extension.json").read_text(encoding="utf-8"))
        l3_schema = json.loads((ONT_DIR / "company_adapter.schema.json").read_text(encoding="utf-8"))
        jp = json.loads((ONT_DIR / "adapters/jingpai_adapter.example.json").read_text(encoding="utf-8"))

        self.assertEqual(l0["ontology_id"], "AINIE-ONT-B2B-V1")
        self.assertEqual(l0["layer"], "L0_UNIVERSAL_B2B")
        self.assertIn("AINIE-ONT-HEATMAP-V1", l0["mounted_sub_ontologies"])

        self.assertEqual(l1["ontology_id"], "AINIE-ONT-FMCG-V1")
        self.assertEqual(l1["layer"], "L1_INDUSTRY_FMCG")
        self.assertEqual(l1["extends"], "AINIE-ONT-B2B-V1")

        self.assertEqual(l2["ontology_id"], "AINIE-ONT-BAIJIU-V1")
        self.assertEqual(l2["layer"], "L2_SUBINDUSTRY_BAIJIU")
        self.assertEqual(l2["extends"], "AINIE-ONT-FMCG-V1")

        self.assertEqual(l3_schema["$id"], "AINIE-SCHEMA-COMPANY-ADAPTER-V1")
        self.assertEqual(jp["extends"], "AINIE-ONT-BAIJIU-V1")

    def test_layered_kg_structural_integrity(self):
        blk = _load_builder()
        res = blk.validate_layered_kg()
        self.assertEqual(res["verdict"], "PASS", res.get("problems"))
        self.assertEqual(res["orphan_nodes"], [])
        self.assertEqual(res["dangling_edges"], [])
        self.assertEqual(res["invalid_predicates"], [])
        self.assertEqual(res["duplicate_ids"], [])
        self.assertGreaterEqual(res["node_count"], 60)
        self.assertGreaterEqual(res["edge_count"], 65)

    def test_all_dois_well_formed_and_not_known_bad(self):
        blk = _load_builder()
        kg = blk.build_layered_kg()
        ev_nodes = [n for n in kg["nodes"] if n["type"] == "EvidenceSource"]
        doi_nodes = [n for n in ev_nodes if n.get("doi") is not None]
        self.assertGreaterEqual(len(doi_nodes), 13)
        for n in doi_nodes:
            doi = n["doi"]
            self.assertRegex(doi, r"^10\.\d{4,9}/\S+$", n["id"])
            self.assertNotIn(doi, tri.KNOWN_BAD_DOIS, n["id"])
            self.assertNotIn(doi, SESSION_CAUGHT_BAD_DOIS, n["id"])

    def test_evidence_class_honesty(self):
        blk = _load_builder()
        kg = blk.build_layered_kg()
        for n in kg["nodes"]:
            if n["type"] != "EvidenceSource":
                continue
            ec = n.get("evidence_class")
            if ec == "LITERATURE_VERIFIED_DOI":
                self.assertTrue(bool(n.get("doi")), f"{n['id']} claims LITERATURE_VERIFIED_DOI without doi")
            elif ec == "INDUSTRY_PRACTICE":
                self.assertIsNone(n.get("doi"), f"{n['id']} INDUSTRY_PRACTICE must not carry fabricated doi")
            elif ec == "FOUNDATIONAL_TEXT_NO_DOI":
                self.assertIsNone(n.get("doi"), f"{n['id']} FOUNDATIONAL_TEXT_NO_DOI must have doi=None")
            self.assertIn(ec, {
                "LITERATURE_VERIFIED_DOI",
                "NORMATIVE_STANDARD",
                "FOUNDATIONAL_TEXT_NO_DOI",
                "INDUSTRY_PRACTICE",
                "CASE_MEASURED_EVIDENCE",
            }, n["id"])

    def test_shell_viewport_conflict_rule(self):
        blk = _load_builder()
        # At 1366px, fixed 220px left sidebar + permanent 332px right drawer leaves 814px < 900px min canvas!
        bad = blk.check_shell_viewport_conflict(
            shell_mode="FULL_FIXED",
            viewport_width=1366,
            left_sidebar_px=220,
            persistent_right_drawer_px=332,
        )
        self.assertEqual(bad["status"], "CONFLICT")
        self.assertLess(bad["remaining_canvas_px"], bad["min_canvas_px"])

        # Collapsible sidebar (56px rail) resolves the 1366px budget cleanly.
        ok_collapse = blk.check_shell_viewport_conflict(
            shell_mode="FULL_COLLAPSIBLE",
            viewport_width=1366,
            left_sidebar_px=56,
            persistent_right_drawer_px=332,
        )
        self.assertEqual(ok_collapse["status"], "PASS")

        # On-demand drawer (0px persistent) with fixed 200px sidebar also passes cleanly.
        ok_drawer = blk.check_shell_viewport_conflict(
            shell_mode="FULL_FIXED",
            viewport_width=1366,
            left_sidebar_px=200,
            persistent_right_drawer_px=0,
        )
        self.assertEqual(ok_drawer["status"], "PASS")

    def test_jingpai_thin_adapter_conforms_and_stays_thin(self):
        schema = json.loads((ONT_DIR / "company_adapter.schema.json").read_text(encoding="utf-8"))
        jp = json.loads((ONT_DIR / "adapters/jingpai_adapter.example.json").read_text(encoding="utf-8"))

        for req in schema["required"]:
            self.assertIn(req, jp, f"missing required field: {req}")

        # Must map territory rollup without redefining L1/L2 formulas.
        self.assertEqual(len(jp["territory_mappings"]), 23)
        yuehai = next(t for t in jp["territory_mappings"] if t["local_name"] == "粤海办")
        self.assertEqual(yuehai["provinces"], ["广东省", "海南省"])

        # Must map A1..A5 to standardized L1 lifecycle tiers.
        lc_map = jp["lifecycle_aliases"]
        for k in ("A1", "A2", "A3", "A4", "A5"):
            self.assertIn(k, lc_map)

        # Must declare shell_mode explicitly (prevents silently dropping left sidebar!).
        self.assertIn(jp["shell_config"]["shell_mode"], {
            "FULL_COLLAPSIBLE",
            "FULL_FIXED",
            "EMBEDDED_IN_PORTAL",
            "STANDALONE_WALL",
        })
        # Thin adapter discipline: forbidden from embedding raw KPI formula redefinitions.
        self.assertNotIn("metric_formulas", jp)
        self.assertNotIn("empirical_laws", jp)

    def test_html_export_succeeds(self):
        blk = _load_builder()
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "layered_kg.html"
            blk.export_html(out)
            txt = out.read_text(encoding="utf-8")
            for marker in (
                "AINIE-KG-LAYERED-V1",
                "AINIE-ONT-B2B-V1",
                "AINIE-ONT-FMCG-V1",
                "AINIE-ONT-BAIJIU-V1",
                "AINIE-ONT-HEATMAP-V1",
            ):
                self.assertIn(marker, txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
