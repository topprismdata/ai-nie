#!/usr/bin/env python3
"""AI-NIE 设计完整性验收矩阵测试（纯 python3，无 pytest 依赖）.

加载 5 个示例套件的 TaskContract + InteractionSpec，对
ainie_accept_checks.SPEC_CHECKS 全部已实现检查跑
capability × suite 矩阵，打印 status 表与每格 evidence 摘要。

运行: python3 tests/test_accept_checks.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared" / "cli"))

from ainie_accept_checks import CAPABILITY_LABELS, SPEC_CHECKS, evaluate  # noqa: E402

SUITES = [
    "dashboard-command-center",
    "kanban-dashboard-command",
    "ops-worklist-triage",
    "sales-anomaly-compare",
    "crm-credit-review",
]
SHORT = {
    "dashboard-command-center": "T5dash",
    "kanban-dashboard-command": "kanban",
    "ops-worklist-triage": "ops",
    "sales-anomaly-compare": "sales",
    "crm-credit-review": "crm",
}
SYM = {"VERIFIED": "V", "MISSING": "M", "UNVERIFIED": "U"}
VALID_STATUS = {"VERIFIED", "MISSING", "UNVERIFIED"}
EVIDENCE_TRUNC = 110


def load_suite(suite: str) -> tuple[dict, dict]:
    base = ROOT / "examples" / suite
    with open(base / "TaskContract.json", encoding="utf-8") as f:
        task = json.load(f)
    with open(base / "InteractionSpec.json", encoding="utf-8") as f:
        spec = json.load(f)
    return spec, task


def main() -> int:
    results: dict[str, dict[str, tuple[str, str]]] = {}
    for suite in SUITES:
        spec, task = load_suite(suite)
        results[suite] = evaluate(spec, task)

    caps = list(SPEC_CHECKS)

    # ---- status 矩阵 -------------------------------------------------
    print("== AI-NIE 设计完整性验收矩阵 ==")
    print(
        f"套件 {len(SUITES)} 个 × 已实现检查 {len(caps)} 条"
        f"   图例: V=VERIFIED  M=MISSING  U=UNVERIFIED\n"
    )
    header = "capability".ljust(14) + "".join(f"|{SHORT[s]:^9}" for s in SUITES)
    print(header)
    print("-" * len(header))
    for cap in caps:
        label = CAPABILITY_LABELS.get(cap, "")
        row = cap.ljust(14) + "".join(
            f"|{SYM[results[s][cap][0]]:^9}" for s in SUITES
        )
        print(row + f"   # {label}")

    # ---- 每套件统计 --------------------------------------------------
    print()
    for suite in SUITES:
        sts = [results[suite][c][0] for c in caps]
        stat = (
            f"V={sts.count('VERIFIED')} M={sts.count('MISSING')}"
            f" U={sts.count('UNVERIFIED')}"
        )
        print(f"统计 {SHORT[suite]:>7}: {stat}")

    # ---- 每格 evidence 摘要 ------------------------------------------
    print("\n== 逐格证据摘要 ==")
    for suite in SUITES:
        print(f"\n-- {suite} --")
        for cap in caps:
            status, evidence = results[suite][cap]
            if len(evidence) > EVIDENCE_TRUNC:
                evidence = evidence[: EVIDENCE_TRUNC - 1] + "…"
            print(f"{cap:<13} [{status:<10}] {evidence}")

    # ---- 断言 ---------------------------------------------------------
    for suite in SUITES:
        assert set(results[suite]) == set(caps), f"{suite}: 检查覆盖不完整"
        for cap, (status, evidence) in results[suite].items():
            assert status in VALID_STATUS, f"{suite}/{cap}: 非法 status {status!r}"
            assert isinstance(evidence, str) and evidence, (
                f"{suite}/{cap}: evidence 缺失"
            )

    # T5 验收底线：认知强制 / 权限阻断态 / 仿真隔离 必须可验证
    t5 = results["dashboard-command-center"]
    for cap in ("CAP-HAI-003", "CAP-ACB-001", "CAP-EXS-002"):
        assert t5[cap][0] == "VERIFIED", (
            f"T5(dashboard-command-center) {cap} 期望 VERIFIED，"
            f"实际 {t5[cap][0]}：{t5[cap][1]}"
        )

    print(
        "\nOK: 全部断言通过 — "
        f"{len(caps)} 检查 × {len(SUITES)} 套件 无异常；"
        "T5 的 CAP-HAI-003 / CAP-ACB-001 / CAP-EXS-002 均 VERIFIED"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
