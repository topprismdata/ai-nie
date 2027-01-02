#!/usr/bin/env python3
"""Regression tests for necessity-tiered attention gating (GPT R2 ruling 2026-11-12).

These tests lock the ARCHITECTURE, not incidental values:
  * MUST-tier attention rules prune the design space at compile time (refuse, never emit).
  * SHOULD-tier attention rules never block emission; they surface as a tuning plan.
  * Missing declaration for an applicable MUST gate is a violation (fail-closed).
  * WCAG thresholds are independent of project tokens (a bad token cannot lower the bar).
  * Every MUST gate carries a runtime probe: static gate is not rendered-surface proof.
"""
from __future__ import annotations
import copy, json, pathlib, sys, unittest, unittest.mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_attn_gate as gate
import ainie_generate as gen

UI = json.loads((REPO / "shared/ui/ui_base_spec.json").read_text())
FACTS_PATH = REPO / "research/pilot/C_ROUTE_PANEL_DRYRUN_R1/facts_panel_task_attn.json"
# Test fixture is decoupled from business facts: the mapdash task facts legitimately
# declare document_flow (that asset is page-scrolling), so tests need their own valid contract.
FACTS = json.loads(FACTS_PATH.read_text())
FACTS["facts"]["attention_contract"] = json.loads(
    (pathlib.Path(__file__).parent / "fixtures/attention_contract_valid.json").read_text())
QUERY = (REPO / "research/pilot/C_ROUTE_PANEL_DRYRUN_R1/TASK_BRIEF.md").read_text()
UIV_CAPS = {f"CAP-UIV-{i:03d}" for i in range(1, 8)}

def facts_with(mutate):
    d = copy.deepcopy(FACTS)
    mutate(d["facts"]["attention_contract"])
    return d


class TestNecessitySplit(unittest.TestCase):
    def test_valid_contract_passes_all_must_gates(self):
        r = gate.evaluate_must_gates(FACTS, UI, UIV_CAPS)
        self.assertEqual(r["verdict"], "PASS", r["violations"])
        self.assertEqual(len(r["results"]), len(gate.MUST_GATES))

    def test_every_must_gate_has_runtime_probe(self):
        """A compile gate without a rendered-surface twin would be self-certifying."""
        for g in gate.MUST_GATES:
            self.assertTrue(g["runtime_probe"].startswith("attn."), g["gate_id"])
            self.assertEqual(g["necessity"], "MUST")
            self.assertTrue(g["law_refs"], g["gate_id"])

    def test_should_targets_never_block(self):
        """SHOULD-tier violations must not produce a refusal."""
        d = facts_with(lambda a: a.update({"refinements": ["行长严重超标", "组块数 12"]}))
        r = gate.evaluate_must_gates(d, UI, UIV_CAPS)
        self.assertEqual(r["verdict"], "PASS")
        plan = gate.build_refinement_plan(UIV_CAPS, d)
        self.assertGreater(plan["target_count"], 0)
        self.assertEqual(plan["stage"], "POST_GENERATION")

    def test_refinement_plan_carries_transfer_boundary_for_cowan(self):
        """Cowan 4±1 is sequence-retention capacity, not a visual scan cap -> SHOULD only."""
        plan = gate.build_refinement_plan(UIV_CAPS, FACTS)
        chunk = next(t for t in plan["targets"] if t["target_id"] == "ATTN-S04-CHUNK-CARDINALITY")
        self.assertIn("transfer_boundary", chunk)
        self.assertIn("序列保持", chunk["transfer_boundary"])
        must_ids = {g["gate_id"] for g in gate.MUST_GATES}
        self.assertNotIn("ATTN-S04-CHUNK-CARDINALITY", must_ids)


class TestFailClosed(unittest.TestCase):
    def test_missing_encoding_refuses(self):
        d = facts_with(lambda a: a.pop("encoding"))
        r = gate.evaluate_must_gates(d, UI, UIV_CAPS)
        self.assertEqual(r["verdict"], "REFUSE")
        self.assertIn("ATTN-M01-CHANNEL-DISJOINT", {v["gate_id"] for v in r["violations"]})

    def test_missing_fold_declaration_refuses(self):
        d = facts_with(lambda a: a.pop("fold"))
        r = gate.evaluate_must_gates(d, UI, UIV_CAPS)
        self.assertIn("ATTN-M04-PRIMARY-TASK-IN-FOLD", {v["gate_id"] for v in r["violations"]})

    def test_whole_contract_absent_refuses(self):
        d = copy.deepcopy(FACTS)
        d["facts"].pop("attention_contract")
        r = gate.evaluate_must_gates(d, UI, UIV_CAPS)
        self.assertEqual(r["verdict"], "REFUSE")
        self.assertGreaterEqual(len(r["violations"]), 5)


class TestChannelDisjoint(unittest.TestCase):
    def test_color_carrying_two_semantics_refuses(self):
        """The actual R1 defect: colour encoded both category and state."""
        d = facts_with(lambda a: a["encoding"].update({"color_semantics": "state", "category_carrier": "color"}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "REFUSE")
        v = next(v for v in r["violations"] if v["gate_id"] == "ATTN-M01-CHANNEL-DISJOINT")
        self.assertIn("类别", v["rule_zh"])

    def test_state_color_with_label_category_passes(self):
        d = facts_with(lambda a: a["encoding"].update({"color_semantics": "state", "category_carrier": "axis_label"}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])

    def test_chrome_color_colliding_with_risk_hex_refuses(self):
        d = facts_with(lambda a: a["encoding"].update({
            "color_semantics": "state",
            "category_carrier": "axis_label",
            "chrome_primary_hex": "#8B1E2D",
            "risk_hex": "#8B1E2D",
        }))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "REFUSE")
        self.assertIn("ATTN-M01-CHANNEL-DISJOINT", {v["gate_id"] for v in r["violations"]})

    def test_neutral_slate_chrome_disjoint_from_risk_hex_passes(self):
        d = facts_with(lambda a: a["encoding"].update({
            "color_semantics": "state",
            "category_carrier": "axis_label",
            "chrome_primary_hex": "#1E293B",
            "risk_hex": "#8B1E2D",
        }))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])

    def test_invalid_chrome_hex_refuses_with_clear_reason(self):
        d = facts_with(lambda a: a["encoding"].update({
            "color_semantics": "state",
            "category_carrier": "axis_label",
            "chrome_primary_hex": "not-a-hex",
            "risk_hex": "#8B1E2D",
        }))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "REFUSE")
        v = next(v for v in r["violations"] if v["gate_id"] == "ATTN-M01-CHANNEL-DISJOINT")
        self.assertIn("不是合法 hex 色值", v["detail"])


class TestFoldConstraint(unittest.TestCase):
    def test_page_scroll_layout_refuses(self):
        """The 1666px defect: primary task below the fold cannot be polished into view."""
        d = facts_with(lambda a: a["fold"].update({"layout_strategy": "document_flow_page_scroll"}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-006"})
        self.assertEqual(r["verdict"], "REFUSE")
        v = next(v for v in r["violations"] if v["gate_id"] == "ATTN-M04-PRIMARY-TASK-IN-FOLD")
        self.assertIn("视口内固定工作台", v["remediation_zh"])

    def test_undersized_min_viewport_refuses(self):
        d = facts_with(lambda a: a["fold"].update({"min_viewport": {"width": 1024, "height": 600}}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-006"})
        self.assertIn("ATTN-M04-PRIMARY-TASK-IN-FOLD", {v["gate_id"] for v in r["violations"]})


class TestConclusionAndChrome(unittest.TestCase):
    def test_conclusion_restating_numbers_refuses(self):
        d = facts_with(lambda a: a["conclusion"].update({"restates_numbers": True}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-006"})
        self.assertIn("ATTN-M05-CONCLUSION-FIRST", {v["gate_id"] for v in r["violations"]})

    def test_chrome_in_first_screen_refuses(self):
        d = facts_with(lambda a: a["governance_chrome"].update({"in_first_screen": True}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-006"})
        self.assertIn("ATTN-M06-CHROME-NOT-FIRST", {v["gate_id"] for v in r["violations"]})

    def test_no_metrics_page_skips_conclusion_gate(self):
        r = gate.evaluate_must_gates(FACTS, UI, {"CAP-UIV-006"}, has_metrics=False)
        row = next(x for x in r["results"] if x["gate_id"] == "ATTN-M05-CONCLUSION-FIRST")
        self.assertEqual(row["status"], "NOT_APPLICABLE")


class TestTokenIndependence(unittest.TestCase):
    def test_bad_tokens_cannot_lower_wcag_floor(self):
        """GPT ruling: token internal consistency is not token reasonableness."""
        bad = copy.deepcopy(UI)
        bad["tokens"]["color"]["text_secondary"] = "#C8CDD6"   # ~1.7:1 on white
        r = gate.evaluate_must_gates(FACTS, bad, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "REFUSE")
        v = next(v for v in r["violations"] if v["gate_id"] == "ATTN-M03-CONTRAST-FLOOR")
        self.assertTrue(any(f["pair"].startswith("text_secondary") for f in v["measured"]["failures"]))

    def test_thresholds_are_module_constants_not_token_values(self):
        self.assertEqual(gate.WCAG["text_normal"], 4.5)
        self.assertEqual(gate.WCAG["text_large"], 3.0)
        self.assertNotIn("wcag", json.dumps(UI["tokens"]).lower())

    def test_muted_token_meets_decoration_floor(self):
        """Regression for the real defect the gate found: #98A2B3 was 2.58:1."""
        c = UI["tokens"]["color"]
        for bg in ("surface", "page_bg"):
            self.assertGreaterEqual(gate.contrast_ratio(c["text_muted"], c[bg]), 3.0)

    def test_focus_token_meets_size_and_contrast(self):
        r = gate.evaluate_must_gates(FACTS, UI, {"CAP-UIV-004"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])
        thin = copy.deepcopy(UI)
        thin["tokens"]["focus"]["outline_width_px"] = 1
        r2 = gate.evaluate_must_gates(FACTS, thin, {"CAP-UIV-004"})
        self.assertIn("ATTN-M08-FOCUS-VISIBLE", {v["gate_id"] for v in r2["violations"]})


class TestLiteratureAuthorization(unittest.TestCase):
    """2026-11-12 audit: 34 laws checked against primary sources. 4 DOIs pointed at
    unrelated papers, 1 claim was direction-reversed, 3 effect sizes were fabricated.
    A MUST gate must not launder an unverified heuristic as an empirical law."""

    def test_authorization_self_check_is_clean(self):
        r = gate.audit_gate_authorization()
        self.assertEqual(r["verdict"], "CLEAN", r["problems"])

    def test_no_must_gate_cites_not_usable_law(self):
        """Whatever the audit currently flags as NOT_USABLE must never back a MUST gate.
        Holds both before recitation (4 banned) and after (0 banned)."""
        auth = gate.load_law_authorization()
        banned = {k for k, v in auth.items() if v["gate_eligibility"] == "NOT_USABLE"}
        for g in gate.MUST_GATES:
            self.assertFalse(set(g["law_refs"]) & banned, g["gate_id"])

    def test_ban_mechanism_actually_rejects(self):
        """Inject a NOT_USABLE law into a gate and prove the self-check catches it.
        Guards against the check silently passing because the ban list is empty."""
        auth = gate.load_law_authorization()
        victim = gate.MUST_GATES[0]
        original = list(victim["law_refs"])
        try:
            auth["__TEST_BANNED_LAW__"] = {"gate_eligibility": "NOT_USABLE", "claim_verdict": "MISATTRIBUTED"}
            victim["law_refs"] = original + ["__TEST_BANNED_LAW__"]
            with unittest.mock.patch.object(gate, "load_law_authorization", return_value=auth):
                r = gate.audit_gate_authorization()
            self.assertEqual(r["verdict"], "VIOLATIONS")
            self.assertTrue(any(p["issue"] == "CITES_NOT_USABLE_LAW" for p in r["problems"]))
        finally:
            victim["law_refs"] = original

    def test_recited_laws_are_traceable(self):
        """The four misattributed laws must carry a recitation record, not vanish."""
        laws = {json.loads(l)["law_id"]: json.loads(l)
                for l in (REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl").read_text().splitlines()}
        for lid in ("EMP-YOST-NORTH-2007-ATTENTION", "EMP-MINIUKOVICH-2014-CLUTTER-GRID",
                    "EMP-BATEMAN-2010-EMBELLISHMENT", "EMP-OULASVIRTA-2018-AIM-METRICS"):
            self.assertTrue(laws[lid].get("status", "").startswith("RECITED"), lid)
            self.assertTrue(laws[lid].get("recitation_note"), lid)
        # Bateman was direction-reversed: the corrected claim must say comprehension was unharmed
        self.assertIn("理解无损", laws["EMP-BATEMAN-2010-EMBELLISHMENT"]["title_zh"])
        self.assertIn("不得用于支撑", laws["EMP-BATEMAN-2010-EMBELLISHMENT"]["design_implication"])

    def test_rosenholtz_budgets_demoted_to_should(self):
        """r=0.83 is a rank-correlation on 25 maps, not a performance threshold."""
        must_ids = {g["gate_id"] for g in gate.MUST_GATES}
        self.assertNotIn("ATTN-M02-CATEGORICAL-BUDGET", must_ids)
        self.assertNotIn("ATTN-M07-SALIENCE-BUDGET", must_ids)
        should = {t["target_id"]: t for t in gate.SHOULD_TARGETS}
        for tid, origin in (("ATTN-S06-CATEGORICAL-BUDGET", "ATTN-M02-CATEGORICAL-BUDGET"),
                            ("ATTN-S07-SALIENCE-BUDGET", "ATTN-M07-SALIENCE-BUDGET")):
            self.assertEqual(should[tid]["demoted_from"], origin)
            self.assertIn("文献核查降级", should[tid]["why_should"])

    def test_owner_mandate_gates_declare_evidence_not_laws(self):
        """Fold/conclusion/chrome gates are owner requirements + measured defects,
        not empirical laws. They must say so explicitly."""
        for g in gate.MUST_GATES:
            if g["authorization"] == "OWNER_MANDATE_MEASURED":
                self.assertTrue(g.get("authorization_evidence"), g["gate_id"])
                self.assertIn("实测", g["authorization_evidence"])

    def test_literature_verified_gates_have_authorized_law(self):
        auth = gate.load_law_authorization()
        for g in gate.MUST_GATES:
            if g["authorization"] == "LITERATURE_VERIFIED":
                self.assertTrue(any(auth.get(r, {}).get("gate_eligibility") == "MUST_GATE_OK"
                                    for r in g["law_refs"]), g["gate_id"])


class TestWorkingMemoryGate(unittest.TestCase):
    """Cowan 2001 operationalization: counts unsupported in-head units, NOT screen elements."""

    def test_over_ceiling_without_mitigation_refuses(self):
        d = facts_with(lambda a: a["working_memory"].update(
            {"simultaneous_unsupported_units": 6, "mitigation": None}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-007"})
        self.assertIn("ATTN-M09-WORKING-MEMORY-LOAD", {v["gate_id"] for v in r["violations"]})

    def test_over_ceiling_with_same_view_mitigation_passes(self):
        d = facts_with(lambda a: a["working_memory"].update(
            {"simultaneous_unsupported_units": 6, "mitigation": "same_view_juxtaposition"}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-007"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])

    def test_many_visible_elements_are_not_counted(self):
        """A dashboard with 40 visible numbers but 2 in-head units must PASS."""
        d = facts_with(lambda a: a["working_memory"].update(
            {"simultaneous_unsupported_units": 2,
             "excluded_visible_elements_note": "40 个数值同屏持续可见，可回看，不计入"}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-007"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])


class TestSplitAttentionGate(unittest.TestCase):
    def test_separated_interdependent_sources_refuse(self):
        d = facts_with(lambda a: a.update({"interdependent_sources": [
            {"pair": "证据↔决策操作", "integration": "SEPARATE_SCREENS"}]}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-007"})
        self.assertIn("ATTN-M10-SPLIT-ATTENTION-INTEGRATION", {v["gate_id"] for v in r["violations"]})

    def test_self_sufficient_redundancy_uses_deletion_branch(self):
        """Redundancy effect: self-sufficient duplicates should be removed, not juxtaposed."""
        d = facts_with(lambda a: a.update({"interdependent_sources": [
            {"pair": "图例↔直接标注", "self_sufficient_redundant": True}]}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-007"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])
        row = next(x for x in r["results"] if x["gate_id"] == "ATTN-M10-SPLIT-ATTENTION-INTEGRATION")
        self.assertEqual(row["measured"]["redundant_branch_skipped"], 1)


class TestQuantitativeEncodingGate(unittest.TestCase):
    """Cleveland & McGill 1984 + Heer & Bostock 2010: aligned position/length for precision."""

    def test_pie_for_precise_comparison_refuses(self):
        d = facts_with(lambda a: a["encoding"].update({"quantitative_charts": [
            {"id": "risk-share", "purpose": "precise_comparison", "form": "pie"}]}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertIn("ATTN-M11-QUANTITATIVE-ENCODING", {v["gate_id"] for v in r["violations"]})

    def test_coarse_share_pie_is_exempt(self):
        d = facts_with(lambda a: a["encoding"].update({"quantitative_charts": [
            {"id": "channel-mix", "purpose": "coarse_share", "form": "pie"}]}))
        r = gate.evaluate_must_gates(d, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])

    def test_aligned_bar_passes(self):
        r = gate.evaluate_must_gates(FACTS, UI, {"CAP-UIV-003"})
        self.assertEqual(r["verdict"], "PASS", r["violations"])


class TestGeneratorIntegration(unittest.TestCase):
    def test_compile_refuses_without_contract(self):
        d = copy.deepcopy(FACTS)
        d["facts"].pop("attention_contract")
        res = gen.compile_spec(QUERY, d, "test-attn-refuse")
        self.assertEqual(res.get("error"), "generation_refused")
        self.assertEqual(res.get("refusal_kind"), "ATTENTION_MUST_GATE_FAILED")
        self.assertEqual(res["attention_gate"]["must_gate"]["verdict"], "REFUSE")

    def test_compile_binds_uiv_and_passes_with_contract(self):
        res = gen.compile_spec(QUERY, FACTS, "test-attn-pass")
        self.assertNotIn("error", res)
        spec = res["spec"]
        bound = {c["capability_id"] for c in spec["obligation_compliance"]}
        self.assertTrue(UIV_CAPS <= bound, sorted(UIV_CAPS - bound))
        gaps = {g["capability_id"] for g in spec["obligation_gaps"]}
        self.assertFalse(UIV_CAPS & gaps)
        self.assertEqual(spec["attention_gate"]["must_gate"]["verdict"], "PASS")
        self.assertGreater(spec["attention_gate"]["refinement_plan"]["target_count"], 0)

    def test_refusal_writes_no_prototype(self):
        """Refusal must be honest non-delivery: no artifact on disk."""
        d = copy.deepcopy(FACTS)
        d["facts"]["attention_contract"]["fold"]["layout_strategy"] = "document_flow_page_scroll"
        res = gen.compile_spec(QUERY, d, "test-attn-no-artifact")
        self.assertEqual(res.get("refusal_kind"), "ATTENTION_MUST_GATE_FAILED")
        self.assertFalse((gen.OUT_ROOT / "test-attn-no-artifact" / "prototype.html").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestRuleEvidenceIntegrity(unittest.TestCase):
    """2026-11-12 audit found MUST rules claiming RESEARCH_SUPPORTED while citing a
    marketing blog (KANBAN-2026) or SHOULD_ONLY laws. Necessity may stay MUST, but the
    evidence claim must match what the literature actually authorizes."""

    def setUp(self):
        self.auth = gate.load_law_authorization()
        self.rules = json.loads((REPO / "kb/rules/design_obligation_rules.json").read_text())["rules"]

    def test_research_supported_must_rules_have_authorized_law(self):
        offenders = []
        for r in self.rules:
            if r["necessity"] != "MUST" or r.get("support_tier") != "RESEARCH_SUPPORTED":
                continue
            if not any(self.auth.get(l, {}).get("gate_eligibility") == "MUST_GATE_OK"
                       for l in r.get("law_refs", [])):
                offenders.append({"rule_id": r["rule_id"], "law_refs": r.get("law_refs", [])})
        self.assertEqual(offenders, [], "MUST+RESEARCH_SUPPORTED without an authorized law")

    def test_no_rule_cites_retracted_law(self):
        laws = {json.loads(l)["law_id"]: json.loads(l)
                for l in (REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl").read_text().splitlines()}
        retracted = {k for k, v in laws.items() if v.get("status") == "RETRACTED_PENDING_RECITATION"}
        for r in self.rules:
            self.assertFalse(set(r.get("law_refs", [])) & retracted, r["rule_id"])

    def test_marketing_source_not_research_supported(self):
        """A downgraded non-empirical source must never back a RESEARCH_SUPPORTED claim."""
        laws = {json.loads(l)["law_id"]: json.loads(l)
                for l in (REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl").read_text().splitlines()}
        non_empirical = {k for k, v in laws.items()
                         if v.get("status") == "DOWNGRADED_NON_EMPIRICAL"
                         or str(v.get("R", "")).startswith("R2_vendor_marketing")}
        self.assertIn("EMP-KANBAN-2026-WIP-SCAN", non_empirical)
        for r in self.rules:
            if r.get("support_tier") == "RESEARCH_SUPPORTED":
                self.assertFalse(set(r.get("law_refs", [])) & non_empirical, r["rule_id"])

    def test_kanban_downgrade_is_recorded(self):
        laws = {json.loads(l)["law_id"]: json.loads(l)
                for l in (REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl").read_text().splitlines()}
        k = laws["EMP-KANBAN-2026-WIP-SCAN"]
        self.assertEqual(k["status"], "DOWNGRADED_NON_EMPIRICAL")
        self.assertIn("无量化数据", k["quantitative_findings"])
        self.assertIn("Cowan", k["downgrade_reason"])
