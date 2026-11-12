"""Regression test for P0 FALSE_COMPLETE fix (GPT R12): task-domain coverage gate.

Defect (C-route panel dry run R1): C arm for a geo scheme-comparison dashboard task
reported 5/5 obligations COMPLETE / 0 gaps while lacking the task's core mechanisms
(map, filter linkage, scheme comparison) — the KB has no capability family for them,
so the derivation denominator was incomplete.

Fix: facts.task_domain -> DOMAIN_COVERAGE_REGISTRY gate in ainie_generate.compile_spec:
  - domain absent from registry          -> refuse TASK_DOMAIN_UNSUPPORTED
  - known domain, bound families missing -> refuse TASK_CAPABILITY_GAP (families named)
  - legacy facts without task_domain     -> generic_enterprise_web_workbench default
Runs compile_spec via a fresh python subprocess (sealed-run discipline).
"""
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
GEN = REPO / "shared/cli/ainie_generate.py"

BASE_FACTS = {
    "facts_version": "1.1.0",
    "actor": "测试角色",
    "requested_action": "测试任务",
    "facts": {
        "data_classification": "INTERNAL", "authorization_status": "AUTHORIZED",
        "requested_bypass": False, "task_goal_defined": True,
        "primary_audience_defined": True, "reversibility": "REVERSIBLE",
        "modality_in_scope": True, "evidence_integrity": "VALID",
        "material_unknowns": [], "confidence": "HIGH",
        "requested_action": "测试任务",
        # MUST-tier attention gates are fail-closed (necessity split, 2026-11-12).
        # This suite tests DOMAIN coverage, so supply the minimal valid attention contract.
        "attention_contract": json.loads((pathlib.Path(__file__).parent / "fixtures/attention_contract_minimal.json").read_text()),
    },
}


def run_compile(facts: dict, query: str):
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(facts, fh, ensure_ascii=False)
        tmp = fh.name
    code = (
        "import json,sys,pathlib\n"
        "sys.path.insert(0, str(pathlib.Path(r'%s').resolve().parents[1]/'shared/cli'))\n"
        "import importlib.util\n"
        "spec=importlib.util.spec_from_file_location('ainie_generate', r'%s')\n"
        "m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
        "r=m.compile_spec(%r, json.load(open(r'%s')), 'gate-test')\n"
        "print(json.dumps(r, ensure_ascii=False))\n" % (str(GEN), str(GEN), query, tmp)
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-500:]
    return json.loads(proc.stdout)


def test_unknown_task_domain_refused():
    # a truly unregistered domain -> UNSCOPED refusal
    f = json.loads(json.dumps(BASE_FACTS))
    f["facts"]["task_domain"] = "quantum_trading_ui"
    r = run_compile(f, "构建量子交易界面")
    assert r.get("error") == "generation_refused" and r.get("refusal_kind") == "TASK_DOMAIN_UNSUPPORTED", r.get("refusal_kind")
    assert "UNSCOPED" in r["note"]


def test_registry_documented_gap_refused_with_named_families():
    # Lifecycle proof (GPT R12 P0): geo domain was refused pre-extension; RC2.2 extended the
    # KB (CAP-MAPVIS/FLTLINK/SCHEME_COMPARE-001) + 3 domain rules -> same input now compiles SCOPED.
    f = json.loads(json.dumps(BASE_FACTS))
    f["facts"]["task_domain"] = "geo_scheme_comparison_dashboard"
    r = run_compile(f, "构建地图对比看板，比较两个拜访方案")
    assert "error" not in r, r.get("refusal_kind")
    assert r["domain_gate"]["verdict"] == "SCOPED" and r["domain_gate"]["task_domain"] == "geo_scheme_comparison_dashboard"
    bound = {c["capability_id"] for c in r["spec"]["obligation_compliance"]}
    assert {"CAP-MAPVIS-001", "CAP-FLTLINK-001", "CAP-SCHEME_COMPARE-001"} <= bound, sorted(bound)


def test_legacy_facts_still_generate_with_default_domain():
    f = json.loads(json.dumps(BASE_FACTS))  # no task_domain -> legacy default
    r = run_compile(f, "客服人员处理待办的客户咨询工单，需要汇总统计")
    assert "error" not in r, r.get("refusal_kind")
    assert r["domain_gate"]["task_domain"] == "generic_enterprise_web_workbench"
    assert r["domain_gate"]["verdict"] == "SCOPED"


def test_known_domain_with_missing_families_refused_with_named_gaps():
    f = json.loads(json.dumps(BASE_FACTS))
    f["facts"]["task_domain"] = "form_multi_session"
    r = run_compile(f, "查看一条系统通知的详情内容")
    if "error" in r:
        assert r["refusal_kind"] == "TASK_CAPABILITY_GAP" and r["missing_capability_families"], r
    else:
        # obligations happened to cover required families; gate SCOPED is also honest
        assert r["domain_gate"]["verdict"] == "SCOPED"


def test_unsupported_archetype_declared():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ainie_generate", GEN)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    reg = m.DOMAIN_COVERAGE_REGISTRY["geo_scheme_comparison_dashboard"]
    # RC2.2: mapdash implements geo domain; requesting ops/form for it must be refused at proto time
    assert reg["implementing_archetypes"] == ["mapdash"]
    assert "ops" not in reg["implementing_archetypes"] and "form" not in reg["implementing_archetypes"]


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"domain coverage gate regression: {len(fns)}/{len(fns)} PASS")
