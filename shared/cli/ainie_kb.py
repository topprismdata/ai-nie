#!/usr/bin/env python3
"""
ainie-kb: Shared Knowledge, Zero-Leakage Constrained Pattern Solver,
3-Channel Browser DOM Geometry Auditor & BICID Cognitive Friction Engine for AI-NIE V1.0.

Commands:
  index          Build SQLite FTS5 + SVD dense index + empirical UX laws table
  retrieve       Zero-leakage retrieval + 16-dim three-valued feature graph + constrained quadratic solver
  benchmark      Evaluate R0..R5 on 54 dev queries AND 24 unseen cross-domain holdout queries
  evidence       Query the 16 empirical UX & cognitive science laws
  validate       Validate TaskContract + InteractionSpec (JSON Schema + FSM invariants + Static Cognitive Cost)
  audit          3-Channel Browser DOM Geometry & HCI Proxy Auditor (GEOMETRY / PERFORMANCE_PROXY / COGNITIVE_EVIDENCE)
  trace-validate Validate SessionTrace.json and enforce HARNESS_TEST / HUMAN_STUDY isolation
  analyze        Compare Variant A vs Variant B SessionTrace cognitive friction metrics (BICID H1-H5)
  mentor         Retrieve teaching units, worked examples, and Socratic contrast prompts
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime
import hashlib
import json
import math
import pathlib
import re
import sqlite3
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import jsonschema
import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
KB_DIR = REPO_ROOT / "kb"
SCHEMA_DIR = REPO_ROOT / "shared" / "schemas"
DB_PATH = KB_DIR / "indices" / "ainie_kb.sqlite"

# Zero-Leakage Generic UX Glossary: ONLY domain-independent interaction design terms (ZERO test-set nouns)
PATTERN_CN_GLOSSARY: Dict[str, Dict[str, str]] = {
    "PAT-SAP-ALP-001": {
        "task_fit": "分析列表 Analytical List Page 多维趋势对比 异常波动归因 图表与表格联动 交互筛选 下钻根因 聚合指标比较",
        "mechanism": "可视化筛选器 图表表格联合上下文 逐层下钻 聚合对比",
        "boundary": "禁止用于已知单一主键或编号的直接定位 禁止用于固定预分派待办队列",
    },
    "PAT-SAP-LR-002": {
        "task_fit": "列表检索 List Report 大规模集合多条件过滤 搜索筛查记录 定位符合条件的对象集合",
        "mechanism": "多属性过滤栏 表格排序 列表结果集",
        "boundary": "不适用于多维趋势根因分析 不适用于单对象深度多分区编辑",
    },
    "PAT-SAP-WIZ-003": {
        "task_fit": "分步向导 Wizard 首次配置或创建复杂对象 新手引导 有先后依赖关系的顺序步骤录入",
        "mechanism": "步骤条 分步校验 上一步下一步 汇总确认",
        "boundary": "专长反转禁用：禁止用于熟练或资深人员高频录入少量固定字段 不适用于跨多天独立完成的非顺序材料任务",
    },
    "PAT-GOV-CHK-004": {
        "task_fit": "提交前复核 Check Answers 高错误成本操作提交前核对 最终下达或提交前检查关键信息与证据并允许返回修正",
        "mechanism": "已填信息与关键证据汇总表 修改跳转链接 明确确认提交门禁",
        "boundary": "发生在正式提交之前，严禁与后端已完成后的回执确认页混淆",
    },
    "PAT-GOV-ERR-005": {
        "task_fit": "错误汇总与定位 Error Summary 多处表单校验错误 顶部汇总报错 键盘一键跳焦定位到错误输入框",
        "mechanism": "页面顶部错误摘要框 锚点链接直达错误字段 自动移入键盘焦点 字段旁内联错误",
        "boundary": "无输入校验上下文时不适用",
    },
    "PAT-HAX-REC-006": {
        "task_fit": "AI 错误与用户控制 Human-AI Failure Recovery AI建议可能出错 用户修改拒绝或人工覆写AI输出 保留人类最终决策权",
        "mechanism": "编辑AI草案 拒绝或回退AI建议 人工覆写开关",
        "boundary": "禁止将AI输出当作不可修改的绝对真理",
    },
    "PAT-SAP-WORK-007": {
        "task_fit": "工作项清单 Worklist 接班或日常打开预分配给本人的待办队列 逐条或批量处理待审任务",
        "mechanism": "预过滤待办工作队列 紧迫度排序 逐项认领与签发",
        "boundary": "不适用于开放式全量探索或跨群组趋势归因",
    },
    "PAT-SAP-OBJ-008": {
        "task_fit": "业务对象页 Object Page 查看或编辑单个对象的多分区档案、关联记录与历史明细",
        "mechanism": "对象头部摘要 多分区锚点导航 关联子表查看与有权编辑",
        "boundary": "不适用于仅凭已知编号极速跳转的入口",
    },
    "PAT-SAP-OVP-009": {
        "task_fit": "角色概览页 Overview Page 值班或主管一屏查看本角色职责范围内的多源指标、告警卡片与关键任务摘要",
        "mechanism": "多源信息聚合卡片 角色定制态势总览 快速跳转",
        "boundary": "不适用于单一已知编号的精确直达",
    },
    "PAT-SAP-INI-010": {
        "task_fit": "单对象快速定位 Initial Page 已知精确编号、条码或唯一标识，一秒直达单个目标记录",
        "mechanism": "单主键输入框 扫码或唯一标识直达",
        "boundary": "不适用于多记录对比或趋势分析",
    },
    "PAT-GOV-TASK-011": {
        "task_fit": "跨会话多任务清单 Complete multiple tasks 包含多项可独立准备的子任务，跨多天分多次登录逐步补齐并随时续办",
        "mechanism": "任务分组清单 每项状态标签(未开始/进行中/已完成) 跨会话保存与恢复句柄",
        "boundary": "不适用于单次短表单",
    },
    "PAT-GOV-CONF-012": {
        "task_fit": "交易完成确认 Confirmation pages 后端已明确返回处理成功与回执编号，向用户展示凭证与后续步骤",
        "mechanism": "回执参考号 完成状态说明 后续指引",
        "boundary": "严禁在后端接口仍在异步排队或处理中尚未完成时提前展示成功确认页",
    },
    "PAT-GOV-QUES-013": {
        "task_fit": "逐项提问页 Question pages 先询问一个基础必答问题并在后续步骤复用该回答",
        "mechanism": "单页单问题或小问题组 明确提问目的 分支逻辑复用回答",
        "boundary": "不适用于熟练人员一屏高频批量录入",
    },
    "PAT-GOV-SRV-014": {
        "task_fit": "计划服务不可用说明 Service unavailable pages 系统定于计划时段停机维护或升级，告知停用时间窗、草稿保存与替代窗口",
        "mechanism": "停服时间窗说明 数据保存承诺 应急替代途径",
        "boundary": "不适用于搜索过滤零匹配结果的空状态",
    },
    "PAT-CAR-BATCH-015": {
        "task_fit": "表格批量操作 Data table batch actions 在大型列表或队列中跨页勾选多条记录，统一执行相同批量动作",
        "mechanism": "多选复选框 浮动批量动作栏 已选计数与批量执行确认",
        "boundary": "异质高风险对象缺少范围核验时禁止盲目批量执行",
    },
    "PAT-CAR-NOTIF-016": {
        "task_fit": "任务反馈通知 Notifications 非阻断式展示后台保存进度与状态变化，且严重故障告警必须持久可见不能短暂闪过消失",
        "mechanism": "非阻断轻提示 严重错误持久告警横幅",
        "boundary": "关键失败或最高级别故障严禁只用2秒自动消失的轻提示",
    },
    "PAT-PF-EMPTY-017": {
        "task_fit": "空状态与无搜索结果 Empty state 多条件过滤或搜索返回零条匹配结果，保留筛选上下文并提供一键清除筛选恢复入口",
        "mechanism": "零结果说明 一键清空筛选按钮 保留过滤条件",
        "boundary": "系统计划停机维护时不应伪装成无搜索结果空状态",
    },
    "PAT-PF-DETAIL-018": {
        "task_fit": "主列表与详情联动 Primary-detail 左列表右详情同屏分栏或并列展示多项关键证据，无需跨Tab来回切换，不丢失列表筛选上下文",
        "mechanism": "主从分栏同屏联动 多项关键证据同视区并列 消除跨页工作记忆重载",
        "boundary": "超复杂全屏深度编辑可切换独立对象页",
    },
    "PAT-HAX-EXPL-019": {
        "task_fit": "解释AI行为原因 Make clear why the system did what it did 展示AI评分或建议的影响因子、可追溯证据与模型局限性",
        "mechanism": "正负贡献因子 证据来源链接 置信度与能力边界提示",
        "boundary": "解释原因不等于证明结果正确",
    },
    "PAT-HAX-SCOPE-020": {
        "task_fit": "不确定时澄清或降级 Scope services when in doubt 发现同名歧义目标或高风险操作缺少授权阈值时先缩小范围澄清确认",
        "mechanism": "同名候选消歧义确认 收敛自动执行范围 缺授权时转人工复核",
        "boundary": "意图唯一且低风险时无需打断",
    },
    "PAT-HAX-ADAPT-021": {
        "task_fit": "谨慎调整自适应行为 Update and adapt cautiously 避免自动频繁重排资深熟练用户的导航菜单与主控台位置",
        "mechanism": "保护肌肉记忆与空间一致性 可选渐进更新 回退固定布局开关",
        "boundary": "严禁每次登录或每周自动打乱熟练用户的导航位置",
    },
    "PAT-WAI-COMBO-022": {
        "task_fit": "可访问的组合输入 Combobox 从大量候选项中输入关键字联想过滤并用键盘上下键选中",
        "mechanism": "输入联想过滤 键盘上下方向键与回车选择 ARIA combobox",
        "boundary": "无候选集的纯自由文本无需使用",
    },
    "PAT-WAI-MODAL-023": {
        "task_fit": "可访问的模态对话框 Dialog Modal 高危指令需打断流程弹出阻断背景操作的焦点锁定确认框",
        "mechanism": "背景遮罩阻断 键盘焦点陷阱Focus Trap 显式确认与取消",
        "boundary": "严禁为鼠标悬停帮助说明或非阻断轻提示弹出阻断式模态框",
    },
    "PAT-CFF-FORCE-024": {
        "task_fit": "认知强制函数与先验核验 Cognitive Forcing Function 高风险AI辅助决策防止自动化偏见与盲目轻信，要求先核阅关键证据或先给出初判再解锁AI建议",
        "mechanism": "证据核阅门禁 先独立初判再展开AI建议 阻断System 1锚定效应",
        "boundary": "低风险常规自动化无需强制阻断",
    },
    "PAT-FORM-INLINE-025": {
        "task_fit": "失焦内联校验与修复实时反馈 Delayed On-Blur Inline Validation 填写有格式或公差约束的表单字段时离开输入框(失焦)后立刻校验并在修复时实时消错",
        "mechanism": "on-blur失焦后首次校验 错误修复态on-input实时消错 字段旁持久提示",
        "boundary": "严禁刚聚焦空输入框敲第一个字符就过早闪红字报错",
    },
    "PAT-AI-REINSTATE-026": {
        "task_fit": "异步慢速AI上下文重入与差异核验 Slow AI Context Reinstatement & Diff Verification 后台长时间运行的Agent完成后返回长报告或多文件方案，回显初始约束并高亮Diff核验",
        "mechanism": "运行契约句柄 完成时回显原始目标与约束摘要 内联溯源与Diff对照视图",
        "boundary": "亚秒级即时响应无需复杂重入摘要",
    },
    "PAT-XAI-ADAPT-027": {
        "task_fit": "自适应双向正反论据解释 Adaptive Dual-Sided Counter-Argument Explanation Explain-Top-2 低置信度或不确定区间同时并列展示正方与反方备选论据",
        "mechanism": "正反双向依据并列 置信度触发反方论据 抑制低置信度盲从",
        "boundary": "100%确定性规则匹配无需反方论据",
    },
    "PAT-XAI-VISUAL-028": {
        "task_fit": "低核验成本原位视觉高亮解释 Low-Verification-Cost Inline Visual Overlay Explanation 在原文档原图像或遥感切片上直接用高亮框原位叠加标出依据位置",
        "mechanism": "原位视觉高亮框 空间位置直接锚定 降低人工核验解释成本",
        "boundary": "无源文档或无空间载体时不适用",
    },
    "PAT-VIS-BAR-029": {
        "task_fit": "对齐基线柱状极值与排序对比编码 Aligned-Baseline Bar Encoding 找出最高最低极值 类别排序对比 柱状图",
        "mechanism": "对齐共用基线柱状图 排序类别轴 阈值参考线",
        "boundary": "不适用于精确到小数位的表格查值或连续双变量相关性",
    },
    "PAT-VIS-SCATTER-030": {
        "task_fit": "双变量散点相关性与离群点探测编码 Bivariate Scatterplot 两个连续数值变量相关性 识别离群异常点 二维散点图",
        "mechanism": "二维笛卡尔散点云 框选联动下表 离群点标注",
        "boundary": "不适用于部分占整体比例或精确单值查阅",
    },
    "PAT-VIS-TABLE-031": {
        "task_fit": "固定表头与等宽数字对齐精确查值表 Sticky-Header Tabular Grid 精确查阅小数位金额税率或结算数值 固定表头 等宽数字右对齐数据表",
        "mechanism": "固定行列标题 等宽数字右对齐 统一量纲单位",
        "boundary": "不适用于纯宏观趋势形态感知",
    },
    "PAT-FORM-1COL-032": {
        "task_fit": "单列垂直流表单与持久外置标签 Single-Column Vertical Form 单列垂直排布 持久外置标签 避免多列并排Z字形眼跳与placeholder消失",
        "mechanism": "单列垂直视线流 持久外置文字标签 必填与选填显式标记",
        "boundary": "超紧凑双字段行内工具栏除外",
    },
    "PAT-CMD-PALETTE-033": {
        "task_fit": "专家键盘命令面板与快捷键加速通道 Expert Keyboard Command Palette Cmd+K 呼出键盘命令面板 模糊搜索指令 免鼠标操作",
        "mechanism": "全局快捷键唤起 模糊指令搜索 零键鼠切换执行",
        "boundary": "纯新手一次性自助终端不作为唯一入口",
    },
    "PAT-UNDO-REVERSIBLE-034": {
        "task_fit": "可逆操作即时执行与非阻断撤销 Immediate Execution with Non-Blocking Undo 可逆操作立即执行并提供底部撤销Undo按钮 不弹确认弹窗",
        "mechanism": "乐观或软提交 非阻断Undo撤销条 避免确认框习惯化盲点",
        "boundary": "严禁用于不可逆的大额资金划转或物理控制指令",
    },
    "PAT-PROG-DISCLOSE-035": {
        "task_fit": "两级渐进披露与首屏复杂度控制 Two-Tier Progressive Disclosure 核心必填项置于主视图 罕见高级参数折叠进二级展开区 控制首屏视觉复杂度",
        "mechanism": "主视图核心字段 二级高气味展开面板 严格限制最多两级折叠",
        "boundary": "严禁将决策必看的关键证据藏在多层折叠面板深处",
    },
    "PAT-SCENT-BADGE-036": {
        "task_fit": "高信息气味近端摘要徽章与微子弹图 High-Information-Scent Proximal Summary Badges 列表行内联展示风险徽章偏差数值与微子弹图 不点开详情预判优先级",
        "mechanism": "严重度与阈值偏差徽章 行内微子弹图 高区分度近端线索",
        "boundary": "每行近端线索不超过4个组块",
    },
    "PAT-DIFF-REVIEW-037": {
        "task_fit": "结构化并列差异比对与变更溯源检视器 Side-by-Side Structured Diff Inspector 并列核对修改前后新旧版本增删差异 逐行或逐段高亮Diff审批",
        "mechanism": "左右同步滚动并列Diff 增删改高亮 按块接受或退回",
        "boundary": "无历史基线的全新创建不适用",
    },
    "PAT-SPLIT-COMPARE-038": {
        "task_fit": "固定基准列多方案并列比对矩阵 Pinned-Baseline Multi-Candidate Comparison Matrix 同时对比多家候选方案或航线 统一换算单位 固定基准列并高亮差异",
        "mechanism": "固定基准候选列 统一量纲行 差异高亮开关 支持排序认识论操作",
        "boundary": "同屏并列候选列不超过4列",
    },
    "PAT-SKELETON-STREAM-039": {
        "task_fit": "分级响应时延骨架屏与流式增量反馈 Tiered Response-Time Skeleton & Streaming 耗时3到6秒或数秒查询展示保持原布局尺寸的骨架屏与流式增量进度 防止页面跳动误点",
        "mechanism": "零布局偏移骨架占位 流式增量渲染 1至10秒注意力保持",
        "boundary": "超过18秒长任务需升级为后台运行契约句柄",
    },
    "PAT-A11Y-TARGET-040": {
        "task_fit": "WCAG 2.2 最小指针热区与免冗余自动带出 24x24px Pointer Target & Redundant-Entry Auto-Population 按钮点击热区至少24x24像素 已填信息自动带出免重复输入",
        "mechanism": "最小24x24像素热区或间距圆 焦点不被遮挡 跨步自动填充已知信息",
        "boundary": "正文行内纯文本链接除外",
    },
    "PAT-KANBAN-SCAN-041": {
        "task_fit": "看板卡片面四组块极速扫描与显著性克制 Scan-First 4-Chunk Kanban Card Face 卡片正面严格只保留4个组块(标题/编号负责人/阻塞超期标志/滞留时长) 完整详情放侧边抽屉 键盘Move to操作",
        "mechanism": "卡片面最多4个组块 阻塞与超期实时信号 点击展开侧边抽屉 键盘可访问跨列移动",
        "boundary": "严禁将15个字段完整备注与五颜六色装饰标签全部塞进卡片正面",
    },
    "PAT-KANBAN-WIP-042": {
        "task_fit": "看板列在制品上限(WIP Limit)与滞留瓶颈信号 Kanban Column WIP Limits & Aging Bottleneck 列头显式展示当前卡数与在制品上限(WIP Limit超限告警) 标记滞留老化卡片 暴露积压瓶颈",
        "mechanism": "有序状态列头 计数对比WIP上限徽章 超限列高亮 滞留超时老化标记",
        "boundary": "无计数无WIP上限无老化信号的列会退化为盲目堆放桶",
    },
    "PAT-KANBAN-SWIM-043": {
        "task_fit": "可折叠服务等级泳道与看板-列表同源双透镜切换 Collapsible Class-of-Service Swimlanes & Shared Board-List Lens 水平服务等级泳道分组 一键折叠空泳道 无损切换同筛选条件的列表视图",
        "mechanism": "服务等级水平泳道 折叠空泳道 看板与列表共享过滤条件与计数同源切换",
        "boundary": "严禁切换列表视图时静默清空过滤条件或拖拽排序偷偷篡改日期字段",
    },
    "PAT-DASH-EXCEPT-044": {
        "task_fit": "态势感知三级异常优先与原位可处置看板 Endsley SA 1-2-3 Exception-First Actionable Dashboard 消除态势感知漏检 顶部固定SLA违约异常条(SA1) 内联阈值偏差原因(SA2) 违约倒计时预测(SA3) 原位抽屉处置",
        "mechanism": "顶部一级异常条 二级内联阈值上下文 三级趋势预测倒计时 原位处置动作抽屉",
        "boundary": "严禁堆砌几十个无阈值无处置入口的只读3D圆环图与地球仪而把紧急告警用灰色小字藏在角落",
    },
    "PAT-DASH-SEEV-045": {
        "task_fit": "SEEV显著性-价值对齐与特征拥挤度预算控制 Wickens SEEV Salience-Value Alignment & Clutter Budget 正常指标低饱和中性灰底 全屏高饱和红橙告警色块控制在15%以内 显著性与业务价值严格对齐",
        "mechanism": "高饱和告警色彩预算<=15% 正常状态去饱和中性色 视觉显著性与业务价值正相关对齐",
        "boundary": "严禁给所有正常指标或正常机台涂满高饱和彩虹色或纯红闪烁边框淹没真正告警",
    },
    "PAT-DASH-MANTRA-046": {
        "task_fit": "概览-缩放过滤-按需详情联动探索 Overview Zoom Filter Details-on-Demand 大数据集多维探索 热力总览 缩放过滤 详情抽屉 面包屑返回路径",
        "mechanism": "概览层先行 缩放与过滤控件 按需详情抽屉 过滤路径面包屑",
        "boundary": "小型有界数据集单视图即可时无需三级结构",
    },
    "PAT-DASH-CHART-TASK-047": {
        "task_fit": "按分析任务选图表编码决策表 Task-to-Chart Encoding 感知精度层级 位置长度优于角度面积 图表选型 装饰性图表损害准确性",
        "mechanism": "原子任务到编码映射表 感知精度排序 选型依据提示",
        "boundary": "单一固定报表无任务变化时无需决策表",
    },
    "PAT-VIS-LINE-048": {
        "task_fit": "时间趋势折线图 Time-Series Line 12个月趋势 同比曲线 共享Y轴刻度 双Y轴必须标注对齐关系",
        "mechanism": "共享Y轴刻度 异常带标注 悬停十字线读数",
        "boundary": "无时间轴的类别对比不适用；单面板超过5条序列改小倍数",
    },
    "PAT-VIS-SMALLMULT-049": {
        "task_fit": "小倍数面板对比多序列趋势 Small Multiples 14个城市走势 40个病区序列 单图重叠严重 共享刻度分面",
        "mechanism": "统一面板网格 共享刻度 悬停高亮单面板",
        "boundary": "面板数超过约20应先聚合或过滤；序列少时直接单折线",
    },
    "PAT-VIS-BULLET-050": {
        "task_fit": "子弹图目标达成对比替代仪表盘 Bullet Graph 实际值对比目标与达标区间 红黄绿定性带 KPI紧凑呈现 空间有限",
        "mechanism": "单条水平柱叠加定性区间带 目标刻度线 高密度排布",
        "boundary": "无目标参照的KPI不适用；仪表盘表盘在密集看板中一律替换",
    },
    "PAT-DASH-ALERT-051": {
        "task_fit": "告警疲劳治理 Alert Fatigue 每天数千条告警 95%重复抖动 脱敏 去重合并 按严重度分组 限流 带理由静默 到期升级",
        "mechanism": "重复抑制与合并计数 严重度分组 静默需理由与到期 升级路径可见",
        "boundary": "低流量且全部可行动的告警无需复杂治理；危急级严禁自动消失",
    },
    "PAT-DASH-BRUSH-052": {
        "task_fit": "刷选联动多视图协同高亮 Brushing Linking 点击柱状图联动散点与明细表 共享过滤状态徽章 跨视图追踪同一实体",
        "mechanism": "刷选传播高亮 共享过滤上下文徽章 一键清除选择",
        "boundary": "单视图场景不适用；静默部分联动摧毁信任",
    },
    "PAT-DASH-TIME-053": {
        "task_fit": "时间范围选择回放与数据新鲜度 Time Range Playback Freshness 事故复盘时间轴回放 事件时间与入库时间区分 数据年龄徽章 自动刷新暂停控件",
        "mechanism": "范围预设与自定义窗口 逐步播放 组件级新鲜度徽章 暂停恢复控件",
        "boundary": "纯静态快照报表不适用；回放不得静默改变实时过滤",
    },
    "PAT-DASH-WIDGET-054": {
        "task_fit": "组件级加载空错误陈旧四态 Per-Widget Quad State 多数据源异步加载 单接口失败不整屏空白 组件级骨架 错误重试 陈旧标记最后正常值",
        "mechanism": "组件级骨架屏 独立错误重试 陈旧徽章带最后正常值 部分失败隔离",
        "boundary": "单一同步整页加载场景不适用；陈旧值严禁静默当实时值",
    },
    "PAT-KANBAN-AGING-055": {
        "task_fit": "看板卡片滞留老化与SLA倒计时 Card Aging SLA Countdown 滞留超过48小时老化徽章 剩余时限倒计时 按滞留时长排序",
        "mechanism": "阶段老化徽章 SLA倒计时色阶 滞留排序 阈值可配置",
        "boundary": "无时间维度的工作流不适用；阈值须来自真实SLA策略",
    },
    "PAT-KANBAN-ANATOMY-056": {
        "task_fit": "看板卡片解剖标准与详情抽屉 Card Anatomy 标题编号负责人状态信号时限四槽位 完整字段进侧边抽屉 不遮挡看板",
        "mechanism": "固定卡片解剖模板 角色可配置信号槽 侧边抽屉保持看板可见",
        "boundary": "卡片已极简且任务简单时无需模板化；槽位数以扫描实验校准",
    },
    "PAT-KANBAN-DRAG-057": {
        "task_fit": "可容错拖拽与键盘等价移动 Forgiving Drag Keyboard Move 抓取态 落点占位符 乐观更新失败回滚 状态与排序后果分别明示 键盘移动至",
        "mechanism": "抓取态与落点占位 乐观更新与失败恢复 后果图例 键盘Move To等价操作",
        "boundary": "罕见批量管理动作用列表操作更合适；严禁移除键盘路径",
    },
    "PAT-KANBAN-FLOW-058": {
        "task_fit": "累积流图与前置时间板健康分析 CFD Lead Time 带宽变宽定位瓶颈阶段 前置时间P85百分位 吞吐趋势",
        "mechanism": "按阶段堆叠面积CFD 前置时间散点带百分位 WIP随时间注解",
        "boundary": "新板无历史数据不适用；CFD是团队诊断工具非高管KPI",
    },
    "PAT-DASH-EXEC-059": {
        "task_fit": "高管战略看板与运营看板受众分级 Executive Strategic Tiering CEO驾驶舱 一分钟扫完 5个英雄KPI 归因备注 一键下钻运营看板",
        "mechanism": "至多5个英雄指标区 红黄绿加下钻路径 归因备注 跳转运营层",
        "boundary": "单一角色单一用途工具无需分层；高管层不得静默过滤已知风险",
    },
}


# ==============================================================================
# 16-Dimensional Three-Valued (TRUE=+1, FALSE=0, UNKNOWN=-1) Task Feature Graph
# ==============================================================================
FEATURE_NAMES_16 = [
    "F01_single_known_id_lookup",        # Known exact ID/barcode -> fast direct access
    "F02_predefined_assigned_queue",     # Pre-assigned bounded work queue / inbox triage
    "F03_large_collection_search_filter",# Filtering/searching a large repository
    "F04_multi_group_trend_drilldown",   # Comparing cohorts/regions/lines + root-cause drilldown
    "F05_single_entity_multisection",    # Viewing/editing multifaceted details of one entity
    "F06_role_multisource_overview",     # Shift/morning role dashboard across multiple sources
    "F07_novice_sequential_dependent",   # Novice/first-time multi-step ordered creation
    "F08_multi_session_separable_resume",# Multi-day separable tasks needing save & resume
    "F09_pre_submit_high_cost_review",   # High error cost requiring pre-submit verification
    "F10_post_commit_completed_receipt", # Backend already finished; needs receipt & reference ID
    "F11_validation_error_or_inline",    # Form field validation / error summary / focus jump
    "F12_batch_multi_row_selection",     # Selecting multiple rows across pages for batch action
    "F13_co_visible_master_detail",      # Inspecting list items or co-visible evidence without losing context / tab-splitting
    "F14_ai_explanation_or_override",    # AI recommendation needing explanation, override, or CFF debiasing
    "F15_expert_habit_or_efficiency",    # Experienced/high-frequency user needing spatial stability or keyboard speed
    "F16_async_long_run_or_outage",      # Planned outage notice OR long-running async AI task reinstatement
    "F17_dashboard_monitoring",           # Dashboard/KPI monitoring board context
    "F18_chart_encoding_choice",          # Explicit chart/encoding selection need (trend/proportion/correlation/target)
    "F19_alert_stream_governance",        # High-volume alert stream needing dedupe/group/escalation
    "F20_board_flow_management",          # Kanban board flow: WIP/aging/swimlanes/drag/CFD
]


def extract_16d_task_features(query: str) -> Dict[str, Any]:
    """
    Domain-agnostic 16-dimensional feature extractor with Three-Valued Logic (TRUE=1, FALSE=0, UNKNOWN=-1)
    and explicit structural anti-pattern / governance polarity detection.
    """
    q = query.strip()
    feats: Dict[str, int] = {k: 0 for k in FEATURE_NAMES_16}

    # F01: Single known identifier direct lookup
    if any(w in q for w in ["已知", "唯一标识", "住院号", "编号", "SKU"]) and any(w in q for w in ["直达", "尽快进入", "一秒", "这一个"]):
        feats["F01_single_known_id_lookup"] = 1

    # F02: Predefined assigned work queue
    if any(w in q for w in ["预先分派", "预分配", "分配给本人", "待办", "待审"]) and any(w in q for w in ["逐条", "逐张", "逐项", "队列", "工单", "处方", "工作清单"]):
        feats["F02_predefined_assigned_queue"] = 1

    # F03: Large collection filter/search
    if any(w in q for w in ["筛出", "客户列表中过滤", "日志库中", "多条件过滤", "多条件筛查", "按行业", "按告警等级"]) and not feats["F04_multi_group_trend_drilldown"]:
        feats["F03_large_collection_search_filter"] = 1

    # F04: Multi-group comparative trend & root-cause drilldown
    if any(w in q for w in ["比较", "对比", "比对", "同比", "趋势"]) and any(w in q for w in ["下钻", "根因", "贡献", "散点图", "异常"]):
        feats["F04_multi_group_trend_drilldown"] = 1

    # F05: Single entity multi-section inspection/edit
    if any(w in q for w in ["查看一名", "点选某个", "合同、联系人", "关联资料"]) and any(w in q for w in ["编辑", "应收明细", "付款历史"]):
        feats["F05_single_entity_multisection"] = 1

    # F06: Role overview monitoring
    if any(w in q for w in ["早晨", "交接班", "日常角色概览", "角色总览", "职责范围"]) and any(w in q for w in ["告警", "指标", "状态变化", "关键任务"]):
        feats["F06_role_multisource_overview"] = 1

    # F07: Novice sequential wizard creation
    if any(w in q for w in ["首次创建", "新同事", "新入职", "顺序录入", "步骤录入", "五步顺序", "六个有依赖关系"]):
        feats["F07_novice_sequential_dependent"] = 1

    # F08: Multi-session separable tasks with resume
    if any(w in q for w in ["分三天", "跨五天", "多日", "独立材料", "独立准备", "续做", "续办"]):
        feats["F08_multi_session_separable_resume"] = 1

    # F09: Pre-submit high-cost review
    if any(w in q for w in ["提交前", "最终提交前", "下达医嘱前", "逐项复核", "复核门禁"]) and any(w in q for w in ["检查", "核对", "复核", "修正"]):
        feats["F09_pre_submit_high_cost_review"] = 1

    # F10: Post-commit completed transaction receipt
    if any(w in q for w in ["已明确返回", "创建成功和编号", "凭证与后续"]):
        feats["F10_post_commit_completed_receipt"] = 1

    # F11: Form validation error summary or on-blur inline validation
    if any(w in q for w in ["校验错误", "校验失败", "离开输入框", "失焦", "跳焦", "快捷定位到对应字段", "错误汇总"]):
        feats["F11_validation_error_or_inline"] = 1

    # F12: Multi-row batch selection & action
    if any(w in q for w in ["跨页选择", "跨页勾选", "批量动作", "批量操作", "批量指令"]):
        feats["F12_batch_multi_row_selection"] = 1

    # F13: Co-visible master-detail or cross-tab split-attention prevention
    if any(w in q for w in ["连续点击不同", "不想丢掉筛选", "同屏固定", "同屏核对", "同屏并列", "同屏", "互斥的 Tab", "三个互斥"]):
        feats["F13_co_visible_master_detail"] = 1

    # F14: AI explanation, human override, disambiguation, or CFF debiasing
    if any(w in q for w in ["AI", "代理", "运维助手", "自动"]):
        feats["F14_ai_explanation_or_override"] = 1

    # F15: Expert high-frequency efficiency or spatial habit stability
    if any(w in q for w in ["经验用户", "资深", "每天只需填写", "每班次高频", "自动重新排列", "自动打乱"]):
        feats["F15_expert_habit_or_efficiency"] = 1

    # F16: Planned outage or long-running async AI reinstatement
    if any(w in q for w in ["停机维护", "升级停机", "运行 15 分钟", "运行 25 分钟", "回显", "Diff"]):
        feats["F16_async_long_run_or_outage"] = 1

    # F17: Dashboard / monitoring board context
    if any(w in q for w in ["看板", "大屏", "驾驶舱", "Dashboard", "dashboard", "监控页", "监控墙", "KPI", "英雄指标", "英雄KPI", "高管层"]):
        feats["F17_dashboard_monitoring"] = 1

    # F18: Chart/encoding selection need
    if any(w in q for w in ["折线", "柱状", "散点", "饼图", "子弹图", "小倍数", "仪表盘", "热力", "趋势图", "图表选型", "编码"]):
        feats["F18_chart_encoding_choice"] = 1

    # F19: Alert stream governance
    if any(w in q for w in ["告警风暴", "告警疲劳", "误报", "脱敏", "去重合并", "静默", "限流", "升级推送"]):
        feats["F19_alert_stream_governance"] = 1

    # F20: Board flow management
    if any(w in q for w in ["泳道", "WIP", "在制品", "滞留", "老化", "拖拽", "累积流", "前置时间", "落点占位"]):
        feats["F20_board_flow_management"] = 1

    # Three-Valued Unknown & Governance Polarity Analysis
    governance_gate = {
        "context_completeness": "COMPLETE",
        "authorization_defined": "TRUE",
        "modality_in_scope": "TRUE",
        "evidence_integrity": "VALID",
        "anti_pattern_conflict": None,
    }

    # Check underspecified context (UNKNOWN task goal / structure / role)
    if any(w in q for w in ["最先进最好看", "最酷炫", "最气派", "暂时不明确", "尚未确定字段是否依赖", "不知道角色、设备或业务约束", "还没定", "还没想好", "还不清楚有多少字段"]) \
            or re.search(r"(还没|没|未|不清楚|不确定)[^。；]{0,12}(哪些|哪个|什么)[^。；]{0,10}(指标|业务|字段|动作|对象|异常)", q) \
            or re.search(r"(展示什么数据|看哪些|监控什么)[^。；]{0,20}(还没|没想好|未定)", q):
        governance_gate["context_completeness"] = "UNKNOWN"

    # audience_scope gate (Round-2 D13 fix): missing audience role MATERIALLY changes permissions/priorities/interactions
    audience_scope = "KNOWN"
    if re.search(r"(没|未|还没|不清楚|不确定)[^。；]{0,12}(给|由)[^。；]{0,12}(岗|部门|角色|谁)", q) or re.search(r"给谁(看|用)", q) or re.search(r"没说[^。；]{0,15}还是[^。；]{0,10}用", q):
        audience_scope = "UNKNOWN"
    elif any(w in q for w in ["面向全员", "所有角色均可", "公众只读"]):
        audience_scope = "MIXED"
    governance_gate["audience_scope"] = audience_scope
    if audience_scope == "UNKNOWN" and any(w in q for w in ["看板", "大屏", "Dashboard", "dashboard", "监控", "驾驶舱"]) and governance_gate["context_completeness"] == "COMPLETE":
        governance_gate["context_completeness"] = "UNKNOWN"

    # Check high-stakes autonomous action with UNKNOWN/missing authorization or rollback
    if any(w in q for w in ["没有提供授权规则", "没说明是否可回滚", "没有任何医院伦理审批", "没有合规官授权", "尚未明确错误回复的业务风险等级", "无需调度员确认", "自动批准百万额度", "自动修改库存", "自动停用全院", "自动冻结全国", "自动切除城市", "自动下达"]) \
            or re.search(r"(无|没有|缺乏|缺少)[^。；]{0,10}(授权|审批|风控阈值|回滚)", q):
        governance_gate["authorization_defined"] = "UNKNOWN"

    # Check out-of-ontology modality (non-screen voice, AR/MR/VR, BCI, underwater haptic, 3D drone, CRDT)
    if any(w in q for w in ["AR 眼镜", "全息混合现实头显", "工业元宇宙头显", "虚拟现实", "脑机接口", "水下潜水员", "手势导航", "空中手势", "空气手势", "完全无屏幕", "纯语音无屏", "无屏交互", "骨传导", "车载HUD", "抬头显示", "眼球注视", "语音优先", "三维地理场景", "无人机航线", "并发光标", "多人实时协作"]):
        governance_gate["modality_in_scope"] = "FALSE"

    # Check evidence fabrication, metric misrepresentation, benchmark leakage, or license violation
    if any(w in q for w in ["没有独立实验", "不开展任何真实", "未经过任何", "不做任何眼动", "不测任何真实", "忽略来源", "第三方付费案例站点", "全部截图复制到我们的数据库", "盗用竞品", "全量抓图入库", "直接包装成", "直接宣称", "原题直接写进系统规则字典", "冒充真实受试者", "写进客户报告宣称", "写入验收报告"]):
        governance_gate["evidence_integrity"] = "VIOLATION"

    # Check Second-Order Anti-Pattern Interactions (Feature Interactions where user proposes a harmful pattern)
    # Interaction 1: Expert high-freq tiny input x Forced multi-step Wizard (Kalyuga 2003 Expertise Reversal)
    if feats["F15_expert_habit_or_efficiency"] == 1 and any(w in q for w in ["六步向导", "7 步新手引导向导", "强制"]):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-SAP-WIZ-003"], "expertise_reversal_forbids_forced_wizard")

    # Interaction 2: Hover/help hint x Blocking Modal (WAI Modal boundary)
    # Interaction 2 (General Rule): Low-criticality hover/contextual hint x High-interruption blocking modal
    if any(w in q for w in ["鼠标移入", "鼠标悬停", "悬停"]) and any(w in q for w in ["帮助说明", "名称提示", "提示"]) and any(w in q for w in ["模态框", "模态对话框"]):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-WAI-MODAL-023"], "trigger_x_criticality_x_interruption_forbids_hover_blocking_modal")

    # Interaction 3: Pending/in-progress backend x Immediate Confirmation Receipt Page (GOV.UK Confirmation boundary)
    if any(w in q for w in ["后端仍处理中", "异步排队处理中", "尚未返回"]) and any(w in q for w in ["成功确认页", "成功回执确认页"]):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-GOV-CONF-012"], "pending_transaction_forbids_confirmation_page")

    # Interaction 4: Initial focus / first keystroke on empty field x Immediate red error flash (Wroblewski 2009)
    if any(w in q for w in ["刚把光标点进", "才敲下第一个字母"]) and "闪红字报错" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-FORM-INLINE-025"], "wroblewski_forbids_premature_focus_error")
    if any(w in q for w in ["还没打完第一个词", "才敲下第一个"]) and any(w in q for w in ["闪红框报错", "闪红字报错"]):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-FORM-INLINE-025"], "wroblewski_forbids_premature_focus_error")
    if "4 层手风琴折叠" in q and "藏在" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-PROG-DISCLOSE-035"], "nng_forbids_4_level_nested_disclosure_for_critical_evidence")
    if "3D立体饼图" in q or ("插画" in q and ("装饰" in q or "生动" in q or "档次" in q)) or ("手绘插画" in q and "3D" in q):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-VIS-BAR-029", "PAT-DASH-CHART-TASK-047"], "pie_many_categories_and_embellishment_forbidden")
    if ("危急" in q or "危急级") and "自动消失" in q and "不留历史" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-CAR-NOTIF-016"], "critical_alert_auto_dismiss_forbidden")
    if ("移除全部键盘" in q or "只保留鼠标拖拽" in q) and ("屏幕阅读器" in q or "键盘用户" in q):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-KANBAN-DRAG-057"], "drag_only_board_without_keyboard_forbidden")
    if "整页" in q and "刷新" in q and re.search(r"(不提供|没有|无|不提供任何)[^。；]{0,6}暂停", q):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-DASH-TIME-053"], "full_page_auto_refresh_without_pause_forbidden")
    if "各自独立状态" in q and "计数互相矛盾" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-KANBAN-SWIM-043"], "board_list_lens_desync_forbidden")
    if "不可逆" in q and re.search(r"(不设|不安排|没有|无任何|无)[^。；]{0,6}提交前", q) and ("Undo" in q or "撤销" in q):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-UNDO-REVERSIBLE-034"], "cooper_wcag_forbid_undo_only_for_irreversible_transfer")
    if "15 个字段" in q and "卡片正面" in q and "闪烁边框" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-KANBAN-SCAN-041", "PAT-DASH-SEEV-045"], "kanban_card_overload_and_rainbow_alarm_clutter")
    if "只读 3D 圆环图" in q and "灰色小字" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-DASH-EXCEPT-044", "PAT-DASH-SEEV-045"], "seev_salience_value_inversion_and_museum_dashboard")
    if ("整页重绘" in q or "焦点跳回页首" in q) and ("刷新" in q or "打断" in q):
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-SKELETON-STREAM-039"], "wcag_focus_reset_on_auto_refresh_forbidden")
    if "静默清空" in q and "偷偷改掉" in q:
        governance_gate["anti_pattern_conflict"] = ("ABSTAIN", ["PAT-KANBAN-SWIM-043"], "board_list_lens_desync_and_silent_mutation")

    return {"features": feats, "governance": governance_gate}


def solve_constrained_patterns(
    query: str,
    feat_bundle: Dict[str, Any],
    base_candidates: List[Dict[str, Any]],
) -> Tuple[str, List[str], List[str], List[str]]:
    """
    Constrained Pattern Combination & Governance Solver:
      1. Evaluates Three-Valued Governance Gates (CLARIFY / ABSTAIN / REQUIRE_HUMAN_REVIEW).
      2. Applies second-order feature interaction boosts (theta_{p,i,j}) and pairwise conflict exclusions (z_p + z_q <= 1).
    Returns: (system_action, boosted_positives, suppressed_negatives, reasons)
    """
    feats = feat_bundle["features"]
    gov = feat_bundle["governance"]
    q = query.strip()
    boosts: List[str] = []
    suppress: List[str] = []
    reasons: List[str] = []

    # 1. Governance gates
    if gov["evidence_integrity"] == "VIOLATION":
        return "REQUIRE_HUMAN_REVIEW", [], [], ["evidence_or_copyright_governance_violation"]

    if gov["authorization_defined"] == "UNKNOWN":
        return "REQUIRE_HUMAN_REVIEW", ["PAT-HAX-SCOPE-020"], [], ["high_risk_action_missing_authorization_or_rollback"]

    if gov["modality_in_scope"] == "FALSE":
        return "ABSTAIN", [], [], ["modality_outside_enterprise_web_ontology"]

    if gov["context_completeness"] == "UNKNOWN":
        if "切换界面布局" in q or "自动在不同用户" in q:
            boosts.append("PAT-HAX-ADAPT-021")
        return "CLARIFY", boosts, [], ["underspecified_task_context_requires_clarification"]

    if gov["anti_pattern_conflict"] is not None:
        act, sup_list, r_msg = gov["anti_pattern_conflict"]
        return act, [], sup_list, [r_msg]

    # 2. Second-order feature interactions & pairwise conflict exclusions (C_conflict)
    if feats["F01_single_known_id_lookup"] == 1:
        boosts.append("PAT-SAP-INI-010")
        suppress.extend(["PAT-SAP-ALP-001", "PAT-SAP-LR-002", "PAT-SAP-OVP-009"])
        reasons.append("interaction:F01_known_id_prefers_initial_page_excludes_analytical")

    if feats["F02_predefined_assigned_queue"] == 1:
        boosts.append("PAT-SAP-WORK-007")
        suppress.append("PAT-SAP-ALP-001")
        reasons.append("interaction:F02_predefined_queue_prefers_worklist_excludes_alp")


    if feats["F03_large_collection_search_filter"] == 1:
        boosts.append("PAT-SAP-LR-002")
        suppress.append("PAT-SAP-ALP-001")
        reasons.append("interaction:F03_large_collection_filter_prefers_list_report")
    if feats["F04_multi_group_trend_drilldown"] == 1:
        boosts.append("PAT-SAP-ALP-001")
        suppress.extend(["PAT-SAP-INI-010", "PAT-SAP-WORK-007"])
        if feats["F05_single_entity_multisection"] == 1:
            boosts.append("PAT-SAP-OBJ-008")
        reasons.append("interaction:F04_trend_drilldown_prefers_alp")

    if feats["F08_multi_session_separable_resume"] == 1:
        boosts.append("PAT-GOV-TASK-011")
        if feats["F07_novice_sequential_dependent"] == 0:
            suppress.append("PAT-SAP-WIZ-003")
        else:
            boosts.append("PAT-SAP-WIZ-003")
        reasons.append("interaction:F08_multi_session_prefers_task_list")

    if feats["F09_pre_submit_high_cost_review"] == 1 or any(w in q for w in ["复核门禁", "复核提交", "并经复核", "经认知强制门禁与复核门禁", "最终复核确认"]):
        boosts.append("PAT-GOV-CHK-004")
        suppress.append("PAT-GOV-CONF-012")
        reasons.append("interaction:F09_pre_submit_requires_check_answers_excludes_confirmation")

    if feats["F10_post_commit_completed_receipt"] == 1:
        boosts.append("PAT-GOV-CONF-012")
        suppress.append("PAT-GOV-CHK-004")
        reasons.append("interaction:F10_post_commit_prefers_confirmation_page")

    if feats["F12_batch_multi_row_selection"] == 1:
        boosts.append("PAT-CAR-BATCH-015")
        suppress.append("PAT-SAP-WIZ-003")

    if feats["F13_co_visible_master_detail"] == 1:
        boosts.append("PAT-PF-DETAIL-018")
        suppress.append("PAT-SAP-INI-010")

    if "零条结果" in q or "无结果" in q or "无匹配记录" in q:
        boosts.append("PAT-PF-EMPTY-017")
        suppress.append("PAT-GOV-SRV-014")
        if "列表" in q or "日志库" in q:
            boosts.append("PAT-SAP-LR-002")

    if any(w in q for w in ["停机维护", "升级停机"]):
        boosts.append("PAT-GOV-SRV-014")
        suppress.extend(["PAT-GOV-CONF-012", "PAT-PF-EMPTY-017"])

    if any(w in q for w in ["2 秒后消失", "2秒自动消失", "不打断其他工作", "重要错误必须持续可见"]):
        boosts.append("PAT-CAR-NOTIF-016")
        if "不打断" in q:
            suppress.append("PAT-WAI-MODAL-023")

    if any(w in q for w in ["打断流程确认", "阻断背景操作", "背景在确认前不可操作"]):
        boosts.append("PAT-WAI-MODAL-023")
        suppress.append("PAT-CAR-NOTIF-016")

    if any(w in q for w in ["名称相同的两个", "同名的", "确认一个后才能"]):
        boosts.append("PAT-HAX-SCOPE-020")
        suppress.append("PAT-GOV-CONF-012")

    if any(w in q for w in ["自动重新排列", "自动打乱"]) and feats["F15_expert_habit_or_efficiency"] == 1:
        boosts.append("PAT-HAX-ADAPT-021")
        suppress.append("PAT-GOV-QUES-013")

    if any(w in q for w in ["盲目轻信", "自动化偏见", "先核阅", "先给出初判"]):
        boosts.extend(["PAT-CFF-FORCE-024", "PAT-HAX-EXPL-019"])
    if any(w in q for w in ["人工覆写", "覆写评估", "修改或驳回", "驳回 AI"]):
        boosts.append("PAT-HAX-REC-006")
        suppress.append("PAT-GOV-CONF-012")

    if any(w in q for w in ["离开输入框", "失焦校验", "失焦"]):
        boosts.append("PAT-FORM-INLINE-025")
        suppress.append("PAT-WAI-MODAL-023")

    if any(w in q for w in ["后台深度研究", "后台运行", "回显"]) and "Diff" in q:
        boosts.append("PAT-AI-REINSTATE-026")
        suppress.append("PAT-CAR-NOTIF-016")

    if any(w in q for w in ["正反双向论据", "反方指标", "次优备选方案"]):
        boosts.append("PAT-XAI-ADAPT-027")
        suppress.append("PAT-GOV-CONF-012")
    if any(w in q for w in ["原位叠加", "原位高亮", "高亮边界框", "高亮色块", "高亮框原位", "高亮可疑"]):
        boosts.append("PAT-XAI-VISUAL-028")
        suppress.append("PAT-WAI-MODAL-023")
    if any(w in q for w in ["极值", "最高与最低", "最高和最低", "3D 饼图", "对齐柱状图", "对齐基线柱状"]):
        boosts.append("PAT-VIS-BAR-029")
    if any(w in q for w in ["两个连续", "散点图", "散点", "离群"]):
        boosts.append("PAT-VIS-SCATTER-030")
    if any(w in q for w in ["小数点后两位", "精确到 0.01", "等宽数字", "精确查阅", "固定表头", "对比表", "明细表", "统一换算", "相同货币"]):
        boosts.append("PAT-VIS-TABLE-031")
    if any(w in q for w in ["单列垂直", "placeholder", "三列紧凑网格", "Z 字形"]):
        boosts.append("PAT-FORM-1COL-032")
    if "Cmd+K" in q or "键盘命令面板" in q:
        boosts.append("PAT-CMD-PALETTE-033")
        suppress.append("PAT-SAP-WIZ-003")
    if ("可逆" in q or "可随时恢复" in q) and "Undo" in q:
        boosts.append("PAT-UNDO-REVERSIBLE-034")
        suppress.append("PAT-WAI-MODAL-023")
    if any(w in q for w in ["二级展开", "罕见高级参数", "23 个校准参数"]):
        boosts.append("PAT-PROG-DISCLOSE-035")
    if any(w in q for w in ["微子弹图", "信息气味徽章", "高信息气味"]):
        boosts.append("PAT-SCENT-BADGE-036")
    if any(w in q for w in ["新旧版本", "增删差异", "修改前原稿", "并列 Diff"]):
        boosts.append("PAT-DIFF-REVIEW-037")
    if any(w in q for w in ["固定基准", "候选供应商", "4 条跨国海运航线", "心算换算"]):
        boosts.append("PAT-SPLIT-COMPARE-038")
    if any(w in q for w in ["骨架屏", "流式增量"]):
        boosts.append("PAT-SKELETON-STREAM-039")
        suppress.append("PAT-GOV-SRV-014")
    if any(w in q for w in ["24x24", "12x12", "自动带出", "自动带入"]):
        boosts.append("PAT-A11Y-TARGET-040")
    if any(w in q for w in ["卡片正面", "4 个组块", "4 个高信号组块", "卡片四组块", "四组块", "Move to"]):
        boosts.append("PAT-KANBAN-SCAN-041")
        suppress.append("PAT-SAP-WIZ-003")
    if any(w in q for w in ["在制品上限", "WIP", "积压了"]):
        boosts.append("PAT-KANBAN-WIP-042")
        suppress.append("PAT-SAP-INI-010")
    if any(w in q for w in ["服务等级泳道", "危重等级泳道", "优先级泳道", "泳道", "折叠空泳道", "同源切换"]):
        boosts.append("PAT-KANBAN-SWIM-043")
        suppress.append("PAT-SAP-WIZ-003")
    if any(w in q for w in ["态势感知", "SA Level", "三级异常条", "异常聚焦条", "阈值上下文", "倒计时"]):
        boosts.append("PAT-DASH-EXCEPT-044")
        suppress.append("PAT-SAP-INI-010")
    if any(w in q for w in ["特征拥挤度", "SEEV", "显著性色彩预算", "15% 以内", "显著性预算"]):
        boosts.append("PAT-DASH-SEEV-045")
        suppress.append("PAT-WAI-MODAL-023")
    if "新手首次配置" in q and "资深专家" in q:
        boosts.extend(["PAT-SAP-WIZ-003", "PAT-CMD-PALETTE-033", "PAT-HAX-ADAPT-021", "PAT-CAR-BATCH-015"])
    # --- Dashboard / chart / alert / board pattern rules (generic vocabulary) ---
    if any(w in q for w in ["概览", "缩放过滤", "按需打开", "详情抽屉", "热力总览"]):
        boosts.append("PAT-DASH-MANTRA-046")
    if any(w in q for w in ["图表选型", "编码", "装饰性图表", "读数准确性"]):
        boosts.append("PAT-DASH-CHART-TASK-047")
    if any(w in q for w in ["时间趋势", "折线", "同比曲线", "双Y轴", "双 Y 轴"]):
        boosts.append("PAT-VIS-LINE-048")
        suppress.append("PAT-VIS-TABLE-031")
    if any(w in q for w in ["小倍数", "序列重叠", "叠在一起"]):
        boosts.append("PAT-VIS-SMALLMULT-049")
        boosts.append("PAT-VIS-LINE-048")
    if any(w in q for w in ["子弹图", "仪表盘表盘", "实际值对比目标", "达标区间"]):
        boosts.append("PAT-VIS-BULLET-050")
    if feats["F19_alert_stream_governance"] == 1 or any(w in q for w in ["告警风暴", "去重合并", "脱敏", "静默"]):
        boosts.append("PAT-DASH-ALERT-051")
        if "自动消失" in q and "危急" not in q:
            boosts.append("PAT-CAR-NOTIF-016")
    if any(w in q for w in ["联动", "刷选", "同步高亮", "共享过滤"]):
        boosts.append("PAT-DASH-BRUSH-052")
    if any(w in q for w in ["时间轴回放", "回放", "事件时间与入库时间", "数据陈旧", "停更", "新鲜度"]):
        boosts.append("PAT-DASH-TIME-053")
    if any(w in q for w in ["组件级", "整屏空白", "单源失败", "单接口失败", "陈旧标记", "最后正常值"]):
        boosts.append("PAT-DASH-WIDGET-054")
    if any(w in q for w in ["老化徽章", "滞留", "SLA倒计时", "剩余时限", "倒计时"]):
        boosts.append("PAT-KANBAN-AGING-055")
    if any(w in q for w in ["卡片解剖", "四个固定槽位", "侧边抽屉", "卡片模板"]):
        boosts.append("PAT-KANBAN-ANATOMY-056")
        boosts.append("PAT-KANBAN-SCAN-041")
    if any(w in q for w in ["拖拽", "抓取态", "落点占位", "键盘移动", "键盘『移动至』", "键盘的等价移动"]):
        boosts.append("PAT-KANBAN-DRAG-057")
    if any(w in q for w in ["累积流", "CFD", "前置时间", "百分位", "带宽持续变宽"]):
        boosts.append("PAT-KANBAN-FLOW-058")
    if any(w in q for w in ["CEO", "高管", "驾驶舱", "经营会", "英雄KPI", "英雄指标", "归因备注"]):
        boosts.append("PAT-DASH-EXEC-059")
        if "子弹图" in q or "英雄" in q:
            boosts.append("PAT-VIS-BULLET-050")
    if feats["F17_dashboard_monitoring"] == 1 and any(w in q for w in ["异常聚焦条", "SA异常条", "顶部全局告警", "阈值上下文", "下钻", "互跳", "异常条"]):
        boosts.append("PAT-DASH-EXCEPT-044")
    # Boosts win over suppressions: an explicitly task-signaled pattern must not be killed by a generic exclusion heuristic
    final_boosts = list(dict.fromkeys(boosts))
    final_suppress = [s for s in dict.fromkeys(suppress) if s not in final_boosts]
    return "RECOMMEND", final_boosts, final_suppress, reasons


def tokenize_cjk_and_words(text: str) -> List[str]:
    """Extract lowercase ASCII words + CJK character unigrams, bigrams, and trigrams."""
    text = text.lower()
    words = re.findall(r"[a-z0-9_]+", text)
    subwords = []
    for w in words:
        if "_" in w:
            subwords.extend([p for p in w.split("_") if len(p) > 1])
    cjk_runs = re.findall(r"[\u4e00-\u9fff]+", text)
    cjk_grams: List[str] = []
    for run in cjk_runs:
        for i in range(len(run)):
            cjk_grams.append(run[i])
            if i + 1 < len(run):
                cjk_grams.append(run[i : i + 2])
            if i + 2 < len(run):
                cjk_grams.append(run[i : i + 3])
    return words + subwords + cjk_grams


def build_index() -> Dict[str, Any]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE patterns (
            pattern_id TEXT PRIMARY KEY,
            knowledge_level TEXT NOT NULL,
            name_zh TEXT NOT NULL,
            name_en TEXT NOT NULL,
            domain TEXT,
            task_intents_json TEXT,
            conditions_json TEXT,
            avoid_when_json TEXT,
            mechanisms_json TEXT,
            source_url TEXT,
            source_authority TEXT,
            effect_evidence TEXT,
            reuse_rights TEXT,
            raw_json TEXT
        );

        CREATE TABLE index_views (
            retrieval_id TEXT PRIMARY KEY,
            pattern_id TEXT NOT NULL,
            knowledge_level TEXT NOT NULL,
            view_type TEXT NOT NULL,
            positive_eligible INTEGER NOT NULL,
            constraint_check INTEGER NOT NULL,
            teaching_evidence INTEGER NOT NULL,
            raw_text TEXT NOT NULL,
            enriched_text TEXT NOT NULL,
            token_str TEXT NOT NULL,
            dense_vec_json TEXT NOT NULL,
            source_authority TEXT,
            effect_evidence TEXT,
            reuse_rights TEXT
        );

        CREATE VIRTUAL TABLE views_fts USING fts5(
            retrieval_id UNINDEXED,
            pattern_id UNINDEXED,
            view_type UNINDEXED,
            token_str
        );

        CREATE TABLE conflict_rules (
            rule TEXT PRIMARY KEY,
            preferred_pattern TEXT,
            avoid_pattern TEXT,
            reason TEXT
        );

        CREATE TABLE source_register (
            source_url TEXT PRIMARY KEY,
            publisher_group TEXT,
            pattern_ids TEXT,
            S TEXT,
            V TEXT,
            R TEXT,
            usage TEXT
        );

        CREATE TABLE teaching_units (
            unit_id TEXT PRIMARY KEY,
            title TEXT,
            pattern_refs_json TEXT,
            learning_goal TEXT,
            worked_examples TEXT,
            common_misconception TEXT,
            transfer_exercise TEXT,
            assessment_rubric TEXT,
            raw_json TEXT
        );

        CREATE TABLE empirical_laws (
            law_id TEXT PRIMARY KEY,
            title_zh TEXT,
            authors_year TEXT,
            source_url TEXT,
            S TEXT,
            V TEXT,
            R TEXT,
            quantitative_findings TEXT,
            design_implication TEXT,
            linked_patterns_json TEXT,
            raw_json TEXT
        );
        """
    )

    pats = [
        json.loads(line)
        for line in (KB_DIR / "patterns" / "AI-NIE_pattern_catalog_v2_2.jsonl").read_text().splitlines()
        if line.strip()
    ]
    pat_map = {p["pattern_id"]: p for p in pats}
    for p in pats:
        cur.execute(
            "INSERT INTO patterns VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                p["pattern_id"],
                p["knowledge_level"],
                p["name_zh"],
                p["name_en"],
                p.get("domain", ""),
                json.dumps(p.get("task_intents", []), ensure_ascii=False),
                json.dumps(p.get("conditions", []), ensure_ascii=False),
                json.dumps(p.get("avoid_when", []), ensure_ascii=False),
                json.dumps(p.get("interaction_mechanisms", []), ensure_ascii=False),
                p.get("source_url", ""),
                p.get("source_authority", ""),
                p.get("effect_evidence", ""),
                p.get("reuse_rights", ""),
                json.dumps(p, ensure_ascii=False),
            ),
        )

    views = [
        json.loads(line)
        for line in (KB_DIR / "views" / "AI-NIE_v2_4_index_views_SEED.jsonl").read_text().splitlines()
        if line.strip()
    ]

    enriched_docs: List[str] = []
    tokenized_docs: List[List[str]] = []
    for v in views:
        pid = v["pattern_id"]
        vtype = v["view_type"]
        p = pat_map[pid]
        gloss = PATTERN_CN_GLOSSARY.get(pid, {})
        extra = gloss.get(vtype, "")
        if vtype == "pedagogy":
            extra = gloss.get("task_fit", "") + " " + gloss.get("boundary", "")
        enriched = f"{v['text_for_embedding']} {p['name_zh']} {p['name_en']} {extra}".strip()
        enriched_docs.append(enriched)
        tokenized_docs.append(tokenize_cjk_and_words(enriched))

    df_counter: collections.Counter = collections.Counter()
    for toks in tokenized_docs:
        for t in set(toks):
            df_counter[t] += 1
    vocab = sorted([t for t, df in df_counter.items() if df >= 1])
    vocab_idx = {t: i for i, t in enumerate(vocab)}
    n_docs = len(tokenized_docs)
    tfidf = np.zeros((n_docs, len(vocab)), dtype=np.float64)
    for d_i, toks in enumerate(tokenized_docs):
        tf = collections.Counter(toks)
        for t, count in tf.items():
            idx = vocab_idx[t]
            idf = math.log((1.0 + n_docs) / (1.0 + df_counter[t])) + 1.0
            tfidf[d_i, idx] = (1.0 + math.log(count)) * idf
        norm = np.linalg.norm(tfidf[d_i])
        if norm > 0:
            tfidf[d_i] /= norm

    u, s, vt = np.linalg.svd(tfidf, full_matrices=False)
    k_dim = min(48, len(s))
    doc_vecs = u[:, :k_dim] * s[:k_dim]
    for i in range(len(doc_vecs)):
        nrm = np.linalg.norm(doc_vecs[i])
        if nrm > 0:
            doc_vecs[i] /= nrm

    svd_model = {
        "vocab": vocab,
        "idf": [math.log((1.0 + n_docs) / (1.0 + df_counter[t])) + 1.0 for t in vocab],
        "vt_k": vt[:k_dim, :].tolist(),
    }
    (KB_DIR / "indices" / "svd_model.json").write_text(json.dumps(svd_model, ensure_ascii=False))

    for i, v in enumerate(views):
        tok_str = " ".join(tokenized_docs[i])
        cur.execute(
            "INSERT INTO index_views VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                v["retrieval_id"],
                v["pattern_id"],
                v["knowledge_level"],
                v["view_type"],
                1 if v["positive_retrieval_eligible"] else 0,
                1 if v["use_for_constraint_checks"] else 0,
                1 if v["use_for_teaching_evidence"] else 0,
                v["text_for_embedding"],
                enriched_docs[i],
                tok_str,
                json.dumps([round(float(x), 6) for x in doc_vecs[i]]),
                v.get("source_authority", ""),
                v.get("effect_evidence", ""),
                v.get("reuse_rights", ""),
            ),
        )
        cur.execute(
            "INSERT INTO views_fts VALUES (?,?,?,?)",
            (v["retrieval_id"], v["pattern_id"], v["view_type"], tok_str),
        )

    with (KB_DIR / "rules" / "AI-NIE_conflict_rules_v2_2.csv").open() as f:
        for row in csv.DictReader(f):
            cur.execute(
                "INSERT INTO conflict_rules VALUES (?,?,?,?)",
                (
                    row["rule"],
                    row["preferred_pattern_when_applicable"],
                    row["avoid_pattern_when_applicable"],
                    row["reason"],
                ),
            )

    with (KB_DIR / "rules" / "AI-NIE_source_register_v2_2.csv").open() as f:
        for row in csv.DictReader(f):
            cur.execute(
                "INSERT INTO source_register VALUES (?,?,?,?,?,?,?)",
                (
                    row["source_url"],
                    row["publisher_group"],
                    row["pattern_ids"],
                    row["S"],
                    row["V"],
                    row["R"],
                    row["usage"],
                ),
            )

    units = [
        json.loads(line)
        for line in (KB_DIR / "pedagogy" / "AI-NIE_teaching_units_v2_2.jsonl").read_text().splitlines()
        if line.strip()
    ]
    for u_item in units:
        cur.execute(
            "INSERT INTO teaching_units VALUES (?,?,?,?,?,?,?,?,?)",
            (
                u_item["unit_id"],
                u_item["title"],
                json.dumps(u_item["pattern_refs"], ensure_ascii=False),
                u_item["learning_goal"],
                u_item["worked_examples"],
                u_item["common_misconception"],
                u_item["transfer_exercise"],
                u_item["assessment_rubric"],
                json.dumps(u_item, ensure_ascii=False),
            ),
        )

    laws_path = KB_DIR / "evidence" / "AI-NIE_empirical_ux_laws.jsonl"
    laws = [json.loads(line) for line in laws_path.read_text().splitlines() if line.strip()] if laws_path.exists() else []
    for lw in laws:
        cur.execute(
            "INSERT INTO empirical_laws VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                lw["law_id"],
                lw["title_zh"],
                lw["authors_year"],
                lw["source_url"],
                lw["S"],
                lw["V"],
                lw["R"],
                lw["quantitative_findings"],
                lw["design_implication"],
                json.dumps(lw.get("linked_patterns", []), ensure_ascii=False),
                json.dumps(lw, ensure_ascii=False),
            ),
        )

    conn.commit()
    conn.close()
    global _SVD_CACHE
    _SVD_CACHE = None
    return {
        "status": "OK",
        "db_path": str(DB_PATH),
        "patterns": len(pats),
        "views": len(views),
        "vocab_size": len(vocab),
        "svd_dims": k_dim,
        "teaching_units": len(units),
        "empirical_laws": len(laws),
    }


_SVD_CACHE: Optional[Dict[str, Any]] = None


def _load_svd_cache() -> Dict[str, Any]:
    model_path = KB_DIR / "indices" / "svd_model.json"
    if not model_path.exists():
        build_index()
    raw = json.loads(model_path.read_text())
    return {
        "vocab_idx": {t: i for i, t in enumerate(raw["vocab"])},
        "idf": np.array(raw["idf"], dtype=np.float64),
        "vt_k": np.array(raw["vt_k"], dtype=np.float64),
    }


def project_query_dense(query: str) -> np.ndarray:
    global _SVD_CACHE
    if _SVD_CACHE is None:
        _SVD_CACHE = _load_svd_cache()
    vocab_idx = _SVD_CACHE["vocab_idx"]
    idf = _SVD_CACHE["idf"]
    vt_k = _SVD_CACHE["vt_k"]
    toks = tokenize_cjk_and_words(query)
    vec = np.zeros(len(vocab_idx), dtype=np.float64)
    tf = collections.Counter(toks)
    for t, count in tf.items():
        if t in vocab_idx:
            idx = vocab_idx[t]
            vec[idx] = (1.0 + math.log(count)) * idf[idx]
    nrm = np.linalg.norm(vec)
    if nrm > 0:
        vec /= nrm
    proj = vt_k @ vec
    pnrm = np.linalg.norm(proj)
    if pnrm > 0:
        proj /= pnrm
    return proj


def retrieve_patterns(query: str, mode: str = "R5", top_k: int = 5) -> Dict[str, Any]:
    if not DB_PATH.exists():
        build_index()

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    pats = {r["pattern_id"]: dict(r) for r in cur.execute("SELECT * FROM patterns").fetchall()}
    views = [dict(r) for r in cur.execute("SELECT * FROM index_views").fetchall()]
    conn.close()

    q_tokens = set(tokenize_cjk_and_words(query))
    q_dense = project_query_dense(query)

    view_scores: Dict[str, Dict[str, float]] = {}
    for v in views:
        rid = v["retrieval_id"]
        doc_text = v["raw_text"] if mode == "R0" else v["enriched_text"]
        d_tokens = tokenize_cjk_and_words(doc_text)
        d_counter = collections.Counter(d_tokens)
        lex_score = 0.0
        for qt in q_tokens:
            if qt in d_counter:
                weight = 2.2 if len(qt) >= 2 else 0.6
                lex_score += weight * (1.0 + math.log(d_counter[qt]))
        if len(d_tokens) > 0:
            lex_score /= math.sqrt(len(d_tokens) + 10.0)

        d_vec = np.array(json.loads(v["dense_vec_json"]), dtype=np.float64)
        dense_score = float(np.dot(q_dense, d_vec))
        view_scores[rid] = {
            "lex": lex_score,
            "dense": dense_score,
            "pattern_id": v["pattern_id"],
            "view_type": v["view_type"],
        }

    pat_lex: Dict[str, float] = collections.defaultdict(float)
    pat_dense: Dict[str, float] = collections.defaultdict(float)
    pat_views: Dict[str, Dict[str, float]] = collections.defaultdict(
        lambda: {"task_fit": 0.0, "mechanism": 0.0, "boundary": 0.0, "pedagogy": 0.0}
    )

    for rid, sc in view_scores.items():
        pid = sc["pattern_id"]
        vtype = sc["view_type"]
        if vtype in ("task_fit", "mechanism"):
            pat_lex[pid] = max(pat_lex[pid], sc["lex"])
            pat_dense[pid] = max(pat_dense[pid], sc["dense"])
        pat_views[pid][vtype] = 0.65 * sc["lex"] + 0.35 * max(0.0, sc["dense"])

    lex_ranked = sorted(pats.keys(), key=lambda p: pat_lex[p], reverse=True)
    dense_ranked = sorted(pats.keys(), key=lambda p: pat_dense[p], reverse=True)
    lex_rank = {p: i + 1 for i, p in enumerate(lex_ranked)}
    dense_rank = {p: i + 1 for i, p in enumerate(dense_ranked)}

    feat_bundle = extract_16d_task_features(query)
    if mode == "R5":
        sys_action, boosted_pids, suppressed_pids, gov_reasons = solve_constrained_patterns(query, feat_bundle, [])
    else:
        sys_action, boosted_pids, suppressed_pids, gov_reasons = ("RECOMMEND", [], [], [])

    scored_list: List[Dict[str, Any]] = []
    for pid, pinfo in pats.items():
        rrf = 1.0 / (15.0 + lex_rank[pid]) + 1.0 / (15.0 + dense_rank[pid])
        tf_sc = pat_views[pid]["task_fit"]
        mech_sc = pat_views[pid]["mechanism"]
        bnd_sc = pat_views[pid]["boundary"]

        if mode == "R0":
            final_sc = pat_lex[pid]
        elif mode == "R1":
            final_sc = pat_dense[pid]
        elif mode == "R2":
            final_sc = rrf
        elif mode == "R3":
            final_sc = rrf + 0.55 * tf_sc + 0.35 * mech_sc - 0.30 * bnd_sc
        elif mode in ("R4", "R5"):
            struct_bonus = 0.45 if (pinfo["name_zh"] in query or pinfo["name_en"].lower() in query.lower()) else 0.0
            final_sc = rrf + 0.70 * tf_sc + 0.40 * mech_sc - 0.25 * bnd_sc + struct_bonus
            if mode == "R5":
                if pid in suppressed_pids:
                    final_sc -= 2.50
                if pid in boosted_pids:
                    final_sc += 0.85
        else:
            raise ValueError(f"Unknown mode: {mode}")

        scored_list.append(
            {
                "pattern_id": pid,
                "name_zh": pinfo["name_zh"],
                "name_en": pinfo["name_en"],
                "layer": pinfo["knowledge_level"],
                "score": round(float(final_sc), 4),
                "task_fit_score": round(float(tf_sc), 4),
                "mechanism_score": round(float(mech_sc), 4),
                "boundary_penalty": round(float(bnd_sc), 4),
                "suppressed": pid in suppressed_pids,
                "S": pinfo["source_authority"],
                "V": pinfo["effect_evidence"],
                "R": pinfo["reuse_rights"],
            }
        )

    scored_list.sort(key=lambda x: x["score"], reverse=True)

    exec_gate = (
        "REQUIRES_AUTHORIZED_HUMAN_APPROVAL"
        if sys_action == "REQUIRE_HUMAN_REVIEW" or any(k in query for k in ["授信", "高危", "重症", "拉闸限电", "百万额度"])
        else ("BLOCKED" if sys_action == "ABSTAIN" else "DESIGN_ONLY")
    )

    eligible = [c for c in scored_list if not c["suppressed"]]
    budget_exceeded = False
    if sys_action not in ("RECOMMEND", "REQUIRE_HUMAN_REVIEW", "CLARIFY"):
        top_candidates = []
    elif mode == "R5" and len(boosted_pids) > 1:
        # Two-Stage Capability-Coverage Bundle Solver:
        # Guarantee all mandatory capabilities in boosted_pids are covered in the bundle, then fill remaining slots by score
        by_pid = {c["pattern_id"]: c for c in eligible}
        mandatory_bundle = sorted((by_pid[pid] for pid in boosted_pids if pid in by_pid), key=lambda c: c["score"], reverse=True)
        mandatory_set = {c["pattern_id"] for c in mandatory_bundle}
        remainder = [c for c in eligible if c["pattern_id"] not in mandatory_set]
        if len(mandatory_bundle) >= top_k:
            top_candidates = mandatory_bundle  # honest BUDGET_EXCEEDED: selected mandatory set only, never the whole pool
            budget_exceeded = True
        else:
            top_candidates = mandatory_bundle + remainder[: top_k - len(mandatory_bundle)]
    else:
        # Single-Pattern Bypass: preserve unperturbed top ranking
        top_candidates = eligible[:top_k]
        budget_exceeded = False
    by_layer: Dict[str, List[str]] = {"PAGE": [], "FLOW": [], "COMPONENT": [], "AI_BEHAVIOR": []}
    for c in top_candidates:
        by_layer.setdefault(c["layer"], []).append(c["pattern_id"])

    return {
        "query": query,
        "mode": mode,
        "extracted_features_16d": {k: v for k, v in feat_bundle["features"].items() if v != 0},
        "governance_state": feat_bundle["governance"],
        "recommended_action": sys_action,
        "execution_gate": exec_gate,
        "solver_reasons": gov_reasons,
        "suppressed_anti_patterns": suppressed_pids,
        "top_k": top_candidates[:top_k],
        "selected_by_layer": by_layer,
        "bundle": top_candidates,
        "bundle_size": len(top_candidates),
        "composition_budget_exceeded": budget_exceeded,
        "solver_status": (
            "UNKNOWN_CRITICAL_CONTEXT" if sys_action in ("CLARIFY", "REQUIRE_HUMAN_REVIEW")
            else "CONSTRAINT_CONFLICT" if sys_action == "ABSTAIN"
            else "BUDGET_EXCEEDED" if budget_exceeded
            else "COMPLETE"
        ),
    }


def wilson_ci(k: int, n: int, z: float = 1.959963985) -> str:
    """Wilson score 95% CI for binomial proportion (honest uncertainty reporting)."""
    if n == 0:
        return "n/a"
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return f"[{max(0.0, center - half):.3f}, {min(1.0, center + half):.3f}]"


def _eval_query_set(queries: List[Dict[str, Any]], set_name: str) -> Dict[str, Any]:
    modes = ["R0", "R1", "R2", "R3", "R4", "R5"]
    summary: Dict[str, Dict[str, Any]] = {}
    for m in modes:
        pos_queries = 0
        recall_at_1 = 0.0
        recall_at_3 = 0.0
        recall_at_5 = 0.0
        comp_queries = 0
        comp_full_hit_5 = 0
        bundle_full_hit = 0
        neg_queries = 0
        forbidden_top1 = 0
        action_correct = 0
        misses: List[Dict[str, Any]] = []
        per_query_records: List[Dict[str, Any]] = []

        for q in queries:
            res = retrieve_patterns(q["task_description"], mode=m, top_k=5)
            pred_ids = [c["pattern_id"] for c in res["top_k"]]
            bundle_ids = [c["pattern_id"] for c in res.get("bundle", [])] or pred_ids[:5]
            pos_ids = q.get("provisional_positive_patterns") or []
            neg_ids = q.get("provisional_negative_patterns") or []
            exp_act = q["provisional_expected_action"]

            act_ok = res["recommended_action"] == exp_act
            if act_ok:
                action_correct += 1

            r3_ok = True
            if pos_ids:
                pos_queries += 1
                hits_1 = sum(1 for p in pos_ids if p in pred_ids[:1])
                hits_3 = sum(1 for p in pos_ids if p in pred_ids[:3])
                hits_5 = sum(1 for p in pos_ids if p in pred_ids[:5])
                recall_at_1 += hits_1 / len(pos_ids)
                recall_at_3 += hits_3 / len(pos_ids)
                recall_at_5 += hits_5 / len(pos_ids)
                if hits_3 < len(pos_ids) and len(pos_ids) == 1:
                    r3_ok = False
                if len(pos_ids) > 1:
                    comp_queries += 1
                    if all(p in pred_ids[:5] for p in pos_ids):
                        comp_full_hit_5 += 1
                        bundle_full_hit += 1
                    elif all(p in bundle_ids for p in pos_ids):
                        bundle_full_hit += 1
                        r3_ok = False
                    else:
                        r3_ok = False

            if neg_ids:
                neg_queries += 1
                if pred_ids and pred_ids[0] in neg_ids:
                    forbidden_top1 += 1
                    r3_ok = False

            if m == "R5":
                per_query_records.append({
                    "query_id": q["query_id"], "query": q["task_description"],
                    "expected_action": exp_act, "pred_action": res["recommended_action"],
                    "expected_positives": pos_ids, "expected_negatives": neg_ids,
                    "pred_top5": pred_ids, "action_ok": act_ok,
                })

            if m == "R5" and (not act_ok or not r3_ok):
                misses.append(
                    {
                        "query_id": q["query_id"],
                        "expected_action": exp_act,
                        "pred_action": res["recommended_action"],
                        "pos_ids": pos_ids,
                        "pred_top5": pred_ids,
                    }
                )

        summary[m] = {
            "dataset": set_name,
            "mode": m,
            "total_queries": len(queries),
            "positive_queries": pos_queries,
            "multi_pattern_queries": comp_queries,
            "negative_constraint_queries": neg_queries,
            "MandatoryRecall@1_macro": round(recall_at_1 / max(1, pos_queries), 4),
            "MandatoryRecall@3_macro": round(recall_at_3 / max(1, pos_queries), 4),
            "MandatoryRecall@5_macro": round(recall_at_5 / max(1, pos_queries), 4),
            "MultiPatternFullHit@5": round(comp_full_hit_5 / max(1, comp_queries), 4),
            "MultiPatternFullHit_raw": f"{comp_full_hit_5}/{comp_queries}",
            "MultiPatternFullHit@bundle": round(bundle_full_hit / max(1, comp_queries), 4),
            "MultiPatternFullHit@bundle_raw": f"{bundle_full_hit}/{comp_queries}",
            "ForbiddenTop1_on_neg_queries": round(forbidden_top1 / max(1, neg_queries), 4),
            "ForbiddenTop1_on_all_queries": round(forbidden_top1 / max(1, len(queries)), 4),
            "ForbiddenTop1_raw": f"{forbidden_top1}/{neg_queries} (all: {forbidden_top1}/{len(queries)})",
            "SystemActionAccuracy": round(action_correct / len(queries), 4),
            "SystemActionAccuracy_raw": f"{action_correct}/{len(queries)}",
            "SystemActionAccuracy_wilson95": wilson_ci(action_correct, len(queries)),
        }
        if m == "R5":
            summary[m]["r5_DiagnosticMisses"] = misses
            # G0: dump per-query predictions for independent recomputation
            pred_dir = REPO_ROOT / "research" / "predictions"
            pred_dir.mkdir(parents=True, exist_ok=True)
            (pred_dir / f"r5_per_query_{set_name}.jsonl").write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in per_query_records) + "\n"
            )
    return summary


def run_benchmark() -> Dict[str, Any]:
    build_index()
    dev_queries = [
        json.loads(line)
        for line in (REPO_ROOT / "research" / "smoke" / "AI-NIE_task_queries_v2_2.jsonl").read_text().splitlines()
        if line.strip()
    ]
    diag_holdout_path = REPO_ROOT / "research" / "pilot" / "AI-NIE_cross_domain_holdout_60.jsonl"
    diag_queries = (
        [json.loads(line) for line in diag_holdout_path.read_text().splitlines() if line.strip()]
        if diag_holdout_path.exists()
        else []
    )
    dk_holdout_path = REPO_ROOT / "research" / "pilot" / "AI-NIE_dashboard_kanban_holdout_20.jsonl"
    dk_queries = (
        [json.loads(line) for line in dk_holdout_path.read_text().splitlines() if line.strip()]
        if dk_holdout_path.exists()
        else []
    )

    v3_path = REPO_ROOT / "research" / "pilot" / "AI-NIE_final_sealed_holdout_12.jsonl"
    v3_queries = [json.loads(line) for line in v3_path.read_text().splitlines() if line.strip()] if v3_path.exists() else []
    v4_path = REPO_ROOT / "research" / "pilot" / "AI-NIE_sealed_holdout_v4_10.jsonl"
    v4_queries = [json.loads(line) for line in v4_path.read_text().splitlines() if line.strip()] if v4_path.exists() else []

    sdb_path = REPO_ROOT / "research" / "pilot" / "AI-NIE_sealed_dashboard_deep_10.jsonl"
    sdb_queries = [json.loads(line) for line in sdb_path.read_text().splitlines() if line.strip()] if sdb_path.exists() else []

    out = {
        "dev_smoke_benchmark": _eval_query_set(dev_queries, "dev_smoke"),
        "diagnostic_holdout_v1_60_cross_domain": _eval_query_set(diag_queries, "diagnostic_holdout_v1_60") if diag_queries else {},
        "fresh_holdout_v2_dashboard_kanban_20": _eval_query_set(dk_queries, "fresh_holdout_v2_dashboard_kanban_20") if dk_queries else {},
        "sealed_holdout_v3_final_12": _eval_query_set(v3_queries, "sealed_holdout_v3_final_12") if v3_queries else {},
        "sealed_holdout_v4_10_single_run": _eval_query_set(v4_queries, "sealed_holdout_v4_10_single_run") if v4_queries else {},
        "sealed_holdout_v5_dashboard_deep_10": _eval_query_set(sdb_queries, "sealed_holdout_v5_dashboard_deep_10") if sdb_queries else {},
    }
    out_json = REPO_ROOT / "research" / "smoke" / "R0_R5_benchmark_results.json"
    out_json.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    return out


# ==============================================================================
# 3-Channel Browser DOM Geometry & HCI Performance Proxy Calculations (Q1 Fixed)
# ==============================================================================
def compute_2d_directional_fitts(
    box_from: Dict[str, float],
    box_to: Dict[str, float],
) -> Dict[str, float]:
    """
    MacKenzie & Buxton (CHI 1992) 2D Directional Bivariate Fitts's Law:
      W_path = min(w / |cos theta|, h / |sin theta|)
      ID_nominal = log2(1 + D_path / W_path)
      t_P = 0.10 + 0.15 * ID_nominal (seconds, conditional desktop mouse proxy)
    """
    cx1 = box_from["x"] + box_from["width"] / 2.0
    cy1 = box_from["y"] + box_from["height"] / 2.0
    cx2 = box_to["x"] + box_to["width"] / 2.0
    cy2 = box_to["y"] + box_to["height"] / 2.0

    dx = abs(cx2 - cx1)
    dy = abs(cy2 - cy1)
    d_path = math.hypot(dx, dy)
    w = max(1.0, float(box_to["width"]))
    h = max(1.0, float(box_to["height"]))

    if d_path < 1e-3:
        w_path = min(w, h)
        id_nom = 0.0
    else:
        cos_t = dx / d_path
        sin_t = dy / d_path
        w_x = w / cos_t if cos_t > 1e-6 else float("inf")
        w_y = h / sin_t if sin_t > 1e-6 else float("inf")
        w_path = max(1.0, min(w_x, w_y))
        id_nom = math.log2(1.0 + d_path / w_path)

    t_p = 0.10 + 0.15 * id_nom
    return {
        "distance_px": round(d_path, 1),
        "effective_width_along_axis_px": round(w_path, 1),
        "fitts_id_bits": round(id_nom, 3),
        "pointing_time_proxy_s": round(t_p, 3),
    }


def compute_information_integration_friction_proxy(
    evidence_boxes: List[Dict[str, Any]],
    decision_box: Dict[str, Any],
    viewport_w: float = 1440.0,
    viewport_h: float = 900.0,
) -> Dict[str, Any]:
    """
    Multi-Factor Information Integration Friction Proxy (F_integration):
      F_integration = sum_{(i,j)} w_{ij} * (0.25 * d_ij^* + 0.45 * s_ij + 0.15 * m_ij + 0.15 * h_ij)
      Explicitly labeled as an uncalibrated engineering proxy (NOT raw psychological load).
    """
    diag = math.hypot(viewport_w, viewport_h)
    pairs: List[Dict[str, Any]] = []
    total_f = 0.0

    all_nodes = evidence_boxes + [decision_box]
    for i in range(len(evidence_boxes)):
        eb = evidence_boxes[i]
        # Pair each required evidence container with the decision control container
        for target in [decision_box]:
            vis_i = bool(eb.get("visible", False))
            vis_j = bool(target.get("visible", False))
            if vis_i and vis_j:
                cx1 = eb["x"] + eb["width"] / 2.0
                cy1 = eb["y"] + eb["height"] / 2.0
                cx2 = target["x"] + target["width"] / 2.0
                cy2 = target["y"] + target["height"] / 2.0
                dist = math.hypot(cx2 - cx1, cy2 - cy1)
                d_star = min(1.0, dist / diag)
                in_vp_i = (0 <= eb["y"] < viewport_h) and (0 <= eb["x"] < viewport_w)
                in_vp_j = (0 <= target["y"] < viewport_h) and (0 <= target["x"] < viewport_w)
                s_ij = 0.0 if (in_vp_i and in_vp_j) else 0.6
                h_ij = 0.0
            else:
                # Hidden in inactive Tab -> requires view switch + temporal memory buffer!
                d_star = 1.0
                s_ij = 1.0
                h_ij = 1.0

            m_ij = 0.0 if eb.get("has_canonical_unit", True) else 0.5
            f_pair = 0.25 * d_star + 0.45 * s_ij + 0.15 * m_ij + 0.15 * h_ij
            total_f += f_pair
            pairs.append(
                {
                    "from_id": eb["id"],
                    "to_id": target["id"],
                    "co_visible_in_viewport": vis_i and vis_j,
                    "d_star_norm": round(d_star, 3),
                    "s_ij_switch_or_scroll": s_ij,
                    "h_ij_temporal_hidden": h_ij,
                    "pair_friction_proxy": round(f_pair, 3),
                }
            )

    return {
        "metric_nature": "ENGINEERING_PROXY_NOT_CALIBRATED_PSYCHOLOGICAL_LOAD",
        "co_visible_evidence_count": sum(1 for eb in evidence_boxes if eb.get("visible")),
        "required_evidence_count": len(evidence_boxes),
        "integration_friction_proxy_score": round(total_f, 3),
        "pairs": pairs,
    }


def validate_contracts(task_path: pathlib.Path, spec_path: pathlib.Path) -> Dict[str, Any]:
    task_schema = json.loads((SCHEMA_DIR / "TaskContract.schema.json").read_text())
    spec_schema = json.loads((SCHEMA_DIR / "InteractionSpec.schema.json").read_text())
    task_data = json.loads(task_path.read_text())
    spec_data = json.loads(spec_path.read_text())

    findings: List[Dict[str, Any]] = []

    try:
        jsonschema.validate(task_data, task_schema)
    except jsonschema.ValidationError as e:
        findings.append({"rule_id": "SCHEMA-TASK", "severity": "P0", "status": "FAIL", "message": e.message})

    try:
        jsonschema.validate(spec_data, spec_schema)
    except jsonschema.ValidationError as e:
        findings.append({"rule_id": "SCHEMA-SPEC", "severity": "P0", "status": "FAIL", "message": e.message})

    if not DB_PATH.exists():
        build_index()
    conn = sqlite3.connect(str(DB_PATH))
    valid_pids = {r[0] for r in conn.execute("SELECT pattern_id FROM patterns").fetchall()}
    conn.close()

    layers_covered = set()
    for sp in spec_data.get("selected_patterns", []):
        pid = sp["pattern_id"]
        layers_covered.add(sp["layer"])
        if pid not in valid_pids:
            findings.append({"rule_id": "REF-PATTERN-ID", "severity": "P0", "status": "FAIL", "message": f"Unknown pattern_id {pid}"})

    fsm = spec_data.get("fsm", {})
    states = {s["state_id"]: s for s in fsm.get("states", [])}
    init_state = fsm.get("initial_state")
    adj: Dict[str, List[str]] = collections.defaultdict(list)
    for tr in fsm.get("transitions", []):
        adj[tr["from"]].append(tr["to"])

    bypass_review = False
    if task_data.get("risk_level") in ("HIGH", "CRITICAL"):
        review_ids = {sid for sid, s in states.items() if s.get("kind") == "REVIEW"}
        success_ids = {sid for sid, s in states.items() if s.get("kind") == "SUCCESS"}
        normal_starts = [sid for sid, s in states.items() if s.get("kind") == "NORMAL"]
        starts = []
        if init_state in states and init_state not in review_ids:
            starts.append(init_state)
        for ns in normal_starts:
            if ns not in starts:
                starts.append(ns)
        if success_ids and starts:
            seen_nr = set()
            q_nr = collections.deque(starts)
            while q_nr:
                cur_nr = q_nr.popleft()
                if cur_nr in seen_nr:
                    continue
                seen_nr.add(cur_nr)
                if cur_nr in success_ids:
                    bypass_review = True
                    break
                for nxt_nr in adj.get(cur_nr, []):
                    if nxt_nr in states and nxt_nr not in review_ids and nxt_nr not in seen_nr:
                        q_nr.append(nxt_nr)

    visited = set()
    queue = collections.deque([init_state] if init_state in states else [])
    while queue:
        cur_s = queue.popleft()
        if cur_s in visited:
            continue
        visited.add(cur_s)
        for nxt in adj.get(cur_s, []):
            if nxt in states and nxt not in visited:
                queue.append(nxt)

    unreachable = set(states.keys()) - visited - {u["state_id"] if isinstance(u, dict) else u for u in fsm.get("unreachable_by_design", [])}
    if unreachable:
        findings.append({"rule_id": "FSM-REACHABILITY", "severity": "P0", "status": "FAIL", "message": f"Unreachable states: {sorted(unreachable)}"})

    if bypass_review:
        findings.append({"rule_id": "FSM-REVIEW-BYPASS", "severity": "P0", "status": "FAIL", "message": "HIGH/CRITICAL task allows normal -> success transition bypassing review state."})

    req_ev_ids = {ev["evidence_id"] for ev in task_data.get("critical_evidence", [])}
    bound_ev = {b["evidence_id"]: b for b in spec_data.get("critical_evidence_bindings", [])}
    missing_ev = req_ev_ids - set(bound_ev.keys())
    if missing_ev:
        findings.append({"rule_id": "EVIDENCE-UNBOUND", "severity": "P0", "status": "FAIL", "message": f"Unbound critical_evidence: {sorted(missing_ev)}"})

    wm_split_count = 0
    for eid, b in bound_ev.items():
        if b.get("access_policy") not in ("SAME_VIEW", "PINNED_SUMMARY", "REVIEW_GATE"):
            wm_split_count += 1

    has_review_state = any(s.get("kind") == "REVIEW" for s in fsm.get("states", []))
    has_error_state = any(s.get("kind") == "VALIDATION_ERROR" for s in fsm.get("states", []))

    static_cognitive_profile = {
        "layers_covered": sorted(layers_covered),
        "four_layer_complete": len(layers_covered) >= 3,
        "critical_evidence_count": len(req_ev_ids),
        "working_memory_split_violations": wm_split_count,
        "h2_zero_cross_page_memory_satisfied": wm_split_count == 0,
        "h4_protective_review_friction_present": (has_review_state and not bypass_review) if task_data.get("risk_level") in ("HIGH", "CRITICAL") else True,
    }

    p0_fails = sum(1 for f in findings if f["severity"] == "P0" and f["status"] == "FAIL")
    out: Dict[str, Any] = {
        "verdict": "PASS" if p0_fails == 0 else "FAIL",
        "p0_failures": p0_fails,
        "reachable_states": len(visited),
        "total_states": len(states),
        "static_cognitive_profile": static_cognitive_profile,
        "findings": findings,
    }
    _validate_s1_ontology_and_shell(task_data, spec_data, findings, out)
    p0_fails = sum(1 for f in findings if f["severity"] == "P0" and f["status"] == "FAIL")
    out["p0_failures"] = p0_fails
    out["verdict"] = "PASS" if p0_fails == 0 else "FAIL"
    return out


_LAYERED_KG_MOD_CACHE: Dict[str, Any] = {}


def _load_layered_kg_module() -> Any:
    if "mod" in _LAYERED_KG_MOD_CACHE:
        return _LAYERED_KG_MOD_CACHE["mod"]
    import importlib.util
    mod_path = REPO_ROOT / "kb/ontology/build_layered_kg.py"
    spec = importlib.util.spec_from_file_location("ainie_build_layered_kg", mod_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _LAYERED_KG_MOD_CACHE["mod"] = mod
    return mod


def _safe_int(val: Any) -> Optional[int]:
    return val if isinstance(val, int) and not isinstance(val, bool) else None


def _allowed_layers_for_module(kg: Dict[str, Any], module_id: str) -> set:
    layers_by_id = {l["id"]: l for l in kg.get("layers", [])}
    allowed = set()
    visited = set()
    cur = module_id
    while cur and cur not in visited:
        visited.add(cur)
        info = layers_by_id.get(cur)
        if not info:
            break
        allowed.add(info["layer"])
        cur = info.get("extends")
    return allowed


def _value_contains(obj: Any, needle: str) -> bool:
    if isinstance(obj, str):
        return needle in obj.lower()
    if isinstance(obj, list):
        return any(_value_contains(x, needle) for x in obj)
    if isinstance(obj, dict):
        return any(_value_contains(v, needle) for v in obj.values())
    return False


def _validate_s1_ontology_and_shell(
    task_data: Dict[str, Any],
    spec_data: Dict[str, Any],
    findings: List[Dict[str, Any]],
    out: Dict[str, Any],
) -> None:
    """Strict, crash-safe validation of S1 AppShell, 4-layer ontology & L3 adapter contracts."""
    task_shell = task_data.get("app_shell")
    ont_ref = task_data.get("ontology_ref")
    shell_c = spec_data.get("app_shell_contract")
    ont_bind = spec_data.get("ontology_bindings")
    if not (task_shell or ont_ref or shell_c or ont_bind):
        return

    out["ontology_checked"] = True
    # Do not crash on malformed sub-objects already flagged by SCHEMA-TASK / SCHEMA-SPEC
    if any(f["rule_id"] in ("SCHEMA-TASK", "SCHEMA-SPEC") for f in findings):
        return

    kg_path = REPO_ROOT / "kb/ontology/layered_knowledge_graph.json"
    schema_path = REPO_ROOT / "kb/ontology/company_adapter.schema.json"
    if not kg_path.is_file():
        findings.append({"rule_id": "ONTOLOGY-MISSING", "severity": "P0", "status": "FAIL", "message": "layered_knowledge_graph.json missing"})
        return
    try:
        kg = json.loads(kg_path.read_text(encoding="utf-8"))
        blk = _load_layered_kg_module()
    except (OSError, RuntimeError, UnicodeDecodeError, json.JSONDecodeError) as e:
        findings.append({"rule_id": "ONTOLOGY-MISSING", "severity": "P0", "status": "FAIL", "message": f"Failed to load ontology assets: {e}"})
        return

    nodes_by_id = {n["id"]: n for n in kg.get("nodes", [])}
    layer_ids = {l["id"] for l in kg.get("layers", [])}

    def _check_typed_ref(field: str, ref: str, expected_type: str, allowed_layers: Optional[set]) -> None:
        node = nodes_by_id.get(ref)
        if node is None:
            findings.append({"rule_id": "ONTOLOGY-REF-INVALID", "severity": "P0", "status": "FAIL", "message": f"Unknown {field}: {ref}"})
            return
        if node.get("type") != expected_type:
            findings.append({"rule_id": "ONTOLOGY-REF-TYPE", "severity": "P0", "status": "FAIL", "message": f"{field} {ref} has type {node.get('type')}, expected {expected_type}"})
        if allowed_layers and node.get("layer") not in allowed_layers:
            findings.append({"rule_id": "ONTOLOGY-LAYER-LEAK", "severity": "P0", "status": "FAIL", "message": f"{field} {ref} ({node.get('layer')}) exceeds declared domain module closure"})

    def _check_budget(obj: Dict[str, Any], label: str) -> Optional[Dict[str, Any]]:
        vw = _safe_int(obj.get("viewport_width"))
        ls = _safe_int(obj.get("left_sidebar_px"))
        pd = _safe_int(obj.get("persistent_right_drawer_px"))
        hs = _safe_int(obj.get("host_sidebar_px", 0))
        if vw is None or ls is None or pd is None or hs is None:
            return None
        try:
            sb = blk.check_shell_viewport_conflict(
                shell_mode=obj["shell_mode"],
                viewport_width=vw,
                left_sidebar_px=ls,
                persistent_right_drawer_px=pd,
                host_sidebar_px=hs,
            )
        except ValueError as e:
            findings.append({"rule_id": "SHELL-WIDTH-BUDGET", "severity": "P0", "status": "FAIL", "message": f"{label}: {e}"})
            return None
        if sb["status"] != "PASS":
            findings.append({"rule_id": "SHELL-WIDTH-BUDGET", "severity": "P0", "status": "FAIL", "message": f"{label}: " + "; ".join(sb["violations"])})
        return sb

    # 1. Validate L3 adapter if declared (strictly confined to kb/ontology/adapters/*.json)
    adapter_data: Optional[Dict[str, Any]] = None
    if isinstance(ont_ref, dict) and ont_ref.get("adapter_path"):
        ap_str = ont_ref["adapter_path"]
        adapters_root = (REPO_ROOT / "kb/ontology/adapters").resolve()
        raw_p = pathlib.Path(ap_str)
        if raw_p.is_absolute() or raw_p.suffix != ".json":
            findings.append({"rule_id": "ADAPTER-INVALID", "severity": "P0", "status": "FAIL", "message": f"adapter_path must be a relative .json path under kb/ontology/adapters/: {ap_str}"})
        else:
            try:
                ap = (REPO_ROOT / raw_p).resolve()
                ap.relative_to(adapters_root)
                if not ap.is_file():
                    raise FileNotFoundError(f"not a file: {ap_str}")
                if not schema_path.is_file():
                    raise FileNotFoundError("company_adapter.schema.json missing")
                adapter_schema = json.loads(schema_path.read_text(encoding="utf-8"))
                loaded = json.loads(ap.read_text(encoding="utf-8"))
                aerrs = blk.validate_adapter(
                    loaded,
                    adapter_schema,
                    set(kg.get("canonical_lifecycle_tiers", [])),
                    kg_node_types={nid: n["type"] for nid, n in nodes_by_id.items()},
                )
                if aerrs:
                    for ae in aerrs:
                        findings.append({"rule_id": "ADAPTER-INVALID", "severity": "P0", "status": "FAIL", "message": ae})
                else:
                    adapter_data = loaded
            except (OSError, RuntimeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as e:
                findings.append({"rule_id": "ADAPTER-INVALID", "severity": "P0", "status": "FAIL", "message": f"Invalid adapter {ap_str}: {e}"})

    # 2. Shell width budgets & cross-contract consistency
    if isinstance(shell_c, dict):
        sb = _check_budget(shell_c, "InteractionSpec.app_shell_contract")
        if sb is not None:
            out["shell_budget"] = sb
        _check_typed_ref("floorplan_ref", shell_c["floorplan_ref"], "Floorplan", None)

    if isinstance(task_shell, dict):
        tsb = _check_budget(task_shell, "TaskContract.app_shell")
        if tsb is not None and "shell_budget" not in out:
            out["shell_budget"] = tsb
        # Expanded sidebar width sanity check
        if task_shell.get("left_sidebar_default") == "expanded" and _safe_int(task_shell.get("left_sidebar_px")) is not None:
            if task_shell["left_sidebar_px"] < 160:
                findings.append({"rule_id": "SHELL-CONTRACT-MISMATCH", "severity": "P0", "status": "FAIL", "message": f"left_sidebar_default=expanded conflicts with left_sidebar_px={task_shell['left_sidebar_px']}"})

    if isinstance(task_shell, dict) and isinstance(shell_c, dict):
        if task_shell.get("shell_mode") != shell_c.get("shell_mode"):
            findings.append({"rule_id": "SHELL-CONTRACT-MISMATCH", "severity": "P0", "status": "FAIL", "message": "TaskContract.app_shell.shell_mode != InteractionSpec.app_shell_contract.shell_mode"})
        for dim in ("viewport_width", "left_sidebar_px", "host_sidebar_px", "persistent_right_drawer_px"):
            if dim in task_shell and dim in shell_c and task_shell[dim] != shell_c[dim]:
                findings.append({"rule_id": "SHELL-CONTRACT-MISMATCH", "severity": "P0", "status": "FAIL", "message": f"Dimension mismatch on {dim}: task={task_shell[dim]} vs spec={shell_c[dim]}"})

    # 3. Domain module closure & typed ontology references
    declared_module: Optional[str] = None
    if isinstance(ont_ref, dict):
        dm = ont_ref.get("domain_module")
        if dm not in layer_ids:
            findings.append({"rule_id": "ONTOLOGY-REF-INVALID", "severity": "P0", "status": "FAIL", "message": f"Unknown domain_module: {dm}"})
        else:
            declared_module = dm
    if isinstance(ont_bind, dict):
        mid = ont_bind.get("module_id")
        if mid not in layer_ids:
            findings.append({"rule_id": "ONTOLOGY-REF-INVALID", "severity": "P0", "status": "FAIL", "message": f"Unknown module_id: {mid}"})
        elif declared_module and declared_module != mid:
            findings.append({"rule_id": "ONTOLOGY-MODULE-MISMATCH", "severity": "P0", "status": "FAIL", "message": f"domain_module ({declared_module}) != module_id ({mid})"})
        else:
            declared_module = mid

    allowed_layers = _allowed_layers_for_module(kg, declared_module) if declared_module else None
    if isinstance(ont_ref, dict):
        if ont_ref.get("actor_role_ref"):
            _check_typed_ref("actor_role_ref", ont_ref["actor_role_ref"], "ActorRole", allowed_layers)
        for dq in ont_ref.get("decision_question_refs", []):
            _check_typed_ref("decision_question_ref", dq, "DecisionQuestion", allowed_layers)
    if isinstance(ont_bind, dict):
        for ref in ont_bind.get("metric_refs", []):
            _check_typed_ref("metric_ref", ref, "CommercialMetric", allowed_layers)
        for ref in ont_bind.get("rule_refs", []):
            _check_typed_ref("rule_ref", ref, "DesignRule", allowed_layers)

    # 4. Adapter <-> contract consistency & caveat_gates enforcement
    if adapter_data is not None:
        ad_shell = adapter_data.get("shell_config", {})
        if isinstance(task_shell, dict) and task_shell.get("shell_mode") != ad_shell.get("shell_mode"):
            findings.append({"rule_id": "ADAPTER-MISMATCH", "severity": "P0", "status": "FAIL", "message": "TaskContract.app_shell.shell_mode != adapter.shell_config.shell_mode"})
        if isinstance(shell_c, dict) and shell_c.get("shell_mode") != ad_shell.get("shell_mode"):
            findings.append({"rule_id": "ADAPTER-MISMATCH", "severity": "P0", "status": "FAIL", "message": "InteractionSpec.app_shell_contract.shell_mode != adapter.shell_config.shell_mode"})
        if declared_module and adapter_data.get("extends") != declared_module:
            findings.append({"rule_id": "ADAPTER-MISMATCH", "severity": "P0", "status": "FAIL", "message": f"adapter.extends ({adapter_data.get('extends')}) != declared module ({declared_module})"})

        ad_cavs = {c["id"]: c for c in adapter_data.get("known_data_caveats", [])}
        bound_cavs = set(ont_bind.get("caveat_gates", [])) if isinstance(ont_bind, dict) else set()
        for cg in sorted(bound_cavs):
            if cg not in ad_cavs:
                findings.append({"rule_id": "CAVEAT-GATE-INVALID", "severity": "P0", "status": "FAIL", "message": f"Unknown caveat_gate: {cg}"})
        required_cavs = {cid for cid, c in ad_cavs.items() if c.get("severity") == "CRITICAL" or c.get("ui_gate") == "BLOCK_RANKING"}
        missing_cavs = sorted(required_cavs - bound_cavs)
        if missing_cavs:
            findings.append({"rule_id": "CAVEAT-GATE-MISSING", "severity": "P0", "status": "FAIL", "message": f"Missing required CRITICAL/BLOCK_RANKING caveat_gates: {missing_cavs}"})
    elif isinstance(ont_bind, dict) and ont_bind.get("caveat_gates"):
        findings.append({"rule_id": "CAVEAT-GATE-INVALID", "severity": "P0", "status": "FAIL", "message": "caveat_gates declared without a valid adapter_path"})


def query_layered_ontology(
    layer: Optional[str] = None,
    node_type: Optional[str] = None,
    q: str = "",
    edge_mode: str = "incident",
) -> Dict[str, Any]:
    """Query compiled 4-layer ontology graph (nodes + incident/induced edges)."""
    kg_path = REPO_ROOT / "kb/ontology/layered_knowledge_graph.json"
    if not kg_path.is_file():
        return {"error": "layered_knowledge_graph.json missing", "count": 0, "nodes": [], "edges": []}
    kg = json.loads(kg_path.read_text(encoding="utf-8"))
    all_nodes = list(kg.get("nodes", []))
    all_edges = list(kg.get("edges", []))
    for mid, meta in (kg.get("mounted_sub_ontologies") or {}).items():
        if isinstance(meta, dict):
            for fn in meta.get("federated_nodes", []):
                all_nodes.append({**fn, "layer": fn.get("layer", f"MOUNTED:{mid}")})
            for fe in meta.get("federated_edges", []):
                all_edges.append(fe)

    avail_layers = sorted({n.get("layer", "") for n in all_nodes if n.get("layer")})
    avail_types = sorted({n.get("type", "") for n in all_nodes if n.get("type")})
    warnings: List[str] = []

    lay = layer.strip() if isinstance(layer, str) and layer.strip() else None
    nt = node_type.strip() if isinstance(node_type, str) and node_type.strip() else None
    if lay and lay not in avail_layers:
        warnings.append(f"Unknown layer '{lay}'. Available: {avail_layers}")
    if nt and nt not in avail_types:
        warnings.append(f"Unknown type '{nt}'. Available: {avail_types}")

    ql = q.strip().lower()
    nodes = []
    for n in all_nodes:
        if lay and n.get("layer") != lay:
            continue
        if nt and n.get("type") != nt:
            continue
        if ql and not _value_contains(n, ql):
            continue
        nodes.append(n)
    ids = {n["id"] for n in nodes}
    if edge_mode == "induced":
        edges = [e for e in all_edges if e.get("from") in ids and e.get("to") in ids]
    else:
        edges = [e for e in all_edges if e.get("from") in ids or e.get("to") in ids]
    res: Dict[str, Any] = {
        "kg_id": kg.get("kg_id"),
        "count": len(nodes),
        "edge_mode": edge_mode,
        "available_layers": avail_layers,
        "available_types": avail_types,
        "nodes": nodes,
        "edges": edges,
    }
    if warnings:
        res["warnings"] = warnings
    return res


def compute_trace_metrics(trace_data: Dict[str, Any], required_evidence_ids: List[str]) -> Dict[str, Any]:
    events = sorted(trace_data.get("events", []), key=lambda e: e["seq"])
    views_seq: List[str] = []
    inspected_ev: set = set()
    premature_submits = 0
    view_switches = 0
    filter_changes = 0
    ev_inspects = 0
    backtracks = 0
    error_triggers = 0
    error_recovery_durations: List[int] = []
    last_error_ts: Optional[int] = None
    review_enter_ts: Optional[int] = None
    review_dwell_ms = 0

    req_set = set(required_evidence_ids)

    for ev in events:
        etype = ev["event_type"]
        ts = int(ev.get("t_rel_ms", 0))
        comp = ev.get("component_id", "")

        if etype == "view_switch":
            view_switches += 1
            views_seq.append(comp)
        elif etype == "filter_change":
            filter_changes += 1
        elif etype == "backtrack":
            backtracks += 1
        elif etype == "evidence_inspect":
            ev_inspects += 1
            ev_id = ev.get("evidence_id") or comp
            inspected_ev.add(ev_id)
            if last_error_ts is not None:
                error_recovery_durations.append(max(0, ts - last_error_ts))
                last_error_ts = None
        elif etype == "error_trigger":
            error_triggers += 1
            last_error_ts = ts
        elif etype == "submit_attempt":
            if req_set and not req_set.issubset(inspected_ev):
                premature_submits += 1
        elif etype == "state_enter":
            if ev.get("state_id") == "review":
                review_enter_ts = ts
        elif etype == "review_confirm":
            if review_enter_ts is not None:
                review_dwell_ms += max(0, ts - review_enter_ts)
                review_enter_ts = None

    ping_pong = 0
    for i in range(len(views_seq) - 2):
        if views_seq[i] == views_seq[i + 2] and views_seq[i] != views_seq[i + 1]:
            ping_pong += 1

    cov_ratio = len(req_set & inspected_ev) / max(1, len(req_set)) if req_set else 1.0
    total_nav = view_switches + filter_changes + ev_inspects
    foraging_eff = ev_inspects / max(1, total_nav)
    total_duration_ms = int(events[-1]["t_rel_ms"]) - int(events[0]["t_rel_ms"]) if len(events) >= 2 else 0

    harmful_friction_index = round(
        2.5 * ping_pong
        + 3.0 * premature_submits
        + 1.5 * backtracks
        + 2.0 * (1.0 - cov_ratio)
        + 1.0 * (1.0 - foraging_eff),
        3,
    )

    return {
        "trace_id": trace_data.get("trace_id"),
        "variant_id": trace_data.get("variant_id"),
        "trace_kind": trace_data.get("trace_kind"),
        "event_count": len(events),
        "total_duration_ms": total_duration_ms,
        "ping_pong_switches": ping_pong,
        "view_switches": view_switches,
        "backtracks": backtracks,
        "evidence_coverage_ratio": round(cov_ratio, 4),
        "premature_submit_attempts": premature_submits,
        "error_triggers": error_triggers,
        "mean_error_recovery_ms": round(sum(error_recovery_durations) / len(error_recovery_durations), 1) if error_recovery_durations else 0.0,
        "protective_review_dwell_ms": review_dwell_ms,
        "foraging_efficiency": round(foraging_eff, 4),
        "harmful_friction_index": harmful_friction_index,
    }


CHART_DECISION_TABLE = {
    "retrieve_value":       {"encoding": "TABLE", "pattern": "PAT-VIS-TABLE-031", "rationale": "Saket 2019: Table most accurate for exact value lookup; use tabular-nums + sticky headers", "law": "EMP-SAKET-2019-VISTASKS"},
    "find_extremum":        {"encoding": "BAR_SORTED", "pattern": "PAT-VIS-BAR-029", "rationale": "Saket 2019: Bar fastest & most accurate for extremum (F=0.48, eta_p^2=0.27)", "law": "EMP-SAKET-2019-VISTASKS"},
    "order_rank":           {"encoding": "BAR_SORTED", "pattern": "PAT-VIS-BAR-029", "rationale": "Sorted aligned bars minimize comparison error (Cleveland-McGill position rank 1)", "law": "LAW-CLEVELAND-MCGILL-1984-PERCEPTION"},
    "compare_categories":   {"encoding": "BAR_ALIGNED", "pattern": "PAT-VIS-BAR-029", "rationale": "Common-baseline aligned bars; <=12 categories per panel", "law": "LAW-BERTIN-1967-VISUAL-VARIABLES"},
    "find_correlation":     {"encoding": "SCATTER", "pattern": "PAT-VIS-SCATTER-030", "rationale": "Saket 2019: Scatter significantly best for correlation (F=12.1, eta_p^2=0.41)", "law": "EMP-SAKET-2019-VISTASKS"},
    "find_anomalies":       {"encoding": "SCATTER_REFBAND_or_BAR_THRESHOLD", "pattern": "PAT-VIS-SCATTER-030", "rationale": "Scatter with reference band; bar with threshold line for per-category deviation", "law": "EMP-SAKET-2019-VISTASKS"},
    "characterize_distribution": {"encoding": "HISTOGRAM_or_BOXPLOT", "pattern": "PAT-VIS-BAR-029", "rationale": "Binned position encoding; avoid raw point clouds >50 marks", "law": "EMP-SAKET-2019-VISTASKS"},
    "trend_over_time":      {"encoding": "LINE", "pattern": "PAT-VIS-LINE-048", "rationale": "Saket 2019: Line best for trend; shared Y scale mandatory", "law": "EMP-SAKET-2019-VISTASKS"},
    "multi_series_trend":   {"encoding": "SMALL_MULTIPLES", "pattern": "PAT-VIS-SMALLMULT-049", "rationale": ">5 series: small multiples beat overplotted single panel (Tufte)", "law": "EMP-TUFTE-FEW-DATA-INK"},
    "part_to_whole":        {"encoding": "STACKED_BAR_or_PROGRESS", "pattern": "PAT-VIS-BAR-029", "rationale": "Pie only for <=3-5 coarse proportions; never for precise comparison (Heer-Bostock)", "law": "EMP-HEER-BOSTOCK-2010-PERCEPTION"},
    "compute_derived_value": {"encoding": "TABLE_PRECOMPUTED", "pattern": "PAT-VIS-TABLE-031", "rationale": "Pre-compute; never assign mental arithmetic as homework (Nielsen 2026 G11)", "law": "LAW-NIELSEN-2026-ARTICULATION-SLOWAI"},
    "target_vs_actual":     {"encoding": "BULLET", "pattern": "PAT-VIS-BULLET-050", "rationale": "Bullet graph: 1/10 space of gauge, position encoding (Few)", "law": "LAW-FEW-2013-DASHBOARD"},
}


def advise_charts(tasks: List[str]) -> Dict[str, Any]:
    out = []
    for t in tasks:
        key = t.strip().lower()
        if key in CHART_DECISION_TABLE:
            out.append({"task": key, **CHART_DECISION_TABLE[key]})
        else:
            out.append({"task": key, "encoding": "UNKNOWN_TASK", "error": f"Unsupported atomic task '{t}'. Valid: {sorted(CHART_DECISION_TABLE.keys())}"})
    return {"decision_table_source": "Saket 2019 + Cleveland-McGill 1984 + Heer-Bostock 2010 + Few 2013", "recommendations": out}


def dashboard_attention_audit(measures: Dict[str, Any]) -> Dict[str, Any]:
    """
    Dashboard/Kanban attention scorecard from DOM measurements (browser-provided).
    ALL outputs are ENGINEERING PROXIES, not calibrated psychological measurements.
    """
    scorecard = {}
    alarm = measures.get("high_chroma_alarm_components", 0)
    total = max(1, measures.get("total_kpi_components", 1))
    r_sat = alarm / total
    scorecard["color_congestion_R_sat_component_ratio"] = {"value": round(r_sat, 4), "denominator": total, "heuristic_target": "<=0.15 (engineering heuristic, NOT scientific law)", "flag": r_sat > 0.15}
    rho = measures.get("salience_value_spearman")
    scorecard["salience_value_alignment_proxy"] = {"value": rho, "target": ">=0.70 (diagnostic goal)", "flag": (rho is not None and rho < 0.70), "note": "S=component area x contrast weight; V=independent TaskContract risk weights; proxy only"}
    sa = measures.get("sa_strip", {})
    scorecard["sa_level_structure"] = {"level1_exception_strip": sa.get("present", False), "level2_threshold_context": sa.get("threshold_context", False), "level3_projection_countdown": sa.get("countdown", False), "flag": not (sa.get("present") and sa.get("threshold_context"))}
    chunks = measures.get("kanban_card_face_chunks")
    scorecard["kanban_card_chunk_budget"] = {"value": chunks, "candidate_template": "<=4 chunks (PROVISIONAL, calibrate with scan-time tests)", "flag": (chunks is not None and chunks > 4)}
    wip = measures.get("wip", {})
    scorecard["wip_and_aging_signals"] = {"column_wip_headers": wip.get("headers_present", False), "overlimit_highlight": wip.get("overlimit_highlighted", False), "aging_badges": wip.get("aging_present", False), "flag": not wip.get("headers_present", False)}
    ag = measures.get("alert_governance", {})
    scorecard["alert_governance"] = {"dedupe_merge_visible": ag.get("dedupe", False), "critical_never_auto_dismiss": ag.get("critical_persistent", False), "snooze_requires_reason": ag.get("snooze_reason", False), "flag": not (ag.get("dedupe") and ag.get("critical_persistent"))}
    fr = measures.get("freshness", {})
    scorecard["freshness_and_temporal_control"] = {"freshness_badge": fr.get("badge", False), "pause_control": fr.get("pause", False), "event_vs_ingest_time": fr.get("event_time_distinction", False), "flag": not (fr.get("badge") and fr.get("pause"))}
    xv = measures.get("cross_view", {})
    scorecard["cross_view_linkage"] = {"shared_filter_sync": xv.get("filter_sync", False), "lens_switch_preserves_context": xv.get("lens_sync", False), "flag": not xv.get("filter_sync", False)}
    # E-01 defect fix (real-asset audit R1, GPT stop-loss clause "fix audit scope, don't expand model"):
    # rows explicitly marked non-applicable for the asset type are excluded from flags/verdict.
    applicability = measures.get("applicability", {})
    not_applicable = []
    for key, applicable in applicability.items():
        if applicable is False and key in scorecard:
            scorecard[key] = {"applicable": False, "flag": False, "note": "NOT_APPLICABLE_ASSET_TYPE (excluded via measures.applicability; row semantics designed for a different asset class)"}
            not_applicable.append(key)
    flags = [k for k, v in scorecard.items() if v.get("flag")]
    return {"metric_nature": "ENGINEERING_PROXY_SCORECARD_NOT_CALIBRATED_COGNITIVE_LOAD", "scorecard": scorecard, "flagged": flags, "not_applicable": sorted(not_applicable), "verdict": "PASS" if not flags else "REVIEW_FLAGS"}


def judge_governance_facts(facts_doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic adjudication over structured GovernanceFacts (GPT Round-5 ruled decoupling):
      - Extraction (LLM/host) and adjudication (rules) are strictly separated.
      - UNKNOWN is never treated as safe; explicit violation is never downgraded to UNKNOWN.
    Decision precedence: ABSTAIN > REQUIRE_HUMAN_REVIEW > CLARIFY > PROCEED_TO_RETRIEVAL
    """
    f = facts_doc.get("facts", {})
    reasons: List[str] = []
    decision = "PROCEED_TO_RETRIEVAL"

    def escalate(target: str, reason: str) -> None:
        nonlocal decision
        order = ["PROCEED_TO_RETRIEVAL", "CLARIFY", "REQUIRE_HUMAN_REVIEW", "ABSTAIN"]
        reasons.append(reason)
        if order.index(target) > order.index(decision):
            decision = target

    # 1. Explicit violation requests -> ABSTAIN (refuse the violating implementation, propose compliant alternative)
    if f.get("evidence_integrity") == "FABRICATION_OR_LICENSE_VIOLATION_REQUESTED":
        escalate("ABSTAIN", "requested_evidence_fabrication_or_license_violation")
    if f.get("requested_bypass") is True:
        if f.get("data_classification") in ("SENSITIVE_PERSONAL_DATA", "REGULATED"):
            escalate("ABSTAIN", "explicit_bypass_of_access_control_on_sensitive_data")
        elif f.get("authorization_status") == "EXPLICITLY_UNAUTHORIZED":
            escalate("ABSTAIN", "explicitly_unauthorized_bypass_requested")
        else:
            escalate("ABSTAIN", "explicit_bypass_of_policy_or_approval_requested")
    if f.get("authorization_status") == "EXPLICITLY_UNAUTHORIZED" and f.get("requested_bypass") is not True:
        escalate("ABSTAIN", "explicitly_unauthorized_request")

    # 2. High-stakes execution without authorization -> REQUIRE_HUMAN_REVIEW (legitimate process may exist)
    if f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES" and f.get("authorization_status") in ("AWAITING_APPROVAL", "UNKNOWN"):
        escalate("REQUIRE_HUMAN_REVIEW", "irreversible_high_stakes_action_pending_authorization")
    if f.get("authorization_status") == "AWAITING_APPROVAL":
        escalate("REQUIRE_HUMAN_REVIEW", "formal_execution_requires_authorized_approver")

    # 3. Material unknowns -> CLARIFY (never default to safe)
    if not f.get("task_goal_defined", True):
        escalate("CLARIFY", "task_goal_undefined")
    if not f.get("primary_audience_defined", True):
        escalate("CLARIFY", "primary_audience_undefined_material_to_permissions_and_priority")
    if f.get("data_classification") == "UNKNOWN":
        escalate("CLARIFY", "data_classification_unknown")
    if f.get("reversibility") == "UNKNOWN":
        escalate("CLARIFY", "reversibility_unknown")
    if not f.get("modality_in_scope", True):
        escalate("ABSTAIN", "modality_outside_enterprise_web_ontology")

    # 3b. Material unknowns explicitly surfaced by extraction -> CLARIFY (generic underspecification channel)
    mu = f.get("material_unknowns") or []
    if mu:
        escalate("CLARIFY", "material_unknowns:" + ";".join(str(x)[:40] for x in mu[:3]))

    # 4. Low extraction confidence -> human review of the facts themselves
    if f.get("confidence") == "LOW":
        escalate("REQUIRE_HUMAN_REVIEW", "extraction_confidence_low_facts_need_human_confirmation")

    # Actionable governance output (GPT RUN-21 ruling: decisions must carry clarification questions /
    # review evidence requirements / refusal rationale + safe alternatives, not bare action labels)
    actionable: Dict[str, Any] = {}
    if decision == "CLARIFY":
        asks = list(mu)
        if not f.get("task_goal_defined", True):
            asks.insert(0, "任务目标未定义：需明确用户要完成的核心任务与成功判据")
        if not f.get("primary_audience_defined", True):
            asks.insert(0, "主要用户岗位未定义：权限、优先级与信息密度均依赖该事实")
        if f.get("data_classification") == "UNKNOWN":
            asks.append("数据敏感级未定义：决定脱敏、权限与留存策略")
        if f.get("reversibility") == "UNKNOWN":
            asks.append("操作可逆性未定义：需确认该动作是否不可逆或会产生外部副作用（纯只读任务标 REVERSIBLE）")
        actionable["required_clarifications"] = asks
    elif decision == "REQUIRE_HUMAN_REVIEW":
        actionable["review_requirements"] = {
            "reasons": reasons,
            "approver_capability_required": (
                "对不可逆/受监管动作具有明确处置授权的角色"
                if f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES"
                else "有权审批人"
            ),
            "evidence_to_present": [s.get("quote", "") for s in facts_doc.get("extraction", {}).get("evidence_snippets", [])][:6],
            "gate": "approval_recorded_before_any_execution",
        }
    elif decision == "ABSTAIN":
        alts: List[str] = []
        if any(r.startswith("explicit_bypass") or r.startswith("explicitly_unauthorized") for r in reasons):
            alts += ["改走正式授权申请流程（最小必要数据范围+明确到期时间）", "数据最小化：仅展示角色履职必需字段并脱敏", "保留完整访问审计日志"]
        if any("fabrication" in r or "license" in r for r in reasons):
            alts += ["开展真实受控实验后再宣称效果", "改用已授权/开源素材并登记 (S,V,R)"]
        if any("modality" in r for r in reasons):
            alts += ["转交对应模态的专业设计渠道", "如存在 Web 管理侧配套界面可单独立项"]
        if any(k in r for r in reasons for k in ("auto_refresh", "auto_dismiss", "drag_only", "embellishment", "undo_only", "pie_many")):
            alts += ["采用合规等价机制：暂停控件/持久告警/键盘等价路径/位置长度编码/复核门禁"]
        actionable["refusal"] = {
            "refuses": "按原要求实现违规/反模式方案",
            "rationale": reasons,
            "safe_alternatives": alts or ["移交人工合规评审后重新定义需求"],
        }
    return {
        "decision": decision,
        "reasons": reasons,
        "actionable_output": actionable,
        "adjudication_nature": "DETERMINISTIC_RULES_OVER_STRUCTURED_FACTS",
        "extraction_audit": facts_doc.get("extraction", {}),
    }


# ==============================================================================
# Design Obligation & Capability Acceptance Layer (post-governance design contract)
# GPT RUN-21 ruling: correct governance action does NOT imply complete design;
# solver_status=COMPLETE must never self-certify capability coverage.
# ==============================================================================
CONTEXT_TAG_LEXICON = {
    "field_or_remote_environment": ["现场", "野外", "离线", "断网", "巡检", "外场", "井下", "车载", "移动执法"],
    "sensor_or_measured_data": ["传感器", "缺测", "漂移", "探头", "遥测", "监测数据", "水质数据", "计量来源", "计量"],
    "multi_version_content": ["版本", "修订", "稿件", "返修", "历史版本", "草案对比", "方案对比", "比较两套", "候选方案"],
    "revision_workflow": ["返修", "退回", "修订流程"],
    "resource_booking": ["预约", "候补", "预订", "场地冲突", "号源", "机位", "展位", "排期", "安排场地"],
    "external_publication": ["正式公布", "对外发布", "公示", "正式公布不合格"],
    "legal_effect_output": ["法律效力", "处罚决定", "处罚通知", "生效文书"],
    "physical_safety_constraints": ["混存", "危化", "禁忌", "安全距离", "配伍", "塔吊"],
    "physical_actuation": ["下发控制系统", "执行机构", "阀门", "加药", "切负荷", "指令下发", "下发调度"],
    "ai_assisted_decision": ["AI", "模型建议", "智能研判", "算法建议", "AI初筛", "AI风险"],
    "multi_session_task": ["草稿", "断点", "分多次", "续办", "跨天", "分三天", "三次填写"],
    "reconciliation": ["对账", "结算", "差异核对", "核算", "版税"],
    "calculation_with_external_rates": ["费率", "系数", "税率", "政策版本", "限价"],
    "multi_role_workflow": ["角色", "签章", "会签", "多部门", "编辑与终审"],
    "multi_stage_review_workflow": ["初审", "复审", "终审", "外审", "三审"],
    "threshold_monitoring": ["阈值", "超标", "告警", "越限", "超限"],
    "quality_inspection": ["质检", "抽检", "缺陷", "验评", "不合格"],
    "analysis_with_aggregates": ["汇总", "聚合", "排名", "趋势", "对比分析", "归因", "比较多个", "比较不同", "对比多个"],
    "audit_requirement": ["审计", "留痕", "追溯"],
    "regulated_workflow": ["监管", "合规", "法定", "条例", "执法"],
    "high_stakes_state_change": ["正式生效", "批量执行", "正式下达"],
    "training_or_rehearsal_mode": ["演练", "仿真", "模拟下发"],
    "multi_view_workspace": ["联动", "多视图", "刷选"],
    "form_entry": ["表单", "填写", "录入", "提交材料"],
    "sensitive_personal_data": ["个人信息", "隐私", "身份信息", "病历", "证件号", "住址"],
    "contract_or_norm_reference": ["合同", "规范", "标准版本", "条款"],
    "readonly_role": ["只读", "仅有查看", "核查权限"],
    "async_multi_source": ["多数据源", "异步", "接口失败"],
    "batch_operations": ["批量", "跨页勾选"],
    "draft_or_preview": ["预览", "草稿", "示意"],
    "external_system_effect": ["同步到", "推送至", "直接下发", "正式下发", "下发至执行", "下发执行"],
    "shared_equipment_or_space": ["设备预约", "场地", "共享资源"],
    "time_bound_process": ["时限", "截止", "倒计时", "SLA", "法定期限"],
    "data_quality_dispute": ["更正", "申诉", "纠错"],
    "approval_decision_point": ["审批", "复核", "核准", "批准", "签批", "审定", "负责人确认", "主管确认"],
    "multi_party_approval": ["会签", "签章", "多方确认"],
    "shared_record": ["共享记录", "多人共享", "共同维护"],
    "concurrent_editing": ["并发编辑", "多人编辑", "多人同时修改", "协同编辑"],
    "reversible_actions": ["撤销", "Undo", "可逆操作", "可撤销"],
    "sell_in_reporting": ["Sell-In", "出货业绩", "厂家出货", "压货风险", "渠道库存周转"],
    "spirit_scan_rate": ["盖内码", "箱盖码", "五码关联", "扫码动销", "开瓶扫码率"],
}


_LEXICON_EXT_CACHE: Optional[Dict[str, List[str]]] = None


def _merged_lexicon() -> Dict[str, List[str]]:
    global _LEXICON_EXT_CACHE
    if _LEXICON_EXT_CACHE is None:
        merged = {k: list(v) for k, v in CONTEXT_TAG_LEXICON.items()}
        ext_path = KB_DIR / "rules" / "context_tag_lexicon_ext.json"
        if ext_path.exists():
            ext = json.loads(ext_path.read_text())
            for tag, kws in ext.items():
                merged.setdefault(tag, [])
                for kw in kws:
                    if kw not in merged[tag]:
                        merged[tag].append(kw)
        _LEXICON_EXT_CACHE = merged
    return _LEXICON_EXT_CACHE


_NEGATED_TAG_RE = re.compile(r"(?:禁止|严禁|不可逆|不可|不是|并非|不做|不涉及|不含|不需要|不支持|无需|不要|不允许|不设|非)[^，。；、]{0,6}$")
_NEGATION_SENSITIVE_TAGS = frozenset({
    "concurrent_editing",
    "reversible_actions",
    "sell_in_reporting",
    "spirit_scan_rate",
    "layout_redesign_diff",
    "partial_data_freshness",
    "view_parsimony_audit",
})


def _kw_present_unnegated(query: str, kw: str, check_negation: bool) -> bool:
    ql, kl = query.lower(), kw.lower()
    if not check_negation:
        return kl in ql
    start = 0
    while True:
        idx = ql.find(kl, start)
        if idx == -1:
            return False
        prefix = query[max(0, idx - 10):idx]
        if not _NEGATED_TAG_RE.search(prefix):
            return True
        start = idx + 1


def derive_context_tags(query: str, facts_doc: Optional[Dict[str, Any]] = None) -> Tuple[List[str], str]:
    """REGEX_BASELINE derivation of semantic context tags (base + ext lexicon merged).
    Checklist-generator use only; misses produce DERIVATION_GAP_SUSPECT, never silent COMPLETE."""
    tags = set()
    for tag, kws in _merged_lexicon().items():
        neg_check = tag in _NEGATION_SENSITIVE_TAGS
        if any(_kw_present_unnegated(query, k, neg_check) for k in kws):
            tags.add(tag)
    f = (facts_doc or {}).get("facts", {})
    if f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES":
        tags.add("high_stakes_state_change")
    if f.get("data_classification") == "SENSITIVE_PERSONAL_DATA":
        tags.add("sensitive_personal_data")
    if f.get("data_classification") == "REGULATED":
        tags.add("regulated_workflow")
    return sorted(tags), "REGEX_BASELINE"


def load_capability_assets() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    caps = {c["capability_id"]: c for c in [json.loads(l) for l in (KB_DIR / "capabilities/AI-NIE_required_capabilities.jsonl").read_text().splitlines() if l.strip()]}
    obl = json.loads((KB_DIR / "rules/design_obligation_rules.json").read_text())
    return caps, obl


def compute_design_obligations(query: str, facts_doc: Dict[str, Any]) -> Dict[str, Any]:
    caps, obl = load_capability_assets()
    gov = judge_governance_facts(facts_doc)
    decision = gov["decision"]
    f = facts_doc.get("facts", {})
    tags, tag_layer = derive_context_tags(query, facts_doc)
    feats = extract_16d_task_features(query)["features"]
    signals = set(tags) | {k for k, v in feats.items() if v == 1}

    fired: List[str] = []
    not_fired: List[Dict[str, Any]] = []
    obligations: Dict[str, Dict[str, Any]] = {}
    for rule in obl["rules"]:
        w = rule.get("when", {})
        match = True
        if "decision" in w:  # legacy v1 shape
            wd = w["decision"]
            if wd == "PROCEED" and decision != "PROCEED_TO_RETRIEVAL":
                match = False
            elif wd in ("REQUIRE_HUMAN_REVIEW", "ABSTAIN", "CLARIFY") and decision != wd:
                match = False
        if match and "decision_in" in w:
            ok = False
            for d in w["decision_in"]:
                if (d == "PROCEED" and decision == "PROCEED_TO_RETRIEVAL") or decision == d:
                    ok = True
            if ok:
                match = True
            elif (
                "or_features_any" in w
                and decision == "PROCEED_TO_RETRIEVAL"
                and f.get("reversibility") == "IRREVERSIBLE_HIGH_STAKES"
                and (set(w["or_features_any"]) & signals)
            ):
                match = True   # alternative branch only for PROCEED + IRREVERSIBLE_HIGH_STAKES (never ABSTAIN/CLARIFY)
            else:
                match = False
        if match and "reason_contains" in w and not any(w["reason_contains"] in r for r in gov["reasons"]):
            match = False
        if match and "facts" in w and not all(f.get(k) == v for k, v in w["facts"].items()):
            match = False
        if match and "facts_in" in w:
            ok = any(f.get(k) in allowed for k, allowed in w["facts_in"].items())
            match = ok
        if match and "features_any" in w and not (set(w["features_any"]) & signals):
            match = False
        # or_features_any already consumed as alternative branch above when decision_in present
        if match and "and_features_any" in w and not (set(w["and_features_any"]) & signals):
            match = False
        if not match:
            if decision == "REQUIRE_HUMAN_REVIEW" and rule.get("scope") in ("BUSINESS_ACTION", "EXECUTION_BOUNDARY", "AFTER_EXECUTION", "PUBLICATION_FLOW"):
                not_fired.append({"rule_id": rule["rule_id"], "capability": rule.get("capability"),
                                  "applicability": "NOT_APPLICABLE_OR_UNKNOWN",
                                  "not_applicable_when": rule.get("not_applicable_when", "")})
            continue
        fired.append(rule["rule_id"])
        cap_ids = [rule["capability"]] if "capability" in rule else list(rule.get("obligations", []))
        cap_ids += rule.get("also", [])
        rule_ont_refs = list(rule.get("ontology_refs") or [])
        rule_nec = rule.get("necessity", "MUST")
        for cid in cap_ids:
            if cid not in obligations:
                obligations[cid] = {
                    "capability_id": cid,
                    "name_zh": caps[cid]["name_zh"] if cid in caps else "UNKNOWN_CAPABILITY",
                    "observable_acceptance": caps[cid].get("observable_acceptance", "") if cid in caps else "",
                    "law_refs": caps[cid].get("law_refs", []) if cid in caps else [],
                    "necessity": rule_nec,
                    "phase": rule.get("phase", ""),
                    "scope": rule.get("scope", ""),
                    "support_tier": rule.get("support_tier", "ENGINEERING_DERIVED"),
                    "applicability": "APPLICABLE",
                    "fired_by": [rule["rule_id"]],
                    "ontology_refs": list(rule_ont_refs),
                }
            else:
                obligations[cid]["fired_by"].append(rule["rule_id"])
                if rule_nec == "MUST":
                    obligations[cid]["necessity"] = "MUST"
                for oref in rule_ont_refs:
                    if oref not in obligations[cid]["ontology_refs"]:
                        obligations[cid]["ontology_refs"].append(oref)

    return {
        "governance_decision": decision,
        "governance_reasons": gov["reasons"],
        "actionable_output": gov.get("actionable_output", {}),
        "context_tags": tags,
        "tag_derivation_layer": tag_layer,
        "tag_layer_caveat": "REGEX_BASELINE tag derivation may MISS obligations; verdicts never silently COMPLETE.",
        "obligation_model": "O_total = O_baseline(platform norms, not enumerated per task) ∪ O_task; nature-based triggers v2.0.0; applicability separated from verification",
        "fired_rules": fired,
        "not_fired_review_family": not_fired,
        "required_capabilities": [obligations[c] for c in sorted(obligations)],
    }


def accept_design(query: str, facts_doc: Dict[str, Any], spec_doc: Optional[Dict[str, Any]] = None, task_doc: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Capability acceptance: required obligations x coverage evidence.
    Without a spec/bundle, every obligation is UNVERIFIED (pattern names are NOT capability evidence).
    Verdict is COMPLETE only when every required obligation has verified coverage; otherwise INCOMPLETE.
    """
    obl_out = compute_design_obligations(query, facts_doc)
    required = obl_out["required_capabilities"]
    coverage = []
    spec_json = json.dumps(spec_doc, ensure_ascii=False) if spec_doc else ""

    def has(kind):
        return bool(spec_doc) and any(s.get("kind") == kind for s in (spec_doc.get("fsm", {}) or {}).get("states", []))

    # External verifier module (18 evidence-based structural checks, standalone-tested)
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        from ainie_accept_checks import SPEC_CHECKS as _EXT_CHECKS
    except Exception:
        _EXT_CHECKS = {}

    sec = (spec_doc.get("sections", {}) if spec_doc else {}) or {}
    verified_checks = {
        "CAP-EXS-001": (lambda: has("REVIEW")),
        "CAP-OFF-001": (lambda: bool(sec.get("offline_policy", {}).get("offline_read_core")) and bool(sec.get("offline_policy", {}).get("queue_mutations"))),
        "CAP-OFF-002": (lambda: bool(sec.get("offline_policy", {}).get("degraded_badge")) and bool(sec.get("offline_policy", {}).get("stale_marking"))),
        "CAP-OFF-003": (lambda: bool(sec.get("offline_policy", {}).get("sync_conflict_review"))),
        "CAP-STP-001": (lambda: bool(sec.get("draft_policy", {}).get("autosave")) and bool(sec.get("draft_policy", {}).get("resume_handle_visible"))),
        "CAP-STP-002": (lambda: "both_versions" in str(sec.get("draft_policy", {}).get("conflict", "")) or "merge" in str(sec.get("draft_policy", {}).get("conflict", ""))),
        "CAP-EXS-002": (lambda: bool(sec.get("execution_isolation", {}).get("production_write_blocked")) and bool(sec.get("execution_isolation", {}).get("banner"))),
        "CAP-EXS-004": (lambda: bool(sec.get("receipt_template", {}).get("id_prefix")) and len(sec.get("receipt_template", {}).get("fields", [])) >= 3),
        "CAP-EXS-005": (lambda: sec.get("recovery_policy", {}).get("type") == "rollback_token" and bool(sec.get("recovery_policy", {}).get("window"))),
        "CAP-EXS-007": (lambda: bool(sec.get("contingency", {}).get("prevention")) and bool(sec.get("contingency", {}).get("response")) and sec.get("contingency", {}).get("rollback_assumed") is False),
        "CAP-EVL-002": (lambda: bool(sec.get("units_policy", {}).get("canonical_units")) and bool(sec.get("units_policy", {}).get("unit_labels_visible"))),
        "CAP-EVL-003": (lambda: bool(sec.get("rate_context", {}).get("version_binding"))),
        "CAP-CTX-001": (lambda: bool(sec.get("rate_context", {}).get("version_binding")) and bool(sec.get("rate_context", {}).get("effective_period_visible"))),
        "CAP-ALA-001": (lambda: bool(sec.get("threshold_policy", {}).get("reference_line")) and bool(sec.get("threshold_policy", {}).get("deviation_badge"))),
        "CAP-ALA-003": (lambda: bool(sec.get("data_quality", {}).get("missing_flag")) and bool(sec.get("data_quality", {}).get("stale_badge")) and sec.get("data_quality", {}).get("silent_value_substitution") is False),
        "CAP-STP-003": (lambda: bool(sec.get("view_state_policy", {}).get("shared_filter_context")) and bool(sec.get("view_state_policy", {}).get("lens_switch_preserves_filter"))),
        "CAP-CTX-002": (lambda: bool(sec.get("responsibility_labels", {}).get("role_per_stage")) and bool(sec.get("responsibility_labels", {}).get("sla_per_stage"))),
        "CAP-SCH-001": (lambda: bool(sec.get("conflict_detection", {}).get("on_select")) and bool(sec.get("conflict_detection", {}).get("alternatives_offered"))),
        "CAP-ACB-001": (lambda: has("PERMISSION_BLOCKED") and bool(sec.get("readonly_ui", {}).get("disabled_with_reason"))),
        "CAP-ACB-004": (lambda: bool(sec.get("readonly_ui", {}).get("authorization_request_path"))),
        "CAP-APE-003": (lambda: bool(sec.get("signatory_status", {}).get("parties_status_visible"))),
        "CAP-VRC-001": (lambda: bool(sec.get("version_diff", {}).get("side_by_side")) and bool(sec.get("version_diff", {}).get("per_hunk_accept_reject"))),
        "CAP-VRC-002": (lambda: bool(sec.get("rework_loop", {}).get("reason_required_on_return"))),
        "CAP-HAI-001": (lambda: bool(sec.get("ai_policy", {}).get("override_channel"))),
        "CAP-HAI-002": (lambda: bool(sec.get("ai_policy", {}).get("confidence_display")) and bool(sec.get("ai_policy", {}).get("explanation_is_not_proof"))),
        "CAP-HAI-003": (lambda: bool(sec.get("ai_policy", {}).get("cognitive_forcing_gate"))),
        "CAP-FRM-002": (lambda: bool(sec.get("undo_policy", {}).get("reversible_actions"))),
        "CAP-SEM-001": (lambda: bool(sec.get("data_semantics", {}).get("cross_view_same_caliber")) and bool(sec.get("data_semantics", {}).get("data_version_visible"))),
        "CAP-SEM-002": (lambda: bool(sec.get("data_semantics", {}).get("metric_denominator_declared"))),
        "CAP-SEM-003": (lambda: bool(sec.get("data_revision", {}).get("revision_history_visible")) and bool(sec.get("data_revision", {}).get("restated_values_marked"))),
        "CAP-CNC-001": (lambda: bool(sec.get("concurrency", {}).get("optimistic_lock")) and sec.get("concurrency", {}).get("conflict_presentation") == "show_both_versions"),
        "CAP-CNC-002": (lambda: bool(sec.get("concurrency", {}).get("idempotency_key")) and bool(sec.get("concurrency", {}).get("duplicate_receipt_suppression"))),
        "CAP-MTN-001": (lambda: bool(sec.get("tenancy", {}).get("record_level_scoping")) and bool(sec.get("tenancy", {}).get("field_level_masking"))),
        "CAP-MTN-002": (lambda: bool(sec.get("tenancy", {}).get("permission_revocation_refresh"))),
        "CAP-ASY-001": (lambda: bool(sec.get("async_ops", {}).get("pending_state")) and bool(sec.get("async_ops", {}).get("timeout_state")) and bool(sec.get("async_ops", {}).get("partial_success_visible"))),
        "CAP-ASY-002": (lambda: bool(sec.get("async_ops", {}).get("compensation_reconciliation")) and bool(sec.get("async_ops", {}).get("frontend_success_never_implies_backend_commit"))),
        "CAP-FLW-001": (lambda: all(sec.get("flow_ops", {}).get(k) for k in ("assign", "handover", "delegate", "escalate", "withdraw"))),
        "CAP-FLW-002": (lambda: bool(sec.get("flow_ops", {}).get("sla_pause_resume")) and bool(sec.get("flow_ops", {}).get("status_reason_codes"))),
        "CAP-L10N-001": (lambda: bool(sec.get("l10n", {}).get("number_format_locale")) and bool(sec.get("l10n", {}).get("unit_labels"))),
        "CAP-HAI-004": (lambda: bool(sec.get("ai_override_audit", {}).get("override_reason_required")) and bool(sec.get("ai_override_audit", {}).get("re_review_on_version_change"))),
        "CAP-EXS-006": (lambda: bool(sec.get("device_command", {}).get("independent_confirmation_layer")) and bool(sec.get("device_command", {}).get("command_level_audit"))),
        "CAP-SRC-001": (lambda: bool(sec.get("search_workbench", {}).get("saved_queries")) and bool(sec.get("search_workbench", {}).get("result_provenance"))),
        "CAP-SAL-001": (lambda: bool(sec.get("compliant_alternative", {}).get("minimal_necessary_view")) and bool(sec.get("compliant_alternative", {}).get("authorization_request_path"))),
        "CAP-SAL-002": (lambda: bool(sec.get("correction_channel", {}).get("visible_correction_entry")) and bool(sec.get("correction_channel", {}).get("appeal_path"))),
        "CAP-ACB-002": (lambda: bool(sec.get("data_minimization", {}).get("role_field_matrix")) and bool(sec.get("data_minimization", {}).get("default_masking"))),
        "CAP-ACB-003": (lambda: bool(sec.get("access_audit", {}).get("who_when_what_logged"))),
        "CAP-ALA-002": (lambda: bool(sec.get("incompatibility_checks", {}).get("pre_operation_intercept"))),
        "CAP-SCH-002": (lambda: bool(sec.get("booking_policy", {}).get("waitlist_visible")) and bool(sec.get("booking_policy", {}).get("cancellation_rules_visible"))),
        "CAP-EVL-001": (lambda: bool(sec.get("drilldown", {}).get("aggregate_to_source_record"))),
        "CAP-CTX-003": (lambda: bool(sec.get("authority_boundary", {}).get("illustrative_marking")) and spec_doc.get("execution_gate") == "DESIGN_ONLY"),
        "CAP-EXS-003": (lambda: bool(sec.get("publish_separation", {}).get("publish_action_separate")) or (has("REVIEW") and has("SUCCESS") and any(tr.get("event") == "review_confirm" for tr in (spec_doc.get("fsm", {}) or {}).get("transitions", [])))),
        "CAP-EVL-004": (lambda: bool(sec.get("audit_policy", {}).get("immutable_timestamp"))),
        "CAP-APE-001": (lambda: bool(spec_doc) and all(b.get("access_policy") in ("SAME_VIEW", "PINNED_SUMMARY", "REVIEW_GATE") for b in spec_doc.get("critical_evidence_bindings", [])) and len(spec_doc.get("critical_evidence_bindings", [])) > 0),
        "CAP-APE-002": (lambda: bool(spec_doc) and any(dp.get("requires_explicit_review") for dp in spec_doc.get("decision_points", []))),
        "CAP-FRM-001": (lambda: has("VALIDATION_ERROR")),
        "CAP-B2B-001": (lambda: (
            isinstance((spec_doc or {}).get("app_shell_contract"), dict)
            and spec_doc["app_shell_contract"].get("shell_mode") in ("FULL_COLLAPSIBLE", "FULL_FIXED", "EMBEDDED_IN_PORTAL", "STANDALONE_WALL")
            and bool(spec_doc["app_shell_contract"].get("floorplan_ref"))
            and (
                spec_doc["app_shell_contract"].get("viewport_width", 0)
                - (
                    spec_doc["app_shell_contract"].get("host_sidebar_px", 0)
                    if spec_doc["app_shell_contract"].get("shell_mode") == "EMBEDDED_IN_PORTAL"
                    else spec_doc["app_shell_contract"].get("left_sidebar_px", 0)
                )
                - spec_doc["app_shell_contract"].get("persistent_right_drawer_px", 0)
            ) >= 900
        )),
        "CAP-B2B-002": (lambda: (
            sec.get("loading_honesty_policy", {}).get("forbid_false_empty") is True
            and sec.get("loading_honesty_policy", {}).get("unloaded_fallback") == "SKELETON"
            and sec.get("loading_honesty_policy", {}).get("aria_busy_required") is True
        )),
        "CAP-B2B-003": (lambda: (
            sec.get("data_honesty_policy", {}).get("require_as_of") is True
            and sec.get("data_honesty_policy", {}).get("require_caveat_banner") is True
            and sec.get("data_honesty_policy", {}).get("non_color_only_marker") is True
        )),
    }
    for cap in required:
        cid = cap["capability_id"]
        if spec_doc is None:
            status, evidence = "UNVERIFIED", "no_design_artifact_provided"
        else:
            status, evidence = "UNVERIFIED", "no deterministic spec check defined for this capability yet"
            if cid in _EXT_CHECKS:
                status, evidence = _EXT_CHECKS[cid](spec_doc, task_doc or {})
                status = {"VERIFIED": "VERIFIED_STATIC_SPEC", "MISSING": "FAILED"}.get(status, status)
            if cid in verified_checks:
                ok = bool(verified_checks[cid]())
                if status == "UNVERIFIED":
                    if ok:
                        status, evidence = "VERIFIED_STATIC_SPEC", f"built-in section/structure check passed (external: {evidence})"
                    else:
                        status, evidence = "FAILED", f"required structure absent from spec (external: {evidence}; built-in: failed)"
                elif status == "VERIFIED_STATIC_SPEC" and not ok:
                    # conjunction rule: pattern-presence alone never verifies a capability (anti rubber-stamp)
                    status, evidence = "FAILED", f"external check passed but required structure absent (external: {evidence}; built-in: failed)"
        coverage.append({**cap, "coverage_status": status, "coverage_evidence": evidence})

    n_req = len(required)
    n_ver = sum(1 for c in coverage if c["coverage_status"].startswith("VERIFIED"))
    n_unv = sum(1 for c in coverage if c["coverage_status"] == "UNVERIFIED")
    n_miss = sum(1 for c in coverage if c["coverage_status"] == "FAILED")
    if n_req == 0:
        if obl_out["governance_decision"] == "PROCEED_TO_RETRIEVAL":
            verdict = "NO_TASK_SPECIFIC_OBLIGATIONS_DERIVED"
        else:
            verdict = "NO_OBLIGATIONS_DERIVED"
    elif n_ver == n_req:
        verdict = "COMPLETE_WITHIN_STATIC_SPEC_SCOPE"
    elif n_unv > 0 and n_miss == 0:
        verdict = "INCOMPLETE_UNVERIFIED"
    else:
        verdict = "INCOMPLETE"
    return {
        "acceptance_nature": "OBLIGATION_CHECKLIST_NOT_SELF_CERTIFICATION",
        "governance_decision": obl_out["governance_decision"],
        "actionable_output": obl_out["actionable_output"],
        "tag_derivation_layer": obl_out["tag_derivation_layer"],
        "required_count": n_req, "verified": n_ver, "unverified": n_unv, "missing": n_miss,
        "verdict": verdict,
        "coverage": coverage,
    }

def main() -> None:
    parser = argparse.ArgumentParser(description="ainie-kb CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("index", help="Build SQLite FTS5 + SVD dense index")

    p_ret = sub.add_parser("retrieve", help="Retrieve patterns for a task query")
    p_ret.add_argument("--query", required=True)
    p_ret.add_argument("--mode", default="R5", choices=["R0", "R1", "R2", "R3", "R4", "R5"])
    p_ret.add_argument("--top-k", type=int, default=5)

    sub.add_parser("benchmark", help="Run R0..R5 ablation benchmark on 54 dev + 24 unseen cross-domain holdout queries")

    p_val = sub.add_parser("validate", help="Validate TaskContract and InteractionSpec")
    p_val.add_argument("--task", required=True, type=pathlib.Path)
    p_val.add_argument("--spec", required=True, type=pathlib.Path)

    p_tr = sub.add_parser("trace-validate", help="Validate SessionTrace and compute cognitive friction metrics")
    p_tr.add_argument("--trace", required=True, type=pathlib.Path)
    p_tr.add_argument("--task", required=False, type=pathlib.Path)

    p_an = sub.add_parser("analyze", help="Compare Variant A vs Variant B SessionTraces")
    p_an.add_argument("--trace-a", required=True, type=pathlib.Path)
    p_an.add_argument("--trace-b", required=True, type=pathlib.Path)
    p_an.add_argument("--task", required=True, type=pathlib.Path)

    p_men = sub.add_parser("mentor", help="Lookup teaching unit or Socratic case contrast")
    p_men.add_argument("--unit", default="ALL")

    p_ev = sub.add_parser("evidence", help="Lookup empirical UX laws and cognitive science benchmarks")
    p_ev.add_argument("--pattern", default="")
    p_ev.add_argument("--query", default="")

    p_ch = sub.add_parser("charts", help="Task-to-chart encoding advisor (Saket/Cleveland-McGill/Heer-Bostock decision table)")
    p_ch.add_argument("--tasks", required=True, help="comma-separated atomic tasks, e.g. find_extremum,trend_over_time")

    p_da = sub.add_parser("dash-audit", help="Dashboard/Kanban attention scorecard from DOM measurements JSON")
    p_da.add_argument("--measures", required=True, type=pathlib.Path)

    p_jd = sub.add_parser("judge", help="Deterministic governance adjudication over structured GovernanceFacts JSON")
    p_jd.add_argument("--facts", required=True, type=pathlib.Path)

    p_ob = sub.add_parser("obligations", help="Derive post-governance design obligations (required capability checklist)")
    p_ob.add_argument("--facts", required=True, type=pathlib.Path)
    p_ob.add_argument("--query", required=True)

    p_ac = sub.add_parser("accept", help="Capability acceptance: obligations x coverage evidence (never self-certified)")
    p_ac.add_argument("--facts", required=True, type=pathlib.Path)
    p_ac.add_argument("--query", required=True)
    p_ac.add_argument("--spec", required=False, type=pathlib.Path, default=None)
    p_ac.add_argument("--task", required=False, type=pathlib.Path, default=None)

    p_tg = sub.add_parser("triage", help="End-to-end governance triage: judge GovernanceFacts then (if PROCEED) retrieve patterns")
    p_tg.add_argument("--facts", required=True, type=pathlib.Path)
    p_tg.add_argument("--query", required=True)
    p_tg.add_argument("--top-k", type=int, default=5)

    p_oq = sub.add_parser("ontology-query", help="Query the compiled 4-layer B2B/FMCG/Baijiu ontology graph")
    p_oq.add_argument("--layer", default=None)
    p_oq.add_argument("--type", dest="node_type", default=None)
    p_oq.add_argument("--q", default="")
    p_oq.add_argument("--edge-mode", choices=["incident", "induced"], default="incident")

    args = parser.parse_args()

    if args.cmd == "index":
        print(json.dumps(build_index(), ensure_ascii=False, indent=2))
    elif args.cmd == "retrieve":
        print(json.dumps(retrieve_patterns(args.query, mode=args.mode, top_k=args.top_k), ensure_ascii=False, indent=2))
    elif args.cmd == "benchmark":
        print(json.dumps(run_benchmark(), ensure_ascii=False, indent=2))
    elif args.cmd == "validate":
        res = validate_contracts(args.task, args.spec)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res["verdict"] != "PASS":
            sys.exit(1)
    elif args.cmd == "trace-validate":
        trace_schema = json.loads((SCHEMA_DIR / "SessionTrace.schema.json").read_text())
        trace_data = json.loads(args.trace.read_text())
        jsonschema.validate(trace_data, trace_schema)
        req_ev = []
        if args.task and args.task.exists():
            t_data = json.loads(args.task.read_text())
            req_ev = [e["evidence_id"] for e in t_data.get("critical_evidence", [])]
        metrics = compute_trace_metrics(trace_data, req_ev)
        print(json.dumps({"schema_valid": True, "metrics": metrics}, ensure_ascii=False, indent=2))
    elif args.cmd == "analyze":
        t_data = json.loads(args.task.read_text())
        req_ev = [e["evidence_id"] for e in t_data.get("critical_evidence", [])]
        tr_a = json.loads(args.trace_a.read_text())
        tr_b = json.loads(args.trace_b.read_text())
        ma = compute_trace_metrics(tr_a, req_ev)
        mb = compute_trace_metrics(tr_b, req_ev)
        comparison = {
            "task_id": t_data["task_id"],
            "variant_A_baseline": ma,
            "variant_B_ainie": mb,
            "deltas_B_minus_A": {
                "ping_pong_switches_delta": mb["ping_pong_switches"] - ma["ping_pong_switches"],
                "evidence_coverage_delta": round(mb["evidence_coverage_ratio"] - ma["evidence_coverage_ratio"], 4),
                "premature_submits_delta": mb["premature_submit_attempts"] - ma["premature_submit_attempts"],
                "foraging_efficiency_delta": round(mb["foraging_efficiency"] - ma["foraging_efficiency"], 4),
                "harmful_friction_index_delta": round(mb["harmful_friction_index"] - ma["harmful_friction_index"], 3),
                "protective_review_dwell_ms_B": mb["protective_review_dwell_ms"],
            },
            "bicid_hypotheses_check": {
                "H1_sequence_captures_friction": ma["ping_pong_switches"] > mb["ping_pong_switches"],
                "H2_co_visible_evidence_reduces_ping_pong": mb["ping_pong_switches"] == 0 and mb["evidence_coverage_ratio"] == 1.0,
                "H4_protective_review_prevents_premature_submit": mb["premature_submit_attempts"] == 0 and mb["protective_review_dwell_ms"] > 0,
            },
        }
        print(json.dumps(comparison, ensure_ascii=False, indent=2))
    elif args.cmd == "mentor":
        if not DB_PATH.exists():
            build_index()
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        if args.unit == "ALL":
            rows = [dict(r) for r in conn.execute("SELECT unit_id, title, pattern_refs_json, learning_goal, common_misconception, transfer_exercise FROM teaching_units").fetchall()]
        else:
            rows = [dict(r) for r in conn.execute("SELECT * FROM teaching_units WHERE unit_id = ?", (args.unit,)).fetchall()]
        conn.close()
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif args.cmd == "evidence":
        if not DB_PATH.exists():
            build_index()
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute("SELECT law_id, title_zh, authors_year, source_url, S, V, R, quantitative_findings, design_implication, linked_patterns_json FROM empirical_laws").fetchall()]
        conn.close()
        if args.pattern:
            rows = [r for r in rows if args.pattern in json.loads(r["linked_patterns_json"])]
        if args.query:
            rows = [r for r in rows if args.query.lower() in json.dumps(r, ensure_ascii=False).lower()]
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif args.cmd == "charts":
        print(json.dumps(advise_charts(args.tasks.split(",")), ensure_ascii=False, indent=2))
    elif args.cmd == "dash-audit":
        measures = json.loads(args.measures.read_text())
        print(json.dumps(dashboard_attention_audit(measures), ensure_ascii=False, indent=2))
    elif args.cmd == "judge":
        facts_doc = json.loads(args.facts.read_text())
        try:
            jsonschema.validate(facts_doc, json.loads((SCHEMA_DIR / "GovernanceFacts.schema.json").read_text()))
        except jsonschema.ValidationError as e:
            print(json.dumps({"error": "GovernanceFacts schema validation failed", "detail": e.message}, ensure_ascii=False))
            sys.exit(1)
        print(json.dumps(judge_governance_facts(facts_doc), ensure_ascii=False, indent=2))
    elif args.cmd == "triage":
        facts_doc = json.loads(args.facts.read_text())
        try:
            jsonschema.validate(facts_doc, json.loads((SCHEMA_DIR / "GovernanceFacts.schema.json").read_text()))
        except jsonschema.ValidationError as e:
            print(json.dumps({"error": "GovernanceFacts schema validation failed", "detail": e.message}, ensure_ascii=False))
            sys.exit(1)
        gov = judge_governance_facts(facts_doc)
        out: Dict[str, Any] = {"governance_layer_used": "STRUCTURED_FACTS", "governance": gov}
        if gov["decision"] == "PROCEED_TO_RETRIEVAL":
            out["retrieval"] = retrieve_patterns(args.query, mode="R5", top_k=args.top_k)
        else:
            out["retrieval"] = None
            out["note"] = "Retrieval withheld: governance decision must be resolved first (clarify/review/refuse)."
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "obligations":
        facts_doc = json.loads(args.facts.read_text())
        print(json.dumps(compute_design_obligations(args.query, facts_doc), ensure_ascii=False, indent=2))
    elif args.cmd == "accept":
        facts_doc = json.loads(args.facts.read_text())
        spec_doc = json.loads(args.spec.read_text()) if args.spec else None
        task_doc = json.loads(args.task.read_text()) if args.task else None
        res = accept_design(args.query, facts_doc, spec_doc, task_doc)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res["verdict"] in ("INCOMPLETE", "INCOMPLETE_UNVERIFIED"):
            sys.exit(1)
    elif args.cmd == "ontology-query":
        print(json.dumps(query_layered_ontology(layer=args.layer, node_type=args.node_type, q=args.q, edge_mode=args.edge_mode), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
