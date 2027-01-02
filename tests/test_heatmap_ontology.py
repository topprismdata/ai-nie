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

    def test_ui_base_spec_heatmap_palettes_pass_ciede2000_and_wcag(self):
        spec = json.loads((REPO / "shared/ui/ui_base_spec.json").read_text())
        hp = spec["tokens"]["color"]["heatmap_palettes"]

        def cr(h1: str, h2: str) -> float:
            def lum(h: str) -> float:
                r, g, b = (bkg._srgb_to_lin(v) for v in bkg.hex_to_rgb(h))
                return 0.2126 * r + 0.7152 * g + 0.0722 * b
            l1, l2 = lum(h1), lum(h2)
            return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)

        seq = hp["sequential_warm_uniform"]
        aud = bkg.audit_ramp(seq["stops"], "#ACCCFB")
        self.assertTrue(aud["monotone_L"])
        self.assertLessEqual(aud["L_step_ratio"], 1.05)
        self.assertGreaterEqual(aud["min_delta_E00"], 14.0)
        self.assertGreaterEqual(aud["min_basemap_delta_E00"], 30.0)
        for bg, fg in zip(seq["stops"], seq["adaptive_labels"]):
            self.assertGreaterEqual(cr(bg, fg), 4.5, (bg, fg))

        div = hp["diverging_blue_crimson"]
        for bg, fg in zip(div["stops"], div["adaptive_labels"]):
            self.assertGreaterEqual(cr(bg, fg), 4.5, (bg, fg))
        div_aud = bkg.audit_ramp(div["stops"])
        self.assertGreaterEqual(div_aud["min_delta_E00"], 20.0)

        bt = hp["brand_theme_warm_crimson"]
        self.assertGreaterEqual(cr("#FFFFFF", bt["primary"]), 4.5)
        self.assertGreaterEqual(cr(bt["text_primary"], bt["canvas"]), 4.5)
        self.assertGreaterEqual(cr(bt["table_header_text"], bt["surface_soft"]), 4.5)

    def test_html_export_succeeds(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "kg.html"
            bkg.export_html(out)
            txt = out.read_text(encoding="utf-8")
            self.assertIn("AINIE-KG-HEATMAP-V1", txt)
            self.assertIn("HR-01-NORM-RATE", txt)

    def test_pr_c_heatmap_validator_and_semantics(self):
        import copy
        ont = json.loads((REPO / "kb/ontology/heatmap_ontology.json").read_text(encoding="utf-8"))
        kg = json.loads((REPO / "kb/ontology/heatmap_knowledge_graph.json").read_text(encoding="utf-8"))
        ids = {n["id"] for n in kg["nodes"]}
        self.assertIn("EV-WCAG-22", ids)
        self.assertNotIn("EV-WCAG22", ids)
        edges = {(e["src"], e["pred"], e["dst"]) for e in kg["edges"]}
        self.assertIn(("HF-CHOROPLETH", "FORBIDS", "DS-RAW-COUNT"), edges)
        self.assertIn(("DS-NORM-RATE", "FORBIDS", "CS-RAINBOW"), edges)
        self.assertIn(("DS-SIGNED-DEV", "FORBIDS", "CS-RAINBOW"), edges)
        self.assertNotIn(("HF-GRID-BIN", "MITIGATES", "AP-HM-06"), edges)
        jp03 = next(n for n in kg["nodes"] if n["id"] == "CASE-JP-03")
        self.assertIn("ΔE00=7.66", jp03["summary"])
        self.assertIn("-1.4 漂到 +9.2", jp03["summary"])

        # Self-loop, dup edge, banned DOI rejected
        k_sl = copy.deepcopy(kg)
        k_sl["edges"].append({"src": "HF-MATRIX", "pred": "APPLIES_TO", "dst": "HF-MATRIX"})
        self.assertIn("SELF_LOOP", " ".join(bkg.validate_kg(ont, k_sl)["problems"]))
        k_dp = copy.deepcopy(kg)
        k_dp["edges"].append(copy.deepcopy(k_dp["edges"][0]))
        self.assertIn("DUPLICATE_EDGE", " ".join(bkg.validate_kg(ont, k_dp)["problems"]))
        k_bd = copy.deepcopy(kg)
        next(n for n in k_bd["nodes"] if n["id"] == "EV-LIU-HEER-2018")["doi"] = "10.1097/01.NAJ.0000413931.05937.7d"
        self.assertIn("BANNED_DOI", " ".join(bkg.validate_kg(ont, k_bd)["problems"]))

        for bad_hex in ("#123", "red", "#GGGGGG", "", "#ABCDEF\n", " #ABCDEF "):
            with self.assertRaises(ValueError):
                bkg.hex_to_rgb(bad_hex)

        # Non-dict root, unhashable IDs, bool True==1 spoof, empty/flat audit_ramp
        self.assertEqual(bkg.validate_kg(ont, "bad")["verdict"], "FAIL")
        k_unhash = copy.deepcopy(kg)
        k_unhash["nodes"].append({"id": {"bad": 1}, "type": "HeatmapFamily"})
        self.assertEqual(bkg.validate_kg(ont, k_unhash)["verdict"], "FAIL")
        k_bool = copy.deepcopy(kg)
        k_bool["nodes"].append({"id": True, "type": "HeatmapFamily"})
        k_bool["edges"].append({"src": 1, "pred": "APPLIES_TO", "dst": "HF-MATRIX"})
        self.assertEqual(bkg.validate_kg(ont, k_bool)["verdict"], "FAIL")
        self.assertIn("10.1287/mksc.1080.0436", bkg._known_bad_dois())
        self.assertFalse(bkg.audit_ramp([])["monotone_L"])
        self.assertEqual(bkg.audit_ramp(["#FFFFFF", "#FFFFFF", "#000000"])["L_step_ratio"], float("inf"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
