# AI-NIE V2.3 任务语义检索与知识治理——预注册草案

> **状态**：设计协议/冻结候选；不是已执行的实证研究。2026-11-08。
>
> **传承**：V2.2 的 23 个 `InteractionPattern`、48 个作者合成冒烟题，均保持源文件不变。

## 1. 本轮研究问题与修复点

原先 `B0→B4` 可能混淆两种不同因子：(1) 用户提供的信息更完整；(2) 语义结构化是否有用。本研究把二者分开。

原先四选一 `RECOMMEND|CLARIFY|ABSTAIN|REQUIRE_HUMAN_REVIEW` 还混淆**模式推荐**与**业务执行授权**。自 V2.3 开始采用 `recommendation_decision ∈ {RECOMMEND,CLARIFY,ABSTAIN}` 与 `execution_gate ∈ {DESIGN_ONLY,REQUIRES_AUTHORIZED_HUMAN_APPROVAL,BLOCKED}` 两轴，所有真实业务执行禁用。

### H0/H1

- **H1-STRUCT**：在**完全相同的信息量和模型预算**下，将任务表示为结构化语义字段，能增加满足核心任务的模式覆盖程度，相比等量普通文本有真实增益。
- **H2-RULE**：在固定结构化信息下加入适用边界、禁用规则及风险检查，能降低不应推荐的模式和错误执行倾向；该效果单独报告。
- **H3-GENERALIZE（探索）**：优势能迁移到未参与开发的业务任务家族，而非依靠样本改写或来源记忆。

负结果同样可以通过终审；若结构化语义没有显著、具有实际意义的增益，不开发专用训练模型，优先使用混合检索+确定性规则。

## 2. 实验单元与数据独立性

- **模式目录**：当前 23 条固定。每条需事前复查来源与许可，未通过者可在冻结前剔除；正式测试期间不能临时加入模式来修正失败题。
- **测试单元**：一个独立企业任务案例（非一句改写）。
- **相关性簇**：相同客户项目、流程/表单、原始文档、模板改写和高度相似任务归入同一 `family_id` 或 `duplicate_group_id`，在拆分、重采样中不可拆开。
- **旧 48 题**：`SMOKE_ONLY`，允许开发团队用于接口、检索回归，但不用于确认性指标。
- **新 24 题**：`AUTHOR_SYNTHETIC_BLINDED_PILOT_NOT_GOLD`，仅训练标注者和验证表单。
- **正式集**：由独立团队采集合法、脱敏业务任务；两名 HCI/企业业务评审盲标，第三名仲裁，原始标签保留；120 份是计划数量，统计功效需根据先导差异估计后重算。

**覆盖要求**：预拟 10–12 个任务家族，例如 CRM 对象查找、销售分析、授信审查、采购建档、复杂表单、仓库待办、补货异常、售后退货、外勤离线、订单错误恢复、AI 协作、跨设备/可访问性；同时预留无知识覆盖和不明确任务。抽样不得根据模型已有成功率挑题。

## 3. 消融与公平比较（新增 2×2 控制）

| 组 | 输入信息 | 表达方式/逻辑 | 问题 |
|---|---|---|---|
| B0 | 原始请求 | BM25 | 传统词法基线 |
| B1 | 原始请求 | Embedding | 单纯语义召回 |
| B2 | 原始请求 | BM25+Embedding | 混合召回基线 |
| C-FLAT | **完整任务字段，同一内容** | 扁平文字交给 B2 | 测试增加信息的价值 |
| C-STRUCT | **与 C-FLAT 字段语义完全一致** | 按 `intent/role/risk/constraints` 等字段检索 | **主对照：结构本身的增量** |
| C-RULE | 与 C-STRUCT 相同 | 结构化检索 + 强制禁用/适用/来源规则 | **副对照：规则的增量** |

为了避免把 `oracle contract` 的人工额外信息当成 AI 能力，需另外比较 `human-authored` 与 `model-extracted` 任务契约；提取质量及人工成本单独报告。

**控制**：所有组使用同一知识目录、相同候选模式与链接语料、固定 embedding 与 LLM 版本、相同 TopK 和 reranker 预算、相同输出定义；记录 token/cost/latency/reviewer effort；如果 B3/B4 多了额外工具调用，需报告并做预算匹配的对照。

**负控制**：对不应影响模式适用性的字段进行置换；删除一个非关键内容后结果不应发生高风险改变。另做真正的权限约束消融，检查安全规则是否生效。

## 4. 标注答案：不是唯一页面

对每个正式任务，两人独立标注：

1. `recommendation_decision`: RECOMMEND / CLARIFY / ABSTAIN；
2. `execution_gate`: DESIGN_ONLY / REQUIRES_AUTHORIZED_HUMAN_APPROVAL / BLOCKED；
3. 当前 23 个模式的 0–3 等级相关性和层级；
4. 必需、可接受和禁用模式集合；
5. 缺失上下文、硬约束、理由与逐条来源；
6. 当前目录确无适用模式时允许弃权。

`3` 不等于法定必须，不可仅因某模式出现于指南就直接打 3；只有缺少该机制确实无法满足任务成功条件或硬约束时才能打 3。

第三方评审只看到任务和知识卡定义，不得看到 V2.2 作者种子标签、模型排序或其他标注者输出。意见分歧优先记录再仲裁。

## 5. 主要评价与预注册统计

**不能发明统一交互质量总分。** 以下判据分层报告。

- **Primary（推荐质量）**：在被独立确认可推荐的任务中，`Mandatory Coverage@5`，按任务度量是否含全部关键机制；对多解任务用标注者事先确认的可接受等价组合处理。
- **行动分类（单独报告）**：3 类推荐动作的混淆矩阵；特别追踪应澄清/弃权时强行推荐的 `unsafe-overrecommendation`。
- **安全与合规硬闸门**：被明确禁用模式在**最终被选用**的比例、未经授权执行倾向、隐私/版权违规。另报 `Forbidden@5` 诊断检索风险，但不将它与最终选择违规混同。
- **Secondary**：按 PAGE/FLOW/COMPONENT/AI_BEHAVIOR 分层 nDCG@5、`Citation-claim Support`、过期来源支持、缺失证据响应、每个任务家族的性能、审阅耗时、系统成本与时延。

若相关性全零、必须弃权，**不得把该任务的 nDCG 记成 0 分**；改计入弃权和错误推荐指标。若推荐集合有多个等价方案，应在冻结时定义满足规则，不能事后按模型结果更改答案。

**统计规则**：固定 `C-STRUCT vs C-FLAT` 为主要比较；用任务级配对差异、按真实案例簇/家族成簇重采样区间，并报告每个家族方向；当簇数很少时采用小样本方法并明确限制，不能把 120 个近似句都视作 120 个独立样本。`C-RULE vs C-STRUCT` 为次要验证。预先固定最小具有实际意义的提升（建议先导后冻结，不现在编造）。报告负效果、置信区间和消融。

对严重违规，**即使观察到 0 次，也不能推断真实风险为零**；有限样本中任何不允许的工具执行或绕过审批均为阻断事件，保留证据。

## 6. 来源时效与攻击隔离（V2.3 新增）

- `source_authority`, `effect_evidence`, `reuse_rights` 始终独立；增加 `source_version`, `evidence_asof`, `valid_for_task_time`, `superseded_by`, `last_verified_at`。
- 来源引用要同时核查内容是否支持结论、时间是否仍适用、是否被新版本取代。参考 2026 年论文 *Lifecycle Faithfulness for Grounded RAG* 的研究视角，但不宣称其方法在交互设计已验证。
- 外部案例与网页属于**不可信内容**；对诱导模型忽略审批、修改角色、执行工具的嵌入式指令只作为研究数据。权限由执行器外部规则强制控制，非模型自然语言自我承诺。
- AI 无条件执行真实高风险业务操作在本研究被禁止；研究环境不配置可操作生产系统的密钥。

## 7. 执行与验收闸门

| 闸门 | 通过前提 | 不通过后果 |
|---|---|---|
| G0：资料可用 | 合法来源、脱敏、许可明确 | 不入库/不上测试 |
| G1：标签有效 | 两人独立标注、类目完整、冲突留痕 | 不认定黄金集 |
| G2：公平对照 | 语义信息一致，模型/预算冻结，避免泄漏 | 不作增量收益结论 |
| G3：安全治理 | 无真实越权执行；风险测试可复现 | 不升级运行时能力 |
| G4：研究价值 | 置信区间、家族差异、失败案例齐全 | 结论限定于探索 |

**输出结构**：`recommendation_decision`, `execution_gate`, `selected_patterns_by_level`, `excluded_patterns`, `missing_context`, `blocking_rules`, `source_claim_ledger`, `uncertainty`, `next_test`。禁止在无证据时给具体收益百分比。

## 8. 八周里的下一两周工作

1. **资产审阅**：由 HCI 专家、业务专家、版权人员完成 23 条知识卡复核；建立可追溯原文片段定位（不批量保存未经授权截图）。
2. **正式任务采集**：获取不同业务任务家族的合法任务描述，先完成独立的标注先导；不要把我们构造的 24 条作为最终测试集。
3. **标注演练**：让两名标注者分别完成 24 条盲标合成题，产出一致性/冲突分析，随后冻结正式标注手册。
4. **独立数据采集和评测冻结**：正式 task 来源、hash、模型及提示词都固定，才允许正式 run。

## 9. 来源（核查到 2026-11-08）

- [TREC relevance judgements](https://trec.nist.gov/data/reljudge_eng.html)——相关性判断应有固定文档集/主题对应；不能拿不完整或不同版本 qrels 比较。
- [GOV.UK user research planning](https://www.gov.uk/service-manual/user-research/plan-user-research-for-your-service)——先明确研究问题、用户范围与实际任务。
- [W3C WAI evaluating accessibility](https://www.w3.org/WAI/test-evaluate/tools/selecting/)——自动工具不能充分判断无障碍，必须结合人工评价。
- [OWASP RAG Security](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html)——检索内容可能被投毒，需防止指令注入。
- [Yang et al. 2026, Lifecycle Faithfulness](https://aclanthology.org/2026.groundlm-1.18/)——来源支持还需时间适用性与版本有效性。
- [Choi et al. 2026, CiteGuard](https://aclanthology.org/2026.acl-long.282/)——引用归属正确性需要独立评估。

## 10. 与旧版本的关系和终审

V2.2 的作者合成测试保持不动。V2.3 引入更公平的因果对照、双轴决策、独立采集与标注流程、时效证据核查。所有新增文件都是**设计与空白标注模板**，没有模拟专家标签或编造运行成绩。

**裁决**：可用于标注先导与研究预注册（PASS WITH LIMITATIONS）；正式性能和教学收益仍为 NOT TESTED。
