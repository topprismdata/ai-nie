#!/usr/bin/env python3
"""
ainie_attn_gate.py — Necessity-tiered attention gating (GPT R2 ruling, 2026-11-12).

Problem this solves
-------------------
Attention knowledge was previously only a POST-HOC polish target: the generator emitted
a draft and attention defects were fixed afterwards. For MUST-tier attention rules that
mode is structurally wrong — salience is zero-sum and layout is an information-architecture
property, so a draft that violates a MUST constraint cannot be "polished" into feasibility;
it must never be generated.

Architecture (necessity split)
------------------------------
    MUST   -> COMPILE-TIME CONSTRAINT : prune the design space BEFORE emission.
                                        Violation => REFUSE generation (exit 1).
    SHOULD -> POST-GENERATION TARGET  : emitted as an ordered refinement plan the host
                                        may tune after rendering; never blocks emission.

Every MUST gate is paired with a runtime probe id, because a static declaration is not
proof of the rendered surface: the gate guarantees the spec CANNOT express the violation,
the runtime battery proves the artifact does not exhibit it.

Gate eligibility rule (literature discipline)
--------------------------------------------
A rule may only become a MUST gate when its evidence is (a) confirmed against a primary
source, (b) statically decidable before rendering, and (c) transfers to enterprise web
consoles without material distortion. Rules failing (b) are SHOULD-only by construction.
See research/literature_audit/ for the per-law verification records.
"""
from __future__ import annotations
import json, math, pathlib, re
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[2]
GATE_SCHEMA_VERSION = "1.0.0"

# Independent normative thresholds — deliberately NOT read from project tokens.
# WCAG thresholds must survive a bad token file (GPT ruling: token internal consistency
# is not token reasonableness).
WCAG = {
    "text_normal": 4.5,
    "text_large": 3.0,
    "nontext_graphic": 3.0,
    "large_px": 24.0,
    "large_bold_px": 18.66,
}


# ---------------------------------------------------------------- colour math
def _srgb_to_lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgb(h: str) -> tuple[int, int, int] | None:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return None
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_srgb_to_lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float | None:
    a, b = hex_to_rgb(fg), hex_to_rgb(bg)
    if a is None or b is None:
        return None
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def perceptual_distance(c1: str, c2: str) -> float:
    """Cheap separability proxy in linear-light RGB. Engineering proxy, not a CIEDE2000
    implementation; used only to reject near-duplicate categorical hues."""
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    if a is None or b is None:
        return 0.0
    va = [_srgb_to_lin(v) for v in a]
    vb = [_srgb_to_lin(v) for v in b]
    return sum((x - y) ** 2 for x, y in zip(va, vb)) ** 0.5


# ---------------------------------------------------------------- gate registry
# probe ids map to the runtime battery so each compile gate has a rendered-surface twin.
MUST_GATES: list[dict[str, Any]] = [
    {
        "gate_id": "ATTN-M01-CHANNEL-DISJOINT",
        "capability": "CAP-UIV-003",
        "necessity": "MUST",
        "title_zh": "编码通道语义互斥：一个颜色通道只能承载一个语义",
        "rule_zh": "同一图表的 color 通道不得同时编码『类别』与『状态』；类别语义必须由文字标签承载，状态可用颜色+纹理冗余。",
        "law_refs": ["LAW-TREISMAN-1980-FIT", "LAW-BERTIN-1967-VISUAL-VARIABLES", "LAW-FIORI-SEMANTIC-COLORS"],
        "law_rationale": "特征整合理论：颜色是前注意通道，联合搜索代价随干扰项线性上升；一通道双语义强制联合搜索。Bertin 视觉变量要求变量与数据维度一一对应。",
        "runtime_probe": "attn.channel_disjoint",
        "support_tier": "RESEARCH_SUPPORTED",
        "authorization": "LITERATURE_VERIFIED",
    },
    {
        "gate_id": "ATTN-M03-CONTRAST-FLOOR",
        "capability": "CAP-UIV-003",
        "necessity": "MUST",
        "title_zh": "对比度地板（WCAG 阈值独立于项目令牌）",
        "rule_zh": "正文 ≥4.5:1；大文本 ≥3:1；非文本图形 ≥3:1。阈值取自 WCAG，不得由项目令牌覆盖。",
        "law_refs": ["LAW-WCAG22-2023-TARGET-REDUNDANT"],
        "law_rationale": "国际标准硬阈值；与令牌合理性无关，坏令牌不能降低标准。",
        "runtime_probe": "attn.contrast_floor",
        "support_tier": "NORMATIVE_REQUIREMENT",
        "authorization": "NORMATIVE_STANDARD",
    },
    {
        "gate_id": "ATTN-M04-PRIMARY-TASK-IN-FOLD",
        "capability": "CAP-UIV-006",
        "necessity": "MUST",
        "title_zh": "主任务必须落在首屏（折叠线约束）",
        "rule_zh": "页面必须声明主任务区域，且该区域在最小支持视口内完整可见；禁止把主任务放在需要整页滚动才能到达的位置。",
        "law_refs": ["LAW-WICKENS-2008-SEEV", "EMP-ROSENHOLTZ-2007-CLUTTER"],
        "law_rationale": "SEEV：注意分配受 Effort 支配，屏外目标的获取成本使其被系统性忽略。注意 SEEV 原始验证域为航空/驾驶，迁移到 Web 为工程推论。",
        "runtime_probe": "attn.primary_task_in_fold",
        "support_tier": "ENGINEERING_DERIVED",
        "authorization": "OWNER_MANDATE_MEASURED",
        "authorization_evidence": '产品所有人硬要求『标准分辨率一屏看全』+ 本项目实测缺陷（1366×768 页高 1666px，名录在 y=1038 不可见）+ GPT 盲评 R1→R2 扣分项；SEEV 仅作方向性参考（原始域航空，审计裁定 SHOULD_ONLY），不冒充实证依据',
        "transfer_boundary": "SEEV 验证域=航空任务；Web 折叠线约束为迁移推论，非原始实验结论",
    },
    {
        "gate_id": "ATTN-M05-CONCLUSION-FIRST",
        "capability": "CAP-UIV-006",
        "necessity": "MUST",
        "title_zh": "结论前置：首屏必须有决策结论句",
        "rule_zh": "含指标/对比的页面必须声明首屏结论容器；结论句不得只复述数值（数值由差值/核验行承载）。",
        "law_refs": ["LAW-SHNEIDERMAN-1996-MANTRA", "EMP-SARIKAYA-2019-DASHBOARDS"],
        "law_rationale": "Overview first, details on demand：先给可行动结论，再给证据；『只看不动』博物馆反模式的直接对策。",
        "runtime_probe": "attn.conclusion_first",
        "support_tier": "RESEARCH_SUPPORTED",
        "authorization": "OWNER_MANDATE_MEASURED",
        "authorization_evidence": 'GPT round-3 P1 裁定（解释文字不得复读数值）+ 本项目实测整改；Shneiderman 箴言与 Sarikaya 分类学审计均为 SHOULD_ONLY，降为方向性参考',
    },
    {
        "gate_id": "ATTN-M06-CHROME-NOT-FIRST",
        "capability": "CAP-UIV-006",
        "necessity": "MUST",
        "title_zh": "治理/测试/审计信息不得占据首屏",
        "rule_zh": "测试面板、审计 dump、治理横幅不得进入首屏结论区；必须收纳到二级容器或抽屉。",
        "law_refs": ["EMP-ROSENHOLTZ-2007-CLUTTER", "LAW-WICKENS-2008-SEEV"],
        "law_rationale": "无关高显著元素抢占注意预算，降低任务相关信息的检出率。",
        "runtime_probe": "attn.chrome_not_first",
        "support_tier": "ENGINEERING_DERIVED",
        "authorization": "OWNER_MANDATE_MEASURED",
        "authorization_evidence": 'AI-NIE 治理纪律（测试/审计信息不得占首屏）+ 本项目实测：mapdash 设计标注徽标与治理横幅经 GPT 盲评历轮裁定须收纳至右下角 popover，实测首屏结论区不被占用；无一手实验阈值，不冒充实证定律',
    },
    {
        "gate_id": "ATTN-M08-FOCUS-VISIBLE",
        "capability": "CAP-UIV-004",
        "necessity": "MUST",
        "title_zh": "键盘焦点可见且对比达标",
        "rule_zh": "焦点指示器宽度 ≥2px 且与相邻背景对比 ≥3:1；不得 outline:none 而无替代指示。",
        "law_refs": ["LAW-WCAG22-2023-TARGET-REDUNDANT"],
        "law_rationale": "基础焦点可见性与不被遮挡源自 WCAG 2.4.7 / 2.4.11 (AA；注意所挂 LAW-WCAG22-2023-TARGET-REDUNDANT 记录目前仅覆盖 2.4.11/2.5.8/3.3.7)。≥2 CSS px 外框面积且聚焦/未聚焦对比 ≥3:1 对应 SC 2.4.13 (AAA)，由本项目按工程硬约束采纳。",
        "runtime_probe": "attn.focus_visible",
        "support_tier": "NORMATIVE_REQUIREMENT",
        "authorization": "NORMATIVE_STANDARD",
    },
    {
        "gate_id": "ATTN-M09-WORKING-MEMORY-LOAD",
        "capability": "CAP-UIV-007",
        "necessity": "MUST",
        "title_zh": "决策点脑内同时保持单元数 ≤4（Cowan 操作化）",
        "rule_zh": "决策点要求用户『无外部支持、同时在脑中比对』的独立信息单元数 ≤4。判定对象绝不是屏幕可见元素数——持续可见/可回看的信息不计入。超出必须提供同屏并列、固定摘要或重入摘要。",
        "law_refs": ["LAW-COWAN-2001-4CHUNKS"],
        "law_rationale": "Cowan 2001 (BBS 24(1):87-114) 全文核验：排除复述与长时组块化后纯容量约 4 个组块（群体均值 3-5），并明确修正 Miller 7±2。文献核查裁定 MUST_GATE_OK，但必须绑定『脑内同时保持』语义。",
        "runtime_probe": "attn.working_memory_load",
        "support_tier": "RESEARCH_SUPPORTED",
        "authorization": "LITERATURE_VERIFIED",
        "operationalization": "计数对象=跨视图记忆依赖/跨 Tab 比对维度/须临时记住的数值；不计入=同屏持续可见、可回看、有外部记录的信息",
        "transfer_boundary": "原始域=实验室即时记忆/视觉工作记忆（无关联单元、无复述）→ Web 控制台为保守下界：用户可回看、专家可组块化，故本门只会过保守，不诱发过载",
        "literature_audit": "research/literature_audit/report_C_memory_load.json",
    },
    {
        "gate_id": "ATTN-M10-SPLIT-ATTENTION-INTEGRATION",
        "capability": "CAP-UIV-007",
        "necessity": "MUST",
        "title_zh": "互赖信息源必须空间整合（分散注意效应）",
        "rule_zh": "互赖且各自不可独立理解的信息源（证据↔决策操作、字段↔错误提示）必须同视区整合（SAME_VIEW/PINNED_SUMMARY/紧邻）。自足冗余信息不适用本门——应按冗余效应删减而非并列。",
        "law_refs": ["LAW-SWELLER-1992-SPLIT-ATTENTION"],
        "law_rationale": "Chandler & Sweller 1992 (BJEP 62(2):233-246)：互赖信息源空间分离迫使脑内整合、纯耗工作记忆；物理整合优于分离。文献核查裁定 MUST_GATE_OK（容器包含关系可静态判定）。",
        "runtime_probe": "attn.split_attention_integration",
        "support_tier": "RESEARCH_SUPPORTED",
        "authorization": "LITERATURE_VERIFIED",
        "operationalization": "仅覆盖互赖信息源对；自足冗余对走 redundancy 分支（删减），不得误用本门强制并列",
        "transfer_boundary": "原始域=教学图文材料 → 控制台证据+操作：机制（空间整合省去脑内整合）不依赖学习情境，但仅覆盖互赖源",
        "literature_audit": "research/literature_audit/report_C_memory_load.json",
    },
    {
        "gate_id": "ATTN-M11-QUANTITATIVE-ENCODING",
        "capability": "CAP-UIV-003",
        "necessity": "MUST",
        "title_zh": "精确数值比较必须用对齐位置/长度编码",
        "rule_zh": "需要精确数值比较的图表（阈值/金额/风险量）必须用共用基准线位置或长度编码；禁用饼图角度与纯面积/气泡编码。粗粒度占比（≤5 切片）不受此限。",
        "law_refs": ["LAW-CLEVELAND-MCGILL-1984-PERCEPTION", "EMP-HEER-BOSTOCK-2010-PERCEPTION"],
        "law_rationale": "Cleveland & McGill 1984 (JASA 79(387):531-554)：对齐位置最准；长度误差为位置 1.4-2.5 倍、饼图角度 1.7-2.2 倍（log2 差 95%CI 0.79-1.15），角度大误差率为位置 7.3 倍。Heer & Bostock 2010 众包复制（N=186）保序。注意：长度/方向/角度在原文并列第三档，不得声称长度严格优于角度。",
        "runtime_probe": "attn.quantitative_encoding",
        "support_tier": "RESEARCH_SUPPORTED",
        "authorization": "LITERATURE_VERIFIED",
        "operationalization": "仅约束『精确数值比较』场景；粗粒度占比（≤5 切片）另有 Saket 2019 支持，不在禁令内",
        "transfer_boundary": "原始域=纸面黑白大图比例估计（N=51/组）；方向经众包复制稳健，精确倍数不可当屏幕端预期",
        "literature_audit": "research/literature_audit/report_B_encoding_perception.json",
    },
]

SHOULD_TARGETS: list[dict[str, Any]] = [
    {
        "target_id": "ATTN-S06-CATEGORICAL-BUDGET",
        "capability": "CAP-UIV-003",
        "title_zh": "分类色数与可分辨性（工程启发）",
        "target_zh": "分类色板建议 ≤6 色、两色感知距离 ≥0.18；高饱和留给状态/告警",
        "measure": "count palette entries; pairwise linear-light RGB distance",
        "law_refs": ["EMP-ROSENHOLTZ-2007-CLUTTER", "EMP-ROSENHOLTZ-2005-CLUTTER"],
        "why_should": "文献核查降级（2026-11-12）：Rosenholtz 2005 r=0.83 是 25 张地图杂乱度排序预测相关，2007 是度量-搜索绩效相关，均非性能阈值；6 色/0.18 无一手依据，属工程启发",
        "demoted_from": "ATTN-M02-CATEGORICAL-BUDGET",
    },
    {
        "target_id": "ATTN-S07-SALIENCE-BUDGET",
        "capability": "CAP-UIV-003",
        "title_zh": "高饱和面积预算（工程启发）",
        "target_zh": "高饱和（告警级）面积建议 ≤15% 首屏；显著性零和，全员高亮等于无人高亮",
        "measure": "high-saturation pixel area / first-screen area",
        "law_refs": ["EMP-CVACH-2012-ALARM-FATIGUE", "EMP-ROSENHOLTZ-2007-CLUTTER"],
        "why_should": "文献核查降级（2026-11-12）：告警疲劳原文域为临床监护（72-99% 误报），15% 面积百分比无实证标定；Rosenholtz 不提供阈值",
        "demoted_from": "ATTN-M07-SALIENCE-BUDGET",
    },
    {
        "target_id": "ATTN-S01-READING-MEASURE",
        "capability": "CAP-UIV-001",
        "title_zh": "说明文字行长与行高",
        "target_zh": "说明性段落行长 28–32 汉字/行，行高 ≥22px",
        "measure": "computed max-width in em × font-size; line-height px",
        "law_refs": ["EMP-SARIKAYA-2019-DASHBOARDS"],
        "why_should": "行长 optimum 无一手实验标定到 Web 中文控制台；属可读性启发，运行时可测但无硬阈值依据",
    },
    {
        "target_id": "ATTN-S02-SECONDARY-WEIGHT",
        "capability": "CAP-UIV-006",
        "title_zh": "辅助图形视觉权重下调",
        "target_zh": "背景/参考线（如地理示意线）视觉权重低于主数据线条：降饱和 + 降不透明度 + 减线宽",
        "measure": "stroke-opacity, stroke-width, saturation vs primary series",
        "law_refs": ["EMP-ROSENHOLTZ-2007-CLUTTER", "LAW-WICKENS-2008-SEEV"],
        "why_should": "权重比例无实证最优值；需按真实数据密度目测迭代",
    },
    {
        "target_id": "ATTN-S03-NUMBER-DEDUP",
        "capability": "CAP-UIV-005",
        "title_zh": "同一数字出现次数收敛",
        "target_zh": "同一关键数值在首屏出现 ≤2 次；解释文案不复述数值",
        "measure": "count occurrences of each key metric string in fold",
        "law_refs": ["EMP-SARIKAYA-2019-DASHBOARDS"],
        "why_should": "重复阈值为工程启发；跨容器语义去重需人工判断哪一处是权威承载",
    },
    {
        "target_id": "ATTN-S04-CHUNK-CARDINALITY",
        "capability": "CAP-UIV-005",
        "title_zh": "同屏并列组块数",
        "target_zh": "同一层级并列组块建议 ≤4（Cowan 工作记忆容量），超出用分组/渐进披露",
        "measure": "count sibling peer blocks at same hierarchy level",
        "law_refs": ["LAW-COWAN-2001-4CHUNKS"],
        "why_should": "Cowan 4±1 描述工作记忆保持容量，非视觉扫描上限；迁移到并列卡片数是推论，不能当硬门",
        "transfer_boundary": "原始域=序列保持任务；UI 并列组块扫描不是同一任务，故降级 SHOULD",
    },
    {
        "target_id": "ATTN-S05-LEGEND-PROXIMITY",
        "capability": "CAP-UIV-005",
        "title_zh": "图例与图形邻近",
        "target_zh": "图例贴近其解释的图形，或直接标注在系列上（消除分散注意）",
        "measure": "distance legend→series; presence of direct labels",
        "law_refs": ["LAW-SWELLER-1992-SPLIT-ATTENTION", "LAW-GESTALT-COMMON-REGION"],
        "why_should": "分散注意效应原始域为教学材料；Web 图例距离无标定阈值",
    },
]

# ---------------------------------------------------------------- authorization
# A MUST gate must declare WHERE its authority comes from. Three legitimate classes:
#   LITERATURE_VERIFIED   : primary-source audit returned MUST_GATE_OK
#   NORMATIVE_STANDARD    : W3C/ISO clause (Web domain, no transfer distortion)
#   OWNER_MANDATE_MEASURED: product-owner requirement + project-measured defect +
#                           external blind-review ruling. NOT an empirical law.
# Invented numeric budgets with no primary basis are NOT MUST-eligible; they belong
# in SHOULD_TARGETS. This is the anti-false-attribution mechanism (2026-11-12 audit).
AUTHORIZATION_CLASSES = ("LITERATURE_VERIFIED", "NORMATIVE_STANDARD", "OWNER_MANDATE_MEASURED")
LAW_AUTHORIZATION_PATH = REPO / "research/literature_audit/LAW_AUTHORIZATION.json"


def load_law_authorization() -> dict:
    if LAW_AUTHORIZATION_PATH.exists():
        return json.loads(LAW_AUTHORIZATION_PATH.read_text())
    return {}


def audit_gate_authorization() -> dict:
    """Self-check: no MUST gate may claim literature support it does not have, and no
    gate may cite a law the audit marked NOT_USABLE. Returns violations (empty = clean)."""
    auth = load_law_authorization()
    problems = []
    for g in MUST_GATES:
        cls = g.get("authorization")
        if cls not in AUTHORIZATION_CLASSES:
            problems.append({"gate_id": g["gate_id"], "issue": "MISSING_OR_INVALID_AUTHORIZATION", "value": cls})
            continue
        refs = g.get("law_refs", [])
        for r in refs:
            a = auth.get(r)
            if a and a["gate_eligibility"] == "NOT_USABLE":
                problems.append({"gate_id": g["gate_id"], "issue": "CITES_NOT_USABLE_LAW", "law_id": r,
                                  "claim_verdict": a["claim_verdict"]})
        if cls == "LITERATURE_VERIFIED":
            if not any(auth.get(r, {}).get("gate_eligibility") == "MUST_GATE_OK" for r in refs):
                problems.append({"gate_id": g["gate_id"], "issue": "LITERATURE_SUPPORT_NOT_AUTHORIZED",
                                  "law_refs": refs,
                                  "levels": {r: auth.get(r, {}).get("gate_eligibility", "UNAUDITED") for r in refs}})
        if cls == "OWNER_MANDATE_MEASURED" and not g.get("authorization_evidence"):
            problems.append({"gate_id": g["gate_id"], "issue": "OWNER_MANDATE_WITHOUT_EVIDENCE"})
    return {"verdict": "CLEAN" if not problems else "VIOLATIONS", "problems": problems,
            "must_gate_count": len(MUST_GATES), "authorization_source": str(LAW_AUTHORIZATION_PATH)}


MIN_VIEWPORT = {"width": 1366, "height": 768}
SALIENCE_BUDGET_PCT = 15.0
CATEGORICAL_MAX = 6
CATEGORICAL_MIN_DISTANCE = 0.18
FOCUS_MIN_PX = 2.0
WORKING_MEMORY_MAX = 4  # Cowan 2001：脑内同时保持的独立单元（非屏幕元素数）


def _attn_block(facts_doc: dict) -> dict:
    f = facts_doc.get("facts", {})
    blk = f.get("attention_contract")
    return blk if isinstance(blk, dict) else {}


def read_attention_contract(facts_doc: dict) -> dict:
    """Public accessor for the host-authored attention contract (facts.attention_contract)."""
    return _attn_block(facts_doc)


# ---------------------------------------------------------------- template evidence
# A host declaration is NOT proof of the rendered surface. These probes read the actual
# template source so a compile gate can refuse a contract that the archetype contradicts.
_VIEWPORT_FIXED_PATTERNS = (
    r"html\s*,\s*body\s*\{[^}]*overflow\s*:\s*hidden",
    r"body\s*\{[^}]*overflow\s*:\s*hidden",
    r"100vh", r"100dvh",
)


def _strip_comments(src: str) -> str:
    """Remove <script>/<noscript>, HTML comments, and CSS comments (unclosed stripped safely)."""
    out = re.sub(r"<(script|noscript)\b[^>]*>[\s\S]*?</\1>", "", src, flags=re.I)
    out = re.sub(r"<!--[\s\S]*?(?:-->|$)", "", out)
    out = re.sub(r"/\*[\s\S]*?(?:\*/|$)", "", out)
    return out


def _finite_number(val: Any) -> float | None:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    f = float(val)
    return f if math.isfinite(f) else None


def probe_template(template_path: pathlib.Path | str | None) -> dict[str, Any]:
    """Static evidence about an archetype template. Returns UNAVAILABLE when no template
    is supplied, which callers must treat as 'cannot certify', never as PASS."""
    if not template_path:
        return {"available": False}
    p = pathlib.Path(template_path)
    if not p.exists():
        return {"available": False, "path": str(p)}
    src = _strip_comments(p.read_text(errors="replace"))
    fixed = any(re.search(pat, src) for pat in _VIEWPORT_FIXED_PATTERNS)
    return {"available": True, "path": str(p),
            "viewport_fixed_workbench": fixed,
            "matched": [pat for pat in _VIEWPORT_FIXED_PATTERNS if re.search(pat, src)]}


def container_exists(template_path: pathlib.Path | str | None, selector: str) -> bool | None:
    """True/False when the template can be read; None when unavailable.

    Must match a real DECLARATION (id="x" / class="x"), not a bare substring: a loose
    `key in src` check passed for '#conclusion-card' because the string appeared in an
    unrelated place, while no such element existed. That is exactly the self-certifying
    hole this probe is meant to close.
    """
    if not template_path:
        return None
    p = pathlib.Path(template_path)
    if not p.exists():
        return None
    src = _strip_comments(p.read_text(errors="replace"))
    key = selector.lstrip("#.")
    if not key:
        return None
    if selector.startswith("#"):
        patterns = [rf'(?<=[\s<])id\s*=\s*["\']{re.escape(key)}["\']',
                    rf'(?<=[\s<])id\s*=\s*\\["\']{re.escape(key)}\\["\']']
    elif selector.startswith("."):
        patterns = [rf'(?<=[\s<])class\s*=\s*["\'](?:[^"\']*\s)?{re.escape(key)}(?:\s[^"\']*)?["\']']
    else:
        patterns = [rf'(?<=[\s<])id\s*=\s*["\']{re.escape(key)}["\']',
                    rf'(?<=[\s<])class\s*=\s*["\'](?:[^"\']*\s)?{re.escape(key)}(?:\s[^"\']*)?["\']']
    return any(re.search(pat, src) for pat in patterns)

def _tokens_for(ui_base: dict) -> dict:
    return (ui_base or {}).get("tokens", {}) or {}


def evaluate_must_gates(facts_doc: dict, ui_base: dict, caps: set[str],
                        has_metrics: bool = True,
                        template_path: pathlib.Path | str | None = None) -> dict[str, Any]:
    """Evaluate every applicable MUST attention gate BEFORE any artifact is emitted.

    Returns {"verdict": "PASS"|"REFUSE", "results": [...], "violations": [...]}
    A gate is skipped (NOT_APPLICABLE) only when its capability is not bound, or the
    page genuinely has no metrics — never because the host omitted the declaration.
    Missing declaration for an applicable gate is itself a violation (fail-closed).
    """
    attn = _attn_block(facts_doc)
    tokens = _tokens_for(ui_base)
    colors = tokens.get("color", {})
    tmpl = probe_template(template_path)
    results: list[dict] = []
    violations: list[dict] = []

    def record(gate: dict, status: str, detail: str, measured: Any = None):
        row = {"gate_id": gate["gate_id"], "capability": gate["capability"],
               "necessity": gate["necessity"], "title_zh": gate["title_zh"],
               "status": status, "detail": detail, "measured": measured,
               "runtime_probe": gate["runtime_probe"], "law_refs": gate["law_refs"]}
        if gate.get("threshold_provenance"):
            row["threshold_provenance"] = gate["threshold_provenance"]
        if gate.get("transfer_boundary"):
            row["transfer_boundary"] = gate["transfer_boundary"]
        results.append(row)
        if status == "FAIL":
            violations.append({"gate_id": gate["gate_id"], "capability": gate["capability"],
                               "rule_zh": gate["rule_zh"], "detail": detail,
                               "measured": measured, "law_refs": gate["law_refs"],
                               "remediation_zh": _remediation(gate["gate_id"])})

    applicable = [g for g in MUST_GATES if g["capability"] in caps]
    for gate in applicable:
        gid = gate["gate_id"]

        if gid == "ATTN-M01-CHANNEL-DISJOINT":
            enc = attn.get("encoding")
            if not isinstance(enc, dict):
                record(gate, "FAIL", "缺少 facts.attention_contract.encoding 声明：无法证明颜色通道单义（fail-closed）")
                continue
            color_sem = enc.get("color_semantics")
            cat_by = enc.get("category_carrier")
            colour_carriers = {"color", "colour", "hue", "fill", "fill_color"}
            if not color_sem:
                record(gate, "FAIL", "encoding.color_semantics 未声明")
            elif color_sem not in ("state", "single_categorical", "quality_band"):
                record(gate, "FAIL", f"color_semantics={color_sem} 不在允许集合（state|single_categorical|quality_band）")
            elif cat_by in colour_carriers:
                # 一通道双语义：颜色已编码 color_sem，类别不得再由颜色承载（R1 实测缺陷）
                record(gate, "FAIL", f"颜色通道双语义：color_semantics={color_sem} 且 category_carrier={cat_by}；类别必须移到文字标签",
                       {"color_semantics": color_sem, "category_carrier": cat_by})
            elif cat_by not in ("label", "axis_label", "direct_label"):
                record(gate, "FAIL", f"category_carrier={cat_by} 不是文字承载（label|axis_label|direct_label）",
                       {"color_semantics": color_sem, "category_carrier": cat_by})
            else:
                chrome_hex = enc.get("chrome_primary_hex")
                risk_hex = enc.get("risk_hex")
                if chrome_hex and risk_hex:
                    if hex_to_rgb(str(chrome_hex)) is None or hex_to_rgb(str(risk_hex)) is None:
                        record(
                            gate,
                            "FAIL",
                            f"chrome_primary_hex ({chrome_hex!r}) 或 risk_hex ({risk_hex!r}) 不是合法 hex 色值（fail-closed）",
                            {"chrome_primary_hex": chrome_hex, "risk_hex": risk_hex},
                        )
                        continue
                    dist = perceptual_distance(str(chrome_hex), str(risk_hex))
                    if dist < 0.15:
                        record(
                            gate,
                            "FAIL",
                            f"操作控件主色 {chrome_hex} 与数据告警色 {risk_hex} 过近（linear-RGB 代理距离 {dist:.3f} < 0.15），易撞色引发告警疲劳",
                            {"chrome_primary_hex": chrome_hex, "risk_hex": risk_hex, "linear_rgb_dist": round(dist, 3)},
                        )
                        continue
                record(gate, "PASS", f"color={color_sem}，类别由 {cat_by} 承载，通道互斥",
                       {"color_semantics": color_sem, "category_carrier": cat_by,
                        "redundant_texture": bool(enc.get("redundant_texture"))})

        elif gid == "ATTN-M03-CONTRAST-FLOOR":
            pairs = [("text_primary", "surface", WCAG["text_normal"]),
                     ("text_secondary", "surface", WCAG["text_normal"]),
                     ("text_primary", "page_bg", WCAG["text_normal"]),
                     ("text_secondary", "page_bg", WCAG["text_normal"])]
            bad, checked = [], []
            for fgk, bgk, need in pairs:
                fg, bg = colors.get(fgk), colors.get(bgk)
                if not fg or not bg:
                    bad.append({"pair": f"{fgk}/{bgk}", "reason": "token missing"})
                    continue
                r = contrast_ratio(fg, bg)
                checked.append({"pair": f"{fgk}/{bgk}", "ratio": round(r, 2) if r else None, "required": need})
                if r is None or r < need:
                    bad.append({"pair": f"{fgk}/{bgk}", "ratio": round(r, 2) if r else None, "required": need})
            # muted text is allowed only for non-essential decoration; still must clear 3:1
            muted, surf = colors.get("text_muted"), colors.get("surface")
            if muted and surf:
                r = contrast_ratio(muted, surf)
                checked.append({"pair": "text_muted/surface", "ratio": round(r, 2) if r else None, "required": 3.0, "role": "decoration_floor"})
                if r is None or r < 3.0:
                    bad.append({"pair": "text_muted/surface", "ratio": round(r, 2) if r else None, "required": 3.0})
            if bad:
                record(gate, "FAIL", f"{len(bad)} 组令牌对比度未达 WCAG 地板", {"failures": bad, "checked": checked})
            else:
                record(gate, "PASS", f"{len(checked)} 组令牌对比度全部达标", {"checked": checked})

        elif gid == "ATTN-M04-PRIMARY-TASK-IN-FOLD":
            fold = attn.get("fold")
            if not isinstance(fold, dict):
                record(gate, "FAIL", "缺少 facts.attention_contract.fold 声明：无法证明主任务在首屏（fail-closed）")
                continue
            primary = fold.get("primary_task_container")
            strategy = fold.get("layout_strategy")
            minvp = fold.get("min_viewport") or {}
            mv_w = _finite_number(minvp.get("width"))
            mv_h = _finite_number(minvp.get("height"))
            if not primary:
                record(gate, "FAIL", "fold.primary_task_container 未声明")
            elif strategy not in ("viewport_fixed_workbench", "single_screen_no_page_scroll"):
                record(gate, "FAIL", f"layout_strategy={strategy}：整页滚动布局无法保证主任务在首屏，必须改为视口内固定工作台",
                       {"layout_strategy": strategy})
            elif mv_w is None or mv_h is None or mv_w < MIN_VIEWPORT["width"] or mv_h < MIN_VIEWPORT["height"]:
                record(gate, "FAIL", f"声明的最小视口 {minvp} 低于支持下限 {MIN_VIEWPORT} 或非有限正数", {"min_viewport": minvp})
            elif tmpl["available"] and not tmpl["viewport_fixed_workbench"]:
                # 声明与实现不符：模板本身是整页滚动，宿主声明不能替代实现证据
                record(gate, "FAIL",
                       f"契约声明 layout_strategy={strategy}，但模板 {pathlib.Path(tmpl['path']).name} 无视口固定证据"
                       f"（未匹配 overflow:hidden / 100vh）：声明不构成实现证明",
                       {"declared": strategy, "template": tmpl["path"], "template_viewport_fixed": False})
            elif tmpl["available"] and container_exists(template_path, primary) is not True:
                record(gate, "FAIL", f"契约声明的主任务容器 {primary} 在模板中不存在或非法",
                       {"primary_task_container": primary, "template": tmpl["path"]})
            else:
                record(gate, "PASS", f"主任务 {primary} 在 {minvp} 首屏内，布局={strategy}"
                       + ("（模板已核验视口固定）" if tmpl["available"] else "（模板证据不可用，仅静态声明，运行时必须复核）"),
                       {"primary_task_container": primary, "layout_strategy": strategy, "min_viewport": minvp,
                        "template_verified": bool(tmpl["available"]),
                        "template_viewport_fixed": tmpl.get("viewport_fixed_workbench")})

        elif gid == "ATTN-M05-CONCLUSION-FIRST":
            if not has_metrics:
                record(gate, "NOT_APPLICABLE", "页面无指标/对比，结论前置不适用")
                continue
            concl = attn.get("conclusion")
            if not isinstance(concl, dict) or not concl.get("container"):
                record(gate, "FAIL", "缺少 facts.attention_contract.conclusion.container：首屏无结论承载（fail-closed）")
                continue
            if not concl.get("in_first_screen"):
                record(gate, "FAIL", "conclusion.in_first_screen 非真：结论不在首屏")
            elif concl.get("restates_numbers"):
                record(gate, "FAIL", "conclusion.restates_numbers 为真：结论句复述数值，数值应由差值/核验行唯一承载")
            elif tmpl["available"] and container_exists(template_path, concl["container"]) is not True:
                record(gate, "FAIL", f"契约声明的结论容器 {concl['container']} 在模板中不存在或非法",
                       {"container": concl["container"], "template": tmpl["path"]})
            else:
                record(gate, "PASS", f"结论容器 {concl['container']} 位于首屏且不复述数值",
                       {"container": concl["container"], "template_verified": bool(tmpl["available"])})

        elif gid == "ATTN-M06-CHROME-NOT-FIRST":
            chrome = attn.get("governance_chrome")
            if not isinstance(chrome, dict):
                record(gate, "FAIL", "缺少 facts.attention_contract.governance_chrome 声明（fail-closed）")
                continue
            if chrome.get("in_first_screen"):
                record(gate, "FAIL", "治理/测试/审计信息位于首屏，抢占注意预算",
                       {"placement": chrome.get("placement")})
            elif not chrome.get("placement"):
                record(gate, "FAIL", "governance_chrome.placement 未声明")
            else:
                record(gate, "PASS", f"治理信息收纳于 {chrome['placement']}", {"placement": chrome["placement"]})

        elif gid == "ATTN-M08-FOCUS-VISIBLE":
            focus = tokens.get("focus") or {}
            width = focus.get("outline_width_px", attn.get("focus_outline_width_px"))
            fc = colors.get("focus_outline")
            surf = colors.get("surface")
            width_num = _finite_number(width)
            if width_num is None or not fc:
                record(gate, "FAIL", "缺少合法有限数值焦点令牌（focus.outline_width_px / color.focus_outline）")
                continue
            r = contrast_ratio(fc, surf) if surf else None
            if width_num < FOCUS_MIN_PX:
                record(gate, "FAIL", f"焦点宽度 {width}px < {FOCUS_MIN_PX}px", {"width_px": width})
            elif r is None or r < WCAG["nontext_graphic"]:
                record(gate, "FAIL", f"焦点色对比 {r} < {WCAG['nontext_graphic']}", {"ratio": r})
            else:
                record(gate, "PASS", f"焦点 {width}px，对比 {r:.2f}:1", {"width_px": width, "ratio": round(r, 2)})

        elif gid == "ATTN-M09-WORKING-MEMORY-LOAD":
            wm = attn.get("working_memory")
            if not isinstance(wm, dict):
                record(gate, "FAIL", "缺少 facts.attention_contract.working_memory 声明：无法证明决策点脑内负荷（fail-closed）")
                continue
            units_raw = _finite_number(wm.get("simultaneous_unsupported_units"))
            if units_raw is None or units_raw < 0 or not units_raw.is_integer():
                record(gate, "FAIL", "working_memory.simultaneous_unsupported_units 未声明或非法（须为非负整数；计数对象=无外部支持须脑内同时比对的独立单元，非屏幕元素数）")
                continue
            units = int(units_raw)
            mitigation = wm.get("mitigation")
            if units > WORKING_MEMORY_MAX and mitigation not in ("same_view_juxtaposition", "pinned_summary", "reentry_summary"):
                record(gate, "FAIL",
                       f"决策点脑内同时保持 {units} 单元 > {WORKING_MEMORY_MAX}，且无同屏并列/固定摘要/重入摘要缓解（mitigation={mitigation}）",
                       {"units": units, "mitigation": mitigation,
                        "counting_rule": "仅计无外部支持须脑内同时比对的单元；持续可见/可回看信息不计入"})
            else:
                record(gate, "PASS", f"脑内同时保持 {units} 单元" + (f"，缓解={mitigation}" if units > WORKING_MEMORY_MAX else f" ≤ {WORKING_MEMORY_MAX}"),
                       {"units": units, "mitigation": mitigation,
                        "excluded_from_count": wm.get("excluded_visible_elements_note", "同屏持续可见信息不计入")})

        elif gid == "ATTN-M10-SPLIT-ATTENTION-INTEGRATION":
            pairs = attn.get("interdependent_sources")
            if not isinstance(pairs, list):
                record(gate, "FAIL", "缺少 facts.attention_contract.interdependent_sources 列表：无法证明互赖信息源已整合（fail-closed）")
                continue
            bad = []
            for p in pairs:
                if not isinstance(p, dict):
                    bad.append({"pair": p, "reason": "malformed"})
                    continue
                if p.get("self_sufficient_redundant"):
                    # 自足冗余走 redundancy 分支，本门不适用
                    continue
                if p.get("integration") not in ("SAME_VIEW", "PINNED_SUMMARY", "ADJACENT"):
                    bad.append({"pair": p.get("pair", "?"), "integration": p.get("integration")})
            if bad:
                record(gate, "FAIL", f"{len(bad)} 对互赖信息源未空间整合", {"unintegrated": bad})
            else:
                record(gate, "PASS", f"{len(pairs)} 对信息源已按互赖/冗余分支正确处理",
                       {"pairs": len(pairs),
                        "redundant_branch_skipped": sum(1 for p in pairs if isinstance(p, dict) and p.get("self_sufficient_redundant"))})

        elif gid == "ATTN-M11-QUANTITATIVE-ENCODING":
            enc = attn.get("encoding") or {}
            charts = enc.get("quantitative_charts")
            if not isinstance(charts, list):
                record(gate, "FAIL", "缺少 facts.attention_contract.encoding.quantitative_charts 列表：无法证明精确比较图表的编码形式（fail-closed）")
                continue
            banned = {"pie", "donut", "bubble", "area_only", "treemap"}
            bad = [c for c in charts if isinstance(c, dict)
                   and c.get("purpose") == "precise_comparison"
                   and str(c.get("form", "")).strip().lower() in banned]
            coarse = [c for c in charts if isinstance(c, dict) and c.get("purpose") == "coarse_share"]
            if bad:
                record(gate, "FAIL", f"{len(bad)} 个精确比较图表用了角度/面积编码",
                       {"offenders": [{"id": c.get("id"), "form": c.get("form")} for c in bad],
                        "allowed": ["aligned_position", "length"],
                        "exempt": "粗粒度占比（≤5 切片）不在禁令内"})
            else:
                record(gate, "PASS", f"{len(charts)} 个图表编码合规（其中 {len(coarse)} 个粗粒度占比豁免）",
                       {"charts": len(charts), "coarse_share_exempt": len(coarse)})

    skipped = [{"gate_id": g["gate_id"], "capability": g["capability"], "status": "NOT_APPLICABLE",
                "detail": "capability not bound by obligations"} for g in MUST_GATES if g["capability"] not in caps]
    return {"verdict": "REFUSE" if violations else "PASS",
            "results": results, "violations": violations, "not_applicable": skipped}


def _remediation(gate_id: str) -> str:
    return {
        "ATTN-M01-CHANNEL-DISJOINT": "把类别语义移到纵轴/直接标签，颜色只编码状态；为状态加纹理冗余（色盲安全）。",
        "ATTN-M03-CONTRAST-FLOOR": "加深文字 ink 色阶或提亮表面；不要通过降低 WCAG 阈值来『修复』。",
        "ATTN-M04-PRIMARY-TASK-IN-FOLD": "改为视口内固定工作台：页面无整页滚动，上部开销分带，主任务区吃剩余高度，面板内部滚动。",
        "ATTN-M05-CONCLUSION-FIRST": "在首屏加结论容器，写可行动判断句；把数值移到差值行/约束核验行。",
        "ATTN-M06-CHROME-NOT-FIRST": "把治理/测试/审计面板移入抽屉或二级页，首屏只留业务结论。",
        "ATTN-M08-FOCUS-VISIBLE": "补 :focus-visible 指示器（≥2px，对比 ≥3:1），不得裸 outline:none。",
        "ATTN-M09-WORKING-MEMORY-LOAD": "把须脑内比对的单元降到 ≤4：同屏并列关键值、固定摘要栏、或提供重入摘要；不要靠让用户记住。",
        "ATTN-M10-SPLIT-ATTENTION-INTEGRATION": "把互赖信息源移入同视区（证据与决策操作同屏、错误提示紧邻字段）；自足冗余信息改为删减。",
        "ATTN-M11-QUANTITATIVE-ENCODING": "把精确比较图表改为对齐柱状/点图（共用基准线位置或长度编码）；饼图/气泡仅用于 ≤5 切片的粗粒度占比。",
    }.get(gate_id, "按规则说明修正 spec 后重新编译。")


def build_refinement_plan(caps: set[str], facts_doc: dict) -> dict[str, Any]:
    """SHOULD-tier attention knowledge becomes an ORDERED post-render tuning plan.
    It never blocks generation; it tells the host what to measure and tune after rendering."""
    attn = _attn_block(facts_doc)
    items = []
    for t in SHOULD_TARGETS:
        if t["capability"] not in caps:
            continue
        items.append({**t, "status": "PENDING_RUNTIME_MEASUREMENT",
                      "tuning_stage": "POST_GENERATION",
                      "acceptance": "运行时实测 + 外部盲评；不得以静态声明充当达标证据"})
    return {
        "schema_version": GATE_SCHEMA_VERSION,
        "stage": "POST_GENERATION",
        "principle": "SHOULD 级注意力知识是生成后的排序/微调目标，不是生成前硬约束；违反不拒绝生成，但必须进入精修清单并在盲评中检查。",
        "declared_refinements": attn.get("refinements", []),
        "targets": items,
        "target_count": len(items),
    }


def gate_report(facts_doc: dict, ui_base: dict, caps: set[str], has_metrics: bool = True,
                template_path: pathlib.Path | str | None = None) -> dict[str, Any]:
    must = evaluate_must_gates(facts_doc, ui_base, caps, has_metrics, template_path)
    plan = build_refinement_plan(caps, facts_doc)
    return {
        "schema_version": GATE_SCHEMA_VERSION,
        "architecture": "NECESSITY_SPLIT",
        "architecture_note": "MUST=编译期约束（剪枝设计空间，违反即拒绝生成）；SHOULD=生成后目标（排序/微调，不阻塞生成）。注意力不是最后一道工序，首先是第一道门。",
        "must_gate": must,
        "refinement_plan": plan,
        "counts": {"must_applicable": len(must["results"]),
                    "must_failed": len(must["violations"]),
                    "must_not_applicable": len(must["not_applicable"]),
                    "should_targets": plan["target_count"]},
        "verification_scope": "STATIC_SPEC_GATE — 每个 MUST 门都配 runtime_probe，静态通过不等于渲染达标；运行时电池仍为强制通道。",
        "literature_audit_ref": "research/literature_audit/",
        "template_evidence": probe_template(template_path),
    }
