# S4 Implementation Plan: Skill Upgrades, `compile_spec()` `CAP-B2B-*` Bindings & `EMBEDDED_IN_PORTAL` Parity

> **Date:** 2027-01-02  
> **Branch:** `feature/s4-skills-and-compile-bindings` (from `main` `50b78e0`)  
> **Methodology:** Superpowers (`writing-plans` → `test-driven-development` RED→GREEN → `verification-before-completion`) + `pstack` (`interrogate` + `blast-radius` run-proven adversarial review)

## Objective
Close the S3→S4 handoff gaps and align all runtime assets, compiler outputs, and agent skills:
1. **Fix `shell_mode` enum drift**: align `shared/ui/b2b_app_shell.js` and `shared/ui/b2b_app_shell.css` (and S3 tests) from `EMBEDDED_PORTAL` to canonical **`EMBEDDED_IN_PORTAL`** matching `InteractionSpec.schema.json`, `TaskContract.schema.json`, `company_adapter.schema.json`, and `build_layered_kg.py`. Also honor `active_nav_path` as fallback for `breadcrumb` in `b2b_app_shell.js`.
2. **Bind `CAP-B2B-001/002/003` in `shared/cli/ainie_generate.py:compile_spec()`**:
   - `CAP-B2B-001` → emit schema-valid top-level `spec["app_shell_contract"]` (validated against `InteractionSpec.schema.json` `properties.app_shell_contract`!) and bind `["app_shell_contract"]`, turning `ainie_generate.py` `proto` passthrough live.
   - `CAP-B2B-002` → `sections.loading_honesty_policy` (`forbid_false_empty: true`, `unloaded_fallback: "SKELETON"`).
   - `CAP-B2B-003` → `sections.data_honesty_policy` (`require_as_of: true`, `require_caveat_banner: true`, `non_color_only_marker: true`).
   - Simple lookup queries without `CAP-B2B-*` emit none of these fields.
3. **Upgrade the 3 core skills** (`skills/ainie-audit/SKILL.md`, `skills/ainie-spec/SKILL.md`, `skills/ainie-proto/SKILL.md`):
   - `ainie-audit`: add `D-SHELL-IA`, `D-VISUAL-MULTI-VP` (`1280/1366/1440`), `D-DATA-HONESTY`, `tests/blackbox_dom_probes_src.js` integration, and mandatory `pstack` run-proven adversarial gate note.
   - `ainie-spec`: add layered ontology consultation (`ainie_kb.py ontology-query`), optional thin L3 company adapter (`company_adapter.schema.json`), `TaskContract.app_shell` / `InteractionSpec.app_shell_contract` width-budget contract (`>=900px`, exact 4-mode enum), and `CAP-B2B-001/002/003` checklist items.
   - `ainie-proto`: add `ui_base_spec.json` v2.0.0 consumption, inline `b2b_app_shell.{css,js}` single-pass + `_safe_inline_json()` contract, zero external URLs, honest async state rules (`LAZY_UNLOADED`/`SKELETON`/`STALE_DATA_BADGE`/`caveat_banners`), and multi-viewport readiness.

## Known Boundaries / Deferred to S5
- Unmocked `ainie_generate.py proto` on shipped raw templates still hits the pre-existing `ainie_attn_gate` `viewport_fixed_workbench: False` / missing `#scheme-verdict` check.
- `compile_spec()` emits a default `FULL_COLLAPSIBLE` 1440/208/0 `app_shell_contract` with schema-legal `active_nav_path`; explicit `TaskContract.app_shell` override flags and `nav_items` authoring are S5/future work.
- Regenerating Jingpai「用户热力分布」`v4` prototype and multi-viewport screenshot audit.
- Modifying pre-existing untracked files under `docs/design/` or writing to iCloud.
