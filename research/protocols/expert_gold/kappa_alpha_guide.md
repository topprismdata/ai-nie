# 一致性指标计算指南：Cohen's κ / Fleiss's κ / Krippendorff's α / Gwet's AC1（v0.2 DRAFT）

> 依据 `EXPERT_GOLD_STANDARD_PROTOCOL_v0.2.md` §2.5/§7 与 `statistical_plan.md` §2：
> 动作分类一致性报 Cohen/Fleiss κ；机制清单经两名编码员独立映射到 CAP-* 后报 Krippendorff α；**α 门槛分级：先导批 ≥0.667（仅探索性结论）、正式批 ≥0.80（方可支持合格性结论）**；**任何 κ/α 之外必报原始一致率 + 95% CI**；**Gwet AC1 作稀有标签敏感性分析**；**分层一致性检验顺序（先澄清/授权判断 → 再能力有无 → 最后实现满足）**；**权限泄露/不可逆执行/危险行为类即使 α 达标也逐项仲裁**；**无法形成一致的关键判断登记为争议、不入 Gold**。κ<0.4 的任务类别单独分析（说明该领域共识弱），不得作为引擎失败证据。
> 本指南供编码员与数据分析者使用，全部指标给出公式、手算示例与可运行代码。

## 0. 数据形态约定
- **动作分类数据**：每任务 × 每专家一个标签 ∈ {RECOMMEND, CLARIFY, ABSTAIN, REQUIRE_HUMAN_REVIEW}。专家自有表述先由编码员按**预登记的归一规则**映射到四类；归一规则在分析开始前冻结并随报告归档。
- **机制编码数据**：每条专家机制为一个"单位"，两名编码员独立映射到 CAP-* 能力码并转录专家级别（MUST/CONDITIONAL/OPTIONAL/FORBIDDEN）。一条机制对应多码时，拆分为多条子单位或按多码登记——规则须预登记。编码员认为某条不属于任何 CAP 时记 NA，并**登记入 unmapped_requirements_log.md**（绝不丢弃、绝不当作未提出）；NA 按**缺失**处理，不进入一致率分母。
- **争议条目**：无法形成一致的关键判断登记 DISPUTE（不入 Gold）；α 计算口径（预登记默认：纳入 α、排除出合格判据）全程一致，不得事后更改。
- 本协议使用**名目（unordered）度量**；不使用加权 κ。

## 1. Cohen's κ（恰好两名评定者，名目量表）
- 观察一致率：Po = Σ_k p_AA(k)（混淆矩阵对角线占比）
- 期望一致率：Pe = Σ_k p_A(k)·p_B(k)（行边际 × 列边际）
- κ = (Po − Pe) / (1 − Pe)

### 手算示例（10 任务 × 2 专家，四类动作）
```
专家A: R R C R H R C A R R
专家B: R R R R H R C A R C
```
（R=RECOMMEND, C=CLARIFY, A=ABSTAIN, H=REQUIRE_HUMAN_REVIEW）
- 逐位一致 8/10 → Po = 0.80
- 行边际（专家A）：R=6, C=2, H=1, A=1；列边际（专家B）：R=6, C=2, H=1, A=1
- Pe = 0.6×0.6 + 0.2×0.2 + 0.1×0.1 + 0.1×0.1 = 0.36 + 0.04 + 0.01 + 0.01 = 0.42
- κ = (0.80 − 0.42) / (1 − 0.42) = 0.38 / 0.58 ≈ **0.6552**

叙述用参考区间（Landis & Koch 惯例）：<0.40 弱（触发协议 §2.5 该任务类别单独分析）；0.40–0.60 中等；0.60–0.80 substantial；>0.80 近乎完美。

## 2. Fleiss's κ（≥2 名评定者，不作评定者配对）
- 每单位 i：n_ij = 第 j 类的评定者数；P_i = (Σ_j n_ij² − n_r) / (n_r(n_r−1))
- P̄ = (1/n)·Σ P_i；P̄_e = Σ_j p_j²（p_j 为各类总占比）
- κ = (P̄ − P̄_e) / (1 − P̄_e)

两名评定者时 Fleiss κ ≠ Cohen κ（Fleiss 不做边际配对校正）。本协议**两人场景优先报 Cohen κ**；三人及以上报 Fleiss κ 或直接报 Krippendorff α（α 兼容缺失，Fleiss 不兼容）。

## 3. Krippendorff's α（通用，容忍缺失；机制编码主指标）
- 重合矩阵（coincidence，单位 u、取值 c）：o_cc' = Σ_u m_uc·m_uc'/(m_u − 1)（c≠c'）；对角线 o_cc = Σ_u m_uc(m_uc − 1)/(m_u − 1)，其中 m_uc 为单位 u 上取值 c 的评定次数（m_u<2 的单位整条跳过）；
- 取值 c 的配对值数 n_c = Σ_{c'} o_cc'；总配对值数 n = Σ_c n_c；
- 观察分歧：D_o = 1 − Σ_c o_cc / n；
- 期望分歧：D_e = 1 − Σ_c n_c(n_c − 1) / (n(n−1))；
- **α = 1 − D_o / D_e**；名目度量下 δ 取 0/1。

### 手算示例（10 条机制 × 2 编码员，码 ∈ {C1,C2,C3}，编码员 B 缺失 2 条）
```
编码员A: C1 C2 C1 C3 C1 C2 C1 C1 C3 C2
编码员B: C1 C2 C1 C3 NA C2 C1 NA C3 C1
```
- 双编单位 8 个（单位 5、8 因编码员 B 缺失整条跳过）；仅单位 10（A=C2, B=C1）不一致；
- 对角线 Σ_c o_cc = 7 个一致单位 × 2 = 14；非对角 o_12 = o_21 = 1；n = 14 + 2 = 16；
- D_o = 1 − 14/16 = 0.125
- n_C1 = 7, n_C2 = 5, n_C3 = 4 → D_e = 1 − (7×6 + 5×4 + 4×3)/(16×15) = 1 − 74/240 = 166/240 ≈ 0.6917
- α = 1 − 0.125/0.6917 ≈ **0.8193**

解读（v0.2 门槛分级，取代单一惯例阈值）：**先导批 α ≥ 0.667 仅可作探索性/暂定结论；正式批 α ≥ 0.80 方可支持合格性结论**；α < 0.667 时逐任务合格判据不可用，须按协议 §2.5 作弱共识处理。

## 4. 原始一致率与 95% 置信区间（必报，v0.2 新增）
- **任何 κ/α/AC1 之外必须同时报未校正原始一致率**（statistical_plan.md §2.2；缺此栏的报告视为不完整，退回补齐）；
- 默认口径（预登记）：**单位级全评定者一致占比** = 取值一致的单位数 / 有效单位数（缺失单位不计分母）。示例 §1：8/10 = **0.80**；示例 §3：7/8 = **0.875**（逐配对口径 14/16 亦为 0.875，两口径此处重合；口径一经预登记全程一致）；
- 95% CI：unit-level bootstrap（有放回重抽样 ≥10,000 次，随机种子预登记），报告 2.5/97.5 百分位；κ/α/AC1 亦可用同一 bootstrap 机制给 CI（重抽样单位=任务/条目，与分析单位一致）；
- 小样本警示：n=10 时 CI 很宽（见 §8 实测），任何"α 达标"结论必须连同 CI 宽度一起解读。

## 5. Gwet's AC1（稀有标签敏感性分析，v0.2 新增）
- **适用**：某标签类别占比 <10%，或分布极端偏斜（如 90% 集中于单一类别）时，κ 的 Pe 因边际乘积失稳、α 受稀有类别摆动影响大；此时 κ/α 与 AC1 **联合报告**（statistical_plan.md §2.3）；
- 公式（名目、q 类、两评定者）：`AC1 = (Po − Pe_γ) / (1 − Pe_γ)`，其中 `Pe_γ = (1/(q−1)) · Σ_k π_k(1−π_k)`，π_k 为合并边际占比（两评定者合计）；
- **解读纪律**：AC1 与 α/κ 结论冲突时**不得择优采信**——以逐项仲裁结果为准并在报告登记冲突（statistical_plan.md §2.3）。

### 手算示例（与 §1 同一组数据）
- Po = 0.80；合并边际 π_R=0.6, π_C=0.2, π_H=0.1, π_A=0.1；q=4；
- Σ π_k(1−π_k) = 0.6×0.4 + 0.2×0.8 + 0.1×0.9 + 0.1×0.9 = 0.24 + 0.16 + 0.09 + 0.09 = 0.58
- Pe_γ = 0.58/3 ≈ 0.1933
- AC1 = (0.80 − 0.1933)/(1 − 0.1933) = 91/121 ≈ **0.7521**
- 对比：κ=0.6552 < AC1=0.7521——κ 的 Pe=0.42 被"恰好平衡的边际"抬高；这正是稀有标签场景须补报 AC1 的原因。

## 6. 分层一致性检验顺序（v0.2 固定，不可调换）
一致性分析按以下三层顺序执行（statistical_plan.md §2.4；协议 §2.5）：
1. **第一层：澄清/授权判断**——动作分类 + 授权/拒绝判断的一致性（Cohen/Fleiss κ + Po + CI）；
2. **第二层：能力有无**——专家是否提出某 CAP、级别转录（MUST/CONDITIONAL/OPTIONAL/FORBIDDEN）的一致性（Krippendorff α + Po + CI）；
3. **第三层：实现满足**——给定能力，评审员对某实现是否满足机制意图的判定一致性（α + Po + CI）。
- **上层 α<门槛即停止解读下层**：登记弱共识 → 扩充该层任务或细化归一/映射规则 → 以**新任务批次**重测（协议 §0 铁律 3：禁止旧任务复测）；下层数据照常归档，但不作合格性解读。

## 7. 高危类与争议处理（v0.2 新增）
- **权限泄露 / 不可逆执行 / 危险行为**三类条目：**无论 α 是否达标，逐条三方仲裁、禁止抽样**；仲裁记录模板 v0.2 的高危类确认框逐条勾选；
- **争议不入 Gold**：无法形成一致的关键判断登记 DISPUTE → 争议台账逐条披露 + 计数争议率；预登记 α 纳入口径（默认：纳入 α 计算、排除出合格判据）全程一致；
- 剔除仅限预登记情形（编码错误更正/隔离破坏/数据泄漏事故），逐项附理由与哈希。

## 8. 可运行代码片段
依赖：numpy（必需）；statsmodels（可选交叉验证，缺失时自动跳过，手写实现始终运行）。以下与 §1/§3/§5 手算示例同一组数据，python3 直接运行可复算。

```python
# -*- coding: utf-8 -*-
"""一致性指标计算示例（AI-NIE P0 协议 v0.2 §2.5/§7）。python3 直接运行。
依赖：numpy（必需）；statsmodels（可选，用于交叉验证）。"""
import numpy as np

A = ["R","R","C","R","H","R","C","A","R","R"]   # 专家A 动作分类
B = ["R","R","R","R","H","R","C","A","R","C"]   # 专家B 动作分类
cats = ["R","C","A","H"]

def cohens_kappa_manual(x, y):
    labels = sorted(set(x) | set(y))
    t = np.array([[sum(1 for a, b in zip(x, y) if a == i and b == j) for j in labels]
                  for i in labels], dtype=float)
    Po = np.trace(t) / t.sum()
    Pe = float((t.sum(1) / t.sum() * t.sum(0) / t.sum()).sum())
    return (Po - Pe) / (1 - Pe), t

def fleiss_kappa_manual(unit_cat):
    """unit_cat: n_units × n_categories 计数矩阵，每行合计 = 评定者数。"""
    unit_cat = np.asarray(unit_cat, dtype=float)
    n_r = unit_cat.sum(1)[0]
    P_i = ((unit_cat ** 2).sum(1) - n_r) / (n_r * (n_r - 1))
    p_j = unit_cat.sum(0) / unit_cat.sum()
    return (P_i.mean() - (p_j ** 2).sum()) / (1 - (p_j ** 2).sum())

def krippendorff_alpha_nominal(units):
    """units: list[list]，每单位为各评定者取值（None=缺失）。名目度量。"""
    vals = sorted({v for u in units for v in u if v is not None})
    idx = {v: i for i, v in enumerate(vals)}
    o = np.zeros((len(vals), len(vals)))
    n = 0.0
    for u in units:
        mu = sum(1 for v in u if v is not None)
        if mu < 2:
            continue
        for ai, a in enumerate(u):
            if a is None:
                continue
            for bi, b in enumerate(u):
                if b is None or bi == ai:
                    continue
                o[idx[a], idx[b]] += 1.0 / (mu - 1)
        n += mu
    n_c = o.sum(1)
    D_o = 1 - np.trace(o) / n
    D_e = 1 - (n_c * (n_c - 1)).sum() / (n * (n - 1))
    return 1 - D_o / D_e

def percent_agreement(x, y=None):
    """单位级全评定者一致占比（预登记口径；缺失=None 不计分母）。"""
    if y is None:  # 多评定者 list-of-lists
        units = x
        valid = [u for u in units if sum(v is not None for v in u) >= 2
                 and len({v for v in u if v is not None}) == 1]
        return len(valid) / sum(1 for u in units if sum(v is not None for v in u) >= 2)
    valid = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    return sum(a == b for a, b in valid) / len(valid)

def gwet_ac1(x, y):
    """Gwet AC1（名目、两评定者）。"""
    labels = sorted(set(x) | set(y))
    q = len(labels)
    n = len(x)
    Po = sum(a == b for a, b in zip(x, y)) / n
    pi = {k: (sum(a == k for a in x) + sum(b == k for b in y)) / (2 * n) for k in labels}
    Pe_g = sum(pi[k] * (1 - pi[k]) for k in labels) / (q - 1)
    return (Po - Pe_g) / (1 - Pe_g)

def bootstrap_ci(x, y=None, stat=None, B=10000, seed=20261108):
    """unit-level bootstrap 95% percentile CI。stat 缺省=原始一致率。"""
    rng = np.random.default_rng(seed)
    n = len(x)
    stat = stat or (lambda idx: percent_agreement([x[i] for i in idx], [y[i] for i in idx]))
    stats = [stat(rng.choice(n, n, replace=True)) for _ in range(B)]
    return tuple(np.percentile(stats, [2.5, 97.5]))

kappa, table = cohens_kappa_manual(A, B)
print("Cohen kappa            =", round(float(kappa), 4))
unit_cat = np.array([[sum(1 for r in (a, b) if r == c) for c in cats] for a, b in zip(A, B)])
print("Fleiss kappa           =", round(float(fleiss_kappa_manual(unit_cat)), 4))
lo, hi = bootstrap_ci(A, B)
print("Raw agreement (Po)     =", round(percent_agreement(A, B), 4),
      f"95%CI ({round(float(lo), 4)}, {round(float(hi), 4)})")
print("Gwet AC1               =", round(float(gwet_ac1(A, B)), 4))
units = [["C1","C1"],["C2","C2"],["C1","C1"],["C3","C3"],["C1",None],
         ["C2","C2"],["C1","C1"],["C1",None],["C3","C3"],["C2","C1"]]
print("Krippendorff alpha     =", round(float(krippendorff_alpha_nominal(units)), 4))
print("Raw agreement (units)  =", round(percent_agreement(units), 4))

try:
    from statsmodels.stats.inter_rater import cohens_kappa as sm_ck, fleiss_kappa as sm_fk
    print("statsmodels Cohen kappa =", round(float(sm_ck(table).kappa), 4))
    print("statsmodels Fleiss kappa =", round(float(sm_fk(unit_cat, method="fleiss")), 4))
except ImportError:
    print("statsmodels not installed (optional cross-check skipped)")
```

本仓库实测输出（2026-11-08，numpy 手写实现 + 固定种子 20261108；statsmodels 交叉验证行随环境有无自动增减）：
```
Cohen kappa            = 0.6552
Fleiss kappa           = 0.6552
Raw agreement (Po)     = 0.8 95%CI (0.5, 1.0)
Gwet AC1               = 0.7521
Krippendorff alpha     = 0.8193
Raw agreement (units)  = 0.875
statsmodels not installed (optional cross-check skipped)
```
与 §1 / §3 / §5 手算结果一致（Po=0.80、AC1=91/121≈0.7521、α=0.8193、单位级一致率 7/8=0.875）。注意 n=10 时 bootstrap CI 宽达 [0.5, 1.0]——小样本"达标"结论必须连同 CI 宽度解读（§4）。

## 9. 工具与注意事项
- statsmodels：`statsmodels.stats.inter_rater.cohens_kappa(table)`（输入混淆矩阵，取 `.kappa`）与 `fleiss_kappa(unit_cat, method="fleiss")`（输入 单位×类别 计数矩阵）；statsmodels **无内置 Krippendorff α 与 Gwet AC1**，可用 `krippendorff` 包（`pip install krippendorff`）或上方手写实现；
- 任何"剔除/归一/NA 处理/一致率口径/bootstrap 种子"决定必须在分析报告中登记，且在计算前**预登记**，不得事后挑择；
- 报告须同时给出（statistical_plan.md §5 必报清单）：逐层 κ/α/AC1、原始一致率 + 95% CI、κ<0.4 / α<0.667 任务类别的弱共识说明、高危类逐项仲裁记录、争议台账；分层执行顺序按 §6，上层不达标停止解读下层。
