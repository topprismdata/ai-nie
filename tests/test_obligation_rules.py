#!/usr/bin/env python3
"""Validation suite for design obligation rules + context tag lexicon extension.

Pure python3 (stdlib only). Run from anywhere:
    python3 tests/test_obligation_rules.py

Checks
  1. kb/rules/design_obligation_rules.json
     - rule_id unique
     - when.decision within legal governance enum
       {PROCEED, REQUIRE_HUMAN_REVIEW, CLARIFY, ABSTAIN}
     - every obligations entry (CAP-*) exists in
       kb/capabilities/AI-NIE_required_capabilities.jsonl
     - every law_refs entry exists in
       kb/evidence/AI-NIE_empirical_ux_laws.jsonl (law_id)
  2. kb/rules/context_tag_lexicon_ext.json
     - shape: dict[str, list[str]], no empty lists, no empty/blank keywords
     - no duplicated keyword inside one tag (hard failure)
     - same keyword mapped to multiple tags => WARN (potential mutually
       exclusive tag conflict; listed, non-fatal)
     - every tag is either an existing CONTEXT_TAG_LEXICON tag in
       shared/cli/ainie_kb.py or a verbatim capability trigger_feature
     - minimum size: >= 10 tags and >= 60 keywords
  3. kb/rules/rule_evidence_map.json
     - every rule's law_ids entries exist in the empirical law base

Output: per-check detail, WARN lines, final PASS summary; on any hard failure
prints all failure details and exits 1.
"""

import ast
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

REPO = Path(__file__).resolve().parent.parent

CAPABILITIES_PATH = REPO / "kb" / "capabilities" / "AI-NIE_required_capabilities.jsonl"
LAWS_PATH = REPO / "kb" / "evidence" / "AI-NIE_empirical_ux_laws.jsonl"
RULES_PATH = REPO / "kb" / "rules" / "design_obligation_rules.json"
EXT_LEXICON_PATH = REPO / "kb" / "rules" / "context_tag_lexicon_ext.json"
EVIDENCE_MAP_PATH = REPO / "kb" / "rules" / "rule_evidence_map.json"
CLI_PATH = REPO / "shared" / "cli" / "ainie_kb.py"

# Rule-side governance decision values (see ainie_kb.py obligation matcher:
# rule "PROCEED" maps onto governance decision PROCEED_TO_RETRIEVAL).
LEGAL_DECISIONS: Set[str] = {"PROCEED", "REQUIRE_HUMAN_REVIEW", "CLARIFY", "ABSTAIN"}

MIN_EXT_TAGS = 10
MIN_EXT_KEYWORDS = 60

failures: List[str] = []
warnings: List[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                fail(f"{path.name}:{lineno}: invalid JSON line ({exc})")
    return records


def load_json(path: Path, label: str) -> Optional[Any]:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{label}: cannot load {path} ({exc})")
        return None


def load_base_lexicon() -> Dict[str, List[str]]:
    """Extract CONTEXT_TAG_LEXICON statically (ast.literal_eval, no import)."""
    try:
        tree = ast.parse(CLI_PATH.read_text(encoding="utf-8"))
    except (OSError, SyntaxError) as exc:
        fail(f"base lexicon: cannot parse {CLI_PATH} ({exc})")
        return {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "CONTEXT_TAG_LEXICON":
                    try:
                        value = ast.literal_eval(node.value)
                    except ValueError as exc:
                        fail(f"base lexicon: CONTEXT_TAG_LEXICON not literal-evaluable ({exc})")
                        return {}
                    if isinstance(value, dict):
                        return value
    fail("base lexicon: CONTEXT_TAG_LEXICON not found in ainie_kb.py")
    return {}


def check_obligation_rules(
    rules_doc: Any, cap_ids: Set[str], law_ids: Set[str]
) -> Dict[str, int]:
    """Returns stats {rules, obligations_checked, law_refs_checked}."""
    if not isinstance(rules_doc, dict) or not isinstance(rules_doc.get("rules"), list):
        fail("design_obligation_rules.json: missing top-level 'rules' list")
        return {"rules": 0, "obligations_checked": 0, "law_refs_checked": 0}

    rules = rules_doc["rules"]
    rule_id_counts: Counter = Counter()
    obl_checked = 0
    law_checked = 0

    for idx, rule in enumerate(rules):
        where = f"rules[{idx}]"
        if not isinstance(rule, dict):
            fail(f"{where}: rule is not an object")
            continue

        rule_id = rule.get("rule_id")
        if not isinstance(rule_id, str) or not rule_id:
            fail(f"{where}: missing/non-string rule_id")
            rule_id = f"<missing#{idx}>"
        rule_id_counts[rule_id] += 1

        when = rule.get("when")
        if not isinstance(when, dict):
            fail(f"{rule_id}: missing 'when' object")
        else:
            decision = when.get("decision")
            decision_in = when.get("decision_in")
            if decision is not None:
                if decision not in LEGAL_DECISIONS:
                    fail(f"{rule_id}: when.decision={decision!r} not in legal enum {sorted(LEGAL_DECISIONS)}")
            elif isinstance(decision_in, list) and decision_in:
                for d in decision_in:
                    if d not in LEGAL_DECISIONS:
                        fail(f"{rule_id}: when.decision_in contains {d!r} not in legal enum {sorted(LEGAL_DECISIONS)}")
            else:
                fail(f"{rule_id}: neither when.decision nor when.decision_in present")

        # capability refs: v1 'obligations' list OR v2 'capability' scalar + 'also' list
        cap_refs = []
        obligations = rule.get("obligations", [])
        if not isinstance(obligations, list):
            fail(f"{rule_id}: 'obligations' is not a list")
        else:
            cap_refs.extend(obligations)
        if "capability" in rule:
            if not isinstance(rule["capability"], str):
                fail(f"{rule_id}: 'capability' is not a string")
            else:
                cap_refs.append(rule["capability"])
        also = rule.get("also", [])
        if not isinstance(also, list):
            fail(f"{rule_id}: 'also' is not a list")
        else:
            cap_refs.extend(also)
        if not cap_refs:
            fail(f"{rule_id}: no capability refs (obligations/capability/also all empty)")
        for cap in cap_refs:
            obl_checked += 1
            if cap not in cap_ids:
                fail(f"{rule_id}: capability ref {cap!r} not found in capabilities jsonl")

        law_refs = rule.get("law_refs", [])
        if not isinstance(law_refs, list):
            fail(f"{rule_id}: 'law_refs' is not a list")
        else:
            for law in law_refs:
                law_checked += 1
                if law not in law_ids:
                    fail(f"{rule_id}: law_ref {law!r} not found in empirical laws jsonl")

    for rule_id, count in sorted(rule_id_counts.items()):
        if count > 1:
            fail(f"duplicate rule_id {rule_id!r} appears {count} times")

    return {
        "rules": len(rules),
        "obligations_checked": obl_checked,
        "law_refs_checked": law_checked,
    }


def check_ext_lexicon(
    ext: Any, base_tags: Set[str], trigger_features: Set[str]
) -> Dict[str, int]:
    """Returns stats {tags, keywords}."""
    if not isinstance(ext, dict):
        fail("context_tag_lexicon_ext.json: top-level value is not a dict")
        return {"tags": 0, "keywords": 0}

    keyword_owner: Dict[str, List[str]] = {}
    total_keywords = 0

    for tag, keywords in ext.items():
        if not isinstance(tag, str) or not tag:
            fail(f"lexicon ext: non-string/empty tag key {tag!r}")
            continue
        if tag not in base_tags and tag not in trigger_features:
            fail(
                f"lexicon ext: tag {tag!r} is neither an existing CONTEXT_TAG_LEXICON "
                f"tag nor a capability trigger_feature"
            )
        if not isinstance(keywords, list):
            fail(f"lexicon ext[{tag}]: value is not a list")
            continue
        if not keywords:
            fail(f"lexicon ext[{tag}]: empty keyword list")
            continue

        seen_in_tag: Set[str] = set()
        for kw in keywords:
            if not isinstance(kw, str) or not kw.strip():
                fail(f"lexicon ext[{tag}]: non-string/blank keyword {kw!r}")
                continue
            total_keywords += 1
            if kw in seen_in_tag:
                fail(f"lexicon ext[{tag}]: duplicate keyword {kw!r} within same tag")
            seen_in_tag.add(kw)
            keyword_owner.setdefault(kw, []).append(tag)

    for kw, tags in sorted(keyword_owner.items()):
        if len(tags) > 1:
            warn(
                f"lexicon ext: keyword {kw!r} mapped to multiple tags {tags} "
                f"(possible mutually exclusive tag conflict)"
            )

    if len(ext) < MIN_EXT_TAGS:
        fail(f"lexicon ext: only {len(ext)} tags, required >= {MIN_EXT_TAGS}")
    if total_keywords < MIN_EXT_KEYWORDS:
        fail(
            f"lexicon ext: only {total_keywords} keywords, required >= {MIN_EXT_KEYWORDS}"
        )

    return {"tags": len(ext), "keywords": total_keywords}


def check_rule_evidence_map(ev_map: Any, law_ids: Set[str]) -> int:
    if not isinstance(ev_map, dict):
        fail("rule_evidence_map.json: top-level value is not a dict")
        return 0
    checked = 0
    for rule_key, entry in ev_map.items():
        if not isinstance(entry, dict):
            fail(f"rule_evidence_map[{rule_key}]: entry is not an object")
            continue
        law_refs = entry.get("law_ids")
        if not isinstance(law_refs, list) or not law_refs:
            fail(f"rule_evidence_map[{rule_key}]: missing/empty 'law_ids' list")
            continue
        for law in law_refs:
            checked += 1
            if law not in law_ids:
                fail(
                    f"rule_evidence_map[{rule_key}]: law_ids entry {law!r} "
                    f"not found in empirical laws jsonl"
                )
    return checked


def main() -> int:
    print("=" * 72)
    print("AI-NIE obligation-rules validation")
    print("=" * 72)

    # ---- knowledge bases -----------------------------------------------------
    cap_records = load_jsonl(CAPABILITIES_PATH)
    cap_ids: Set[str] = set()
    trigger_features: Set[str] = set()
    for rec in cap_records:
        cap = rec.get("capability_id")
        if isinstance(cap, str):
            cap_ids.add(cap)
        for feat in rec.get("trigger_features", []) or []:
            if isinstance(feat, str):
                trigger_features.add(feat)

    law_records = load_jsonl(LAWS_PATH)
    law_ids: Set[str] = set()
    for rec in law_records:
        law = rec.get("law_id")
        if isinstance(law, str):
            law_ids.add(law)

    base_lexicon = load_base_lexicon()
    base_tags: Set[str] = set(base_lexicon.keys())

    print(f"capabilities loaded : {len(cap_ids)} CAP ids, {len(trigger_features)} trigger_features")
    print(f"empirical laws      : {len(law_ids)} law_ids")
    print(f"base lexicon tags   : {len(base_tags)}")

    # ---- check 1: design_obligation_rules.json -------------------------------
    rules_doc = load_json(RULES_PATH, "design_obligation_rules.json")
    rule_stats = check_obligation_rules(rules_doc, cap_ids, law_ids)
    print(
        f"[CHECK 1] obligation rules : {rule_stats['rules']} rules, "
        f"{rule_stats['obligations_checked']} obligation refs, "
        f"{rule_stats['law_refs_checked']} law refs -> "
        + ("OK" if not failures else "FAIL")
    )

    # ---- check 2: context_tag_lexicon_ext.json --------------------------------
    ext_doc = load_json(EXT_LEXICON_PATH, "context_tag_lexicon_ext.json")
    ext_stats = check_ext_lexicon(ext_doc, base_tags, trigger_features)
    print(
        f"[CHECK 2] ext lexicon      : {ext_stats['tags']} tags, "
        f"{ext_stats['keywords']} keywords -> "
        + ("OK" if not failures else "FAIL")
    )

    # ---- check 3: rule_evidence_map.json --------------------------------------
    ev_doc = load_json(EVIDENCE_MAP_PATH, "rule_evidence_map.json")
    if isinstance(ev_doc, dict):
        ev_stats = check_rule_evidence_map(ev_doc, law_ids)
        print(
            f"[CHECK 3] evidence map     : {len(ev_doc)} rules, "
            f"{ev_stats} law_ids refs -> " + ("OK" if not failures else "FAIL")
        )
    else:
        print("[CHECK 3] evidence map     : not loaded -> FAIL")

    # ---- warnings --------------------------------------------------------------
    for w in warnings:
        print(f"[WARN] {w}")

    # ---- summary ----------------------------------------------------------------
    print("-" * 72)
    if failures:
        print(f"FAIL: {len(failures)} hard failure(s):")
        for f_ in failures:
            print(f"  - {f_}")
        print(f"({len(warnings)} warning(s))")
        return 1

    print(
        "PASS: all checks OK — "
        f"{rule_stats['rules']} obligation rules "
        f"({rule_stats['obligations_checked']} CAP refs, "
        f"{rule_stats['law_refs_checked']} law refs) | "
        f"ext lexicon {ext_stats['tags']} tags / {ext_stats['keywords']} keywords | "
        f"evidence map {len(ev_doc) if isinstance(ev_doc, dict) else 0} rules | "
        f"{len(warnings)} warning(s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
