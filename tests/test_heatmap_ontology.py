#!/usr/bin/env python3
"""Integrity & color-science tests for the AI-NIE Heatmap Ontology and Knowledge Graph."""
from __future__ import annotations
import importlib.util, json, pathlib, re, sys, tempfile, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "kb/ontology"))
import build_heatmap_kg as bkg

# Reuse KNOWN_BAD_DOIS from reference integrity tests so no bad DOI can sneak into the KG.
spec = importlib.util.spec_from_file_location("tri", REPO / "tests/test_reference_integrity.py")
tri = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tri)


class TestHeatmapOntology(unittest.TestCase):
    def test_kg_structural_integrity(self):
        res = bkg.validate_kg()
        self.assertEqual(res["verdict"], "PASS", res["problems"])
        self.assertGreaterEqual(res["node_count"], 50)
        self.assertGreaterEqual(res["edge_count"], 60)

    def test_no_known_bad_dois_and_well_formed(self):
        kg = json.loads((REPO / "kb/ontology/heatmap_knowledge_graph.json").read_text())
        ev_nodes = [n for n in kg["nodes"] if n["type"] == "EvidenceSource"]
        doi_count = 0
        for n in ev_nodes:
            doi = n.get("doi")
            if doi is not None:
                doi_count += 1
                self.assertRegex(doi, r"^10\.\d{4,9}/\S+$", n["id"])
                self.assertNotIn(doi, tri.KNOWN_BAD_DOIS, n["id"])
        self.assertEqual(doi_count, 14)

    def test_ciede2000_matches_sharma_2005_reference(self):
        # Official reference pairs from Sharma, Wu & Dalal (2005), Table 1:
        # Pair 1: (50.0000, 2.6772, -79.7751) vs (50.0000, 0.0000, -82.7485) -> ΔE00 = 2.0425
        # Pair 2: (50.0000, 3.1571, -77.2803) vs (50.0000, 0.0000, -82.7485) -> ΔE00 = 2.8615
        d1 = bkg.ciede2000((50.0000, 2.6772, -79.7751), (50.0000, 0.0000, -82.7485))
        d2 = bkg.ciede2000((50.0000, 3.1571, -77.2803), (50.0000, 0.0000, -82.7485))
        self.assertAlmostEqual(d1, 2.0425, places=4)
        self.assertAlmostEqual(d2, 2.8615, places=4)

    def test_jingpai_ramp_fails_ocean_separation_and_uniformity(self):
        cur = bkg.audit_ramp(["#D4E4F8", "#B0CCF4", "#68A4E4", "#5C8CD0", "#4470BC"], "#ACCCFB")
        self.assertLess(cur["min_basemap_delta_E00"], 5.0)
        self.assertGreater(cur["L_step_ratio"], 1.5)
        opt_a = bkg.audit_ramp(["#FEF3C7", "#FCD34D", "#F59E0B", "#C2410C", "#7F1D1D"], "#ACCCFB")
        self.assertGreater(opt_a["min_basemap_delta_E00"], 20.0)
        opt_b = bkg.audit_ramp(["#EBF4FF", "#A8CAEE", "#5B95D0", "#2464AB", "#0D3A6E"], "#E8ECEF")
        self.assertTrue(opt_b["monotone_L"])
        self.assertLessEqual(opt_b["L_step_ratio"], 1.5)

    def test_html_export_succeeds(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "kg.html"
            bkg.export_html(out)
            txt = out.read_text(encoding="utf-8")
            self.assertIn("AINIE-KG-HEATMAP-V1", txt)
            self.assertIn("HR-01-NORM-RATE", txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
