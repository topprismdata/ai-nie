# AI-NIE 文档导航

按**你要解决的问题**选择入口，而不是按文件产生顺序。

**版本**：RC3.2 · commit `21bad41` · TRL 4/9 · `SCIENTIFIC_NOT_ESTABLISHED`

---

## 我是业务/产品负责人，想知道这东西能干什么、不能干什么

| 文档 | 回答什么 |
|---|---|
| [证据与边界](research/EVIDENCE_AND_LIMITS.md) | **先读这份**。已证明什么、尚未证明什么、为什么不能声称节省时间 |
| [门店控制台案例](../research/cases/CASE-STORE-CONSOLE-GOVERNANCE-R2.md) | 一次真实整改闭环：模糊反馈 → 可度量约束 → 95 分通过 |
| [试点运行记录](../research/pilot/PILOT_RUN_R1.md) | 真实任务全成本、15 个缺陷拦截、基线缺口 |

## 我是工程师，想知道它怎么工作

| 文档 | 回答什么 |
|---|---|
| [系统架构](architecture/SYSTEM_ARCHITECTURE.md) | **先读这份**。从一张图追踪到代码、规则、探针、测试 |
| [README 快速开始](../README.md#4-快速开始) | 索引构建、检索、spec 编译、原型生成、测试 |
| [运行时探针](architecture/SYSTEM_ARCHITECTURE.md#6-静态门--运行时探针) | 每个探针检测什么、三个已修陷阱 |

## 我是设计研究者，想知道理论依据

| 文档 | 回答什么 |
|---|---|
| [理论基座](research/THEORY_FOUNDATIONS.md) | **GPT 顾问主笔**。52 节：每条定律的原始实验域 → 真实效应量 → 机制 → 迁移边界 → 落成 MUST 还是 SHOULD |
| [常见误引辨析](research/THEORY_FOUNDATIONS.md#26-七类已经发现或需要重点防范的误引) | 7±2 当 UI 上限、Cowan 当卡片数、Rosenholtz 当性能阈值等真实踩过的坑 |
| [证据等级语言学](research/THEORY_FOUNDATIONS.md#32-五类证据与推荐语言) | 规范 / 研究 / 工程派生 / 代理 / 业主强制，五类不得互相冒充 |
| [文献库](../references/BIBLIOGRAPHY.md) | 66 条核实引用、真实 DOI、开放获取状态 |

## 我是评审者，想独立核验

| 文档 | 回答什么 |
|---|---|
| [核查总报告](../research/literature_audit/AUDIT_SUMMARY.md) | 66/66 核查方法、14 条归属错误类型学、2 条方向反转 |
| [分组核查报告](../research/literature_audit/) | 9 份逐条 JSON（含 actual_findings 与一手来源） |
| [授权索引](../research/literature_audit/LAW_AUTHORIZATION.json) | 门控自检读取的机器可读授权表 |
| [审计器回归台账](../research/real_asset_audit/REGRESSION_CASES.md) | 审计器自身犯过的错与永久纪律 |

## 我要贡献知识或规则

| 文档 | 回答什么 |
|---|---|
| [参考目录政策](../references/README.md) | 版权纪律：为什么不转发 PDF、如何本地获取 |
| [发布记录](../RELEASE_NOTES_RC1.md) | RC1.0 → RC3.2 演进与裁决（历史，非当前规范） |

---

## 核心说明图

| 图 | 唯一核心信息 |
|---|---|
| ![必要性分流](design/diagrams/AINIE-F01-ROUTING.svg) | MUST 在生成前决定可行性，SHOULD 在生成后改善质量 |
| ![文献核查](design/diagrams/AINIE-F03-LITERATURE-AUDIT.svg) | 66/66 全覆盖 ≠ 66/66 已被证实 |
| ![门与探针](design/diagrams/AINIE-F04-GATE-PROBE.svg) | 每个 MUST 门都有可执行探针，而不是文档承诺 |

图规格与视觉系统：见各 SVG 内嵌 `<title>`/`<desc>`；配色支持明暗双主题（`prefers-color-scheme`），内联到页面时可被外层 CSS 变量覆盖。

---

## 三十秒理解该项目的诚实定位

**已证明**：规则能被编译期强制执行；知识库经一手核查并留痕纠错；静态门与真实渲染面一致；真实任务全成本可逐条记账。

**尚未证明**：这些改善了真人的注意分配或决策质量；AI 相对人工节省了多少时间（**人工基线缺失，工具机器拒绝该结论**）。

**状态**：`ENGINEERING_EVIDENCE_AVAILABLE` / `SCIENTIFIC_NOT_ESTABLISHED` / TRL 4/9。
