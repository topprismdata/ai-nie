#!/usr/bin/env python3
"""AI-NIE 设计完整性验收检查（capability acceptance checks）.

SPEC_CHECKS: {capability_id: check(spec, task) -> (status, evidence)}

- spec  = examples/<suite>/InteractionSpec.json 的内容
- task  = examples/<suite>/TaskContract.json 的内容
- 返回 (status, evidence)，status ∈ {VERIFIED, MISSING, UNVERIFIED}：

  VERIFIED   — 结构或文本证据明确支持该能力已在设计中落实；
  MISSING    — 判定所需结构字段存在（fsm.states / trace_contract /
               selected_patterns / hard_constraints / execution_gate /
               conflict_checks），且其内容明确表明该能力缺失；
  UNVERIFIED — 仅剩文本关键词通道且未命中，或判定所需结构本身缺失，
               无法判定；evidence 说明缺少什么证据。

判定依据：spec/task 的结构证据（state kind、pattern_id、事件类型、
硬约束、执行门禁）与文本证据（关键词：阈值/回执/回滚/草稿/下钻等）。
本模块只依赖标准库，不 import ainie_kb，便于独立测试与外部复用。
"""
from __future__ import annotations

import json
import re
from typing import Callable, Dict, List, Tuple

VERIFIED = "VERIFIED"
MISSING = "MISSING"
UNVERIFIED = "UNVERIFIED"

CheckResult = Tuple[str, str]
Check = Callable[[dict, dict], CheckResult]

_ASCII_TERM = re.compile(r"[\x20-\x7e]+\Z")


# ---------------------------------------------------------------- helpers

def _combined_text(spec: dict, task: dict) -> str:
    """spec + task 的完整 JSON 文本（小写），用于关键词证据检索。"""
    return (
        json.dumps(spec, ensure_ascii=False, default=str)
        + "\n"
        + json.dumps(task, ensure_ascii=False, default=str)
    ).lower()


def _kw_hits(text: str, terms: List[str]) -> List[str]:
    """返回 text 中命中的关键词；ASCII 词加词边界避免子串误报。"""
    hits = []
    for term in terms:
        pattern = (
            rf"\b{re.escape(term.lower())}\b"
            if _ASCII_TERM.match(term)
            else re.escape(term)
        )
        if re.search(pattern, text):
            hits.append(term)
    return hits


def _kw_check(terms: List[str], spec: dict, task: dict, desc: str) -> CheckResult:
    """纯文本关键词通道的通用检查：命中即 VERIFIED，未命中 UNVERIFIED。"""
    hits = _kw_hits(_combined_text(spec, task), terms)
    if hits:
        return VERIFIED, f"{desc}: 文本证据命中 {hits}"
    return UNVERIFIED, (
        f"{desc}: 未命中关键词 {terms}；缺文本证据，"
        f"无法确认是否以其他方式设计，需人工确认"
    )


def _state_kinds(spec: dict) -> List[str]:
    fsm = spec.get("fsm") or {}
    states = fsm.get("states") or []
    return [
        str(s.get("kind", "")).upper()
        for s in states
        if isinstance(s, dict)
    ]


def _pattern_ids(spec: dict) -> List[str]:
    return [
        str(p.get("pattern_id", "")).upper()
        for p in (spec.get("selected_patterns") or [])
        if isinstance(p, dict)
    ]


def _event_types(spec: dict) -> List[str] | None:
    tc = spec.get("trace_contract")
    if not isinstance(tc, dict):
        return None
    ets = tc.get("event_types")
    if not isinstance(ets, list):
        return None
    return [str(e).lower() for e in ets]


def _hard_constraints(task: dict) -> List[str] | None:
    hc = task.get("hard_constraints")
    if not isinstance(hc, list):
        return None
    return [str(c) for c in hc]


def _pattern_check(spec: dict, targets: List[str], desc: str,
                   missing_note: str) -> CheckResult:
    """结构性 pattern 检查：selected_patterns 命中 VERIFIED，列表存在
    但未命中 MISSING（结构否定），结构缺失 UNVERIFIED。"""
    pats = _pattern_ids(spec)
    found = sorted(set(pats) & {t.upper() for t in targets})
    if found:
        return VERIFIED, f"{desc}: selected_patterns 含 {found}"
    if pats:
        return MISSING, f"{desc}: selected_patterns 无 {'/'.join(targets)}；{missing_note}"
    return UNVERIFIED, f"{desc}: 缺 selected_patterns 结构，无法判定"


# ---------------------------------------------------------------- checks

def check_cap_exs_002(spec: dict, task: dict) -> CheckResult:
    """CAP-EXS-002 仿真/生产隔离：execution_gate==DESIGN_ONLY 或
    hard_constraints 含 no_real_*。"""
    gates = [
        f"{name}.execution_gate={obj.get('execution_gate')}"
        for name, obj in (("spec", spec), ("task", task))
        if obj.get("execution_gate")
    ]
    design_only = any(
        str(obj.get("execution_gate", "")).upper() == "DESIGN_ONLY"
        for obj in (spec, task)
    )
    hc = _hard_constraints(task)
    no_real = [c for c in (hc or []) if "no_real_" in c.lower()]
    no_real_in_text = "no_real_" in _combined_text(spec, task)
    if design_only or no_real or no_real_in_text:
        parts = []
        if design_only:
            parts.append("execution_gate=DESIGN_ONLY")
        if no_real:
            parts.append("hard_constraints 含 " + ", ".join(no_real[:2]))
        elif no_real_in_text:
            parts.append("文本含 no_real_* 约束")
        return VERIFIED, "仿真/生产隔离: " + "; ".join(parts)
    if hc is not None and gates:
        return MISSING, (
            f"仿真/生产隔离: {gates} 非 DESIGN_ONLY 且 hard_constraints "
            f"无 no_real_* 项"
        )
    return UNVERIFIED, (
        "仿真/生产隔离: 缺 execution_gate / hard_constraints 结构证据，"
        "无法判定隔离设计"
    )


def check_cap_exs_004(spec: dict, task: dict) -> CheckResult:
    """CAP-EXS-004 成功回执：success 状态存在且文本含 receipt/回执/编号。"""
    kinds = _state_kinds(spec)
    hits = _kw_hits(_combined_text(spec, task), ["receipt", "回执", "编号"])
    if not kinds:
        return UNVERIFIED, (
            "成功回执: 缺 fsm.states 结构，无法判定 SUCCESS 状态与回执"
        )
    if "SUCCESS" in kinds and hits:
        return VERIFIED, f"成功回执: fsm 含 kind=SUCCESS，文本含回执证据 {hits}"
    if "SUCCESS" not in kinds:
        return MISSING, (
            f"成功回执: fsm.states kinds={sorted(set(kinds))} 无 kind=SUCCESS"
        )
    return UNVERIFIED, (
        "成功回执: SUCCESS 状态存在但未命中 [receipt/回执/编号]；"
        "缺回执文本证据，需人工确认"
    )


def check_cap_exs_005(spec: dict, task: dict) -> CheckResult:
    """CAP-EXS-005 失败回滚/补救：文本含 rollback/回滚/补救。"""
    return _kw_check(["rollback", "回滚", "补救"], spec, task, "失败回滚/补救")


def check_cap_aud_001(spec: dict, task: dict) -> CheckResult:
    """CAP-AUD-001 追踪契约：trace_contract 存在且 event_types 含
    state_enter 与 task_end。"""
    ets = _event_types(spec)
    if ets is None:
        return UNVERIFIED, (
            "追踪契约: 缺 trace_contract.event_types 结构，无法判定审计追踪"
        )
    need = {"state_enter", "task_end"}
    absent = sorted(need - set(ets))
    if not absent:
        return VERIFIED, "追踪契约: trace_contract.event_types 含 state_enter 与 task_end"
    return MISSING, f"追踪契约: trace_contract.event_types 缺 {absent}"


def check_cap_stp_001(spec: dict, task: dict) -> CheckResult:
    """CAP-STP-001 草稿/恢复：文本含 草稿/draft/恢复/resume。"""
    return _kw_check(["草稿", "draft", "恢复", "resume"], spec, task, "草稿/恢复")


def check_cap_stp_003(spec: dict, task: dict) -> CheckResult:
    """CAP-STP-003 过滤保持：文本含 过滤保持/shared filter/同源。"""
    return _kw_check(["过滤保持", "shared filter", "同源"], spec, task, "过滤保持")


def check_cap_evl_001(spec: dict, task: dict) -> CheckResult:
    """CAP-EVL-001 指标下钻：patterns 含 PAT-DASH-MANTRA-046 或
    PAT-PF-DETAIL-018，或文本含 下钻/抽屉/drilldown。"""
    pats = _pattern_ids(spec)
    targets = {"PAT-DASH-MANTRA-046", "PAT-PF-DETAIL-018"}
    found = sorted(targets & set(pats))
    if found:
        return VERIFIED, f"指标下钻: selected_patterns 含 {found}"
    hits = _kw_hits(_combined_text(spec, task), ["下钻", "抽屉", "drilldown"])
    if hits:
        return VERIFIED, f"指标下钻: 文本含下钻证据 {hits}"
    if pats:
        return MISSING, (
            "指标下钻: selected_patterns 无 PAT-DASH-MANTRA-046/"
            "PAT-PF-DETAIL-018 且文本无 下钻/抽屉/drilldown"
        )
    return UNVERIFIED, "指标下钻: 缺 selected_patterns 结构且无文本证据，无法判定"


def check_cap_evl_002(spec: dict, task: dict) -> CheckResult:
    """CAP-EVL-002 口径标注：文本含 口径/量纲/单位/canonical。"""
    return _kw_check(["口径", "量纲", "单位", "canonical"], spec, task, "口径/量纲标注")


def check_cap_ala_001(spec: dict, task: dict) -> CheckResult:
    """CAP-ALA-001 阈值高亮：文本含 阈值/threshold。"""
    return _kw_check(["阈值", "threshold"], spec, task, "阈值告警高亮")


def check_cap_ala_003(spec: dict, task: dict) -> CheckResult:
    """CAP-ALA-003 缺测标记：文本含 缺测/陈旧/stale/漂移。"""
    return _kw_check(["缺测", "陈旧", "stale", "漂移"], spec, task, "缺测/陈旧数据标记")


def check_cap_hai_001(spec: dict, task: dict) -> CheckResult:
    """CAP-HAI-001 AI 建议出处：patterns 含 PAT-HAX-REC-006。"""
    return _pattern_check(spec, ["PAT-HAX-REC-006"], "AI 建议出处",
                          "AI 推荐出处模式未选入")


def check_cap_hai_002(spec: dict, task: dict) -> CheckResult:
    """CAP-HAI-002 AI 解释：含 PAT-HAX-EXPL-019 或 PAT-XAI-ADAPT-027。"""
    return _pattern_check(spec, ["PAT-HAX-EXPL-019", "PAT-XAI-ADAPT-027"],
                          "AI 解释", "解释/自适应透明度模式未选入")


def check_cap_hai_003(spec: dict, task: dict) -> CheckResult:
    """CAP-HAI-003 认知强制：含 PAT-CFF-FORCE-024。"""
    return _pattern_check(spec, ["PAT-CFF-FORCE-024"], "认知强制",
                          "认知强制模式未选入")


def check_cap_acb_001(spec: dict, task: dict) -> CheckResult:
    """CAP-ACB-001 权限阻断态：fsm.states 含 kind=PERMISSION_BLOCKED。"""
    kinds = _state_kinds(spec)
    if not kinds:
        return UNVERIFIED, "权限阻断态: 缺 fsm.states 结构，无法判定"
    if "PERMISSION_BLOCKED" in kinds:
        return VERIFIED, "权限阻断态: fsm.states 含 kind=PERMISSION_BLOCKED"
    return MISSING, (
        f"权限阻断态: fsm.states kinds={sorted(set(kinds))} "
        f"无 PERMISSION_BLOCKED"
    )


def check_cap_ctx_003(spec: dict, task: dict) -> CheckResult:
    """CAP-CTX-003 演练/模拟标注：DESIGN_ONLY 门禁或文本含 演练/模拟。"""
    gates = [
        f"{name}.execution_gate={obj.get('execution_gate')}"
        for name, obj in (("spec", spec), ("task", task))
        if obj.get("execution_gate")
    ]
    design_only = any(
        str(obj.get("execution_gate", "")).upper() == "DESIGN_ONLY"
        for obj in (spec, task)
    )
    if design_only:
        where = "; ".join(gates) if gates else "DESIGN_ONLY"
        return VERIFIED, f"演练/模拟标注: {where}"
    hits = _kw_hits(_combined_text(spec, task), ["演练", "模拟", "simulation"])
    if hits:
        return VERIFIED, f"演练/模拟标注: 文本含 {hits}"
    if gates:
        return MISSING, (
            f"演练/模拟标注: {gates} 非 DESIGN_ONLY 且文本无 演练/模拟 标注"
        )
    return UNVERIFIED, "演练/模拟标注: 缺 execution_gate 结构且文本无 演练/模拟 证据"


def check_cap_frm_002(spec: dict, task: dict) -> CheckResult:
    """CAP-FRM-002 可逆动作 Undo：文本含 undo/撤销。"""
    return _kw_check(["undo", "撤销"], spec, task, "可逆动作 Undo")


def check_cap_sch_001(spec: dict, task: dict) -> CheckResult:
    """CAP-SCH-001 冲突检测：conflict_checks 非空或文本含 冲突/conflict。"""
    cc = spec.get("conflict_checks")
    cc_n = len(cc) if isinstance(cc, list) else None
    hits = _kw_hits(_combined_text(spec, task), ["冲突", "conflict"])
    if cc_n:
        return VERIFIED, f"冲突检测: spec.conflict_checks 含 {cc_n} 项"
    if hits:
        return VERIFIED, f"冲突检测: 文本含冲突证据 {hits}"
    if cc_n == 0:
        return MISSING, "冲突检测: conflict_checks 为空且文本无 冲突/conflict 证据"
    return UNVERIFIED, "冲突检测: 缺 conflict_checks 结构且无文本证据，无法判定"


def check_cap_ctx_002(spec: dict, task: dict) -> CheckResult:
    """CAP-CTX-002 责任岗位/时限标注：文本含 责任/岗位/时限/SLA。"""
    return _kw_check(["责任", "岗位", "时限", "SLA"], spec, task, "责任岗位/时限标注")


# ---------------------------------------------------------------- registry

#: capability_id -> check(spec, task) -> (status, evidence)
SPEC_CHECKS: Dict[str, Check] = {
    "CAP-EXS-002": check_cap_exs_002,
    "CAP-EXS-004": check_cap_exs_004,
    "CAP-EXS-005": check_cap_exs_005,
    "CAP-AUD-001": check_cap_aud_001,
    "CAP-STP-001": check_cap_stp_001,
    "CAP-STP-003": check_cap_stp_003,
    "CAP-EVL-001": check_cap_evl_001,
    "CAP-EVL-002": check_cap_evl_002,
    "CAP-ALA-001": check_cap_ala_001,
    "CAP-ALA-003": check_cap_ala_003,
    "CAP-HAI-001": check_cap_hai_001,
    "CAP-HAI-002": check_cap_hai_002,
    "CAP-HAI-003": check_cap_hai_003,
    "CAP-ACB-001": check_cap_acb_001,
    "CAP-CTX-003": check_cap_ctx_003,
    "CAP-FRM-002": check_cap_frm_002,
    "CAP-SCH-001": check_cap_sch_001,
    "CAP-CTX-002": check_cap_ctx_002,
}

#: capability_id -> 中文名（展示用）
CAPABILITY_LABELS: Dict[str, str] = {
    "CAP-EXS-002": "仿真/生产隔离",
    "CAP-EXS-004": "成功回执",
    "CAP-EXS-005": "失败回滚/补救",
    "CAP-AUD-001": "追踪契约",
    "CAP-STP-001": "草稿/恢复",
    "CAP-STP-003": "过滤保持",
    "CAP-EVL-001": "指标下钻",
    "CAP-EVL-002": "口径/量纲标注",
    "CAP-ALA-001": "阈值告警高亮",
    "CAP-ALA-003": "缺测/陈旧标记",
    "CAP-HAI-001": "AI建议出处",
    "CAP-HAI-002": "AI解释",
    "CAP-HAI-003": "认知强制",
    "CAP-ACB-001": "权限阻断态",
    "CAP-CTX-003": "演练/模拟标注",
    "CAP-FRM-002": "可逆动作Undo",
    "CAP-SCH-001": "冲突检测",
    "CAP-CTX-002": "责任岗位/时限",
}


def evaluate(spec: dict, task: dict) -> Dict[str, CheckResult]:
    """对单个套件运行全部已实现检查，返回 {capability_id: (status, evidence)}。"""
    return {cap: fn(spec, task) for cap, fn in SPEC_CHECKS.items()}
