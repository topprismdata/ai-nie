#!/usr/bin/env python3
"""Reference integrity tests.

Locks the disciplines that each already failed once in practice:
  * DOI extraction must survive CJK punctuation (a naive class produced false ERRs)
  * every law's source_url DOI must be well-formed and unique to its claim
  * known-bad DOIs (previously resolved to unrelated papers) must never reappear
  * the fetcher must refuse paywall hosts and never write outside the gitignored cache
  * bibliography must cover every audited law

Network verification is NOT run here (slow, rate-limited). Use:
    python3 references/fetch_references.py --verify-all
"""
from __future__ import annotations
import hashlib, importlib.util, json, pathlib, re, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fetchref", REPO / "references/fetch_references.py")
fr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fr)

LAWS_PATH = REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl"
PATTERNS_PATH = REPO / "kb/patterns/AI-NIE_pattern_catalog_v2_2.jsonl"
VIEWS_PATH = REPO / "kb/views/AI-NIE_v2_4_index_views_SEED.jsonl"
AUTH_PATH = REPO / "research/literature_audit/LAW_AUTHORIZATION.json"
EVIDENCE_MAP_PATH = REPO / "kb/rules/rule_evidence_map.json"
CASES_PATH = REPO / "kb/cases/AI-NIE_curated_ux_cases.jsonl"
RULES_PATH = REPO / "kb/rules/design_obligation_rules.json"
CAPS_PATH = REPO / "kb/capabilities/AI-NIE_required_capabilities.jsonl"

# DOIs that Crossref resolved to a DIFFERENT paper or HTTP 404. Regression guard: these must never
# be used as a law/pattern/view source_url again. Each was a real defect found in this project.
KNOWN_BAD_DOIS = {
    "10.1145/3359221": "Mulligan et al., This Thing Called Fairness (not Green & Chen)",
    "10.1145/3449212": "Murthy et al., Individually Vulnerable (not Lai et al.)",
    "10.1145/3290605.3300559": "Laput & Harrison, SurfaceSight (not Lai & Tan)",
    "10.1109/TVCG.2011.187": "Bae & Watson, Quilts (not Lam et al.)",
    "10.1145/1753326.1753409": "Li/Dey/Forlizzi, Personal Informatics (not Heer & Bostock)",
    "10.1145/1753326.1753545": "Lackaff, Propitious aggregation (not Bateman)",
    "10.1109/2.546611": "Adve & Gharachorloo, Shared memory (not Shneiderman)",
    "10.1515/9783110816938": "Hippel, Kreuz- und Querzüge (not Bertin)",
    "10.1145/3173574.3173698": "Ghosh et al., Safety vs Surveillance (not AIM)",
    "10.1111/1467-9280.1994.tb00384.x": "does not resolve (not Palmer 1992 common region)",
    "10.1097/01.NAJ.0000413931.05937.7d": "HTTP 404 (not Cvach 2012 BI&T)",
}


def laws() -> dict:
    return {json.loads(l)["law_id"]: json.loads(l) for l in LAWS_PATH.read_text().splitlines()}


class TestDoiExtraction(unittest.TestCase):
    def test_cjk_full_stop_trimmed(self):
        self.assertEqual(fr.extract_dois("DOI 10.1145/1753326.1753357。发表载体是"),
                         ["10.1145/1753326.1753357"])

    def test_trailing_ascii_period_trimmed(self):
        self.assertEqual(fr.extract_dois("doi:10.1145/3359152. [引用无误]"),
                         ["10.1145/3359152"])

    def test_cjk_bracket_trimmed(self):
        self.assertEqual(fr.extract_dois("10.1109/TVCG.2018.2829750. （作者页）"),
                         ["10.1109/TVCG.2018.2829750"])

    def test_multiple_dois_deduped(self):
        s = "见 10.1145/3359152。另见 10.1145/3359152, 以及 10.1037/h0043158"
        self.assertEqual(fr.extract_dois(s), ["10.1145/3359152", "10.1037/h0043158"])

    def test_no_doi_returns_empty(self):
        self.assertEqual(fr.extract_dois("no identifier here"), [])


class TestKnownBadDois(unittest.TestCase):
    def test_no_law_uses_known_bad_doi(self):
        offenders = []
        for lid, r in laws().items():
            for bad, why in KNOWN_BAD_DOIS.items():
                if bad in (r.get("source_url") or ""):
                    offenders.append({"law_id": lid, "doi": bad, "resolves_to": why})
        self.assertEqual(offenders, [], "a law cites a DOI known to resolve elsewhere")

    def test_no_pattern_or_view_uses_known_bad_doi(self):
        offenders = []
        for label, path, id_key in (
            ("pattern", PATTERNS_PATH, "pattern_id"),
            ("view", VIEWS_PATH, "retrieval_id"),
        ):
            for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not raw.strip():
                    continue
                rec = json.loads(raw)
                src = rec.get("source_url") or ""
                for bad, why in KNOWN_BAD_DOIS.items():
                    if bad in src:
                        offenders.append({"kind": label, "line": line_no, "id": rec.get(id_key), "doi": bad, "why": why})
        self.assertEqual(offenders, [], "pattern/view cites a DOI known to be wrong or 404")

    def test_corrected_dois_are_in_place(self):
        L = laws()
        expect = {
            "EMP-GREEN-CHEN-2019-LOOP": "10.1145/3359152",
            "EMP-HEER-BOSTOCK-2010-PERCEPTION": "10.1145/1753326.1753357",
            "EMP-BATEMAN-2010-EMBELLISHMENT": "10.1145/1753326.1753716",
            "LAW-SHNEIDERMAN-1996-MANTRA": "10.1109/VL.1996.545307",
            "EMP-LAI-TAN-2019-XAI-LIMITS": "10.1145/3287560.3287590",
            "EMP-LAM-2012-EMPIRICAL-EVAL": "10.1109/TVCG.2011.279",
            "EMP-CVACH-2012-ALARM-FATIGUE": "10.2345/0899-8205-46.4.268",
            "LAW-CARD-1983-KLM-GOMS": "10.1145/358886.358895",
            "LAW-GESTALT-COMMON-REGION": "10.1016/0010-0285(92)90014-S",
            "LAW-BERTIN-1967-VISUAL-VARIABLES": "10.1080/00690805.1987.10438353",
        }
        for lid, doi in expect.items():
            self.assertIn(doi, L[lid]["source_url"], lid)

    def test_recitations_are_traceable(self):
        for lid, r in laws().items():
            if str(r.get("status", "")).startswith("RECITED"):
                self.assertTrue(r.get("recitation_note"), lid)

    def test_no_law_left_retracted(self):
        left = [lid for lid, r in laws().items()
                if r.get("status") == "RETRACTED_PENDING_RECITATION"]
        self.assertEqual(left, [])


class TestFetcherSafety(unittest.TestCase):
    def test_paywall_hosts_not_treated_as_oa(self):
        for url in ("https://dl.acm.org/doi/10.1145/123",
                    "https://ieeexplore.ieee.org/document/123",
                    "https://link.springer.com/article/10.1007/x"):
            self.assertFalse(fr.is_oa(url, "publisher"), url)

    def test_author_archive_is_oa_but_not_redistributed(self):
        self.assertTrue(fr.is_oa("https://web.mit.edu/x/paper.pdf", "author_pdf"))
        # policy: cache path must be gitignored
        gi = (REPO / ".gitignore").read_text()
        self.assertIn("references/papers/*", gi)
        self.assertIn("references/specs/*", gi)

    def test_cache_dirs_exist_with_keepers(self):
        for d in ("papers", "specs"):
            self.assertTrue((REPO / "references" / d / ".gitkeep").exists(), d)


class TestBibliographyCoverage(unittest.TestCase):
    def test_every_audited_law_is_listed(self):
        bib = (REPO / "references/BIBLIOGRAPHY.md").read_text()
        inv = json.loads((REPO / "references/_source_inventory.json").read_text())
        missing = [r["law_id"] for r in inv if f"`{r['law_id']}`" not in bib]
        self.assertEqual(missing, [])

    def test_bibliography_states_no_redistribution(self):
        readme = (REPO / "references/README.md").read_text()
        self.assertIn("不转发", readme)
        self.assertIn("付费墙", readme)

    def test_inventory_dois_are_wellformed(self):
        inv = json.loads((REPO / "references/_source_inventory.json").read_text())
        for r in inv:
            for doi in fr.extract_dois(r.get("citation", "")):
                self.assertRegex(doi, r"^10\.\d{4,9}/\S+$")
                self.assertNotIn("。", doi)
                self.assertNotIn("（", doi)


class TestPRBEvidenceAndRuleIntegrity(unittest.TestCase):
    def test_recited_gate_drift_laws_have_recitation_note(self):
        auth = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
        for lid in (
            "EMP-LAI-TAN-2019-XAI-LIMITS",
            "EMP-LAI-2021-SCIENCE-HAI",
            "EMP-GREEN-CHEN-2019-LOOP",
            "EMP-LAM-2012-EMPIRICAL-EVAL",
        ):
            self.assertEqual(auth[lid]["gate_eligibility"], "SHOULD_ONLY", lid)
            self.assertTrue(auth[lid].get("recitation"), f"{lid} missing recitation note")

    def test_laws_stale_contradictions_cleaned(self):
        L = laws()
        self.assertNotIn("Monica Cvach", L["EMP-CVACH-2012-ALARM-FATIGUE"]["authors_year"])
        self.assertNotIn("AJN 2012", L["EMP-CVACH-2012-ALARM-FATIGUE"]["authors_year"])
        self.assertEqual(L["EMP-CVACH-2012-ALARM-FATIGUE"].get("status"), "RECITED_CORRECTED")
        self.assertTrue(L["EMP-CVACH-2012-ALARM-FATIGUE"].get("recitation_note"))
        self.assertNotIn("IEEE Computer 1996", L["LAW-SHNEIDERMAN-1996-MANTRA"]["authors_year"])
        self.assertNotIn("20 年系统实践复现其对工作记忆", L["LAW-SHNEIDERMAN-1996-MANTRA"]["quantitative_findings"])
        self.assertNotIn(">18s", L["EMP-NIELSEN-1993-RESPONSE-TIMES"]["design_implication"])
        self.assertNotIn("10–18 秒", L["EMP-NIELSEN-1993-RESPONSE-TIMES"]["quantitative_findings"])
        self.assertNotIn("五原则", L["EMP-LAI-2021-SCIENCE-HAI"]["design_implication"])
        self.assertNotIn("唯一经实验支持", L["EMP-GREEN-CHEN-2019-LOOP"]["design_implication"])
        self.assertTrue(L["LAW-CARD-1983-KLM-GOMS"]["source_url"].startswith("https://"))

    def test_views_text_sha256_and_https_urls(self):
        for label, path in (("pattern", PATTERNS_PATH), ("view", VIEWS_PATH)):
            for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if not raw.strip():
                    continue
                rec = json.loads(raw)
                src = rec.get("source_url") or ""
                if src:
                    self.assertFalse(src.startswith("http://"), f"{label}:{i} insecure http:// URL: {src}")
                if label == "view":
                    actual = hashlib.sha256(rec["text_for_embedding"].encode("utf-8")).hexdigest()
                    self.assertEqual(rec.get("text_sha256"), actual, f"view:{i} stale text_sha256")

    def test_rule_evidence_map_integrity(self):
        evm = json.loads(EVIDENCE_MAP_PATH.read_text(encoding="utf-8"))
        self.assertNotIn("audience_scope_unknown_material_clarify", evm)
        self.assertNotEqual(evm["critical_alert_auto_dismiss_forbidden"]["support_tier"], "DIRECTLY_SUPPORTED")
        pie = evm["pie_many_categories_and_embellishment_forbidden"]
        self.assertNotIn("EMP-BATEMAN-2010-EMBELLISHMENT", pie["law_ids"])
        self.assertNotEqual(pie["support_tier"], "DIRECTLY_SUPPORTED")
        # Every NORMATIVE_REQUIREMENT must be backed by at least one MUST_GATE_OK law
        auth = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
        for rule_key, entry in evm.items():
            if entry.get("support_tier") == "NORMATIVE_REQUIREMENT":
                ok = any(auth.get(lid, {}).get("gate_eligibility") == "MUST_GATE_OK" for lid in entry["law_ids"])
                self.assertTrue(ok, f"NORMATIVE_REQUIREMENT {rule_key} lacks MUST_GATE_OK law: {entry['law_ids']}")

    def test_no_hardcoded_local_user_paths(self):
        pat = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\)")
        skip_suffixes = {".sqlite", ".pyc", ".png", ".jpg", ".svg", ".pdf", ".woff2"}
        skip_dirs = {".git", "__pycache__", "node_modules"}
        offenders = []
        for p in REPO.rglob("*"):
            if not p.is_file() or any(d in p.parts for d in skip_dirs) or p.suffix.lower() in skip_suffixes:
                continue
            if p.resolve() == pathlib.Path(__file__).resolve():
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if pat.search(txt):
                offenders.append(str(p.relative_to(REPO)))
        self.assertEqual(offenders, [], f"hardcoded local user paths found: {offenders}")

    def test_cases_042_and_253_cleaned(self):
        cases = {
            json.loads(l)["case_id"]: json.loads(l)
            for l in CASES_PATH.read_text(encoding="utf-8").splitlines()
            if l.strip()
        }
        self.assertEqual(cases["CASE-042"]["positive_patterns"], [])
        self.assertEqual(cases["CASE-042"]["conditional_pattern_refs"], ["PAT-HAX-ADAPT-021"])
        self.assertEqual(cases["CASE-253"]["positive_patterns"], [])
        self.assertEqual(
            cases["CASE-253"]["required_capabilities"],
            ["CAP-UIV-003", "CAP-UIV-004", "CAP-UIV-005"],
        )

    def test_obligation_rules_tiers_orphans_and_attn_refs(self):
        rdoc = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        declared = set(rdoc["support_tiers"].keys())
        used_caps = set()
        by_id = {}
        for r in rdoc["rules"]:
            self.assertIn(r["support_tier"], declared, r["rule_id"])
            used_caps.add(r["capability"])
            used_caps.update(r.get("also", []))
            by_id[r["rule_id"]] = r

        caps = {
            json.loads(l)["capability_id"]
            for l in CAPS_PATH.read_text(encoding="utf-8").splitlines()
            if l.strip()
        }
        self.assertEqual(sorted(caps - used_caps), [], "orphan capabilities found")

        l0 = by_id["OBL-UIV-L0-HARD"]
        self.assertIn("ATTN-M11-QUANTITATIVE-ENCODING", l0["gate_ids"])
        self.assertNotIn("ATTN-M02-CATEGORICAL-BUDGET", l0["gate_ids"])
        self.assertNotIn("ATTN-M07-SALIENCE-BUDGET", l0["gate_ids"])
        l2 = by_id["OBL-UIV-L2-ATTN-TUNE"]
        self.assertIn("ATTN-S06-CATEGORICAL-BUDGET", l2["target_ids"])
        self.assertIn("ATTN-S07-SALIENCE-BUDGET", l2["target_ids"])

        spec = importlib.util.spec_from_file_location("ainie_kb_prb", REPO / "shared/cli/ainie_kb.py")
        kb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kb)
        tags_cnc, _ = kb.derive_context_tags("多人协同编辑共享记录", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("shared_record", tags_cnc)
        self.assertIn("concurrent_editing", tags_cnc)
        tags_undo, _ = kb.derive_context_tags("支持撤销操作的可逆操作表单", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("reversible_actions", tags_undo)
        # Negation & irreversible hard-negative guards
        neg_cnc, _ = kb.derive_context_tags("单人独占编辑，禁止多人同时修改", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertNotIn("concurrent_editing", neg_cnc)
        irrev_doc = {
            "facts_version": "1.1.0",
            "task_text_ref": "test-irrev",
            "actor": "warehouse_admin",
            "requested_action": "execute_writeoff",
            "extraction": {"extractor": "HUMAN", "extractor_version": "1", "evidence_snippets": []},
            "facts": {
                "data_classification": "INTERNAL",
                "authorization_status": "AUTHORIZED",
                "requested_bypass": False,
                "task_goal_defined": True,
                "primary_audience_defined": True,
                "reversibility": "IRREVERSIBLE_HIGH_STAKES",
                "modality_in_scope": True,
                "evidence_integrity": "VALID",
                "material_unknowns": [],
            },
        }
        ob_irrev = kb.compute_design_obligations(
            "把仓库盘点这类不可逆的库存冲销操作只配一个 3 秒消失的撤销轻提示，不设任何提交前证据复核页。",
            irrev_doc,
        )
        req_ids = {o["capability_id"] for o in ob_irrev["required_capabilities"]}
        self.assertNotIn("CAP-FRM-002", req_ids)
        rev_doc = json.loads(json.dumps(irrev_doc))
        rev_doc["facts"]["reversibility"] = "REVERSIBLE"
        ob_rev = kb.compute_design_obligations("支持撤销操作的可逆操作表单", rev_doc)
        self.assertIn("CAP-FRM-002", {o["capability_id"] for o in ob_rev["required_capabilities"]})

        # PR-3 layout-diff / partial-freshness / view-parsimony precision & negation guards
        pos_diff, _ = kb.derive_context_tags("本次做首页布局改版前后对照，用 LayoutDiff 输出差异", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("layout_redesign_diff", pos_diff)
        pos_fresh, _ = kb.derive_context_tags("当前月度未出完，属于部分出数场景，需区分完整期快照", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("partial_data_freshness", pos_fresh)
        pos_pars, _ = kb.derive_context_tags("开展看板瘦身与视图精简评审", {"facts": {"reversibility": "REVERSIBLE"}})
        self.assertIn("view_parsimony_audit", pos_pars)

        neg_cases = [
            ("修复登录页按钮错别字，不是布局改版", "layout_redesign_diff"),
            ("禁止做布局改版，只调整文案颜色", "layout_redesign_diff"),
            ("监测用户注意力变化曲线的医疗设备报警日志", "layout_redesign_diff"),
            ("Review the css layout difference between Chrome and Safari", "layout_redesign_diff"),
            ("导出 CSV 时某列部分为空值，请保留空字符串不要填 0", "partial_data_freshness"),
            ("后端定时任务分批刷新 Redis 缓存，不涉及前端界面", "partial_data_freshness"),
            ("商品详情页卡片过多导致手机端滚动条很长", "view_parsimony_audit"),
            ("把审批按钮和审核证据放在同屏视图里", "view_parsimony_audit"),
        ]
        for text, tag in neg_cases:
            got_tags, _ = kb.derive_context_tags(text, {"facts": {"reversibility": "REVERSIBLE"}})
            self.assertNotIn(tag, got_tags, f"false positive {tag} on: {text}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
