# 参考目录

本目录登记 AI-NIE 知识库全部实证主张的**一手来源**，并说明获取政策。

**版本**：RC3.2 · commit `21bad41` · 2026-11-12

---

## 1. 版权与获取政策（重要）

本仓库是公开仓库。据此确立三条纪律：

### 1.1 不转发第三方 PDF

**即使论文有作者自存档的开放版本，也不把 PDF 二进制放进本仓库。**

理由：作者自存档（author self-archiving）通常只授权作者本人及其机构在个人主页/机构库分发，**并不自动授予第三方再分发权**。ACM、IEEE、APA、Elsevier、Springer 的出版协议对再分发有各自限制。把 48 篇论文打包进公开仓库是版权风险，不是"开放科学"。

因此本目录提供的是：

- 核实后的**完整引用**（作者/年份/标题/期刊卷期页）
- **真实 DOI**（经 Crossref 或出版社页解析验证）
- **一手获取链接**（出版社页 / 作者官方 PDF / 机构库 / arXiv / PMC）
- **开放获取状态**与许可类型
- 对应本项目 `law_id`、核查判定、门控授权级别

### 1.2 本地私有缓存不入库

`references/papers/` 与 `references/specs/` 用于**本地阅读缓存**，已在 `.gitignore` 中排除（保留 `.gitkeep` 与说明）。抓取脚本 `fetch_references.py` 供使用者在本机自行获取，抓取结果不提交。

### 1.3 预印本与正式版差异风险

arXiv / 作者自存档版可能与正式版在样本量、效应量、章节编号上不同。本目录对每条标注版本类型；**引用数字时必须以正式版为准**，若只取得预印本，需在引用处注明。

---

## 2. 开放获取状态分类

| 状态 | 含义 | 本仓库处理 |
|---|---|---|
| `OA_AUTHOR` | 作者/机构官方自存档 PDF | 提供链接，不转发 |
| `OA_ARXIV` | arXiv 预印本 | 提供链接，注明与正式版差异风险 |
| `OA_PMC` | PubMed Central 开放全文 | 提供链接，不转发 |
| `OA_STANDARD` | 标准/规范正文公开（W3C 等） | 提供链接；规范条款可摘录引用 |
| `PAYWALL` | 仅出版社付费获取 | 提供核实引用 + DOI + 获取页 |
| `VENDOR_DOC` | 厂商公开设计文档 | 提供链接；条款可摘录引用 |

---

## 3. 文献库

完整逐条清单见 **[BIBLIOGRAPHY.md](BIBLIOGRAPHY.md)**（66 条，按机制族分组）。

机器可读索引：`_source_inventory.json`（含每条的全部一手来源 URL 与类型）。

### 3.1 按机制族

| 族 | 代表文献 | 门控授权概况 |
|---|---|---|
| 注意与视觉搜索 | Treisman & Gelade 1980；Rosenholtz 2005/2007；Wickens SEEV | 特征整合 MUST；拥挤度与 SEEV 仅 SHOULD |
| 图形编码精度 | Cleveland & McGill 1984；Heer & Bostock 2010；Bertin 1967 | C&M + Heer 授权 MUST（精确比较编码） |
| 工作记忆与认知负荷 | Cowan 2001；Miller 1956；Peterson 1959；Chandler & Sweller 1992；Kalyuga 2003 | Cowan + 分散注意 MUST；Miller/Peterson/专长反转 SHOULD |
| 操作成本 | Card Moran Newell KLM 1980；MacKenzie & Buxton 1992 | SHOULD（模型参数非普适常数） |
| 中断与恢复 | Zeigarnik 1927；Masicampo & Baumeister 2011；Mark 2008 | 恢复句柄与中断代价 MUST |
| AI 交互决策 | Buçinca 2021；Green & Chen 2019；Lai & Tan 2019；Amershi 2019 | SHOULD（描述性实证，非可静态判定条款） |
| 规范层 | WCAG 2.2；GOV.UK；SAP Fiori；Salesforce SLDS；Tableau | 规范条款 MUST（含例外清单） |

### 3.2 核查中发现的引用错误（18 条）

全部已重引留痕，**0 条遗留撤稿**。详见 `../research/literature_audit/AUDIT_SUMMARY.md` 与 `../docs/research/EVIDENCE_AND_LIMITS.md` §2.3。

其中最值得注意的两类：

**结论方向反转（2 条）**——比缺失引用更危险，会导出反向设计规则：

| 文献 | 正确 DOI | 原文实际结论 |
|---|---|---|
| Bateman et al. 2010 | `10.1145/1753326.1753545` | 装饰图理解**无损**，价值维度更好（p=.003），长期记忆显著更好 |
| Green & Chen 2019 | `10.1145/3359152` | 算法辅助**显著提升**准确率（增益 0.464/0.682）；失败点在可靠性与公平性 |

**DOI 解析到无关论文或不解析（14 条）**——包括一条由 GPT 顾问在撰写理论文档时发现、分组核查漏检的：

| 文献 | 错误 DOI | 正确 DOI |
|---|---|---|
| Heer & Bostock 2010 | `10.1145/1753326.1753409`（实为 Li/Dey/Forlizzi） | **`10.1145/1753326.1753357`** |
| Green & Chen 2019 | `10.1145/3359221`（实为 Mulligan et al.） | `10.1145/3359152` |
| Lai et al. 2021/2023 | `10.1145/3449212`（实为 Murthy et al.） | `10.1145/3593013.3594087` |
| Lai & Tan 2019 | `10.1145/3290605.3300559`（实为 SurfaceSight） | `10.1145/3287560.3287590` |
| Lam et al. 2012 | `10.1109/TVCG.2011.187`（实为 Quilts） | `10.1109/TVCG.2011.279` |

---

## 4. 本地获取

```bash
# 列出全部候选一手来源与开放获取状态（不下载）
python3 references/fetch_references.py --list

# 抓取开放获取版本到本地私有缓存（不入库）
python3 references/fetch_references.py --fetch --family attention

# 校验某条 DOI 是否解析到声称的论文
python3 references/fetch_references.py --verify-doi 10.1145/1753326.1753357
```

抓取脚本只访问公开 URL，不绕过任何付费墙，不使用机构凭据。

---

## 5. 引用纪律

1. **DOI 必须经解析验证**——KB 里写着 DOI 不等于 DOI 正确（本项目实测 10 条挂错）。
2. **方向必须校对**——引用前确认原文说的是 A 还是非 A。
3. **数字必须对原文**——样本量、效应量、系数；付费墙内无法核验的标 `NOT_FOUND`，不猜测。
4. **研究类型不得标高**——案例研究不是受控实验，经验法则不是复现实验，营销内容不是基准。
5. **新增替换条目同样送核**——本项目实证：为替换撤稿而新增的引用引入了新的作者名错误。
6. **交叉复核**——不同角色在不同任务上下文复核能发现前一轮漏检（Heer & Bostock 案由顾问发现）。

---

## 6. 相关文档

| 文档 | 内容 |
|---|---|
| `../docs/research/THEORY_FOUNDATIONS.md` | 理论基座正文（GPT 顾问主笔，52 节） |
| `../docs/research/EVIDENCE_AND_LIMITS.md` | 核查方法、错误类型学、诚实边界 |
| `../research/literature_audit/AUDIT_SUMMARY.md` | 核查总报告（12 节） |
| `../research/literature_audit/report_*.json` | 9 份分组核查报告 |
| `../research/literature_audit/LAW_AUTHORIZATION.json` | 授权索引（门控自检读取） |
