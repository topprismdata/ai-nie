# AI-NIE — AI-Native Interaction Engineering

以业务任务语义与实证文献驱动的 AI 交互设计工程套件：**知识检索 → 义务感知 spec 编译 → 原型生成 → 分层验收 → 外部盲评**。

**当前状态：RC3.2+ / TRL 4/9 / SCIENTIFIC_NOT_ESTABLISHED**（尚无真人对照实验，详见 §6 诚实边界）。

---

## 1. 核心主张

AI 生成 UI 不应"凭手感"。每个设计决策必须能回答**为什么**，答案只能是带出处的规则；出处必须经一手文献核查；核查结论决定该规则能否成为**硬约束**。

```mermaid
flowchart LR
    A[事实输入] --> B[知识检索<br/>59模式·236视图·66定律]
    B --> C[义务感知Spec编译<br/>MUST门控剪枝]
    C -->|违反MUST| R[拒绝生成]
    C -->|通过| D[令牌注入+原型生成]
    D --> E[分层验收<br/>静态·运行时·几何·对比度]
    E --> F[外部盲评门禁]
    F -->|FAIL| C
    F -->|PASS| G[沉淀:案例卡+台账]
```

![必要性分流管线](docs/design/diagrams/AINIE-F01-ROUTING.svg)

**必要性分流**（本项目的核心架构裁定）：

| 层级 | 位置 | 违反后果 |
|---|---|---|
| MUST | **编译期约束**（剪枝设计空间） | 拒绝生成，不落产物 |
| SHOULD | **生成后目标**（有序精修清单） | 不阻塞，进盲评检查 |

理由：显著性零和、布局是信息架构属性——违反 MUST 的草稿无法"打磨"进可行域，只能不生成。

## 2. 知识底座（`kb/`）

| 类别 | 数量 | 路径 |
|---|---|---|
| 交互模式 | **59** | `kb/patterns/AI-NIE_pattern_catalog_v2_2.jsonl` |
| 索引视图 | **236** | `kb/views/AI-NIE_v2_4_index_views_SEED.jsonl` |
| 实证定律 | **66**（66/66 完成核查，其中仅 **18 条 CONFIRMED**） | `kb/evidence/AI-NIE_empirical_ux_laws.jsonl` |
| 能力族 | **69** | `kb/capabilities/AI-NIE_required_capabilities.jsonl` |
| 义务规则 | **53**（v2.3.2，MUST 42 / SHOULD 11） | `kb/rules/design_obligation_rules.json` |
| 案例卡 | **253** | `kb/cases/AI-NIE_curated_ux_cases.jsonl` |
| 教学单元 | 10 | `kb/pedagogy/` |
| 分层本体图谱 | **157 节点 / 225 边**（联邦挂载热力图 KG 70/70） | `kb/ontology/layered_knowledge_graph.json` |

规范源：SAP Fiori、GOV.UK GDS、IBM Carbon、Red Hat PatternFly、Microsoft HAX、W3C WAI-ARIA/WCAG 2.2、Salesforce SLDS、Tableau、Primer、Radix Colors、Ant Design（均开源许可或公开规范）。

### 文献核查结果（66/66，100% 覆盖）

| 判定 | 条数 |
|---|---|
| CONFIRMED | 18 |
| PARTIALLY_CONFIRMED | 34 |
| MISATTRIBUTED | 9 |
| OVERSTATED | 5 |

授权分布：`MUST_GATE_OK` 27 / `SHOULD_ONLY` 35 / `NOT_USABLE` 4（**全部已重引，0 遗留撤稿**）。

**18 条 DOI/归属错误**，其中 14 条解析到无关论文或不解析；**2 条结论方向相反**（Bateman 2010 装饰图原文"理解无损"、Green-Chen 2019 原文"算法辅助显著提升准确率"）；1 条营销博客被引 9 次冒充实证。全部留痕重引，详见 `research/literature_audit/AUDIT_SUMMARY.md`。

## 3. 组件

| 组件 | 路径 | 职责 |
|---|---|---|
| `ainie_kb.py` | `shared/cli/` | FTS5 + SVD 语义检索（R0–R5）、Schema 校验、治理裁决、认知摩擦分析 |
| `ainie_generate.py` | `shared/cli/` | 义务感知 spec 编译 + 原型生成（ops / form / mapdash 原型档） |
| **`ainie_attn_gate.py`** | `shared/cli/` | **9 个 MUST 注意力门 + 7 个 SHOULD 目标**，三类授权自检 |
| `ainie_pilot_ledger.py` | `shared/cli/` | C_accepted 全成本记账，无基线时机器拒绝效率结论 |
| 4 个 Skill | `skills/` | ainie-spec / ainie-proto / ainie-audit / ainie-mentor |
| 令牌单一事实源 | `shared/ui/ui_base_spec.json` | v2.1.0，含 WCAG 独立阈值、AppShell/热力图色板与令牌修复日志 |

### 三类授权（反伪造归属机制）

| 授权类别 | 含义 |
|---|---|
| `LITERATURE_VERIFIED` | 一手核查返回 MUST_GATE_OK |
| `NORMATIVE_STANDARD` | W3C/ISO/厂商规范条款 |
| `OWNER_MANDATE_MEASURED` | 业主硬要求 + 项目实测缺陷 + 外部评审裁定。**不是实证定律** |

## 4. 快速开始

```bash
# 构建索引（派生物不入库，首次必须执行）
python3 shared/cli/ainie_kb.py index

# 检索模式与治理裁决
python3 shared/cli/ainie_kb.py retrieve --query "高风险授信审批，需同屏核对三项财务证据" --mode R5

# 检索基准
python3 shared/cli/ainie_kb.py benchmark

# 义务感知 spec 编译（MUST 门违反即拒绝生成）
python3 shared/cli/ainie_generate.py spec --facts <facts.json> --query "<task>" --slug my-task

# 生成原型（含注意力精修计划注入）
python3 shared/cli/ainie_generate.py proto --facts <facts.json> --query "<task>" --slug my-task --archetype mapdash

# 全套测试（23 套件）
for t in tests/test_*.py; do python3 "$t"; done
```

运行时注意力探针（需浏览器环境）：`tests/run_attention_probes.js`，9 个 probe 对应全部 MUST 门的 `runtime_probe` id。

## 5. 验收与实测

| 验收层 | 覆盖 | 当前读数 |
|---|---|---|
| 静态契约 | 模板断言 | 460 + 221 + 176 |
| 变异测试 | 审计器可靠性 | 9/9 + 10/10 检出 |
| 注意力门控 | 9 MUST + 授权自检 | 36/36 PASS，授权 CLEAN |
| 运行时探针 | 9 probe × 5 视口/主题 | 全 PASS |
| 试点记账纪律 | 效率结论门禁 | 20/20 PASS |
| 全套 | 23 套件 | **23/23 PASS** |

**外部盲评实例**：门店挖掘控制台 GPT 盲评 R1 91/100 FAIL → 五项整改 → R2 **95/100 PASS**（业主门禁 ≥95）。全过程含事故留痕，见 `examples/store-opportunity-console/evidence/review/REVIEW_LOG.md`。

## 6. 诚实边界（重要）

- **无真人对照实验** → `SCIENTIFIC_NOT_ESTABLISHED`，TRL 4/9。机器验收与 LLM 盲评是代理指标，不是金标准。
- **工程启发值不冒充定律**：6 色上限 / 0.18 色距 / 15% 面积预算 / 28–32 字行长等均已降级为 SHOULD 或标注 provenance。
- **`OWNER_MANDATE_MEASURED` 门的有效性来自业主决策与项目实测，不是科学结论。**
- **试点为案例研究**：n=2 任务、单执行者 + 单接受者；**人工基线未采集，工具机器拒绝任何"节省 X%"结论**（`ainie_pilot_ledger.py check` → `REFUSED_FOR_ALL_TASKS`）。
- 付费墙内无法逐字核验的数字标 `NOT_FOUND`，不猜测。
- 已 CONSUMED 的评测集只作回归，不得重新包装为盲测。

## 7. 文档

**按读者问题组织的完整导航：[docs/index.md](docs/index.md)**

| 文档 | 内容 |
|---|---|
| [docs/index.md](docs/index.md) | 四条阅读路径（业务 / 工程 / 理论 / 评审） |
| [系统架构](docs/architecture/SYSTEM_ARCHITECTURE.md) | 从一张图追踪到代码、规则、探针、测试 |
| [理论基座](docs/research/THEORY_FOUNDATIONS.md) | GPT 顾问主笔，47 编号节；每条定律的实验域→效应量→机制→迁移边界→规则地位 |
| [证据与边界](docs/research/EVIDENCE_AND_LIMITS.md) | 核查方法、14 条归属错误类型学、为何不能声称节省 |
| [文献库](references/BIBLIOGRAPHY.md) | 66 条核实引用与真实 DOI；获取政策见 [references/README.md](references/README.md) |
| `RELEASE_NOTES_RC1.md` | RC1.0 → RC3.2 全量演进与裁决记录（历史，非当前规范） |
| `research/literature_audit/AUDIT_SUMMARY.md` | 66 条文献核查总报告（12 节） |
| `research/cases/CASE-STORE-CONSOLE-GOVERNANCE-R2.md` | 案例卡：从视觉合格到设计系统治理 |
| `research/pilot/PILOT_RUN_R1.md` | P1 影子试点 B 路线运行记录 |
| `research/real_asset_audit/REGRESSION_CASES.md` | 审计器永久回归台账（RC-01..04） |
| `research/STRATEGY_RULING_NO_EXPERT_R1.md` | 无专家条件下的战略裁决与止损条款 |

## 8. 数据说明

示例中的门店/客户/看板数据均为**结构化种子数据或合成 QA 轨迹**，不含真实个人信息。真实业务资产（芜湖看板等）仅以审计报告形式引用，资产本体不入库。

## 9. 许可

代码与知识库内容版权归项目所有者。引用的第三方规范与设计系统遵循其各自许可（MIT / Apache-2.0 / Open Government Licence / 厂商公开文档条款）；文献引用遵循学术引用惯例。
