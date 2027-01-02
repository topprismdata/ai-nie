# S1: AppShell & 4-Layer Ontology Contract Wiring Implementation Plan

> **For agentic workers:** Follow strict TDD (RED -> GREEN -> Verify -> PR) on branch `feature/s1-appshell-ontology-contracts`.

**Goal:** Wire the S0 4-layer ontology stack (`AINIE-ONT-B2B-V1` -> `FMCG` -> `Baijiu` -> `CompanyAdapter`) into `TaskContract.schema.json`, `InteractionSpec.schema.json`, and `shared/cli/ainie_kb.py` without breaking any existing fixtures or examples.

**Architecture:** Additive optional properties (`ontology_ref`, `app_shell` on `TaskContract`; `app_shell_contract`, `ontology_bindings` on `InteractionSpec`) validated strictly by `validate_contracts()` via `kb/ontology/build_layered_kg.py` (`check_shell_viewport_conflict`, `validate_adapter`, node-ID referential integrity). Add read-only CLI command `ainie_kb.py ontology-query` over `layered_knowledge_graph.json`.

**Tech Stack:** Python 3.10+ stdlib, `jsonschema` Draft 2020-12, `unittest`.

---

## File Structure
- Modify: `shared/schemas/TaskContract.schema.json` (add optional `ontology_ref`, `app_shell`)
- Modify: `shared/schemas/InteractionSpec.schema.json` (add optional `app_shell_contract`, `ontology_bindings`)
- Modify: `shared/cli/ainie_kb.py` (add `query_layered_ontology()`, `ontology-query` CLI subcommand, and S1 referential/budget/adapter checks inside `validate_contracts()`)
- Create: `tests/test_s1_appshell_contracts.py` (TDD suite covering schema, positive Jingpai contract, 1366px conflict refusal, dangling ontology IDs, invalid adapter refusal, `ontology-query` CLI, and backwards compatibility)

## Verification
- Run `python3 tests/test_s1_appshell_contracts.py` (RED before impl, GREEN after).
- Run `python3 shared/cli/ainie_kb.py ontology-query --layer L2_SUBINDUSTRY_BAIJIU --type DesignRule`.
- Run all 19 suites: `for t in tests/test_*.py; do python3 "$t"; done`.
