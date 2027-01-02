# S3 Implementation Plan: B2B Obligation Rules & Reusable AppShell Template Layer

> **Date:** 2027-01-02  
> **Branch:** `feature/s3-rules-and-appshell-templates` (from `main` `758f0d3`)  
> **Methodology:** Superpowers (`writing-plans` → `test-driven-development` RED→GREEN → `verification-before-completion`) + `pstack` (`interrogate` + `blast-radius` run-proven adversarial review)

## Objective
Wire the L0 B2B ontology design rules (`DR-B2B-SHELL-REQUIRED`, `DR-B2B-WIDTH-BUDGET`, `DR-B2B-LOADING-HONESTY`, `DR-B2B-DATA-HONESTY`) and `ui_base_spec.json` v2.0.0 structural tokens into:
1. Canonical capabilities & obligation rules (`CAP-B2B-001/002/003`, `OBL-B2B-SHELL-01`, `OBL-B2B-LOADING-01`, `OBL-B2B-HONESTY-01`, `rule_version: "2.3.0"`).
2. Zero-external-dependency, token-driven AppShell assets (`shared/ui/b2b_app_shell.css`, `shared/ui/b2b_app_shell.js`).
3. Progressive, backwards-compatible inline hooks in `mapdash_template.html`, `ops_workbench_template.html`, and `form_workbench_template.html`, populated by `shared/cli/ainie_generate.py:render_proto()` (single source of truth, zero external `<link>`/`<script src>` URLs, 100% inert when `app_shell_contract` is absent).

## Constraints & Non-Goals
- Keep all **857** legacy template contract assertions passing (`mapdash`: 460, `form`: 221, `ops`: 176).
- Keep all **20** existing test suites passing (total **21** with `tests/test_s3_appshell_templates.py`).
- Preserve the 3 template placeholders (`/*__SPEC_CONFIG__*/{}`, `/*__OBLIGATIONS__*/{}`, `/*__TASK_META__*/{}`) verbatim, once per template, in order, inside `<script>`.
- Do NOT claim `RESEARCH_SUPPORTED` for rules lacking a `MUST_GATE_OK` law; mark `support_tier` honestly as `ENGINEERING_DERIVED` with `evidence_origin: "OWNER_MANDATE_MEASURED"` where grounded in owner mandate / live audit.
- Do NOT fire new B2B rules unconditionally on every `PROCEED` query (would break `test_obligation_rules_v2.py` check #6 empty-set boundary).
- Do NOT touch pre-existing untracked files under `docs/design/` or write to iCloud.

## Steps
1. Write `tests/test_s3_appshell_templates.py` first and verify **RED**.
2. Add `shared/ui/b2b_app_shell.css` and `shared/ui/b2b_app_shell.js` aligned with `ui_base_spec.json` v2.0.0 (`shell`, `density_modes`, `data_table`, `states`, `motion`, `a11y`, `focus`).
3. Add inline injection markers `/*__B2B_APP_SHELL_CSS__*/` / `/*__B2B_APP_SHELL_JS__*/` and progressive bootstrap hook to `mapdash_template.html`, `ops_workbench_template.html`, and `form_workbench_template.html`, and wire inline substitution (+ optional `app_shell_contract` passthrough) in `shared/cli/ainie_generate.py`.
4. Add `CAP-B2B-001..003` to `kb/capabilities/AI-NIE_required_capabilities.jsonl`, matching context tags to `kb/rules/context_tag_lexicon_ext.json`, and `OBL-B2B-SHELL-01` / `OBL-B2B-LOADING-01` / `OBL-B2B-HONESTY-01` to `kb/rules/design_obligation_rules.json` (`2.3.0`).
5. Update `shared/ui/ui_base_spec.json` `consumption_status` accurately.
6. Run `tests/test_s3_appshell_templates.py` (**GREEN**) and all 21 test suites.
7. Open PR #7 and run mandatory `pstack` `interrogate` + `blast-radius` review; fix verified findings and re-verify.

## Out of Scope (S4/S5)
- `ainie_generate.py:compile_spec()` `CAP-B2B-001/002/003` structural bindings and emitting `app_shell_contract` directly from `TaskContract.app_shell` (S3 exposes the `render_proto()` payload + `SPEC_CONFIG` passthrough hook only).
- `ainie-audit` / `ainie-spec` / `ainie-proto` skill doc upgrades (`D-SHELL-IA`, `D-VISUAL-MULTI-VP`, `D-DATA-HONESTY`).
- Jingpai `v4` pilot regeneration and multi-viewport visual audit.
