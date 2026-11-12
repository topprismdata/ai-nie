# 真实资产审计报告 R2：GeoGov 芜湖数据质量检查 v2（协议对齐版）

- **审计路线**：A Stage 2（GPT 无专家战略裁决：REAL_ASSET_EVALUATION_ALLOWED；不新增审计规则）
- **资产**：`~/Downloads/GeoGov_芜湖数据质量检查_v2.html`（698,490 B，2026-10-20）
- **哈希钉扎**：SHA-256 `f47ff83cf1e5af72b6756cac9ec4ff46745819558c512593cf2ec0db0eb60383`
- **审计纪律**：RC-01 async-aware（渲染稳定轮询：签名连续两次一致方采样，全部 12 次交互点击 stable=true）；RC-02 对比度 α 合成（见台账）
- **审计日期**：2026-11-08 ｜ **确认人**：产品所有人（业务方）；只报告警确认率，不报漏报率

## 0. 范围与未审计区域

已审计：页面结构清单（9,156 可见元素）、全部 7 个原生控件 + 12 次行点击交互（渲染稳定验证）、键盘可达性、α 合成对比度抽样（500 文本元素）、表格语义、在线底图按钮全路径（onload/onerror）、筛选→账本/地图联动、新鲜度探测、dash-audit 记分卡（applicability 门控 4 行排除）。
**未审计**：1070 行账本数据数值正确性、协议规则 R010/R014/R017 判定逻辑本身、canvas 散点坐标精度、移动端适配、在线底图真实可达环境下的瓦片行为。

## 1. 正面发现

| # | 检查 | 结果 |
|---|---|---|
| P1 | **Canvas-first 离线架构**：先出离线散点图（源码注释"绝不阻塞"），Leaflet 异步到达后升级；CDN onerror 有降级（"底图不可达（离线）"→2.5s 移除按钮） | PASS |
| P2 | 筛选（层级/规则族/文本搜索）→ 账本实时重渲染（oninput=renderLedger），交互 12/12 渲染稳定、无重复绑定 | PASS |
| P3 | 原生控件（button/select/input ×7）全部可聚焦；`<html lang="zh-CN">`；真实 `<table>` 结构（23 个 th） | PASS |
| P4 | 行点击 → `window.__sel(code)` 治理裁决详情窗（重错漏→REVIEW、fail-closed 缺证据不猜），协议语义在 UI 中贯穿 | PASS |
| P5 | `<title>` 与页头版本标识一致（协议对齐版 v2 / V1-FROZEN 31 规则徽章） | PASS |

## 2. 缺陷清单（三分类）

### 类① 真实功能/状态错误

**D2-01 在线底图 onload 路径无异常防护（低严重度、边缘场景）** — 置信度：高（headless 实证）
- 证据：headless 环境点击「加载在线底图（OSM）」捕获未处理异常 `Uncaught TypeError: L.map is not a function`，按钮停留禁用态「加载中…」。
- 根因：`js.onload=()=>{upgradeMap();btn.remove();}` 无 try/catch；`upgradeMap` 守卫仅 `!window.L`（L 存在但不完整时穿透，如 captive portal/代理污染返回非法脚本的 200 响应）。
- 边界诚实登记：**主离线路径已正确处理**（onerror → 降级文案 → 移除）；本缺陷仅在"CDN 返回不完整/被污染内容"场景触发。
- 修复建议（3 行）：onload 回调 try/catch + `typeof L?.map==='function'` 完整性校验 + 失败恢复按钮可点。

### 类② 明确规范问题

**A2-01 账本行键盘不可达（WCAG 2.1.1 Keyboard，Level A）** — 置信度：高
- 1,070 个 `<tr onclick="window.__sel(...)">` 无 tabindex/keydown，而 `__sel` 详情/治理裁决窗**无其他入口**——键盘用户完全无法查看任何门店的裁决详情。原生控件不受影响。
- 修复：资产 1 已验证的 MutationObserver 幂等补丁模式可直接复用（TR 补 tabindex=0 + 委托 Enter/Space）。

**A2-02 对比度真实失败 21%（WCAG 1.4.3，Level AA，α 合成修正后）** — 置信度：高
- 105/500 抽样失败，**两个系统性模式源**（非散点问题）：
  - `.na` 灰字 `rgb(138,143,152)` @13–13.5px = 3.25:1（77 处：计数「（1070/1070）」、状态「✅ 正常」、规则说明）→ 建议加深至 `#5f6368`（≈4.6:1）
  - `.tag.tY`「轻错漏」白字浅底 @11px = 3.09:1（28 处）→ 底色加深或改深色字
- 假阳性自纠：初审 badge ratio=1.0 系 harness 忽略 `rgba(255,255,255,.14)` 半透明合成（白字深底实际达标）——立案 RC-02。

**A2-03 表头关联弱化（WCAG 1.3.1 相关，弱②）** — 置信度：中
- 23 个 `<th>` 均无 `scope`、无 `<caption>`。真表格结构下浏览器可推断列头，属加固项而非硬违规（GPT R11 表述纪律：不能仅因结构选择认定违规）。

### 类③ 尚待验证的 HCI 设计假设

**H2-01 无数据新鲜度标识**：全页无「数据截至/更新时间/生成时间」（freshness 3 探测全否 → dash-audit flag）。**与资产 1 相同模式 → 跨资产系统性缺口**（2/2）。
**H2-02 筛选↔地图不联动**：canvas 地图绘制 `D.stores` 全量而非筛选后 `view`——账本筛了、地图没筛（cross_view flag，filter_sync=false 实证于源码+运行时）。行点击定位存在，但反向（筛选→地图聚焦）缺失。是否 needed 待业务方按实际工作流判断。
**H2-03 例外分级呈现**：质量分层（重/轻错漏）有计数与筛选，但无 Level-1 例外条（sa_strip flag；threshold_context=true 已有规则族语境）。与资产 1 H-03 同模式。
**H2-04 高彩色密度为数据编码**：495 个高彩度元素系 1070 行账本的质量色编码（数据可视化语义），非告警拥塞 → color_congestion 行 applicability 排除（理由已登记 measures）。

## 3. dash-audit 记分卡（applicability 门控后）

`verdict: REVIEW_FLAGS`；flagged：sa_level_structure（→H2-03）、freshness（→H2-01）、cross_view_linkage（→H2-02）；NOT_APPLICABLE 排除 4 行（wip/alert_governance/kanban/color_congestion，理由：账本型数据质量检查工具，非监控台/看板/KPI 大屏）。

## 4. 跨资产模式（组织级发现，2 资产样本）

| 模式 | 资产1 对比看板 | 资产2 数据质量检查 | 组织级建议 |
|---|---|---|---|
| 键盘不可达（onclick 非聚焦元素） | 48 chips（已修复） | 1,070 TR 行（未修复） | 统一 MutationObserver 补丁组件化复用 |
| 数据新鲜度标识缺失 | ✓ 缺 | ✓ 缺 | 组织级模板加「数据截至」徽章默认项 |
| 对比度失败 ~17–21% | 22/124 | 105/500 | 两个可修模式源：muted 灰字、浅底白字标签 |
| 无自定义 :focus 样式 | ✓（已修复） | ✓ | 低severity（默认焦点环可能足够，按实际行为裁决） |

## 5. 业务方确认表

| 编号 | 摘要 | 类别 | 确认 | 严重度 |
|---|---|---|---|---|
| D2-01 | 底图按钮 onload 无异常防护（边缘场景死态） | ① | ____ | ____ |
| A2-01 | 1070 账本行键盘不可达（详情唯一入口） | ② | ____ | ____ |
| A2-02 | 对比度真实失败 21%（.na 灰 + tY 标签两模式源） | ② | ____ | ____ |
| A2-03 | th 无 scope/caption（加固项） | ②弱 | ____ | ____ |
| H2-01 | 无数据新鲜度标识（跨资产模式） | ③ | ____ | ____ |
| H2-02 | 筛选↔地图不联动 | ③ | ____ | ____ |
| H2-03 | 无 Level-1 例外条 | ③ | ____ | ____ |
| H2-04 | 高彩度=数据编码（排除登记） | ③ | ____ | ____ |

## 6. 工件

```
research/real_asset_audit/
├── GEOGOV_WUHU_DQ_V2_AUDIT_R2.md   (本报告)
├── WUHU_DQ_v2_measures.json        (含 applicability + 审计纪律标注)
├── WUHU_DQ_v2_scorecard.json       (冻结引擎原样输出)
└── REGRESSION_CASES.md             (RC-02 新增：对比度 α 合成)
```

## 5b. 修复批（业务方授权自治范围：缺陷驱动、零设计决策项）

**A2-01 已修复**：工作副本 `~/Downloads/GeoGov_芜湖数据质量检查_修复版R2.html`（原文件未动）。复用资产 1 已验证模式：MutationObserver 幂等补 tabindex（TR 同样补 role=button）+ document 级委托 Enter/Space + `:focus-visible`/tr 负偏移焦点环。验证 7/7：1070/1070 行可聚焦（筛选重渲染后 181/181、恢复后 1070/1070 均保持）、Enter 打开 __sel 裁决详情、无新增 JS 异常、账本/规则表完整性保持。
- 核查时自纠：首轮 F5 复检在 dispatch 后**同步**读取，早于 MutationObserver 微任务 → 误 FAIL；等待渲染稳定后复测通过。属 RC-01 教训族（检查时机），非补丁缺陷。
- 遗留待业务方批：D2-01（onload try/catch，3 行修复）、A2-02（对比度配色需视觉决策）、H2-02（筛选↔地图联动，功能新增需工作流确认）。
