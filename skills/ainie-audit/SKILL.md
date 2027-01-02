---
name: ainie-audit
description: Use when auditing an AI-NIE HTML prototype against its InteractionSpec IR using Playwright + axe-core deterministic checks (state reachability, review gate enforcement, critical evidence co-visibility, Error Summary focus management) to produce AuditReport.json.
---

# ainie-audit — Dual-Track Deterministic & Cognitive Contract Auditor Skill

## Role
Execute automated browser verification against `prototype.html` and `InteractionSpec.json`, producing a schema-validated `AuditReport.json` with explicit `PASS` / `PASS_WITH_LIMITATIONS` / `FAIL` / `NOT_TESTED` verdict.

## Mandatory Audit Checks (D-Track Deterministic Gates)

1. **`D-SCHEMA` (Contract & Trace Schema Gate)**:
   - `TaskContract.json`, `InteractionSpec.json`, and exported `SessionTrace.json` pass JSON Schema Draft 2020-12 validation.
2. **`D-FSM-REACHABILITY` (All Applicable States Reachable)**:
   - Load `prototype.html` via local HTTP server and verify every state in `fsm.states` renders visibly and exclusively when triggered.
3. **`D-GUARD-REVIEW` (High-Risk Review Gate Non-Bypassable)**:
   - In `normal` state, attempting `submit_attempt` before inspecting all required `critical_evidence` MUST transition to `validation_error` (never `review` or `success`).
   - After inspecting all required `critical_evidence`, `begin_review` transitions to `review`, and only `review_confirm` inside `review` reaches `success`.
4. **`D-EVIDENCE-COVISIBLE` (BICID H2 Co-Visibility Gate)**:
   - Assert all bound `critical_evidence` containers (`evidence-receivable`, `evidence-history`, `evidence-ai-rationale`) are simultaneously visible in the viewport/DOM during decision-making in `normal` and `review` states without tab-switching loss.
5. **`D-ERROR-FOCUS` (`PAT-GOV-ERR-005` Focus & Jump Gate)**:
   - Triggering `validation_error` moves `document.activeElement` to the Error Summary container (`#panel-errors`) and clicking an error link focuses the corresponding unreviewed evidence/input control.
6. **`D-A11Y-AXE` (Accessibility Gate)**:
   - Run `axe-core` or semantic ARIA/label/contrast assertions; assert `critical/serious == 0` and record `human_accessibility_review` in `manual_review_required`.
7. **`D-SHELL-IA` (B2B AppShell & Width Budget Gate)**:
   - Verify `app_shell_contract.shell_mode` matches canonical enum `FULL_COLLAPSIBLE | FULL_FIXED | EMBEDDED_IN_PORTAL | STANDALONE_WALL` (`InteractionSpec.schema.json`).
   - Multi-module B2B pages MUST render semantic `<aside aria-label="主导航">` + `<nav aria-label="Breadcrumb">` (unless `EMBEDDED_IN_PORTAL` / `STANDALONE_WALL`).
   - Collapsed `FULL_COLLAPSIBLE` rail (`208px↔56px`) MUST keep visible nav icons (`.ainie-shell-nav-icon`), `aria-label`, `title`, and synced `aria-expanded` on programmatic or click toggle.
   - Enforce width budget `viewport_width - effective_sidebar_px - persistent_right_drawer_px >= 900` (fail or auto-collapse when violated; at `1280px`, `56px + 332px` yields `892px < 900px`).
8. **`D-VISUAL-MULTI-VP` (Multi-Viewport Layout & Real Screenshot Gate)**:
   - Inspect real rendered surfaces across `1280×720`, `1366×768`, and `1440×900` (token checks alone NEVER substitute for screenshot review).
   - **Screenshot-before-link rule**: EVERY HTML artifact shown to the user (including `ainie_layout_diff.py` wireframe/bundle outputs themselves) MUST be rendered and visually inspected via headless browser before linking — never share an uninspected output.
   - Verify zero horizontal overflow/clipping, sticky filter bars `<=64px` without obscuring titles or chart first rows, zero floating legend/control collisions (`LR-BOTTOM-DOCK`), WCAG 2.2 AA text contrast (`4.5:1`), **non-text graphic contrast (`3:1`, SC 1.4.11)**, and **interactive target size (`>=24px`, SC 2.5.8, or document compact-overview trade-off explicitly)**.
9. **`D-DATA-HONESTY` (Lazy-Load & Reconciliation Honesty Gate)**:
   - Run `tests/blackbox_dom_probes_src.js` across iframes where applicable (contrast, focus visibility, lazy-load API trigger ratio, TTFB, clipping).
   - `LAZY_UNLOADED` / `SKELETON` states MUST set `aria-busy="true"` and MUST NEVER emit `"暂无数据"` (nor whitespace/zero-width bypasses such as `"暂无 数据"` / `"暂\u200b无数据"`).
   - `TRUE_EMPTY` MUST explain the filter reason and recovery action; `as_of`, `STALE_DATA_BADGE`, and registered `known_data_caveats` MUST appear visibly with non-color-only icon+text markers.
10. **`D-LAYOUT-DIFF` (Page-Level Before/After LayoutDiff & Evidence Tiers)**:
   - When auditing a layout redesign (`CAP-UIV-008` / `layout_redesign_diff`), capture snapshots via `tests/layout_snapshot_probe_src.js` (Playwright/CDP or DevTools Console paste for SSO/CAPTCHA apps; record cross-origin iframes as `CROSS_ORIGIN_UNREACHABLE`, never `0`).
   - Run `shared/cli/ainie_layout_diff.py` (`diff` / `validate` / `render-html --mode wireframe|orca-inline|bundle`). Keep strict separation across `TIER_1A_ZERO_CONTRACT`, `TIER_1B_ANCHORED_DOM` (`null` when unanchored — never guessed), `TIER_2_MODEL_SALIENCY` (System-1 proxy via optional `shared/cli/ainie_saliency_adapter.py`, never real eye tracking), and `TIER_3_CONCEPTUAL_HYPOTHESIS`.
   - Default to `--mode wireframe` (zero-bitmap, `<512 KB`, XSS-safe). `share_safe=false` bitmaps require `--allow-unredacted-internal` and stay strictly internal. Attach outputs via `AuditReport.test_artifacts[]` / `findings[].artifact_ref` without altering `AuditReport.schema.json`.

## Mandatory Pre-Merge Gate (`pstack`)
Before marking an AI-NIE change ready for merge, run **`pstack`** adversarial review (`interrogate` + `blast-radius`, run-proven findings only) against the branch diff and fix every verified P0/P1 finding. State honestly when all reviewers share the host model family (no cross-vendor judge).
