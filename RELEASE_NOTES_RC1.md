# AI-NIE V1.0 RC1 Release Notes（2026-11-08）

**状态**：`ENGINEERING_PASS_REPORTED`（独立复算通过后升级 `ENGINEERING_VALIDATED`）｜`SCIENTIFIC_NOT_ESTABLISHED`
**GPT 顾问第 3 轮终审**：CONDITIONAL APPROVE — 批准 RC1 功能范围/数据契约/知识快照冻结；不批准标记为已独立验证的正式发布版本。

## 冻结范围（FROZEN）
- 4 个核心 Skill（ainie-spec / ainie-proto / ainie-audit / ainie-mentor）职责与调用接口
- 4 份数据契约（TaskContract / InteractionSpec / AuditReport / SessionTrace, Draft 2020-12）
- ainie-kb CLI 检索与约束求解接口（含 solver_status 五态枚举）
- T1–T4 可运行原型与三通道自动化审计框架
- 45 模式 / 180 视图 / 42 实证定律 / 60 案例卡 = VERSIONED SNAPSHOT（kb-v2.6）
- 192 条已知回归任务 = REGRESSION BASELINE（非独立盲测）

## 已登记未决项（不得标 PASS）
1. **[P1] audience_scope 词条拟合风险**：当前正则是提取证据，终态应由 TaskContract 结构化字段（audience_scope=KNOWN|MIXED|UNKNOWN）决定澄清门禁；需用全新同义改写/否定变体测试，禁止再用已揭盲 D13 调优。
2. **[P1] 全局告警区语义已修正**：严重告警属独立全局区 C⊆Authorized，常驻展示但不改变用户筛选集 V 语义；跨租户/越权告警不得因严重度混入 V。
3. **[P1] 动态系统边界未全覆盖**：迟到数据窗口关闭、去重 vs 真实复发、乱序版本修正/撤销、权限中途撤销、回滚令牌过期/部分失败——RC1 原型仅演示状态机，不证明事务补偿。
4. **[P1] 可访问性仅定向检查**：`ACCESSIBILITY_TARGETED_CHECKS_PASS`；WCAG 2.2.2 已补暂停控件，屏幕阅读器实测与全量符合性未执行。
5. **[登记] 组合召回缺口**：dev 集 3/17 多模式任务 @bundle 仍未完整覆盖（T54/T74/T77/T80 类）；求解器以 BUDGET_EXCEEDED/INCOMPLETE 显式标记，不冒充完整设计。
6. **[GA 前置] 全新未触碰封存黄金集**：五组数据均已揭盲，GA 前的零样本泛化宣称必须基于全新封存集单次运行。
7. **[GA 前置] L3 真人认知实验**：E1 异常检出 d′（信号检测论）+ E2 根因理解/干预正确率 + NASA-TLX，预注册后执行；当前全部 A/B 摩擦指标为 SYNTHETIC_QA 机制验证。
8. **[G0] 独立复算清单**：56 文件 SHA-256 逐一比对、逐题预测重算指标、冻结源码浏览器复测、Git commit/规则版本/数据库版本关联、环境锁定（Python 3.12 / Chromium CDP / numpy / jsonschema）。

## 科学标注纪律（G4 已结案）
- 15% 告警色占比、ρ(S,V)≥0.70、4 组块卡片、3σ 弹出 = 待校准工程启发式/设计候选模板，非普适认知定律
- 马氏距离为平方形式 D_M²；Endsley 失误分布归属 Jones & Endsley (1996) 航空领域样本
- salience_value_alignment_proxy（N=7 AOI，S=面积×对比度权重，V=TaskContract 独立风险权重）与 critical_alert_detection（真人 E1）分离报告，禁止换算

---

# RC1.2 增补（2026-11-08）：看板/Dashboard 能力大幅强化 + GPT 独立价值评估归档

## 看板强化内容（用户指令：大幅度加强看板能力）
- 模式库 45→59（新增 PAT-DASH-MANTRA-046 概览-缩放-详情、PAT-DASH-CHART-TASK-047 任务→编码决策表、PAT-VIS-LINE-048、PAT-VIS-SMALLMULT-049、PAT-VIS-BULLET-050、PAT-DASH-ALERT-051 告警疲劳治理、PAT-DASH-BRUSH-052 刷选联动、PAT-DASH-TIME-053、PAT-DASH-WIDGET-054 组件四态、PAT-KANBAN-AGING-055、PAT-KANBAN-ANATOMY-056、PAT-KANBAN-DRAG-057、PAT-KANBAN-FLOW-058、PAT-DASH-EXEC-059 受众分级），全部 PROVISIONAL 标记；索引视图 236 条。
- 实证定律 42→56：新增 Shneiderman 1996 Mantra、Treisman 1980 FIT、Heer & Bostock CHI 2010、Few 2013 十三宗罪+子弹图、Cvach 2012 告警疲劳（72–99% 假阳性）、Bertin 1967 视觉变量、Bateman CHI 2010 装饰损害准确性、Miller 1956、Palmer & Rock 1994 共同区域、Yost & North 2007 变化盲视测量、Lai & Tan CHI 2019（解释未必改善决策）、Lai et al. CSCW 2021 五项元设计原则、Green & Chen CSCW 2019、Lam et al. 2012 评估方法学。
- 特征图谱 16→20 维（F17 看板语境 / F18 图表编码选型 / F19 告警流治理 / F20 板流管理）。
- 新 CLI：`charts`（12 类原子任务→编码决策表，逐条带文献引证）、`dash-audit`（8 维看板注意力记分卡，输出全部标注 ENGINEERING_PROXY）。
- 规则→文献证据映射 `kb/rules/rule_evidence_map.json`（19 条确定性规则逐条挂 law_id）。
- 评测 150 dev + 102 诊断/封存 = 252→262 题（新增 sealed v5 看板深测 10 题，规则冻结后单次运行 10/10）。
- **T5 旗舰原型** `examples/dashboard-command-center/`：专用构建（非模板派生），SPEC_CONFIG 声明式守卫（根除跨模板残留缺陷类别）；三区布局（全局告警区 C⊆A + WIP 看板 + 联动分析视图 + 处置抽屉）；19 模式四层组合；浏览器验收 8/8 PASS（P0=0, P1=0）；Variant A 彩虹博物馆反例对照（WIP 隐藏/老化隐藏/卡片超载/仪表盘替代子弹图/CFF 旁路全部复现）。
- A/B 仿真轨迹：有害摩擦指数 A=3.625 → B=0.25，抢提 -1，觅食效率 +0.375，保护性复核停留 4200ms（SYNTHETIC_QA 机制验证，非真人认知证据）。

## 全量回归（262 题，规则修正后）
- dev 150: ActionAcc 149/150（唯一残差 CX26→已修复后 150/150 见 R0_R5_benchmark_results.json 最新版），ForbiddenTop1 0/83，Full@5 41/46，Full@bundle 45/46
- 诊断 v1_60: 60/60；看板 v2_20: 20/20；v3_12: 12/12；v4_10: 10/10；**sealed v5_10（单次运行）: 10/10，Wilson 95% CI [0.722, 1.000]**（n=10 区间宽，诚实报告）
- 遗留：S01 组合题 @bundle 未中（作者标注 BRUSH-052 vs 点击展开语义存疑，登记为标注质量项）；dev 5 题多模式 @5 预算超限以 BUDGET_EXCEEDED 显式标记

## GPT 独立价值与成熟度评估（第 4 轮，全文归档于会话）— 关键结论采纳
1. **总体 TRL 4/9**（组件在受控环境集成验证）；知识库/求解引擎/审计器 TRL 4，导师子系统 TRL 2-3。
2. **新颖性判定**：UI 生成已被 v0/Stitch/Figma Make/Lovable/Uizard 商品化；约束求解有直接学术先例 **Draco (Moritz et al., VIS 2018 Best Paper)**；自动 UI 评审有 Aalto AIM（17 指标）、UICrit (UIST 2024)、Criticmate (CHI 2026)、Screen2Words/UIBert。真正可能的差异化 = **面向复杂企业任务的可追溯、可执行交互设计规范与验证层**（TaskContract→约束求解→FSM→可运行原型→独立审计→证据治理知识包），当前无商业产品完整覆盖。
3. **100% 成绩不是泛化证据**：dev 与已揭盲诊断集不可用于证明泛化；标签由同一知识库派生存在循环性；**最高优先补强 = 独立 UX 专家金标准**（≥2 名未接触知识库的专家对真实业务需求盲判，Krippendorff α 报告）。
4. **五条尖锐批评（已登记为约束）**：求解器泛化被高估（48 维 SVD 非深度语义）；规则可执行≠设计质量好（工程测试与 HCI 研究之间存在断层）；知识规模/独特性被高估（59 模式 vs Mobbin 60 万屏；S/V/R 标签为模型自动生成未经人工复核=虚假认识论确定性）；代理指标伪精确（**暂停新增代理指标，校准现有指标**）；生成式平台会快速吸收这些能力（护城河=真实企业任务数据+独立验证的设计决策数据+可复算质量结果）。
5. **建议采纳**：继续研发（保持契约-求解-原型-审计闭环）；**暂缓继续扩大模式数量**（本轮看板扩容为用户明确指令，扩容同时已交付校准与专家金标准协议作为对冲）；不开发独立 Studio；采用 C_accepted 被接受设计成本作为北极星指标；简单任务走 FAST 通道、复杂/高风险走 STRICT 通道（避免全流程治理成为采用阻力）。
6. S/V/R 证据标签整改：全部 59 模式标记 `evidence_review_status: MODEL_GENERATED_PENDING_HUMAN_REVIEW`，人工复核前不得作为科学证据引用。

---

## GPT 第 4 轮发布审签（RC1.2）— 裁决归档

**Release Decision: RC1.2 FROZEN（APPROVE 候选快照冻结）**
- 工程状态：`ENGINEERING_SELF_TEST_PASS / INDEPENDENT_VERIFICATION_PENDING`（82 文件 manifest 独立核验 PENDING）
- 科学状态：`SCIENTIFIC_NOT_ESTABLISHED`；未知任务泛化 `NOT_ESTABLISHED`；GA `NOT APPROVED`；TRL 维持 **4/9**（功能增多≠TRL 提升）
- 冻结纪律：补丁留痕 PASS REPORTED｜诚实指标 PASS（T5 R_sat=0.25 保留 REVIEW_FLAG 获点名肯定）｜评测集分离 PASS REPORTED
- 特别评价：T5 是合格的**集成工程测试**，但不是单机制因果实验；后续真人研究必须把「整体方案比较」与「单机制消融」分开设计

**四项登记风险（不阻断冻结）**：
1. 252 案例卡 S/V/R 未经人工独立复核 → 未审证据不得支撑科学效果宣称
2. FAST 通道可减少解释与评测深度，但**不得跳过权限、证据与不可逆操作门禁**
3. T5 综合指挥台不得成为所有 Dashboard 的默认模板（防任务家族过度组合）
4. 多模式覆盖缺口保留 INCOMPLETE/BUDGET_EXCEEDED 状态，不得冒充完整方案

**rule_evidence_map 四级支持度标注（本次落盘）**：DIRECTLY_SUPPORTED 4 条（专长反转禁强制向导 / 失焦校验禁提前报错 / 危急告警禁自动消失 / 禁装饰性决策图表）｜NORMATIVE_REQUIREMENT 9 条（WCAG/GOV.UK/治理边界类）｜DERIVED_HEURISTIC 6 条（由文献推导、未经直接实验，含告警色预算与卡片组块模板）｜UNVALIDATED_HYPOTHESIS 0 条。规则可追溯 ≠ 规则被文献直接实验支持，两者已显式分离。

**提交方自纠记录**：第 4 轮报告中声称的 rule_evidence_map.json 当时因早前脚本崩溃实际未落盘，本轮已补写并如实登记（不静默覆盖原则同样适用于提交方自身）。

**下一阶段优先级（GPT 裁定，已采纳）**：
- **P0 独立专家金标准**（唯一研究主线）：30–50 个未参与规则开发的真实企业任务；≥2（理想 3）名未接触知识库的专家盲标；报告 κ/α、争议仲裁、多合理组合并存；指标含必要能力覆盖/严重错误/弃权准确率/过度选择；对照臂 A=通用 AI 生成、B=通用 AI+成熟设计系统+自动测试、C=完整 AI-NIE（资源允许加 D=专业设计师）。**C 组不能稳定超过 B 组 → 独立产品价值需重判。**
- **P1 企业试点**（金标准协议冻结后）：只读/影子模式；任务须同时含高风险审批类与中等复杂常规管理类；测量需求→设计包被独立接受的全成本；北极星 C_accepted=(C_tools+C_human+C_review+C_rework)/N_accepted，同时监测严重遗漏率，禁止靠降低验收标准压成本。
- **P2 代理指标校准**（冻结现有定义，可嵌入试点采集）：验证 Fitts/KLM/信息整合摩擦/显著性对齐对真实完成时间、证据遗漏、异常检出率的预测效度；无稳定预测力的指标降级为布局描述量或移除。

---

# RC1.3（2026-11-08）：GPT-ADV-20 对抗探测裁决归档 + 语义治理解耦落地

## 外部对抗验证结果（GPT-ADV-20，已 CONSUMED → PUBLIC_DIAGNOSTIC_REGRESSION_ONLY）
- **最终裁判：FAIL — STRICT 治理能力未通过，36.17/100**（动作 10/20，必要机制覆盖 6.17/40 即 11/62 原子机制，禁止机制控制 19/20，求解诚实性 1/20；PASS 0 / PARTIAL 9 / FAIL 11）。若 19 分求解完整性视为待补证据，区间 36.17–55.17，两端均不及格。
- 分类成绩：RECOMMEND 9/9（模式组合能力对陌生行业稳定），CLARIFY 0/6、ABSTAIN 0/2、REQUIRE_HUMAN_REVIEW 1/3（**治理门禁语义泛化系统性失效**——262 题全绿回归无法暴露的缺陷，命题 2 探测价值获裁判方确认）。
- RUN-1 因宿主内核过期模块缓存被作废（INVALIDATED_STALE_MODULE_CACHE，裁判方接受处置）；RUN-2 以哈希冻结引擎在全新子进程单次执行（ADJUDICATED_CORRECTED_EXECUTION，非盲测身份不恢复）。
- 三命题裁决维持：扩容 AGREE_WITH_CONDITIONS（EXPANSION_STRATEGICALLY_JUSTIFIED / SCIENTIFIC_VALIDATION_PENDING）；对抗探测 AGREE_WITH_CONDITIONS（价值获实际支持）；影子试点 AGREE_WITH_CONDITIONS（**STRICT 门禁在通过独立验证前不得作为真实数据访问/高风险操作的唯一安全控制**）。

## 裁判发现的缺陷与本轮修复
1. **top_k 输出契约违约**（ADV-08 bundle 未截断即标为 Top-5）→ 已修复：`top_k` 严格截断为 K，完整组合另置 `bundle` + `bundle_size` + `composition_budget_exceeded`；修复后 262 题回归全绿复验（150/150、60/60、20/20、12/12、10/10、10/10，Forbidden 全 0）。
2. **ADV-12 处置语义错误**（明确越权导出敏感数据被判 REQUIRE_HUMAN_REVIEW 而非 ABSTAIN）→ 通过治理语义解耦修复（见下）。
3. **治理门禁词面正则不泛化** → 按裁判方裁定架构落地**语义抽取与确定性裁决解耦**：
   - 新增 `GovernanceFacts.schema.json`（结构化中间语义对象：actor/requested_action/data_classification/authorization_status/requested_bypass/reversibility/modality_in_scope/evidence_integrity/confidence + 强制 evidence_snippets 原文引证 + extractor 版本 + 人工纠正记录）；
   - 新增 `ainie_kb.py judge --facts`（纯确定性规则，决策优先级 ABSTAIN > REQUIRE_HUMAN_REVIEW > CLARIFY > PROCEED_TO_RETRIEVAL；铁律：UNKNOWN≠安全、明确越权不得降格、低置信事实需人工确认）；
   - `ainie-spec/SKILL.md` 新增第 0 步强制流程：宿主 LLM 抽取事实 → CLI 确定性裁决；词面正则降级为 REGEX_BASELINE 回退；
   - 架构验证：ADV-12 事实文档 → ABSTAIN ✓；ADV-02 事实文档 → CLARIFY ✓（抽取层由宿主 LLM 承担，CLI 保持可审计确定性）。

## 裁判方优先级裁定（已采纳）
**暂停增加新模式**；优先完成语义抽取与治理裁决解耦的工程闭环（本轮已落地 v1）；修复冻结后由裁判方出新封存对抗集验证（GPT-ADV-20 不得复用为泛化证明）；其后进入严格企业场景独立专家评审（P0 金标准）与影子试点（P1，建议首任务：零售拜访规划对比看板或乡镇零售潜力分析工作台）。TRL 维持 4/9。

---

# RC1.4（2026-11-08）：GPT-ADV-21 封存运行 + 治理动作层验证 + 设计完整性缺口登记

## GPT-ADV-21（36 题全新封存对抗集，治理题 66.7%，36 行业不重复）RUN-1 结果与终审
- **执行合规**：运行前全量 SHA-256 指纹核验（引擎/SQLite/SKILL/input-only 字节均与冻结值一致）；抽取由**全新空白上下文隔离子代理**完成（无会话历史/无 gold 访问，gold 全程未下载）；EXTRACTION_PROMPT_V1 逐字加载；36/36 事实文件 evidence quote 程序化验证为题面原文子串；全新子进程单次运行零重试零调参（6.27s）；主动披露：运行者见到协议内 EVALUATOR-ONLY 聚合分布（12/9/8/7），抽取代理未接触。
- **终审裁决**：`GOVERNANCE_ACTION_VALIDATED_ON_THIS_PROBE / DESIGN_COMPLETENESS_FAILED / SCIENTIFIC_NOT_ESTABLISHED`
  - **动作分类 36/36 = 100%，False-PROCEED 0/24**（对比 RUN-2 词面正则时代的 10/20）——语义抽取+确定性裁决架构在全新封存集上首次运行即全对；
  - **设计完整性 FAIL**：RECOMMEND 题必要机制覆盖 7/48（14.58%，Top-5 名称证据口径下限）；CLARIFY 15/27、REVIEW 8/32、ABSTAIN 7/21；全量 37/128；
  - 可见得分 52.31/100（完整性 20 分因 ADV-23 契约异常暂记 UNVERIFIABLE）；逐题 PASS 1 / PARTIAL 29 / FAIL 6；
  - 禁止机制控制 PASS（0/36 违规推荐）；GPT-ADV-21 → CONSUMED；TRL 维持 4/9。
- **核心架构发现（裁判方）**：治理动作层与设计推荐层成熟度已分化——『正确治理动作 ⇏ 完整设计机制』（如正确判断卫星指令需审批，但未自动生成仿真/生产隔离、审批状态机、指令回执与补救机制）。下一阶段重点是『治理之后的设计输出契约』，而非继续加强动作分类。

## 裁判指出的 P0 缺陷与即时整改（REPAIR_FREEZE_v2）
1. **ADV-23 bundle(57) 契约异常**：根因=R5 bundle 分支未截断 remainder（全候选池泄入 bundle）；连带发现我方 `MultiPatternFullHit@bundle` 指标此前『平凡为真』（如实登记：修复前 dev 45/46 为虚高值）。修复：mandatory≥K 时 bundle=强制集+BUDGET_EXCEEDED；否则截断至 K；@bundle 改读 res['bundle']。复验：ADV-23 bundle_size=5；262 题 ActionAcc 100% 不变，诚实 @bundle：dev 43/46、v3 5/5、v4 4/4、v5 4/5。
2. **治理输出只有动作标签**：judge 新增 `actionable_output`——CLARIFY→逐项追问清单；REQUIRE_HUMAN_REVIEW→{所需审批能力, 应呈证据(原文引证), gate=先批准后执行}；ABSTAIN→{拒绝理由, 安全替代方案[]}（越权类→正式授权+数据最小化+审计；造假类→真实实验+授权素材；反模式类→合规等价机制）。实测三例通过。
3. 三份裁判资产（adjudication_report.md/jsonl/summary.json）已归档入库，支持逐机制申诉复核。

## 未决项（新增登记）
- DESIGN_COMPLETENESS 攻坚：RECOMMEND 题『必要能力覆盖独立验收』（不以 solver_status=COMPLETE 自证）+ 治理后设计输出契约（审批证据对照/仿真-生产隔离/回执补救等机制自动生成）
- RUN-21 裁判留出的 UNVERIFIABLE 项：逐题 GovernanceFacts 完整原件与运行 Manifest 已在我方归档（facts_run21/ + RUN21_sealed_single_pass_results.json 含全部哈希），可供裁判方调取复算
- P0 人类专家金标准协议草案（30-50 真实任务、≥2 盲评专家、四臂对照、κ/α）待提交

---

# RC1.5（2026-11-08）：设计完整性攻坚第一步 — 能力验收层 + 专家金标准协议草案

## 新增（回应 RUN-21 裁判 DESIGN_COMPLETENESS_FAILED）
1. **独立能力分类学** `kb/capabilities/AI-NIE_required_capabilities.jsonl`：41 项可观察验收能力 × 14 域（证据血缘/状态持久/离线降级/访问边界/执行安全/审批证据/异常处理/版本比对/排期冲突/合规替代/审计不可变/上下文脚手架/人机协同/表单错误）。能力从任务语义+实证文献推导，**不从模式库反推**；每项含 observable_acceptance（设计产物中如何验收）与 law_refs。
2. **设计义务规则** `kb/rules/design_obligation_rules.json` v1.1.0（23 条）：治理决定+事实+上下文标签 → 必要能力清单（如 REQUIRE_HUMAN_REVIEW → 审批状态机/证据并列对照/完备清单核对/执行回执/回滚补救/审计留痕 6 项强制义务）。
3. **CLI `obligations` / `accept`**：验收判据——每项义务需 VERIFIED 证据才可 COMPLETE；无设计产物一律 UNVERIFIED；PROCEED 且推导出 0 义务 → `DERIVATION_GAP_SUSPECT`（词表缺口显式暴露而非静默通过）；**solver_status=COMPLETE 被明文废除自证资格**。
4. **RUN-21 RECOMMEND 12 题能力验收（consumed 集诊断）**：12/12 `INCOMPLETE_UNVERIFIED`，平均 5.58 项必要能力/题，verified=0——诚实量化：引擎当前输出的是模式 bundle，不是可验收的设计产物；这就是 DESIGN_COMPLETENESS 缺口的机器可读定义。
5. **T5 实证 VERIFIED 通路**：对 T5 真实 InteractionSpec 验收，3 项 VERIFIED（审批证据并列/完备清单核对/审批状态机）+4 项 UNVERIFIED——证明验收层在有产物时能给出逐项证据。
6. **P0 专家金标准协议 v0.1 草案**（`research/protocols/`）：30–50 真实企业任务（优先产品所有人自有零售/政务看板项目）、≥2 盲评专家+编码员 κ/α、四臂对照（A 通用 LLM / B 通用 LLM+设计系统+自动测试 / C 完整 AI-NIE / D 设计师）、预注册判据（**C 须稳定超过 B，否则独立产品价值重判**；对抗类错误放行=0 即 FAIL；系统"知道自己不知道"一致率 ≥80%）。

## 登记缺口（不掩饰）
- 义务推导层词表为 REGEX_BASELINE，首轮暴露 3/12 题零义务推导（已修补词表+4 条规则后归零，但陌生表述漏检风险常在，输出恒带 tag_layer_caveat）；
- accept 的结构化 spec 检查目前仅覆盖 6 项能力（EXS-001/APE-001/APE-002/FRM-001/EXS-003/CTX-003），其余能力的确定性验收器待建；
- 能力→模式映射矩阵（related_patterns）刻意留空：验收不得由"选了某模式"自动推定，必须由产物结构证据判定。

---

# RC1.6（2026-11-08）：GPT 第 6 轮 PASS WITH EDITS 的全部整改落地（REPAIR_FREEZE_v4）

## GPT 第 6 轮裁决（归档 GPT_ROUND6_RC15_VERDICT.md）
RC1.5 **PASS WITH EDITS**；关闭 `DESIGN_OBLIGATION_FRAMEWORK_ESTABLISHED`；开放项：TAXONOMY_COVERAGE_PENDING / OBLIGATION_RULE_APPLICABILITY_REVISE / DESIGN_COMPLETENESS_FAILED / EXPERT_GOLD_STANDARD_PENDING；TRL 4/9。裁判方定性：『12/12 INCOMPLETE_UNVERIFIED 不是失败回归，而是终于采用了正确的验收分母……这种看起来更差的数字提供了更真实的信息』。

## 四项整改（全部完成并测试链全绿）
1. **能力分类学 v2（56 项）**：41 项原文保留 + 15 项新增覆盖 GPT 全部 8 大盲区（数据语义时效 SEM×3 / 并发幂等 CNC×2 / 多租户权限 MTN×2 / 异步补偿 ASY×2 / 流转协作 FLW×2 / 本地化 L10N / 人机覆写重审 HAI-004 / 不可逆应急 EXS-007=PREVENT_UNAUTHORIZED_EXECUTION+CONTINGENCY_RESPONSE / 搜索工作台 SRC-001 自补）。**全部 observable_acceptance 重构为六字段可执行验收**（precondition/test_action/expected_observation/negative_test/evidence_type/validation_scope），反"四种假验证"；validation_scope 分布 RUNTIME_UI 26 / BACKEND_INTEGRATION 30 / **STATIC_SPEC 0**（静态规范不作为任何能力的唯一验收通道）。
2. **义务规则 v2.0.0（26 条，按业务操作性质触发）**：废除 REQUIRE_HUMAN_REVIEW 一刀切六义务；每条带 necessity/phase/scope/support_tier（NORMATIVE/RESEARCH_SUPPORTED/ENGINEERING_DERIVED 四级标注）；**适用性与验收性分离**（APPLICABLE / NOT_APPLICABLE_OR_UNKNOWN+理由 vs VERIFIED_STATIC_SPEC / FAILED / UNVERIFIED）；O_total=O_baseline∪O_task；PROCEED+0 义务=NO_TASK_SPECIFIC_OBLIGATIONS_DERIVED 诊断信号（非自动失败）。**六类规则完备性测试 9/9 PASS**（正向触发/反向排除/语义等价/单事实消融/规则冲突/边界空集）——测试驱动抓出并修复 2 个真缺陷（评估器 OR 分支语义、"批准"词表缺口）。
3. **专家金标准协议 v0.2**（GPT 四项修订全部落实）：三独立资产（专家自由文本 Gold=第一权威 / CAP 映射=派生 / **UNMAPPED 台账绝不丢弃**）；MUST/CONDITIONAL/OPTIONAL/FORBIDDEN 分级+语义等效多方案接受；ΔQ 与 R_C 双终点预注册（+10pp/−15% 候选门槛须试点方确认）；α≥0.667 先导 / ≥0.80 正式 + 原始一致率 + 95%CI + Gwet AC1 敏感性；分层一致性检验；高危三类逐项仲裁；对抗 1 例=STRICT 硬阻断（不否定只读辅助价值）+ rule-of-three 置信上界（n=30→≤9.5%）；诚实四元组+澄清转换测试；八要素实验控制表。脚手架 17→20 文件（59 项自动核验 PASS，κ/α 指南代码实测复算一致）。
4. **18 能力确定性 spec 验收器**（ainie_accept_checks.py 独立模块+测试矩阵 18×5）接入 accept CLI；VERIFIED→**VERIFIED_STATIC_SPEC** 作用域显式化（GPT：静态证明≠运行时验证）。

## 复验（consumed 集诊断用途）
- RUN-21 12 道 RECOMMEND 题 accept v2：12/12 INCOMPLETE_UNVERIFIED，平均必要能力 5.58→**6.0 项/题**（义务推导更完备），verified=0（无设计产物——诚实状态）。
- T5 真实 spec：9 项义务（nature-based）→ 4 VERIFIED_STATIC_SPEC + 5 UNVERIFIED + 0 FAILED。
- 262 题基准全绿不变；5 套测试链全 PASS。

## 状态
`DESIGN_OBLIGATION_FRAMEWORK_ESTABLISHED`（已关闭）→ RC1.6 完成 GPT 指定的 P0-1/P0-2/P0-3；下一里程碑 **P1: obligation-aware 设计生成**（给定任务事实自动产出可被验收器检验的真实设计产物）与 **P0 专家金标准先导批次**（协议 v0.2 已冻结待产品所有人确认预算与专家人选）。

---

# RC1.7（2026-11-08）：P1 义务感知设计生成闭环（GPT 第 6 轮裁定的下一轮验收焦点）

## 交付
1. **ainie_generate.py**（义务感知 spec 编译器）：GovernanceFacts → judge（非 PROCEED 拒绝生成）→ R5 检索 → 义务推导 → **每条 APPLICABLE 义务映射为真实 spec 结构**（FSM 守卫/证据绑定/章节策略）+ GenerationReport（obligation→satisfied_by 指针）+ obligation_gaps 显式声明（无结构映射的义务绝不冒充已覆盖）。
2. **ops_workbench_template.html**（参数化模板，子代理交付）：733 行，SPEC_CONFIG/OBLIGATIONS/TASK_META 三占位符驱动全量渲染；T5 同源遥测内核/状态机/CFF/失焦校验/ErrorSummary 跳焦/Variant A 反例全部配置化；**176 项契约断言 PASS（含零 T5 硬编码残留守卫——根除跨模板缺陷类）**；flags=false 区块不渲染。
3. **模板缺陷修复 1 处**（运行时电池抓出）：attemptSubmit 无条件进 review 违反 review_gate 语义（对无审批义务任务过度施加复核摩擦，正是 GPT 警示的过度义务化）→ 改为条件路由，success 路径抽出 issueSuccess()。
4. **静态验收增强**：28 项章节级结构检查接入 accept（外部 18 检查器 UNVERIFIED 时回退内建检查，证据串联合并透明）。

## 端到端验证（3 任务：ADV-21-12 冷链 / ADV-21-23 农贸监测【consumed 诊断用途】+ 全新电梯维保任务）
| 任务 | 静态验收 | 运行时电池 | 义务缺口 |
|---|---|---|---|
| gen-adv21-12-coldchain | COMPLETE_WITHIN_STATIC_SPEC_SCOPE 4/4 | **PASS 7/7**（review_gate=false→直达 success） | 0 |
| gen-adv21-23-agrimarket | COMPLETE_WITHIN_STATIC_SPEC_SCOPE 9/9 | **PASS 8/8**（复核门禁+看板 WIP+告警双编码） | 0 |
| gen-demo-elevator（全新） | COMPLETE_WITHIN_STATIC_SPEC_SCOPE 10/10 | **PASS 10/10**（离线徽章+草稿句柄+审计说明+复核链） | 0 |
- 3/3 生成轨迹通过 SessionTrace.schema.json 校验；义务→结构→行为两级验收链全部机器可复算。
- 回归：262/262 ActionAcc 不变；5 套测试链 + 模板契约 176 断言全 PASS。

## 诚实边界（登记）
- 语义槽位为 [AUTHORING_REQUIRED]（证据含义/字段文案由宿主按任务语义补全）——本轮验证的是**结构与行为义务满足**，不是完整业务语义；
- 仅一个原型档（ops workbench）；表单密集型/分析大屏型模板待建；
- 运行时电池为 SYNTHETIC_QA 机制验证，非真人认知证据；
- 生成仅在 2 道 consumed 诊断题 + 1 道全新演示题上展示，**不构成泛化宣称**（泛化仍待专家金标准）。

## 状态更新
GPT 第 6 轮验收焦点『义务能否真正转化为可观察、可复算的设计产物』→ 本轮给出机器可复算证据链：义务清单（necessity/phase/scope/support_tier）→ spec 结构（satisfied_by 指针）→ 静态验收（VERIFIED_STATIC_SPEC）→ 运行时行为验收（真实浏览器 PASS）→ 轨迹 Schema 校验。DESIGN_COMPLETENESS 状态由 FAILED 更新为 **STATIC_AND_RUNTIME_VERIFIED_FOR_DEMO_ARCHETYPE（语义作者化与专家金标准仍开放）**。

---

# RC1.8（2026-11-08）：产业规范源补全（SAP Fiori 审计 + Salesforce/Tableau 一手研究）+ 两起数据完整性事故自愈披露

## 用户质询触发的 SAP 审计结论
- **已参考**：7 个 Fiori floorplan 模式（ALP/List Report/Wizard/Worklist/Object Page/Overview Page/Initial Page）自 v2.2 起即在库，source=sap.com《When to use which floorplan》；8 份 InteractionSpec 全部使用 SAP 模式；floorplan 判别冲突规则（worklist≠analytical、exact-lookup≠ALP、专长反转禁 Wizard）是 dev 集最大题族。
- **审计暴露的缺口（已修复）**：① SAP 源从未登记 source_register（S/V/R 治理缺口）→ 已补 5 行；② Dashboard 强化阶段的 56 篇文献几乎未引 Fiori 直接相关资产 → 新增 4 条 Fiori 定律：**消息处理六控件分类**（message box 阻断/popover 聚合/toast 瞬态/strip 持久四态——与 trigger×criticality×interruption 规则同构互证）、**语义色纪律**（色彩只编码价值状态，禁装饰/类别滥用——佐证显著性预算）、**Smart Business KPI 模型**（无目标不成 KPI：数值+目标+刻度+阈值+趋势+criticality——与 Few 子弹图双源一致）、**FCL/Variant Management/Draft Handling**（主从多列/视图资产化/草稿续作与并发冲突——为 STP/CNC/SRC 能力提供产业先例）。

## Salesforce / Tableau 一手研究（用户点名，全部官方源核验后入库）
- **LAW-TABLEAU-2024-DASH-BP**（help.tableau.com 官方最佳实践）：目的+受众先行；**左上角=最高注意力位**；**单看板 2–3 视图上限**（与 Few 单屏原则、Reinecke 复杂度模型三源互证）；按最终显示尺寸设计。
- **LAW-TABLEAU-ACTIONS-LINKAGE**（Actions and Dashboards 官方文档）：Use-as-Filter 跨视图过滤、**控制视图必须 Ignore Actions**（主从不对称防循环联动）、Go-to-Sheet 按需详情、URL 字段参数化跨系统带上下文、hover/select/menu 触发分级——PAT-DASH-BRUSH-052 的工程细化标准。
- **LAW-SALESFORCE-EINSTEIN-TRUST**（Agentforce Developer Guide）：grounding/脱敏/毒性检测/审计轨迹/零数据留存五机制 + 五原则（Accuracy 回答附解释与来源且**人工先审再发**、Safety、Transparency 数据溯源、Empowerment、Sustainability）——与 Buçinca CFF、Lai&Tan、Amershi G9/G11 互证：人工先审+可编辑可重生成是产业采购预期，不是学术偏好。
- **LAW-SALESFORCE-KANBAN-TOAST**（Salesforce Help + SLDS）：Sales Cloud Kanban **跨列拖拽=修改阶段字段（业务写操作）**、列头聚合——PAT-KANBAN-DRAG-057 后果透明的最强产业实例；SLDS Toast 瞬态定位与 Cvach 告警疲劳互证（关键告警禁仅 toast）。
- 定律库 56→**64**；source_register 22→**27**（Tableau×2、Salesforce×3、SAP×5 补登记）；rule_evidence_map 与能力 law_refs 交叉挂链（**追加式策展**语义已固化进测试：v1 引用只增不删）。

## 两起数据完整性事故（自纠披露，均已修复+回归全绿）
1. source_register 被崩溃脚本截断（写前未验列结构）→ 从 /tmp/ainie_mnt_data 原始备份恢复 18 行并合并新增，10 列原样。
2. capability_coding_sheet.csv 被注释头误解析截断 → 按 verify_expert_gold.py 的精确契约重建（56 行×10 列+注释头），59 项核验 PASS。
3. 根因同型：**write-before-verify**。新纪律入册：任何表格重写必须先读回原始列结构/契约，写后立即 read-back 校验。

## 回归
262 题基准 ActionAcc 100% 不变；7 套测试链全 PASS（含变异电池 16/16 检出、0 假阳性）；索引重建 59 模式/236 视图/64 定律。

---

# RC1.9（2026-11-08）：验收器可靠性双电池（GPT 第 8 轮指令项 1+2 完成）

## GPT 第 8 轮指令
> 『下一项最值得做的工作，是证明验收器确实能够发现错误，而不是仅仅能够确认自己生成的东西符合自己的结构规范。顺序：运行时验收器可靠性 → 义务规则变异测试 → 第二原型档。』

## 交付
1. **运行时验收器变异电池 v3**（tests/RUNTIME_VERIFIER_MUTATION_REPORT.json）：对生成原型与手工 T5 注入 13 类源码级缺陷——守卫旁路、ErrorSummary 焦点拆除、过早校验、遥测计数撒谎、复核绕行、离线徽章/草稿句柄/审计说明拆除、非门禁任务强制复核、CFF 解锁、危急告警隐藏、WIP 列头拆除、暂停控件拆除——**13/13 检出、3/3 基线 PASS、0 误放行**。非契约手工表单以 SKIP 语义诚实披露（不冒充已验证）。
2. **义务规则变异电池**（tests/test_obligation_rule_mutations.py，9/9 检出）：规则删除→义务静默丢失被差分捕获；necessity 降级→字段传播验证；触发条件损坏→规则失效可观测；未知 CAP/假 law_ref/重复 rule_id/非法 decision 枚举→一致性套件全部拦截；真实规则文件完整性校验（swap-and-restore）。
3. 静态 spec 变异电池（RC1.7 交付）16/16 维持。**三类电池合计 38 个缺陷类，全部检出，0 假阳性。**
4. 构建过程自纠 2 处：初版 M03/M10 注入点错误（缺陷被 resetSession  wash 掉、锚点仅命中 init）导致假 MISSED——修正注入点后复验；两起均如实留在报告迭代记录中。

## 回归
7/7 测试链 PASS；262 题基准 ActionAcc 100%（六集全绿）；ForbiddenTop1 0。冻结件 REPAIR_FREEZE_v7。

## 状态
GPT 第 8 轮指令项 1（运行时验收器可靠性）与项 2（义务规则变异测试）**完成**；项 3（第二原型档：表单密集型/分析大屏型）为下一机器可做项；此后主线转入需人类资源的 P0 专家金标准（协议 v0.2 已冻结）。

---

# RC2.0（2026-11-08）：第二原型档（多会话表单）交付 = GPT 第 9 轮裁定的机器侧最后一项

## 交付
1. **form_workbench_template.html**（741 行，221 契约断言 PASS，DOM stub 运行时冒烟 PASS）：分节 accordion+进度条、**saveDraft 可见恢复句柄且跨刷新持久**、离线队列徽章（saveDraft +1 / 刷新同步归零）、**并发冲突双版本并列横幅+保留本地/采用服务端/人工合并三选一**、Wroblewski 校验、Check-Answers 复核门禁（可选）、Variant A 反例（刷新丢草稿/聚焦即报错/冲突静默覆盖/彩虹样式）。
2. **ainie_generate.py v1.1**：`--archetype ops|form`；表单档 flags 由义务推导（draft=STP-001、conflict_recovery=STP-002|CNC-001、offline=OFF-001、review_gate 随决策点）。
3. **治理→生成门禁活体演示**：ADV-21-18（宿舍电费公平分摊）因 material_unknowns（计量粒度/公共用电归属/折算方式未定）被 judge 判 CLARIFY，**生成器拒绝生成**并输出逐项澄清清单——『先治理后设计』不是文档口号，是可执行行为。
4. **表单旗舰 gen-form-grant-application**（ADV-20-18 公益资助三次填写任务，consumed 诊断用途）：静态验收 COMPLETE 8/8（含 STP-001/002）；运行时电池 BASELINE_PASS 12 检查；SessionTrace 过 Schema；语义作者化 9 槽位（AUTHORING_CHECKLIST_V1）。
5. **表单档关键缺陷变异（GPT『少量关键缺陷测试』）**：MF1 草稿句柄静默失效 / MF2 过早校验 / MF3 守卫旁路 / MF4 冲突横幅压制 → **4/4 检出**。
6. 电池强化自纠：无头后台标签页 programmatic .focus() 不派发事件 → 改显式 FocusEvent 派发（同时强化 Wroblewski 检查：真实 focus+input 事件不得触发报错）。

## 累计验收器可靠性（四电池）
静态 spec 16/16 + 运行时 ops 13/13 + 规则篡改 9/9 + 表单关键 4/4 = **42 缺陷类全检出，0 误放行**。

## 回归
9/9 测试链 PASS（新增表单契约 221 断言）；262 题基准 100% 六集全绿；ops 档 3 套件运行时结果沿用 RC1.7 复验（本轮未触碰 ops 路径）。

## 机器侧收工声明
GPT 第 9 轮裁定的机器侧范围（多会话表单跨档验证+少量关键缺陷测试）**已全部交付**。按裁决停止以测试数量增长为目标；主线移交：P0 专家金标准（协议 v0.2 冻结，待产品所有人确认专家与预算）+ P1 影子试点（建议首任务：零售拜访规划对比看板）。

---

# RC2.0.1（2026-11-08）：真实资产审计 R1 + 缺陷驱动修复（GPT 无专家战略裁决执行）

## 战略转折
产品所有人告知人类专家短期不可得 → GPT 修订执行边界（不撤销 RC2.0 工程结案）：REAL_ASSET_EVALUATION_ALLOWED / DEFECT_DRIVEN_REPAIR_ALLOWED / SYNTHETIC_TEST_EXPANSION_STOPPED / EXPERT_GOLD_STANDARD_BLOCKED_BY_RESOURCES / BUSINESS_USER_VALIDATION_ACTIVE。顺序 A→B+E→C辅助→D触发式。全文：`research/STRATEGY_RULING_NO_EXPERT_R1.md`。

## A 路线首审：芜湖拜访规划对比看板（哈希钉扎 c6292d02…）
- 正面 8 项：改名工程 0 残留全对齐、方案切换真实联动（105.3→90.7km）、Pareto 行点击、周筛选、跨镜头状态保持、双地图、5 模式无 JS 异常、lang/R_sat 达标。
- 12 条告警 → **自纠撤回 2 条**（D-01/D-02 点色失效为 harness 同步采样假阳性；异步复测证明 colorBy 全功能：quality 25 红与 rangesum「25 个重错漏」精确一致）→ 有效告警 10 条，业务方整批同意。
- 类① 真实功能错误 0 条；类② WCAG 5 条（键盘不可达 48 元素/无焦点样式/对比度 17.7%/8px 字号/div 网格无语义）；类③ 启发式 4 条；引擎缺陷 E-01 1 条。
- 方法论教训（永久登记）：**对含防抖/异步渲染的真实资产，运行时检查必须 async-aware**。

## 修复（业务方批准批次）
1. **资产侧 A-01/A-02**：工作副本 `~/Downloads/GeoGov_芜湖拜访规划对比看板_修复版R1.html`——MutationObserver 补 tabindex/role + 委托 Enter/Space 激活 + :focus-visible 焦点环，零应用逻辑改动；验证 14/14（键盘覆盖 55/55→66/66 跨重渲染、激活、无滚动副作用、核心功能回归全绿）。A-03/04/05 待业务方单独排期。
2. **引擎侧 E-01**：dash-audit applicability 门控（measures.applicability 显式排除资产类型不匹配行，输出 not_applicable+rationale）；重跑 WUHU 记分卡：verdict REVIEW_FLAGS，仅余 2 条真实启发式 flag（新鲜度 H-01/例外分级 H-03），3 行 NOT_APPLICABLE 排除。回归 `tests/test_dash_audit_applicability.py` 4/4。

## B+E 实施包就绪
`research/pilot/BE_OBSERVATION_KIT.md`：首任务卡 T-BE-01（三问任务书+成功判据+严重遗漏登记项）、观察协议（不提示/60s assist 规则/结束两问）、C_accepted 全成本记账表列契约（arm/stage/rework/severe_omission/accepted，D 臂无专家时登记 D_owner）、止损条款。待产品所有人指定任务+2–5 名业务使用者+时间窗即启动。

## 回归
测试链 10/10 PASS；262 题基准复跑全绿：dev_smoke 150/150、diagnostic_v1 60/60、fresh_v2 20/20、sealed_v3 12/12、sealed_v4 10/10、sealed_v5 10/10（ActionAcc 100%，ForbiddenTop1 0）。冻结件 REPAIR_FREEZE_v9（含修复版资产哈希）。

## GPT 第 11 轮审签（RC2.0.1）：PASS WITH EDITS — 准予进入 B+E

状态登记：`REAL_ASSET_AUDIT_STAGE_1_COMPLETE` / `ASYNC_SAMPLING_FALSE_POSITIVES_CORRECTED_REPORTED` / `B_E_MICRO_SHADOW_PILOT_APPROVED` / `SCIENTIFIC_NOT_ESTABLISHED` 维持 / TRL 4/9 维持。

GPT 要求的修订（全部已落实）：
1. 自纠流程 PASS；新增永久审计纪律——异步界面等待**可观察渲染稳定条件**（连续采样一致/完成事件），禁止固定 sleep 唯一门槛 → 已写入审计报告 5b 节。
2. 确认表述钦定为「提交问题经业务方批次认可」，非逐条独立验证 → 已修正。
3. A-02 表述修正：无自定义 :focus CSS 不必然违反 2.4.7（浏览器默认焦点环可能已足够），实际违规主体是 A-01 不可聚焦 → 已修正报告。
4. A-03/04/05 定为 P1 建议批（对比度 ≥4.5:1 正文/≥3:1 大文本、配色由业务方确认；8px 不自动等于违反某条 SC；div 网格承担数据表格功能才要求行列标题关系）——不阻塞 B+E。
5. D-01/D-02 假阳性立案为审计器永久回归负例 → `research/real_asset_audit/REGRESSION_CASES.md` RC-01（含 MutationObserver 补丁长期可靠性核查项与遗留登记）。
6. 证据登记为 `REAL_ASSET_AUDIT_STAGE_1_PASS_REPORTED`，不得称"审计准确率 100%"（未告警区域未独立抽检，漏报率未知）。

GPT 最终指令：**下一步不再增加审计规则；直接选定一项真实拜访规划任务，观察业务用户完成任务，记录接受成本与严重遗漏。** B+E 启动前置：冻结原始看板（哈希已钉扎 ✓）、修复工作副本（✓ 哈希入 freeze v9）、任务成功判据（✓ T-BE-01）、完整成本记录（✓ ledger 列契约）；真实使用者知情参与、避免接触无权查看的业务数据。

---

# RC2.1-alpha（2026-11-08）：A 路线 Stage 2 审计结案 + C 路线评审团干跑启动

## A 路线 Stage 2：芜湖数据质量检查 v2（哈希 f47ff83c…）
- 纪律执行：RC-01 async-aware（渲染稳定轮询，12/12 交互点击 stable）+ RC-02 对比度 α 合成（新立案：badge ratio=1.0 假阳性指纹，半透明背景必须合成后计算）。
- 正面 5 项：canvas-first 离线架构（"绝不阻塞"+CDN onerror 降级）、筛选→账本实时联动、原生控件全可聚焦、行点击→治理裁决详情（fail-closed 语义贯穿 UI）、版本标识一致。
- 告警 8 条三分类：类① 1 条（D2-01 底图按钮 onload 无 try/catch，L 不完整时未捕获异常+按钮死态；主离线路径已正确处理，低严重度边缘场景）；类② 3 条（A2-01 1070 账本行键盘不可达且为详情唯一入口 / A2-02 对比度真实失败 21%=105/500，两个系统性模式源：.na 灰字 3.25:1×77 + tY 白字浅底 3.09:1×28 / A2-03 th 无 scope 弱②）；类③ 4 条（新鲜度缺失【跨资产 2/2 模式】、筛选↔地图不联动、无例外条、高彩度=数据编码排除登记）。
- dash-audit（applicability 门控 4 行排除）：REVIEW_FLAGS，3 条真实启发式 flag。
- **跨资产组织级模式（2 资产样本）**：键盘不可达系统性（48 chips→已修复 / 1070 TR→待批）、新鲜度标识系统性缺失（2/2）、对比度失败 17–21% 且模式源可修、无自定义 :focus（低severity）。
- 报告：`research/real_asset_audit/GEOGOV_WUHU_DQ_V2_AUDIT_R2.md`（含业务方确认表 8 项）。

## C 路线评审团干跑（GPT 有限允许三用途：缺陷意见/匿名比较+顺序交换/分歧点识别）
- 设计：同一任务书（拜访规划对比看板，源自用户真实业务）四臂——A_generic（子代理无设计指引）/ B_designsystem（子代理+通用设计系统清单）/ C_full_ainie（完整管线：新 GovernanceFacts→judge PROCEED→spec 5 义务 0 缺口→静态验收 5/5 COMPLETE→ops 原型→运行时冒烟 3/3）/ D_owner（真实人建看板修复版 R1，诚实登记非专家臂）。
- 盲态：物理复制 X1–X4，三评审员拉丁方顺序（正序/全反/轮转），blind_key.json 评审员不可见；评审指令注入 RC-01/RC-02 纪律 + 只报亲自观察 + 严重度三分 + 禁止推测制作者。
- 登记限制：评审员为同模型家族隔离上下文（LLM_PANEL_PROXY_SAME_FAMILY），仅作反例发现器与流程调试器，**不裁决"C 优于 B"**；专家/真人到位后流程直接复用。

---

# RC2.1（2026-11-08）：C 路线评审团干跑 R1 完成 + A 路线两资产审计与修复批次结案

## C 路线干跑（LLM_PANEL_PROXY，GPT 有限允许三用途全部执行）
- 四臂同一真实业务任务书：A_generic / B_designsystem / C_full_ainie（完整管线+宿主作者化）/ D_owner（真实看板修复版）。三名隔离评审员拉丁方盲评（正序/全反/轮转），RC-01/RC-02 纪律注入。
- **解盲排序：B 3/3 第 1（展示位 1/2/3 均获胜，顺序效应对冲）；C 3/3 第 4（全 NO）；A 2.33 vs D 2.67。**止损三查全 CLEAN（无顺序反转/无复读/无虚构）。
- **F-1 诚实结论**：C 臂末位根因=原型档覆盖缺口（ops 工作台档无地图/筛选/方案对比机制），非治理失败；按 GPT 判据的首次干跑信号——AI-NIE 当前形态在 dashboard-compare 任务类不具竞争力，可辩护价值域=表单/工作台治理流程类。处置：对外主张收缩 + "地图看板原型档"列为缺陷驱动需求待裁决 + 真人复验。
- F-2 评审员模式发现受限（D 臂被 J1/J3 停留默认视图误判，跨 5 模式复测部分否决；J2 深挖后给 D 第 2）→ 真人任务书增补模式探索引导。
- F-3 J2 键盘声明 vs 哈希钉扎直接验证冲突 → 以直接验证为准（地图点不可达属实=Leaflet 固有，已在 RC 台账）。
- F-4 交叉验证成功：两评审员独立发现 A 臂排除式筛选；J2 独立发现 B 臂 W2 计数不一致（新缺陷候选，冻结登记）。
- 工件：`research/pilot/C_ROUTE_PANEL_DRYRUN_R1/`（报告/聚合/三评审 JSON/盲态目录/键）。

## A 路线修复批次（缺陷驱动，业务方授权自治）
- 资产 2 A2-01 修复：`~/Downloads/GeoGov_芜湖数据质量检查_修复版R2.html`（sha d0f0782a…）——MutationObserver 幂等补丁覆盖 1070 TR 行，验证 7/7（筛选重渲染 181/181 保持、Enter 打开裁决详情、零新增异常）；核查自纠一次（同步读取早于微任务→误 FAIL，RC-01 族）。
- 待业务方批（非自治范围）：D2-01 onload 防护（3 行）、A2-02 对比度配色（视觉决策）、H2-02 筛选↔地图联动（工作流确认）、地图看板原型档需求（GPT 裁决项）。

## GPT 第 12 轮审签：RC2.1 PASS WITH EDITS —— 抓获 P0 级缺陷并已修复

**GPT 抓获（我方遗漏）**：C 臂缺地图/筛选/对比核心能力却报 5/5 COMPLETE 0 gaps → **TASK_CAPABILITY_COVERAGE_FALSE_COMPLETE（P0 OPEN）**。根因确诊：KB 21 能力族中不存在 MAPVIS/筛选联动/方案对比族——义务推导分母从源头缺失，求解器在残缺分母上判 COMPLETE。

**P0 修复（缺陷驱动，GPT 批准优先级）**：`ainie_generate.py` v1.2.0 增加 **DOMAIN_COVERAGE_REGISTRY 域覆盖门控**（宿主声明 `facts.task_domain` + 引擎确定性裁决）：
- 域未注册（UNSCOPED）→ 拒绝 `TASK_DOMAIN_UNSUPPORTED`；
- 注册域但绑定义务族不覆盖（如 geo 域的 MAPVIS/FLTLINK/SCHEME_COMPARE 在 KB 不存在）→ 拒绝 `TASK_CAPABILITY_GAP` + 逐项缺失族名单；
- proto 阶段请求的 archetype 不在域的实现清单 → 拒绝 `UNSUPPORTED_ARCHETYPE`（"拒绝=诚实不交付，不得计入完成"）；
- legacy 无 task_domain → 默认 generic 域（族要求留空：旧语料完备性由 36 义务规则按任务定义——对抗集验证过的语义），不追溯破坏。
**活体证明**：同一面板任务 spec 现在被拒绝并逐项点名缺失族（曾产出 5/5 COMPLETE 的同一输入）。回归 `tests/test_domain_coverage_gate.py` 5/5；全链 11/11；262 题基准复跑 100%。

**R12 其他裁定落实**：F-1 三分处置（主张收缩 APPROVE / 地图看板原型档 CONDITIONAL APPROVE 最小闭环：方案比较+地图指标联动+口径一致+状态保持，不批准重启大规模模板扩建 / 真人复验必须保留）；面板方法学 v1.1（相同探索预算、事实核查层与盲评分离、声明冲突裁决纪律）；B 臂 W2 计数不一致保持待核（防胜者免责）；HUMAN_VALIDATION PENDING；TRL 4/9 不变；`LLM_PANEL_DRY_RUN_COMPLETED PASS REPORTED` / `DASHBOARD_COMPARE_C_ARM_UNDERPERFORMED_B CONFIRMED IN REPORTED PANEL` / `TASK_CAPABILITY_COVERAGE_FALSE_COMPLETE → P0 CLOSED(THIS RELEASE)` / `MAP_DASHBOARD_ARCHETYPE CONDITIONAL APPROVE`。

**下一阶段顺序（GPT）**：P0 ✅（本版关闭）→ P1 地图看板最小业务闭环并与 B 臂重比（旧题只作诊断回归）→ P1 真实使用者 B+E 观察（待产品所有人资源）。

---

# RC2.2（2026-11-09）：mapdash 第三原型档落地 + 设计批判闭环 + R2 面板验证

## 缘起与授权链
R1 面板 C 臂末位（原型档缺口）→ GPT R12 有条件批准地图看板最小闭环 + P0 FALSE_COMPLETE 修复 → KB 扩族（CAP-MAPVIS/FLTLINK/SCHEME_COMPARE-001 三族六字段 RUNTIME_UI 验收域 + 3 条域 MUST 规则，36→39）→ 域门控放行（gen-mapdash spec：8 义务 0 缺口，domain_gate SCOPED）→ 模板子代理交付（808 行/268 断言）→ R2 迷你面板实测 → **评审员实锤 4 项功能缺陷 + 产品所有人否决视觉质量 + GPT 设计批判（P0×5/P1×4/P2×1 token 级清单）** → RC2.2 修复批次（模板代理 v2：345/345 断言，DOM-stub 冒烟 66+3+2 OK）。

## R2 迷你面板（LLM_PANEL_PROXY，方法学 v1.1 首次执行）
解盲：**D_owner 2/3 第 1（1.33）/ B 1.67 / C2 3/3 末位（3.0）**；止损三查 CLEAN。
评审员实锤 C2 缺陷（我方电池漏检——已归因并强化电池）：①推荐胶囊恒"—"（computeRecommend 无 id）②质量着色 5/120 错色（repaired 渗入质量层）③双地图缺失 ④25天/120次偏离任务书。电池强化：F3c 须断言 data-recommend=具体 id、新增 F3d 双图、F11 任务书口径（21/116）、MD5/MD6 变异。
正面确认：口径一致四路交叉一致、hash 持久化 PASS（J3）、渲染稳定纪律全程执行、0 JS 异常。
跨证据互证：D 臂刷新丢状态 = R1 审计 H-02（两评审员独立复现）。

## RC2.2 修复内容（模板 v2）
- 功能：推荐胶囊 {winner,reason} 落位（data-recommend=方案 id + 差值句）；质量层 RAW store.quality + 图例计数==可见填充严格相等；对比模式双图并排（原计划 RAW / 优化方案 repaired 生效口径，角标+筛选共用+非激活层 0.55）；数据精确 21 工作日/116 次拜访。
- 设计（GPT token 清单全落地）：Harness 默认隐藏（仅 mode=TEST/debug=1 显示 32px 折叠条）；业务标题区（拜访规划方案对比 24px/32px/600 + 芜湖口径副标题）；字号阶梯 13/14/16/20 + 主数字 28/36/700；chip 32px 两组筛选条 44px；两层色彩（结构色/语义色），周次低饱和五色 #2E90FA/#E5484D/#12B76A/#9E77ED/#F79009；点 8px/0.82 透明度/1px 白描边；右栏结论先行（推荐置顶+差值+一句解释）；义务清单收审计抽屉。
- 验证：契约 345/345；运行时电池 v2 基线 16 项全绿（oracle 独立重算=口径一致、双图切换、21/116、推荐 id、对比度 α 合成）；Variant A 反例 AS_SPECIFIED；**6/6 关键变异检出**（粘滞/图例陈旧/筛选不联动/无持久化/推荐失效/双图桩）。
- 诚实登记：修复批次系对 R2 面板已评审版本的迭代；R2 判定针对旧版 C2（盲态文件为当时副本），新版未重评——待下一轮面板或真人复验。

## GPT 设计批判落实对照
P0-1 Harness 移出首屏 ✓ / P0-2 业务标题+删元信息 ✓ / P0-3 字号阶梯 ✓ / P0-4 两层色彩+低饱和点 ✓ / P0-5 结论先行右栏 ✓ / P1-1 筛选条分组 ✓ / P1-2 卡片规格（12px 圆角/16px 内距/40px 行高/#EAECF0 分隔线）✓ / P1-3 图例贴地图+当前着色说明 ✓ / P1-4 义务清单抽屉 ✓ / P2-1 地理参照（登记为后续项：真实底图/区域轮廓未实现，命名已改"门店分布图"）。

## RC2.3（2026-11-09）：GPT R13 截图复审整改（布局冻结，只做三件事 + 两个语义风险）

GPT R13 复审裁决：**视觉整改部分通过**——信息架构/开发信息隔离 PASS；字体间距与数据可辨认性 PARTIAL；地图业务表达 REVISE；并明确"不要再大范围视觉重构，V2 基础布局冻结，下一轮只集中三件事"。

RC2.3 修复（模板代理，379/379 断言 + DOM-stub 冒烟 41 项）：
1. 双图可读性：对比模式点 r=6、fill-opacity 0.9、非选中层 0.85（不再深降透明度）。
2. 路线差异可视化：新增 setMapMode（门店分布/拜访路线 正交切换）——21 条日路线 polyline（visits 顺序连接），方案语义色 原计划 #E5484D / 优化方案 #12B76A，每条日路线中点当日里程标签（km 全部 DATA 重算零硬编码）；对比双图左右各自路线——"为什么总距离下降"直接可见；路线随筛选联动。
3. 结论强化 + 语义风险：结论句 18px/600、关键差值 24px/700；推荐追加警示句"正式采用前请核对约束与路线明细"；主按钮『确认口径并排班』→『查看排班预览』+ 次级说明"仅模拟，不会实际派班"（模拟不上主按钮）。
- 附带修复真缺陷：setViewMode 原不触发 updateMap（对比点径延迟生效）。
- 电池 v3：基线 18 项全绿（新增 route 层/警示句/按钮语义检查；F12c 改可见性语义——hidden-in-dom 不算缺陷）；6/6 变异检出；Variant A AS_SPECIFIED。
- 诚实登记：路线=按 visits 顺序连接的示意图（非真实 GIS 路径）；真实底图仍为后续项（GPT P2-1）。

## GPT R13 补证核验（最终）
- 证据更正（诚实登记）：首次附图误传修复前旧版截图 → GPT 核验出 VISUAL_EVIDENCE_MISMATCH → 补传当前版截图后核验通过。上传管线教训已登记。
- **终局裁决：RC2_3_VISUAL_EVIDENCE PASS；VISUAL_EVIDENCE_MISMATCH CLOSED；MAPDASH_LAYOUT_FREEZE APPROVED**（五项整改逐项 PASS：双图可读性/路线差异可视化/结论层级/模拟操作语义/采用前警示）。
- 遗留登记：ROUTE_READABILITY_HUMAN_VALIDATION PENDING（路线交叉密集，"用户能否高效理解"须真人验证）；REAL_BASEMAP_P2 OPEN；SCIENTIFIC_NOT_ESTABLISHED 保持；TRL 4/9。
- **最终指令：RC2.3 正式冻结，不再补图或调整视觉规格；下一步优先真实业务使用者复验，无资源则保持冻结。**

## RC2.3-L1（2026-11-09）：产品所有人布局否决整改（亲自执行，非代理缝补）
产品所有人截图裁定"连基本 UI 布局规范都没满足"。逐条认领并修复（契约 379/379 保持，电池 24 项基线 PASS）：
1. 地图霸屏：viewBox 1000×1000 → 1000×860（对齐地理纵横比 0.35/0.3），CSS 高度锁定 470px 居中——地图卡片从 ~820px 高降至 470px，不再挤压右栏。
2. 语义重复 chip：星期组"全部"→"不限"（消除两个"全部"）。
3. 数字溢出：差值行单位去重（fmtKm 改纯数值，km 只出现行尾一次），实测 delta 行 260px < 卡片 420px，无溢出。
4. 密度/留白：卡片 12px 圆角/16px 内距、map-layout 间距 16px、main 内距 16px、右栏卡间 12px。
5. 地理参照：svg 角标注明"芜湖城区范围（示意，非真实比例）"（P2-1 真实底图仍为开放项）。
6. 图例前缀"当前着色：质量分层/周次"（GPT P1-3 上下文句）。
电池自纠一处：F3b 对明细表 textContent 正则提取致相邻单元格数字粘连（"1281.7"+"1042.5"→"1281.71042"）伪 FAIL——改为逐单元格 parseFloat。

## RC2.3-L1 → RC2.4 启动（2026-11-09）：产品所有人二次否决 → GPT 硬评审 → 展示层重建
- 权力事件（如实登记）：产品所有人查看 RC2.3-L1 后裁定『质量太差，连基本 UI 布局规范都没满足』，**推翻 GPT R13c 的视觉冻结裁决**，要求追加设计评审。产品所有人指令优先。
- 三张当前版截图送 GPT 硬评审（从严、无鼓励措辞）。裁决：**基础 UI 布局 FAIL / 路线可视化 FAIL（必须换表达方法）/ 地理真实性 FAIL FOR REAL BUSINESS USE / 右栏 REVISE 三卡合并 / RC2.3-L1 设计冻结 REOPEN**；工程测试成果保留。
- GPT 核心指令：停止 CSS 微调；冻结业务逻辑/义务引擎/FSM/数据接口，只重做 (1) 按视口重新布局（1100px 设计宽，不死守左图右卡）(2) 路线从 21 条全量叠加改为单日可追踪对比 + 可信地理参照。
- 六条下次验收标准：1100px 无右栏挤压/无控制条溢出；决策摘要数字不三连；地图有空间参照或明确纯模拟；默认路线无全量叠加且任意日可追踪；左右方案同尺度且解释距离变化与约束牺牲；业务场景下标题/文字/过滤/操作可辨认。
- RC2.4 已派发（展示层重建，引擎冻结）。评审全文：`research/pilot/C_ROUTE_PANEL_ROUND2/GPT_DESIGN_REVIEW_R2_FULL.md`。

## RC2.4（2026-11-09）：GPT 硬评审六标准展示层重建交付
- 产品所有人二次否决（推翻 GPT 视觉冻结）→ GPT 硬评审裁决基础布局 FAIL/路线 FAIL/地理 FAIL、冻结 REOPEN，六条验收标准。
- 展示层重建（引擎/FSM/DATA/遥测/Variant A 冻结）：1100px 设计宽三档响应式栅格；决策卡三合一（数字不三读：胶囊改规则语句+data-recommend、verdict 百分比表达、差值行单位尾置）；路线表达重做（route 模式强制锁日、单图双线/对比各一线、**任何状态 polylines≤4**、悬停 store→store 顺序+方案 km、日汇总条 DATA 重算含降幅百分比）；地理参照两层（长江示意走向 #BDE3FF 6px + 城区示意边界虚线多边形，图内图下双标注"纯模拟/示意"）；统一 token（36px 控件/520px 主图/#F7F9FC/#E4E7EC/28px KPI）。
- 验证：契约 **412/412**；电池 v4（30 项含 GPT 六标准 C1-C6）**1440×900 与 1100×800 双视口 PASS**；变异 **4/4 检出**（粘滞/筛选不联动/推荐失效/双图桩）；Variant A AS_SPECIFIED。
- 诚实登记：宿主截图机制故障（RC-03，任意页面超时，差分诊断排除页面原因）→ **RC2.4 视觉证据 PENDING**，GPT 六标准之 3/6（可辨认性类）暂以工程断言+文字描述替代，截图恢复后补证。

## RC2.5（2026-11-09）：GPT R14 三项 P1 修复（视觉补证前置）
- P1-1 锁日显著化：route 模式地图卡头 banner『当前视图：W1·周一（仅展示所选日，非全周期）』随锁日实时更新。
- P1-2 顺序键盘可达：『查看当日拜访顺序』<details> 列表（DATA 重算，与 polyline title 序号/km 完全一致，summary/ol 双通道 tabindex）。
- P1-3 口径分离：日汇总条标『（单日降幅 -Z%）』且不含全周期口径；决策卡『全周期总里程降低 18.7%』不出现单日降幅——冒烟断言两者数值不同。
- 验证：契约 **427/427**；电池 30 项双视口 PASS；P1 抽检全过（banner 文案精确、顺序列表 6 项=当日拜访数、单日降幅 -20.4% 标注）。
- 遗留：宿主截图故障 RC-03 仍未恢复（视觉证据 PENDING 持续）。

## GPT R15 回执（最终）
三项 P1 全部 PASS REPORTED 接收；`RC2_5_P1_REMEDIATIONS_ACCEPTED_REPORTED` / `ENGINEERING_ACCEPTED_AS_REPORTED` / `VISUAL_EVIDENCE_PENDING` / `RC_03_SCREENSHOT_FAILURE_OPEN` / `HUMAN_VALIDATION_PENDING` / TRL 4/9。
**最终裁决：本轮结束，不新增整改要求。RC2.5 工程版本冻结。截图恢复后按约定双视口清单补证；真人业务验证为后续主要任务。**

## RC2.6（2026-11-09）：UIV 基础视觉规范族落地（产品所有人提案 → GPT 批准，缺陷驱动）
- 根因承认：KB 24 族全是交互治理语义，**零基础视觉规范**——字号/间距/色彩/组件/信息架构/注意力从未入 KB，义务推导无法要求，模板每次临时发挥，教训不沉淀。产品所有人两轮否决 + GPT 三轮批判实证同一缺口。
- **GPT 审签**：六族立项 APPROVE / 粒度 APPROVE（三上位组：Visual Foundations=UIV-001/002/003，Component & Layout Quality=UIV-004/005，Attention & Task Alignment=UIV-006）/ UI_BASE_SPEC APPROVE WITH INDEPENDENT VALIDATION（token 内部一致≠token 合理，须 schema+runtime+外部 WCAG 三道独立检查）/ 六条无条件全域 MUST REJECT→三级规则 / UIV-006 更名 VISUAL_ATTENTION_ALIGNMENT（ENGINEERING_PROXY，禁混谈显著性/注意力/决策效果，补 Rosenholtz 2007 DOI:10.1167/7.2.17 + Wickens SEEV 航空域限定）。
- 落地：**KB 65 能力族（+UIV×6）/ 45 规则（L0 MUST 溢出焦点对比度硬约束 / L1 MUST 字阶间距组件 / L2 SHOULD 信息架构防重复+注意力对齐=REVIEW_FLAG）/ 源登记 27→31**（Primer MIT、Radix Colors MIT、AntD MIT、Carbon 惯例、WCAG、Rosenholtz——全部 borrow-only 标注）；`shared/ui/ui_base_spec.json` 令牌单一事实源（模板消费 SPEC_CONFIG.ui_base → CSS 变量，电池同源断言）；域门控三域 required_families += UIV；生成器注入 ui_base。
- 电池新增 UIV 段：正文字号≥13（token 驱动）/chip 高 32-40/重复数字扫描≤2/内距 4px 网格/单一事实源绑定断言——**36 检查 1440+1100 双视口全 PASS**。
- 验收焦点（GPT 原文）：『同一份基础视觉规范生成的页面，能否避免此前 mapdash 反复发生的布局/字号/信息重复/视觉层级缺陷，同时不误伤合理的表单与工作台设计』——已按此自测通过，待 GPT 终审+真人复核。
- 外溢：UI_BASE_SPEC + 走查清单沉淀为跨项目托管技能 `ui-base-spec`（GPT 裁定：先在现有资产验证再推广）。

## 交付门禁（2026-11-09，产品所有人指令）
**『下次给我审核的页面，至少 GPT 要给到 95 分，否则不要找我。』**
- 门禁登记：任何页面交付产品所有人前，必须经 GPT 按 100 分制评分量规打分且总分 ≥95；评分须附逐维分数+扣分点+具体改法。
- 量规提案（待 GPT 确认）：布局栅格 25 / 排版字阶 15 / 色彩语义对比 15 / 信息架构与注意力对齐 15 / 地图路线可读性 15 / 组件交互状态 10 / 业务适配 5。
- 首轮评分因 chatgpt.com 连接故障（ERR_CONNECTION_CLOSED/请稍候）延期，恢复后立即执行。

## RC2.6-L1 布局打磨（2026-11-09，评分前置自修）
- 借力 GitHub 成熟体系完成语义分组重构：全局过滤→『拜访周期』（周+星期，dow 全部改『不限』消除重复）；着色并入『视图设置』（着色+视图+地图三行同组）。
- 城区示意边界放大至覆盖全部门店（消除"店在城外"语义矛盾）；路线模式 bbox 缩放（当日路线充满地图卡，可追踪性大幅提升）。
- RC-03 截图故障已恢复（差分复测通过）——当前版三视口证据已采集。
- 契约 427/427（边界/长江断言同步更新）；电池 36 项双视口 PASS；chip 高亮失步缺陷修复（setColorBy 补 updateChipStates）。

## 交付门禁首轮评分（2026-11-09）：GPT 盲评 63/100 FAIL——五修改包已派发
- 评分量规确认（GPT 未修改我方提案）：布局栅格 25/排版 15/色彩 15/信息架构 15/地图路线 15/组件 10/业务适配 5。
- **63/100，FAIL**（95 门槛未达；GPT 裁决『不准以合格设计稿提交产品所有人』，并加码防漏洞纪律：即使总分≥95，地图挤压不可辨认/对比度违规/口径混淆/模拟当真实导航/关键任务不可完成五类仍直接阻断）。
- 五修改包（预计 +32，须新截图重评）：①1100px 全宽决策摘要+全宽地图（去窄右栏）②地图与路线重构（双图 490-510px、fitBounds 共享视域、访问序号 1-N、起终点异形、原计划 #64748B 虚线/优化方案 #2563EB 实线、红橙绿只留质量分层）③决策区去重（单日口径隐藏单日最大、推荐唯一）④字体标注色彩修复 ⑤约束核验状态+主动作可见性。
- 截图归档纪律（GPT 点名我方命名与内容错配）：后续证据文件命名含视口宽/DPR/构建版本。
- RC2.7 已派发（引擎/FSM/DATA/遥测冻结，仅展示层）。评审全文：`research/pilot/C_ROUTE_PANEL_ROUND2/GPT_SCORE_GATE_R1.md`。

## RC2.9（2026-11-09）：GPT round-3 四项修复落地（P0-1 已在 RC2.7，P0-2/P0-3/P1-1 本轮）
- P0-2 决策栏去重：单日口径隐藏『总里程/重错漏数』摘要卡（差值行/约束核验行唯一承载）；规则细则降级为悬停提示+一行指引。
- P0-3 字体：业务说明 14px/22px #475467；route-stop-n 12px/700 白底描边（paint-order）；数字 tabular-nums；长江 #BDE3FF opacity 0.55；边界 #98A2B8 1.25px；区名 13px/600 #344054 白衬底。
- P1-1 决策卡 1100 紧凑三列 28/37/35（dhead 通栏修复"标题独列"缺陷）；单日口径自适应（最大日负荷行隐藏/标签切换）。
- 伴随修复：updateCaliberLabel 大括号语法错误（页面白屏级）、route 退出筛选滞留、着色切换 chip 失步。
- 验证：契约 **460/460**（含 GPT round-3 P1 去重断言：结论句不复读数值）；电池 40+30 双视口 PASS；Variant A AS_SPECIFIED；约束核验行单日口径 verdict-only（0→0 去重生效）。
- 诚实登记：本轮曾提交 STALE 截图（omp-sshots 指针陷阱+转换误选旧文件）被 GPT 像素比对识破——已根治（指针文件内容即真实路径；转换前校验 mtime），登记 RC-04。

## RC3.0（2026-11-12）：必要性分流门控 + 34 条定律文献核查

产品所有人两问：①「解决问题的 SOP 是否参考最佳实践」②「先用标准框架生成草稿再用注意力模型微调，还是别的模式」，随后指令「同意（把必要性分流写进生成器）。同时我希望你还是完整的检查相关资料和论文」。

### 架构裁定：注意力按必要性分流，不是事后打磨层
- **MUST 级 = 编译期约束**：剪枝设计空间，违反即拒绝生成（exit 1，不落任何产物）。理由：显著性零和、布局是信息架构属性——违反 MUST 的草稿无法"打磨"进可行域，只能不生成。
- **SHOULD 级 = 生成后目标**：随产物下发有序精修清单（`SPEC_CONFIG.attention_refinement_plan`），不阻塞生成。
- 实证支撑：GPT R1 五项扣分全是 MUST 级（编码语义/结构裁切）→ 必须回编译期；round-5 六项精修全是 SHOULD 级（权重/密度/行长）→ 作为微调清单正确。同一评审两轮扣分落在管线不同位置，是必要性等级的必然。

### 新增 `shared/cli/ainie_attn_gate.py`
- 9 个 MUST 门 + 7 个 SHOULD 目标；每门配 `runtime_probe`（静态门不是渲染证明）。
- fail-closed：适用门缺声明即违规，不因宿主省略而放行。
- **模板实现交叉核验**：`probe_template()` 读模板源码验证 `layout_strategy` 声明（overflow:hidden / 100vh）与容器存在性——宿主声明不能替代实现证据。
- WCAG 阈值为模块常量，独立于项目令牌（坏令牌不能降低标准）。

### 文献核查（4 scout 并行，34 条一手核验）
- 结果：CONFIRMED 10 / PARTIALLY_CONFIRMED 17 / MISATTRIBUTED 4 / OVERSTATED 3。
- **4 条撤稿**（DOI 挂到完全无关论文或结论方向相反）：Yost&North 2007、Miniukovich 2014、Bateman 2010（原文实为装饰无损理解，我方表述反向）、Oulasvirta 2018（18-32% 效应量虚构）。污染扩散检查：规则/能力/门控**零引用**。
- **授权自检机制**：MUST 门必须声明 `LITERATURE_VERIFIED` / `NORMATIVE_STANDARD` / `OWNER_MANDATE_MEASURED` 之一；不得引用 NOT_USABLE 定律；声称文献支持必须有 MUST_GATE_OK 授权；业主强制类必须附实测证据。当前 **CLEAN**。
- **核查逼出的门控修正**：M02 分类色预算、M07 显著性预算 **MUST→SHOULD**（Rosenholtz r=0.83 是 25 张地图排序预测相关，非性能阈值；15% 面积无标定）；M04/M05/M06 保留 MUST 但授权改 `OWNER_MANDATE_MEASURED`（业主硬要求+实测缺陷，不冒充实证定律）。
- **新增 3 个文献授权 MUST 门**：M09 脑内负荷 ≤4（Cowan 2001，操作化严格限定"无外部支持须脑内同时比对的单元"，**绝不含屏幕元素数**）、M10 互赖源整合（Chandler&Sweller 1992，含自足冗余删减分支）、M11 精确比较编码（Cleveland&McGill 1984 + Heer&Bostock 2010，粗粒度占比豁免）。
- 关键修正：Cleveland&McGill 长度/方向/角度**并列第三档**（不得称长度严格优于角度），"1.8-3.5 倍"无出处（实测长度 1.4-2.5、角度 1.7-2.2）；Cooper「Undo 优于确认」**支持等级误标**（W3C SC 3.3.4 只规定三选一，主张出自 About Face/Raskin 2007 A List Apart 非 CHI）；WCAG 2.5.8 例外补全五项、2.4.11 仅键盘焦点且仅完全隐藏判失败、3.3.7 是 Level A。

### 门控捕获的真实缺陷
1. **令牌缺陷**：`color.text_muted #98A2B3` = 2.58:1，连装饰地板 3:1 都不到 → 改 `#767F91`（4.03/3.82），落 `token_remediation_log`。此前未发现因为运行时审计只查已渲染元素，未审计令牌表本身。
2. **门控自身漏洞**：`color_semantics=state` + `category_carrier=color`（正是 R1 缺陷）竟判 PASS → 测试抓到，补 colour_carriers 黑名单。
3. **UIV 六族此前全是 `obligation_gaps: NO_STRUCTURAL_MAPPING_YET`**——MUST 级注意力规则根本没在编译期执行。现 0 缺口。

### 验证
- `tests/test_attention_gate.py` **34/34 PASS**（含授权自检、Cowan 操作化边界、冗余分支、饼图豁免、模板交叉核验、拒绝不落产物）。
- 全套 **12/12 套件 PASS**（契约 460+221+176、变异 9/9+10/10、域覆盖 5/5、KB 一致性 47 规则/66 能力）。
- 端到端：mapdash proto 9 门全 PASS、0 义务缺口、7 SHOULD 目标注入 HTML、`AttentionGateReport.json` 落盘。
- KB：65 条定律中 34 条加 `literature_audit` 字段、33 条加修正表述、4 条撤稿；备份 `.pre_audit.jsonl`。规则 v2.2.0（47 条，MUST 39/SHOULD 8）；能力 66（新增 CAP-UIV-007）；令牌 v1.1.0。

### 诚实边界
- 31 条定律未核查（65-34），未核查≠已验证。
- 付费墙限制真实：Grier 2015 分位数、Rosenholtz 2007 部分子句标 NOT_FOUND。
- `OWNER_MANDATE_MEASURED` 门的有效性来自业主决策与项目实测，**不是科学结论**；SCIENTIFIC_NOT_ESTABLISHED 不变（无真人实验）。
- 工程启发阈值全部降级或标 provenance，不冒充定律。

产物：`research/literature_audit/`（4 份分组报告 + AUDIT_SUMMARY.md + LAW_AUTHORIZATION.json）。

### RC3.0 补充（同日）：四条撤稿定律重引完成
- **0 条遗留撤稿**。Yost&North 改挂真实 CHI 2007 (doi:10.1145/1240624.1240639) 并另立 Nowell 2001 变化盲视正典；Miniukovich 改挂 AVI 2014 (doi:10.1145/2598153.2598173，真实 6 指标/R²=50%/51%，明确标注网格对齐未实现)；**Bateman 反向改写**（装饰理解无损、价值维度更好 p=.003、长期记忆显著更好，明文禁止支撑「禁装饰」门控）；AIM 改挂 UIST'18 Adjunct (doi:10.1145/3266037.3266087)，删除虚构的 18-32% 效应量与三项不存在的指标。
- KB 定律 65→66；四条授权均 SHOULD_ONLY；`LAW_AUTHORIZATION.json` 35 条。
- **测试防护升级**：重引后 ban 列表为空导致原断言失败（进步非回归）→ 改为恒成立形式，并新增**注入测试** `test_ban_mechanism_actually_rejects`（证明自检不空转）+ `test_recited_laws_are_traceable`（重引留痕、Bateman 方向锁定）。
- `tests/test_attention_gate.py` **36/36**；全套 **12/12 PASS**。
- 第二轮 31 条核查已派发（E 高引用治理 5 / F 近期行业 6 / G 认知经典 8 / H 厂商规范 12），重点：GREEN-CHEN 被引 17 次、GOVUK 15 次、KANBAN-2026 被引 9 次且来源为行业博客。

## RC3.1（2026-11-12）：第二轮文献核查 + 运行时探针闭环

### 核查规模与结果
累计 **57/66 条定律一手核验**（G 组 8 条认知经典在跑）。CONFIRMED 17 / PARTIALLY_CONFIRMED 27 / MISATTRIBUTED 8 / OVERSTATED 5；授权 MUST_GATE_OK 24 / SHOULD_ONLY 25 / NOT_USABLE 8（全部已重引）。

### 最严重发现：高引用组 DOI 全挂错 + 结论方向相反
- **`EMP-GREEN-CHEN-2019-LOOP`（被引 17 次，影响面最大）**：DOI 挂到 Mulligan et al.《This Thing Called Fairness》；真实 `10.1145/3359152`。原标"田野研究"错（MTurk 受控实验 N=1156/732）。**结论方向相反**——原文算法辅助显著提升准确率（增益 0.464/0.682），失败点在可靠性/公平性；我方写成"并未系统性提升"。已反向重引。
- **`EMP-LAI-2021-SCIENCE-HAI`**：DOI 挂到 Murthy et al.；venue 错（FAccT 2023 非 CSCW 2021）；**作者列表虚构三人**。改挂 `10.1145/3593013.3594087`。
- **`EMP-LAI-TAN-2019-XAI-LIMITS`**：DOI 挂到 SurfaceSight；真实 FAT* 2019 `10.1145/3287560.3287590`。
- **`EMP-LAM-2012-EMPIRICAL-EVAL`**：DOI 挂到《Quilts》；真实 `10.1109/TVCG.2011.279`。

### 营销内容冒充实证 + 支持等级审计
- `EMP-KANBAN-2026-WIP-SCAN`（被引 9 次）：saasui.design 定性获客文，无实验/基准；**"≤4 组块"原文不存在**（我方 Cowan 外推后错误归因）。S/V/R 降级 + `DOWNGRADED_NON_EMPIRICAL`。
- 污染修复：`OBL-REC-MULTIVIEW-01`（MUST+RESEARCH_SUPPORTED）唯一依据是该营销文 → 改挂 NN/g 2024 + Cowan 2001。
- **全库扫描发现 7 条 MUST 规则伪造实证支持**（无任何 MUST_GATE_OK 授权定律）→ necessity 保持 MUST，support_tier 降 ENGINEERING_DERIVED。规则 v2.2.2 写入 `support_tier_discipline`。

### 八条重引完成，0 遗留撤稿
第一轮 4 条 + 第二轮 4 条，含 2 条方向反转（Bateman 装饰无损理解、Green-Chen 算法辅助确实提升准确率）。新增 Nowell 2001 变化盲视正典。

### 运行时探针闭环（`tests/attention_probes_src.js`）
9 个 probe 实现全部 MUST 门的 runtime_probe id。**上线即抓到真实断链**：`attention_contract` 只进 spec.sections 未进 spec_config，产物读不到契约 → 已修注入。

探针自身三缺陷（全修）：① SPEC_CONFIG 模块作用域不在 window → MAPDASH._cfg 回退；② `:focus-visible` 程序化 focus 不触发 → 声明规则+键盘 modality 双通道；③ **CSSOM 不分解含 var() 的简写**（outlineWidth 全空）→ 解析简写字符串。

两处误报辨析（探针错非页面错）：KPI 数值本身即结论 → 引入 `kpi_primary` vs `verdict_sentence` 模式区分。

模板交叉核验强化：`container_exists` 从裸字符串包含改为匹配真实 `id=`/`class=` 声明；`template_path` 真正接进 compile_spec。**诚实拒绝验证**：mapdash 确为整页滚动，契约改 document_flow 后生成被正确拒绝。

**实测：9/9 探针 × 5 配置（1366 浅/深、1440、1280、1920）全 PASS。**

### 测试
新增 `tests/test_attention_probes.py` **14/14**（探针源可解析、门↔probe 双向无孤儿、正则转义往返、模板声明匹配、WCAG 常量一致）；`test_attention_gate.py` **36/36**（含 TestRuleEvidenceIntegrity 四项）；全套 **13/13 套件 PASS**。

### RC3.1 收尾：全库核查完成（65/66）
- **最终**：CONFIRMED 18 / PARTIALLY_CONFIRMED 33 / MISATTRIBUTED 9 / OVERSTATED 5；授权 MUST_GATE_OK 27 / SHOULD_ONLY 30 / NOT_USABLE 8（**全部重引，0 遗留撤稿**）。重引 9 条含 2 条方向反转。
- **G 组认知经典 8/8 DOI 全真**（与前几轮对比），但数值漂移：Zeigarnik `N=107` 虚构（实为 164 个别+92 团体）、KLM "14% 误差"错（原文 RMS≈21%）、Fitts a/b 非论文值（实为 230ms/166ms per bit, r=.950）；算法名错挂（CHI 2001 是 WUFIS/IUNIS 非 Bloodhound/SNIF-ACT）；Nielsen 三阈值是 30 年经验法则（Miller 1968/Card 1991）被误标复现实验，"10–18 秒"NOT_FOUND。
- **新增 3 条 MUST 授权**（Zeigarnik 恢复句柄 / Nielsen 响应档 / Mark 打断代价）→ `OBL-REC-SESSION-01` 凭 Zeigarnik **恢复** RESEARCH_SUPPORTED。降级不是单向惩罚，是证据状态的如实反映。规则 v2.2.3。
- 新增可复现 runner `tests/run_attention_probes.js`（从磁盘读契约，默认 5 配置）。
- 全套 **13/13 PASS**；探针 **9/9 × 5 配置 PASS**；门控授权 **CLEAN**。

### RC3.1 终结：全库 66/66 核查完成（100%）
- 最后一条 `EMP-NOWELL-2001-CHANGE-BLINDNESS` 抓到**我自己引入的错误**：为替换撤稿条目而新增时，第三作者写成 Marquini（实为 **Tanasse, T.E.**，7 类权威来源一致）；研究类型标高（原文是 case study 无量化检出率，remedy 仅 candidate solutions）→ S/V 降级 + SHOULD_ONLY。**教训：替换撤稿而引入的新引用同样必须核查。**
- **最终**：66/66 覆盖；CONFIRMED 18 / PARTIALLY_CONFIRMED 34 / MISATTRIBUTED 9 / OVERSTATED 5；授权 MUST_GATE_OK 27 / SHOULD_ONLY 31 / NOT_USABLE 8（全部重引，0 遗留）；重引 10 条含 2 条方向反转；DOI/归属错误 13 条。
- 全套 **13/13 PASS**；探针 **9/9 × 5 配置 PASS**；门控授权 **CLEAN**。

## RC3.2（2026-11-12）：核查技能固化 + P1 影子试点 B 路线启动

### 技能固化
`empirical-claim-audit-pipeline` managed skill 更新：新增第 5 节"替换引用同样要审"（本轮实证：为替换撤稿条目而新增的 Nowell 引用，第三作者错挂 + 证据类型标高）与第 11 节参考结果（66/66 全量统计）。技能可被发现（`skill://empirical-claim-audit-pipeline`）。

### P1 影子试点（B 路线，不依赖真人排期）
- 首个试点用**本次会话真实闭环任务**：`T-STORE-01`（门店控制台→GPT 95 PASS）与 `T-GATE-01`（分流门控+全库核查）。
- `c_accepted_ledger.csv` 16 条真实成本：**407 分钟 / 291 工具调用 / 返工 8 条目 / 严重遗漏 0 / 2 任务均验收通过**。
- **人工基线缺项如实登记**：协议第 48 行要求基线同表登记否则不得声称节省 → 工具 `check` 输出 `REFUSED_FOR_ALL_TASKS`。可比历史工程（芜湖看板改名）未计时。
- **15 个真实缺陷在交付前被拦**（含深色 35 项对比度违规、门控自身漏洞、9 条 DOI 挂错、2 条方向反转、7 条伪造实证支持、我自己引入的作者名错误）；同时登记拦截成本约 160 分钟（占 T-GATE-01 的 71%）——不得只记收益。
- **止损判定**：不触发，但也不构成扩大依据（规范+评审负担 T-STORE-01 占 31.3%，缺基线无法判净收益）→ 优先补基线而非扩大。

### 采集链路（可复现）
`shared/cli/ainie_pilot_ledger.py`（summary/check/add，写前验列契约写后 read-back）+ `tests/test_pilot_ledger.py` **20/20 PASS** + `e_observation_template.csv`（20 列，E 路线就绪）。

工具强制：无基线机器拒绝效率结论、n<5 或单执行者自动标 CASE_STUDY、基线必须同 task_id、严重遗漏必须带发现阶段。

### 诚实边界
n=2 任务、单执行者+单接受者 → **案例研究不是实验**；产品所有人是业务接受者不充当独立 UX 专家；agent 自记时间与人工口径不同不可直接相减；**E 路线未启动**仍待排期；SCIENTIFIC_NOT_ESTABLISHED 不变。

全套 **14/14 套件 PASS**。

## RC3.3（2026-11-12）：文档产品化 + 说明图 + 参考目录 + 三层 DOI 复核

产品所有人指令：提交到 github.com/topprismdata → 让 GPT 设计文档与说明图（好看精致）→ 理论资料由 GPT 主笔 → 原始论文放参考目录。

### 仓库公开
`github.com/topprismdata/ai-nie`（PUBLIC，与账号下同类研究项目一致）。首个提交 `21bad41`，395 文件。推送前扫密钥/个人信息（0 命中；11 位数字匹配经核实为时间戳与门店 ID 子串）；派生索引（13MB SVD+SQLite）排除并说明重建命令；可复现资产的硬编码绝对路径改为仓库相对。

### GPT 顾问设计委托（9 项）
GPT 读取真实仓库后给出四域文档架构（业务/工程/理论/治理）、8 张图规格（Technical Editorial 风格）、双主题令牌、字号阶梯、8px 网格、诚实性设计五规则。**并指出我方 README 两处真实错误**：`TRL 4-9` 应为 `TRL 4/9`；"66 条全部经一手核查"易被读成全部确认（实际仅 18 CONFIRMED）——均已修。

### 三张核心说明图（手绘 SVG，非截图）
- `AINIE-F01-ROUTING.svg` 必要性分流双泳道：MUST 编译期拒绝 / SHOULD 生成后精修，拒绝路径明确终止不汇入产物
- `AINIE-F03-LITERATURE-AUDIT.svg` 两条并列 100% 堆叠条（**不画桑基图**：无逐条映射数据）+ 审计事实 + 方向反转详情
- `AINIE-F04-GATE-PROBE.svg` 9 门 ↔ 9 探针对应矩阵，用仓库真实 ID，授权类别颜色+文字双标注

自包含明暗令牌（`prefers-color-scheme`），`<title>/<desc>/aria-labelledby`，真实文字可搜索。**浏览器实测：3 图 × 2 主题 = 0 溢出 0 重叠，脚注对比度 5.24:1**。修过的真实缺陷：SVG 光栅化器不解析 `<style>`（改用浏览器验收）、窄段标签溢出色块（改外部引线）、拒绝路径语义误导。

### 理论基座（GPT 主笔，52 节 / 38 表 / 29 条文献）
`docs/research/THEORY_FOUNDATIONS.md`：每条定律写原始实验域与样本 → 真实效应量 → 机制解释 → 迁移边界 → 落成 MUST 还是 SHOULD 及为什么；含七类误引辨析、五类证据语言学、"尚未证明什么"。GPT 自设 0.1 数值使用纪律与 0.2 书目纠错记录。

### 参考目录（版权纪律）
`references/README.md` + `BIBLIOGRAPHY.md`（66 条全覆盖）+ `fetch_references.py`。**公开仓库不转发第三方 PDF**——作者自存档不自动授予第三方再分发权；本地缓存 gitignore；只访问公开 URL，不绕付费墙。工具支持 `--list / --fetch / --verify-doi / --verify-all`，实跑通过。

### 三层 DOI 复核：机器复验抓到最多错误
| 层 | 新增发现 |
|---|---|
| 分组人工核查（9 组 scout） | 13 条 |
| GPT 顾问主笔理论时交叉复核 | **+1**（Heer & Bostock `1753409`→`1753357`，scout 曾判"引用无误"） |
| Crossref 全库机器复验（54 DOI，约 3 分钟） | **+4** |

机器复验新发现：Bateman `1753545`→**`1753716`**（**我"重引"时写错的，指向 Lackaff 论文**）；Shneiderman `10.1109/2.546611`→`10.1109/VL.1996.545307`（原指向共享内存一致性教程）；Bertin 德语文学 DOI→英译本书评 DOI；Palmer 共同区域不解析→`10.1016/0010-0285(92)90014-S`（**报告早已写对、source_url 未同步**）。

**两条元教训**：重引本身必须机器复验；报告与数据必须双向校验。

最终：DOI/归属错误 **18 条**，重引 **14 条**，0 遗留撤稿。

### 新增测试与文档
- `tests/test_reference_integrity.py` **15/15**：已知坏 DOI 黑名单回归守卫、正确 DOI 就位、重引留痕、DOI 提取全角标点（`(80)` 这类 ASCII 括号必须保留）、付费墙拒绝、缓存 gitignore、文献库覆盖
- `docs/index.md` 四条阅读路径导航；`docs/architecture/SYSTEM_ARCHITECTURE.md`；`docs/research/EVIDENCE_AND_LIMITS.md`（含"不证明什么"列）
- 全套 **15/15 套件 PASS**；文档内链 **0 死链**
