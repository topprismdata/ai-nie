# 证据与边界

**本文解决什么问题**：把 AI-NIE 的证据强度、已纠正的错误、以及尚未证明的事情，一次性讲清楚，供外部评审、研究者与产品负责人独立判断。

**适用范围**：本项目全部对外主张。
**非适用范围**：本文不构成任何有效性认证，也不替代真人实验。

**版本**：RC3.2 · commit `21bad41` · 2026-11-12

---

## 1. 一句话结论

> AI-NIE 已经证明的是**工程可执行性与知识治理纪律**；尚未证明的是**对人类认知与决策的实际效果**。

| 已证明 | 尚未证明 |
|---|---|
| 规则能被编译期强制执行，违反即拒绝生成 | 这些规则改善了真人的注意分配或决策质量 |
| 知识库经过一手文献核查并留痕纠错 | 知识库的科学有效性 |
| 静态门与运行时探针在真实渲染面一致 | 在所有设备、数据与场景下都成立 |
| 真实任务的全成本可被逐条记账 | AI 相对人工节省了多少时间 |

---

## 2. 文献核查：方法与结果

### 2.1 方法

66 条实证主张，**66/66 完成一手来源核查**（100% 覆盖）。分 9 组派并行只读子代理，每条核验五项：

1. **DOI 解析**——Crossref / 出版社页返回的标题作者是否就是声称的论文
2. **作者 / 年份 / venue / 卷期页**——逐一比对，检查作者列表是否被虚构
3. **结论方向**——原文说的是 A 还是非 A
4. **数字**——样本量、效应量、相关系数、百分比
5. **研究类型**——受控实验 / 案例研究 / 综述 / 营销内容

来源优先级：Crossref、出版社页、PMC/PubMed、作者官方 PDF、标准正文。**二手博客对论文的转述不采信**。付费墙内无法逐字核验的数字标 `NOT_FOUND`，不猜测。

### 2.2 结果

| 判定 | 条数 | 占比 |
|---|---|---|
| CONFIRMED | 18 | 27.3% |
| PARTIALLY_CONFIRMED | 34 | 51.5% |
| MISATTRIBUTED | 9 | 13.6% |
| OVERSTATED | 5 | 7.6% |

**全覆盖不等于全部证实。仅 27.3% 完全确认。**

授权分布（判据：一手确认 + 生成前可静态判定 + 迁移无失真，三者全满足才 MUST_GATE_OK）：

| 授权 | 条数 | 含义 |
|---|---|---|
| MUST_GATE_OK | 27 | 可作编译期硬约束 |
| SHOULD_ONLY | 31 | 只能作生成后精修目标 |
| NOT_USABLE | 8 | 不可用；**已全部重引，0 遗留撤稿** |

![文献核查结果分布](../design/diagrams/AINIE-F03-LITERATURE-AUDIT.svg)

### 2.3 归属错误的类型学（18 条）

按危害程度降序：

**① 结论方向反转（2 条）——最危险**

反向引用会导出**反向设计规则**，比缺失引用有害得多。

| 定律 | 我方原表述 | 原文实际 |
|---|---|---|
| Bateman et al. 2010（CHI, doi:10.1145/1753326.1753545） | 装饰性图表损害理解准确性 | 理解**无损**（主题/类别/趋势 p=.412/.185/.818），价值维度反而更好（t(19)=3.37, p=.003），2–3 周后回忆显著更好 |
| Green & Chen 2019（CSCW, doi:10.1145/3359152） | 算法工具并未系统性提升决策质量 | 除 Feedback 外**全部处理显著优于基线**（增益 0.464 / 0.682）；失败点在可靠性与公平性，且人类始终低于模型单独表现 |

处置：反向改写 + 明文标注禁止用途（Bateman 不得用于支撑「禁装饰」门控）。

**② DOI 解析到无关论文或不解析（14 条）**

| 定律 | 被引次数 | DOI 实际指向 |
|---|---|---|
| Green & Chen 2019 | **17** | Mulligan et al.《This Thing Called Fairness》 |
| Lai et al. 2021 | 4 | Murthy et al.《Individually Vulnerable, Collectively Safe》 |
| Lai & Tan 2019 | 2 | Laput & Harrison《SurfaceSight》 |
| Lam et al. 2012 | 1 | Bae & Watson《Quilts》 |
| Yost & North 2007 | — | 计算语言学测试床论文 |
| Miniukovich 2014 | — | 手持 AR 论文 |
| Oulasvirta 2018 | — | Ghosh et al.《Safety vs. Surveillance》 |
| Bateman 2010 | — | 另一篇论文 |
| Heer & Bostock 2010 | — | Li, Dey & Forlizzi《A Stage-Based Model of Personal Informatics Systems》 |
| Nowell 2001 | 新增 | DOI 正确，但第三作者错挂（见 ③） |

**这是系统性问题，不是偶发。** KB 里写着 DOI 不等于 DOI 正确。

**③ 虚构细节**

- Lai 2021 作者列表**虚构 3 位作者**（Patel / Koutra / Parikh）
- Zeigarnik `N=107` 虚构 → 实为 164 名个别被试 + 47 成人 + 45 儿童团体
- Oulasvirta「降低 18–32% 搜索与指向耗时」**原文完全不存在**
- Nowell 2001 第三作者写成 `Marquini` → 实为 **`Tanasse, T.E.`**（7 类权威来源一致）

最后一条值得单独说明：**它是主 agent 为替换撤稿条目而新增引用时自己引入的错误**。修错会引错，因此新增条目必须同样送核。

**第 14 条（Heer & Bostock）更值得记录**：分组核查 scout 明确判定该条「引用无误」，属**漏检**。它是在 GPT 顾问主笔理论文档时被发现，并经 Crossref 双验证确认：

- `10.1145/1753326.1753409` → Li, Dey & Forlizzi《A Stage-Based Model of Personal Informatics Systems》
- `10.1145/1753326.1753357` → Heer & Bostock《Crowdsourcing graphical perception》（正确）

**方法论含义**：单轮分组核查不足以穷尽错误；不同角色（工程方 / 顾问）在不同任务上下文中的交叉复核，能发现前一轮的漏检。这也是本项目保留外部顾问而非自评的原因之一。

**第三层：Crossref 全库机器复验（又抓出 4 条）**

在建立 `references/fetch_references.py --verify-all` 后，对全库 54 个 DOI 逐一解析，发现**顾问与人工核查都漏掉的 4 条**：

| 定律 | 错误 DOI | 实际解析到 | 正确 DOI |
|---|---|---|---|
| Bateman 2010 | `10.1145/1753326.1753545` | Lackaff《Propitious aggregation》 | `10.1145/1753326.1753716` |
| Shneiderman 1996 | `10.1109/2.546611` | Adve & Gharachorloo《Shared memory consistency models》 | `10.1109/VL.1996.545307` |
| Bertin 1967 | `10.1515/9783110816938` | Hippel《Kreuz- und Querzüge des Ritters》（德语文学） | 原书无 DOI，改挂英译本书评 `10.1080/00690805.1987.10438353` |
| Palmer 共同区域 | `10.1111/1467-9280.1994.tb00384.x` | **不解析** | `10.1016/0010-0285(92)90014-S`（Palmer 1992 独著） |

两条最值得记录：

1. **Bateman 那条是我"重引"时写错的**——修错引入了新错，而且是在已声明"已重引"之后。**重引本身必须机器复验。**
2. **Palmer 那条是"报告对了、数据没改"**——分组核查报告早已写明正确 DOI 与"Palmer & Rock 1994 实为 uniform connectedness 论文"，但 `source_url` 未同步。**报告与数据必须双向校验。**

由此新增常驻测试 `tests/test_reference_integrity.py`（15 项）：已知坏 DOI 黑名单回归守卫、正确 DOI 就位断言、重引留痕、DOI 提取全角标点处理、抓取器付费墙拒绝、缓存 gitignore 断言、文献库覆盖率。

**三层复核的产出对比**：分组人工核查 → 顾问交叉复核（+1）→ 机器全库复验（+4）。**机器复验成本约 3 分钟，抓到的错误比前两层加起来还多。**

**④ 外推错误归因**

`EMP-KANBAN-2026-WIP-SCAN` 被引 **9 次**，来源是设计代理商的定性获客文（saasui.design，2026-07），无实验、无基准、无样本量。**「≤4 组块扫描预算」原文根本不存在**——是把 Cowan (2001) 的工作记忆容量外推到看板卡片后，错误归因给了该博客。

处置：S/V/R 降为 `S1_industry_qualitative_pattern_survey` / `V1_no_experiment_no_benchmark` / `R2_vendor_marketing_content`，状态 `DOWNGRADED_NON_EMPIRICAL`。

**⑤ 证据类型误标**

- Nielsen 响应时间三阈值被标「复现实验」→ 实为 **30+ 年经验法则**（源头 Miller 1968 AFIPS FJCC 33:267-277 与 Card et al. 1991 CHI，经 Nielsen 1993 第 5 章规范化）；「10–18 秒」在一手来源 `NOT_FOUND`
- Nowell 2001 被标受控实验 → 原文标题自名 "A Case Study"，无量化检出率，remedy 仅 "Candidate Solutions"

**⑥ 数值漂移**

| 项 | 我方原值 | 原文值 |
|---|---|---|
| KLM 预测误差 | 14% | RMS ≈ 平均预测执行时间的 **21%** |
| Fitts 系数 | a≈0.10s / b≈0.15s/bit | **a=230ms / b=166ms/bit, r=.950** |
| Cleveland & McGill 误差倍数 | 1.8–3.5 倍 | 长度 **1.4–2.5** 倍、饼图角度 **1.7–2.2** 倍 |
| Cleveland & McGill 层级 | 长度严格优于角度 | 长度/方向/角度**并列第三档**，原文明言证据不足以区分 |

### 2.4 支持等级审计：7 条规则伪造实证支持

全库扫描 `MUST` + `RESEARCH_SUPPORTED` 规则的完整依据链，发现 **7 条无任何 MUST_GATE_OK 授权定律**（引用的全是 SHOULD_ONLY 或当时未核查）。

处置：**necessity 保持 MUST**（工程约束不变），`support_tier` 降为 `ENGINEERING_DERIVED`。纪律写入规则文件：MUST + RESEARCH_SUPPORTED 必须至少有一条 MUST_GATE_OK 授权定律。

**降级不是单向惩罚**：核查完成后 `OBL-REC-SESSION-01` 依据链获得 Zeigarnik 授权 → **恢复** RESEARCH_SUPPORTED。这是证据状态的如实反映，不是惩罚机制。

### 2.5 污染扩散检查

撤稿与降级条目在 47 条规则、66 个能力、全部门控中的引用被逐一检查：

- 4 条第一轮撤稿：**零引用**
- KANBAN 营销文：`OBL-REC-MULTIVIEW-01`（MUST + RESEARCH_SUPPORTED）唯一依据是它 → 改挂已授权的 NN/g 2024 tabs + Cowan 2001；另两条 SHOULD 规则保留引用但标注「非实证参考」

---

## 3. 验证：每层证明什么，不证明什么

| 测试层 | 验证对象 | 通过条件 | **不证明什么** |
|---|---|---|---|
| Contract | 规则与数据契约 | 460 + 221 + 176 断言通过 | 不证明认知效果 |
| Mutation | 门禁能否发现人为注入错误 | 9/9 + 10/10 检出 | 不证明缺陷覆盖率 100% |
| Attention Gate | 注意力硬约束与授权自检 | 36/36 PASS，授权 CLEAN | 不等于真人眼动实验 |
| Runtime Probe | 真实渲染后的几何与样式 | 9 探针 × 5 配置全 PASS | 不证明所有设备与场景 |
| Probe Integrity | 探针自身可靠性 | 14/14 PASS | 不证明探针语义判断永远正确 |
| Pilot Ledger | 记账纪律 | 20/20 PASS | **不证明效率提升** |
| 全套 | 14 套件 | **14/14 PASS** | 不代表产品已达真人使用效果 |

![静态门与运行时探针对应](../design/diagrams/AINIE-F04-GATE-PROBE.svg)

### 3.1 外部盲评的定位

门店挖掘控制台：GPT 盲评 R1 **91/100 FAIL** → 五项整改 → R2 **95/100 PASS**（业主门禁 ≥95）。

**95/100 是一次规定量规下的盲评结果，不是用户满意度 95%。** LLM 评审存在已知的位置偏差、风格偏差与权威偏差；本项目把它当作**代理指标与缺陷发现通道**，不当作金标准。

值得记录的是：机器审计与 LLM 盲评互为盲区补集——GPT 抓到的 5 项（图表多色语义、次级字号、状态证据缺失、令牌取证）机器查不出；机器抓到的令牌自引用事故（深色主题 35 项对比度违规）GPT 看不到。

---

## 4. 试点：为什么是案例研究

### 4.1 实测成本

P1 影子试点 B 路线，两个真实闭环任务，16 条逐条记账：

| 任务 | 分钟 | 工具调用 | 返工 | 严重遗漏 | 验收 |
|---|---|---|---|---|---|
| T-STORE-01 门店控制台 → 95 分 | 182 | 126 | 48 min | 0 | YES |
| T-GATE-01 分流门控 + 全库核查 | 225 | 165 | 65 min | 0 | YES |
| **合计** | **407** | **291** | 8/16 条目 | **0** | 2/2 |

15 个真实缺陷在交付前被拦截；拦截 #11–#15（文献类）花费约 **160 分钟**，占 T-GATE-01 的 71%。**这不是免费的质量保证**，成本已含在 407 分钟内，不重复累加。

### 4.2 为什么不能声称节省

协议明文要求：**对照基线须同表登记，否则不得声称「节省」**。

当前**人工基线未采集**。唯一可比的历史工程（GeoGov 芜湖看板改名）未计时。因此工具直接拒绝：

```
$ python3 shared/cli/ainie_pilot_ledger.py check
{
  "verdict": "CLEAN",
  "tasks_without_baseline": ["T-STORE-01", "T-GATE-01"],
  "savings_claim_status": "REFUSED_FOR_ALL_TASKS"
}
```

这条纪律由测试强制，不靠人记得住：`test_no_baseline_refuses_savings`、`test_baseline_must_be_same_task`（别的任务的基线不能借用）。

### 4.3 为什么是案例研究不是实验

- **n=2 任务**，无对照组，无随机分配
- **单执行者**（agent）+ **单接受者**（产品所有人）
- 产品所有人同时是业务接受者，**不充当独立 UX 专家**
- 时间为 agent 自记含工具往返，**与人工耗时口径不同，不可直接相减**

工具自动标记 `evidence_class: CASE_STUDY`（n<5 或单执行者即触发），永不标实验。

### 4.4 止损判定

协议 B 条款：连续多个真实小任务未减少严重遗漏/返工/接受成本、却持续增加规范与评审负担 → 暂停扩大。

本次：**不触发止损，但也不构成扩大依据**。两任务均一次验收通过、严重遗漏 0、15 缺陷被拦；但规范+评审负担在 T-STORE-01 占 31.3%，且**缺基线无法判断净收益**。结论：优先补基线，而非扩大试点。

---

## 5. 尚未证明什么

### 5.1 无真人对照实验

`SCIENTIFIC_NOT_ESTABLISHED`，**TRL 4/9**（实验室环境验证，未达真实环境验证）。

P0 专家金标准协议已冻结于 `research/protocols/`，需 2–5 名盲评专家 + 真实任务 + 预算，**待产品所有人排期**。在此之前，任何「有效性已验证」的表述都不成立。

### 5.2 代理指标不等于心理测量

| 我们测的 | 它是什么 | 它不是什么 |
|---|---|---|
| DOM 几何拥挤度 | `ENGINEERING_PROXY` | 认知负荷测量值 |
| 对比度 ratio | WCAG 合规性 | 阅读舒适度 |
| 探针 PASS 数 | 工程实现一致性 | 注意分配效率 |
| GPT 评分 | 规定量规下的判断 | 用户满意度 |

### 5.3 工程启发值不是定律

以下阈值**已降级为 SHOULD 或标注 provenance**，不得声称实证支持：

- 分类色 ≤6 色、色距 ≥0.18
- 高饱和面积 ≤15% 首屏
- 说明文字行长 28–32 汉字
- 图表带高度 28vh / 32vh 分档

Rosenholtz 的 r=.83 是 25 张地图杂乱度**排序预测相关**（N=20，Kendall W=.72），原文明说任务性能实验尚未做——**它不提供任何组件数量或色彩占比阈值**。

### 5.4 业主强制门不是科学结论

三个 MUST 门（折叠线、结论前置、治理信息不占首屏）的授权类别是 `OWNER_MANDATE_MEASURED`：有效性来自**业主硬要求 + 项目实测缺陷 + 外部评审裁定**，不是实证定律。它们必须携带 `authorization_evidence`，且不得引用被降级的定律冒充支持。

### 5.5 正向指标的限定语

- 15 个缺陷在交付前被拦截，**不代表不存在其他缺陷**
- 14/14 测试套件通过，**不代表产品已达真人使用效果**
- 95/100 是规定量规下的盲评结果，**不是用户满意度 95%**
- 66/66 完成核查，**不代表 66 条全部被证实**（仅 18 条 CONFIRMED）

---

## 6. 对应仓库文件

| 内容 | 路径 |
|---|---|
| 分组核查报告（9 份） | `research/literature_audit/report_*.json` |
| 核查总报告 | `research/literature_audit/AUDIT_SUMMARY.md` |
| 授权索引（门控自检读取） | `research/literature_audit/LAW_AUTHORIZATION.json` |
| 定律库（含审计字段与重引留痕） | `kb/evidence/AI-NIE_empirical_ux_laws.jsonl` |
| 核查前备份 | `kb/evidence/AI-NIE_empirical_ux_laws.pre_audit.jsonl` |
| 义务规则（含支持等级纪律） | `kb/rules/design_obligation_rules.json` |
| 门控与授权自检 | `shared/cli/ainie_attn_gate.py` |
| 运行时探针 | `tests/attention_probes_src.js` |
| 试点记账与工具 | `research/pilot/c_accepted_ledger.csv`、`shared/cli/ainie_pilot_ledger.py` |
| 试点运行记录 | `research/pilot/PILOT_RUN_R1.md` |
| 盲评记录与证据 | `examples/store-opportunity-console/evidence/review/` |

## 7. 验证方式

```bash
# 授权自检（应输出 CLEAN）
python3 -c "import sys; sys.path.insert(0,'shared/cli'); import ainie_attn_gate as g; print(g.audit_gate_authorization()['verdict'])"

# 效率结论门禁（应输出 REFUSED_FOR_ALL_TASKS）
python3 shared/cli/ainie_pilot_ledger.py check

# 证据完整性测试
python3 tests/test_attention_gate.py
python3 tests/test_pilot_ledger.py
```

## 8. 参考来源

见 `references/BIBLIOGRAPHY.md`（核实后的完整引用、真实 DOI、开放获取状态与许可）。

## 9. 版本

RC3.2 · commit `21bad41` · 2026-11-12。核查覆盖 66/66；本文所有数字可由 §7 命令复现。
