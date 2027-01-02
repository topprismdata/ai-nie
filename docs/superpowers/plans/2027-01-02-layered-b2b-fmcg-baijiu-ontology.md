# Layered B2B → FMCG → Baijiu → Company Adapter Ontology (S0) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:test-driven-development and superpowers:verification-before-completion. Execute task-by-task on branch `feature/layered-b2b-fmcg-baijiu-ontology`.

**Goal:** Build and verify AI-NIE's 4-layer modular ontology foundation (`L0 Universal B2B UI/Decision` → `L1 FMCG Industry` → `L2 Baijiu/Health-Spirit Sub-Industry` → `L3 Thin Company Adapter`) with Crossref-verified DOIs, zero-orphan knowledge graph validation, seamless mounting of `AINIE-ONT-HEATMAP-V1`, and a minimal Jingpai adapter proof.

**Architecture:** Grounded in Gruber (1993, `10.1006/knac.1993.1008`), Guarino (1998, FOIS '98 four-level separation), and ISO/IEC 21838-2:2021 (BFO hub-and-spoke modularity). Each layer is stored as a focused JSON artifact under `kb/ontology/`, strictly distinguishing `LITERATURE_VERIFIED_DOI`, `NORMATIVE_STANDARD`, `FOUNDATIONAL_TEXT_NO_DOI`, `INDUSTRY_PRACTICE`, and `CASE_MEASURED_EVIDENCE`. A single deterministic builder/validator (`kb/ontology/build_layered_kg.py`) compiles and validates the cross-layer graph (`layered_knowledge_graph.json`), detects orphan nodes, invalid predicates, broken cross-layer mounts, malformed/known-bad DOIs, and viewport/shell constraint conflicts.

**Tech Stack:** Python 3.10+ stdlib (`json`, `pathlib`, `re`, `unittest`), JSON Schema Draft 2020-12 structure for L3 adapter, Crossref REST API (already verified offline snapshot in this commit).

---

## File Structure

- Create: `docs/superpowers/plans/2027-01-02-layered-b2b-fmcg-baijiu-ontology.md` — this plan.
- Create: `kb/ontology/b2b_ui_ontology.json` — **L0** Universal B2B UI/Shell/Floorplan/State/Decision ontology (`AINIE-ONT-B2B-V1`), mounting `AINIE-ONT-HEATMAP-V1`.
- Create: `kb/ontology/fmcg_ontology.json` — **L1** FMCG/CPG unified retail & commercial ontology (`AINIE-ONT-FMCG-V1`), extending L0 with Crossref-verified empirical marketing laws and APQC/GS1/ARTS standards.
- Create: `kb/ontology/baijiu_extension.json` — **L2** Chinese Baijiu & Health-Spirit sub-industry extension (`AINIE-ONT-BAIJIU-V1`), extending L1 with verified Baijiu consumer research and honestly tagged `INDUSTRY_PRACTICE` concepts (five-code serialization, scan/open-bottle off-take, grey-market/price inversion, occasion channels).
- Create: `kb/ontology/company_adapter.schema.json` — **L3** thin company adapter contract (`AINIE-SCHEMA-COMPANY-ADAPTER-V1`).
- Create: `kb/ontology/adapters/jingpai_adapter.example.json` — minimal L3 proof mapping Jingpai's 23 offices (e.g., 粤海办→广东+海南), A1–A5 lifecycle aliases, and owner parameters without duplicating L1/L2 knowledge.
- Create: `kb/ontology/build_layered_kg.py` — compiles `layered_knowledge_graph.json`, validates all 4 layers + mounted heatmap ontology, resolves conflicts (`check_shell_viewport_conflict`), and exports standalone offline HTML visualization.
- Create: `kb/ontology/layered_knowledge_graph.json` — compiled cross-layer knowledge graph output.
- Create: `tests/test_layered_ontology.py` — TDD integrity, DOI, inheritance, conflict-resolution, L3-adapter, and HTML export tests.

---

### Task 1: Write Failing Tests (RED)

**Files:**
- Create: `tests/test_layered_ontology.py`

- [ ] Write `TestLayeredOntology` covering:
  1. `test_all_four_layers_and_adapter_exist` — confirms L0/L1/L2/L3 files and Jingpai example load as valid JSON with expected `ontology_id` / `$id` and `extends` chain (`L2 -> L1 -> L0`, `L0 mounts AINIE-ONT-HEATMAP-V1`).
  2. `test_layered_kg_structural_integrity` — runs `blk.validate_layered_kg()` and asserts `verdict == "PASS"`, 0 orphans, 0 dangling edges, 0 invalid predicates, 0 duplicate IDs across L0/L1/L2/L3/heatmap.
  3. `test_all_dois_well_formed_and_not_known_bad` — checks every `EvidenceSource` DOI across L0/L1/L2 matches `^10\.\d{4,9}/\S+$`, excludes `tests/test_reference_integrity.py::KNOWN_BAD_DOIS`, and explicitly rejects the 2 bad snippet DOIs (`10.1287/mksc.1080.0436`, `10.1287/mksc.19.3.274.11797`).
  4. `test_evidence_class_honesty` — verifies `INDUSTRY_PRACTICE` items never carry fabricated DOIs and every `LITERATURE_VERIFIED_DOI` item carries a real DOI.
  5. `test_shell_viewport_conflict_rule` — verifies `blk.check_shell_viewport_conflict(shell_mode="FULL_FIXED", viewport="1366x768", persistent_right_drawer_px=332)` returns a conflict warning/error while `shell_mode="FULL_COLLAPSIBLE"` or `persistent_right_drawer_px=0` returns `PASS`.
  6. `test_jingpai_thin_adapter_conforms_and_stays_thin` — verifies `jingpai_adapter.example.json` satisfies required fields of `company_adapter.schema.json`, maps `粤海办` to `["广东省", "海南省"]`, maps `A1..A5` to standard L1 lifecycle states, and declares no forbidden private redefinitions of L1/L2 metrics.
  7. `test_html_export_succeeds` — verifies `blk.export_html(out)` produces a standalone HTML containing `AINIE-KG-LAYERED-V1`, `AINIE-ONT-B2B-V1`, `AINIE-ONT-FMCG-V1`, `AINIE-ONT-BAIJIU-V1`, and `AINIE-ONT-HEATMAP-V1`.
- [ ] Run: `python3 tests/test_layered_ontology.py` — **Expected: FAIL** (missing `build_layered_kg` module / ontology JSONs).

### Task 2: Author L0, L1, L2 Ontologies & L3 Adapter Schema + Jingpai Proof (GREEN)

**Files:**
- Create: `kb/ontology/b2b_ui_ontology.json`
- Create: `kb/ontology/fmcg_ontology.json`
- Create: `kb/ontology/baijiu_extension.json`
- Create: `kb/ontology/company_adapter.schema.json`
- Create: `kb/ontology/adapters/jingpai_adapter.example.json`

- [ ] Encode **L0 (`AINIE-ONT-B2B-V1`)**: 6 layers (Business/Decision, App Shell/Nav, Floorplan/Layout/Viewport, Data/State/Honesty, Component/Viz mounting `AINIE-ONT-HEATMAP-V1`, Governance/Evidence/Probe), shell modes (`FULL_COLLAPSIBLE`, `FULL_FIXED`, `EMBEDDED_IN_PORTAL`, `STANDALONE_WALL`), Fiori-aligned floorplans, system states, anti-patterns (including `AP-B2B-01` dropping left sidebar inside multi-module portal, `AP-B2B-02` lazy-load false empty state, `AP-B2B-03` sticky bar obscuring header, `AP-B2B-04` wide fixed sidebar + wide fixed drawer at 1366px), and verified ontology engineering sources (Gruber 1993, Guarino 1998, ISO/IEC 21838-2:2021).
- [ ] Encode **L1 (`AINIE-ONT-FMCG-V1`)**: extends `AINIE-ONT-B2B-V1`. Standardized FMCG entities (Channel, Outlet, Distributor, SKU, ConsumerCohort, Territory, Promotion, TradeEvent), core canonical metrics (Penetration, PurchaseFrequency, DoubleJeopardyBenchmark, NumericDistribution, WeightedDistribution_ACV, PCV, Velocity/OffTake, PromoPassThrough, RFM_CLV_Tier, BrandEquity), decision rules (`MUST`/`PREFERS` linking KPI decompositions to floorplans and charts), standards (APQC PCF, GS1 CBV, NRF ARTS), and all 12 Crossref-verified FMCG DOIs.
- [ ] Encode **L2 (`AINIE-ONT-BAIJIU-V1`)**: extends `AINIE-ONT-FMCG-V1`. Spirits/Baijiu/Health-Spirit entities & metrics (FiveCodeHierarchy, OpenBottleScanRate vs ShipmentVolume, ChannelPriceInversion, GreyMarketTransshipment, OccasionChannel: OnTradeDining/Banquet/GroupBuy/GeneralTrade, SeasonalPulse: SpringFestival/MidAutumn, ABV/Flavor/PackSpec), consumer health & youth research (Metcalf et al. 2021 `10.1186/s13011-021-00369-8`, Li et al. 2025 `10.59865/abacj.2025.32`), clearly tagging China-specific serialization/price-disk norms as `INDUSTRY_PRACTICE`.
- [ ] Encode **L3 (`company_adapter.schema.json`)** + **`jingpai_adapter.example.json`**: strictly maps aliases, territory rollup (`23 offices → 31 mainland provinces`, excluding HK/Macao/Taiwan), lifecycle aliases (`A1..A5`), active shell mode (`FULL_COLLAPSIBLE`), data reconciliation gap note (`8,155.2万 vs 5,632.5万 = 2,522.7万`), and private thresholds — zero duplication of L1/L2 definitions.

### Task 3: Implement `build_layered_kg.py` & Generate `layered_knowledge_graph.json`

**Files:**
- Create: `kb/ontology/build_layered_kg.py`
- Create: `kb/ontology/layered_knowledge_graph.json`

- [ ] Implement deterministic graph compiler combining L0 + L1 + L2 + L3 proof + mounted `AINIE-ONT-HEATMAP-V1` summary node.
- [ ] Implement `validate_layered_kg()` (unique IDs, valid node types, valid predicates, zero dangling edges, zero orphan nodes, valid `extends` chain, evidence class integrity).
- [ ] Implement `check_shell_viewport_conflict()` using exact width budget math from L0 (`viewport_w - sidebar_w - right_drawer_w < min_canvas_w`).
- [ ] Implement `export_html(out_path)` producing self-contained offline HTML graph visualization.
- [ ] Run `python3 kb/ontology/build_layered_kg.py --build` to emit `layered_knowledge_graph.json`.

### Task 4: Full Verification, Self-Review & PR

- [ ] Run: `python3 tests/test_layered_ontology.py` (expect all PASS).
- [ ] Run full regression suite: `for t in tests/test_*.py; do python3 "$t" || exit 1; done` (expect all 18/18 suites PASS).
- [ ] Check `git status` & `git diff --stat` (ensure pre-existing untracked files in `docs/design/` remain untouched).
- [ ] Commit cleanly, push feature branch, open PR via `gh pr create --body-file - <<'EOF'`.
