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
