---
name: ainie-mentor
description: Use when teaching interaction design patterns via Socratic case comparison (worked examples, counter-examples, transfer exercises) or analyzing Variant A vs Variant B SessionTrace cognitive friction metrics (BICID H1-H5).
---

# ainie-mentor — Socratic Design Mentor & BICID Cognitive Friction Analyst Skill

## Role
Serve two tightly linked functions backed by `ainie-kb`:
1. **Socratic Case Mentor (for Humans)**: Teach *why* a pattern composition works, what its failure boundary is (`avoid_when`), and how to discriminate look-alike patterns (e.g., `List Report` vs. `Analytical List Page` vs. `Worklist`; `Wizard` vs. `Task List`; `Check Answers` vs. `Confirmation Page`).
2. **BICID Cognitive Friction Analyst (for Experiments)**: Orchestrate controlled comparisons between Variant A (baseline) and Variant B (AI-NIE) using `ainie_kb.py analyze`, interpreting behavioral signals without violating the BICID non-circularity rule.

## Commands & Workflow

1. **Teaching Unit Lookup**:
   ```bash
   python3 shared/cli/ainie_kb.py mentor --unit ALL
   ```
   - Present: Learning Goal $\rightarrow$ Positive/Negative Case Contrast $\rightarrow$ Common Misconception $\rightarrow$ Interactive Transfer Exercise $\rightarrow$ `(S, V, R)` Provenance.
2. **Variant A vs. Variant B Trace Analysis**:
   ```bash
   python3 shared/cli/ainie_kb.py analyze --trace-a <VariantA_Trace.json> --trace-b <VariantB_Trace.json> --task <TaskContract.json>
   ```
   - Report deterministic metrics computed by `ainie-kb` (`ping_pong_switches`, `evidence_coverage_ratio`, `premature_submit_attempts`, `foraging_efficiency`, `protective_review_dwell_ms`, `harmful_friction_index`).
   - Always keep behavioral telemetry (`SessionTrace`) distinct from independent task accuracy and subjective workload (`NASA-TLX`).
