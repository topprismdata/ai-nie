---
name: ainie-proto
description: Use when generating a state-complete, single-file runnable HTML prototype from a validated AI-NIE InteractionSpec IR, with built-in State Harness (DEMO/TEST/STUDY modes) and AINIE_Telemetry cognitive friction event logging.
---

# ainie-proto — State-Complete & Telemetry-Instrumented Prototype Skill

## Role
Consume a validated `TaskContract.json` + `InteractionSpec.json` and produce a single-file runnable `prototype.html` that implements both the target AI-NIE 4-layer architecture and deterministic state/telemetry instrumentation.

## Mandatory Engineering Contract

1. **Pre-Flight Check**:
   - Verify `InteractionSpec.json` passes `ainie_kb.py validate` and `design_status == "GENERATABLE"`.
2. **DOM & State Machine Completeness**:
   - Every state in `fsm.states` MUST map to its declared `ui_container_id` (`panel-load`, `panel-case`, `panel-empty`, `panel-errors`, `panel-permission`, `panel-review`, `panel-success`).
   - Every `critical_evidence_bindings` item MUST render inside its declared `ui_container_id` and remain co-visible in `normal` and `review` states without requiring cross-tab memory switching.
   - Validation errors (`validation_error`) MUST render a `PAT-GOV-ERR-005` Error Summary container with `tabindex="-1"`, focus it automatically on trigger, and provide anchor links that focus the target field/evidence control.
3. **Run Modes & State Harness (`DEMO` / `TEST` / `STUDY`)**:
   - Support URL query parameters `?mode=DEMO|TEST|STUDY&variant=B|A&state=<state_id>`.
   - In `DEMO` and `TEST` modes, render the top `State Harness` bar allowing instant state switching, Variant A (multi-tab baseline counter-example) vs. Variant B (AI-NIE co-visible) comparison, and one-click `SessionTrace.json` export.
   - In `STUDY` mode, hide the harness bar and tag events with `trace_kind = "HUMAN_STUDY"` (`event_source = "USER"`).
4. **Built-in `AINIE_Telemetry` Kernel**:
   - Record standardized events (`task_start`, `view_switch`, `evidence_inspect`, `filter_change`, `backtrack`, `error_trigger`, `review_confirm`, `submit_attempt`, `state_enter`, `task_end`) with monotonic `seq` and `t_rel_ms`.
   - Expose `window.AINIE_Telemetry.exportTrace()` returning a JSON object strictly conforming to `shared/schemas/SessionTrace.schema.json`.
5. **Single-File AppShell & Token Integration (`ui_base_spec.json` v2.0.0)**:
   - Consume canonical tokens from `shared/ui/ui_base_spec.json` v2.0.0 (`shell`, `density_modes`, `data_table`, `states`, `motion`, `a11y`, `focus`) and inline `shared/ui/b2b_app_shell.css` + `shared/ui/b2b_app_shell.js` via single-pass substitution in `render_proto()` (ZERO external `<script src>`, `<link>`, or `http(s)://` URLs).
   - Serialize embedded JSON strictly through `_safe_inline_json()` (escaping `<`, `\u2028`, `\u2029`) to prevent `</script>` breakouts and cross-placeholder corruption; render untrusted text via `textContent` only.
   - Support canonical `shell_mode` enum `FULL_COLLAPSIBLE | FULL_FIXED | EMBEDDED_IN_PORTAL | STANDALONE_WALL` (fallback `active_nav_path` → breadcrumb); remain 100% inert when `app_shell_contract` is absent.
   - Render visible nav icons + `aria-label` + `title` when `FULL_COLLAPSIBLE` collapses (`208px↔56px`), auto-collapse at `1366px` when needed to keep `>=900px` canvas, and keep sticky filter bars `<=64px` with zero floating legend collisions.
6. **Honest Async States & Data Caveats**:
   - Use `AINIE_AppShell.renderHonestState()` for `LAZY_UNLOADED` / `SKELETON` (strictly `aria-busy="true"`, NEVER emit `"暂无数据"` or whitespace/zero-width variants), `TRUE_EMPTY` (reason + recovery), `ERROR` (`role="alert"` + retry), `PERMISSION_BLOCKED`, and `STALE_DATA_BADGE` (`#6B21A8`/`#FAF5FF`/`#E9D5FF`, icon+text dual encoding).
   - Render registered `known_data_caveats` via `caveat_banners` with `role="status"` and non-color-only icon+text markers.
