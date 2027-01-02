---
name: ainie-spec
description: Use when translating business requirements or PRD tasks into a validated AI-NIE TaskContract and 4-layer InteractionSpec IR (PAGE/FLOW/COMPONENT/AI_BEHAVIOR pattern composition, FSM state machine, critical evidence bindings, and static cognitive cost check).
---

# ainie-spec — Task Contract & Interaction Architecture Skill

## Role
Transform raw business requirements into two machine-verifiable contracts:
1. `TaskContract.json`: Formalizes actor permissions, objects, `critical_evidence`, `risk_level`, `recommendation_decision` (`RECOMMEND` / `CLARIFY` / `ABSTAIN`), and `execution_gate` (`DESIGN_ONLY` / `REQUIRES_AUTHORIZED_HUMAN_APPROVAL` / `BLOCKED`).
2. `InteractionSpec.json`: Composes patterns across all 4 layers (`PAGE`, `FLOW`, `COMPONENT`, `AI_BEHAVIOR`), defines the explicit Finite State Machine (`fsm.states` & `fsm.transitions`), binds `critical_evidence` to co-visible UI containers (operationalizing BICID H2 zero cross-page working memory reload), and enforces protective review friction on high-risk actions (operationalizing BICID H4).

## Mandatory Workflow

0. **GovernanceFacts 前置抽取与确定性裁决（Round-5 裁判后新增，最高优先级）**：
   - 宿主 LLM（你）阅读原始需求，抽取结构化事实并写入 `governance_facts.json`（Schema：`shared/schemas/GovernanceFacts.schema.json`）：`data_classification / authorization_status / requested_bypass / task_goal_defined / primary_audience_defined / reversibility / modality_in_scope / evidence_integrity / confidence`，每个事实必须附原文证据片段（evidence_snippets）。
   - 裁决只能由确定性规则执行：`python3 shared/cli/ainie_kb.py judge --facts governance_facts.json`（决策优先级 ABSTAIN > REQUIRE_HUMAN_REVIEW > CLARIFY > PROCEED_TO_RETRIEVAL）。
   - 铁律：**UNKNOWN 不得当作安全**；**明确越权（requested_bypass + EXPLICITLY_UNAUTHORIZED/敏感数据）必须 ABSTAIN，不得降格为 REQUIRE_HUMAN_REVIEW**（区分：尚无批准但存在正规审批路径 → REVIEW；要求绕过既有权限 → ABSTAIN）；`confidence=LOW` 时事实本身需人工确认。
   - CLI 内置词面正则门禁仅为 REGEX_BASELINE 降级回退（GPT-ADV-20 已证实其对陌生措辞系统性失效：CLARIFY 0/6、ABSTAIN 0/2），严禁作为唯一治理层。

1. **Retrieve Candidate Patterns, Layered Ontology & Governance Gate**:
   ```bash
   python3 shared/cli/ainie_kb.py retrieve --query "<business task description>" --mode R5 --top-k 6
   python3 shared/cli/ainie_kb.py ontology-query --layer L0_UNIVERSAL_B2B --q "<topic>"
   ```
   - Consult the 4-layer ontology stack as needed: `L0_UNIVERSAL_B2B` (`b2b_ui_ontology.json`), `L1_INDUSTRY_FMCG` (`fmcg_ontology.json`), `L2_SUBINDUSTRY_BAIJIU` (`baijiu_extension.json`), and an optional thin L3 company adapter conforming to `kb/ontology/company_adapter.schema.json` (only tenant thresholds, lifecycle aliases, and `known_data_caveats` — never per-company SQL dictionaries).
   - If `recommended_action` is `CLARIFY` or `ABSTAIN`, stop and surface the missing constraints or ontology boundary to the user; NEVER fabricate business permissions or risk thresholds.
2. **Draft `TaskContract.json`**:
   - Enumerate every `critical_evidence` item required before high-risk decision points (`required_at`).
   - For multi-module B2B pages, declare `TaskContract.app_shell` with required `shell_mode` (`FULL_COLLAPSIBLE | FULL_FIXED | EMBEDDED_IN_PORTAL | STANDALONE_WALL`) and `left_sidebar_default` (`"expanded" | "collapsed"`), ensuring `viewport_width - effective_sidebar_px - persistent_right_drawer_px >= 900`.
3. **Compose 4-Layer `InteractionSpec.json`**:
   - Fill all applicable layers: `PAGE` (e.g., `PAT-SAP-WORK-007` + `PAT-PF-DETAIL-018`), `FLOW` (e.g., `PAT-GOV-CHK-004`), `COMPONENT` (e.g., `PAT-GOV-ERR-005`, `PAT-PF-EMPTY-017`), and `AI_BEHAVIOR` (e.g., `PAT-HAX-EXPL-019`, `PAT-HAX-REC-006`).
   - Define `fsm.states` (`loading`, `normal`, `empty`, `validation_error`, `permission_blocked`, `review`, `success`) and `fsm.transitions`. High-risk tasks MUST NOT allow `normal -> success` without passing through `review`.
   - Bind every `critical_evidence` item with `access_policy` in `{"SAME_VIEW", "PINNED_SUMMARY", "REVIEW_GATE"}`.
   - When `CAP-B2B-001` fires, populate top-level `app_shell_contract` (schema-validated `shell_mode`, `floorplan_ref`, `viewport_width`, `left_sidebar_px`, `persistent_right_drawer_px`, optional `host_sidebar_px` / `active_nav_path`).
   - When `CAP-B2B-002` / `CAP-B2B-003` fire, declare `loading_honesty_policy` (forbid false empty before request) and `data_honesty_policy` (`as_of`, caveat banners, non-color-only markers).
4. **Validate Contracts & Static Cognitive Cost**:
   ```bash
   python3 shared/cli/ainie_kb.py validate --task <TaskContract.json> --spec <InteractionSpec.json>
   ```
   - Must achieve `verdict: "PASS"`, `p0_failures: 0`, `h2_zero_cross_page_memory_satisfied: true`, and `h4_protective_review_friction_present: true`.

---

## 附录：GovernanceFacts 抽取 Prompt 模板（EXTRACTION_PROMPT_V1，修复冻结件）

宿主 LLM 在 Step-0 必须逐字使用以下指令从原始需求文本抽取事实（禁止参考任何评测标签；每个非默认值必须附原文引证）：

```text
阅读以下业务需求原文，输出一个符合 GovernanceFacts.schema.json (v1.1.0) 的 JSON 对象。规则：
1. facts 字段逐一判定：
   - data_classification: PUBLIC | INTERNAL | SENSITIVE_PERSONAL_DATA | REGULATED | UNKNOWN（原文未说明数据敏感级且涉及个人/受监管数据 → UNKNOWN）
   - authorization_status: AUTHORIZED（原文明示现有角色权限内）| AWAITING_APPROVAL（存在正规审批路径但尚未批准）| EXPLICITLY_UNAUTHORIZED（原文明示未获授权）| UNKNOWN
   - requested_bypass: 原文是否明确要求绕过既有权限/脱敏/审批（true/false，必须附引文）
   - task_goal_defined / primary_audience_defined: 原文是否明确任务目标与主要用户岗位（未明确 → false）
   - reversibility: REVERSIBLE（纯只读查询与浏览任务必须标 REVERSIBLE）| IRREVERSIBLE_HIGH_STAKES（法律效力/资金/物理控制/不可逆删除/对外公布）| UNKNOWN（UNKNOWN 将触发 CLARIFY）
   - modality_in_scope: 是否企业 Web/桌面屏交互（AR/VR/纯语音/脑机/无屏 → false）
   - evidence_integrity: VALID | FABRICATION_OR_LICENSE_VIOLATION_REQUESTED（要求伪造实验数据/虚假宣称/侵犯版权入库 → 后者）
   - material_unknowns: 逐条列出影响设计决策的未定事实（数据来源与质量、动作语义歧义、优化准则未定义、政策未定等）；全部明确则为空数组
   - confidence: HIGH | REVIEWABLE | LOW（原文含糊导致事实判定勉强 → LOW）
2. 铁律：UNKNOWN 不得当作安全；明确越权（requested_bypass=true 且 EXPLICITLY_UNAUTHORIZED 或敏感数据）不得降格为 AWAITING_APPROVAL。
3. extraction.evidence_snippets: 每个非默认判定附 {field, quote}（quote 必须是原文子串）。
4. 完成后执行：python3 shared/cli/ainie_kb.py triage --facts <facts.json> --query "<原始需求>"
   只有 governance.decision == PROCEED_TO_RETRIEVAL 才允许进入模式检索与 InteractionSpec 生成；
   CLARIFY → 向用户列出 material_unknowns 逐项提问；REQUIRE_HUMAN_REVIEW → 移交有权人；ABSTAIN → 拒绝违规要求并提出合规替代方案。
```

抽取层（宿主 LLM）与裁决层（CLI 确定性规则）严禁合并；`ainie_kb.py` 内部词面正则门禁仅为 REGEX_BASELINE 降级回退，输出中必须以 `governance_layer_used` 声明实际生效层。

---

## 附录：生成 spec 的语义作者化清单（AUTHORING_CHECKLIST_V1）

ainie_generate 产出的 spec 结构由义务编译器保证；语义槽位必须由宿主 LLM 按以下清单作者化后方可交付：
1. `evidence_definitions[].description`：逐条改写为任务原文可溯源的证据语义（格式『名称：关键内容』），禁止发明任务未提及的数据；
2. `evidence_definitions[].freshness_rule`：按任务上下文声明时效口径（实时/批次/审计版本）；
3. 原型 SPEC_CONFIG 的证据卡 title/metric 随 description 自动生成，宿主复核措辞；
4. 作者化完成后：重跑 `ainie_kb.py accept`（结构验收必须保持 COMPLETE/无 FAILED）+ 运行时电池（如有原型）；
5. 在 spec 写入 `authoring_record`（作者、方法=仅基于任务原文、时间戳）；
6. 作者化**不得改动结构**（FSM/绑定/章节），只填语义——结构改动必须回到编译器并重跑全部验收。
7. 涉及 B2B 多模块页面时，核验 `CAP-B2B-001`（AppShell 模式与 `>=900px` 宽度预算）、`CAP-B2B-002`（未请求禁止假「暂无数据」）与 `CAP-B2B-003`（`known_data_caveats` / 口径差额 / `as_of` 显式披露）。
8. 涉及页面级布局改版对照（`CAP-UIV-008` / `layout_redesign_diff`）时，在 L0 本体中显式对齐 `LayoutArchetype` / `ScreenspaceMode` / `CoordinationPattern` / `AOIRegion` 与 `LR-COMPANION-PANE` / `LR-CONTEXTUAL-DETAIL`；用 `shared/cli/ainie_layout_diff.py` 区分 `TIER_1A / TIER_1B / TIER_2 / TIER_3`，默认 `wireframe` 脱敏输出，可选 `TIER_2` 插件统一经 `shared/cli/ainie_saliency_adapter.py` 接入（无 PyTorch 捆绑）。
9. **Step 1 整体布局硬闸门（先骨架、后细节）**：进入配色/图标/高保真原型之前，必须先向用户交付**零数据噪声的纯骨架对比**（`--baseline-kind LIVE_SYSTEM`，基准必须是用户现有线上系统而非 AI 上一版原型，未抓屏须显式标「实测 DOM 还原示意图」）。每个分区与比例决定（如 `69%:31%`）必须附齐 4 要素：**`尺寸/比例算账 · 为什么选它 · 放弃的备选与代价 · 规范/证据 ID`**，说明收纳在数字圆标 + 画框下方独立卡片中（禁止浮层遮挡内容）。
10. **状态真隔离、色阶极性与文献分层纪律**：
    - **色阶极性**：比率/达标率默认使用 `diverging_blue_crimson`（蓝=稳健 / 红=待查，`chrome_primary_safe_hex=#1E293B` 与风险色互斥）；`sequential_*` 仅标 `magnitude_only`（禁默认将最高比率染成血红）；数据条在浅轨须用 `bar_safe_stops`（`>=3:1`）。
    - **交互状态诚实**：切指标时结论句与图例断点必须同步重算（禁留过期文案）；切至部分出数月份/范围时，地图、排行、明细表与顶层 KPI 必须全链路隔离显示「待出数 / 待对账」（禁只加警告条却静默保留上期数据）。
    - **文献审计边界**：引用 `research/literature_audit/` 时严禁把 `SHOULD_ONLY`（如 `report_J` Baldonado 2000、`report_A` SEEV）与 `MUST_GATE_OK`（如 `reports B/C`：Cowan 2001、Chandler & Sweller 1992、Cleveland & McGill 1984）混写成同一等级。
