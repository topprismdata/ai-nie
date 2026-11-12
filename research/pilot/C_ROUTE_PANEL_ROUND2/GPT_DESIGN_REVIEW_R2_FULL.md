## 三、正确的页面布局：不是继续调整现有卡片，而是重排信息架构

SAP Fiori 的响应式布局也明确强调按屏幕宽度改变列数、组件排列与内容流，而不是固定两栏比例。<Cite refs={["turn135065search2","turn135065search8"]}/>

### 推荐响应式规则

| 视口宽度 | 推荐布局 | 具体规格 |
|---|---|---|
| ≥1440px | 地图 8 列 + 决策卡 4 列 | 主图区与右栏高度均约 **560–640px** |
| 1024–1439px | **决策摘要横条 + 全宽地图** | 避免将两张地图挤进约 700px 的左栏 |
| 768–1023px | 单地图 + 方案切换 | 默认不做左右双图 |
| ＜768px | 单列任务流 | 地图、指标、路线详情分层展示 |

**针对你这组三张约 1100px 宽的截图，应采用第二种，而不是继续固定左 69%／右 30%。**

<box border radius="lg" padding={3} gap={2}>
  <text weight="medium">1100px 视口推荐布局示意</text>
  <box background="surface-secondary" radius="sm" padding={3}>
    <row align="center" justify="between">
      **拜访规划方案对比**
      <text size="xs" color="secondary">模拟数据 · 口径说明</text>
    </row>
  </box>
  <box border radius="sm" padding={2}>
    <text size="sm">周次 / 星期筛选</text>
  </box>
  <box border radius="sm" padding={2}>
    <text size="sm">视图：路线 / 分布　｜　单图 / 对比</text>
  </box>
  <box border radius="sm" padding={3} gap={2}>
    <text weight="medium">决策摘要：节省 239.2 km（18.7%）</text>
    <grid columns={3} gap={2}>
      <grid-item>
        <box background="surface-secondary" radius="sm" padding={2}>
          <caption>总里程</caption>
          **1281.7 → 1042.5**
        </box>
      </grid-item>
      <grid-item>
        <box background="surface-secondary" radius="sm" padding={2}>
          <caption>最长日路线</caption>
          **−15.8 km**
        </box>
      </grid-item>
      <grid-item>
        <box background="surface-secondary" radius="sm" padding={2}>
          <caption>重错漏</caption>
          **11 → 8**
        </box>
      </grid-item>
    </grid>
  </box>
  <box border radius="sm" padding={3} gap={2}>
    <row align="center" justify="between">
      **拜访路线对比**
      <text size="xs" color="secondary">日期选择 · 最大改善 · 最大退化</text>
    </row>
    <grid columns={2} gap={2}>
      <grid-item>
        <box background="surface-tertiary" radius="sm" minHeight="156px" justify="center" align="center" gap={1}>
          <icon name="map" color="secondary" size="lg"/>
          **原计划**
          <caption>选中日路线</caption>
        </box>
      </grid-item>
      <grid-item>
        <box background="surface-tertiary" radius="sm" minHeight="156px" justify="center" align="center" gap={1}>
          <icon name="map" color="secondary" size="lg"/>
          **优化方案**
          <caption>同一地理尺度</caption>
        </box>
      </grid-item>
    </grid>
    <caption>主图约 520–600px 高；这里仅示意区域关系</caption>
  </box>
  <box border radius="sm" padding={3}>
    **第二屏：21 个工作日的路线差异明细与业务约束**
  </box>
</box>

核心变化是：

**先让用户看到结论，再在地图中解释结论，最后进入具体日期和门店证据。**

而不是让用户先面对 21 条路线的交叉网。

---

## 四、路线模式：必须放弃默认叠加全部 21 条日路线

我的判断很明确：

**不要再把 21 条日路线全部画到同一张地图。**

这不是调整透明度能够解决的问题，而是错误的可视化编码。

### 正确的路线比较机制

<box gap={3}>
  <row align="start" gap={3}>
    <box background="surface-secondary" radius="lg" padding={2} width="44px" align="center">
      <title size="lg">01</title>
    </box>
    <box flex="1" gap={1}>
      **默认：选中单日，对比两种方案**

      左右地图使用同一地理范围、缩放、投影和门店位置，只突出当天线路。

      原计划用红色虚线 `#C94B4B`，优化方案用绿色实线 `#167D71`；颜色之外再通过线型区别。
    </box>
  </row>
  <divider color="subtle"/>
  <row align="start" gap={3}>
    <box background="surface-secondary" radius="lg" padding={2} width="44px" align="center">
      <title size="lg">02</title>
    </box>
    <box flex="1" gap={1}>
      **快速定位：Top-3 差异日路线**

      给出三个快捷入口：节省距离最多、退化最多、最大单日负荷。若同一天符合多项，应去重，并说明依据。

      点击后地图只显示对应日期，而不是把三条线路也永久叠加。
    </box>
  </row>
  <divider color="subtle"/>
  <row align="start" gap={3}>
    <box background="surface-secondary" radius="lg" padding={2} width="44px" align="center">
      <title size="lg">03</title>
    </box>
    <box flex="1" gap={1}>
      **完整覆盖：21 日差异表**

      放在主图下方，按日期列出原里程、优化里程、差值、拜访门店数与约束状态。允许选择任意一天并更新地图。

      不优先做自动轮播；业务分析需要稳定比较，自动变化会干扰判断。
    </box>
  </row>
</box>

### 路线显示的数值规格

| 元素 | 推荐规格 |
|---|---|
| 选中路线 | 2.5px，opacity 0.95 |
| 非选中路线 | 默认隐藏；需要参照时 opacity ≤0.12 |
| 门店点 | 默认 5–6px，选中点 8px |
| 起点和终点 | 10px，附形状或编号区别 |
| 路线方向 | 小箭头或序号 1、2、3… |
| 日里程标签 | 只给当前选中路线显示，12–13px |
| 悬停信息 | 日期、门店序号、原/优里程与差值 |
| 地图缩放 | 左右同步，同一空间包络 |
| 对比操作 | 选中日期一次完成两图更新 |

还有一个不能忽略的业务真实性问题：如果路线只是按门店坐标进行直线连接，而里程是模型模拟数值，那么它只能称为**拜访顺序连线示意**，不能暗示是道路导航线路。

没有真实路网或路径服务时，图上的连线形状不能用来证明 239.2km 的实际道路里程节省。

---

## 五、是否必须引入真实芜湖地理要素？

**如果目标是“芜湖实际拜访规划工作台”，答案是：必须。**

但不必第一阶段就接入完整 GIS 平台或高精度导航路网。

这里有两个不同的合格标准：

- **纯交互机制样机**：可以使用模拟坐标，但必须清楚标记为示意分布，不能暗示是真实芜湖空间。
- **企业业务看板**：至少应使用可溯源的真实地理参照，并确保门店坐标与地理底图的空间关系正确。

目前截图中的矩形网格与散点缺少江河、城区边界和道路参照，无法让用户根据芜湖的地理结构理解路线安排。

### 已核实的官方地理来源

<box gap={2} border radius="lg" padding={3}>
  **首选：<Link url="https://zrzyhghj.wuhu.gov.cn/ztzl/whsbzdtu/index.html" title="芜湖市自然资源和规划局标准地图服务"/>**

  官方提供 2025 年基础要素版、自然地理版、政区版和交通版地图，具有 JPG、TIF、EPS 等格式，可以作为权威地理参照。<Cite refs={["turn504926search0","turn504926search4"]}/>

  **可编程边界备选：<Link url="https://developer.amap.com/api/webservice/guide/api/district" title="高德行政区域查询 API"/>**

  可获取市、区县级行政边界的 `polyline`，但应检查 API 使用许可、坐标系与底图授权。街道级边界不能依赖该接口直接取得。<Cite ref="turn504926search1"/>
</box>

根据芜湖市政府 2026 年行政区划资料，芜湖现辖五个区、无为市、南陵县。<Cite ref="turn996897search5"/>

### 最小可行 GeoJSON 数据层

| 图层 | 最小粒度 | 使用目的 |
|---|---|---|
| 市域轮廓 | 1 个芜湖市整体多边形 | 建立地理范围 |
| 区县轮廓 | 5 区 + 无为市 + 南陵县；按实际门店覆盖范围显示 | 标注区域与空间组团 |
| 长江主干 | 1 条或若干段准确的河道线/面 | 建立东西两岸及过江空间参照 |
| 主干路与过江通道 | 只保留与拜访任务有关的骨干道路 | 帮助解释路线组织 |
| 门店 POI | 真实经纬度；若用模拟点必须明确标记 | 形成实际空间分布 |
| 拜访路线 | 按选中日显示 | 用于业务比较 |

地理底图的视觉样式可以非常克制：

- 行政边界：`#D2DCE7`，1px。
- 长江：浅蓝 `#DCECF5` 面填充，边界 `#9BBFD3`。
- 主干道路：`#E6EBF0`，0.8–1.2px。
- 区县名称：12–13px，`#667085`。
- 门店点与路线保持最主要的视觉权重。

**禁止为了“看起来像芜湖”，给随机生成的模拟门店点套上真实芜湖边界。** 必须先确认门店坐标真实可用，或将整个图明确标记为模拟空间。

也不能混用未经转换的 WGS84、GCJ-02 等坐标数据，否则即使视觉精致，也可能产生空间偏移。

对于对外展示，官方标准地图直接使用及改绘还涉及审图号、授权和审核要求；芜湖政府说明修改标准地图后公开使用需履行相应审核程序。<Cite refs={["turn996897search1","turn504926search2"]}/>

---

## 六、右栏三卡：具体怎么合并？

目前应删除独立的“当前方案摘要”卡，不再在右栏同时保留方案结论、摘要、下一步、指标明细四块。

### 合并为一张「方案决策卡」

<box border radius="xl" padding={3} gap={3}>
  <row align="center" justify="between">
    <title size="lg">方案比较</title>
    <text color="secondary" size="xs">当前模拟口径</text>
  </row>
  <box gap={1}>
    <text color="secondary" weight="medium" size="xs">总里程节省</text>
    <row align="baseline" gap={2}>
      <title size="2xl" color="success" tabularNums>239.2 km</title>
      <text color="success" weight="medium">−18.7%</text>
    </row>
    <text color="secondary" size="sm">原计划 1281.7 km → 优化方案 1042.5 km</text>
  </box>
  <divider color="subtle"/>
  <grid columns={2} gap={3}>
    <grid-item>
      <box gap={1}>
        <caption>单日最长里程</caption>
        <title size="lg" tabularNums>−15.8 km</title>
        <caption>81.3 → 65.5 km</caption>
      </box>
    </grid-item>
    <grid-item>
      <box gap={1}>
        <caption>重错漏</caption>
        <title size="lg" tabularNums>11 → 8</title>
        <caption>减少 3 件</caption>
      </box>
    </grid-item>
  </grid>
  <divider color="subtle"/>
  <box gap={1}>
    <text weight="medium" size="sm">采用前核对</text>
    <row gap={2} align="start">
      <icon name="info" color="secondary" size="sm"/>
      <text size="sm" color="secondary">距离改善不等于全部业务约束满足；需核对门店覆盖、排班条件与路线明细。</text>
    </row>
  </box>
  <button block color="primary" onClick={()=>GenUI.issueNewTurn("请继续细化这张拜访规划方案决策卡的交互规格，包括排班预览动作与业务约束核验")}>细化排班预览交互</button>
  <caption>以上是 UI 结构示意，非当前系统可执行操作。</caption>
</box>

设计实施时，按钮应连接现有原型的真实排班预览行为；不要把其作为正式派班操作。

### 卡片尺寸约束

- 1440px 以上：右栏一张卡，高度 **360–460px**，剩余空间用于简洁说明或选中日信息。
- 1100px 左右：这张卡变成**横向决策摘要区**，置于地图上方。
- 明细表放在地图下方，全宽展开，不继续占据狭窄右栏。
- 不再单独展示大号 `1281.7` 当前方案总里程，因为主比较已经展示这项数字。

**一张卡只讲一个问题：优化后的收益是什么、代价是什么、下一步如何核查。**

---

## 七、统一视觉规格与验收硬门槛

| 要素 | 建议基线 |
|---|---|
| 页面标题 | 24px / 32px / 600，`#1D2939` |
| 一级区块标题 | 18px / 26px / 600 |
| 正文 | 14px / 22px / 400，`#344054` |
| 控件文字 | 13–14px / 500 |
| 非关键元信息 | 12px / 18px，`#667085` |
| KPI 主数值 | 28–32px / 700 |
| 页面外边距 | 20–24px |
| 卡片间距 | 16px |
| 卡片内边距 | 20px |
| 控件高度 | 36px |
| 主图区最小高度 | 520px |
| 圆角 | 8–12px |
| 页面背景 | `#F7F9FC` |
| 卡片背景 | `#FFFFFF` |
| 主交互色 | `#175CD3` |
| 常规边框 | `#E4E7EC` |

所有常规文字和重要图形都需要实际测量对比度。WCAG 2.2 AA 对普通文本通常要求至少 4.5:1，对大文本通常要求 3:1，对必要非文本图形信息要求 3:1；字号达到 14px 不等于自动合规。<Cite refs={["turn135065search0","turn135065search1"]}/>

### 下一次验收不再看“有没有实现按钮”，而看六项结果

1. 1100px 视口没有被挤压的右栏，也没有单行溢出的控制条。
2. 右侧或顶部决策摘要不再重复三次展示同一数字。
3. 地图在指定业务尺度下有可靠空间参照，或清楚标记为纯模拟。
4. 默认路线图没有 21 条线路的全量叠加；用户能追踪任意一天的拜访顺序。
5. 左右方案使用相同空间尺度，能明确解释距离变化及可能牺牲的业务约束。
6. 界面在业务任务场景下提供可辨认的标题、文字、过滤状态和操作入口。

---

## 八、最终裁决

| 项目 | 结论 |
|---|---|
| 当前基础 UI 布局 | **FAIL** |
| 页面响应式结构 | **REVISE** |
| 路线可视化 | **FAIL — 必须换表达方法** |
| 地理真实性 | **FAIL FOR REAL BUSINESS USE** |
| 右栏信息组织 | **REVISE — 三卡合并** |
| 工程测试成果 | 保留，不因视觉失败直接撤销 |
| RC2.3-L1 设计冻结 | **REOPEN** |

**最重要的建议：不要再沿着现有截图做第三轮 CSS 微调。**

这次应该冻结业务逻辑、义务引擎、状态机和数据接口，只重做两件事：

**第一，重新布局：根据视口决定地图与决策区的摆放，不再死守左图右卡。第二，重新表达路线：从 21 条全量叠加改为单日可追踪对比，并建立可信地理参照。**

地图是这页最大的内容，也是当前最大的不合格项。只要它仍然是一张没有地理意义的散点网格或交叉线网，即使文字、卡片和颜色全部修得很漂亮，产品所有人仍有充分理由否决这页设计。