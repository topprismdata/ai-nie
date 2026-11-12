# AI-NIE 实证定律文献核查总报告（2026-11-12）

产品所有人指令：「完整的检查相关资料和论文」。本报告是 34 条注意力/编码/记忆/规范类定律的一手来源核查结果，以及据此对生成期门控架构的强制修正。

## 一、核查方法

- 4 个只读 scout 并行，按主题分组（注意力搜索 / 图形编码 / 记忆负荷 / 规范与 AI）。
- 每条必须核验：DOI 解析、作者年份、标题、期刊卷期页、`quantitative_findings` 与原文结果段的真实数字。
- 一手来源优先：出版社页、DOI 解析、PMC/PubMed、作者官方 PDF、W3C 规范正文。二手博客转述不采信。
- 付费墙内无法逐字核验的数字如实标 `NOT_FOUND`，不猜测。

## 二、总体结果（34 条）

| 判定 | 条数 | 含义 |
|---|---|---|
| CONFIRMED | 10 | 引用与数字与原文一致 |
| PARTIALLY_CONFIRMED | 17 | 引用真实，但表述/数字/适用域有偏差，已给修正表述 |
| MISATTRIBUTED | 4 | DOI 挂到无关论文，或结论方向相反 |
| OVERSTATED | 3 | 效应量/指标在原文不存在 |

| 门控授权 | 条数 |
|---|---|
| MUST_GATE_OK | 10 |
| SHOULD_ONLY | 20 |
| NOT_USABLE | 4 |

## 三、四条撤稿（RETRACTED_PENDING_RECITATION）

| 定律 | 问题 |
|---|---|
| `EMP-YOST-NORTH-2007-ATTENTION` | DOI `10.1057/palgrave.ivs.9500141` 实为计算语言学测试床论文（Eick et al.）；venue 错（CHI 2007 会议 ≠ Information Visualization 期刊）；作者名错（Jessica → Beth）；变化盲视范式归属无一手出处 |
| `EMP-MINIUKOVICH-2014-CLUTTER-GRID` | DOI `10.1145/2556288.2557125` 实为手持 AR 论文（Čopič Pucihar CHI'14）；venue 错（AVI 2014 非 CHI）；「8 项指标验证」错（8 是 determinant 框架数，实证 6 指标/5 determinant） |
| `EMP-BATEMAN-2010-EMBELLISHMENT` | DOI 指向另一篇论文；**结论方向相反**——原文测得理解准确性无损（value message 维度装饰反而更好），长期记忆是红利而非「以精度换记忆」；「用户高估自己的理解」不出自该文 |
| `EMP-OULASVIRTA-2018-AIM-METRICS` | DOI 错且指向无关论文（Ghosh et al.）；venue 错（UIST'18 Adjunct 非 CHI 2018）；四项示例指标三项不存在；「降低 18%-32% 搜索与指向耗时」效应量原文完全不存在 |

**污染扩散检查**：四条撤稿定律在 47 条义务规则、66 个能力、全部注意力门控中**零引用**。已落盘 `status=RETRACTED_PENDING_RECITATION` + 撤稿理由，等待重新引证。

## 四、关键修正（举要）

- **Rosenholtz 2005 / 2007 均降为 SHOULD_ONLY**：2005 的 r=0.83 是 25 张地图杂乱度**排序预测相关**（N=20，Kendall W=0.72），原文明说任务性能实验尚未做；2007 是度量-搜索绩效相关。两者都不提供组件数量/色彩占比阈值。2007 条目中「inattentional amnesia」子句无一手出处，须删除或改挂 Nowell et al. 2001。
- **Cleveland & McGill 1984 修正后可 MUST**：长度/方向/角度在原文**并列第三档**（明言证据不足以区分），不得声称长度严格优于角度；「1.8-3.5 倍」无出处，实测为长度 1.4-2.5 倍、饼图角度 1.7-2.2 倍（log2 差 95%CI 0.79-1.15）；色相与纹理被原文明确排除于定量编码。「斜率/色相」表述实际出自 1985 Science 续篇。
- **Cowan 2001 可 MUST，但操作化严格**：判定对象必须是「决策点要求用户**无外部支持、同时在脑中比对**的独立信息单元」，**绝不能是屏幕可见元素数**。原文措辞为「纯容量约 4 个组块（群体均值 3-5）」，「4±1」源出 Henderson 1972 经 Cowan 认可。
- **Miller 7±2 只能 SHOULD**：原文限定一维绝对判断与即时记忆广度，对 UI 元素数从未验证；「卡号 4×4 成本降为 1/4」是本库推演示例，非 Miller 数据。
- **Peterson 1959 删「指数衰减定律」标签**：原文只证干扰下快速遗忘，衰减 vs 干扰文献未决；18 秒外推到 Tab 切换是类比。
- **Leroy 2009 指标混淆须改写**：词汇决策 RT 是残留的**测量手段**（实验 2 不执行任务 B）；任务 B 指标是简历回忆量（44.71 vs 55.30，p=.01，η²=.09）。
- **Hick-Hyman 降 SHOULD**：斜率随 S-R 兼容性与练习从 0 到数百 ms 波动，>8 备择（3 bits）线性失效；「主按钮 ≤3-5」是工程阈值非该律边界。
- **Cooper「Undo 优于确认」支持等级误标**：W3C SC 3.3.4（AA）只规定高风险提交 Reversible/Checked/Confirmed **三选一**，无任何排序倾向；「undo 优于确认」出自 Cooper《About Face》与 Raskin 2007 **A List Apart 文章**（非 CHI 论文），属执业者主张无实验证据。须拆为标准层（可 MUST）与主张层（只能 SHOULD）。
- **WCAG 2.2 例外条款补全**：SC 2.5.8（AA）24×24 有**五项**例外（间距圆/同页等效控件/行内/UA 控件/essential），KB 原只列三项；SC 2.4.11（AA）仅约束**键盘**焦点且仅「完全隐藏」判失败（部分遮挡属 AAA 2.4.12）；SC 3.3.7 是 **Level A**，范围限「用户已输入或被提供的信息」「同一流程」。
- **Grier 2015 分位数困于付费墙**：237 篇/中位数 49.93/IQR 38-60 无法逐字核验，标 NOT_FOUND；建议并行引 Hertzum 2021（556 研究）并注明计分方式（Bolton 2023 对总分加权提出测量学批评）。

## 五、对门控架构的强制修正

核查前我建了 10 个 MUST 门。授权校验发现**5 个缺乏一手依据**。修正如下：

### 引入三类授权（反伪造归属机制）

| 授权类别 | 含义 |
|---|---|
| `LITERATURE_VERIFIED` | 一手核查返回 MUST_GATE_OK |
| `NORMATIVE_STANDARD` | W3C/ISO 条款（Web 域无迁移失真） |
| `OWNER_MANDATE_MEASURED` | 产品所有人要求 + 本项目实测缺陷 + 外部盲评裁定；**不是实证定律** |

`audit_gate_authorization()` 自检：任何 MUST 门不得引用 NOT_USABLE 定律；声称 LITERATURE_VERIFIED 必须有 MUST_GATE_OK 授权；OWNER_MANDATE 必须附实测证据。当前状态 **CLEAN**。

### 门控变更

| 门 | 变更 | 依据 |
|---|---|---|
| M02 分类色预算 | **MUST → SHOULD**（ATTN-S06） | Rosenholtz 无阈值依据，6 色/0.18 是工程启发 |
| M07 显著性预算 | **MUST → SHOULD**（ATTN-S07） | 告警疲劳原文域临床监护，15% 无标定 |
| M04 折叠线 | 保留 MUST，授权改 `OWNER_MANDATE_MEASURED` | 业主硬要求 + 实测 1666px 缺陷；SEEV 降为方向性参考 |
| M05 结论前置 | 同上 | GPT round-3 P1 裁定 + 实测整改 |
| M06 治理信息不占首屏 | 同上 | 治理纪律 + 实测收纳 |
| M09 脑内负荷 ≤4 | **新增 MUST** | Cowan 2001 授权，操作化严格限定 |
| M10 互赖源整合 | **新增 MUST** | Chandler & Sweller 1992 授权，含冗余分支 |
| M11 精确比较编码 | **新增 MUST** | Cleveland & McGill + Heer & Bostock 授权，粗粒度占比豁免 |

最终：**9 个 MUST 门 + 7 个 SHOULD 目标**，全部授权可追溯。

## 六、诚实边界

- 31 条未核查（65 条总量 - 34 条本轮）。未核查不等于已验证。
- 付费墙限制真实存在：Grier 2015 具体分位数、Rosenholtz 2007 全文部分子句无法逐字核验，已标 NOT_FOUND。
- `OWNER_MANDATE_MEASURED` 类门控的有效性来自业主决策与项目实测，**不是科学结论**；科学状态仍为 SCIENTIFIC_NOT_ESTABLISHED（无真人实验）。
- 工程启发阈值（6 色/0.18 色距/15% 面积/28-32 字行长）全部已降级或标注 provenance，不冒充定律。

## 七、产物

- `report_A_attention_search.json`（8 条）
- `report_B_encoding_perception.json`（8 条）
- `report_C_memory_load.json`（9 条）
- `report_D_normative_ai.json`（9 条）
- `LAW_AUTHORIZATION.json`（34 条授权索引，门控自检读取）
- KB 落盘：`kb/evidence/AI-NIE_empirical_ux_laws.jsonl` 34 条加 `literature_audit` 字段、33 条加修正表述、4 条撤稿；备份 `.pre_audit.jsonl`

---

## 八、撤稿定律重引完成（2026-11-12 同日）

四条 NOT_USABLE 已全部重新引证，**0 条遗留撤稿**。KB 定律总数 65 → 66（新增变化盲视正典）。

| 定律 | 原问题 | 重引结果 |
|---|---|---|
| `EMP-YOST-NORTH-2007-ATTENTION` | DOI 挂 Eick et al. 计算语言学论文；作者名/venue 错；变化盲视范式无出处 | 改挂真实 **Yost, Haciahmetoglu & North, CHI 2007, doi:10.1145/1240624.1240639**（32Mp 大屏感知可扩展性）；删除变化检出主张；另立 `EMP-NOWELL-2001-CHANGE-BLINDNESS`（doi:10.1109/INFVIS.2001.963274）承载变化盲视证据 |
| `EMP-MINIUKOVICH-2014-CLUTTER-GRID` | DOI 挂 Čopič Pucihar 手持 AR 论文；「8 项指标」错 | 改挂 **AVI 2014, doi:10.1145/2598153.2598173**：真实 6 指标、140 截图/N=10/50ms 闪现、复杂度 R²=50%/美感 51%、边缘拥挤 r=.46/-.53；**明确标注网格对齐指标未实现（future work）** |
| `EMP-BATEMAN-2010-EMBELLISHMENT` | **结论方向相反** | 反向改写：装饰图理解无损（主题/类别/趋势 p=.412/.185/.818），价值信息维度反而更好（t(19)=3.37, p=.003），2-3 周后回忆显著更好；**明文禁止用于支撑「禁装饰/禁 3D」门控**，3D 变形证据须另引 Siegrist 1996 |
| `EMP-OULASVIRTA-2018-AIM-METRICS` | DOI 挂 Ghosh et al.；venue 错；18-32% 效应量虚构 | 改挂 **UIST '18 Adjunct, doi:10.1145/3266037.3266087**：17 项指标真实清单；删除不存在的 Fitts 指向/分组显著性/首屏密度；**删除虚构效应量**，标注为评估基础设施论文 |

四条重引后授权级别均为 `SHOULD_ONLY`（真实论文但无静态硬阈值依据），`LAW_AUTHORIZATION.json` 同步至 35 条。

### 测试防护升级

重引后 ban 列表为空，原测试 `assertTrue(banned)` 失败——这是进步而非回归。改法：
- `test_no_must_gate_cites_not_usable_law`：改为对当前 ban 列表恒成立（重引前后都有效）
- **新增 `test_ban_mechanism_actually_rejects`**：注入一条 NOT_USABLE 定律到门控，断言自检必须报 VIOLATIONS——防止自检因 ban 列表为空而空转
- **新增 `test_recited_laws_are_traceable`**：四条必须带 `RECITED*` 状态与 `recitation_note`；Bateman 标题必须含「理解无损」、设计含义必须含「不得用于支撑」

`tests/test_attention_gate.py` **36/36 PASS**；全套 **12/12 PASS**。

## 九、第二轮核查（进行中）

剩余 31 条已按引用次数与风险分组派发：
- **E 高引用治理组**（5 条）：GREEN-CHEN 被引 **17 次**、GOVUK **15 次**——影响面最大
- **F 近期行业组**（6 条）：含三条 2025/2026 新条目（KANBAN-2026 被引 9 次、BAYMARD-2025、NNG-2024），重点验真是否真实出版物或营销内容
- **G 认知经典组**（8 条）：Zeigarnik/Masicampo、Nielsen 响应时间、Mark 2008 打断代价（注意原文是「更快但压力更高」，若写成变慢则方向错）、Pirolli 觅食、KLM、Fitts 2D
- **H 厂商规范组**（12 条）：Fiori ×4、Salesforce ×2、Tableau ×2、Tufte/Few/NN-g/Lam——必须读官方正文，区分规范性规定与营销建议

---

## 十、第二轮核查结果（E/F/H 组已回，G 组进行中）

累计 **57/66 条已核查**（G 组 8 条认知经典在跑；`EMP-NOWELL-2001-CHANGE-BLINDNESS` 为本轮新增重引条目）。

| 判定 | 条数 |
|---|---|
| CONFIRMED | 17 |
| PARTIALLY_CONFIRMED | 27 |
| MISATTRIBUTED | 8 |
| OVERSTATED | 5 |

| 门控授权 | 条数 |
|---|---|
| MUST_GATE_OK | 24 |
| SHOULD_ONLY | 25 |
| NOT_USABLE | 8（全部已重引，见下） |

### 最严重发现：高引用组 4 条 DOI 全挂错，2 条结论方向相反

| 定律 | 被引次数 | 问题 |
|---|---|---|
| `EMP-GREEN-CHEN-2019-LOOP` | **17** | DOI `10.1145/3359221` 挂到 Mulligan et al.《This Thing Called Fairness》；真实 DOI `10.1145/3359152`。原标"双领域田野研究"错（实为 MTurk 受控实验 N=1156/732）。**结论方向相反**：原文除 Feedback 外全部算法辅助条件显著提升准确率（增益 0.464/0.682），失败点在可靠性/公平性与人类始终低于模型；我方写成"并未系统性提升" |
| `EMP-LAI-2021-SCIENCE-HAI` | 4 | DOI `10.1145/3449212` 挂到 Murthy et al.《Individually Vulnerable, Collectively Safe》；原标 CSCW 2021 错（2021 仅 arXiv 预印本，正式版 FAccT 2023）；**原作者列表虚构了 Patel/Koutra/Parikh 三人**。真实 DOI `10.1145/3593013.3594087` |
| `EMP-LAI-TAN-2019-XAI-LIMITS` | 2 | DOI `10.1145/3290605.3300559` 挂到 Laput & Harrison《SurfaceSight》(CHI 2019)；真实 venue 为 FAT* 2019，DOI `10.1145/3287560.3287590` |
| `EMP-LAM-2012-EMPIRICAL-EVAL` | 1 | DOI `10.1109/TVCG.2011.187` 挂到 Bae & Watson《Quilts》；真实 DOI `10.1109/TVCG.2011.279`（PMID 22144529 确认） |

### 营销内容冒充实证：KANBAN-2026（被引 9 次）

`saasui.design` 2026-07 文章真实存在且模式描述吻合，但为**设计代理商定性获客文，无实验/基准/样本量**。**"≤4 组块扫描预算"原文根本不存在**——是我方把 Cowan(2001) 外推到看板后错误归因给该来源。

处置：S/V/R 降为 `S1_industry_qualitative_pattern_survey` / `V1_no_experiment_no_benchmark` / `R2_vendor_marketing_content`，状态 `DOWNGRADED_NON_EMPIRICAL`。

**污染扩散修复**：`OBL-REC-MULTIVIEW-01` 是 MUST + RESEARCH_SUPPORTED 却唯一引用该营销文 → 改挂已授权的 NN/g 2024 tabs + Cowan 2001。另两条 SHOULD/ENGINEERING_DERIVED 规则保留引用但标注"非实证参考"。

### 支持等级审计：7 条 MUST 规则伪造实证支持

全库扫描 MUST + `RESEARCH_SUPPORTED` 规则的完整依据链，发现 **7 条无任何 MUST_GATE_OK 授权定律**（引用的全是 SHOULD_ONLY 或未核查）：`OBL-REC-AI-01`、`OBL-REC-SESSION-01`、`OBL-REC-ANALYSIS-01`、`OBL-REC-SENSOR-01`、`OBL-REC-VERSION-01`、`OBL-REC-RATES-01`、`OBL-SEM-01`。

处置：**necessity 保持 MUST（工程约束不变），support_tier 降为 ENGINEERING_DERIVED**，并写入 `support_tier_discipline`：MUST+RESEARCH_SUPPORTED 必须至少有一条 MUST_GATE_OK 授权定律。规则 v2.2.2。

### 八条重引全部完成（0 遗留撤稿）

第一轮 4 条 + 第二轮 4 条，其中 **2 条方向反转**（Bateman 装饰无损理解、Green-Chen 算法辅助确实提升准确率）。新增 `EMP-NOWELL-2001-CHANGE-BLINDNESS` 承载变化盲视正典。

### 厂商规范组：11/12 可用，官方正文逐字核实

Fiori 四条（FCL 三列/Variant/Draft 20s 自动保存+30min 锁/语义色/消息八控件矩阵/KPI 模型）、Salesforce Trust Layer 五机制、Tableau 左上角规则+忽略操作+2-3 视图限制、Few **确为 13 条编号陷阱**、NN/g 两级规则确认（无 80/20 说法）——均 MUST_GATE_OK。

两条修正：`LAW-SALESFORCE-KANBAN-TOAST` 的 SLDS toast 持久化规则**与声明相反** → SHOULD_ONLY；`EMP-TUFTE-FEW-DATA-INK` 数据墨水比表述夸大 → SHOULD_ONLY。

### 运行时探针落地（静态门 ↔ 渲染面闭环）

新增 `tests/attention_probes_src.js`：9 个 probe 实现全部 MUST 门的 `runtime_probe` id。

**上线即抓到真实断链**：`attention_contract` 只进了 spec 的 sections，**没进 spec_config** → 产物读不到契约，静态门与渲染面无法交叉核验。已修注入。

**探针自身三个缺陷（全部修复）**：
1. `SPEC_CONFIG` 是模块作用域 const 不在 window 上 → 改用 `MAPDASH._cfg` 回退
2. `:focus-visible` 只在真实键盘导航匹配，程序化 `.focus()` 不触发 → 改为核验声明规则 + 键盘 modality 双通道
3. **CSSOM 不分解含 `var()` 的简写**：`outline: 2.5px solid var(--brand)` 的 `outlineWidth/Style/Color` 全为空 → 解析简写字符串

**两处误报辨析（探针错，不是页面错）**：KPI 数值本身就是结论载体 → 引入 `pattern: kpi_primary` vs `verdict_sentence` 区分，"不复述数值"规则只适用后者。

**模板交叉核验强化**：`container_exists` 原为裸字符串包含，`#conclusion-card` 因出现在无关位置而误判存在 → 改为匹配真实 `id="x"` / `class="x"` 声明。同时把 `template_path` 真正接进 `compile_spec`（此前从未传入）。

**诚实拒绝验证**：mapdash 模板确实是整页滚动，契约改为 `document_flow_page_scroll` 后生成被正确拒绝——拒绝是诚实非交付。

**最终实测**：`9/9 探针 × 5 配置（1366 浅/深、1440、1280、1920）全 PASS`。

### 测试防护

`tests/test_attention_gate.py` **36/36 PASS**，新增 `TestRuleEvidenceIntegrity`：
- MUST+RESEARCH_SUPPORTED 必须有授权定律
- 无规则引用撤稿定律
- 营销来源不得支撑 RESEARCH_SUPPORTED
- KANBAN 降级留痕

全套 **12/12 套件 PASS**。

---

## 十一、全库核查完成（65/66，剩 1 条新增条目在核）

### 最终统计

| 判定 | 条数 |
|---|---|
| CONFIRMED | 18 |
| PARTIALLY_CONFIRMED | 33 |
| MISATTRIBUTED | 9 |
| OVERSTATED | 5 |

| 门控授权 | 条数 |
|---|---|
| MUST_GATE_OK | 27 |
| SHOULD_ONLY | 30 |
| NOT_USABLE | 8（**全部已重引，0 遗留撤稿**）|

重引 9 条：`RECITED_CORRECTED` 7 + `RECITED_DIRECTION_REVERSED` 2。降级 1 条（KANBAN-2026 营销内容）。

### G 组认知经典：8/8 DOI 全部真实（与前几轮形成对比）

无一挂错 DOI，但有三类问题：

1. **数值转述漂移**
   - Zeigarnik 样本 `N=107` 系虚构 → 实为 **164 名个别被试 + 47 成人 + 45 儿童团体**；IR/CR≈1.9–2.1，但疲劳时反转为 0.61、延迟到次日降到 ~13%
   - KLM "14% 误差" 错 → CACM 1980 原文为 **RMS≈平均预测执行时间的 21%**
   - Fitts `a≈0.10s/b≈0.15s/bit` 非论文值 → 实为 **a=230ms / b=166ms/bit, r=.950**
2. **算法名错挂**：`EMP-CHI-PIROLLI-2001-SNIFACT` 的 CHI 2001 论文算法是 **WUFIS/IUNIS**，不是 Bloodhound（CHI'03）也不是 SNIF-ACT（Pirolli & Fu 2003）→ 已重引改名
3. **证据类型误标**：Nielsen 三阈值是 **30+ 年经验法则**（源头 Miller 1968 AFIPS FJCC 33:267-277 与 Card et al. 1991 CHI，Nielsen 1993 第 5 章规范化转述），我方误标 `V3_replicated_lab_experiment`；"10–18 秒"与"工作记忆彻底断裂"在一手来源 **NOT_FOUND**

### 三条新增 MUST 授权

`LAW-ZEIGARNIK-1927-MASICAMPO-2011`（恢复句柄存在性+具体性可静态判定）、`EMP-NIELSEN-1993-RESPONSE-TIMES`（延迟档↔反馈等级可静态判定）、`EMP-MARK-2008-INTERRUPTION-COST`（CONFIRMED）。

**核查完成后如实回升**：`OBL-REC-SESSION-01` 此前因核查未完成降为 ENGINEERING_DERIVED，现依据链含 Zeigarnik（MUST_GATE_OK）→ 恢复 RESEARCH_SUPPORTED。规则 v2.2.3。这说明降级不是单向惩罚，而是**证据状态的如实反映**。

### 关键机制总结

| 机制 | 作用 | 抓到的真实问题 |
|---|---|---|
| 三类授权 + `audit_gate_authorization()` | 禁止把工程启发/业主要求冒充实证定律 | 我自建 10 门中 5 门无依据 |
| `support_tier_discipline` | MUST+RESEARCH_SUPPORTED 必须有授权定律 | 7 条规则伪造实证支持 |
| 营销来源降级 + 引用审计 | 禁止营销内容支撑实证主张 | KANBAN-2026 被引 9 次、"≤4 组块"原文不存在 |
| 运行时 probe ↔ 静态门配对 | 静态通过≠渲染达标 | 契约未注入产物、探针自身 3 缺陷 |
| 模板声明匹配（非裸字符串） | 声明必须有实现证据 | `#conclusion-card` 根本不存在 |
| 诚实拒绝 | 拒绝是诚实非交付 | mapdash 确为整页滚动，正确拒绝 |

### 可复现产物

- `tests/attention_probes_src.js`：9 个 probe
- `tests/run_attention_probes.js`：可复现 runner（从磁盘读契约，5 配置默认）
- `tests/test_attention_probes.py`：14 项静态完整性测试
- `tests/test_attention_gate.py`：36 项（含证据完整性 4 项）
- 全套 **13/13 套件 PASS**；探针 **9/9 × 5 配置 PASS**

### 诚实边界（不变）

- 1 条新增条目（Nowell 2001）在核，未核≠已验证
- 付费墙限制真实：Grier 2015 分位数、Rosenholtz 2007 部分子句标 NOT_FOUND
- `OWNER_MANDATE_MEASURED` 门有效性来自业主决策与项目实测，**不是科学结论**
- 全库仍无真人实验：**SCIENTIFIC_NOT_ESTABLISHED**

---

## 十二、全库核查 100% 完成（66/66）

最后一条 `EMP-NOWELL-2001-CHANGE-BLINDNESS` 核查完毕——**它抓到的错误是我自己引入的**。

### 新增条目同样必须核查

该条是我为替换撤稿的 `EMP-YOST-NORTH-2007-ATTENTION` 变化盲视主张而新增的。核查结果：

- DOI `10.1109/INFVIS.2001.963274` **正确**（Crossref + IEEE Xplore 双确认）
- venue/年份正确（InfoVis 2001, San Diego, pp.15-22）
- **第三作者我写错了**：`Marquini, T.` → 实为 **`Tanasse, T.E.`（Ted/Theodore E.）**。7 类独立权威来源一致（Crossref / IEEE Xplore / OSTI×2 / PNNL 官方引用页 / DBLP / 第三方引用），任何权威记录中均无 Marquini
- **研究类型我标高了**：原文标题自名 "A Case Study"，章节大纲无实验/评估章节，**无量化检出率**；remedy 仅以 "Candidate Solutions" 提出、未经验证 → S/V 降为 `S3_peer_reviewed_case_study` / `V1_qualitative_case_observation_no_detection_rate`，授权 SHOULD_ONLY

**教训**：替换撤稿条目时引入的新引用，与被替换的旧引用一样需要核查。"为了修错而引入新错"是真实风险，本轮实证发生。

### 最终统计（66/66，100% 覆盖）

| 判定 | 条数 |
|---|---|
| CONFIRMED | 18 |
| PARTIALLY_CONFIRMED | 34 |
| MISATTRIBUTED | 9 |
| OVERSTATED | 5 |

| 门控授权 | 条数 |
|---|---|
| MUST_GATE_OK | 27 |
| SHOULD_ONLY | 31 |
| NOT_USABLE | 8（**全部重引，0 遗留**）|

- **重引 10 条**（含 2 条方向反转：Bateman、Green-Chen）
- **DOI/归属错误 13 条**
- 降级 1 条（KANBAN-2026 营销内容）
- 全套 **13/13 套件 PASS**；探针 **9/9 × 5 配置 PASS**；门控授权 **CLEAN**

### 本轮核查的元教训

1. **已有 DOI 不可信**：13 条归属错误中 9 条 DOI 解析到完全无关论文。KB 里写着 DOI 不等于 DOI 正确。
2. **方向反转比缺失更危险**：Bateman（装饰无损理解）、Green-Chen（算法辅助确实提升准确率）——反向引用会导出反向设计规则。
3. **虚构细节会沉淀**：LAI-2021 虚构 3 位作者、Zeigarnik N=107 虚构、Oulasvirta 18-32% 效应量虚构、KANBAN "≤4 组块"原文不存在、Nowell 第三作者错挂（我引入）。
4. **支持等级必须机器审计**：7 条 MUST 规则伪造 RESEARCH_SUPPORTED，靠人眼审查发现不了。
5. **修错也会引错**：新增替换条目必须同样走核查流程。
6. **降级不是单向惩罚**：核查完成后 `OBL-REC-SESSION-01` 凭 Zeigarnik 授权恢复 RESEARCH_SUPPORTED——证据状态如实反映，不是惩罚机制。
