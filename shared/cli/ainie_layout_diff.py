#!/usr/bin/env python3
"""
ainie_layout_diff.py — Domain-neutral Layout Architecture & Attention-Shift Diff Engine (PR-1b).

Boundaries vs existing ainie_kb.py commands:
  - ainie_kb.py analyze    : SessionTrace A/B behavioral trace comparison.
  - ainie_kb.py dash-audit : Single-page dashboard heuristic proxy scorecard.
  - ainie_layout_diff.py   : Page-level Before/After LayoutSnapshot diff with strict
                             evidence-tier separation (TIER_1A / TIER_1B / TIER_2 / TIER_3).

Dependencies:
  - diff     : Python stdlib only (no numpy, no ainie_kb import).
  - validate : Requires `jsonschema` (Draft 2020-12), consistent with ainie_kb.py.

`render-html` and `layout_snapshot_probe_src.js` land separately in PR-1c.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import os
import pathlib
import re
import sys
import tempfile
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO / "shared" / "schemas"
SNAPSHOT_SCHEMA_PATH = SCHEMA_DIR / "LayoutSnapshot.schema.json"
DIFF_SCHEMA_PATH = SCHEMA_DIR / "LayoutDiffReport.schema.json"

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_BAD_URL_RE = re.compile(r"(?:^(?:javascript|data|vbscript|file):|://[^/?#]*@|(?:token|secret|passwd|password|jwt|access_token)=)", re.IGNORECASE)
_ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
_VALID_ANCHOR_SOURCES = ("AOI_MAP_JSON", "DATA_ATTR", "NONE")
_VALID_SOURCE_KINDS = ("LIVE_URL", "LOCAL_HTML", "SCREENSHOT_ONLY")

TIER_1A_POLARITY: dict[str, str] = {
    "overflow_x": "lower",
    "sticky_bar_height_px": "lower",
    "sticky_overlap_count": "lower",
    "contrast_violations": "lower",
    "focus_visible_gaps": "lower",
    "false_empty_count": "lower",
    "iframe_depth": "lower",
    "canvas_count": "neutral",
    "svg_count": "neutral",
}

TIER_1B_POLARITY: dict[str, str] = {
    "primary_kpi_y_px": "lower",
    "scroll_to_primary_px": "lower",
    "cross_view_distance_px": "lower",
    "distractor_nav_count": "lower",
    "primary_views_in_fold": "higher",
}

DEFAULT_GEOMETRY_TOLERANCE_PX = 2.0


def _reject_json_constant(val: str) -> Any:
    raise ValueError(f"Non-standard JSON constant rejected: {val!r}")


def _is_real_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def _non_empty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _safe_inline_json(obj: Any) -> str:
    """Escape JSON for safe embedding inside HTML <script> tags (stdlib-only)."""
    s = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    return (
        s.replace("</", "<\\/")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _check_non_finite(obj: Any, path: str = "$") -> list[str]:
    errs: list[str] = []
    if isinstance(obj, float) and not math.isfinite(obj):
        errs.append(f"{path}: non-finite float ({obj!r}) is not valid JSON")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            errs.extend(_check_non_finite(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            errs.extend(_check_non_finite(v, f"{path}[{idx}]"))
    return errs


def _validate_safe_rel_path(val: Any, field_label: str) -> list[str]:
    if not isinstance(val, str):
        return [f"{field_label}: must be a string path"]
    if not val or val != val.strip() or not val.strip():
        return [f"{field_label}: must be a non-empty relative path without leading/trailing whitespace"]
    if "\x00" in val or "\\" in val or "?" in val or "#" in val:
        return [f"{field_label}: disallowed character in relative path {val!r}"]
    if val.startswith("/") or _SCHEME_RE.match(val) or _DRIVE_RE.match(val):
        return [f"{field_label}: must be a relative path (no leading /, scheme, or drive): {val!r}"]
    p = pathlib.PurePosixPath(val)
    if p.is_absolute() or ".." in p.parts:
        return [f"{field_label}: path traversal or absolute path rejected: {val!r}"]
    return []


def _direction(before: Any, after: Any, polarity: str, *, expect_bool: bool = False) -> tuple[float | None, str]:
    if before is None or after is None:
        return None, "NOT_APPLICABLE"
    if expect_bool:
        if not (isinstance(before, bool) and isinstance(after, bool)):
            raise ValueError(f"Expected boolean values, got {before!r} and {after!r}")
        b, a = (1.0 if before else 0.0), (1.0 if after else 0.0)
    else:
        if not (_is_real_number(before) and _is_real_number(after)):
            raise ValueError(f"Expected finite numeric values (not bool/NaN/Inf), got {before!r} and {after!r}")
        b, a = float(before), float(after)
    delta = round(a - b, 2)
    if delta == 0:
        return 0.0, "UNCHANGED"
    if polarity == "neutral":
        return delta, "NEUTRAL"
    if polarity == "lower":
        return delta, ("IMPROVED" if delta < 0 else "REGRESSED")
    return delta, ("IMPROVED" if delta > 0 else "REGRESSED")


def _check_geometry_budget(side: str, snap: dict[str, Any]) -> dict[str, Any]:
    gb = snap.get("geometry_budget")
    if not gb:
        return {
            "side": side,
            "status": "NOT_APPLICABLE",
            "expected_inner_w": None,
            "sum_px": None,
            "tolerance_px": DEFAULT_GEOMETRY_TOLERANCE_PX,
            "diff_px": None,
        }
    if not isinstance(gb, dict):
        raise ValueError(f"{side}: geometry_budget must be an object")
    expected_raw = gb.get("expected_inner_w")
    if not _is_real_number(expected_raw) or float(expected_raw) <= 0:
        raise ValueError(f"{side}: geometry_budget.expected_inner_w must be a finite positive number")
    tol_raw = gb.get("tolerance_px", DEFAULT_GEOMETRY_TOLERANCE_PX)
    if not _is_real_number(tol_raw) or float(tol_raw) < 0 or float(tol_raw) > 10:
        raise ValueError(f"{side}: geometry_budget.tolerance_px must be a finite number in [0, 10]")
    segs = gb.get("segments")
    if not isinstance(segs, list) or not segs:
        raise ValueError(f"{side}: geometry_budget.segments must be a non-empty list")
    total = 0.0
    for idx, seg in enumerate(segs):
        if not isinstance(seg, dict) or not _non_empty_str(seg.get("name")):
            raise ValueError(f"{side}: geometry_budget.segments[{idx}] must have non-empty name")
        px = seg.get("px")
        if not _is_real_number(px) or float(px) < 0:
            raise ValueError(f"{side}: geometry_budget.segments[{idx}].px must be a finite non-negative number")
        total += float(px)
    expected = float(expected_raw)
    tol = float(tol_raw)
    sum_px = round(total, 2)
    diff_px = round(sum_px - expected, 2)
    return {
        "side": side,
        "status": "PASS" if abs(diff_px) <= tol else "FAIL",
        "expected_inner_w": expected,
        "sum_px": sum_px,
        "tolerance_px": tol,
        "diff_px": diff_px,
    }


def _check_snapshot_semantic_invariants(snap: Any, label: str) -> list[str]:
    if not isinstance(snap, dict):
        return [f"{label}: snapshot must be a JSON object"]
    errors: list[str] = _check_non_finite(snap, label)
    sid = snap.get("snapshot_id", "")
    if not isinstance(sid, str) or not _SAFE_ID_RE.fullmatch(sid):
        errors.append(f"{label}: invalid snapshot_id {sid!r}")
    if not isinstance(snap.get("share_safe"), bool):
        errors.append(f"{label}: share_safe must be a boolean (got {snap.get('share_safe')!r})")
    ts = snap.get("captured_at_utc")
    if not isinstance(ts, str) or not _ISO_UTC_RE.fullmatch(ts):
        errors.append(f"{label}: captured_at_utc must be ISO-8601 UTC (YYYY-MM-DDTHH:MM:SSZ)")
    surl = snap.get("sanitized_url")
    if not _non_empty_str(surl) or _BAD_URL_RE.search(str(surl)):
        errors.append(f"{label}: sanitized_url failed redaction/safety check: {surl!r}")
    src_kind = snap.get("source_kind")
    if src_kind not in _VALID_SOURCE_KINDS:
        errors.append(f"{label}: invalid source_kind {src_kind!r}")
    t1a = snap.get("tier_1a_zero_contract")
    if src_kind == "SCREENSHOT_ONLY" and t1a is not None:
        errors.append(f"{label}: SCREENSHOT_ONLY snapshot must not fabricate tier_1a_zero_contract metrics (must be null)")
    if src_kind in ("LIVE_URL", "LOCAL_HTML"):
        if not isinstance(t1a, dict):
            errors.append(f"{label}: {src_kind} snapshot must provide tier_1a_zero_contract object (or use SCREENSHOT_ONLY)")
        else:
            for metric in TIER_1A_POLARITY:
                if metric not in t1a or t1a[metric] is None:
                    continue
                if metric == "overflow_x":
                    if not isinstance(t1a[metric], bool):
                        errors.append(f"{label}: tier_1a.overflow_x must be boolean")
                elif not _is_real_number(t1a[metric]) or float(t1a[metric]) < 0:
                    errors.append(f"{label}: tier_1a.{metric} must be a finite non-negative number")
    t1b = snap.get("tier_1b_anchored_dom")
    if not isinstance(t1b, dict):
        errors.append(f"{label}: tier_1b_anchored_dom must be an object")
    else:
        src = t1b.get("anchor_source")
        if src not in _VALID_ANCHOR_SOURCES:
            errors.append(f"{label}: tier_1b_anchored_dom.anchor_source must be one of {_VALID_ANCHOR_SOURCES}")
        metrics = t1b.get("metrics")
        if not isinstance(metrics, dict):
            errors.append(f"{label}: tier_1b_anchored_dom.metrics must be an object")
        else:
            for k, v in metrics.items():
                if v is None:
                    continue
                if src == "NONE":
                    errors.append(f"{label}: tier_1b metric {k!r} must be null when anchor_source is NONE (no guessed anchors)")
                elif not _is_real_number(v) or float(v) < 0:
                    errors.append(f"{label}: tier_1b metric {k!r} must be a finite non-negative number")
    aois = snap.get("aois")
    if not isinstance(aois, list):
        errors.append(f"{label}: aois must be a list")
    else:
        seen_aois: set[str] = set()
        for idx, aoi in enumerate(aois):
            if not isinstance(aoi, dict):
                errors.append(f"{label}: aois[{idx}] must be an object")
                continue
            aid = aoi.get("aoi_id")
            if not isinstance(aid, str) or not _SAFE_ID_RE.fullmatch(aid):
                errors.append(f"{label}: aois[{idx}].aoi_id invalid: {aid!r}")
            elif aid in seen_aois:
                errors.append(f"{label}: duplicate aoi_id {aid!r}")
            else:
                seen_aois.add(aid)
            bbox = aoi.get("bbox")
            if isinstance(bbox, dict):
                for bk in ("x", "y", "w", "h"):
                    bv = bbox.get(bk)
                    if not _is_real_number(bv):
                        errors.append(f"{label}: aois[{idx}].bbox.{bk} must be a finite number")
                    elif bk in ("w", "h") and float(bv) < 0:
                        errors.append(f"{label}: aois[{idx}].bbox.{bk} must be non-negative")
    for idx, frame in enumerate(snap.get("inaccessible_frames") or []):
        if not isinstance(frame, dict) or frame.get("status") != "CROSS_ORIGIN_UNREACHABLE":
            errors.append(f"{label}: inaccessible_frames[{idx}].status must be CROSS_ORIGIN_UNREACHABLE")
    shot = snap.get("screenshot_ref")
    if shot is not None:
        errors.extend(_validate_safe_rel_path(shot, f"{label}.screenshot_ref"))
    sal = snap.get("saliency_ref")
    if sal is not None:
        if not isinstance(sal, dict):
            errors.append(f"{label}: saliency_ref must be an object or null")
        else:
            if sal.get("tier") != "TIER_2_MODEL_SALIENCY":
                errors.append(f"{label}: saliency_ref.tier must be TIER_2_MODEL_SALIENCY")
            errors.extend(_validate_safe_rel_path(sal.get("artifact_path"), f"{label}.saliency_ref.artifact_path"))
            auc = sal.get("benchmark_auc")
            if auc is not None and (not _is_real_number(auc) or not (0.0 <= float(auc) <= 1.0)):
                errors.append(f"{label}: saliency_ref.benchmark_auc must be a finite number in [0, 1]")
    return errors


def _validate_with_jsonschema(doc: Any, schema_path: pathlib.Path) -> list[str]:
    try:
        import jsonschema  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "jsonschema is required for `validate`. Install it with `pip install jsonschema`."
        ) from exc
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return [f"{list(e.absolute_path)}: {e.message}" for e in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))]


def validate_snapshot(snap: Any, label: str = "snapshot") -> list[str]:
    errors = _check_non_finite(snap, label)
    errors.extend(_validate_with_jsonschema(snap, SNAPSHOT_SCHEMA_PATH))
    errors.extend(_check_snapshot_semantic_invariants(snap, label))
    # Deduplicate preserving order
    return list(dict.fromkeys(errors))


def validate_diff_report(report: Any) -> list[str]:
    if not isinstance(report, dict):
        return ["report: must be a JSON object"]
    errors = _check_non_finite(report, "report")
    errors.extend(_validate_with_jsonschema(report, DIFF_SCHEMA_PATH))
    for field in ("before_snapshot_ref", "after_snapshot_ref"):
        val = report.get(field)
        if val is not None:
            errors.extend(_validate_safe_rel_path(val, f"report.{field}"))
    for row in report.get("tier_1a_deltas") or []:
        if not isinstance(row, dict):
            continue
        if row.get("tier") != "TIER_1A_ZERO_CONTRACT":
            errors.append(f"tier_1a_deltas row {row.get('metric')!r} has wrong tier {row.get('tier')!r}")
        if row.get("status") == "NOT_APPLICABLE" and row.get("delta") is not None:
            errors.append(f"tier_1a_deltas row {row.get('metric')!r}: NOT_APPLICABLE must have delta=null")
    for row in report.get("tier_1b_deltas") or []:
        if not isinstance(row, dict):
            continue
        if row.get("tier") != "TIER_1B_ANCHORED_DOM":
            errors.append(f"tier_1b_deltas row {row.get('metric')!r} has wrong tier {row.get('tier')!r}")
        if row.get("status") == "NOT_APPLICABLE" and row.get("delta") is not None:
            errors.append(f"tier_1b_deltas row {row.get('metric')!r}: NOT_APPLICABLE must have delta=null")
    seen_anns: set[str] = set()
    for ann in report.get("tier_3_annotations") or []:
        if not isinstance(ann, dict):
            continue
        if ann.get("tier") != "TIER_3_CONCEPTUAL_HYPOTHESIS":
            errors.append(f"tier_3_annotations row {ann.get('id')!r} has wrong tier {ann.get('tier')!r}")
        for req in ("id", "title", "problem", "change", "impact"):
            if not _non_empty_str(ann.get(req)):
                errors.append(f"tier_3_annotations: field {req!r} must be a non-empty non-whitespace string")
        aid = ann.get("id")
        if isinstance(aid, str):
            if aid in seen_anns:
                errors.append(f"tier_3_annotations: duplicate annotation id {aid!r}")
            seen_anns.add(aid)
    seen_tasks: set[str] = set()
    for task in report.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        tid = task.get("task_id")
        if isinstance(tid, str):
            if tid in seen_tasks:
                errors.append(f"tasks: duplicate task_id {tid!r}")
            seen_tasks.add(tid)
    return list(dict.fromkeys(errors))


def _make_diff_id(before_id: str, after_id: str) -> str:
    raw = f"{before_id}_vs_{after_id}"
    if len(raw) <= 64:
        return raw
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]
    return f"{before_id[:25]}_vs_{after_id[:25]}_{digest}"


def compute_diff(
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    diff_id: str | None = None,
    before_ref: str = "before.json",
    after_ref: str = "after.json",
    annotations: list[dict[str, Any]] | None = None,
    tasks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    inv_errors = _check_snapshot_semantic_invariants(before, "before") + _check_snapshot_semantic_invariants(after, "after")
    inv_errors.extend(_validate_safe_rel_path(before_ref, "before_ref"))
    inv_errors.extend(_validate_safe_rel_path(after_ref, "after_ref"))
    if inv_errors:
        raise ValueError("Invalid snapshot(s): " + "; ".join(inv_errors))

    final_id = diff_id if diff_id is not None else _make_diff_id(before["snapshot_id"], after["snapshot_id"])
    if not isinstance(final_id, str) or not _SAFE_ID_RE.fullmatch(final_id):
        raise ValueError(f"Invalid diff_id: {final_id!r}")

    has_bitmap = bool(before.get("screenshot_ref") or after.get("screenshot_ref"))
    share_safe = bool(before["share_safe"] and after["share_safe"])
    requires_internal_override = has_bitmap and not share_safe

    b_t1a = before.get("tier_1a_zero_contract")
    a_t1a = after.get("tier_1a_zero_contract")
    t1a_deltas: list[dict[str, Any]] = []
    for metric, polarity in TIER_1A_POLARITY.items():
        bv = None if b_t1a is None else b_t1a.get(metric)
        av = None if a_t1a is None else a_t1a.get(metric)
        if bv is None or av is None:
            t1a_deltas.append({
                "tier": "TIER_1A_ZERO_CONTRACT",
                "metric": metric,
                "status": "NOT_APPLICABLE",
                "before": bv,
                "after": av,
                "delta": None,
                "direction": "NOT_APPLICABLE",
            })
        else:
            delta, direction = _direction(bv, av, polarity, expect_bool=(metric == "overflow_x"))
            t1a_deltas.append({
                "tier": "TIER_1A_ZERO_CONTRACT",
                "metric": metric,
                "status": "MEASURED",
                "before": bv,
                "after": av,
                "delta": delta,
                "direction": direction,
            })

    b_m = (before.get("tier_1b_anchored_dom") or {}).get("metrics") or {}
    a_m = (after.get("tier_1b_anchored_dom") or {}).get("metrics") or {}
    t1b_deltas: list[dict[str, Any]] = []
    for metric, polarity in TIER_1B_POLARITY.items():
        bv, av = b_m.get(metric), a_m.get(metric)
        if bv is None or av is None:
            t1b_deltas.append({
                "tier": "TIER_1B_ANCHORED_DOM",
                "metric": metric,
                "status": "NOT_APPLICABLE",
                "before": bv,
                "after": av,
                "delta": None,
                "direction": "NOT_APPLICABLE",
            })
        else:
            delta, direction = _direction(bv, av, polarity)
            t1b_deltas.append({
                "tier": "TIER_1B_ANCHORED_DOM",
                "metric": metric,
                "status": "MEASURED",
                "before": bv,
                "after": av,
                "delta": delta,
                "direction": direction,
            })

    b_sal = before.get("saliency_ref")
    a_sal = after.get("saliency_ref")
    sal_available = bool(b_sal and a_sal)
    tier_2_status = {
        "tier": "TIER_2_MODEL_SALIENCY",
        "available": sal_available,
        "before_model_id": b_sal["model_id"] if b_sal else None,
        "after_model_id": a_sal["model_id"] if a_sal else None,
        "note": (
            "System-1 predictive saliency attached (NOT eye-tracker data; does not capture System-2 task intent)."
            if sal_available
            else "No Tier-2 System-1 predictive saliency plugin attached."
        ),
    }

    before_aoi_ids = {a["aoi_id"] for a in before.get("aois") or []}
    after_aoi_ids = {a["aoi_id"] for a in after.get("aois") or []}

    if annotations is not None and not isinstance(annotations, list):
        raise ValueError("annotations must be a JSON array of objects")
    normalized_annotations: list[dict[str, Any]] = []
    seen_ann_ids: set[str] = set()
    for idx, ann in enumerate(annotations or []):
        if not isinstance(ann, dict):
            raise ValueError(f"annotations[{idx}] must be an object")
        if "tier" in ann and ann["tier"] != "TIER_3_CONCEPTUAL_HYPOTHESIS":
            raise ValueError(
                f"Annotation {ann.get('id')!r} attempted to claim tier {ann['tier']!r}; "
                "authored rationale/scanpath annotations must be TIER_3_CONCEPTUAL_HYPOTHESIS."
            )
        for req in ("id", "title", "problem", "change", "impact"):
            if not _non_empty_str(ann.get(req)):
                raise ValueError(f"annotations[{idx}].{req} must be a non-empty string")
        aid = ann["id"]
        if aid in seen_ann_ids:
            raise ValueError(f"Duplicate annotation id: {aid!r}")
        seen_ann_ids.add(aid)
        law_refs = ann.get("law_refs", [])
        if not isinstance(law_refs, list) or not all(isinstance(x, str) and x.strip() for x in law_refs):
            raise ValueError(f"annotations[{idx}].law_refs must be a list of non-empty strings")
        b_ref = ann.get("before_aoi_id")
        a_ref = ann.get("after_aoi_id")
        if b_ref is not None and b_ref not in before_aoi_ids:
            raise ValueError(f"annotations[{idx}].before_aoi_id {b_ref!r} not found in before.aois")
        if a_ref is not None and a_ref not in after_aoi_ids:
            raise ValueError(f"annotations[{idx}].after_aoi_id {a_ref!r} not found in after.aois")
        normalized_annotations.append({
            "tier": "TIER_3_CONCEPTUAL_HYPOTHESIS",
            "id": aid,
            "title": ann["title"],
            "problem": ann["problem"],
            "change": ann["change"],
            "impact": ann["impact"],
            "law_refs": list(law_refs),
            "before_aoi_id": b_ref,
            "after_aoi_id": a_ref,
        })

    if tasks is not None and not isinstance(tasks, list):
        raise ValueError("tasks must be a JSON array of objects")
    normalized_tasks: list[dict[str, Any]] = []
    seen_task_ids: set[str] = set()
    for idx, task in enumerate(tasks or []):
        if not isinstance(task, dict):
            raise ValueError(f"tasks[{idx}] must be an object")
        for req in ("task_id", "title"):
            if not _non_empty_str(task.get(req)):
                raise ValueError(f"tasks[{idx}].{req} must be a non-empty string")
        tid = task["task_id"]
        if tid in seen_task_ids:
            raise ValueError(f"Duplicate task_id: {tid!r}")
        seen_task_ids.add(tid)
        for sk in ("before_steps", "after_steps"):
            steps = task.get(sk)
            if not isinstance(steps, list) or not all(isinstance(s, str) for s in steps):
                raise ValueError(f"tasks[{idx}].{sk} must be a list of strings")
        normalized_tasks.append({
            "task_id": tid,
            "title": task["title"],
            "before_steps": list(task["before_steps"]),
            "after_steps": list(task["after_steps"]),
        })

    cross_origin_gaps: list[dict[str, Any]] = []
    for side, snap in (("BEFORE", before), ("AFTER", after)):
        for f in snap.get("inaccessible_frames") or []:
            cross_origin_gaps.append({
                "side": side,
                "frame_label": str(f["frame_label"]),
                "status": "CROSS_ORIGIN_UNREACHABLE",
            })

    limitations: list[str] = [
        "TIER_3 conceptual annotations/scanpaths are rule-derived hypotheses, NOT real eye-tracking measurements.",
    ]
    if b_t1a is None or a_t1a is None:
        limitations.append("SCREENSHOT_ONLY input present: TIER_1A DOM metrics marked NOT_APPLICABLE (never fabricated).")
    if any(r["status"] == "NOT_APPLICABLE" for r in t1b_deltas):
        limitations.append("One or more TIER_1B anchored metrics are NOT_APPLICABLE due to missing aoi_map/data-ainie-aoi anchors.")
    if cross_origin_gaps:
        limitations.append(f"{len(cross_origin_gaps)} cross-origin iframe(s) could not be inspected (CROSS_ORIGIN_UNREACHABLE).")
    if requires_internal_override:
        limitations.append("Bitmap screenshot(s) marked share_safe=false: packaging requires explicit --allow-unredacted-internal override.")

    return {
        "schema_version": "1.0.0",
        "diff_id": final_id,
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "before_snapshot_ref": before_ref,
        "after_snapshot_ref": after_ref,
        "share_safe": share_safe,
        "requires_internal_override": requires_internal_override,
        "cross_origin_gaps": cross_origin_gaps,
        "tier_1a_deltas": t1a_deltas,
        "tier_1b_deltas": t1b_deltas,
        "tier_2_saliency_status": tier_2_status,
        "tier_3_annotations": normalized_annotations,
        "geometry_checks": [
            _check_geometry_budget("BEFORE", before),
            _check_geometry_budget("AFTER", after),
        ],
        "tasks": normalized_tasks,
        "limitations": limitations,
    }


def _load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)


def _atomic_write_text(out_path: pathlib.Path, content: str) -> None:
    if out_path.exists() and out_path.is_dir():
        raise ValueError(f"--out path is a directory, expected a file: {out_path}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(out_path.parent), prefix=".ainie_tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_name, out_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-NIE Layout Architecture & Attention-Shift Diff CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_diff = sub.add_parser("diff", help="Compute LayoutDiffReport JSON from before/after LayoutSnapshot JSON files (stdlib only)")
    p_diff.add_argument("--before", required=True, type=pathlib.Path)
    p_diff.add_argument("--after", required=True, type=pathlib.Path)
    p_diff.add_argument("--annotations", type=pathlib.Path, default=None, help="Optional JSON array of TIER_3 PSI annotations")
    p_diff.add_argument("--tasks", type=pathlib.Path, default=None, help="Optional JSON array of task step lists")
    p_diff.add_argument("--diff-id", default=None)
    p_diff.add_argument("--out", type=pathlib.Path, default=None)

    p_val = sub.add_parser("validate", help="Validate LayoutSnapshot or LayoutDiffReport JSON (requires jsonschema)")
    p_val.add_argument("--kind", choices=("snapshot", "diff"), required=True)
    p_val.add_argument("--input", required=True, type=pathlib.Path)

    args = parser.parse_args(argv)
    try:
        if args.cmd == "diff":
            before = _load_json(args.before)
            after = _load_json(args.after)
            annotations = _load_json(args.annotations) if args.annotations else None
            tasks = _load_json(args.tasks) if args.tasks else None
            report = compute_diff(
                before,
                after,
                diff_id=args.diff_id,
                before_ref=args.before.name,
                after_ref=args.after.name,
                annotations=annotations,
                tasks=tasks,
            )
            out_txt = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
            if args.out:
                _atomic_write_text(args.out, out_txt + "\n")
            else:
                print(out_txt)
            return 0

        if args.cmd == "validate":
            doc = _load_json(args.input)
            errors = validate_snapshot(doc, args.input.name) if args.kind == "snapshot" else validate_diff_report(doc)
            print(json.dumps({"verdict": "PASS" if not errors else "FAIL", "errors": errors}, ensure_ascii=False, indent=2, allow_nan=False))
            return 0 if not errors else 1
    except (ValueError, OSError, json.JSONDecodeError, RuntimeError) as exc:
        print(json.dumps({"verdict": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
