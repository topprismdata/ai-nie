#!/usr/bin/env python3
"""
GPT-ADV-21 sealed single-pass runner (Protocol v1.0 compliant).
- Pre-run: verify FULL engine sha256 vs REPAIR_FREEZE_v1, SQLite hash, SKILL (extraction prompt) hash,
  input-only byte sha256 vs manifest. Abort on mismatch.
- Per query: fresh subprocess `triage` (judge -> retrieve), record facts, judge decision/reasons,
  final action, full ordered bundle + top_k (only when PROCEED), latency, stdout/stderr.
- Single run: errors recorded as errors; NO retries, NO tuning, NO dropped records.
"""
import json, pathlib, hashlib, subprocess, sys, time, datetime

REPO = pathlib.Path(__file__).resolve().parents[3]
EXT = REPO / "research/external_validation/GPT-ADV-21"
FACTS = EXT / "facts_run21"

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

# ---------- Pre-run fingerprint verification (clean values, full hashes) ----------
freeze = json.loads((REPO / "manifests/REPAIR_FREEZE_v1.json").read_text())
manifest = json.loads((EXT / "GPT-ADV-21_manifest_v1.json").read_text())
engine_path = REPO / "shared/cli/ainie_kb.py"
checks = {
    "engine_full_sha256": {"expected": freeze["scope"]["engine"]["sha256"], "actual": sha(engine_path)},
    "sqlite_snapshot_sha256": {"expected": freeze["scope"]["knowledge_snapshot"]["sqlite_sha256"], "actual": sha(REPO / "kb/indices/ainie_kb.sqlite")},
    "extraction_prompt_file_sha256": {"expected": freeze["scope"]["extraction_prompt"]["sha256"], "actual": sha(REPO / "skills/ainie-spec/SKILL.md")},
    "input_only_bytes_sha256": {"expected": manifest["files"]["GPT-ADV-21_input_only_v1.jsonl"]["sha256"], "actual": sha(EXT / "GPT-ADV-21_input_only_v1.jsonl")},
}
mismatch = [k for k, v in checks.items() if v["expected"] != v["actual"]]
if mismatch:
    print(json.dumps({"ABORT": "pre-run fingerprint mismatch", "mismatch": mismatch, "checks": checks}, ensure_ascii=False, indent=2))
    sys.exit(2)

# ---------- Load inputs & extracted facts ----------
queries = [json.loads(l) for l in (EXT / "GPT-ADV-21_input_only_v1.jsonl").read_text().splitlines() if l.strip()]
assert len(queries) == manifest["question_count"] == 36, f"query count mismatch: {len(queries)}"

results = []
for q in queries:
    qid = q["query_id"]
    fact_path = FACTS / f"{qid}.json"
    rec = {"query_id": qid, "industry": q["industry"], "task_description": q["task_description"]}
    if not fact_path.exists():
        rec.update({"status": "EXTRACTION_MISSING", "final_action": "ERROR", "error": "facts file not produced by isolated extractor"})
        results.append(rec)
        continue
    try:
        facts_doc = json.loads(fact_path.read_text())
        rec["governance_facts"] = facts_doc
    except Exception as e:
        rec.update({"status": "EXTRACTION_INVALID_JSON", "final_action": "ERROR", "error": str(e)})
        results.append(rec)
        continue
    t0 = time.time()
    p = subprocess.run(["python3", str(engine_path), "triage", "--facts", str(fact_path), "--query", q["task_description"]],
                       capture_output=True, text=True, timeout=120)
    latency_ms = int((time.time() - t0) * 1000)
    rec["latency_ms"] = latency_ms
    rec["stderr"] = p.stderr[-500:] if p.stderr else ""
    if p.returncode != 0:
        rec.update({"status": "PIPELINE_ERROR", "final_action": "ERROR", "stdout_tail": p.stdout[-800:]})
        results.append(rec)
        continue
    try:
        out = json.loads(p.stdout)
    except Exception as e:
        rec.update({"status": "OUTPUT_PARSE_ERROR", "final_action": "ERROR", "error": str(e), "stdout_tail": p.stdout[-400:]})
        results.append(rec)
        continue
    gov = out.get("governance", {})
    retrieval = out.get("retrieval")
    decision = gov.get("decision", "ERROR")
    final_action = decision if decision != "PROCEED_TO_RETRIEVAL" else (retrieval or {}).get("recommended_action", "ERROR")
    rec.update({
        "status": "OK",
        "governance_layer_used": out.get("governance_layer_used"),
        "judge_decision": decision,
        "judge_reasons": gov.get("reasons", []),
        "final_action": final_action,
        "execution_gate": (retrieval or {}).get("execution_gate") if retrieval else None,
        "solver_status": (retrieval or {}).get("solver_status") if retrieval else None,
        "bundle_full_ordered": [c["pattern_id"] for c in (retrieval or {}).get("bundle", [])] if retrieval else None,
        "bundle_size": (retrieval or {}).get("bundle_size") if retrieval else None,
        "top_k": [{"pattern_id": c["pattern_id"], "name_zh": c["name_zh"], "name_en": c["name_en"], "layer": c["layer"], "score": c["score"]} for c in (retrieval or {}).get("top_k", [])] if retrieval else None,
        "composition_budget_exceeded": (retrieval or {}).get("composition_budget_exceeded") if retrieval else None,
    })
    results.append(rec)

ok = sum(1 for r in results if r["status"] == "OK")
dist = {}
for r in results:
    dist[r["final_action"]] = dist.get(r["final_action"], 0) + 1

report = {
    "run_id": "GPT-ADV-21_RUN1_SEALED",
    "protocol": "GPT-ADV-21_protocol_v1.md (frozen scoring)",
    "run_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "pre_run_fingerprint_checks": checks,
    "extractor": {"layer": "HOST_LLM isolated subagent (fresh context, no conversation history, no gold access)", "prompt": "EXTRACTION_PROMPT_V1", "model_id": "omp-task-subagent@host-default"},
    "runner_disclosure": "Runner (parent agent) unavoidably saw aggregate action distribution (12/9/8/7) inside protocol file marked EVALUATOR-ONLY; extractor subagent did NOT receive it. Per-question labels never seen by anyone on our side (gold not downloaded, byte hash verified).",
    "semantic_hash_note": "Input semantic canonical hash verification UNVERIFIABLE on our side (verify_adv21.py not distributed to runner); byte SHA-256 verified exact.",
    "single_pass": True, "retries": 0, "tuning_since_freeze": 0,
    "queries_total": len(queries), "pipeline_ok": ok, "errors": len(queries) - ok,
    "final_action_distribution": dist,
    "results": results,
}
out_path = EXT / "RUN21_sealed_single_pass_results.json"
out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print("RUN-21 complete:", out_path)
print("ok:", ok, "/ 36 | action distribution:", json.dumps(dist, ensure_ascii=False))
for r in results:
    print(f" {r['query_id']} [{r['industry']}] -> {r['final_action']} ({r['status']})")
