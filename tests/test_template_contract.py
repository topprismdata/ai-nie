#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI-NIE ops_workbench_template.html 静态契约断言。

纯 python3 标准库，无第三方依赖。用法：
    python3 tests/test_template_contract.py
全部断言通过 → 打印每项 PASS 与汇总，退出码 0；任一失败 → 打印 FAIL 详情，退出码 1。

断言范围（与生成器契约一一对应）：
  1) 三个配置占位符独占一行、原样保留、未被预替换
  2) 必备 DOM ID / data-* 属性字符串
  3) window.AINIE 全部 API 方法名 + AINIE_Telemetry
  4) 事件枚举 10 项
  5) SessionTrace 1.0.0 schema 关键字段与 trace_kind 映射
  6) 表单校验策略标记（number min/max、text min_len、失焦首校验）
  7) URL 参数 mode/variant/state 与 STUDY 隐藏 harness
  8) 单文件无外部依赖（无 <script src> / <link> / 任何 http(s) URL）
  9) flags 条件渲染守卫、OBLIGATIONS 页脚、可访问性标记、T5 硬编码零残留
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "shared" / "templates" / "ops_workbench_template.html"

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


def main() -> int:
    if not TEMPLATE.exists():
        print(f"FAIL: 模板不存在: {TEMPLATE}")
        return 1
    src = TEMPLATE.read_text(encoding="utf-8")
    lines = src.splitlines()
    print(f"模板: {TEMPLATE}")
    print(f"规模: {len(src)} 字符 / {len(lines)} 行\n")

    # ── 1) 三个占位符：独占一行、原样保留、恰好一次、未被预替换 ──
    placeholders = [
        "const SPEC_CONFIG = /*__SPEC_CONFIG__*/{};",
        "const OBLIGATIONS = /*__OBLIGATIONS__*/{};",
        "const TASK_META = /*__TASK_META__*/{};",
    ]
    for ph in placeholders:
        hits = [l for l in lines if l.strip() == ph]
        check(f"占位符独占一行(恰好一次): {ph[:36]}…", len(hits) == 1)
        marker = ph.split("/*")[1].split("*/")[0]  # e.g. __SPEC_CONFIG__
        check(f"占位标记全文恰好一次: {marker}", src.count(marker) == 1)
    for key in ("__SPEC_CONFIG__", "__OBLIGATIONS__", "__TASK_META__"):
        check(f"占位符未被预替换: {key}", ("/*" + key + "*/{}") in src)

    # ── 2) 必备 DOM ID 字符串 ──
    required_ids = [
        # harness + HUD + 导出
        "state-harness", "hud-cov", "hud-pp", "hud-pre", "hud-fric", "btn-export-trace",
        # 标签
        "lb-state", "lb-variant",
        # 七个状态面板
        "panel-load", "panel-case", "panel-empty", "panel-errors",
        "panel-permission", "panel-review", "panel-success",
        # 错误摘要
        "err-list", "err-title",
        # 提交/复核
        "btn-submit-attempt", "btn-review-confirm", "chk-confirm",
        # aria-live 状态区
        "live-status",
        # flags 条件渲染区块
        "cff-lock", "ai-content", "receipt-id", "rollback-token",
        "offline-badge", "btn-save-draft", "sim-isolation-banner", "audit-note",
        "alert-strip",
        # 工具栏 / 复用
        "data-freshness", "btn-sim-refresh", "btn-pause",
        "input-cross-filter", "btn-cross-filter", "filter-badge",
    ]
    for i in required_ids:
        check(f"必备 DOM ID: {i}", i in src)

    # 结构 / 属性标记（动态构建经 JS 单引号字符串注入，引号为转义形式 \"，两种形态任一命中即可）
    def either(raw, escaped):
        return (raw in src) or (escaped in src)

    required_attrs = [
        ('data-sb', 'data-sb'), ('data-wip', 'data-wip'), ('data-col', 'data-col'),
        ('data-card', 'data-card'), ('data-severity', 'data-severity'),
        ('data-obligation', 'data-obligation'), ('data-ev', 'data-ev'),
        ('data-limit', 'data-limit'), ('data-inspect', 'data-inspect'),
        ('class="kcol"', 'class=\\"kcol\\"'),
        ('class=\\"kcard', 'class=\\"kcard'),  # 拼接式：class=\"kcard + 严重度后缀
        ('class="chunk"', 'class=\\"chunk\\"'),
        ('age', 'age'),
        ("移动至▸", "移动至▸"),
        ("aria-live", "aria-live"), ('role="alert"', 'role="alert"'),
        ('tabindex="-1"', 'tabindex="-1"'), ("aria-pressed", "aria-pressed"),
        ("msg-", "msg-"),  # msg-<field_id> 提示命名约定
    ]
    for a, e in required_attrs:
        check(f"必备属性/结构标记: {a}", either(a, e))

    # ── 3) window.AINIE API 方法名 + AINIE_Telemetry ──
    api_methods = [
        "forceState", "resetSession", "inspectEvidence", "attemptSubmit",
        "confirmReview", "backToEdit", "simulateRefresh", "togglePause",
        "setVariant", "exportTraceObject", "downloadTrace",
    ]
    for m in api_methods:
        check(f"AINIE API: {m}", re.search(rf"\b{m}\s*:\s*function", src) is not None)
    check("AINIE 命名空间: window.AINIE", "window.AINIE={" in src.replace(" ", ""))
    check("AINIE_Telemetry: exportTrace", re.search(r"AINIE_Telemetry\s*=\s*\{", src) is not None and "exportTrace" in src)

    # ── 4) 事件枚举 10 项 ──
    events = [
        "task_start", "view_switch", "evidence_inspect", "filter_change",
        "backtrack", "error_trigger", "review_confirm", "submit_attempt",
        "state_enter", "task_end",
    ]
    for e in events:
        check(f"事件枚举: {e}", re.search(rf"[\"']{e}[\"']", src) is not None)

    # ── 5) SessionTrace 1.0.0 schema ──
    trace_fields = [
        "schema_version", "trace_id", "trace_kind", "task_id", "variant_id",
        '"1.0.0"', "HUMAN_STUDY", "SYNTHETIC_QA", "HARNESS_TEST",
        "integrity", "consent", "clock", "privacy_policy_id",
        "event_id", "event_type", "event_source", "t_rel_ms", "state_id",
        "component_id", "result_status", "OBSERVED", "SUCCESS", "FAILURE", "evidence_id",
    ]
    for f in trace_fields:
        check(f"SessionTrace 字段: {f}", f in src)

    # ── 6) 表单校验策略 ──
    for v in ['"number"', '"text"', "min_len", "blur",
              'addEventListener("blur"', 'addEventListener("input"',
              "Wroblewski"]:
        check(f"校验标记: {v}", v in src)
    for attr in ("min", "max"):
        # 静态骨架无表单时由 JS 动态写入 min=/max= 属性（原始或转义引号形态任一）
        check(f"number 区间属性: {attr}=",
              (f'{attr}="' in src) or (f'{attr}=\\"' in src))
        check(f"number 区间校验读取: f.{attr}", f"f.{attr}" in src)

    # ── 7) URL 参数 ──
    for u in ["URLSearchParams", 'params.get("mode")', 'params.get("variant")',
              'params.get("state")', '"STUDY"', '"DEMO"', '"TEST"']:
        check(f"URL 参数: {u}", u in src)

    # ── 8) 单文件、无外部依赖 ──
    check("仅一个 <script> 开标签", src.count("<script") == 1)
    check("无外链脚本 <script src=", "<script src=" not in src)
    check("无 <link> 外链", "<link" not in src.lower())
    check("无 http:// 引用", "http://" not in src)
    check("无 https:// 引用", "https://" not in src)
    check("无 @import 外链", "@import" not in src)
    check("UTF-8 声明", 'charset="UTF-8"' in src)
    check("中文界面标记: 运营工作台", "运营工作台" in src)
    check("桌面宽度 1440", "1440" in src)

    # ── 9) 配置驱动守卫 / 义务页脚 / 交互尺寸 / T5 零残留 ──
    config_keys = [
        "required_evidence", "container_id", "inspect_button_id", "form_fields",
        "kanban_columns", "flags", "receipt_prefix", "rollback_prefix",
        "variant_label", "task_id", "spec_id", "states",
    ]
    for k in config_keys:
        check(f"SPEC_CONFIG 键引用: {k}", k in src)
    flags_all = ["ai_panel", "review_gate", "receipt", "rollback", "offline",
                 "draft", "sim_isolation", "kanban", "alert_strip", "audit_note"]
    for f in flags_all:
        check(f"flags 条件渲染守卫: FLAGS.{f}", f"FLAGS.{f}" in src)
    check("OBLIGATIONS 页脚渲染: data-obligation", "data-obligation" in src)
    check("OBLIGATIONS 必要性字段", "necessity" in src)
    # 交互控件最小尺寸（≥24px）
    for sz in ["min-height:24px", "min-height:26px", "min-height:30px"]:
        check(f"控件最小尺寸: {sz}", sz in src)
    # 防注入：配置字符串须经 esc() 转义后再 innerHTML
    check("HTML 转义助手 esc()", "function esc(" in src)
    # T5 专用硬编码零残留（防止跨模板守卫残留）
    for residue in ["INC-9042", "INC-9", "ev-alert-context", "ev-board-load",
                    "ev-trend-signal", "dashboard-command-center", "SIM-OPS-",
                    "input-limit", "input-why", "dashcmd"]:
        check(f"T5 硬编码零残留: {residue}", residue not in src)

    # ── 汇总 ──
    fails = [(n, d) for (n, ok, d) in RESULTS if not ok]
    for (n, ok, d) in RESULTS:
        print(("PASS  " if ok else "FAIL  ") + n + (f"  [{d}]" if d and not ok else ""))
    print(f"\n共 {len(RESULTS)} 项断言：PASS {len(RESULTS) - len(fails)} / FAIL {len(fails)}")
    if fails:
        print("结果: FAIL")
        return 1
    print("结果: 全 PASS")
    return 0


def test_contract():
    """pytest 兼容入口（可选）。"""
    assert main() == 0, "ops_workbench_template.html 契约断言未全部通过"


if __name__ == "__main__":
    sys.exit(main())
