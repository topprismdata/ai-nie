"""Regression test for E-01 defect fix: dash-audit applicability gating.

Defect (real-asset audit R1, WUHU comparison dashboard): scorecard rows designed for
monitoring/kanban assets (wip_and_aging_signals, alert_governance) flag unconditionally
on non-monitoring assets, producing irrelevant alerts (GPT stop-loss: "fix audit scope").
Fix: measures["applicability"] = {row_key: false} excludes the row from flags/verdict.
"""
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
CLI = REPO / "shared/cli/ainie_kb.py"


def run_audit(measures: dict) -> dict:
    proc = subprocess.run([sys.executable, str(CLI), "dash-audit", "--measures", "/dev/stdin"],
                          input=json.dumps(measures), capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        # /dev/stdin unsupported on some platforms: fall back to temp file
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(measures, f)
            tmp = f.name
        proc = subprocess.run([sys.executable, str(CLI), "dash-audit", "--measures", tmp],
                              capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


BASE = {
    "total_kpi_components": 31, "high_chroma_alarm_components": 2,
    "sa_strip": {"present": True, "threshold_context": True},
    "wip": {"headers_present": False},
    "alert_governance": {"dedupe": False, "critical_persistent": False},
    "freshness": {"badge": True, "pause": True},
    "cross_view": {"filter_sync": True, "lens_sync": True},
}


def test_rows_flag_without_applicability():
    out = run_audit(dict(BASE))
    assert "wip_and_aging_signals" in out["flagged"]
    assert "alert_governance" in out["flagged"]
    assert out["verdict"] == "REVIEW_FLAGS"


def test_non_applicable_rows_excluded_from_flags_and_verdict():
    m = dict(BASE)
    m["applicability"] = {"wip_and_aging_signals": False, "alert_governance": False}
    out = run_audit(m)
    assert "wip_and_aging_signals" not in out["flagged"]
    assert "alert_governance" not in out["flagged"]
    assert out["not_applicable"] == ["alert_governance", "wip_and_aging_signals"]
    row = out["scorecard"]["wip_and_aging_signals"]
    assert row["applicable"] is False and row["flag"] is False
    assert out["verdict"] == "PASS"


def test_applicability_true_keeps_row_active():
    m = dict(BASE)
    m["applicability"] = {"wip_and_aging_signals": True}
    out = run_audit(m)
    assert "wip_and_aging_signals" in out["flagged"]


def test_unknown_row_key_ignored():
    m = dict(BASE)
    m["applicability"] = {"no_such_row": False}
    out = run_audit(m)
    assert out["not_applicable"] == []
    assert "wip_and_aging_signals" in out["flagged"]


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"dash-audit applicability regression: {len(fns)}/{len(fns)} PASS")
