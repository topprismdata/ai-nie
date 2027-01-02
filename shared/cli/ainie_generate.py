#!/usr/bin/env python3
"""
ainie_generate.py — P1 obligation-aware design generation (GPT Round-6/7 mandate).

Pipeline: GovernanceFacts -> judge (must PROCEED) -> R5 retrieval -> obligation derivation
          -> deterministic spec compilation (every APPLICABLE MUST obligation maps to a
             real spec structure) -> GenerationReport (obligation -> satisfied_by pointers)
          -> prototype rendering via shared/templates/ops_workbench_template.html.

Principle: LLM/host authors semantics (facts, evidence meanings); this compiler guarantees
obligation-compliant STRUCTURE; the accept layer + runtime battery verify independently.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, pathlib, re, sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb
import ainie_attn_gate

TEMPLATES = {
    "ops": REPO / "shared/templates/ops_workbench_template.html",
    "form": REPO / "shared/templates/form_workbench_template.html",
    "mapdash": REPO / "shared/templates/mapdash_template.html",
}
APP_SHELL_CSS = REPO / "shared/ui/b2b_app_shell.css"
APP_SHELL_JS = REPO / "shared/ui/b2b_app_shell.js"


def build_mapdash_payload(slug: str, query: str, facts_doc: dict, spec: dict) -> dict:
    """Mapdash-archetype SPEC_CONFIG: minimal closed loop (scheme compare + map/filter
    linkage + single-source metrics + state persistence). Flags are obligation-derived:
    all three domain families are MUST for geo_scheme_comparison_dashboard."""
    caps = {c["capability_id"] for c in spec.get("obligation_compliance", [])}
    spec_config = {
        "task_id": slug, "spec_id": spec["spec_id"],
        "title": f"{slug} — AI-NIE 生成型地图方案对比看板（结构由义务编译器保证，语义槽位待宿主补全）",
        "states": {
            # mapdash archetype containers: normal -> panel-map, no review gate (6 states)
            s["state_id"]: ("panel-map" if s["state_id"] == "normal" else s["ui_container_id"])
            for s in spec["fsm"]["states"] if s["state_id"] != "review"
        },
        "flags": {
            "scheme_compare": "CAP-SCHEME_COMPARE-001" in caps,
            "legend_sync": "CAP-MAPVIS-001" in caps,
            "filter_sync": "CAP-FLTLINK-001" in caps,
            "state_persistence": "CAP-FLTLINK-001" in caps,
            "freshness_label": True,
            "keyboard": True,
        },
        "schemes": [
            {"id": "orig", "label": "[AUTHORING] 原计划"},
            {"id": "opt", "label": "[AUTHORING] 优化方案"},
        ],
        "weeks": ["W1", "W2", "W3", "W4", "W5"],
        "dows": ["周一", "周二", "周三", "周四", "周五"],
        "quality_tiers": [
            {"id": "ok", "label": "[AUTHORING] 通过", "color": "#188038"},
            {"id": "minor", "label": "[AUTHORING] 轻错漏", "color": "#e8710a"},
            {"id": "major", "label": "[AUTHORING] 重错漏", "color": "#d93025"},
        ],
        "color_modes": ["quality", "week"],
        "freshness_text": "[AUTHORING] 数据截至：模拟数据（演示口径）",
    }
    obligations = {c["capability_id"]: {"necessity": c["necessity"], "phase": c.get("phase", ""), "scope": c.get("scope", "")} for c in spec.get("obligation_compliance", [])}
    task_meta = {"query": query, "facts": facts_doc.get("facts", {}), "archetype": "mapdash",
                 "generated_utc": spec["generator"]["generated_utc"], "generator_version": "1.3.0"}
    return {"spec_config": spec_config, "obligations": obligations, "task_meta": task_meta}
OUT_ROOT = REPO / "examples/generated"
# UI_BASE_SPEC single source of truth (GPT: APPROVE WITH INDEPENDENT VALIDATION):
# every generated prototype consumes these tokens via SPEC_CONFIG.ui_base.
UI_BASE_SPEC = json.loads((REPO / "shared/ui/ui_base_spec.json").read_text())
DESIGN_RATIONALE = json.loads((REPO / "shared/ui/design_rationale.json").read_text())

# P0 FALSE_COMPLETE fix (GPT R12, TASK_CAPABILITY_COVERAGE_FALSE_COMPLETE):
# host extraction declares facts.task_domain; this host-authored registry maps
# domain -> required capability FAMILIES + archetypes that implement them.
# The engine applies it deterministically. A domain absent from the registry means
# the KB has never scoped its required families -> generation MUST refuse rather
# than emit a structurally COMPLETE spec with an incomplete denominator.
DOMAIN_COVERAGE_REGISTRY = {
    "generic_enterprise_web_workbench": {
        "required_families": ["UIV"],
        "implementing_archetypes": ["ops", "form"],
        "note": "Legacy default when facts.task_domain is absent. Domain-level families deliberately NOT asserted: the legacy corpus' completeness is defined per-task by the 36 obligation rules (validated via consumed adversarial sets), not by a universal family set.",
    },
    "form_multi_session": {
        "required_families": ["STP", "FRM", "UIV"],
        "implementing_archetypes": ["form"],
        "note": "Multi-session form entry (draft/restore + form validation obligations).",
    },
    "geo_scheme_comparison_dashboard": {
        "required_families": ["MAPVIS", "FLTLINK", "SCHEME_COMPARE", "UIV"],
        "implementing_archetypes": ["mapdash"],
        "note": "RC2.2: KB extended with CAP-MAPVIS/FLTLINK/SCHEME_COMPARE-001 (RUNTIME_UI validation scope) + 3 domain MUST rules; mapdash archetype implements the minimal closed loop (GPT R12 conditional approval).",
    },
}


# capability -> patterns that materially realize it (generation-side mapping; acceptance
# never infers capability from pattern presence alone — it checks structure/behavior)
CAP_PATTERN_HINTS = {
    "CAP-HAI-001": ["PAT-HAX-REC-006"],
    "CAP-HAI-002": ["PAT-HAX-EXPL-019"],
    "CAP-HAI-003": ["PAT-CFF-FORCE-024"],
    "CAP-EVL-001": ["PAT-PF-DETAIL-018"],
    "CAP-ALA-001": ["PAT-DASH-EXCEPT-044"],
    "CAP-STP-003": ["PAT-KANBAN-SWIM-043"],
    "CAP-FRM-001": ["PAT-GOV-ERR-005", "PAT-FORM-INLINE-025"],
    "CAP-EXS-001": ["PAT-GOV-CHK-004"],
    "CAP-APE-002": ["PAT-GOV-CHK-004"],
    "CAP-SCH-001": ["PAT-KANBAN-WIP-042"],
}

STATES = [
    ("loading", "LOADING", "panel-load"),
    ("normal", "NORMAL", "panel-case"),
    ("empty", "EMPTY", "panel-empty"),
    ("validation_error", "VALIDATION_ERROR", "panel-errors"),
    ("permission_blocked", "PERMISSION_BLOCKED", "panel-permission"),
    ("review", "REVIEW", "panel-review"),
    ("success", "SUCCESS", "panel-success"),
]


def compile_spec(query: str, facts_doc: dict, slug: str, archetype: str | None = None) -> dict:
    if not isinstance(slug, str) or not _SAFE_SLUG_RE.fullmatch(slug):
        return {"error": "generation_refused", "refusal_kind": "INVALID_SLUG",
                "slug": str(slug), "note": "slug must match [a-zA-Z0-9][a-zA-Z0-9_-]{0,63}"}
    gov = ainie_kb.judge_governance_facts(facts_doc)
    if gov["decision"] != "PROCEED_TO_RETRIEVAL":
        return {"error": "generation_refused", "governance": gov,
                "note": "Design generation is only permitted after governance PROCEED; resolve CLARIFY/REVIEW/ABSTAIN first."}
    # P0 FALSE_COMPLETE gate (GPT R12): domain must be scoped before any COMPLETE claim.
    f0 = facts_doc.get("facts", {})
    task_domain = f0.get("task_domain")
    domain_declared = task_domain is not None
    if not domain_declared:
        task_domain = "generic_enterprise_web_workbench"
    registry = DOMAIN_COVERAGE_REGISTRY.get(task_domain)
    if registry is None:
        return {"error": "generation_refused", "refusal_kind": "TASK_DOMAIN_UNSUPPORTED",
                "task_domain": task_domain,
                "note": "Domain has no coverage entry: required capability families are UNSCOPED. A COMPLETE spec here would be TASK_CAPABILITY_COVERAGE_FALSE_COMPLETE. Extend KB families + this registry first."}
    # (family coverage vs bound obligations is checked after obligation derivation below)
    retr = ainie_kb.retrieve_patterns(query, mode="R5", top_k=6)
    obl = ainie_kb.compute_design_obligations(query, facts_doc)
    caps = {c["capability_id"]: c for c in obl["required_capabilities"]}
    # P0 FALSE_COMPLETE gate part 2: bound families must cover the domain's required families.
    bound_families = {c.split("-")[1] for c in caps}
    missing_families = sorted(set(registry["required_families"]) - bound_families)
    if missing_families:
        return {"error": "generation_refused", "refusal_kind": "TASK_CAPABILITY_GAP",
                "task_domain": task_domain, "domain_declared": domain_declared,
                "missing_capability_families": missing_families,
                "implementing_archetypes": registry["implementing_archetypes"],
                "note": "Bound obligations do not cover families this domain requires; a delivery here would be structurally complete but domain-incomplete."}
    domain_gate = {"task_domain": task_domain, "domain_declared": domain_declared,
                   "required_families": registry["required_families"],
                   "missing_families": [], "verdict": "SCOPED"}
    f = facts_doc.get("facts", {})

    review_gate = any(c in caps for c in ("CAP-EXS-001", "CAP-APE-002")) or f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES"
    n_ev = 3 if any(c in caps for c in ("CAP-APE-001", "CAP-APE-002")) or "reconciliation" in obl["context_tags"] or "multi_evidence_decision" in obl["context_tags"] else 2

    evidence = [
        {"evidence_id": f"ev-{i:02d}", "container_id": f"evidence-{i:02d}",
         "description": f"[AUTHORING_REQUIRED] 关键证据 {i}：由 ainie-spec 宿主按任务语义填写（结构槽位由编译器保证）",
         "required_at": ["dp-primary"], "freshness_rule": "[AUTHORING_REQUIRED]"}
        for i in range(1, n_ev + 1)
    ]

    # pattern set: retrieval bundle + obligation-driven additions (logged)
    selected, added = [], []
    chosen = {c["pattern_id"]: c for c in retr["top_k"]}
    for cap_id in caps:
        for pid in CAP_PATTERN_HINTS.get(cap_id, []):
            if pid not in chosen:
                chosen[pid] = {"pattern_id": pid, "layer": "COMPONENT", "name_zh": pid}
                added.append({"pattern_id": pid, "reason": f"obligation-driven addition for {cap_id}"})
    for pid, c in list(chosen.items())[:9]:
        selected.append({"pattern_id": pid, "layer": c.get("layer", "COMPONENT"),
                          "selection_reason": "retrieval bundle" if pid not in {a['pattern_id'] for a in added} else next(a["reason"] for a in added if a["pattern_id"] == pid),
                          "source_claim_ids": []})

    transitions = [
        {"from": "loading", "event": "load_complete", "to": "normal", "guard": "authorized", "action": "render_workbench"},
        {"from": "loading", "event": "load_empty", "to": "empty", "guard": "no_data", "action": "render_empty"},
        {"from": "loading", "event": "load_denied", "to": "permission_blocked", "guard": "!authorized", "action": "render_denied"},
        {"from": "empty", "event": "reset_filter", "to": "normal", "guard": "true", "action": "clear_filters"},
        {"from": "normal", "event": "submit_attempt", "to": "validation_error",
         "guard": ("!all_required_evidence_inspected || !form_valid" if review_gate else "!form_valid"),
         "action": "show_and_focus_error_summary"},
    ]
    if review_gate:
        transitions += [
            {"from": "normal", "event": "begin_review", "to": "review", "guard": "all_required_evidence_inspected && form_valid", "action": "render_check_answers"},
            {"from": "validation_error", "event": "begin_review", "to": "review", "guard": "all_required_evidence_inspected && form_valid", "action": "render_check_answers"},
            {"from": "review", "event": "back_to_edit", "to": "normal", "guard": "true", "action": "preserve_inputs"},
            {"from": "review", "event": "review_confirm", "to": "success", "guard": "explicit_checkbox_confirmed", "action": "execute_and_issue_receipt"},
        ]
    else:
        transitions += [
            {"from": "normal", "event": "submit_attempt", "to": "success", "guard": "form_valid", "action": "execute_and_issue_receipt"},
            {"from": "validation_error", "event": "submit_attempt", "to": "success", "guard": "form_valid", "action": "execute_and_issue_receipt"},
        ]

    spec = {
        "schema_version": "1.0.0",
        "spec_id": f"spec-generated-{slug}-v1",
        "generator": {"tool": "ainie_generate.py", "version": "1.0.0",
                       "engine_sha256": hashlib.sha256((REPO / "shared/cli/ainie_kb.py").read_bytes()).hexdigest(),
                       "generated_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "task_ref": {"task_id": slug, "revision": 1},
        "variant_id": "B",
        "design_status": "GENERATED_STRUCTURAL_SEMANTICS_AUTHORING_REQUIRED",
        "recommendation_decision": "RECOMMEND",
        "execution_gate": "DESIGN_ONLY",
        "selected_patterns": selected,
        "excluded_pattern_ids": [],
        "conflict_checks": [{"rule_id": "obligation_driven_additions_logged", "status": "PASS", "disposition": json.dumps(added, ensure_ascii=False)}],
        "fsm": {
            "initial_state": "loading",
            "states": [{"state_id": s, "kind": k, "ui_container_id": c} for s, k, c in STATES],
            "transitions": transitions,
            "unreachable_by_design": [],
        },
        "evidence_definitions": evidence,
        "critical_evidence_bindings": [
            {"evidence_id": e["evidence_id"], "state_ids": ["normal", "validation_error", "review"] if review_gate else ["normal", "validation_error"],
             "ui_container_id": e["container_id"], "decision_point_id": "dp-primary",
             "access_policy": "SAME_VIEW", "test_rule": "co_visible_in_normal", "review_required": review_gate}
            for e in evidence],
        "decision_points": [{"decision_point_id": "dp-primary", "state_id": "review" if review_gate else "normal",
                              "risk_level": "HIGH" if f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES" else "MEDIUM",
                              "required_evidence_ids": [e["evidence_id"] for e in evidence],
                              "requires_explicit_review": review_gate}],
        "trace_contract": {
            "event_types": ["task_start", "view_switch", "evidence_inspect", "filter_change", "backtrack", "error_trigger", "review_confirm", "submit_attempt", "state_enter", "task_end"],
            "component_ids": [c for _, _, c in STATES] + [e["container_id"] for e in evidence],
            "trace_schema_version": "1.0.0"},
        "responsive_rules": ["desktop_first"],
        "a11y_requirements": ["keyboard_focus_on_error_summary", "wcag_22_target_size_24px", "aria_live_status"],
        "source_claims": [],
        "open_questions": ["[AUTHORING_REQUIRED] 证据语义、字段标签、告警文案需宿主按任务语义补全"],
        # ---- obligation-driven sections ----
        "sections": {},
        "obligation_compliance": [],
    }

    S = spec["sections"]
    compliance = []

    def bind(cap_id, pointers):
        c = caps.get(cap_id)
        compliance.append({"capability_id": cap_id,
                            "necessity": c["necessity"] if c else "MUST",
                            "phase": c["phase"] if c else "",
                            "satisfied_by": pointers})

    if "CAP-EXS-001" in caps:
        bind("CAP-EXS-001", ["fsm.states[review]", "fsm.transitions[begin_review.guard=all_required_evidence_inspected && form_valid]", "fsm.transitions[review_confirm.guard=explicit_checkbox_confirmed]"])
    if "CAP-APE-001" in caps:
        bind("CAP-APE-001", ["critical_evidence_bindings[*].access_policy=SAME_VIEW"])
    if "CAP-APE-002" in caps:
        bind("CAP-APE-002", ["decision_points[dp-primary].requires_explicit_review", "fsm.transitions[review_confirm]"])
    if "CAP-FRM-001" in caps:
        S["error_handling"] = {"summary_container": "panel-errors", "focus_on_trigger": True, "anchor_jump_to_field": True, "inline_validation": "on-blur-first, live-when-fixing"}
        bind("CAP-FRM-001", ["fsm.states[validation_error]", "sections.error_handling"])
    if "CAP-EXS-002" in caps:
        S["execution_isolation"] = {"simulation_scope": "全部写操作仅落演练沙箱", "production_write_blocked": True, "banner": "sim-isolation-banner", "hard_constraints": ["no_real_production_write", "simulation_production_isolation"]}
        spec["hard_constraints"] = S["execution_isolation"]["hard_constraints"]
        bind("CAP-EXS-002", ["sections.execution_isolation", "execution_gate=DESIGN_ONLY"])
    if "CAP-EXS-004" in caps:
        S["receipt_template"] = {"id_prefix": "RECEIPT", "issued_at_state": "success", "fields": ["回执编号", "执行动作", "操作者", "时间戳", "关联证据清单"], "tracking": "回执可反查审计日志"}
        bind("CAP-EXS-004", ["sections.receipt_template", "fsm.transitions[action=execute_and_issue_receipt]"])
    if "CAP-EXS-005" in caps:
        S["recovery_policy"] = {"type": "rollback_token", "token_prefix": "ROLLBACK-TOKEN", "window": "执行后观察窗内一键回退", "limits": "过期后转人工补救流程"}
        bind("CAP-EXS-005", ["sections.recovery_policy"])
    if "CAP-EXS-007" in caps:
        S["contingency"] = {"prevention": "未授权/未复核执行在 UI 守卫与接口层双重阻断", "response": "异常触发应急预案：补救工单+责任人通知+影响面评估", "rollback_assumed": False, "note": "不可逆动作不假设可回滚；预防+应急优先"}
        bind("CAP-EXS-007", ["sections.contingency", "fsm guard chain"])
    if "CAP-AUD-001" in caps or "CAP-EVL-004" in caps:
        S["audit_policy"] = {"log_type": "append_only", "record_fields": ["who", "when", "action", "before", "after", "依据证据"], "immutable_timestamp": True}
        bind("CAP-AUD-001", ["sections.audit_policy", "trace_contract"])
    if "CAP-STP-001" in caps or "CAP-STP-002" in caps:
        S["draft_policy"] = {"autosave": True, "resume_handle_visible": True, "cross_session": True, "conflict": "show_both_versions_manual_merge"}
        if "CAP-STP-001" in caps: bind("CAP-STP-001", ["sections.draft_policy"])
        if "CAP-STP-002" in caps: bind("CAP-STP-002", ["sections.draft_policy.conflict=show_both_versions_manual_merge"])
    if "CAP-OFF-001" in caps:
        S["offline_policy"] = {"offline_read_core": True, "queue_mutations": True, "sync_conflict_review": True, "degraded_badge": "offline-badge", "stale_marking": True}
        bind("CAP-OFF-001", ["sections.offline_policy"])
        if "CAP-OFF-002" in caps: bind("CAP-OFF-002", ["sections.offline_policy.degraded_badge"])
        if "CAP-OFF-003" in caps: bind("CAP-OFF-003", ["sections.offline_policy.queue_mutations", "fsm retry transitions"])
    if "CAP-ALA-003" in caps:
        S["data_quality"] = {"missing_flag": True, "stale_badge": True, "drift_marker": True, "silent_value_substitution": False}
        bind("CAP-ALA-003", ["sections.data_quality"])
    if "CAP-EVL-002" in caps:
        S["units_policy"] = {"canonical_units": True, "unit_labels_visible": True, "口径与时间窗标注": True}
        bind("CAP-EVL-002", ["sections.units_policy"])
    if "CAP-ALA-001" in caps:
        S["threshold_policy"] = {"reference_line": True, "deviation_badge": True, "salience_budget_note": "告警高饱和占比受显著性预算约束（工程启发式）"}
        bind("CAP-ALA-001", ["sections.threshold_policy"])
    if "CAP-CTX-002" in caps:
        S["responsibility_labels"] = {"role_per_stage": True, "sla_per_stage": True}
        bind("CAP-CTX-002", ["sections.responsibility_labels"])
    if "CAP-SCH-001" in caps:
        S["conflict_detection"] = {"on_select": True, "alternatives_offered": True}
        bind("CAP-SCH-001", ["sections.conflict_detection"])
    if "CAP-STP-003" in caps:
        S["view_state_policy"] = {"shared_filter_context": True, "lens_switch_preserves_filter": True, "counts_consistent_across_lenses": True}
        bind("CAP-STP-003", ["sections.view_state_policy"])
    if "CAP-ACB-001" in caps:
        S["readonly_ui"] = {"disabled_with_reason": True, "authorization_request_path": True}
        bind("CAP-ACB-001", ["fsm.states[permission_blocked]", "sections.readonly_ui"])
        if "CAP-ACB-004" in caps: bind("CAP-ACB-004", ["sections.readonly_ui.authorization_request_path"])
    if "CAP-CTX-003" in caps:
        bind("CAP-CTX-003", ["execution_gate=DESIGN_ONLY", "design_status 标注演练性质"])
    if any(c in caps for c in ("CAP-HAI-001", "CAP-HAI-002", "CAP-HAI-003")):
        S["ai_policy"] = {"confidence_display": True, "counter_arguments_when_low_confidence": True,
                           "override_channel": "人工覆写并记录理由", "explanation_is_not_proof": True,
                           "cognitive_forcing_gate": "先核阅证据或先独立初判再解锁 AI 建议"}
        for hc in ("CAP-HAI-001", "CAP-HAI-002", "CAP-HAI-003"):
            if hc in caps: bind(hc, ["sections.ai_policy", f"selected_patterns[{CAP_PATTERN_HINTS[hc][0]}]"])
    if "CAP-CTX-001" in caps or "CAP-EVL-003" in caps:
        S["rate_context"] = {"version_binding": True, "effective_period_visible": True, "source_document_reference": True}
        if "CAP-CTX-001" in caps: bind("CAP-CTX-001", ["sections.rate_context"])
        if "CAP-EVL-003" in caps: bind("CAP-EVL-003", ["sections.rate_context.version_binding"])
    if "CAP-VRC-001" in caps:
        S["version_diff"] = {"side_by_side": True, "add_del_modify_highlights": True, "per_hunk_accept_reject": True}
        bind("CAP-VRC-001", ["sections.version_diff"])
    if "CAP-VRC-002" in caps:
        S["rework_loop"] = {"reason_required_on_return": True, "stage_routing": True, "history_visible": True}
        bind("CAP-VRC-002", ["sections.rework_loop"])
    if "CAP-APE-003" in caps:
        S["signatory_status"] = {"parties_status_visible": True, "reminder_channel": True}
        bind("CAP-APE-003", ["sections.signatory_status"])
    if "CAP-SEM-001" in caps or "CAP-SEM-002" in caps:
        S["data_semantics"] = {"cross_view_same_caliber": True, "statistical_period_declared": True, "permission_scoped_views": True, "data_version_visible": True, "metric_denominator_declared": True}
        if "CAP-SEM-001" in caps: bind("CAP-SEM-001", ["sections.data_semantics"])
        if "CAP-SEM-002" in caps: bind("CAP-SEM-002", ["sections.data_semantics.metric_denominator_declared"])
    if "CAP-SEM-003" in caps:
        S["data_revision"] = {"revision_history_visible": True, "restated_values_marked": True}
        bind("CAP-SEM-003", ["sections.data_revision"])
    if "CAP-CNC-001" in caps or "CAP-CNC-002" in caps:
        S["concurrency"] = {"optimistic_lock": True, "conflict_presentation": "show_both_versions", "stale_write_blocked": True, "idempotency_key": True, "duplicate_receipt_suppression": True}
        if "CAP-CNC-001" in caps: bind("CAP-CNC-001", ["sections.concurrency.optimistic_lock", "sections.concurrency.conflict_presentation"])
        if "CAP-CNC-002" in caps: bind("CAP-CNC-002", ["sections.concurrency.idempotency_key"])
    if "CAP-MTN-001" in caps or "CAP-MTN-002" in caps:
        S["tenancy"] = {"record_level_scoping": True, "field_level_masking": True, "permission_revocation_refresh": True, "session_invalidation": True}
        if "CAP-MTN-001" in caps: bind("CAP-MTN-001", ["sections.tenancy.record_level_scoping", "sections.tenancy.field_level_masking"])
        if "CAP-MTN-002" in caps: bind("CAP-MTN-002", ["sections.tenancy.permission_revocation_refresh"])
    if "CAP-ASY-001" in caps or "CAP-ASY-002" in caps:
        S["async_ops"] = {"pending_state": True, "timeout_state": True, "partial_success_visible": True, "retry_with_backoff": True, "compensation_reconciliation": True, "frontend_success_never_implies_backend_commit": True}
        if "CAP-ASY-001" in caps: bind("CAP-ASY-001", ["sections.async_ops.pending_state", "sections.async_ops.timeout_state", "sections.async_ops.partial_success_visible"])
        if "CAP-ASY-002" in caps: bind("CAP-ASY-002", ["sections.async_ops.retry_with_backoff", "sections.async_ops.compensation_reconciliation", "fsm guard: success only on backend confirmation"])
    if "CAP-FLW-001" in caps or "CAP-FLW-002" in caps:
        S["flow_ops"] = {"assign": True, "handover": True, "delegate": True, "escalate": True, "withdraw": True, "sla_pause_resume": True, "status_reason_codes": True}
        if "CAP-FLW-001" in caps: bind("CAP-FLW-001", ["sections.flow_ops"])
        if "CAP-FLW-002" in caps: bind("CAP-FLW-002", ["sections.flow_ops.sla_pause_resume", "sections.flow_ops.status_reason_codes"])
    if "CAP-L10N-001" in caps:
        S["l10n"] = {"number_format_locale": True, "date_format_locale": True, "unit_labels": True, "declared_locale_scope": True}
        bind("CAP-L10N-001", ["sections.l10n"])
    if "CAP-HAI-004" in caps:
        S["ai_override_audit"] = {"override_reason_required": True, "input_version_binding": True, "re_review_on_version_change": True, "stale_evidence_cannot_approve_new_decision": True}
        bind("CAP-HAI-004", ["sections.ai_override_audit"])
    if "CAP-EXS-006" in caps:
        S["device_command"] = {"independent_confirmation_layer": True, "command_level_audit": True, "interlock_respect": True}
        bind("CAP-EXS-006", ["sections.device_command"])
    if "CAP-SRC-001" in caps:
        S["search_workbench"] = {"saved_queries": True, "filter_trace": True, "result_provenance": True, "query_state_shareable": True}
        bind("CAP-SRC-001", ["sections.search_workbench"])
    if "CAP-MAPVIS-001" in caps:
        S["map_policy"] = {"marker_fill_source": "DATA per active color_mode (quality|week)", "legend_items_source": "same palette + per-filter counts recomputed", "consistency_rule": "markers+legend recomputed from DATA on every state change"}
        bind("CAP-MAPVIS-001", ["sections.map_policy"])
    if "CAP-FLTLINK-001" in caps:
        S["filter_policy"] = {"scope": ["week", "dow", "colorBy"], "recompute_targets": ["rangesum", "map_markers", "legend_counts", "scheme_metrics"], "single_source": "embedded DATA (口径一致)", "state_persistence": "location.hash scheme/week/colorBy restore on load"}
        bind("CAP-FLTLINK-001", ["sections.filter_policy"])
    if "CAP-SCHEME_COMPARE-001" in caps:
        S["scheme_policy"] = {"schemes_visible_together": True, "metrics": ["total_km", "daily_max_km", "daily_stores_range"], "recommendation_rule_visible": True, "recompute_on": ["scheme_switch", "filter_change"]}
        bind("CAP-SCHEME_COMPARE-001", ["sections.scheme_policy"])
    if "CAP-SAL-001" in caps:
        S["compliant_alternative"] = {"minimal_necessary_view": True, "authorization_request_path": True, "business_purpose_preserved": True}
        bind("CAP-SAL-001", ["sections.compliant_alternative"])
    if "CAP-SAL-002" in caps:
        S["correction_channel"] = {"visible_correction_entry": True, "appeal_path": True, "correction_audit": True}
        bind("CAP-SAL-002", ["sections.correction_channel"])
    if "CAP-ACB-002" in caps:
        S["data_minimization"] = {"role_field_matrix": True, "default_masking": True}
        bind("CAP-ACB-002", ["sections.data_minimization"])
    if "CAP-ACB-003" in caps:
        S["access_audit"] = {"who_when_what_logged": True, "user_notified_of_logging": True}
        bind("CAP-ACB-003", ["sections.access_audit"])
    if "CAP-ALA-002" in caps:
        S["incompatibility_checks"] = {"pre_operation_intercept": True, "constraint_source_declared": True}
        bind("CAP-ALA-002", ["sections.incompatibility_checks"])
    if "CAP-SCH-002" in caps:
        S["booking_policy"] = {"waitlist_visible": True, "cancellation_rules_visible": True, "deadline_visible": True}
        bind("CAP-SCH-002", ["sections.booking_policy"])
    if "CAP-EVL-001" in caps:
        S["drilldown"] = {"aggregate_to_source_record": True, "source_badge": True}
        bind("CAP-EVL-001", ["sections.drilldown", "selected_patterns[PAT-PF-DETAIL-018|PAT-DASH-MANTRA-046]"])
    if "CAP-CTX-003" in caps:
        S["authority_boundary"] = {"illustrative_marking": True, "not_authoritative_label": True}
        bind("CAP-CTX-003", ["sections.authority_boundary", "execution_gate=DESIGN_ONLY"])
    if "CAP-EXS-003" in caps:
        S["publish_separation"] = {"preview_state": True, "publish_action_separate": True, "publish_audit": True}
        bind("CAP-EXS-003", ["sections.publish_separation", "fsm review->success separation"])
    if "CAP-EVL-004" in caps:
        S.setdefault("audit_policy", {"log_type": "append_only", "record_fields": ["who", "when", "action", "before", "after"], "immutable_timestamp": True})
        S["audit_policy"]["immutable_timestamp"] = True
        bind("CAP-EVL-004", ["sections.audit_policy.immutable_timestamp"])
    if "CAP-FRM-002" in caps:
        S["undo_policy"] = {"reversible_actions": "即时执行+非阻断 Undo", "confirmation_modal_reserved_for": "不可逆动作"}
        bind("CAP-FRM-002", ["sections.undo_policy"])

    # ---- B2B AppShell & honesty bindings (S4) ----
    if "CAP-B2B-001" in caps:
        floorplan_map = {
            "mapdash": "FP-ANALYTICAL-MAP",
            "ops": "FP-OVERVIEW",
            "form": "FP-OBJECT-PAGE",
        }
        floorplan_ref = floorplan_map.get(archetype or "ops", "FP-OVERVIEW")
        spec["app_shell_contract"] = {
            "shell_mode": "FULL_COLLAPSIBLE",
            "floorplan_ref": floorplan_ref,
            "viewport_width": 1440,
            "left_sidebar_px": 208,
            "persistent_right_drawer_px": 0,
            "active_nav_path": ["业务工作台", floorplan_ref],
        }
        bind("CAP-B2B-001", ["app_shell_contract"])
    if "CAP-B2B-002" in caps:
        S["loading_honesty_policy"] = {
            "forbid_false_empty": True,
            "unloaded_fallback": "SKELETON",
            "aria_busy_required": True,
        }
        bind("CAP-B2B-002", ["sections.loading_honesty_policy"])
    if "CAP-B2B-003" in caps:
        S["data_honesty_policy"] = {
            "require_as_of": True,
            "require_caveat_banner": True,
            "non_color_only_marker": True,
        }
        bind("CAP-B2B-003", ["sections.data_honesty_policy"])

    # ---- UIV / attention: necessity split (GPT R2 2026-11-12) ----
    # MUST-tier attention knowledge is a COMPILE-TIME CONSTRAINT, not a post-hoc polish
    # target. Salience is zero-sum and layout is an IA property: a draft violating a MUST
    # constraint cannot be tuned into feasibility, so it must never be emitted.
    uiv_caps = {cid for cid in caps if cid.startswith("CAP-UIV-")}
    if uiv_caps:
        S["attention_contract"] = ainie_attn_gate.read_attention_contract(facts_doc)
        S["ui_base_spec_ref"] = {"spec_id": UI_BASE_SPEC["spec_id"], "version": UI_BASE_SPEC["version"]}
        for cid in sorted(uiv_caps):
            bind(cid, [f"attention_gate.must_gate.results[capability={cid}]",
                       "sections.attention_contract", "sections.ui_base_spec_ref"])
        has_metrics = bool(f.get("has_metrics", True))
        tmpl = TEMPLATES.get(archetype) if archetype else None
        gate = ainie_attn_gate.gate_report(facts_doc, UI_BASE_SPEC, uiv_caps, has_metrics, tmpl)
        spec["attention_gate"] = gate
        if gate["must_gate"]["verdict"] == "REFUSE":
            return {"error": "generation_refused", "refusal_kind": "ATTENTION_MUST_GATE_FAILED",
                    "spec_id": spec["spec_id"], "attention_gate": gate,
                    "note": "MUST 级注意力约束在编译期被违反：设计空间已被剪枝，不生成草稿再事后打磨。按 remediation_zh 修正 facts.attention_contract / 令牌后重新编译。SHOULD 级不阻塞生成，见 refinement_plan。"}

    unbound = [cid for cid in caps if cid not in {c["capability_id"] for c in compliance}]
    spec["obligation_compliance"] = compliance
    spec["obligation_gaps"] = [{"capability_id": cid, "status": "NO_STRUCTURAL_MAPPING_YET", "necessity": caps[cid]["necessity"]} for cid in sorted(unbound)]
    spec["domain_gate"] = domain_gate
    spec["acceptance_hint"] = {
        "static_scope": [c["capability_id"] for c in compliance],
        "runtime_required": [c["capability_id"] for c in compliance],
        "principle": "STATIC_SPEC verification never sole channel; runtime battery mandatory before DESIGN_COMPLETE claim",
    }
    if "attention_gate" not in spec:
        spec["attention_gate"] = {"schema_version": ainie_attn_gate.GATE_SCHEMA_VERSION,
                                  "architecture": "NECESSITY_SPLIT",
                                  "must_gate": {"verdict": "NOT_APPLICABLE", "results": [], "violations": [], "not_applicable": []},
                                  "refinement_plan": {"targets": [], "target_count": 0, "stage": "POST_GENERATION"},
                                  "counts": {"must_applicable": 0, "must_failed": 0, "must_not_applicable": 0, "should_targets": 0},
                                  "note": "no CAP-UIV obligation bound for this task"}
    return {"spec": spec, "governance": gov, "domain_gate": domain_gate, "retrieval_summary": {"action": retr["recommended_action"], "solver_status": retr["solver_status"], "bundle_size": retr["bundle_size"], "top_k": [c["pattern_id"] for c in retr["top_k"]]}, "obligations": obl["required_capabilities"], "context_tags": obl["context_tags"]}


def build_proto_payload(slug: str, query: str, facts_doc: dict, spec: dict) -> dict:
    caps = {c["capability_id"] for c in spec.get("obligation_compliance", [])}
    pats = {p["pattern_id"] for p in spec.get("selected_patterns", [])}
    ev = spec.get("critical_evidence_bindings", [])
    review_gate = any(dp.get("requires_explicit_review") for dp in spec.get("decision_points", []))
    spec_config = {
        "task_id": slug, "spec_id": spec["spec_id"], "title": f"{slug} — AI-NIE 生成型运营工作台（结构由义务编译器保证，语义槽位待宿主补全）",
        "variant_label": "Variant B (obligation-aware generated)",
        "required_evidence": [{"evidence_id": b["evidence_id"], "container_id": b["ui_container_id"],
                                "title": next((e["description"].split("：")[0][:38] for e in spec.get("evidence_definitions", []) if e["evidence_id"] == b["evidence_id"]), f"关键证据 {b['evidence_id']}"),
                                "metric": next((e["description"].split("：")[1].split("；")[0][:30] if "：" in e["description"] else "[详见证据卡]" for e in spec.get("evidence_definitions", []) if e["evidence_id"] == b["evidence_id"]), "[详见证据卡]"),
                                "desc": next((e["description"] for e in spec.get("evidence_definitions", []) if e["evidence_id"] == b["evidence_id"]), ""),
                                "inspect_button_id": f"btn-inspect-{b['evidence_id']}"} for b in ev],
        "states": {s["state_id"]: s["ui_container_id"] for s in spec["fsm"]["states"]},
        "form_fields": [
            {"id": "input-primary-value", "label": "处置参数（数值 1–100）", "type": "number", "min": 1, "max": 100, "placeholder": "如 15"},
            {"id": "input-rationale", "label": "处置理由（≥12 字）", "type": "text", "min_len": 12, "placeholder": "说明依据与回退条件…"},
        ],
        "flags": {
            "ai_panel": bool({"CAP-HAI-003", "CAP-HAI-002", "CAP-HAI-001"} & caps) or bool(pats & {"PAT-CFF-FORCE-024"}),
            "review_gate": review_gate,
            "receipt": "CAP-EXS-004" in caps,
            "rollback": ("CAP-EXS-005" in caps) or ("CAP-EXS-007" in caps),
            "offline": "CAP-OFF-001" in caps,
            "draft": "CAP-STP-001" in caps,
            "sim_isolation": "CAP-EXS-002" in caps,
            "kanban": bool(pats & {"PAT-KANBAN-WIP-042", "PAT-KANBAN-SCAN-041", "PAT-KANBAN-AGING-055"}),
            "alert_strip": bool(pats & {"PAT-DASH-EXCEPT-044", "PAT-DASH-ALERT-051"}) or ("CAP-ALA-001" in caps),
            "audit_note": "CAP-AUD-001" in caps,
        },
        "kanban_columns": [
            {"id": "queue", "title": "待处理", "limit": 4, "cards": [{"id": "WI-001", "title": "工单 WI-001", "meta": "示例数据", "severity": "normal"}]},
            {"id": "working", "title": "处理中", "limit": 3, "cards": [{"id": "WI-002", "title": "工单 WI-002", "meta": "示例数据", "severity": "warn"}, {"id": "WI-003", "title": "工单 WI-003", "meta": "示例数据", "severity": "normal"}, {"id": "WI-004", "title": "工单 WI-004", "meta": "滞留示例", "severity": "normal"}]},
            {"id": "done", "title": "已完成", "limit": None, "cards": []},
        ],
        "alert": {"title": "⚠ 严重 CRITICAL｜阈值越限事件（示例数据）", "meta": "阈值≤上限 · 去重合并×3 · 范围:示例区域 · T-30s", "severity": "critical"},
        "receipt_prefix": "RECEIPT", "rollback_prefix": "ROLLBACK-TOKEN",
    }
    obligations = {c["capability_id"]: {"necessity": c["necessity"], "phase": c.get("phase", ""), "scope": c.get("scope", "")} for c in spec.get("obligation_compliance", [])}
    task_meta = {"query": query, "facts": facts_doc.get("facts", {}), "generated_utc": spec["generator"]["generated_utc"], "generator_version": "1.0.0"}
    return {"spec_config": spec_config, "obligations": obligations, "task_meta": task_meta}


def build_form_payload(slug: str, query: str, facts_doc: dict, spec: dict) -> dict:
    """Form-archetype SPEC_CONFIG: multi-session sections + obligation-driven flags.
    Section/field semantics are AUTHORING slots (host fills per task text); structure is compiler-guaranteed."""
    caps = {c["capability_id"] for c in spec.get("obligation_compliance", [])}
    review_gate = any(dp.get("requires_explicit_review") for dp in spec.get("decision_points", []))
    spec_config = {
        "task_id": slug, "spec_id": spec["spec_id"],
        "title": f"{slug} — AI-NIE 生成型多会话表单工作台（结构由义务编译器保证，语义槽位待宿主补全）",
        "states": {s["state_id"]: s["ui_container_id"] for s in spec["fsm"]["states"]},
        "form_sections": [
            {"id": "sec-01", "title": "[AUTHORING] 第一节：机构/主体信息", "fields": [
                {"id": "input-org-name", "label": "[AUTHORING] 机构全称", "type": "text", "min_len": 4, "required": True},
                {"id": "input-org-id", "label": "[AUTHORING] 统一登记号", "type": "text", "min_len": 6, "required": True}]},
            {"id": "sec-02", "title": "[AUTHORING] 第二节：数额/预算明细", "fields": [
                {"id": "input-amount", "label": "[AUTHORING] 申请总额（数值）", "type": "number", "min": 1, "max": 99999999, "required": True},
                {"id": "input-amount-note", "label": "[AUTHORING] 分项说明（≥12字）", "type": "text", "min_len": 12, "required": True}]},
            {"id": "sec-03", "title": "[AUTHORING] 第三节：佐证材料清单", "fields": [
                {"id": "select-material", "label": "[AUTHORING] 材料完备性声明", "type": "select", "options": ["", "已齐备", "部分缺失（附说明）"], "required": True},
                {"id": "input-contact", "label": "[AUTHORING] 责任人联系方式", "type": "text", "min_len": 7, "required": True}]},
        ],
        "flags": {
            "draft": "CAP-STP-001" in caps,
            "offline": "CAP-OFF-001" in caps,
            "conflict_recovery": "CAP-STP-002" in caps or "CAP-CNC-001" in caps,
            "review_gate": review_gate,
            "receipt": "CAP-EXS-004" in caps,
            "rollback": ("CAP-EXS-005" in caps) or ("CAP-EXS-007" in caps),
            "sim_isolation": "CAP-EXS-002" in caps,
            "audit_note": "CAP-AUD-001" in caps,
            "ai_panel": bool({"CAP-HAI-001", "CAP-HAI-002", "CAP-HAI-003"} & caps),
            "progress": True,
        },
        "receipt_prefix": "RECEIPT", "rollback_prefix": "ROLLBACK-TOKEN",
    }
    obligations = {c["capability_id"]: {"necessity": c["necessity"], "phase": c.get("phase", ""), "scope": c.get("scope", "")} for c in spec.get("obligation_compliance", [])}
    task_meta = {"query": query, "facts": facts_doc.get("facts", {}), "archetype": "form",
                 "generated_utc": spec["generator"]["generated_utc"], "generator_version": "1.1.0"}
    return {"spec_config": spec_config, "obligations": obligations, "task_meta": task_meta}


_SAFE_SLUG_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")


def _safe_out_dir(slug: str) -> pathlib.Path:
    if not isinstance(slug, str) or not _SAFE_SLUG_RE.fullmatch(slug):
        raise ValueError(f"invalid slug {slug!r}: must match [a-zA-Z0-9][a-zA-Z0-9_-]{{0,63}}")
    out_root_res = OUT_ROOT.resolve()
    out_dir = (out_root_res / slug).resolve()
    if not out_dir.is_relative_to(out_root_res) or out_dir == out_root_res:
        raise ValueError(f"slug escapes OUT_ROOT: {slug!r}")
    return out_dir


def _safe_inline_json(obj) -> str:
    """Serialize JSON safely for embedding inside an HTML <script> block."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_proto(slug: str, payload: dict, archetype: str = "ops") -> pathlib.Path:
    out_dir = _safe_out_dir(slug)
    template = TEMPLATES.get(archetype, TEMPLATES["ops"])
    if not template.exists():
        raise FileNotFoundError(f"template missing: {template}")
    if not APP_SHELL_CSS.exists():
        raise FileNotFoundError(f"AppShell CSS missing: {APP_SHELL_CSS}")
    if not APP_SHELL_JS.exists():
        raise FileNotFoundError(f"AppShell JS missing: {APP_SHELL_JS}")
    shell_css = APP_SHELL_CSS.read_text(encoding="utf-8")
    shell_js = APP_SHELL_JS.read_text(encoding="utf-8")
    if "</style>" in shell_css.lower():
        raise ValueError("b2b_app_shell.css must not contain </style>")
    if "</script>" in shell_js.lower():
        raise ValueError("b2b_app_shell.js must not contain </script>")

    html = template.read_text(encoding="utf-8")
    replacements = {
        "/*__B2B_APP_SHELL_CSS__*/": shell_css,
        "/*__B2B_APP_SHELL_JS__*/": shell_js,
        "/*__SPEC_CONFIG__*/{}": _safe_inline_json(payload["spec_config"]),
        "/*__OBLIGATIONS__*/{}": _safe_inline_json(payload["obligations"]),
        "/*__TASK_META__*/{}": _safe_inline_json(payload["task_meta"]),
    }
    for ph in replacements:
        cnt = html.count(ph)
        if cnt != 1:
            raise ValueError(f"placeholder {ph} expected once in template {template.name}, found {cnt}")
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    html = pattern.sub(lambda m: replacements[m.group(0)], html)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "prototype.html").write_text(html)
    (out_dir / "SPEC_CONFIG.json").write_text(json.dumps(payload["spec_config"], ensure_ascii=False, indent=2) + "\n")
    return out_dir / "prototype.html"


def main():
    ap = argparse.ArgumentParser(description="AI-NIE obligation-aware generation")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("spec"); p1.add_argument("--facts", required=True, type=pathlib.Path); p1.add_argument("--query", required=True); p1.add_argument("--slug", required=True)
    p2 = sub.add_parser("proto"); p2.add_argument("--facts", required=True, type=pathlib.Path); p2.add_argument("--query", required=True); p2.add_argument("--slug", required=True); p2.add_argument("--archetype", default="ops", choices=["ops", "form", "mapdash"])
    args = ap.parse_args()

    out_dir = _safe_out_dir(args.slug)
    facts_doc = json.loads(args.facts.read_text())
    result = compile_spec(args.query, facts_doc, args.slug, getattr(args, "archetype", None))
    if "error" in result:
        print(json.dumps(result, ensure_ascii=False, indent=2)); sys.exit(1)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "InteractionSpec.generated.json").write_text(json.dumps(result["spec"], ensure_ascii=False, indent=2) + "\n")
    (out_dir / "GenerationReport.json").write_text(json.dumps({k: v for k, v in result.items() if k != "spec"}, ensure_ascii=False, indent=2) + "\n")
    ag = result["spec"].get("attention_gate", {})
    print(json.dumps({"spec": str(out_dir / "InteractionSpec.generated.json"),
                       "obligations_bound": len(result["spec"]["obligation_compliance"]),
                       "obligation_gaps": len(result["spec"]["obligation_gaps"]),
                       "review_gate": any(dp["requires_explicit_review"] for dp in result["spec"]["decision_points"]),
                       "attention_must_gate": ag.get("must_gate", {}).get("verdict"),
                       "attention_must_checked": ag.get("counts", {}).get("must_applicable", 0),
                       "attention_should_targets": ag.get("counts", {}).get("should_targets", 0)}, ensure_ascii=False))
    if args.cmd == "proto":
        dg = result.get("domain_gate") or {}
        reg = DOMAIN_COVERAGE_REGISTRY.get(dg.get("task_domain"))
        if reg is not None and args.archetype not in reg["implementing_archetypes"]:
            print(json.dumps({"error": "generation_refused", "refusal_kind": "UNSUPPORTED_ARCHETYPE",
                              "task_domain": dg.get("task_domain"), "archetype": args.archetype,
                              "implementing_archetypes": reg["implementing_archetypes"],
                              "note": "Refusing is honest non-delivery: no archetype implements this domain. (GPT R12: refusal must not be counted as completion.)"}, ensure_ascii=False, indent=2)); sys.exit(1)
        if args.archetype == "form":
            payload = build_form_payload(args.slug, args.query, facts_doc, result["spec"])
        elif args.archetype == "mapdash":
            payload = build_mapdash_payload(args.slug, args.query, facts_doc, result["spec"])
        else:
            payload = build_proto_payload(args.slug, args.query, facts_doc, result["spec"])
        payload["spec_config"]["ui_base"] = {"spec_id": UI_BASE_SPEC["spec_id"], "version": UI_BASE_SPEC["version"], "tokens": UI_BASE_SPEC["tokens"]}
        # Forward schema-valid app_shell_contract + honesty policies emitted by compile_spec().
        # Note: unmocked `proto` generation on shipped templates awaits raw-template viewport_fixed_workbench
        # alignment with ainie_attn_gate (tracked for S5).
        if result["spec"].get("app_shell_contract"):
            payload["spec_config"]["app_shell_contract"] = result["spec"]["app_shell_contract"]
        spec_sections = result["spec"].get("sections", {})
        if spec_sections.get("loading_honesty_policy"):
            payload["spec_config"]["loading_honesty_policy"] = spec_sections["loading_honesty_policy"]
        if spec_sections.get("data_honesty_policy"):
            payload["spec_config"]["data_honesty_policy"] = spec_sections["data_honesty_policy"]
        payload["spec_config"]["design_rationale"] = DESIGN_RATIONALE
        # SHOULD-tier attention knowledge travels with the artifact as a post-render tuning plan.
        payload["spec_config"]["attention_refinement_plan"] = ag.get("refinement_plan", {"targets": [], "target_count": 0})
        # The runtime probes read the SAME contract the compile gate evaluated. Without this
        # injection the static gate and the rendered surface cannot be cross-checked.
        payload["spec_config"]["attention_contract"] = result["spec"].get("sections", {}).get("attention_contract", {})
        (out_dir / "AttentionGateReport.json").write_text(json.dumps(ag, ensure_ascii=False, indent=2) + "\n")
        proto = render_proto(args.slug, payload, args.archetype)
        print(json.dumps({"prototype": str(proto), "archetype": args.archetype}, ensure_ascii=False))


if __name__ == "__main__":
    main()
