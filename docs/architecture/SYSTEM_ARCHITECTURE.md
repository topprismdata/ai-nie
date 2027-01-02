# 系统架构

**本文解决什么问题**：让外部工程师能从一张图追踪到代码、规则、探针与测试，理解 AI-NIE 如何把设计知识变成可执行约束。

**适用范围**：RC3.2+ 的生成与验收管线。
**非适用范围**：本文不解释理论依据（见 `../research/THEORY_FOUNDATIONS.md`），也不声称认知效果（见 `../research/EVIDENCE_AND_LIMITS.md`）。

**版本**：RC3.2+（PR #1–#13 已合入） · 义务规则 v2.3.2 · `ui_base_spec` v2.1.0

---

## 1. 系统目标与非目标

| 目标 | 非目标 |
|---|---|
| 让每个设计决策可追溯到带出处的规则 | 不追求"生成得好看" |
| 让 MUST 级约束在生成前强制执行 | 不把所有设计原则都当硬约束 |
| 让静态声明与真实渲染面互相校验 | 不以静态 PASS 冒充运行时达标 |
| 让证据强度可机器审计 | 不把工程启发值包装成实证定律 |

核心主张：

> AI 生成交互设计，不仅需要知识检索，还需要对设计决策进行**必要性判定、授权校验、编译期约束、运行时验证与证据治理**。

![必要性分流管线](../design/diagrams/AINIE-F01-ROUTING.svg)

## 2. 六类知识资产

不是提示词集合，而是职责不同的结构化对象。**它们不是成熟度等级，不可画成金字塔。**

| 资产 | 数量 | 职责 | 路径 |
|---|---|---|---|
| 交互模式 | 59 | 可复用的交互解法及其适用/禁用条件 | `kb/patterns/AI-NIE_pattern_catalog_v2_2.jsonl` |
| 索引视图 | 236 | 检索入口（任务意图 / 条件 / 机制多视角） | `kb/views/AI-NIE_v2_4_index_views_SEED.jsonl` |
| 实证定律 | 66 | 带一手核查结论的机制证据 | `kb/evidence/AI-NIE_empirical_ux_laws.jsonl` |
| 能力族 | 69 | 可执行验收的能力定义（含负例） | `kb/capabilities/AI-NIE_required_capabilities.jsonl` |
| 义务规则 | 53 | 必要性（MUST 42 / SHOULD 11）+ 授权 + 探针 / `ontology_refs` 绑定 | `kb/rules/design_obligation_rules.json` |
| 案例卡 | 253 | 场景到决策的可教学映射 | `kb/cases/AI-NIE_curated_ux_cases.jsonl` |

检索引擎 `shared/cli/ainie_kb.py`：SQLite FTS5 + SVD 稠密语义，R0–R5 消融模式，对比边界重排。派生索引不入库，首次需 `python3 shared/cli/ainie_kb.py index`。

## 3. 编译管线

入口 `shared/cli/ainie_generate.py`：

```
facts + query
  → 任务条件识别（Task Feature Graph）
  → 知识检索与义务推导（compute_design_obligations）
  → 能力绑定（bind）
  → 授权判定 + 必要性分流       ← ainie_attn_gate.gate_report()
      ├─ MUST FAIL → return {"error":"generation_refused"}  · exit 1 · 不落产物
      └─ MUST PASS → spec.sections + attention_contract
  → 令牌注入（ui_base_spec.json v2.1.0）
  → 原型渲染（ops / form / mapdash 原型档）
  → 产物 + AttentionGateReport.json + attention_refinement_plan
```

**关键实现点**：`compile_spec(query, facts_doc, slug, archetype)` 接收 archetype 以定位模板，使门控能读取**模板源码**做交叉核验，而不是只信宿主声明。

## 4. 必要性分流

| 层级 | 执行时机 | 违反后果 | 数量 |
|---|---|---|---|
| MUST | 编译期（生成前） | 拒绝生成，exit 1，不落任何产物 | 9 门 |
| SHOULD | 生成后 | 记录质量缺口，进精修清单与盲评 | 7 目标 |

为什么不能都当硬约束：**显著性零和、布局属于信息架构**。违反 MUST 的草稿无法通过"打磨"进入可行域。

实证：1366×768 下页高 1666px、名录表在 y=1038 完全不可见——任何"让表格更醒目"的微调都无效，只能重建布局骨架。反之，图表一色双语义（渠道+状态）也不是调饱和度能解决的，必须重新分配编码通道。

**fail-closed**：适用门缺声明即违规，不因宿主省略而放行。

## 5. 授权与证据层

三类授权，禁止互相冒充：

| 类别 | 权威来源 | 必须携带 |
|---|---|---|
| `LITERATURE_VERIFIED` | 一手核查返回 MUST_GATE_OK | 真实 DOI + 实验域 + 迁移边界 |
| `NORMATIVE_STANDARD` | W3C/ISO/厂商规范条款 | 条款号 + 例外清单 |
| `OWNER_MANDATE_MEASURED` | 业主要求 + 项目实测 + 外部评审裁定 | `authorization_evidence`（**不是实证定律**） |

自检 `audit_gate_authorization()` 拒绝四种情况：授权类别缺失/非法、引用 NOT_USABLE 定律、声称 LITERATURE_VERIFIED 但无授权定律、OWNER_MANDATE 无实测证据。

**ban 机制有注入测试**：重引后 ban 列表为空会让自检空转，因此 `test_ban_mechanism_actually_rejects` 主动注入一条 NOT_USABLE 定律，断言自检报 VIOLATIONS。

规则层另有支持等级纪律：`MUST + RESEARCH_SUPPORTED` 必须至少有一条 MUST_GATE_OK 授权定律，否则降 `ENGINEERING_DERIVED`（necessity 不变）。核查完成后若获得授权则**如实回升**。

## 6. 静态门 ↔ 运行时探针

每个 MUST 门声明 `runtime_probe` id，由 `tests/attention_probes_src.js` 实现。双向完整性由 `tests/test_attention_probes.py` 强制：无门缺探针，无探针缺门。

![静态门与运行时探针对应](../design/diagrams/AINIE-F04-GATE-PROBE.svg)

### 6.1 探针实测的三个陷阱（已修）

| 陷阱 | 后果 | 修法 |
|---|---|---|
| `SPEC_CONFIG` 是模块作用域 const，不在 window 上 | 探针读不到契约 | 经 `MAPDASH._cfg` 运行时句柄回退 |
| `:focus-visible` 程序化 `.focus()` 不触发 | 误报焦点缺失 | 核验声明规则 + 键盘 modality 双通道 |
| CSSOM 不分解含 `var()` 的简写 | `outlineWidth/Style/Color` 全空 | 解析简写字符串 |

### 6.2 契约必须进产物

探针上线即抓到真实断链：`attention_contract` 只进了 `spec.sections`，**没进 `spec_config`** → 产物读不到契约，静态门与渲染面无法交叉核验。已修注入。

### 6.3 模板声明匹配

`container_exists()` 必须匹配真实 `id="x"` / `class="x"` 声明，**不能用裸字符串包含**——`#conclusion-card` 曾因出现在无关位置而误判存在。

### 6.4 可复现运行

```js
const { runAttentionProbes } = await import("<repo>/tests/run_attention_probes.js");
const out = await runAttentionProbes(browser, {
  assetDir: "<repo>/examples/store-opportunity-console",
  entry: "/index.html",
  contractPath: "<repo>/examples/store-opportunity-console/evidence/attention_contract.json",
});
// → verdict / configs_run / probes_per_config / failing_configs
```

实测：**9 探针 × 5 视口主题配置全 PASS**（1366 浅/深、1440、1280、1920）。

## 7. 拒绝生成机制

当模板真实违背契约时，**拒绝生成并如实说明**，而不是改冻结资产或伪造声明。

实证：mapdash 模板确为文档流整页滚动。契约改为 `layout_strategy: document_flow_page_scroll` 后，生成被正确拒绝：

```
refusal_kind: ATTENTION_MUST_GATE_FAILED
FAIL ATTN-M04-PRIMARY-TASK-IN-FOLD
  契约声明 document_flow_page_scroll：整页滚动布局无法保证主任务在首屏
  修法：改为视口内固定工作台
```

拒绝是**诚实非交付**，不是完成。

## 8. 输出产物

| 产物 | 内容 |
|---|---|
| `prototype.html` | 单文件可运行原型（含遥测内核） |
| `InteractionSpec.generated.json` | 义务绑定、决策点、缺口 |
| `SPEC_CONFIG.json` | 令牌 + 设计理由 + **注意力契约** + 精修计划 |
| `AttentionGateReport.json` | 逐门结果、实测值、授权、探针 id、模板证据 |

## 9. 系统边界

- 门控只覆盖 `CAP-UIV-*` 能力族绑定的任务；未绑定则 `NOT_APPLICABLE`，不假装通过。
- 探针测量 DOM 几何与计算样式，**不测量注意分配或记忆负荷**。
- 静态门 + 探针都通过，**不等于**真人使用效果成立。
- 全库无真人对照实验：`SCIENTIFIC_NOT_ESTABLISHED`，TRL 4/9。

## 10. 对应仓库文件

| 组件 | 路径 |
|---|---|
| 检索引擎 | `shared/cli/ainie_kb.py` |
| 生成器 | `shared/cli/ainie_generate.py` |
| 注意力门控 | `shared/cli/ainie_attn_gate.py` |
| 试点记账 | `shared/cli/ainie_pilot_ledger.py` |
| 令牌单一事实源 | `shared/ui/ui_base_spec.json` |
| 模板 | `shared/templates/` |
| 运行时探针 | `tests/attention_probes_src.js`、`tests/run_attention_probes.js` |
| 门控测试 | `tests/test_attention_gate.py`（36） |
| 探针完整性测试 | `tests/test_attention_probes.py`（14） |
| 授权索引 | `research/literature_audit/LAW_AUTHORIZATION.json` |

## 11. 验证方式

```bash
python3 shared/cli/ainie_kb.py index          # 首次构建索引
python3 tests/test_attention_gate.py          # 36/36
python3 tests/test_attention_probes.py        # 14/14
for t in tests/test_*.py; do python3 "$t"; done   # 23/23 套件
```

## 12. 参考

- 理论依据：`../research/THEORY_FOUNDATIONS.md`
- 证据与边界：`../research/EVIDENCE_AND_LIMITS.md`
- 文献库：`../../references/BIBLIOGRAPHY.md`

## 13. 版本

RC3.2+（`PR-A → PR-E` 已合入 `bd358c8`） · 义务规则 v2.3.2 · `ui_base_spec` v2.1.0 · 2027-01-02
