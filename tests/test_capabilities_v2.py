#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contract tests for kb/capabilities/AI-NIE_required_capabilities_v2.jsonl
(RC1.6 GPT-R6 remediation slice: TaxonomyV2). Pure python3, stdlib only.

Checks:
  1. line/record count >= 55
  2. capability_id unique and superset of the original 41 IDs
  3. every record: six observable_acceptance fields present and non-empty
  4. validation_scope within enum
  5. law_refs all exist in laws file, or equal ENGINEERING_DERIVED
  6. trigger_features non-empty
  7. (when v1 present) original fields unchanged + legacy_note == v1 observable_acceptance
  8. new capabilities cover all 8 GPT blind spots
Exit 0 + PASS summary on success; exit 1 on any failure.
"""
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
V2_PATH = REPO_ROOT / "kb" / "capabilities" / "AI-NIE_required_capabilities_v2.jsonl"
V1_PATH = REPO_ROOT / "kb" / "capabilities" / "AI-NIE_required_capabilities_v1.archive.jsonl"
LAWS_PATH = REPO_ROOT / "kb" / "evidence" / "AI-NIE_empirical_ux_laws.jsonl"

MIN_RECORDS = 55
ENGINEERING_DERIVED = "ENGINEERING_DERIVED"
SIX_FIELDS = (
    "precondition",
    "test_action",
    "expected_observation",
    "negative_test",
    "evidence_type",
    "validation_scope",
)
VALID_SCOPES = {"STATIC_SPEC", "RUNTIME_UI", "BACKEND_INTEGRATION", "HUMAN_OUTCOME"}
PRESERVED_FIELDS = ("name_zh", "name_en", "domain", "trigger_features")  # law_refs curated separately: append-only (see check 7b)
REQUIRED_BLIND_SPOTS = {
    "数据语义与时效",
    "多用户并发",
    "多租户权限范围",
    "异步分布式",
    "搜索工作台",
    "任务流转协作",
    "可访问性与本地化",
    "人机协作",
}

ORIGINAL_IDS = [
    "CAP-EVL-001", "CAP-EVL-002", "CAP-EVL-003", "CAP-EVL-004",
    "CAP-STP-001", "CAP-STP-002", "CAP-STP-003",
    "CAP-OFF-001", "CAP-OFF-002", "CAP-OFF-003",
    "CAP-ACB-001", "CAP-ACB-002", "CAP-ACB-003", "CAP-ACB-004",
    "CAP-EXS-001", "CAP-EXS-002", "CAP-EXS-003", "CAP-EXS-004", "CAP-EXS-005", "CAP-EXS-006",
    "CAP-APE-001", "CAP-APE-002", "CAP-APE-003",
    "CAP-ALA-001", "CAP-ALA-002", "CAP-ALA-003",
    "CAP-VRC-001", "CAP-VRC-002",
    "CAP-SCH-001", "CAP-SCH-002",
    "CAP-SAL-001", "CAP-SAL-002",
    "CAP-AUD-001",
    "CAP-CTX-001", "CAP-CTX-002", "CAP-CTX-003",
    "CAP-HAI-001", "CAP-HAI-002", "CAP-HAI-003",
    "CAP-FRM-001", "CAP-FRM-002",
]

failures = []
counts = {}


def fail(msg):
    failures.append(msg)


def group(name, n):
    counts[name] = counts.get(name, 0) + n


def nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""


def load_jsonl(path):
    records = []
    if not path.exists():
        fail(f"file missing: {path}")
        return records
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                fail(f"{path.name}:{lineno} invalid JSON: {e}")
    return records


def main():
    v2 = load_jsonl(V2_PATH)
    laws = load_jsonl(LAWS_PATH)
    law_ids = {r.get("law_id") for r in laws if isinstance(r, dict)}

    # 1. record count
    if len(v2) >= MIN_RECORDS:
        group("record_count", 1)
    else:
        fail(f"record count {len(v2)} < {MIN_RECORDS}")

    # 2. unique ids, superset of originals
    ids = [r.get("capability_id") for r in v2 if isinstance(r, dict)]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        fail(f"duplicate capability_id: {dupes}")
    else:
        group("unique_ids", 1)
    missing_originals = [i for i in ORIGINAL_IDS if i not in ids]
    if missing_originals:
        fail(f"missing original capability_id: {missing_originals}")
    else:
        group("all_original_ids_present", 1)

    v1_by_id = {}
    if V1_PATH.exists():
        v1_by_id = {r["capability_id"]: r for r in load_jsonl(V1_PATH) if isinstance(r, dict)}

    # per-record checks
    new_blind_spots = set()
    for idx, r in enumerate(v2, 1):
        cid = r.get("capability_id", f"<line {idx}>")

        # 3. six structured acceptance fields
        oa = r.get("observable_acceptance")
        if not isinstance(oa, dict):
            fail(f"{cid}: observable_acceptance is not a structured object")
            continue
        bad = [k for k in SIX_FIELDS if k not in oa]
        if bad:
            fail(f"{cid}: missing fields {bad}")
            continue
        empty = [k for k in SIX_FIELDS if not nonempty_str(oa[k])]
        if empty:
            fail(f"{cid}: empty fields {empty}")
            continue
        group("six_fields_ok", 1)

        # 4. validation_scope enum
        if oa["validation_scope"] in VALID_SCOPES:
            group("validation_scope_ok", 1)
        else:
            fail(f"{cid}: invalid validation_scope {oa['validation_scope']!r}")

        # 5. law_refs legality
        lr = r.get("law_refs")
        if not isinstance(lr, list) or not lr:
            fail(f"{cid}: law_refs missing or empty")
        else:
            bad_refs = [
                x for x in lr
                if not (isinstance(x, str) and (x == ENGINEERING_DERIVED or x in law_ids))
            ]
            if bad_refs:
                fail(f"{cid}: law_refs not in laws file and not ENGINEERING_DERIVED: {bad_refs}")
            else:
                group("law_refs_ok", 1)

        # 6. trigger_features non-empty
        tf = r.get("trigger_features")
        if isinstance(tf, list) and tf and all(nonempty_str(x) for x in tf):
            group("trigger_features_ok", 1)
        else:
            fail(f"{cid}: trigger_features missing or empty")

        # 7. v1 preservation + legacy_note
        if cid in v1_by_id:
            v1 = v1_by_id[cid]
            for fld in PRESERVED_FIELDS:
                if r.get(fld) != v1.get(fld):
                    fail(f"{cid}: preserved field {fld} changed vs v1")
            # 7b. law_refs append-only: v1 refs must remain a subset (curation may ADD corroborating citations, never remove)
            v1_refs = set(v1.get("law_refs") or [])
            v2_refs = set(r.get("law_refs") or [])
            if not v1_refs.issubset(v2_refs):
                fail(f"{cid}: law_refs removal detected vs v1: {sorted(v1_refs - v2_refs)}")
            if r.get("legacy_note") != v1.get("observable_acceptance"):
                fail(f"{cid}: legacy_note != v1 observable_acceptance text")
            if not failures or not any(f.startswith(f"{cid}:") for f in failures):
                group("v1_preserved", 1)
        elif cid not in ids or cid not in ORIGINAL_IDS:
            # genuinely new capability: track blind-spot coverage
            new_blind_spots.add(r.get("gpt_blind_spot", ""))

    # 8. blind-spot coverage by new items
    covered = REQUIRED_BLIND_SPOTS & new_blind_spots
    uncovered = REQUIRED_BLIND_SPOTS - covered
    if not uncovered:
        group("blind_spots_covered", 1)
    else:
        fail(f"new capabilities missing blind spots: {sorted(uncovered)}")

    n_new = len([i for i in ids if i not in ORIGINAL_IDS])
    if failures:
        print(f"FAIL: {len(failures)} problem(s) in {V2_PATH.name}")
        for m in failures:
            print(f"  - {m}")
        sys.exit(1)

    print(f"PASS: {V2_PATH.name}")
    print(f"  records={len(v2)} (>= {MIN_RECORDS}); original preserved={min(len(v1_by_id), len(ORIGINAL_IDS))}; new={n_new}")
    print(f"  unique ids; all {len(ORIGINAL_IDS)} original ids present")
    print(f"  six-field acceptance complete: {counts.get('six_fields_ok', 0)}/{len(v2)}")
    print(f"  validation_scope enum legal: {counts.get('validation_scope_ok', 0)}/{len(v2)}")
    print(f"  law_refs legal (laws file or ENGINEERING_DERIVED): {counts.get('law_refs_ok', 0)}/{len(v2)}")
    print(f"  trigger_features non-empty: {counts.get('trigger_features_ok', 0)}/{len(v2)}")
    print(f"  v1 fields unchanged + legacy_note kept: {counts.get('v1_preserved', 0)}/{len(v1_by_id)}")
    print(f"  8 GPT blind spots covered by new items: {len(covered)}/8 {sorted(covered)}")
    print("PASS: all checks passed")
    sys.exit(0)


if __name__ == "__main__":
    main()
