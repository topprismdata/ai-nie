# AI-NIE V2.4：多粒度 Embedding 与混合召回研究补充协议

**状态：PRE-REGISTER DRAFT / 未运行 Embedding、检索模型或用户实验**  
**日期：2026-11-08**  
**继承：V2.2 23 条官方模式，V2.3 独立评测预注册；不改变源语料和测试标签。**

## 1. 核心设计原则

1. Embedding 为**候选召回**，不能直接表示任务适用性、法律权限或因果证据；相似不等于适用。
2. 四类对象：Task/Scenario、Pattern、Case、Principle/Evidence；六个核心知识实体保留稳定 ID（Task、Pattern、Case、Principle、Evidence、Decision）。
3. 同一 Pattern 建立多个检索视图：`task_fit`（任务匹配）、`mechanism`（实现机制）、`boundary`（禁用/风险条件）、`teaching`（待验证假设与教学讨论）；每个视图独立 embedding，以 `pattern_id` 汇聚证据。**负面边界和硬约束不能只靠语义相似分数执行。**
4. 搜索层返回候选与证据；确定性业务权限、数据使用授权、时间有效性和无障碍硬约束必须由独立规则层处理。
5. 外部商业案例只允许在许可范围内索引，默认仅存储自写摘要、来源链接及最小必要元数据；`license_verified_for_persistent_ingest=false` 不允许采集受限原文、图片或完整流程缓存。

## 2. 架构（建议实现，不是已完成）

```
Task Contract + 用户提问
   ├── Query 1：任务意图与对象 → Task / Pattern index
   ├── Query 2：认知或操作瓶颈 → Mechanism index
   ├── Query 3：相似流程和案例 → Case index
   └── Query 4：为什么/反例/证据 → Principle / Evidence index
       ↓
  dense embeddings + BM25/sparse 并行召回
       ↓
  RRF 合并、按稳定 object ID 去重、跨知识层关联扩展
       ↓
  多样性约束 + Cross-Encoder / late-interaction rerank
       ↓
  权限/风险/适用边界/证据新鲜度/版权硬检查
       ↓
  DESIGN-ONLY：推荐模式组合 / 澄清 / 弃权 / 请求人工审核
       ↓
  Designer / Mentor / Scientist 不同的 evidence pack
```

**不要把相同 Pattern 的 4 个索引视图当成 4 个独立相关结果**；同源多个视图得分须限幅或按 object_id 汇总，避免过度重复提升排名。`boundary` 视图只能用作反例发现或风险核验，不能未经判断当作正向匹配。

## 3. 索引模型

- `pattern_id`、`case_id`、`task_id`、`evidence_id` 为业务 ID；`retrieval_id` 为向量行 ID，不当作独立业务知识对象。
- 多语言召回：中文业务任务与英文规范术语混合；冻结模型版本、语言配置与文本序列化方式，检验英文/中文/混合语言查询，不假设单个模型天然具备领域跨语种能力。
- `Task/Scenario`：目标、对象、角色、输入、成功标准与约束分别序列化，并保留完整版本。
- `Case`：场景叙述、流程描述、组件关系、可观察结果、来源版本；无授权图片不入索引。
- `Knowledge/Evidence`：以**一条可检验主张**为原子记录，并与来源文献、数据集、效果证据和适用范围关联。不能把整份论文单纯切块后视为同等可信的结论。
- 图像：第二阶段尝试多模态 Embedding 检索“布局/交互结构”，不以图片相似替代任务适用性；先检查素材授权。ColPali（ICLR 2025）证明视觉丰富文档可直接用多向量视觉表示检索，但它在交互设计任务的收益需要新实验。

## 4. V2.4 种子索引

产物 `AI-NIE_v2_4_index_views_SEED.jsonl`：23 Pattern × 4 View = 92 索引候选行；**不含向量值**；纯粹提供字段规范与可重放文本输入。

记录范围为 V2.2 已有的模式字段和来源总结，不导入 V2.2 48 题、V2.3 24 题或评审标签，以避免检索集混入测试答案。未来 Task/Scenario、Case、Evidence 在实际获得合法资料后建立各自独立语料，而不能把合成测试题冒充真实案例。

建议最小字段：`retrieval_id`, `pattern_id`, `record_kind`, `view_type`, `text_for_embedding`, `source_url`, `source_version`, `checked_at`, `rights`, `evidence_status`, `model_id`, `model_version`, `embedding_dimension`, `vector_hash`, `text_sha256`, `index_version`, `split_provenance`, `duplicate_group_id`。种子文件仅包含已知字段及草案状态，待实际运行时补后续字段。

## 5. 实验分组：不混淆信息量、语义结构和检索模型

| 组 | 输入 | 召回与排序 | 增量变量 |
|---|---|---|---|
| R0 | 同样的完整任务文本 | BM25 | 词法基线 |
| R1 | 同样的完整任务文本 | Dense Embedding | Embedding 独立价值 |
| R2 | 同样的完整任务文本 | BM25 + Dense + RRF | Hybrid 增量 |
| R3 | 同样的完整任务文本 | R2 + reranker | 重排序增量 |
| R4 | 信息完全相同的 Task Contract | R2 + 结构化字段匹配 | 结构增量；与 R2 信息等量 |
| R5 | 相同 Task Contract | R4 + 硬约束过滤与关系扩展 | 规则与关系增量 |
| R6（后期） | 相同信息 + 合法视觉资产 | 多模态召回与文本对照 | 图像模态增量 |

补充评估两类不同真实场景：`raw-request`（用户信息通常不完整）与 `contract-complete`（人审核完整任务）。`raw-request` 不可与人工补充信息的 `contract-complete` 直接用来声称结构化方式有收益。

为控制检索语料规模，先执行 23 个 Pattern 小样本枚举式搜索；图谱/向量数据库不是首轮必要条件。后续扩展到经过授权的数千案例时，再评估 Qdrant/Azure AI Search/OpenSearch 等实现成本和召回性能。

## 6. 评测：召回、最终决策和教学效果分离

**离线召回层**：`MandatoryRecall@K`（必要模式或可接受等价组合是否被候选覆盖）；`nDCG@5`（按模式层级与任务相关度）；分层 `PAGE/FLOW/COMPONENT/AI_BEHAVIOR` 的遗漏；多意图证据覆盖；跨业务家族/跨语言差异；检索时延/开销。

**裁决层**：违规模式最终选择率、`CLARIFY/ABSTAIN` 的正确率、权限门禁与业务执行禁用、引用支持率、失效来源使用率。`MandatoryRecall@K` 和 `MandatoryCoverage@5` 概念不同：前者验证候选可找到，后者验证最终推荐能组成合格方案。

**教学层**：案例解释是否基于证据、正反案例覆盖、学习者独立迁移表现；不能用案例召回排名替代教学效果。

**特别注意**：V2.2 的 48 条作者题仅供 SMOKE，V2.3 的 24 条作者题仅供标注练习，均不得进入正式确认性基准。黄金集需至少两名独立评审盲标和第三方仲裁，按业务来源/任务家族分组；同源改写、翻译与截图等不得跨开发/测试集。

## 7. 预注册的失败条件与诊断

- Dense 只召回主题相似的案例，漏掉必须的复核/安全机制 → 不得直接用于决策。
- RRF 通过重复视图挤压不同层级机制 → 按稳定知识对象去重并报告各索引贡献。
- 检索模式 `task_fit` 匹配但 `avoid_when` 命中 → 必须触发独立硬约束审查，不能只微调向量权重。
- Embedding 对中文、英文专业术语理解不一致 → 跨语言切片报告，必要时改多语 embedding 或双语索引。
- 类似页面但业务目标不同（列表查找 vs 异常原因分析） → 难负例专项报告。
- 向量版本、来源版本改变却未重建 → 阻断上线。
- 试验任务进入索引或演示截图进入正式黄金集 → 数据泄漏，正式结果无效。
- 有引用但原文不支持宣称的效果 → 引证失败，不能把来源权威当作效果强证据。
- 23 条太小导致向量收益无法可靠测出 → 扩充合法真实案例或限定结论；不能为了展示正结果而挑数据。

## 8. 实施建议与验收

**阶段 A（1–2 周）**：使用 23 模式建立 BM25、Dense、Hybrid 三路离线基线；输入文件/模型版本 hash 冻结，测试召回位置、遗漏和误配。不要制造训练数据或编造性能。

**阶段 B（2–3 周）**：经授权扩展 Case / Scenario / Evidence 的结构化来源，形成规模足以检验 Embedding 价值的独立索引；为每条案例加入正例、反例和知识来源。

**阶段 C（后续）**：在独立黄金集上验证 R2 vs R0/R1、R4 vs R2、R5 vs R4；如模型增益跨任务家族不稳定，保留更简单的混合检索与规则方案。大规模知识库和视觉检索进入后续实验，不应作为第一轮正式部署前提。

## 9. 参考（2026-11-08 核验）

- Qdrant Hybrid Queries: https://qdrant.tech/documentation/hybrid-queries/ （dense + sparse + RRF + multistage）
- Azure AI Search Hybrid: https://learn.microsoft.com/en-us/azure/search/hybrid-search-overview （词法+向量+RRF）
- OpenAI retrieval guide: https://developers.openai.com/api/docs/guides/retrieval （可配置混合权重与过滤）
- ICLR 2025 ColPali: https://proceedings.iclr.cc/paper_files/paper/2025/hash/99e9e141aafc314f76b0ca3dd66898b3-Abstract-Conference.html （视觉文档嵌入检索）
- Microsoft GraphRAG: https://microsoft.github.io/graphrag/ （图关系与检索组合示范）

**本轮终审状态**：PROTOCOL READY FOR PILOT / INDEX PREPARED / EMBEDDINGS NOT COMPUTED / RESULTS NOT MEASURED。
