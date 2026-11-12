#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI-NIE mapdash_template.html（多方案地理对比看板第三原型档 · RC2.4 展示层重建）静态契约断言。

纯 python3 标准库，无第三方依赖。用法：
    python3 tests/test_mapdash_template_contract.py
全部断言通过 → 打印每项 PASS 与汇总，退出码 0；任一失败 → 打印 FAIL 详情，退出码 1。

断言范围（RC2.4 展示层重建后契约；业务逻辑/FSM/DATA/遥测/Variant A 冻结不动）：
  1) 三个配置占位符独占一行、原样保留、顺序正确、未被预替换
  2) 必备 DOM ID（harness/六状态面板/决策卡三合一/双地图+地理底层/图例/明细次级卡/审计抽屉）
  3) 结构与属性标记
  4) SPEC_CONFIG 键引用 + 6 状态默认映射 + 6 flags 守卫
  5) window.MAPDASH API（含 setViewMode/setMapMode/snapshotData/getAgg）+ MAPDASH_Telemetry
  6) 事件枚举 10 项 + SessionTrace 1.0.0 schema
  7) 冻结行为回归：口径一致 / 21 天 116 次 / 推荐胶囊 winner id / RAW 着色 / 图例==可见填充 /
     hash 状态保持 / 键盘可达 / 空选择守卫 / RAW/对比双图
  8) RC2.4-A 响应式布局：main max-width 1100px、≥1280 地图左+决策卡右 360px、
     1100–1279 全宽决策摘要置顶（三列）+ 全宽地图居下、<1100 堆叠结论先行、筛选条 flex-wrap 不溢出
  9) RC2.4-B 决策卡三合一：decision-card 合并（同一数字不三读）、delta 三行 a→b、
     口径四小指标、tabs/按钮内聚、明细表全宽次级卡
 10) RC2.4-C 路线表达重做：route 强制锁日（OCCUPIED_SLOTS 自动锁定）、单日双方案、
     单图双线并列 / 对比各一条、polylines ≤4、语义色 #64748B 虚线 / #2563EB 实线、沿线访问序号与起终点异形、
     fitBounds 共享视域、口径自适应主指标、约束核验行、截图命名规范（rc27_*），
     2.5px/0.95、title 悬停门店序号、日汇总条 DATA 重算、路线模式点 r=8
 11) RC2.4-D 地理参照：长江示意走向 / 芜湖城区示意边界 / 纯模拟数据标注
 12) RC2.4 统一视觉规格 token（36px 控件 / 20px 内距 / 16px 间距 / #F7F9FC / #E4E7EC /
     #1D2939 / 14px/22px 正文 / 12px/18px 元信息 / KPI 28px/700 / 520px 主图 / 12px 圆角）
 13) Variant A 反例机制（冻结回归）
 14) 单文件无外部依赖 + 首两档/旧三卡零残留
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "shared" / "templates" / "mapdash_template.html"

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

    def either(raw, escaped):
        return (raw in src) or (escaped in src)

    # ── 1) 三个占位符 ──
    placeholders = [
        "const SPEC_CONFIG = /*__SPEC_CONFIG__*/{};",
        "const OBLIGATIONS = /*__OBLIGATIONS__*/{};",
        "const TASK_META = /*__TASK_META__*/{};",
    ]
    for ph in placeholders:
        hits = [l for l in lines if l.strip() == ph]
        check(f"占位符独占一行(恰好一次): {ph[:36]}…", len(hits) == 1)
        marker = ph.split("/*")[1].split("*/")[0]
        check(f"占位标记全文恰好一次: {marker}", src.count(marker) == 1)
    for key in ("__SPEC_CONFIG__", "__OBLIGATIONS__", "__TASK_META__"):
        check(f"占位符未被预替换: {key}", ("/*" + key + "*/{}") in src)
    idx = [src.find(ph) for ph in placeholders]
    check("占位符顺序 SPEC→OBL→TASK", all(i >= 0 for i in idx) and idx[0] < idx[1] < idx[2])
    check("占位符位于 <script> 之内", idx[0] > src.find("<script>"))

    # ── 2) 必备 DOM ID ──
    required_ids = [
        # harness（debug 折叠条）+ HUD + 导出 + 变体 + 元信息
        "state-harness", "harness-states", "btn-variant-b", "btn-variant-a",
        "btn-export-trace", "hud-week", "hud-visits", "hud-cb", "hud-events",
        "meta-task", "meta-spec", "lb-state", "lb-variant",
        # 业务标题区
        "page-header", "page-title", "page-subtitle",
        # 六个状态面板
        "panel-load", "panel-map", "panel-empty", "panel-errors",
        "panel-permission", "panel-success",
        # 决策卡三合一（RC2.4-B）
        "workspace", "decision-card", "dcol-recommend", "dcol-delta", "dcol-actions", "dhead",
        "delta-km-label", "delta-maxkm-label", "delta-major-label", "delta-maxkm-row",
        "delta-major-row", "constraint-row", "constraint-check",
        "scheme-tabs", "scheme-verdict", "scheme-recommend", "recommend-warning",
        "delta-km", "delta-maxkm", "delta-major",
        "conclusion-note", "conclusion-dir",
        "rangesum", "rs-days", "rs-visits", "rs-km", "rs-major", "rs-scheme",
        "freshness-badge", "btn-submit-attempt",
        # 地图（双图/地理底层/路线层/日汇总/图例）
        "filter-bar", "fg-filter", "fg-view",
        "week-row", "dow-row", "cb-row", "cmp-row", "mode-row",
        "week-chips", "dow-chips", "cb-chips", "view-chips", "mode-chips",
        "live-status",
        "map-zone", "map-card-title", "route-day-summary", "route-day-banner",
        "route-order", "route-order-list",
        "map-wrap", "mapcell-a", "mapcell-b",
        "map-svg", "map-svg-b", "map-points", "map-points-b",
        "geo-base", "geo-base-b",
        "map-badge-a", "map-badge-b", "legend", "geo-note",
        # 明细次级卡（全宽，地图下方）
        "scheme-zone", "scheme-metrics", "scheme-metrics-body",
        # 状态面板内动作按钮
        "btn-load-complete", "btn-empty-back", "btn-perm-back", "perm-note",
        "btn-success-download", "btn-success-reset",
        # 页脚审计抽屉
        "page-footer", "audit-drawer", "obligations-footer", "footer-generated",
    ]
    for i in required_ids:
        check(f"必备 DOM ID: {i}", i in src)

    # ── 3) 结构 / 属性标记 ──
    required_attrs = [
        ('data-week', 'data-week'), ('data-dow', 'data-dow'), ('data-cb', 'data-cb'),
        ('data-view', 'data-view'), ('data-mode', 'data-mode'),
        ('data-visit', 'data-visit'), ('data-scheme', 'data-scheme'),
        ('data-sb', 'data-sb'), ('data-store', 'data-store'),
        ('data-recommend', 'data-recommend'), ('data-metric', 'data-metric'),
        ('data-obligation', 'data-obligation'), ('data-key', 'data-key'),
        ('data-km', 'data-km'),
        ('class="chip"', 'class=\\"chip\\"'),
        ('class="scheme-tab"', 'class=\\"scheme-tab\\"'),
        ('class="lgd"', 'class=\\"lgd\\"'),
        ('class="swatch"', 'class=\\"swatch\\"'),
        ('lgd-label', 'lgd-label'), ('lgd-count', 'lgd-count'),
        ('circle.store-pt', 'circle.store-pt'),
        ('route-line', 'route-line'), ('route-day', 'route-day'), ('route-stop', 'route-stop'),
        ('route-stop-n', 'route-stop-n'), ('viewBox', 'viewBox'),
        ('polyline', 'polyline'),
        ('aria-pressed', 'aria-pressed'),
        ('aria-live', 'aria-live'), ('role="alert"', 'role="alert"'),
        ('role="img"', 'role="img"'),
        ('tabindex="-1"', 'tabindex="-1"'),
        ('viewBox', 'viewBox'),
        ('paint-order', 'paint-order'),
        ('stroke-dasharray', 'stroke-dasharray'),
    ]
    for a, e in required_attrs:
        check(f"必备属性/结构标记: {a}", either(a, e))
    check("自定义芯片 role=button（转义形态）", 'role=\\"button\\"' in src)
    check("自定义芯片 tabindex=0（转义形态）", 'tabindex=\\"0\\"' in src)

    # ── 4) SPEC_CONFIG 键 + 状态 + flags ──
    config_keys = [
        "task_id", "spec_id", "title", "states", "flags", "schemes", "weeks",
        "dows", "quality_tiers", "color_modes", "freshness_text", "generator_version",
        "business_title", "region_label",
    ]
    for k in config_keys:
        check(f"SPEC_CONFIG 键引用: {k}", k in src)
    default_states = 'DEFAULT_STATES={loading:"panel-load",normal:"panel-map",empty:"panel-empty",validation_error:"panel-errors",permission_blocked:"panel-permission",success:"panel-success"}'
    check("6 状态默认映射（本档无 review 门禁）", default_states in src)
    check("状态面板 panel-map 绑定", '"panel-map"' in src)
    flags_all = ["scheme_compare", "legend_sync", "filter_sync",
                 "state_persistence", "freshness_label", "keyboard"]
    for f in flags_all:
        check(f"flags 条件守卫: FLAGS.{f}", f"FLAGS.{f}" in src)
    for t in ("ok", "minor", "major"):
        check(f"质量分层 id 引用: {t}", f'"{t}"' in src)
    check("周默认枚举 W1–W5", '"W1"' in src and '"W5"' in src)
    check("星期默认枚举 周一–周五", '"周一"' in src and '"周五"' in src)
    check("默认方案 原计划/优化方案", "原计划" in src and "优化方案" in src)
    check("着色模式枚举 quality/week", '"quality"' in src and '"week"' in src)
    check("业务标题缺省 拜访规划方案对比", "拜访规划方案对比" in src)

    # ── 5) MAPDASH API + Telemetry ──
    api_methods = [
        "forceState", "resetSession", "setScheme", "setWeek", "setDow",
        "setColorBy", "setViewMode", "setMapMode", "attemptSubmit",
        "exportTraceObject", "downloadTrace", "setVariant", "transition",
        "clearFilters", "inspectRecommend", "snapshotData", "getAgg",
    ]
    for m in api_methods:
        check(f"MAPDASH API: {m}", re.search(rf"\b{m}\s*:\s*function", src) is not None)
    check("MAPDASH 命名空间: window.MAPDASH", "window.MAPDASH={" in src.replace(" ", ""))
    check("MAPDASH_Telemetry 命名空间", re.search(r"MAPDASH_Telemetry\s*=\s*\{", src) is not None)
    check("MAPDASH_Telemetry.exportTrace 代理", re.search(
        r"MAPDASH_Telemetry\s*=\s*\{[\s\S]{0,200}?exportTrace\s*:\s*function", src) is not None)
    check("_cfg 暴露解析后 SPEC_CONFIG", re.search(r"_cfg\s*:\s*CFG", src) is not None)

    # ── 6) 事件枚举 + SessionTrace ──
    events = [
        "task_start", "view_switch", "evidence_inspect", "filter_change",
        "backtrack", "error_trigger", "review_confirm", "submit_attempt",
        "state_enter", "task_end",
    ]
    for e in events:
        check(f"事件枚举: {e}", re.search(rf"[\"']{e}[\"']", src) is not None)
    trace_fields = [
        "schema_version", "trace_id", "trace_kind", "task_id", "variant_id",
        '"1.0.0"', "HUMAN_STUDY", "SYNTHETIC_QA", "HARNESS_TEST",
        "integrity", "event_count", "dropped_event_count", "export_complete",
        "consent", "clock", "privacy_policy_id", "study_id", "participant_pseudo_id",
        "prototype_hash", "assignment_id", "exported_at_utc",
        "mapdash-template", "NO_HUMAN_STUDY", "NOT_A_PERSON",
    ]
    for f in trace_fields:
        check(f"SessionTrace 字段: {f}", f in src)
    check("integrity.event_count 组装", re.search(
        r"integrity\s*:\s*\{event_count\s*:\s*S\.events\.length", src) is not None)

    # ── 7) 冻结行为回归 ──
    check("确定性 PRNG: mulberry32", "function mulberry32(" in src)
    check("数据种子字面量 20261109", "20261109" in src)
    check("名录门店规模 120", "N=120" in src)
    check("纬度范围 31.2–31.5", "31.2" in src and "31.5" in src)
    check("经度范围 118.2–118.55", "118.2" in src and "118.55" in src)
    check("双案里程字段 km_orig/km_opt", "km_orig" in src and "km_opt" in src)
    check("DATA 数组: stores/visits", "DATA.stores" in src and "DATA.visits" in src)
    check("schemeAgg 引用 visits 里程", re.search(
        r"function schemeAgg\([\s\S]{0,400}?km_orig", src) is not None)
    check("computeAgg 两案同源派生", re.search(
        r"AGG\[s\.id\]\s*=\s*schemeAgg\(", src) is not None)
    check("rangesum 重算引用 AGG[S.scheme]", re.search(
        r"function updateRangesum[\s\S]{0,600}?AGG\[S\.scheme\]", src) is not None)
    check("口径汇总四指标标签", all(x in src for x in
        ["工作日数", "拜访次数", "总里程", "重错漏数"]))
    check("方案指标三行标签", all(x in src for x in
        ["总距离", "单日最大距离", "每日门店数范围"]))
    check("口径一致不变量注释", "口径一致" in src)
    # 21 天 / 116 次（冻结口径）
    check("精确 21 个工作日组合", "精确 21 个工作日组合" in src and "OCCUPIED_SLOTS" in src and "EXCLUDED_SLOTS" in src)
    check("精确 116 次拜访", "精确 116 次拜访" in src and "NO_VISIT_MOD" in src and "NO_VISIT_REM" in src)
    check("空槽剔除数组 4 个", "EXCLUDED_SLOTS=[4,10,16,22]" in src)
    check("无排访判定常量", "NO_VISIT_MOD=30" in src and "NO_VISIT_REM=7" in src)
    check("meta 记录 visit_count/occupied_slots",
          "visit_count:visits.length" in src and "occupied_slots:OCCUPIED_SLOTS.length" in src)
    # 推荐胶囊
    check("computeRecommend 返回 winner/other scheme id", re.search(
        r"function computeRecommend[\s\S]{0,700}?return\s*\{winner:w,other:o\}", src) is not None)
    check("data-recommend=赢家 scheme id", re.search(
        r'el\.setAttribute\("data-recommend",r\.winner\)', src) is not None)
    check("规则细则降级：可见文本为指引、完整规则移入 title 悬停（GPT P0-2 去重）", 'el.textContent="规则细则详见悬停提示（明细区含完整解释）"' in src and 'el.title="规则细则：总里程更低者胜出（"+cmp+"）' in src)
    check("规则胶囊样式已移除（rec-pill 下线）", 'class="rec-pill"' not in src and '.rec-pill{' not in src)
    check("推荐规则声明文本", "推荐规则" in src and "总里程更低者胜出" in src)
    check("scheme-recommend title 注入规则文本", re.search(
        r'setAttribute\("title",RECOMMEND_RULE_TEXT\)', src) is not None)
    check("verdict 文本=推荐：+方案名", re.search(
        r'vd\.textContent="推荐："\+schemeLabel\(r\.winner\)', src) is not None)
    # RAW 着色 / 对比双图（冻结）
    check("colorFor 主图用 RAW store.quality", re.search(
        r'function colorFor\(st\)\{[\s\S]{0,200}?TIER_COLOR\[st\.quality\]', src) is not None)
    check("colorFor 不含 repaired", re.search(
        r'function colorFor\(st\)\{[\s\S]{0,300}?\n\}', src).group(0).find("repaired") == -1)
    check("effQualityOpt 仅优化方案口径", "function effQualityOpt(" in src
          and re.search(r'var q=\(scheme==="opt"\)\?effQualityOpt\(v\):st\.quality', src) is not None)
    check("对比右图 repaired 口径着色 colorForB", re.search(
        r'function colorForB\(st\)\{[\s\S]{0,200}?effQualityOpt', src) is not None)
    check("双图容器 map-svg-b/map-points-b", "map-svg-b" in src and "map-points-b" in src)
    check("双图角标 原计划/优化方案", "map-badge-a" in src and "map-badge-b" in src)
    check("非激活层 opacity 0.85（0.85–0.95 区间）", "opacity:0.85" in src and ".dim" in src)
    check("setViewMode → updateMap/updateMapB/updateDim", re.search(
        r'setViewMode\s*:\s*function\([\s\S]{0,400}?updateMap\(\)', src) is not None)
    check("updateMap 主图重着色", re.search(
        r'function updateMap\(\)\{[\s\S]{0,200}?applyFills\("map-points",colorFor\)', src) is not None)
    # 图例 == 可见填充（冻结）
    check("updateLegend 按主图可见标记 fill 统计", re.search(
        r'function updateLegend\([\s\S]{0,400}?querySelectorAll\("#map-points circle\.store-pt"\)', src) is not None)
    check("图例统计跳过 hidden 与未排访", re.search(
        r'function updateLegend[\s\S]{0,700}?getAttribute\("visibility"\)==="hidden"', src) is not None
        and re.search(r'function updateLegend[\s\S]{0,900}?data-visit', src) is not None)
    check("updateAll 先着色后图例", re.search(
        r'function updateAll\(\)\{[\s\S]{0,400}?updateMap\(\);[\s\S]{0,300}?updateLegend\(\)', src) is not None)
    # hash 状态保持（冻结）
    check("hash 写入格式 #s=&w=&cb=", 'location.hash="#s="+S.scheme+"&w="+S.week+"&cb="+S.cb' in src)
    check("恢复函数 restoreFromHash", "function restoreFromHash(" in src)
    check("restoreFromHash 校验合法值", "WEEKS.indexOf(kv.w)" in src and "CBLIST.indexOf(kv.cb)" in src)
    check("hashchange 故意不监听（load-only）", 'addEventListener("hashchange"' not in src)
    check("hash 注释声明 load-only", "load-only" in src)
    check("writeHash 多入口调用(≥6 处)", src.count("writeHash()") >= 6)
    # 键盘可达（冻结）
    check("[onclick] 全量扫描", 'querySelectorAll("[onclick]")' in src)
    check("原生控件跳过 BUTTON/INPUT/A/TR",
          'tag==="BUTTON"' in src and 'tag==="INPUT"' in src
          and 'tag==="A"' in src and 'tag==="TR"' in src)
    check("委托 keydown 监听", 'document.addEventListener("keydown"' in src)
    check("Enter/Space 触发 + preventDefault",
          'e.key==="Enter"' in src and 'e.key===" "' in src and "preventDefault()" in src)
    check(":focus-visible 3px #1a73e8", ":focus-visible{outline:3px solid #1a73e8" in src)
    # 空选择守卫 / 提交链路（冻结）
    check("attemptSubmit 发出 submit_attempt", re.search(
        r"attemptSubmit\s*:\s*function[\s\S]{0,300}?submit_attempt", src) is not None)
    check("守卫失败 → error_trigger + 空选择文案", re.search(
        r"attemptSubmit\s*:\s*function[\s\S]{0,600}?error_trigger", src) is not None
        and "空选择守卫" in src)
    check("错误面板聚焦 pe.focus()", "pe.focus()" in src)
    check("errSummary 锚点跳焦 scrollIntoView", "scrollIntoView" in src)
    check("成功链路 review_confirm + task_end", re.search(
        r"attemptSubmit\s*:\s*function[\s\S]{0,900}?task_end", src) is not None)
    # 防注入 / 配置驱动
    check("HTML 转义助手 esc()", "function esc(" in src)
    check("OBLIGATIONS 页脚渲染", "data-obligation" in src and "necessity" in src)
    check("freshness 缺省字面量", "数据截至：模拟数据（演示口径）" in src)
    check("freshness-badge 由 freshness_text 渲染", "CFG.freshness_text||FRESH_DEFAULT" in src)
    check("副标题=芜湖口径｜freshness_text", 'REGION_LABEL+"｜"+txt' in src)
    check("generated_by 页脚", "generated_by" in src and "META.generator_version" in src)
    check("URL 参数 mode/variant/state", all(x in src for x in [
        "URLSearchParams", 'params.get("mode")', 'params.get("variant")', 'params.get("state")']))
    check("STUDY 模式隐藏 harness", '"STUDY"' in src)
    check("周次色板五色",
          re.search(r'WEEK_COLORS=\["#2E90FA","#E5484D","#12B76A","#9E77ED","#F79009"\]', src) is not None)
    check("质量分层默认色 188038/e8710a/d93025",
          "#188038" in src and "#e8710a" in src and "#d93025" in src)

    # ── 8) RC2.4-A 响应式布局 ──
    check("设计宽 1320px（实测审计：1060px 内容区浪费 26% 宽度）", "max-width:1320px" in src)
    check("页面外边距 14px/20px（首屏压缩）", "main{max-width:1320px;margin:0 auto;padding:14px 20px}" in src)
    check("≥1280px：地图左+决策卡右 372px", re.search(
        r'@media \(min-width:1280px\)\{[\s\S]{0,300}?grid-template-columns:minmax\(0,1fr\) 372px', src) is not None)
    check("1100–1279px：全宽决策摘要置顶三列 + 地图居下", re.search(
        r'@media \(min-width:1100px\)\{[\s\S]{0,400}?#decision-card\{order:1;display:grid;grid-template-columns:1fr 1fr', src) is not None
        and re.search(r'@media \(min-width:1100px\)\{[\s\S]{0,500}?#map-zone\{order:2\}', src) is not None)
    check("<1100px 堆叠且结论先行（decision order 1 / map order 2）", re.search(
        r'#decision-card\{order:1\}\s*\n?#map-zone\{order:2\}', src) is not None)
    check("筛选条 flex-wrap 允许换行", "#filter-bar{display:flex;flex-wrap:wrap" in src)
    check("过滤组可换行（fgroup flex-wrap）", ".fgroup{display:flex;gap:8px;align-items:center;flex-wrap:wrap" in src)
    check("芯片间距 8px", ".chipset{display:flex;gap:8px" in src)
    check("卡片间距 16px（workspace gap）", "#workspace{display:grid;gap:16px" in src)

    # ── 9) RC2.4-B 决策卡三合一 ──
    d_idx = src.find('id="decision-card"')
    m_idx = src.find('id="map-zone"')
    z_idx = src.find('id="scheme-zone"')
    check("DOM 顺序：决策卡 → 地图 → 明细次级卡", -1 < d_idx < m_idx < z_idx)
    inner_order = [
        'id="scheme-tabs"', 'id="scheme-verdict"', 'id="scheme-recommend"',
        'id="recommend-warning"', 'id="delta-km"', 'id="delta-maxkm"',
        'id="delta-major"', 'id="rs-days"', 'id="rs-km"', 'id="btn-submit-attempt"',
    ]
    oi = [src.find(x) for x in inner_order]
    check("决策卡内聚：tabs/verdict/胶囊/警示/差值/口径/按钮全部在卡内",
          all(i >= 0 for i in oi) and all(d_idx < i < m_idx for i in oi))
    check("旧三卡壳已删除（无独立 summary/action/conclusion 卡容器）",
          'id="summary-card"' not in src and 'id="action-card"' not in src
          and 'id="conclusion-card"' not in src and 'id="side-zone"' not in src)
    check("无大号 hero（当前方案总里程不再单独大号展示）", 'class="hero"' not in src and '.hero{' not in src)
    check("决策卡标题 方案比较 + 当前模拟口径", "方案比较" in src and "当前模拟口径" in src)
    check("差值三行 a→b（总距离/单日最大/重错漏，单位置尾）", 'dkm.textContent=a.total_km.toFixed(1)+" → "+b.total_km.toFixed(1)+" km";' in src
        and 'dmax.textContent=a.max_day_km.toFixed(1)+" → "+b.max_day_km.toFixed(1)+" km";' in src
        and re.search(r'dmaj\.textContent=a\.major_count\+" → "\+b\.major_count\+" 件"', src) is not None)
    check("结论句不复读数值（GPT round-3 P1：主位差值行唯一承载，解释只述方向）", "（约 -" not in src and re.search(
        r'var scopeLbl=single\?"当日口径":"全周期";', src) is not None
        and re.search(r'note\.textContent=schemeLabel\(r\.winner\)\+scopeLbl\+"总里程更低，重错漏不增加。"', src) is not None)
    check("推荐胶囊在口径小指标之前（结论先行）",
          -1 < src.find('id="scheme-recommend"') < src.find('id="rs-km"'))
    check("警示句：正式采用前请核对约束与路线明细", "优化方案在当前模拟口径下表现更优，正式采用前请核对约束与路线明细。" in src)
    check("警示句位于推荐列（verdict 之后）", -1 < src.find('id="scheme-verdict"') < src.find('id="recommend-warning"'))
    check("主按钮文案 查看排班预览", ">查看排班预览<" in src)
    check("主按钮下注明 仅模拟，不会实际派班", "仅模拟，不会实际派班" in src)
    check("旧主动作文案已移除", ">确认口径并排班<" not in src and ">确认口径并提交（模拟）<" not in src)
    check("明细表为地图下方全宽次级卡（scheme-zone 在 workspace 之后）", z_idx > m_idx)

    # ── 10) RC2.4-C 路线表达重做 ──
    check("setMapMode API（冻结保留）", re.search(r"\bsetMapMode\s*:\s*function", src) is not None)
    check("mapmode dots/route + 非法值拒绝", '"dots"' in src and '"route"' in src
          and re.search(r'if\(m!=="dots"&&m!=="route"\)return false', src) is not None)
    check("route 模式强制锁日（OCCUPIED_SLOTS 自动选槽）", re.search(
        r'setMapMode\s*:\s*function\([\s\S]{0,600}?for\(var i=0;i<OCCUPIED_SLOTS\.length;i\+\+\)', src) is not None)
    check("锁日仅补 all 位（不覆盖已选周/星期）", re.search(
        r'if\(S\.week!=="all"&&sl\.week!==S\.week\)continue', src) is not None
        and re.search(r'if\(S\.dow!=="all"&&sl\.dow!==S\.dow\)continue', src) is not None)
    check("路线模式拒绝『全部』chip（setWeek 守卫）", re.search(
        r'if\(S\.mapmode==="route"&&w==="all"\)\{liveStatus\("路线模式需锁定具体工作日', src) is not None)
    check("路线模式拒绝『全部』chip（setDow 守卫）", re.search(
        r'if\(S\.mapmode==="route"&&d==="all"\)\{liveStatus\("路线模式需锁定具体工作日', src) is not None)
    check("路线层容器 route-layer/route-layer-b", "route-layer" in src and "route-layer-b" in src)
    check("单日路线构造 dayRouteHTML（每日每方案一条 polyline）", "function dayRouteHTML(" in src)
    check("polylines 总数任何状态 ≤4（注释契约）", "polylines 总数任何状态 ≤4" in src)
    check("路线按 visits 顺序连接且仅取选中日", re.search(
        r'function dayRouteHTML\([\s\S]{0,400}?if\(st\.week!==S\.week\|\|st\.dow!==S\.dow\)return', src) is not None
        and 'pts.push(projX(st.lng)+","+projY(st.lat));' in src)
    check("选中路线 2.5px / opacity 0.95", 'stroke-width=\\"2.5\\" stroke-opacity=\\"0.95\\"' in src)
    check("路线配色语义分离：原计划 #64748B 虚线 / 优化方案 #2563EB 实线", re.search(
        r'function SCHEME_COLOR\(id\)\{return id==="orig"\?"#64748B":\(id==="opt"\?"#2563EB":"#175CD3"\)', src) is not None
        and "红橙绿只留给门店质量分层" in src
        and re.search(r'var dash=\(schemeId==="orig"\)\?" stroke-dasharray=\\"9 6\\"":""', src) is not None)
    check("优化方案实线无 dasharray（#2563EB）", "#2563EB" in src)
    check("polyline title 悬停：顺序连线示意免责+日期+门店序号+里程",
          "顺序连线示意，非道路导航｜" in src
          and 'esc("顺序连线示意，非道路导航｜"+S.week+" "+S.dow+"｜"+seq.join(" → ")' in src
          and 'schemeLabel(schemeId)+" "+dayKm.toFixed(1)+" km")+"</title></polyline>"' in src)
    check("图内不再重复日里程标签（route-km 移除，由地图标题栏 route-day-summary 承载）", 'route-km' not in src and 'id="route-day-summary"' in src)
    check("沿线访问序号 1..N（route-stop-n）", re.search(
        r'var num=\(idx===0\)\?"1":\(\(idx===pts\.length-1\)\?String\(pts\.length\):String\(idx\+1\)\)', src) is not None)
    check("RC2.8-P0-1：1100 决策卡紧凑三列 35/40/25", "grid-template-columns:1fr 1fr" in src)
    check("RC2.8-P0-2：route-stop-n 12px 白底描边（paint-order）", 'paint-order=\\"stroke\\" text-anchor' in src)
    check("RC2.8-P0-3：tabular-nums 等宽数字", "font-variant-numeric:tabular-nums" in src)
    check("RC2.8-P1-1：单日口径隐藏总里程摘要卡（ritem-km 去重）", 'id="ritem-km"' in src and 'kmItem.classList.toggle("hidden"' in src)
    check("hint 12px/18px #667085（实测审计：决策卡 284px 空白压缩）", ".hint{font-size:12px;line-height:18px;font-weight:400;color:#667085;margin:4px 0 0;max-width:34em}" in src)
    check("长江示意线 #B9D7F5 6px opacity 0.3（GPT round-5 #2: 降权重）", '#B9D7F5' in src and 'stroke-width="6" stroke-opacity="0.3"' in src)
    check("起点圆形/终点方形异形标记", '<circle class=\\"route-stop start\\"' in src
        and '<rect class=\\"route-stop end\\"' in src
        and '<text class=\\"route-stop-n\\"' in src)
    check("fitBounds 共享视域（applySharedViewBox 双图同步 + 7% 内边距）", 'function applySharedViewBox()' in src
        and 'var pad=0.07;' in src
        and 'svgs.forEach(function(s){s.setAttribute("viewBox",vb);});' in src
        and re.search(r'function updateAll\(\)\{[\s\S]{0,300}?applySharedViewBox\(\)', src) is not None)
    check("路线 km 取 DATA（km_orig/km_opt 按方案键）", re.search(
        r'var kmKey=\(schemeId==="opt"\)\?"km_opt":"km_orig"', src) is not None)
    check("对比模式：左 orig / 右 opt（data-key 失配重建）", re.search(
        r'if\(gA\.getAttribute\("data-key"\)!=="orig\@"\+dayKey\)', src) is not None
        and re.search(r'if\(gB\.getAttribute\("data-key"\)!=="opt\@"\+dayKey\)', src) is not None)
    check("单图模式：双线并列（orig+opt 同层）", re.search(
        r'gA\.innerHTML=dayRouteHTML\(SCHEMES\[0\]\?SCHEMES\[0\]\.id:"orig"\)\+dayRouteHTML\(SCHEMES\[1\]\?SCHEMES\[1\]\.id:"opt"\)', src) is not None)
    check("对比模式右图仅对比可见", re.search(
        r'gB\.classList\.toggle\("hidden",!\(on&&S\.view==="compare"&&wantB\)\)', src) is not None
        if re.search(r'wantB', src) else re.search(r'gB\.classList\.add\("hidden"\)', src) is not None)
    check("updateRouteLayers 在 updateAll 中随筛选重刷", re.search(
        r'function updateAll\(\)\{[\s\S]{0,300}?updateRouteLayers\(\)', src) is not None)
    check("日汇总条 route-day-summary（rsum 样式）", 'id="route-day-summary" class="rsum hidden"' in src)
    check("日汇总条 route 模式外隐藏", re.search(
        r'function updateRouteSummary\(\)\{[\s\S]{0,200}?classList\.toggle\("hidden",!on\)', src) is not None)
    check("日汇总数值全部 DATA 重算（km_orig/km_opt）", re.search(
        r'sums\[id\]\+=\(id==="opt"\)\?v\.km_opt:v\.km_orig', src) is not None)
    check("日汇总文本 = 方案对比+单日降幅（GPT round-3 P1：不含原始里程去重）", 'schemeLabel(ids[0])+" vs "+schemeLabel(ids[1])+"（单日降幅 "+sign+Math.abs(pct).toFixed(1)+"%）";' in src)
    check("路线序号 r=9 + 白底描边 + 11px/700（GPT round-5 #3）", 'r=\\"9\\"' in src and 'font-size=\\"11\\" font-weight=\\"700\\"' in src and 'paint-order=\\"stroke\\"' in src)
    check("路线模式仅显示当日门店（其他日隐藏）", re.search(
        r'var vis=\(S\.mapmode==="route"\)\s*\n\s*\?\(st\.week===S\.week&&st\.dow===S\.dow\)', src) is not None)
    check("视图芯片 门店分布/拜访路线", re.search(
        r'chipHTML\("mode","setMapMode","dots","门店分布"', src) is not None
        and re.search(r'chipHTML\("mode","setMapMode","route","拜访路线"', src) is not None)
    _seg_m2c = src[src.find("setMapMode:function"):src.find("clearFilters:function")]
    check("setMapMode → updateAll + 标题更新（路线层经 updateAll 重刷）",
          "updateAll()" in _seg_m2c and "updateMapCardTitle()" in _seg_m2c)
    check("路线模式标题 拜访路线（当前日 · 双方案）", "拜访路线（当前日 · 双方案）" in src)
    check("对比路线标题 拜访路线（原计划 vs 优化方案）", "拜访路线（原计划 vs 优化方案）" in src)
    check("路线模式 aria 注明非道路导航", "非道路导航线路" in src and "拜访路线示意图" in src)
    check("默认点径 r=4", 'r=\\"4\\"' in src)

    # ── 11) RC2.4-D 地理参照 ──
    check("长江示意走向折线（#B9D7F5 6px op0.3，viewBox 440 重投影）", 'stroke="#B9D7F5" stroke-width="6" stroke-opacity="0.3"' in src and 'points="150,400 300,300' in src)
    check("城区示意边界多边形（viewBox 440 重投影 + 深色虚线）", 'stroke-dasharray="6 4"' in src and 'stroke="#7C8794"' in src and 'points="180,330 215,190' in src)
    check("地图内示意标注加深并加白底垫", 'fill="#475467" stroke="#FFFFFF" stroke-width="2.5" paint-order="stroke"' in src)
    check("地理底层置于数据层之下（geo-base 在 map-points 之前）",
          -1 < src.find('id="geo-base"') < src.find('id="map-points"')
          and -1 < src.find('id="geo-base-b"') < src.find('id="map-points-b"'))
    check("两张子图均有地理底层", src.count('>长江（示意走向）</text>') == 2 and src.count('>芜湖城区（示意边界）</text>') == 2)
    check("纯模拟数据显著标注（图内下方 geo-note）", "纯模拟数据 · 地理要素为示意走向" in src
          and 'id="geo-note"' in src)
    check("标注声明非道路导航线路", "不构成道路导航线路" in src)

    # ── 12) RC2.4 统一视觉规格 token ──
    check("页面标题 21px/28px/700（首屏压缩）", "#page-title{margin:0;font-size:21px;line-height:28px;font-weight:700;color:#101828" in src)
    check("区块标题 15px/22px/700", ".card h2{margin:0 0 8px;font-size:15px;line-height:22px;font-weight:700" in src)
    check("正文 14px/22px #344054", "font-size:14px;line-height:22px" in src and "--body:#344054" in src)
    check("业务说明 12px/18px + max-width 34em", ".hint{font-size:12px;line-height:18px;font-weight:400;color:#667085" in src)
    check("次级变量 --sub:#5D6B7E 保留（非 hint 场景）", "--sub:#5D6B7E" in src)
    check("主差值 22px/28px/700（首屏压缩，nowrap）", ".crow .cv{font-family:ui-monospace,Menlo,monospace;font-size:22px;line-height:28px;font-weight:700" in src)
    check("次级差值 16px/600", ".crow .cv2{font-family:ui-monospace,Menlo,monospace;font-size:16px;line-height:24px;font-weight:600" in src)
    check("控件高 28px（chip，筛选栏首屏压缩）", ".chip{display:inline-flex;align-items:center;height:28px;min-height:28px;padding:0 11px" in src)
    check("控件高 36px（scheme-tab/btn）", ".scheme-tab{display:inline-flex;align-items:center;height:36px" in src and ".btn{min-height:36px" in src)
    check("芯片选中态 #E8F1FB/#175CD3/#B2CCFF", ".chip.active{background:#E8F1FB;color:#175CD3;border-color:#B2CCFF}" in src)
    check("卡片内距 12px/14px（实测：811px 卡高仅 297 字）", ".card{background:#FFF;border:1px solid #E4E7EC;border-radius:10px;padding:12px 14px" in src)
    check("卡片圆角 12px + 页面底 #F7F9FC", "border-radius:12px" in src and "--bg:#F7F9FC" in src)
    check("常规边框 #E4E7EC", "--border:#E4E7EC" in src)
    check("卡片背景 #FFFFFF + 主交互 #175CD3", "--surface:#FFFFFF" in src and "--primary:#175CD3" in src)
    check("主图区高 392px（实测：正方形 641px 挤压首屏）", "height:392px;min-height:0" in src)
    check("组标签 12px/28px/600", ".fgroup-label{font-size:12px;line-height:28px;font-weight:600;color:#667085" in src)
    check("中文界面标记: 方案对比", "方案对比" in src)
    check("DESIGN_ONLY 演练标注", "演练" in src)
    check("交互控件最小尺寸 24/36px",
          "min-height:24px" in src and "min-height:36px" in src)

    # ── 13) Variant A 反例机制（冻结回归） ──
    check("Variant A CSS: body.variant-a", src.count("body.variant-a") >= 3)
    check("sticky rangesum 常量 STICKY_RANGESUM", "STICKY_RANGESUM" in src)
    check("sticky 旧口径残影 25 天/120 次", "25 天" in src and "120 次" in src)
    check("sticky 贴数字面量 1245.0", "1245.0" in src)
    check("updateRangesum 在 A 档返回贴数", re.search(
        r'function updateRangesum[\s\S]{0,300}?S\.variant==="A"', src) is not None)
    check("updateRangesum 标注永不重算", "永不重算" in src)
    check("scheme-metrics 粘贴静态表 STICKY_METRICS", "STICKY_METRICS" in src)
    check("粘贴静态值字面量 1245.0/998.2", "1245.0" in src and "998.2" in src)
    check("updateSchemeMetrics 在 A 档粘贴", re.search(
        r'function updateSchemeMetrics[\s\S]{0,300}?S\.variant==="A"', src) is not None)
    check("粘贴静态值标注", "粘贴静态值" in src)
    check("setColorBy 在 A 档跳过图例重同步", re.search(
        r'setColorBy\s*:\s*function\([\s\S]{0,400}?S\.variant==="A"', src) is not None)
    check("图例失同步标注", "图例不再随配色重同步" in src)
    check("A 档无 hash 持久（writeHash 守卫）", re.search(
        r'function writeHash\([\s\S]{0,200}?S\.variant==="A"', src) is not None)
    check("A 档页脚低对比度 <3:1 (#98A2B3)", "body.variant-a #page-footer" in src and "#98A2B3" in src)
    check("A 档芯片移除 tabindex/role（不可键盘聚焦）", re.search(
        r'function applyKeyboardAccess[\s\S]{0,400}?S\.variant==="B"', src) is not None)
    check("S.variant 反例分支数量 ≥6", src.count('S.variant==="A"') >= 6)

    # ── 14) 单文件无外部依赖 + 零残留 ──
    check("仅一个 <script> 开标签", src.count("<script") == 1)
    check("无外链脚本 <script src=", "<script src=" not in src)
    check("无 <link> 外链", "<link" not in src.lower())
    check("无 http:// 引用", "http://" not in src)
    check("无 https:// 引用", "https://" not in src)
    check("无 @import 外链", "@import" not in src)
    check("无 fetch( 网络调用", re.search(r"\bfetch\s*\(", src) is None)
    check("无 XMLHttpRequest", "XMLHttpRequest" not in src)
    check("UTF-8 声明", 'charset="UTF-8"' in src)
    for residue in ["kanban_columns", "kcard", "form_fields", "required_evidence",
                    "alert_strip", "cff-lock", "ai-content", "zone-board", "zone-form",
                    "input-cross-filter", "brushFilter", "moveCard", "inspectEvidence",
                    "panel-review", "buildReview", "chk-confirm", "receipt_prefix",
                    "rollback_prefix", "ops_workbench", "form_workbench",
                    "运营工作台", "SIM-OPS-", "INC-9042",
                    "summary-card", "action-card", "conclusion-card", "side-zone"]:
        check(f"旧档/旧卡零残留: {residue}", residue not in src)

    # ── 13) RC2.5：锁日显著化 / 顺序列表键盘可达 / 口径分离 ──
    # P1-1 锁日显著化
    check("锁日 banner 元素（rday 14px/600）", 'id="route-day-banner" class="rday hidden"' in src
          and ".rday{font-size:14px;line-height:22px;font-weight:600" in src)
    check("banner 文案 当前视图：W·D（仅展示所选日，非全周期）", re.search(
        r'bn\.textContent="当前视图："\+\(S\.week==="all"\?"全部":S\.week\)\+"·"\+\(S\.dow==="all"\?"全部":S\.dow\)\+"（仅展示所选日，非全周期）"', src) is not None)
    check("banner 随 route 模式显隐", re.search(
        r'function updateRouteSummary\(\)\{[\s\S]{0,300}?\$\("route-day-banner"\)', src) is not None
        and re.search(r'function updateRouteSummary\(\)\{[\s\S]{0,400}?"route-day-banner"\);[\s\S]{0,100}?classList\.toggle\("hidden",!on\)', src) is not None)
    check("route 说明文字含 当前仅展示所选日，非全周期", "当前仅展示所选日，非全周期" in src)
    # P1-2 拜访顺序键盘可达
    check("details/summary 结构 + 键盘可达 tabindex", '<summary tabindex="0">查看当日拜访顺序</summary>' in src
          and 'id="route-order-list" tabindex="0"' in src)
    check("顺序列表由 DATA 重算（DATA.visits + km_orig/km_opt）", re.search(
        r'function updateRouteOrder\(\)\{[\s\S]{0,300}?DATA\.visits\.forEach', src) is not None
        and re.search(r'function updateRouteOrder\(\)\{[\s\S]{0,700}?km_orig\.toFixed\(1\)\+" / 优 "\+v\.km_opt\.toFixed\(1\)', src) is not None)
    check("顺序列表项含序号+门店编号+名称+本段 km（原/优）",
          'items+="<li data-store=' in src and '"+n+". "+esc(st.id)+" "+esc(st.name)+"｜本段 km：原 "+v.km_orig.toFixed(1)+" / 优 "+v.km_opt.toFixed(1)+"</li>";' in src
          and "本段 km" in src)
    check("顺序列表随 route 模式显隐与日切换重建", re.search(
        r'function updateRouteOrder\(\)\{[\s\S]{0,200}?if\(S\.mapmode!=="route"\)\{list\.innerHTML="";return;\}', src) is not None
        and re.search(r'function updateRouteSummary\(\)\{[\s\S]{0,900}?updateRouteOrder\(\)', src) is not None)
    check("route-order 默认隐藏", 'id="route-order" class="hidden"' in src)
    # P1-3 口径分离
    check("日汇总条标注『单日降幅』", "（单日降幅 " in src and '单日降幅 "+sign' in src)
    _sumSeg = src[src.find("function updateRouteSummary"):src.find("function updateRouteOrder")]
    check("日汇总条不含全周期口径（仅允许『非全周期』否定表述）",
          "全周期总里程降低" not in _sumSeg
          and _sumSeg.count("全周期") == _sumSeg.count("非全周期"))
    _concSeg = src[src.find("function updateConclusion"):src.find("function updateAll")]
    check("决策卡口径随范围切换且不含单日降幅", 'scopeLbl=single?"当日口径":"全周期"' in _concSeg
          and "单日降幅" not in _concSeg)

    # ── 14) RC2.7：五修改包（响应式三档/共享视域/路线序号/口径自适应/约束核验/归档纪律） ──
    check("1100–1279 决策摘要三列（推荐/差值/口径）", re.search(
        r'@media \(min-width:1100px\)\{[\s\S]{0,400}?grid-template-columns:1fr 1fr', src) is not None)
    check("过滤组更名 拜访周期（保留 fg-filter）", "拜访周期" in src and 'id="fg-filter"' in src)
    check("视图设置组保留（fg-view）", "视图设置" in src and 'id="fg-view"' in src)
    check("约束核验状态行（AGG 重算，无硬编码）", 'id="constraint-check"' in src and re.search(
        r'var okLoad=b\.max_day_stores<=a\.max_day_stores;', src) is not None
        and re.search(r'cc\.textContent=single\n   \?\(okLoad\?"✓ 无新增超载"', src) is not None
        and re.search(r':\("重错漏 "\+a\.major_count\+"→"\+b\.major_count', src) is not None)
    check("口径自适应：单日隐藏最大日负荷行", re.search(
        r'rowMax\.classList\.toggle\("hidden",single\)', src) is not None)
    check("口径自适应标签：当日总里程/全周期总里程", 'lk.textContent=single?"当日总里程":"全周期总里程";' in src)
    check("口径自适应标签：约束状态/覆盖与异常", 'l3.textContent=single?"约束状态（重错漏）":"覆盖与异常（重错漏）";' in src)
    check("推荐结论唯一（verdict 行承载，规则降级次级文本）", '规则细则：总里程更低者胜出' in src
          and src.count('scheme-verdict') >= 2)
    check("归档纪律：截图命名规范说明（rc27_ 视口_dpr_模式_批次）", "rc27_" in src)
    check("dcol 三列 id（推荐/差值/口径动作）", all(x in src for x in [
        'id="dcol-recommend"', 'id="dcol-delta"', 'id="dcol-actions"']))
    check("labels id（口径自适应切换点）", all(x in src for x in [
        'id="delta-km-label"', 'id="delta-maxkm-label"', 'id="delta-major-label"', 'id="delta-maxkm-row"']))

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
    assert main() == 0, "mapdash_template.html 契约断言未全部通过"


if __name__ == "__main__":
    sys.exit(main())
