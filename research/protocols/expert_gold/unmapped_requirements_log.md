# UNMAPPED Requirements 登记台账（v0.2 模板）

> 依据：`research/protocols/EXPERT_GOLD_STANDARD_PROTOCOL_v0.2.md` §2.2/§2.4（铁律 6）。
> 用途：登记**专家提出但 CAP 能力分类学无对应项**的需求。这是分类学覆盖缺口的直接证据——**绝不丢弃、绝不当作"专家未提出"、禁止为凑映射强行归入语义不符的 CAP**。
> 命名：逐任务一份 `unmapped_requirements_log_TB-XX.md`，或批次单一台账按任务分节（由协调人指定并全程一致）。
> 下游：批次汇总的 `unmapped_ratio` 必须写入批次报告正文；全部 OPEN/CONFIRMED_UNMAPPED 条目作为 TaxonomyV2 扩容输入。

## 一、字段说明（每条目必填；空缺须写"无"或"N/A"，不得留白）

| 字段 | 说明 |
|---|---|
| `entry_id` | 唯一编号 `URM-TB-XX-NN`（NN 为该任务内序号，从 01 起） |
| `task_id` | 任务编号 TB-XX |
| `expert_id` | 提出该需求的盲评专家代号 |
| `expert_quote_verbatim` | 专家自由文本**逐字原文摘录**（不得改写、翻译、概括；省略处用 … 标注）。引用自资产一（Free-text Gold），本台账不拥有语义裁决权 |
| `mechanism_level` | 专家对该机制标注的级别，原样转录：MUST / CONDITIONAL / OPTIONAL / FORBIDDEN / 存疑 |
| `context_note` | 原文在专家应答中的位置（文件名 + 章节/条目序号），便于回溯资产一 |
| `candidate_caps_considered` | 曾考虑的候选 CAP 编码及**逐个排除理由**（例：`CAP-EXS-001：排除——专家要求的是跨视图同口径的数据时效标注，非审批状态机`）；无候选写"无任何语义相近 CAP" |
| `gap_type` | 缺口类型，按 GPT 八盲区枚举：`数据语义与时效` / `多用户并发` / `多租户权限范围` / `异步分布式` / `搜索工作台` / `任务流转协作` / `可访问性与本地化` / `人机协作` / `其他`（选"其他"须一句话说明） |
| `proposed_capability_draft` | 编码员起草的**候选能力名 + 一句话 observable_acceptance**（仅供 TaxonomyV2 参考，非正式能力，不进入 kb） |
| `coder` | 登记编码员代号 |
| `date` | 登记日期 YYYY-MM-DD |
| `status` | `OPEN`（待仲裁）/ `CONFIRMED_UNMAPPED`（仲裁确认无对应 CAP）/ `RECLASSIFIED`（仲裁改判映射到某 CAP：须回写 capability_coding_sheet v2 并在仲裁记录留痕）/ `DISPUTE`（无法形成一致 → 入争议台账，不入 Gold） |
| `arbitration_ref` | 相关仲裁记录号 `ARB-TB-XX-NN`（无则写"无"） |

## 二、条目列表（每条一个小节；模板如下，复制使用）

### URM-TB-__-__
| 字段 | 值 |
|---|---|
| entry_id | URM-TB-__-__ |
| task_id | TB-__ |
| expert_id | [专家代号] |
| expert_quote_verbatim | [逐字摘录] |
| mechanism_level | [MUST/CONDITIONAL/OPTIONAL/FORBIDDEN/存疑] |
| context_note | [expert_response/TB-XX_expertY.md §② 第 N 条] |
| candidate_caps_considered | [候选 CAP 与排除理由；或"无任何语义相近 CAP"] |
| gap_type | [八盲区枚举之一] |
| proposed_capability_draft | [候选能力名 + 一句话验收] |
| coder | [代号] |
| date | [YYYY-MM-DD] |
| status | OPEN |
| arbitration_ref | 无 |

## 三、批次汇总（批次揭盲分析前由协调人填写并冻结）
- 专家提出机制总条数（资产二映射成功 + 本台账条目）：______
- UNMAPPED 条数（CONFIRMED_UNMAPPED + DISPUTE 中属 UNMAPPED 性质的条目，分别计数）：______
- **unmapped_ratio = UNMAPPED 条数 / 专家提出机制总条数 = ______%**（逐任务与批次两级）
- 按 gap_type 分布：______
- RECLASSIFIED 条数与去向 CAP：______
- DISPUTE 条数（与争议台账交叉核对）：______

## 四、报告纪律（与协议 §2.4 一致）
1. UNMAPPED 条目**不进入机制覆盖分母**（无 CAP 可映射），引擎不得对其计分；
2. unmapped_ratio 必须出现在批次报告正文与 RELEASE_NOTES 阴性/缺口记录中；
3. 任何报告中不得出现"专家仅提出 N 条机制"而漏计 UNMAPPED 条数的口径；
4. TaxonomyV2 扩容落盘后，协调人须对照本台账复核：已覆盖条目标记 RECLASSIFIED 并登记映射，剩余条目保持 UNMAPPED 状态。
