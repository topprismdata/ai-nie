#!/usr/bin/env python3
"""C_accepted ledger tooling (B-route pilot accounting).

Protocol: research/pilot/BE_OBSERVATION_KIT.md §3.
Discipline enforced here (each rule exists because of a real project incident):
  * read the column contract BEFORE writing; verify AFTER writing (two table-truncation
    incidents happened when a writer assumed the header)
  * a savings claim is REFUSED unless a baseline arm is present for the same task
  * n<5 or single-actor runs are labelled CASE_STUDY, never an experiment
  * severe_omission must carry the stage where it was found (later = more expensive)

Usage:
  python3 shared/cli/ainie_pilot_ledger.py summary
  python3 shared/cli/ainie_pilot_ledger.py add --entry-id BE-017 --task-id T-X \
      --arm D_owner --stage 生成/实现 --actor owner --minutes 40 --tool-calls 0 \
      --rework NO --severe-omission NONE --accepted PENDING --notes "人工基线"
  python3 shared/cli/ainie_pilot_ledger.py check
"""
from __future__ import annotations
import argparse, csv, json, pathlib, sys
from collections import defaultdict

REPO = pathlib.Path(__file__).resolve().parents[2]
LEDGER = REPO / "research/pilot/c_accepted_ledger.csv"

COLUMNS = ["entry_id", "date", "task_id", "arm", "stage", "actor", "minutes",
           "tool_calls", "rework_flag", "severe_omission", "accepted", "notes"]
ARMS = {"A_generic_llm", "B_llm_plus_designsystem", "C_full_ainie", "D_human_baseline", "D_owner"}
STAGES = {"需求澄清", "规范/spec", "生成/实现", "验收/测试", "返工", "评审会议", "维护"}
ACCEPTED = {"YES", "YES_WITH_REWORK", "NO", "PENDING"}
BASELINE_ARMS = {"D_human_baseline", "D_owner"}


def load() -> list[dict]:
    if not LEDGER.exists():
        raise SystemExit(f"ledger missing: {LEDGER}")
    with LEDGER.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise SystemExit(f"column contract violated: {reader.fieldnames} != {COLUMNS}")
        rows = list(reader)
    for r in rows:
        if r["arm"] not in ARMS:
            raise SystemExit(f"{r['entry_id']}: unknown arm {r['arm']}")
        if r["stage"] not in STAGES:
            raise SystemExit(f"{r['entry_id']}: unknown stage {r['stage']}")
        if r["accepted"] not in ACCEPTED:
            raise SystemExit(f"{r['entry_id']}: unknown accepted {r['accepted']}")
        int(r["minutes"]); int(r["tool_calls"])
    return rows


def append(entry: dict) -> None:
    rows = load()                      # read contract first
    if any(r["entry_id"] == entry["entry_id"] for r in rows):
        raise SystemExit(f"duplicate entry_id {entry['entry_id']}")
    rows.append(entry)
    with LEDGER.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader(); w.writerows(rows)
    back = load()                      # read back after write
    assert len(back) == len(rows), "read-back row count mismatch"
    assert back[-1]["entry_id"] == entry["entry_id"]
    print(json.dumps({"appended": entry["entry_id"], "total_entries": len(back)}, ensure_ascii=False))


def summarize() -> dict:
    rows = load()
    tasks = defaultdict(lambda: {"minutes": 0, "tool_calls": 0, "entries": 0, "rework_entries": 0,
                                 "arms": set(), "actors": set(), "stages": defaultdict(int),
                                 "accepted": [], "severe_omissions": []})
    for r in rows:
        t = tasks[r["task_id"]]
        t["minutes"] += int(r["minutes"]); t["tool_calls"] += int(r["tool_calls"])
        t["entries"] += 1
        t["rework_entries"] += 1 if r["rework_flag"] == "YES" else 0
        t["arms"].add(r["arm"]); t["actors"].add(r["actor"])
        t["stages"][r["stage"]] += int(r["minutes"])
        if r["accepted"] in ("YES", "YES_WITH_REWORK"):
            t["accepted"].append(r["entry_id"])
        if r["severe_omission"] != "NONE":
            t["severe_omissions"].append({"entry": r["entry_id"], "stage": r["stage"],
                                          "omission": r["severe_omission"]})
    out = {}
    for tid, t in tasks.items():
        has_baseline = bool(t["arms"] & BASELINE_ARMS)
        gov = t["stages"].get("规范/spec", 0) + t["stages"].get("评审会议", 0)
        out[tid] = {
            "minutes": t["minutes"], "tool_calls": t["tool_calls"], "entries": t["entries"],
            "rework_entries": t["rework_entries"],
            "rework_minutes": t["stages"].get("返工", 0),
            "governance_minutes": gov,
            "governance_share_pct": round(gov / t["minutes"] * 100, 1) if t["minutes"] else 0,
            "stage_minutes": dict(t["stages"]),
            "arms": sorted(t["arms"]), "actors": sorted(t["actors"]),
            "accepted_entries": t["accepted"],
            "severe_omissions": t["severe_omissions"],
            "baseline_present": has_baseline,
            "savings_claim_permitted": has_baseline,
            "evidence_class": "CASE_STUDY" if t["entries"] < 5 or len(t["actors"]) < 2 else "CANDIDATE_FOR_REVIEW",
        }
    return {"ledger": str(LEDGER), "total_entries": len(rows), "tasks": out,
            "discipline": "savings claims require a D_human_baseline/D_owner arm for the same task; n<5 or single-actor = CASE_STUDY, never an experiment"}


def check() -> dict:
    rows = load()
    problems = []
    seen = set()
    for r in rows:
        if r["entry_id"] in seen:
            problems.append({"entry": r["entry_id"], "issue": "DUPLICATE_ID"})
        seen.add(r["entry_id"])
        if int(r["minutes"]) <= 0:
            problems.append({"entry": r["entry_id"], "issue": "NONPOSITIVE_MINUTES"})
        if r["severe_omission"] != "NONE" and not r["stage"]:
            problems.append({"entry": r["entry_id"], "issue": "OMISSION_WITHOUT_STAGE"})
    s = summarize()
    no_baseline = [tid for tid, t in s["tasks"].items() if not t["baseline_present"]]
    return {"verdict": "CLEAN" if not problems else "PROBLEMS", "problems": problems,
            "tasks_without_baseline": no_baseline,
            "savings_claim_status": "REFUSED_FOR_ALL_TASKS" if len(no_baseline) == len(s["tasks"])
                                    else f"REFUSED_FOR: {no_baseline}",
            "note": "protocol §3: without a registered human baseline, no savings claim is permitted"}


def main():
    ap = argparse.ArgumentParser(description="C_accepted pilot ledger")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("summary"); sub.add_parser("check")
    a = sub.add_parser("add")
    for k in ("entry-id", "task-id", "arm", "stage", "actor", "minutes", "tool-calls",
              "rework", "severe-omission", "accepted", "notes"):
        a.add_argument(f"--{k}", required=True)
    a.add_argument("--date", required=False)
    args = ap.parse_args()
    if args.cmd == "summary":
        print(json.dumps(summarize(), ensure_ascii=False, indent=2))
    elif args.cmd == "check":
        print(json.dumps(check(), ensure_ascii=False, indent=2))
    else:
        import datetime
        append({"entry_id": args.entry_id, "date": args.date or datetime.date.today().isoformat(),
                "task_id": args.task_id, "arm": args.arm, "stage": args.stage, "actor": args.actor,
                "minutes": args.minutes, "tool_calls": args.tool_calls, "rework_flag": args.rework,
                "severe_omission": args.severe_omission, "accepted": args.accepted, "notes": args.notes})


if __name__ == "__main__":
    main()
