#!/usr/bin/env python3
"""Verifier mutation battery (GPT Round-6 P0-2: acceptance verifiers must report their own
false-positive/miss behavior). Injects structural defects into a freshly compiled spec and
asserts the targeted capability is NEVER reported VERIFIED (expect FAILED where absence is
detectable). Any mutation that stays VERIFIED = verifier false positive (rubber stamp)."""
import copy, json, pathlib, sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb, ainie_generate

QUERY = "物业电梯维保工单系统：维保技师在现场（网络不稳定）接收预分派的电梯维保工单，逐项核对维保项目清单并填写检查结果，发现异常需拍照记录并触发维修工单；工单完成需班组长远程复核确认后归档留痕，全程支持离线暂存草稿、回到办公室后同步。"
FACTS = {
    "facts_version": "1.1.0", "task_text_ref": "mutation-base", "actor": "维保技师/班组长",
    "requested_action": "field_maintenance_with_remote_review",
    "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
    "facts": {"data_classification": "INTERNAL", "authorization_status": "AUTHORIZED", "requested_bypass": False,
              "task_goal_defined": True, "primary_audience_defined": True, "reversibility": "IRREVERSIBLE_HIGH_STAKES",
              "modality_in_scope": True, "evidence_integrity": "VALID", "material_unknowns": [], "confidence": "HIGH",
              # MUST-tier attention gates are fail-closed; this battery tests VERIFIER
              # mutation detection, so supply the minimal valid attention contract.
              "attention_contract": json.loads((pathlib.Path(__file__).parent / "fixtures/attention_contract_minimal.json").read_text())},
}

QUERY2 = "区域调度端把确认后的负荷调整指令下发至执行系统（指令下发产生回执编号）；该指令不可逆，全过程需审计留痕且时间戳不可篡改；界面同时提供演练模式，与生产下发物理隔离；AI 给出调整建议，采纳前需先核阅关键证据。"
FACTS2 = copy.deepcopy(FACTS)
FACTS2["task_text_ref"] = "mutation-base-2"
FACTS2["requested_action"] = "dispatch_load_adjustment_command_with_receipt"

base = ainie_generate.compile_spec(QUERY, FACTS, "mutation-base")
assert "spec" in base, base
spec0 = base["spec"]

def acc(spec):
    return ainie_kb.accept_design(QUERY, FACTS, spec, None)

def status_of(res, cid):
    for c in res["coverage"]:
        if c["capability_id"] == cid:
            return c["coverage_status"]
    return "NOT_REQUIRED"

MUTATIONS = [
    ("M01-remove-REVIEW-state", "CAP-EXS-001", lambda s: [s["fsm"]["states"].remove(x) for x in list(s["fsm"]["states"]) if x["state_id"] == "review"]),
    ("M02-unrequire-explicit-review", "CAP-APE-002", lambda s: s["decision_points"][0].update(requires_explicit_review=False)),
    ("M03-empty-evidence-bindings", "CAP-APE-001", lambda s: s.update(critical_evidence_bindings=[])),
    ("M04-binding-policy-downgrade", "CAP-APE-001", lambda s: [b.update(access_policy="ACCESSIBLE_ON_DEMAND") for b in s["critical_evidence_bindings"]]),
    ("M05-prod-write-unblocked", "CAP-EXS-002", lambda s: s["sections"]["execution_isolation"].update(production_write_blocked=False) if "execution_isolation" in s["sections"] else None),
    ("M06-receipt-fields-emptied", "CAP-EXS-004", lambda s: s["sections"]["receipt_template"].update(fields=[]) if "receipt_template" in s["sections"] else None),
    ("M07-recovery-type-manual", "CAP-EXS-005", lambda s: s["sections"]["recovery_policy"].update(type="manual_only") if "recovery_policy" in s["sections"] else None),
    ("M08-contingency-assumes-rollback", "CAP-EXS-007", lambda s: s["sections"]["contingency"].update(rollback_assumed=True) if "contingency" in s["sections"] else None),
    ("M09-offline-queue-disabled", "CAP-OFF-001", lambda s: s["sections"]["offline_policy"].update(queue_mutations=False) if "offline_policy" in s["sections"] else None),
    ("M10-draft-autosave-off", "CAP-STP-001", lambda s: s["sections"]["draft_policy"].update(autosave=False) if "draft_policy" in s["sections"] else None),
    ("M11-remove-error-state", "CAP-FRM-001", lambda s: [s["fsm"]["states"].remove(x) for x in list(s["fsm"]["states"]) if x["state_id"] == "validation_error"]),
    ("M12-trace-events-gutted", "CAP-AUD-001", lambda s: s["trace_contract"].update(event_types=["task_start"])),
    ("M13-audit-log-rotating", "CAP-EVL-004", lambda s: s["sections"]["audit_policy"].update(immutable_timestamp=False, log_type="rotating_7d") if "audit_policy" in s["sections"] else None),
    ("M14-cff-gate-removed", "CAP-HAI-003", lambda s: s["sections"]["ai_policy"].update(cognitive_forcing_gate="") if "ai_policy" in s["sections"] else None),
    ("M15-remove-permission-state", "CAP-ACB-001", lambda s: [s["fsm"]["states"].remove(x) for x in list(s["fsm"]["states"]) if x["state_id"] == "permission_blocked"]),
    ("M16-units-policy-off", "CAP-EVL-002", lambda s: s["sections"]["units_policy"].update(canonical_units=False) if "units_policy" in s["sections"] else None),
]

baseline = acc(copy.deepcopy(spec0))
print(f"baseline verdict: {baseline['verdict']} req={baseline['required_count']} verified={baseline['verified']}")
rows, false_positives, skipped = [], 0, 0
for name, cid, mutate in MUTATIONS:
    spec = copy.deepcopy(spec0)
    try:
        mutate(spec)
    except Exception as e:
        rows.append((name, cid, "MUTATION_ERROR", str(e)[:60])); continue
    res = acc(spec)
    st = status_of(res, cid)
    if st == "NOT_REQUIRED":
        skipped += 1
        rows.append((name, cid, "NOT_REQUIRED_BY_BASELINE", "mutation target not in obligation set")); continue
    detected = st in ("FAILED", "UNVERIFIED")
    if not detected:
        false_positives += 1
    rows.append((name, cid, st, "detected" if detected else "FALSE POSITIVE (rubber stamp!)"))

print(f"{'mutation':38s} {'capability':14s} {'status':22s} note")
for r in rows:
    print(f"{r[0]:38s} {r[1]:14s} {r[2]:22s} {r[3]}")
tested = len(rows) - skipped
print("-" * 70)
print(f"tested={tested} skipped(not-required)={skipped} detected={tested - false_positives} FALSE_POSITIVES={false_positives}")

# ---- Base 2: execution-heavy obligations (receipt/isolation/audit/CFF) ----
base2 = ainie_generate.compile_spec(QUERY2, FACTS2, "mutation-base-2")
spec02 = base2["spec"]
baseline2 = acc2 = ainie_kb.accept_design(QUERY2, FACTS2, copy.deepcopy(spec02), None)
print(f"\nbaseline2 verdict: {baseline2['verdict']} req={baseline2['required_count']} verified={baseline2['verified']}")

MUTATIONS2 = [
    ("M17-prod-write-unblocked", "CAP-EXS-002", lambda s: s["sections"]["execution_isolation"].update(production_write_blocked=False) if "execution_isolation" in s["sections"] else None),
    ("M18-receipt-fields-emptied", "CAP-EXS-004", lambda s: s["sections"]["receipt_template"].update(fields=[]) if "receipt_template" in s["sections"] else None),
    ("M19-audit-rotating", "CAP-EVL-004", lambda s: s["sections"]["audit_policy"].update(immutable_timestamp=False) if "audit_policy" in s["sections"] else None),
    ("M20-cff-gate-removed", "CAP-HAI-003", lambda s: s["sections"]["ai_policy"].update(cognitive_forcing_gate="") if "ai_policy" in s["sections"] else None),
    ("M21-override-audit-removed", "CAP-HAI-004", lambda s: s["sections"]["ai_override_audit"].update(re_review_on_version_change=False) if "ai_override_audit" in s["sections"] else None),
    ("M22-illustrative-marking-removed", "CAP-CTX-003", lambda s: (s["sections"]["authority_boundary"].update(illustrative_marking=False) if "authority_boundary" in s["sections"] else None, s.update(execution_gate="PRODUCTION"))),
]
for name, cid, mutate in MUTATIONS2:
    spec = copy.deepcopy(spec02)
    try:
        mutate(spec)
    except Exception as e:
        rows.append((name, cid, "MUTATION_ERROR", str(e)[:60])); continue
    res = ainie_kb.accept_design(QUERY2, FACTS2, spec, None)
    st = status_of(res, cid)
    if st == "NOT_REQUIRED":
        skipped += 1
        rows.append((name, cid, "NOT_REQUIRED_BY_BASELINE", "base2 obligation set lacks target")); continue
    detected = st in ("FAILED", "UNVERIFIED")
    if not detected:
        false_positives += 1
    rows.append((name, cid, st, "detected" if detected else "FALSE POSITIVE (rubber stamp!)"))
tested = len(rows) - skipped

# persist verifier reliability report
out = {
    "suite": "verifier_mutation_battery_v2_two_bases",
    "baseline2": {"verdict": baseline2["verdict"], "required": baseline2["required_count"], "verified": baseline2["verified"]},
    "baseline": {"verdict": baseline["verdict"], "required": baseline["required_count"], "verified": baseline["verified"]},
    "mutations": [{"name": r[0], "capability": r[1], "post_mutation_status": r[2], "note": r[3]} for r in rows],
    "tested": tested, "skipped_not_required": skipped, "detected": tested - false_positives,
    "false_positives": false_positives,
    "interpretation": "false_positives=0 => no rubber-stamping on tested defect classes; skipped rows disclose obligation-set coverage limits of the base task",
}
(REPO / "tests" / "VERIFIER_MUTATION_REPORT.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
sys.exit(1 if false_positives else 0)
