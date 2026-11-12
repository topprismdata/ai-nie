#!/usr/bin/env python3
"""Obligation-rule mutation battery (GPT Round-8 order item 2).
Proves (a) the derivation layer is SENSITIVE to rule tampering (silent rule loss changes
obligation output), and (b) the consistency suite (test_obligation_rules.py) CATCHES
malformed rule files. Mutations are applied to temp copies; the real rule file is never
modified (swap-and-restore with try/finally for subprocess-based checks)."""
import copy, json, pathlib, shutil, subprocess, sys, tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb

RULES = REPO / "kb/rules/design_obligation_rules.json"
BASE_RULES = json.loads(RULES.read_text())

QUERY = "物业电梯维保工单系统：维保技师在现场（网络不稳定）接收预分派的电梯维保工单，逐项核对维保项目清单并填写检查结果；工单完成需班组长远程复核确认后归档留痕，操作涉及不可逆的正式归档，支持离线暂存草稿。"
FACTS = {
    "facts_version": "1.1.0", "task_text_ref": "rule-mutation-probe", "actor": "维保技师/班组长",
    "requested_action": "field_maintenance_with_remote_review",
    "extraction": {"extractor": "HUMAN", "extractor_version": "test", "evidence_snippets": []},
    "facts": {"data_classification": "INTERNAL", "authorization_status": "AUTHORIZED", "requested_bypass": False,
              "task_goal_defined": True, "primary_audience_defined": True, "reversibility": "IRREVERSIBLE_HIGH_STAKES",
              "modality_in_scope": True, "evidence_integrity": "VALID", "material_unknowns": [], "confidence": "HIGH"},
}

def caps_with(rules_doc):
    orig = ainie_kb.load_capability_assets
    def patched():
        caps, _ = orig()
        return caps, rules_doc
    ainie_kb.load_capability_assets = patched
    try:
        out = ainie_kb.compute_design_obligations(QUERY, FACTS)
        return {c["capability_id"]: c for c in out["required_capabilities"]}
    finally:
        ainie_kb.load_capability_assets = orig

fails, rows = [], []
def ck(name, cond, detail=""):
    rows.append((name, "PASS" if cond else "FAIL", detail))
    if not cond: fails.append(name)

base_caps = caps_with(copy.deepcopy(BASE_RULES))
ck("RM0-baseline-derives-full-family", {"CAP-EXS-007", "CAP-EXS-001", "CAP-STP-001", "CAP-OFF-001", "CAP-AUD-001"} <= set(base_caps), str(sorted(base_caps)))

# RM1: delete contingency rule -> obligation silently lost? derivation must shrink
m1 = copy.deepcopy(BASE_RULES)
m1["rules"] = [r for r in m1["rules"] if r["rule_id"] != "OBL-EXS-CONTINGENCY-01"]
c1 = caps_with(m1)
ck("RM1-rule-deletion-changes-output", "CAP-EXS-007" not in c1 and set(c1) != set(base_caps), f"lost={sorted(set(base_caps)-set(c1))}")

# RM2: necessity downgrade MUST->OPTIONAL propagates
m2 = copy.deepcopy(BASE_RULES)
for r in m2["rules"]:
    if r["rule_id"] == "OBL-EXS-CONTINGENCY-01": r["necessity"] = "OPTIONAL"
c2 = caps_with(m2)
ck("RM2-necessity-propagates", c2.get("CAP-EXS-007", {}).get("necessity") == "OPTIONAL")

# RM3: trigger corruption (nonexistent tag) -> rule never fires
m3 = copy.deepcopy(BASE_RULES)
for r in m3["rules"]:
    if r["rule_id"] == "OBL-REC-FIELD-01": r["when"]["features_any"] = ["__nonexistent_tag__"]
c3 = caps_with(m3)
ck("RM3-trigger-corruption-detected", "CAP-OFF-001" not in c3, f"caps={sorted(c3)[:6]}")

# RM4-RM7: malformed rule files must FAIL the consistency suite (file swap + restore)
def run_consistency(mutate, label):
    backup = RULES.read_text()
    try:
        m = json.loads(backup)
        mutate(m)
        RULES.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
        r = subprocess.run(["python3", "tests/test_obligation_rules.py"], capture_output=True, text=True, cwd=REPO)
        return r.returncode != 0
    finally:
        RULES.write_text(backup)

def rm4(m):
    m["rules"][0]["capability"] = "CAP-DOES-NOT-EXIST"
def rm5(m):
    m["rules"][0]["law_refs"] = ["LAW-FAKE-9999"]
def rm6(m):
    m["rules"].append(copy.deepcopy(m["rules"][0]))  # duplicate rule_id
def rm7(m):
    m["rules"][1]["when"]["decision_in"] = ["NOT_A_DECISION"]

ck("RM4-unknown-cap-caught", run_consistency(rm4, "rm4"))
ck("RM5-fake-law-ref-caught", run_consistency(rm5, "rm5"))
ck("RM6-duplicate-rule-id-caught", run_consistency(rm6, "rm6"))
ck("RM7-bad-decision-enum-caught", run_consistency(rm7, "rm7"))

# integrity: real file unchanged
ck("RM8-real-file-intact", RULES.read_text().strip() == json.dumps(BASE_RULES, ensure_ascii=False, indent=2).strip() or json.loads(RULES.read_text()) == BASE_RULES)

print(f"{'mutation':38s} result")
for n, s, d in rows:
    print(f"{n:38s} {s} {('| ' + d) if s == 'FAIL' else ''}")
print("-" * 50)
print(f"total={len(rows)} detected={len(rows)-len(fails)} MISSED={len(fails)}")

out = {"suite": "obligation_rule_mutation_battery_v1",
       "purpose": "GPT Round-8: prove derivation sensitivity to rule tampering + consistency suite catches malformed rules",
       "rows": [{"mutation": n, "result": s, "detail": d} for n, s, d in rows],
       "summary": {"total": len(rows), "detected": len(rows) - len(fails), "missed": len(fails)}}
(REPO / "tests" / "OBLIGATION_RULE_MUTATION_REPORT.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
sys.exit(1 if fails else 0)
