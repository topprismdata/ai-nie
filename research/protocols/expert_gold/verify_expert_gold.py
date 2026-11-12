#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""expert_gold 目录自检脚本 v2（随协议 EXPERT_GOLD_STANDARD_PROTOCOL_v0.2.md 升级）。
检查：必备文件齐备（含新增 unmapped_requirements_log.md / statistical_plan.md）；
capability_coding_sheet.csv 为 v2 十列（新增 level/unmapped_ref）、恰 41 数据行且与 kb 能力清单逐字段一致
（同步备注：GPT 第6轮八大盲区 TaxonomyV2 扩容落盘后行数以 v2 能力清单为准并重跑本脚本）；
10 份任务书（TB-01..TB-10）含规定占位符且经启发式检查无虚构数字数据。
用法：python3 verify_expert_gold.py
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CAP_JSONL = os.path.join(REPO, "kb", "capabilities", "AI-NIE_required_capabilities.jsonl")
PROTOCOL_V02 = os.path.join(HERE, "..", "EXPERT_GOLD_STANDARD_PROTOCOL_v0.2.md")

fails = []

def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        fails.append(name)

# 1) 必备文件（v0.2：协议 v0.2 + 三资产脚手架）
required = ["expert_instruction_sheet.md", "task_brief_template.md",
            "capability_coding_sheet.csv", "arbitration_record_template.md",
            "kappa_alpha_guide.md", "unmapped_requirements_log.md",
            "statistical_plan.md", "verify_expert_gold.py"]
for f in required:
    check("file:" + f, os.path.isfile(os.path.join(HERE, f)))
check("file:EXPERT_GOLD_STANDARD_PROTOCOL_v0.2.md", os.path.isfile(PROTOCOL_V02))

# 2) CSV 结构（v2 十列，跳过 # 注释行）与 kb 能力清单一致性
caps = []
with open(CAP_JSONL, encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if line:
            caps.append(json.loads(line))
with open(os.path.join(HERE, "capability_coding_sheet.csv"), encoding="utf-8", newline="") as fh:
    all_rows = [r for r in fh.read().splitlines() if r and not r.startswith("#")]
rows = list(csv.reader(all_rows))
header, data = rows[0], rows[1:]
check("csv:header_v2_10cols",
      header == ["capability_id", "name_zh", "observable_acceptance", "law_refs",
                 "expert_mentioned", "level", "coder_a", "coder_b", "arbitration", "unmapped_ref"],
      ",".join(header))
# 行数锁定当前 kb 41 项；TaxonomyV2 扩容落盘后同步本表并重跑（协议 §2.2 同步备注）
check("csv:rows_match_kb_count", len(data) == len(caps),
      "csv=%d kb=%d" % (len(data), len(caps)))
check("csv:ids_match_kb_in_order", [r[0] for r in data] == [c["capability_id"] for c in caps])
check("csv:coding_cols_empty",
      all(len(r) == 10 and r[4] == r[5] == r[6] == r[7] == r[8] == r[9] == "" for r in data))
def obs_eq(cell, kb_obs):
    # TaxonomyV2 起 observable_acceptance 为六字段结构 dict；CSV 单元格存 JSON 字符串
    if isinstance(kb_obs, dict):
        try:
            return json.loads(cell) == kb_obs
        except (json.JSONDecodeError, TypeError):
            return False
    return cell == kb_obs

mismatch = [(r[0],) for c, r in zip(caps, data)
            if r[1] != c["name_zh"] or not obs_eq(r[2], c["observable_acceptance"])
            or r[3] != ";".join(c["law_refs"])]
check("csv:content_matches_kb", not mismatch, str(mismatch[:3]))

# 3) v0.2 新增模板的关键字段/要点存在
unmapped = open(os.path.join(HERE, "unmapped_requirements_log.md"), encoding="utf-8").read()
for kw in ["expert_quote_verbatim", "gap_type", "unmapped_ratio", "URM-TB-XX-NN",
           "绝不丢弃", "proposed_capability_draft"]:
    check("unmapped_log:contains:" + kw, kw in unmapped)
plan = open(os.path.join(HERE, "statistical_plan.md"), encoding="utf-8").read()
for kw in ["ΔQ", "Gwet AC1", "0.667", "0.80", "原始一致率", "R_C",
           "独立任务", "+10pp", "−15%", "Clopper", "争议"]:
    check("statistical_plan:contains:" + kw, kw in plan)
guide = open(os.path.join(HERE, "kappa_alpha_guide.md"), encoding="utf-8").read()
for kw in ["Gwet", "分层一致性检验顺序", "逐项仲裁", "不入 Gold", "0.667"]:
    check("kappa_guide:contains:" + kw, kw in guide)

# 4) 任务书：10 份、含占位符与规定章节、无虚构数字（启发式）
tb_dir = os.path.join(HERE, "task_briefs")
tbs = sorted(f for f in os.listdir(tb_dir) if re.match(r"TB-\d{2}\.md$", f)) if os.path.isdir(tb_dir) else []
check("tbs:exactly_10_files", len(tbs) == 10, ",".join(tbs))
check("tbs:ids_TB01_to_TB10", tbs == ["TB-%02d.md" % i for i in range(1, 11)], ",".join(tbs))
for f in tbs:
    text = open(os.path.join(tb_dir, f), encoding="utf-8").read()
    ok = ("[待产品所有人提供真实需求文档/数据字典]" in text
          and "原始需求文本" in text
          and "业务上下文包" in text
          and "脱敏检查清单" in text
          and "验收访谈提纲" in text)
    check("tb:" + f + ":placeholders_and_sections", ok)
    nums = re.findall(r"\d{4,}", text)  # 粗筛：4 位以上连续数字（年份 20xx 放行）
    suspicious = [n for n in nums if not (n.startswith("20") and len(n) == 4)]
    check("tb:" + f + ":no_fake_numbers", not suspicious, ",".join(suspicious[:5]))

print()
if fails:
    print("RESULT: FAIL (%d)" % len(fails))
    sys.exit(1)
print("RESULT: ALL PASS")
