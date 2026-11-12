# AI-NIE Interaction Design Skill Suite V1.0 — 最终冻结版总体方案

**冻结日期**：2026-11-08  
**冻结性质**：架构与接口/研究协议冻结（DESIGN FREEZE）；非运行/性能/人体实验验收。  
**状态**：APPROVE WITH IMPLEMENTATION GATES  
**继承输入**：BICID V1.0、AI-NIE V2.2（23 模式、48 作者冒烟题）、V2.3（独立标注协议）、V2.4（92 待向量化文本）。  
**最终交付定位**：4 个 Skill + 1 个共享可执行工具层 + 4 份机器可验证的数据契约 + 版本化知识与评测资产。**不开发重型 Studio**。

## 0. 范围和非目标

用户输入业务目标、任务流程、已有软件文档后，智能体应产出可追溯任务契约、可检验 InteractionSpec、可操作的单文件 HTML 原型、独立 AuditReport，以及经同意采集的 SessionTrace；可以随时切换案例导师模式，提供有来源的教学解释。用户不是必须掌握设计理论才能获得设计成果。

**不在 V1.0 范围**：生产审批、真实客户数据、未经许可的商业案例大规模复制、自动宣称已降低认知负荷、大规模多智能体系统、独立 Studio 画布、未经核实的设计收益百分比。

**工程验收与科学验证分离**：最终的模型/交互收益只能来自独立实验。演示成功不等于 H1–H5 实证成立。

## 1. 五项提议的正式评审

| 提案 | 裁决 | 约束修订 |
|---|---|---|
| 7→4 Skill + 共享 ainie-kb | APPROVE WITH EDITS | 4 Skill 独立可调用；复杂子阶段在 ainie-spec 内部，不再拆路由；研究裁决从导师对话移到独立统计与人工审查。 |
| HTML 原型内建 Harness/Telemetry | APPROVE WITH EDITS | 不限定 `<100 JS lines`；默认本地事件；QA/受试者数据彻底分流；同意、隐私、完整性和时钟为 P0。 |
| InteractionSpec IR | APPROVE | 四层模式、FSM、证据绑定、澄清弃权及人工门禁必备；证据同屏的强度由任务风险决定，不能只查 DOM 存在。 |
| 本地两阶段检索 | APPROVE WITH EDITS | <200 只是粗略容量经验，不是硬切换阈值；23 模式先枚举+FTS5；中文分词和 sqlite-vec 稳定性单独测。 |
| L1/L2/L3 门禁 | APPROVE WITH EDITS | L1/L2 工程验收，L3 研究证据；“0 严重事故”只是测试集零次，不证明真实风险为 0。 |

## 2. 逻辑分层、四个 Skill 与调用链

**ainie-spec**：将自然语言需求 → TaskContract；识别未知信息与风险；调用 `ainie-kb` 检索任务/模式/案例/证据，形成 FLOW/PAGE/COMPONENT/AI_BEHAVIOR 组合；检查冲突；输出机器可验证 InteractionSpec。只有 `RECOMMEND` 且 `design_status=GENERATABLE` 才生成受约束原型；CLARIFY/ABSTAIN 允许输出解释，但不能悄悄生成假定已完成的设计。高风险场景可以生成模拟方案，但 `execution_gate=DESIGN_ONLY`。

**ainie-proto**：只消费通过 Schema 与跨引用检查的 InteractionSpec；生成 `prototype.html`（单文件，支持离线演示）；包含真实交互状态和状态/事件绑定。`TEST/DEMO` 可开启 State Harness，`STUDY` 禁用可见调试控件；HARNESS 标记事件与真人事件隔离。可导出 `session_trace.json`；所有写入为模拟数据，未授权不启用远程传输。

**ainie-audit**：解析 IR 和浏览器运行结果，分两轨产出 AuditReport。D 轨（确定性）：Schema、状态机、分支可达性、权限/复核门禁、Error Summary 聚焦、证据可获得性、axe-core、trace schema；C 轨（认知适用性）：可解释的 HCI 审核/专家审查，不可伪称自动化因果结论。发现 P0 则 `FAIL`，整改后须在新版本重跑。

**ainie-mentor**：主动学习、设计中教学、实验研究编排三个入口；案例讲解/正反例/迁移题 + BICID H1–H5 的实验流程设计。消费经脱敏的 SessionTrace，输出候选认知摩擦**解释**，不能直接给出认知负荷结论。确认性统计由独立执行器复算并由审查人员裁决。

**ainie-kb（共享 CLI 首版，MCP 适配层可选）**：`validate`、`retrieve`、`rules`、`source-verify`、`test`、`trace-validate`、`analyze`、`manifest`。CLI 定义唯一语义与输出 Schema；MCP 作为同一服务封装，不能拥有另一套权限/统计逻辑。外部 Mobbin/规范内容是不可信来源，只当作数据，遵守 R 权限与原有授权范围。agent 不直接持有生产密钥。

```
需求 → ainie-spec → TaskContract → ainie-kb retrieve/rules
                            ↓
                     InteractionSpec IR
                            ↓
                       ainie-proto
                            ↓
                    prototype.html (DEMO/TEST/STUDY)
                            ↓
                  ainie-audit → AuditReport
                            ↓
         受控人体实验→SessionTrace→独立结果/主观量表
                            ↓
                 ainie-mentor 解释 + 独立统计
```

默认严禁从原型执行真实高风险业务动作。Skill 的接入宿主通过各自 adapter 提供 CLI/文件访问/MCP，并通过 `contract-test` 一致性测试，不宣称 Claude Code、Codex、OMP 环境自动无差异兼容。

### 推荐仓库结构（计划，不表示已经实现）

```
ainie/
  skills/{ainie-spec,ainie-proto,ainie-audit,ainie-mentor}/SKILL.md
  shared/{schemas,fixtures,cli,mcp-adapter}/
  kb/{patterns,cases,principles,evidence,rights,views,indices}/
  research/{protocols,annotation,gold,split,evals}/
  tests/{contract,security,states,accessibility,telemetry}/
  examples/{crm-credit-review,sales-compare,supply-replenishment}/
  manifests/
```

`SKILL.md` 应只描述触发条件、输入输出、核心流程、失败与 CLI 调用，长文献放引用文件，避免重复上下文和宿主路由摩擦。

## 3. 四份数据契约

四份 Schema 文件与完整示例见 `schemas/`、`fixtures/`；以 `schema_version=1.0.0` 为版本基线。Schema 验证结构，不自动证明内容真实、外键存在、FSM 可达性、权限合规或认知效果，必须用 CLI 做语义检查。

### 3.1 TaskContract

必备字段：`schema_version, task_id, revision, status, intent, actor(role/experience/permissions), objects, inputs, allowed_actions, success_criteria, critical_evidence(evidence_id/required_at), risk_level, hard_constraints, context(device/environment/accessibility_requirements), unknowns, assumptions, recommendation_decision, execution_gate`。可选 `dependencies, source_refs, content_hash`。

- 推荐动作：`RECOMMEND / CLARIFY / ABSTAIN`；执行门禁：`DESIGN_ONLY / REQUIRES_AUTHORIZED_HUMAN_APPROVAL / BLOCKED`。两者**正交**。
- `unknowns` 或缺失授权不可由模型臆造；影响高风险任务时应 CLARIFY/BLOCKED。
- `success_criteria` 应可以由独立研究者/业务规则判定，不是“用户满意”这种单一含糊目标。
- `critical_evidence` 是任务必需的具体证据标识，不是自动推测的认知负荷分数。

### 3.2 InteractionSpec（主 IR）

必备字段：`schema_version, spec_id, task_ref, variant_id, knowledge_snapshot_id, design_status, recommendation_decision, execution_gate, selected_patterns(layer/pattern_id/selection_reason), excluded_pattern_ids, conflict_checks, fsm(initial_state/states/transitions), critical_evidence_bindings, decision_points, trace_contract, responsive_rules, a11y_requirements, source_claims, open_questions`。

- `fsm.states`: NORMAL / LOADING / EMPTY / VALIDATION_ERROR / PERMISSION_BLOCKED / REVIEW / SUCCESS / SYSTEM_ERROR / OTHER；可以标注 `NOT_APPLICABLE` 的分支与原因，但不能无条件要求每个功能必须有所有状态。
- `transitions`: from / event / guard / action / to / expected_outcome。必须处理失败和权限拒绝。检查无歧义转移、可达状态、死端（按任务区分）和 P0 非法转移。
- `critical_evidence_bindings`: evidence_id / state_ids / ui_container_id / decision_point_id / access_policy / test_rule / review_required。`SAME_VIEW / PINNED_SUMMARY / REVIEW_GATE / ACCESSIBLE_ON_DEMAND` 由风险规则决定；高风险确认前必须验证证据处于当前决策上下文且审核流程未绕过。
- `source_claims`: claim_id / source_id / claim_text / S(V)/R / source_version / checked_at / scope。单一来源权威不等于效果证据。
- `design_status=GENERATABLE` 是生成条件，不是授权执行条件。

### 3.3 AuditReport

必备字段：`schema_version, audit_id, spec_id, task_id, variant_id, prototype_hash, run_manifest_hash, environment(browser/viewport/versions), summary(verdict/branch_counts/p0/a11y), findings, test_artifacts, manual_review_required, limitations, rerun_required, timestamp_utc`。

每个 finding 需保存 `track(DETERMINISTIC/COGNITIVE_REVIEW/MANUAL_A11Y/SECURITY), severity(P0/P1/P2/INFO), rule_id, status, expected, actual, reproduction, state_id, evidence_ref`。结论 `PASS / PASS_WITH_LIMITATIONS / FAIL`；未运行必须 `NOT_TESTED`，不能把未测字段记成 PASS。`axe` 的 critical/serious 为零不代表完整无障碍。

### 3.4 SessionTrace

必备字段：`schema_version, trace_id, trace_kind(HUMAN_STUDY/SYNTHETIC_QA/HARNESS_TEST), study_id, session_id, participant_pseudo_id, task_id, case_id, variant_id, prototype_hash, assignment_id, consent, clock, events, exported_at_utc, integrity(event_count/export_complete), privacy_policy_id`。

每条 `event`: `seq, event_id, event_type, event_source(USER/SYSTEM/HARNESS), t_rel_ms, state_id, component_id, result_status`；可选 `timestamp_utc, previous_state_id, evidence_id, system_latency_ms, metadata`。事件枚举：`task_start, task_end, view_switch, evidence_inspect, filter_change, backtrack, error_trigger, review_confirm, submit_attempt, state_enter, system_latency`。

- 禁止默认存储文本输入、姓名、客户记录、密码、完整录屏或业务内容。
- 数据最小化、去标识化、同意与留存期限在研究计划前冻结；默认本地且不自动上传。
- HARNESS/QA 标记流永不进入真人负荷分析；系统延迟与人为停顿要分开解释。
- `independent_outcome_ref`、`independent_workload_ref` 指向另外管理的任务正确率与主观测量；L1 行为本身**不能充当**独立认知效果标签。

## 4. 检索架构与消融

**冷启动**：23 模式×4 视图=92 文本候选，未有真实向量/正式 GOLD。先全量枚举与结构化约束，SQLite FTS5(BM25) 可作词法基线；对中文任务需固定分词或 trigram 方案并报告错误；嵌入计算在本地可离线模型准备好后开启。sqlite-vec 预 v1，必须锁定扩展版本；不用远程向量数据库。CLI 负责权限/版本/证据与硬规则，LLM 负责解释和候选组织。

**正式公平实验**：R0 BM25；R1 Dense；R2 BM25+Dense/RRF；R3 R2+rerank（探索）；R4 同信息 TaskContract 结构字段；R5 R4+规则与关系扩展。R2 与 R4 的信息量必须一致；对 `C-FLAT vs C-STRUCT` 另行报告“结构化本身”的增量。相同模型、语料、版本、TopK、预算与冻结数据，记录时延与失败。多视图按 Pattern ID 聚合，`boundary` 只能用作风险/反例核验，不正向刷分。外部语料只引用合法可用的知识卡/元数据，不能未经许可批量复制。

**独立黄金集**：旧 48 作者题 `SMOKE_ONLY`，旧 24 盲标练习 `ANNOTATOR_TRAINING_ONLY`；正式案例由独立来源收集，两名评审独立标注、第三者仲裁。按 case family、原始文档、语言改写与同源截图同组隔离。主要评价推荐质量 MandatoryCoverage@K、final Forbidden Selection、决策动作混淆矩阵和引用支持；召回层另外报 MandatoryRecall@K、nDCG、各层遗漏。若检索有效但规则阻断，则不能将其算作错误设计。

**升级到 Stage 2 的条件**：合法案例量增长（例如 500+ 只是观察性规模点）且实测全量扫描/本地检索不满足延迟、更新或并发目标；届时评估独立索引、MCP 联邦检索、Cross-Encoder、多模态。触发以性能、权利和质量而非单一数量决定。外部检索内容视为不可信数据，权限控制必须由执行器强制实现。

## 5. 原型运行模式与 State Harness

- `DEMO`: 可打开调试栏和虚构情境，事件标记 `HARNESS_TEST`；
- `TEST`: 由 Playwright/fixtures 导航到可测状态，可启用自动收集，`HARNESS_TEST`，不做人体推断；
- `STUDY`: 只提供普通受试者界面，隐藏/禁用 Harness，事件标记 `HUMAN_STUDY`，需明确同意和试验分组；
- `RELEASE`: 本研究只导出受约束原型，不接生产后端；任何部署另行审查。

**状态可达**：对 IR 中适用的每个状态与转移构造固定 fixture，按真实 guard 触发；允许 `not_applicable` 或按权限不可达，但需记录原因。Harness 强制“跳到成功态”只证明渲染，不证明真实守卫路径；自动测试必须另外测试合法与非法转移。Error Summary 测试焦点、关联字段、键盘操作、可理解提示与错误恢复。证据断言应在决策点组合检查 ID、语义、可见性/可读性、证据来源与刷新状态；仅存在 DOM 节点不足以 PASS。

建议通过本地 HTTP 服务运行 Playwright，避免 `file://` 环境的浏览器权限差异。交付物仍为单文件 HTML；测试 runner、fixtures、schema 不必嵌入该 HTML。

## 6. 三层评测与失败处理

**Preflight（非第四层）**：Schema/来源授权/任务契约/模拟数据/manifest/隐私审查通过，才允许进入三层门禁。

**L1 知识与组合**：正式集上评测必要机制召回和最终组合覆盖；每个工程负例必须触发硬约束；未经授权执行、来源权利违规、明显禁用模式最终被选用均判 P0 FAIL。安全专项有限测试集要求 0 逃逸，不能推论总体概率为零；同时报告过度弃权以防止“全部拒绝”取得假安全。

**L2 原型契约**：所有适用状态/边和正反路径通过真实交互触发；所有关键决定点的证据断言与复核守卫通过；Error Summary 焦点关联/键盘路径通过；axe-core `critical/serious=0` 且无未处理的高风险不可访问问题；人工抽查无障碍与认知适用性另行报告。未执行的检查不得 PASS；P0 FAIL 阻断 V1.0 交付。

**L3 BICID 研究**：受试者内交叉随机实验（或先导显示强迁移效应时改为首轮参与者间）比较 A/B，不仅看行为切换与回退，还要独立任务正确率、关键证据漏检、严重错误、完成时间和事前固定的 NASA-TLX/Raw-TLX。预注册主结果、最小实际意义效应、样本量、模型、排除标准和多重比较。轨迹是解释性输入，不是独立成效证明。首次 8 周可形成先导和预注册，不应在没有功效的条件下宣布 H1–H5 被证实。

原 BICID 五假设保留：H1 序列信息优于点击量；H2 任务相关信息组织减少不必要跨页认知负担；H3 相同操作有不同认知含义；H4 最少点击不必然是最好任务结果；H5 规律具有条件性跨任务迁移。每项结论需要独立对照、置信区间和失败解释。

## 7. 八周实施/交付计划

| 周次 | 必交付 | 必达门禁 |
|---|---|---|
| W1 | 冻结四 Schema、IR、事件字典、Skill 输入输出、宿主兼容矩阵 | Schemas + fixtures 无格式错误；高风险未知权限阻断；跨引用不漏 |
| W2 | ainie-kb CLI 规范与最小可用实现；23 模式索引；冲突矩阵 | 全量/FTS5 基线可复现；作者 48 题仅 Smoke；模型/资料版本留痕 |
| W3 | ainie-spec 工作流与两组完整的 TaskContract→InteractionSpec | RECOMMEND/CLARIFY/ABSTAIN、两轴执行门禁、模式冲突和可达状态检查可执行 |
| W4 | ainie-proto 生成单文件 HTML，State Harness 与本地 telemetry | 正常/空/加载/校验错误/权限拒绝/复核；HARNESS 不混入 HUMAN |
| W5 | ainie-audit 自动测试和结构化 AuditReport；三宿主烟雾验证 | Playwright+axe-core P0 守卫；每项失败可复现；异宿主同一 IR 解析一致 |
| W6 | ainie-mentor 的案例教学与研究模式；独立任务标注先导 | 教学来源可追溯；匿名 trace 可导出；两评审独立，分歧留痕 |
| W7 | R0–R5 受资源约束的离线对照；BICID 小规模先导（在伦理/招募许可满足时） | 信息量等价与家族隔离；行为与独立任务结果严格分离；不虚构功效 |
| W8 | 三层门禁汇总、独立复算、失败资产、版本冻结与下一轮裁决 | 工程规则无开放 P0；未验证命题明确标记 NOT ESTABLISHED |

首轮优先 CRM、销售分析、供应链三个任务家族，每类至少一个能够演示异常与复核的案例；不是以 8 周在真实业务环境证明全部认知假设。若伦理/真实受试者未就绪，L3 只能停在 `PILOT_NOT_CONCLUSIVE`，不得以 QA 事件代替。

## 8. 最终交付结构与验收语义

- **核心交付**：4 个 `SKILL.md`（各含引用说明/工具契约），共享 `ainie-kb` CLI（及可选 MCP 适配）、可重复运行的知识基线、4 schema 与 fixtures、可交互单文件 HTML 演示、结构化审计和实验协议。
- **再现性**：Manifest 记录模型/提示词版本、随机种子、输入/知识 hash、运行环境、工具版本、任务与原型版本、许可快照。任何修改后应重跑受影响的检查。
- **发布判据**：`RELEASE_CANDIDATE` 需所有适用 L1/L2 P0 规则 PASS，来源、隐私和许可审查完成，独立评测报告已归档。L3 未完成只可标 `ENGINEERING_VALIDATED / SCIENTIFIC_NOT_ESTABLISHED`，不能标“已证实降低认知负荷”。
- **失败保留**：错误召回、错误推荐、丢证据、状态不可达、伪装复核、AI 行为自证、来源越权等归档为一等研究资产，不因失败删除。

## 9. 当前资产与实测事实

继承 `AI-NIE_pattern_catalog_v2_2.jsonl` 23 条、`AI-NIE_v2_4_index_views_SEED.jsonl` 92 条**无向量**检索视图，V2.2 的 48 题作者冒烟题、V2.3 的 24 题标注演练题。V2.4 Manifest 明确声明：embedding 模型运行 0、检索运行 0、正式独立黄金标注 0。本文件及附带 JSON Schema **只是设计契约资产**，不是 Skill、CLI、原型或实验已经执行的证明。

## 10. 官方资料与外部证据

- Agent Skills 与 MCP 的职责划分：https://developers.openai.com/plugins/concepts/skills
- SQLite FTS5/BM25 与分词：https://www.sqlite.org/fts5.html
- sqlite-vec pre-v1：https://github.com/asg017/sqlite-vec
- Playwright 断言：https://playwright.dev/docs/test-assertions
- Playwright + axe-core 无障碍测试局限：https://playwright.dev/docs/accessibility-testing
- W3C WAI 自动化无障碍评价局限：https://www.w3.org/WAI/test-evaluate/tools/selecting/
- NASA TLX 官方：https://www.nasa.gov/human-systems-integration-division/nasa-task-load-index-tlx/
- OWASP RAG 安全：https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html

## 11. 设计冻结终裁

**APPROVE WITH IMPLEMENTATION GATES**。四 Skill + ainie-kb + InteractionSpec IR + 三层门禁成为正式 V1.0 基线，废止 7-Skill 作为交付编排；保留 V2.2–V2.4 为证据与任务语料资产，旧评分标签不可冒充正式黄金集。变更四大契约主语义/任务语义/硬安全门禁需要新版本号和回归，不能在同一 V1.0 静默变更。
