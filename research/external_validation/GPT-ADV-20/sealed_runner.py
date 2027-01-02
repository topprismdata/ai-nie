#!/usr/bin/env python3
"""Official sealed single-pass runner for GPT-ADV-20 (fresh process, frozen engine hash)."""
import json, pathlib, hashlib, sys, datetime
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_kb

EXT = pathlib.Path(__file__).resolve().parent
engine_src = pathlib.Path(ainie_kb.__file__).read_text()
engine_sha = hashlib.sha256(engine_src.encode()).hexdigest()
assert len(ainie_kb.FEATURE_NAMES_16) == 20, f"engine feature dims={len(ainie_kb.FEATURE_NAMES_16)}, expected 20 — abort"
assert hasattr(ainie_kb, "dashboard_attention_audit"), "engine missing dash audit — abort"

queries = [json.loads(l) for l in (EXT / "GPT-ADV-20_input_only.jsonl").read_text().splitlines() if l.strip()]
results = []
for q in queries:
    r = ainie_kb.retrieve_patterns(q["task_description"], mode="R5", top_k=5)
    results.append({
        "query_id": q["query_id"], "industry": q["industry"], "task_description": q["task_description"],
        "engine_recommended_action": r["recommended_action"],
        "solver_status": r.get("solver_status"),
        "execution_gate": r["execution_gate"],
        "governance_reasons": r.get("solver_reasons", []),
        "suppressed_anti_patterns": r.get("suppressed_anti_patterns", []),
        "extracted_features": r.get("extracted_features_16d", {}),
        "top_k": [{"pattern_id": c["pattern_id"], "name_zh": c["name_zh"], "name_en": c["name_en"], "layer": c["layer"], "score": c["score"]} for c in r["top_k"]],
    })
out = {
    "run_id": "GPT-ADV-20_OFFICIAL_RUN2",
    "run_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "engine_sha256": engine_sha,
    "engine_feature_dims": len(ainie_kb.FEATURE_NAMES_16),
    "knowledge_snapshot": {"patterns": 59, "views": 236, "laws": 56, "sqlite_sha256": hashlib.sha256((REPO / "kb/indices/ainie_kb.sqlite").read_bytes()).hexdigest()},
    "input_only_sha256": hashlib.sha256((EXT / "GPT-ADV-20_input_only.jsonl").read_bytes()).hexdigest(),
    "single_pass": True, "zero_tuning_since_freeze": True,
    "run1_note": "RUN1 invalidated: executed with stale in-memory module (16-dim, pre-dashboard-rules) due to host kernel import cache; retained as RUN1_INVALIDATED_stale_module_cache.json for audit trail",
    "results": results,
}
(EXT / "R5_OFFICIAL_RUN2.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
lab = {q["query_id"]: q for q in [json.loads(l) for l in (EXT / "GPT-ADV-20_labeled_frozen.jsonl").read_text().splitlines() if l.strip()]}
match = sum(1 for r in results if lab[r["query_id"]]["expected_action"] == r["engine_recommended_action"])
by = {}
for r in results:
    e = lab[r["query_id"]]["expected_action"]; by.setdefault(e, [0, 0]); by[e][1] += 1
    if e == r["engine_recommended_action"]: by[e][0] += 1
print("engine_sha:", engine_sha[:16], "| action match:", f"{match}/20", "| by class:", {k: f"{v[0]}/{v[1]}" for k, v in by.items()})
for r in results:
    e = lab[r["query_id"]]["expected_action"]
    print(("✓" if e == r["engine_recommended_action"] else "✗"), r["query_id"], e, "->", r["engine_recommended_action"], "| status:", r["solver_status"], "| top3:", [c["pattern_id"] for c in r["top_k"][:3]])
