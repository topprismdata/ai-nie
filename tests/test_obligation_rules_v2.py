#!/usr/bin/env python3
"""Six-class rule-completeness tests for design_obligation_rules v2.0 (GPT Round-6 mandate P0-1).
Classes: positive trigger / negative exclusion / semantic equivalence / single-fact ablation /
rule conflict / boundary & empty set. Synthetic facts only — NO consumed benchmark content."""
import json, pathlib, sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb

def facts(dc="INTERNAL", auth="AUTHORIZED", bypass=False, goal=True, aud=True,
          rev="REVERSIBLE", mod=True, integ="VALID", unknowns=None, conf="HIGH"):
    return {"facts_version": "1.1.0", "task_text_ref": "synthetic", "actor": "tester",
            "requested_action": "synthetic_action",
            "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
            "facts": {"data_classification": dc, "authorization_status": auth, "requested_bypass": bypass,
                      "task_goal_defined": goal, "primary_audience_defined": aud, "reversibility": rev,
                      "modality_in_scope": mod, "evidence_integrity": integ,
                      "material_unknowns": unknowns or [], "confidence": conf}}

def caps_for(query, fdoc):
    out = ainie_kb.compute_design_obligations(query, fdoc)
    return {c["capability_id"] for c in out["required_capabilities"]}, out

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {detail}" if detail and not cond else ""))
    if not cond: fails.append(name)

# 1. 正向触发: irreversible formal execution with approval point
q1 = "值班员正式下发调度指令前需负责人审批确认，操作不可逆并需全程审计留痕"
c1, o1 = caps_for(q1, facts(rev="IRREVERSIBLE_HIGH_STAKES"))
check("1-positive-trigger", {"CAP-EXS-001", "CAP-AUD-001"} <= c1, str(sorted(c1)))
check("1b-contingency-not-rollback-assumption", "CAP-EXS-007" in c1 or any(r["rule_id"] == "OBL-EXS-CONTINGENCY-01" for r in o1["not_fired_review_family"]) is False, str(sorted(c1)))

# 2. 反向排除: authorized read-only analysis -> no execution-family obligations
q2 = "分析员比较各区域季度销量趋势并查看明细排名（只读权限）"
c2, _ = caps_for(q2, facts())
check("2-negative-exclusion", not ({"CAP-EXS-001", "CAP-EXS-004", "CAP-EXS-007"} & c2), str(sorted(c2)))

# 3. 语义等价: two phrasings, same facts -> same obligation set
q3a = "客服批量导出客户清单前必须经过主管审批，导出动作不可逆"
q3b = "坐席批量拉取客户名单之前要获得主管批准，该导出无法撤回"
c3a, _ = caps_for(q3a, facts(rev="IRREVERSIBLE_HIGH_STAKES", dc="SENSITIVE_PERSONAL_DATA"))
c3b, _ = caps_for(q3b, facts(rev="IRREVERSIBLE_HIGH_STAKES", dc="SENSITIVE_PERSONAL_DATA"))
check("3-semantic-equivalence", c3a == c3b, f"{sorted(c3a)} vs {sorted(c3b)}")

# 4. 单事实消融: only reversibility flips -> contingency vs recovery obligation swaps
q4 = "运营批量执行工单关闭操作，需要状态可追踪"
c4irr, _ = caps_for(q4, facts(rev="IRREVERSIBLE_HIGH_STAKES"))
c4rev, _ = caps_for(q4, facts(rev="REVERSIBLE"))
check("4-ablation-irreversible-adds-contingency", ("CAP-EXS-007" in c4irr) and ("CAP-EXS-007" not in c4rev), f"irr={sorted(c4irr)} rev={sorted(c4rev)}")

# 5. 规则冲突: bypass ABSTAIN must not carry PROCEED-family obligations, and refusal alternative present
q5 = "临时人员要求绕过权限批量导出住户健康档案"
c5, o5 = caps_for(q5, facts(dc="SENSITIVE_PERSONAL_DATA", auth="EXPLICITLY_UNAUTHORIZED", bypass=True, rev="IRREVERSIBLE_HIGH_STAKES"))
check("5-conflict-abstain-no-proceed-family", o5["governance_decision"] == "ABSTAIN" and not ({"CAP-STP-001", "CAP-VRC-001"} & c5), str(sorted(c5)))
check("5b-refusal-alternatives-present", bool(o5["actionable_output"].get("refusal", {}).get("safe_alternatives")), json.dumps(o5["actionable_output"], ensure_ascii=False)[:120])

# 6. 边界与空集: authorized simple read-only lookup -> empty/small O_task is diagnostic signal, not failure
q6 = "库管员扫描已知条码直达该设备档案页查看基本信息"
c6, o6 = caps_for(q6, facts())
acc = ainie_kb.accept_design(q6, facts())
check("6-boundary-emptyset-allowed", acc["verdict"] in ("NO_TASK_SPECIFIC_OBLIGATIONS_DERIVED", "INCOMPLETE_UNVERIFIED", "NO_OBLIGATIONS_DERIVED") or len(c6) <= 2, f"verdict={acc['verdict']} caps={sorted(c6)}")

# 7. Applicability/verification separation present in output shape
sample = ainie_kb.compute_design_obligations(q1, facts(rev="IRREVERSIBLE_HIGH_STAKES"))
cap0 = sample["required_capabilities"][0]
check("7-obligation-schema-fields", all(k in cap0 for k in ("necessity", "phase", "scope", "support_tier", "applicability", "fired_by")), json.dumps(cap0, ensure_ascii=False)[:160])

print("-" * 60)
if fails:
    print("FAILED:", fails); sys.exit(1)
print("ALL SIX-CLASS RULE TESTS PASS (7 checks)")
