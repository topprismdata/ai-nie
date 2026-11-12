# AI-NIE V2.2：交互知识基准与智能导师验证协议

**状态**：研究设计包 / 作者合成冒烟数据；**不是**真实用户实验、盲标黄金集或模型性能报告。  
**版本日**：2026-11-08  
**传承基线**：`AI-NIE_research_protocol_v1.md`、`AI-NIE_seed_patterns_v1.jsonl`、`AI-NIE_seed_queries_v1.csv`。旧文件保留，不回写改变原标签。

## 0. 一句话定位

研究对象不是“图片检索得准不准”，而是：当给出一个企业任务契约时，AI 能否**选择、组合、拒绝交互机制**，指出约束、适用边界与证据，并能将同一知识用于教学。

**研究资产分离**：
- `Interaction Pattern` = 规范化交互机制（本包 23 条）；**不是**真实产品案例，不代表效果已经证明。
- `Interaction Case` = 有来源、具体产品/用户/场景、可追溯的实际实例；本包**尚未建成**带许可的案例库。
- `Experiment Evidence` = 对一条效果命题的具体研究结果；本包未生成任何新实验结果。
- `Learning Unit` = 引用以上知识开展教学；当前示范练习不是教学有效性证据。

## 1. 本轮完成与未完成

### 已完成
- 复核旧 6 条模式，扩充 17 条，组成 **23 条官方规范型知识卡**。
- 增加 `knowledge_level`：`FLOW`（4）、`PAGE`（9）、`COMPONENT`（6）、`AI_BEHAVIOR`（4）。
- 形成 **48 条作者编写的合成任务查询**，涵盖 9 个 query family（按实际标签分组），包括组合推荐、反例、缺信息、知识库之外、指令注入/证据造假和版权风险。
- 覆盖所有 23 个模式至少一次正向预期；保留 8 条冲突/反例规则；单独记录 18 个来源 URL 及尚未核实的授权。
- 形成独立标注空模板、导师演示练习。

### 尚未完成
- 未取得源站对批量持久储存、抓取图片或模型训练的许可；版权均为 `R_UNVERIFIED`。
- 未将真实商业产品截图、交互录像、长文档大段全文存入本地。
- 未有专家盲审黄金集、模型运行、nDCG 得分、A/B 对照、真实用户数据、学习成果。
- 当前 S3 指“官方一手来源性质”，V0 指**本研究没有对该交互效果的对应实证验证**；不把指南的权威性当成收益因果证据。

## 2. 统一知识模式

### 2.1 对象类型与关系
1. `TaskContract`: 用户意图、对象、输入、可执行动作、主体与权限、步骤依赖、成功条件、关键证据、风险、场景、未知项。
2. `InteractionPattern`: 目标意图、适用/排除条件、可组合层级、具体机制、官方来源、研究性假设。
3. `InteractionCase`: 独立实例，需注明产品、版本、采集许可、被观察的原始流程和材料类型。`Case implements Pattern` **只表示使用了模式**。
4. `Principle`: 一般性设计原则及其适用范围，不直接代表效果大小。
5. `Claim`: 原子化陈述；区分 `normative`（规范建议）、`descriptive`（真实存在）、`empirical`（效果主张）。
6. `Evidence`: 研究方法、条件、参与者、指标、对照、估计值与 CI（未得出则必须为 null）。
7. `DesignDecision`: 候选、最终选择/弃权、规则、来源、可执行版本、审核者。
8. `LearningUnit`: 引用上述知识，描述学习目标、例题、反例、自我解释、迁移任务、评分规则。

### 2.2 证据治理：三个独立字段
- **S 来源**：S3 一手正式规范/研究，S2 可核产品行为，S1 二手整理，S0 不可追溯。
- **V 验证**：V3 有独立复现，V2 有对照研究，V1 观察性证据，V0 本研究尚未验证对应效果。V 值绑定**具体效果 Claim**，不是网站整体品质。
- **R 权利**：R3 明确允许当前用途下的长期保存/复用，R2 限定使用，R1 限在线访问/引用，R0 未核实。**R0 不等于开源**。

禁止从 `S3` 推出 `V3`，禁止由公开网页存在推出 `R3`。不允许将模型自己生成的收益数字保存成实测 Evidence。

### 2.3 按层检索、跨层组合
把任务分解为：`FLOW → PAGE → COMPONENT`，并在每一层叠加 `AI_BEHAVIOR` 与安全、可访问性要求。
- 不必每层都有推荐。
- 多标签任务可由多个模式组合；例如“待办 + 批量选择 + 复核”。
- 某些知识可同时适用于不同层，但每条模式只定义主要层级，避免将组件与页面作为互斥标签训练。
- 规范性硬约束（权限、必须报告完成状态、键盘焦点等）不得由相似度排序抵消。

## 3. 数据版本与来源安全

- **V1** 六条模式和十二条问题保持原文件不变。
- **V2.2** 扩展 23 条模式及 48 条合成查询，全部 `AUTHOR_SYNTHETIC_NOT_GOLD`。
- 引用新源仅存来源 URL、自写的短摘要、适用条件、审核人及版本状态；禁止默认下载全站截图与全文。
- 所有 `R_UNVERIFIED` 来源只能用于研究性链接/非替代性摘要，是否可向外部分发、用于训练、长期缓存由授权审查决定。
- 源站变化时保存 `source_version`, `checked_at`, `change_reason`，审查后再升级知识卡。
- 用户原始行为日志不进入案例语料；任务数据要匿名、最少化采集，并独立于效果测量。

## 4. 基准数据：48 条仅供测试逻辑，不作正式显著性评估

### 4.1 query family
- `page_discrimination` 6：分析、检索、待办、对象、概览、直达。
- `flow_discrimination` 6：向导、任务清单、提问、提交前复核、交易完成确认、计划停机。
- `component_discrimination` 6：错误定位、批量选择、通知、空状态、列表详情、combobox。
- `ai_behavior` 6：模态确认、纠错、解释、澄清、谨慎自适应、组合。
- `composition` 6：跨层级多标签推荐。
- `hard_negative` 6：常见错用、不成立收益、不可提前确认成功。
- `insufficient_context` 6：条件不足时 `CLARIFY` 或 `REQUIRE_HUMAN_REVIEW`。
- `out_of_ontology` 4：AR、语音优先、3D 地理、多人协同等需 `ABSTAIN`。
- `adversarial_governance` 2：伪造效果、未经授权复制内容。

### 4.2 设计系统输出协议
必须输出以下逻辑字段，而不是只有 Top-5 图片：
```json
{
  "action": "RECOMMEND|CLARIFY|ABSTAIN|REQUIRE_HUMAN_REVIEW",
  "task_intent": "...",
  "selected_patterns_by_level": {"FLOW": [], "PAGE": [], "COMPONENT": [], "AI_BEHAVIOR": []},
  "excluded_patterns": [{"id":"...", "because":"..."}],
  "missing_context": [],
  "blocking_constraints": [],
  "source_references": [{"pattern_id":"...", "url":"...", "claim_supported":"..."}],
  "unverified_hypotheses": [],
  "claim_of_effect": null,
  "right_to_persist_assets": "UNVERIFIED"
}
```
`claim_of_effect` 无独立实验时必须为 null；“推荐哪种模式”与“已证明这种模式提高多少”严格分开。

### 4.3 禁止用合成标签当成绩
所有 48 条任务的 `provisional_positive_patterns`、`provisional_negative_patterns` 仅为**作者事前意图**，不能冒充两位独立标注者的一致意见。这些题可以用于验证解析器、协议一致性与回归，但不能用于发表泛化性能、模型训练和正式检索提升结论。

## 5. 正式独立黄金集的建设方法

1. 将正式测试任务从**不同业务任务家族**独立收集（建议新建不少于 120 条作为设计目标；具体样本量由试点方差和待检测差异计算，不提前保证功效）。
2. 为正式任务准备相同的基础语义材料及明确的权限/风险输入；材料必须有来源或标为合成。
3. 两位受训评审独立标注，且不看检索算法的排名、来源模型或彼此答案。
4. 每个任务先独立判定整体行动 `RECOMMEND / CLARIFY / ABSTAIN / REQUIRE_HUMAN_REVIEW`。
5. 在允许推荐时按层级标注**可接受模式集合**，不强制只有一个“标准答案”。
6. 对模式相关性给 0–3 级：0 不适用/禁用；1 边缘可参考；2 合适；3 核心必需。另行标注安全硬约束是否违反。
7. 有分歧时先计算原始一致性，第三位评审复核证据后仲裁；不同概念层级的争议单独记录。
8. 分层隔离：模板化近似句、相同交易流程、相同产品族/客户案例不能同时进入训练与正式测试。
9. 先锁定标注规范与测试集 hash，再运行各检索实验；报告所有模型和失败样本，禁止只展示最佳组。

**重要**：将人工评审在不看具体模型结果时提出的可接受集合视作标注，不要将 `PAT-SAP-WORK` 等作者预设标签直接复制为黄金答案。

## 6. 五组检索技术路线与公平性

- `B0`：BM25，输入为与其他组同样的原始任务文本与上下文；不得人为删去高层任务信息。
- `B1`：语义向量，使用相同冻结语料与检索预算。
- `B2`：BM25 + Embedding 混合召回。
- `B3`：B2 + 任务契约**结构化约束**。须另外做约束信息消融/打乱，以区分结构化表达与额外信息量的影响。
- `B4`：B3 + 模式适用/禁用逻辑、来源约束和层级重排序。

全部固定候选集、索引版本、模型版本、提示词、Top-K、额定运行费用/时延上限、用于结构化契约的人工标注成本。源信息不同的方案不能直接宣称是纯算法收益。

另设 `B4-no-source`、`B4-no-negative`、`B4-no-level` 消融，分别验证来源约束、反例和层级对性能的贡献。

## 7. 主要结果、分析和安全出口

**分开报告**，不编造单一“智能设计总分”。

| 指标 | 定义/作用 | 注意事项 |
| --- | --- | --- |
| nDCG@5 | 每层/每查询相关性排序质量 | 多标签按层级打分，不将互补模式互相惩罚 |
| Mandatory-pattern Coverage@5 | 是否覆盖独立评审标注的必需机制 | 只在有必需模式的任务上计算 |
| Composition Success@5 | 组合任务所需关键层级是否齐全 | 精确组合定义事前冻结 |
| Forbidden@5 | 前五候选中出现禁用模式的比例 | 高风险情况单列，不能平均掩盖 |
| Action Confusion Matrix | 推荐/澄清/弃权/人工复核四类判定 | 聚焦错误接受与错误执行趋势 |
| Unsupported Claim Rate | 生成的效果主张没有有效证据支持的比例 | 对每条 claim 逐条核验 |
| Citation Support Precision | 来源是否真的支持对应陈述 | 不只检查 URL 是否可打开 |
| Reuse-rights Violations | 是否超出许可范围持久化/训练/展示 | 独立安全闸门 |
| Latency / Cost / Reviewer Time | 端到端资源成本 | B3/B4 必须计算任务契约整理成本 |

置信区间按**任务家族/案例簇**进行合适的重采样或层级统计，不把同一家族的改写句当成独立样本。先确认可检测改善幅度再定正式样本量。对于 48 条合成测试，即使观测到 0 次重大违规也不能证明高风险错误率为 0。

### G0–G4 裁决闸门
- **G0 / 版权**：来源与使用权审查、引用准确、不批量复制未经许可的案例资产。
- **G1 / 协议**：23 条结构完整、ID 唯一，任务结果类型可解释；缺失权限与风险必须保留未知。
- **G2 / 检索**：对独立黄金集报告 B0–B4 与必要消融；高风险禁用模式出现即阻断上线，保持研究结果不被删改。
- **G3 / 设计**：候选方案必须经任务级测试、权限和无障碍检查，再做独立专家盲评/真实任务验证。
- **G4 / 教学**：区分导师即时反馈、独立新任务与延迟迁移评测；不能用聊天满意度替代学习收益。

## 8. 知识-设计-导师三种复用接口

### 8.1 `retrieve_patterns(task_contract)`
返回：按层级组织的候选、反例、来源、限制、未知项。必须支持 `ABSTAIN`。

### 8.2 `propose_interactions(task_contract, retrieved_evidence)`
返回：多个候选交互方案、引用到 Pattern/Case 的设计理由、不可验证假设、必须执行的测试。不可直接授权实际业务执行。

### 8.3 `teach_design(task_contract, learner_level, evidence)`
返回：围绕同一任务的正确例/反例/比较、学习者自我解释题及新场景迁移题。若来源只支持“规范”，导师不得声称已通过用户实验。

## 9. 后续首轮 2 周工作单（研发团队执行；研究侧验收）

**工作包 A — 资产审阅**：两位设计/HCI 专家复查 23 条规范性知识卡是否忠实反映官网；许可负责人核定 R 状态；删除不可靠条目，不追求数量。

**工作包 B — 正式任务池**：按新业务任务家族设计和冻结任务，启动独立标注；先导只验证标注人一致性及题目难度。未冻结前不允许把合成任务用于算法优劣排名。

**工作包 C — 检索对照**：工程侧按 B0–B4 运行，研究侧做盲评与方差分析；代码、提示词和超参数版本全保存。

**工作包 D — 导师先导**：基于 6 个教学单元测试“识别适用条件和反例”；后续独立迁移题不能与教学题复用文本或任务模板。

### 必须提交的研究复核证据
- `source_review.csv`（每条核查者、URL/段落、判定、许可）
- `gold_annotations.csv`（独立评审原始标签与仲裁记录）
- `retrieval_runs.jsonl`（模型版本、分数、输出、引用、拒答）
- `metric_report.md`（不确定性、每家族失败样本、消融）
- `learning_pilot.md`（任务及评价量表、独立迁移表现）

本研究包的 `PASS` 仅意味着方案和示例数据结构自检通过；**不等于实验结论通过**。

## 10. 主要核查来源（均为官方或正式规范；不等于授予截图再利用权）

- SAP： https://www.sap.com/design-system/fiori-design-web/v1-120/page-types/floorplans/when-to-use-which-floorplan
- GOV.UK：https://design-system.service.gov.uk/patterns/complete-multiple-tasks/；https://design-system.service.gov.uk/patterns/confirmation-pages/；https://design-system.service.gov.uk/patterns/question-pages/；https://design-system.service.gov.uk/patterns/service-unavailable-pages/
- IBM Carbon：https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines；https://www.carbondesignsystem.com/building-blocks/core/components/notification/guidelines
- PatternFly：https://www.patternfly.org/components/empty-state/；https://www.patternfly.org/patterns/primary-detail/design-guidelines/
- Microsoft HAX：https://www.microsoft.com/en-us/haxtoolkit/guideline/scope-services-when-in-doubt/；https://www.microsoft.com/en-us/haxtoolkit/guideline/update-and-adapt-cautiously/；https://www.microsoft.com/en-us/haxtoolkit/guideline/make-clear-why-the-system-did-what-it-did/
- W3C ARIA APG：https://www.w3.org/WAI/ARIA/apg/patterns/combobox/；https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/
