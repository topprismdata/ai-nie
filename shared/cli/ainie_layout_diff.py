#!/usr/bin/env python3
"""
ainie_layout_diff.py — Domain-neutral Layout Architecture & Attention-Shift Diff Engine (PR-1b/1c).

Boundaries vs existing ainie_kb.py commands:
  - ainie_kb.py analyze    : SessionTrace A/B behavioral trace comparison.
  - ainie_kb.py dash-audit : Single-page dashboard heuristic proxy scorecard.
  - ainie_layout_diff.py   : Page-level Before/After LayoutSnapshot diff with strict
                             evidence-tier separation (TIER_1A / TIER_1B / TIER_2 / TIER_3).

Dependencies:
  - diff        : Python stdlib only (no numpy, no ainie_kb import).
  - render-html : Python stdlib only (wireframe | orca-inline | bundle).
  - validate    : Requires `jsonschema` (Draft 2020-12), consistent with ainie_kb.py.

Browser collector lives in `tests/layout_snapshot_probe_src.js`.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import html as _html
import json
import math
import os
import pathlib
import re
import shutil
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
    "nontext_contrast_violations": "lower",
    "small_target_count": "lower",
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
ALLOWED_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif"})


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
    baseline_kind: str = "UNKNOWN",
) -> dict[str, Any]:
    if baseline_kind not in ("LIVE_SYSTEM", "PRIOR_PROTOTYPE", "UNKNOWN"):
        raise ValueError(f"Invalid baseline_kind: {baseline_kind!r}")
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
    regressed_metrics = [
        r["metric"] for r in (t1a_deltas + t1b_deltas) if r.get("direction") == "REGRESSED"
    ]
    contradict_re = re.compile(
        r"(?<!未)(?<!没有)(?<!并未)(?<!并非)(?<!不是)(?<!不)(?<!not )(?<!never )"
        r"(上移|缩短|减少|降低|提升|改善|improved|reduced|moved up)",
        re.IGNORECASE,
    )
    for ann in normalized_annotations:
        blob = " ".join((ann["title"], ann["change"], ann["impact"]))
        for m in regressed_metrics:
            if m in blob and contradict_re.search(blob):
                limitations.append(
                    f"DIRECTION_WARNING: annotation {ann['id']} mentions regressed metric {m!r} alongside improvement wording; verify direction."
                )

    return {
        "schema_version": "1.0.0",
        "diff_id": final_id,
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "before_snapshot_ref": before_ref,
        "after_snapshot_ref": after_ref,
        "baseline_kind": baseline_kind,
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
    if out_path.is_symlink():
        raise ValueError(f"--out path must not be a symlink: {out_path}")
    if out_path.exists() and out_path.is_dir():
        raise ValueError(f"--out path is a directory, expected a file: {out_path}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(out_path.parent), prefix=".ainie_tmp_", suffix=out_path.suffix or ".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_name, out_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _atomic_copy_file(src: pathlib.Path, dest: pathlib.Path, bundle_root: pathlib.Path) -> None:
    cur = bundle_root
    rel_parts = dest.relative_to(bundle_root).parts
    for part in rel_parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"bundle destination contains symlink component: {cur}")
    if dest.exists() and dest.is_dir():
        raise ValueError(f"bundle asset destination is a directory: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), prefix=".ainie_asset_", suffix=dest.suffix or ".tmp")
    try:
        with src.open("rb") as fsrc, os.fdopen(fd, "wb") as fdst:
            shutil.copyfileobj(fsrc, fdst)
        os.replace(tmp_name, dest)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _has_valid_image_magic(path: pathlib.Path) -> bool:
    ext = path.suffix.lower()
    with path.open("rb") as f:
        header = f.read(12)
    if ext == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return header.startswith(b"\xff\xd8\xff")
    if ext == ".gif":
        return header.startswith((b"GIF87a", b"GIF89a"))
    if ext == ".webp":
        return len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return False


def _resolve_safe_asset(base_dir: pathlib.Path, rel_path: str, label: str) -> pathlib.Path:
    errs = _validate_safe_rel_path(rel_path, label)
    if errs:
        raise ValueError("; ".join(errs))
    rel = pathlib.PurePosixPath(rel_path)
    cur = base_dir
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"{label}: symlink assets are rejected: {rel_path!r}")
    root = base_dir.resolve()
    resolved = cur.resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"{label}: asset escapes asset root: {rel_path!r}")
    if not resolved.is_file():
        raise ValueError(f"{label}: asset file not found: {rel_path!r}")
    if resolved.suffix.lower() not in ALLOWED_IMAGE_EXTS:
        raise ValueError(
            f"{label}: unsupported image extension {resolved.suffix!r}; "
            f"allowed: {sorted(ALLOWED_IMAGE_EXTS)}"
        )
    if not _has_valid_image_magic(resolved):
        raise ValueError(f"{label}: file header does not match image extension {resolved.suffix!r}: {rel_path!r}")
    return resolved


def _esc(val: Any) -> str:
    return _html.escape(str(val)).replace("\u2028", " ").replace("\u2029", " ")


def _render_aoi_svg(snap: dict[str, Any], *, pin_map: dict[str, list[int]] | None = None, side: str = "before") -> str:
    vp = snap.get("viewport") or {}
    vw = max(float(vp.get("inner_w") or vp.get("w") or 1280), 1.0)
    vh = max(float(vp.get("h") or 720), 1.0)
    colors = {
        "PRIMARY_KPI": ("#eff6ff", "#1d4ed8"),
        "FILTER_BAR": ("#fffbeb", "#b45309"),
        "PRIMARY_VISUAL": ("#f8fafc", "#334155"),
        "COMPANION_VIEW": ("#ecfdf5", "#047857"),
        "DETAIL_PANE": ("#eef2ff", "#4338ca"),
        "NAV_CHROME": ("#f1f5f9", "#64748b"),
        "NOISE_CHROME": ("#fef2f2", "#b91c1c"),
        "OTHER": ("#f8fafc", "#94a3b8"),
    }
    pin_color = "#991b1b" if side == "before" else "#1e4e8c"
    rects = [
        f'<svg viewBox="0 0 {vw:.0f} {vh:.0f}" width="100%" '
        f'style="width:100%;height:auto;background:#f8fafc;border:1px solid #cbd5e1;border-radius:6px;display:block" '
        f'role="img" aria-label="{_esc(snap.get("label") or "wireframe")}">'
    ]
    rects.append(f'<rect x="0" y="0" width="{vw:.0f}" height="{vh:.0f}" fill="#f8fafc"/>')
    for aoi in snap.get("aois") or []:
        b = aoi.get("bbox") or {}
        x, y, w, h = float(b.get("x", 0)), float(b.get("y", 0)), float(b.get("w", 0)), float(b.get("h", 0))
        if y >= vh:
            continue
        vis_h = min(h, vh - y)
        fill, stroke = colors.get(str(aoi.get("role")), colors["OTHER"])
        raw_lbl = str(aoi.get("label") or aoi.get("role") or aoi.get("aoi_id"))
        full_lbl = _esc(raw_lbl)
        # Preserve strict 28-char truncate-before-escape for special chars / narrow boxes; allow full labels on wide boxes
        cap = 28 if any(ch in raw_lbl for ch in "<>&") else max(28, min(64, int(w / 10)))
        short_lbl = _esc(raw_lbl[:cap])
        aid = _esc(aoi.get("aoi_id") or "")
        rects.append(
            f'<g data-aoi="{_esc(side)}:{aid}">'
            f'<title>{full_lbl}</title>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{max(vis_h, 4):.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2" rx="6"/>'
        )
        # Avoid unreadable clipping inside ultra-narrow side rails or ultra-thin bars
        if w >= 110 and vis_h >= 24:
            fsize = min(22, max(13, int(min(vis_h * 0.42, w * 0.08))))
            ty = y + min(vis_h * 0.5 + fsize * 0.35, fsize + 12)
            rects.append(
                f'<text x="{x + 12:.1f}" y="{ty:.1f}" '
                f'font-size="{fsize}" font-weight="600" fill="{stroke}" font-family="sans-serif">{short_lbl}</text>'
            )
        rects.append("</g>")
    if pin_map:
        by_id = {str(a.get("aoi_id")): a for a in snap.get("aois") or []}
        for aid, nums in pin_map.items():
            aoi = by_id.get(aid)
            if not aoi:
                continue
            b = aoi.get("bbox") or {}
            x, y, w, h = float(b.get("x", 0)), float(b.get("y", 0)), float(b.get("w", 0)), float(b.get("h", 0))
            if y >= vh:
                continue
            vis_h = min(h, vh - y)
            px = min(vw - 22, max(22, x + w - 22))
            py = min(vh - 22, max(22, y + min(22, max(18, vis_h / 2))))
            for idx, num in enumerate(nums):
                cx = max(22, px - idx * 32)
                rects.append(
                    f'<g class="wf-pin" tabindex="0" role="button" aria-label="annotation {num}" '
                    f'data-pin-side="{_esc(side)}" data-pin-num="{num}" data-pin-aoi="{_esc(side)}:{_esc(aid)}" style="cursor:pointer">'
                    f'<circle cx="{cx:.1f}" cy="{py:.1f}" r="16" fill="{pin_color}" stroke="#ffffff" stroke-width="3"/>'
                    f'<text x="{cx:.1f}" y="{py + 6:.1f}" text-anchor="middle" font-size="16" font-weight="800" fill="#ffffff" font-family="sans-serif">{num}</text>'
                    f'</g>'
                )
    rects.append("</svg>")
    return "".join(rects)


def _metric_rows_html(rows: list[dict[str, Any]], badge_label: str) -> str:
    out: list[str] = []
    for r in rows:
        b = "N/A" if r["before"] is None else _esc(r["before"])
        a = "N/A" if r["after"] is None else _esc(r["after"])
        d = "—" if r["delta"] is None else _esc(r["delta"])
        dir_val = _esc(r["direction"])
        cls = "ok" if r["direction"] == "IMPROVED" else ("bad" if r["direction"] == "REGRESSED" else "mut")
        out.append(
            f"<tr><td><code>{_esc(r['metric'])}</code></td>"
            f"<td><span class='pill'>{_esc(badge_label)}</span></td>"
            f"<td>{b}</td><td>{a}</td><td>{d}</td><td class='{cls}'>{dir_val}</td></tr>"
        )
    return "".join(out)


def _shared_css() -> str:
    return (
        "*{box-sizing:border-box}"
        "body{margin:0;padding:16px;font:13px/1.45 var(--font-sans,-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif);"
        "background:var(--background,#fff);color:var(--foreground,#0f172a)}"
        ".hdr{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;"
        "padding-bottom:10px;border-bottom:1px solid var(--border,#e2e8f0);margin-bottom:10px}"
        ".hdr-left{display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0}"
        "h1{font-size:15px;margin:0;font-weight:700}h2{font-size:13.5px;margin:14px 0 8px}"
        ".pill{font-size:10.5px;font-weight:600;padding:2px 7px;border-radius:999px;background:var(--muted,#f1f5f9);"
        "color:var(--muted-foreground,#334155);border:1px solid var(--border,#cbd5e1);white-space:nowrap}"
        ".pill.warn{background:#fffbeb;border-color:#f59e0b;color:#92400e}"
        ".pill.danger{background:#fef2f2;border-color:#dc2626;color:#991b1b;font-weight:700}"
        ".sbs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}"
        "@media(max-width:760px){.sbs{grid-template-columns:minmax(0,1fr)}}"
        ".col{display:flex;flex-direction:column;gap:6px;min-width:0}"
        ".col-hdr{display:flex;align-items:center;justify-content:space-between;gap:6px;font-size:12px}"
        ".card{border:1px solid var(--border,#cbd5e1);border-radius:8px;padding:10px;background:var(--card,#fff)}"
        ".card img{max-width:100%;height:auto;display:block;border:1px solid #cbd5e1;border-radius:6px}"
        ".pin-note{min-height:66px;padding:8px 10px;border:1px solid var(--border,#cbd5e1);border-radius:8px;"
        "background:var(--card,#f8fafc);color:var(--card-foreground,#0f172a);font-size:11.5px;line-height:1.45}"
        ".pin-note.idle{color:var(--muted-foreground,#64748b);display:flex;align-items:center}"
        "table{width:100%;border-collapse:collapse;font-size:12px;background:var(--card,#fff)}"
        "th,td{padding:6px 8px;border:1px solid var(--border,#e2e8f0);text-align:left;vertical-align:top}"
        "th{background:var(--muted,#f8fafc);font-weight:700}"
        ".ok{color:#065f46;font-weight:700}.bad{color:#991b1b;font-weight:700}.mut{color:#64748b}"
        ".psi{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:6px}"
        "@media(max-width:700px){.psi{grid-template-columns:1fr}}"
        ".seg{display:inline-flex;border:1px solid var(--border,#cbd5e1);border-radius:6px;overflow:hidden;background:var(--card,#fff)}"
        ".tab-radio{display:none}.tab-lbl{display:inline-block;padding:4px 10px;border:0;border-right:1px solid var(--border,#e2e8f0);"
        "cursor:pointer;background:transparent;color:var(--muted-foreground,#475569);font-size:11.5px;font-weight:600;white-space:nowrap}"
        ".tab-lbl:last-child{border-right:0}"
        ".tab-lbl:hover{background:var(--accent,#f1f5f9);color:var(--accent-foreground,#0f172a)}"
        ".tab-lbl[aria-pressed='true']{background:var(--primary,#1e293b);color:var(--primary-foreground,#fff)}"
        ".tab-lbl:focus-visible,.wf-pin:focus-visible{outline:2.5px solid var(--ring,#1e4e8c);outline-offset:2px}"
        ".tab-panel{display:none;margin-top:8px}"
        "#t-sbs:checked~.tab-labels label[for=t-sbs],#t-metrics:checked~.tab-labels label[for=t-metrics],"
        "#t-psi:checked~.tab-labels label[for=t-psi]{background:#1e293b;color:#fff;font-weight:700}"
        "#t-sbs:checked~#p-sbs,#t-metrics:checked~#p-metrics,#t-psi:checked~#p-psi{display:block}"
        ".wf-hl rect{stroke-width:4!important;filter:brightness(0.96)}"
        ".foot{margin-top:10px;font-size:11px;color:var(--muted-foreground,#64748b);line-height:1.45}"
        ".onion{position:relative;overflow:hidden;border-radius:6px}.onion img.top{opacity:.5;position:absolute;inset:0}"
    )


def render_html(
    report: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    mode: str = "wireframe",
    out_path: pathlib.Path,
    assets_root: pathlib.Path | None = None,
    allow_unredacted_internal: bool = False,
) -> pathlib.Path:
    """Render LayoutDiffReport in one of three honest modes: wireframe | orca-inline | bundle."""
    if mode not in ("wireframe", "orca-inline", "bundle"):
        raise ValueError(f"Unsupported mode: {mode!r}")

    has_bitmap = bool(before.get("screenshot_ref") or after.get("screenshot_ref"))
    if mode == "orca-inline" and has_bitmap:
        raise ValueError(
            "orca-inline mode does not support bitmap screenshot_ref assets "
            "(use --mode bundle for local images or --mode wireframe for zero-bitmap inline output)."
        )
    effective_share_safe = bool(
        report.get("share_safe", False)
        and before.get("share_safe", False)
        and after.get("share_safe", False)
    )
    unsafe_bitmap = has_bitmap and not effective_share_safe
    if mode == "bundle" and unsafe_bitmap and not allow_unredacted_internal:
        raise ValueError(
            "Refusing to package share_safe=false bitmap screenshot(s). "
            "Use --mode wireframe for safe external sharing or pass --allow-unredacted-internal for internal-only review."
        )

    human_title = f"{before.get('label') or 'Before'} → {after.get('label') or 'After'}"
    bkind = report.get("baseline_kind") or "UNKNOWN"
    bkind_label = {"LIVE_SYSTEM": "基准=线上现有系统", "PRIOR_PROTOTYPE": "基准=历史原型", "UNKNOWN": "基准未声明"}.get(bkind, "基准未声明")
    hdr_pills: list[str] = [f'<span class="pill">{_esc(bkind_label)}</span>']
    if mode == "bundle" and unsafe_bitmap and allow_unredacted_internal:
        hdr_pills.append('<span class="pill danger">内部评审专用（未脱敏截图）</span>')
    if report.get("cross_origin_gaps"):
        hdr_pills.append(f'<span class="pill warn">{len(report["cross_origin_gaps"])} 跨域 iframe 不可达</span>')

    before_pin_map: dict[str, list[int]] = {}
    after_pin_map: dict[str, list[int]] = {}
    pin_lookup: dict[str, dict[str, Any]] = {}
    for idx, ann in enumerate(report.get("tier_3_annotations") or [], start=1):
        entry = {
            "n": idx,
            "title": str(ann.get("title") or ""),
            "problem": str(ann.get("problem") or ""),
            "change": str(ann.get("change") or ""),
            "impact": str(ann.get("impact") or ""),
            "refs": ", ".join(str(x) for x in (ann.get("law_refs") or [])),
        }
        if ann.get("before_aoi_id"):
            before_pin_map.setdefault(str(ann["before_aoi_id"]), []).append(idx)
            pin_lookup[f"before:{idx}"] = entry
        if ann.get("after_aoi_id"):
            after_pin_map.setdefault(str(ann["after_aoi_id"]), []).append(idx)
            pin_lookup[f"after:{idx}"] = entry

    before_visual = _render_aoi_svg(before, pin_map=before_pin_map, side="before")
    after_visual = _render_aoi_svg(after, pin_map=after_pin_map, side="after")
    copied_assets: list[tuple[pathlib.Path, str]] = []
    if mode == "bundle":
        root = assets_root if assets_root is not None else pathlib.Path(".")
        for side, snap in (("before", before), ("after", after)):
            ref = snap.get("screenshot_ref")
            if ref:
                src = _resolve_safe_asset(root, ref, f"{side}.screenshot_ref")
                ext = src.suffix.lower()
                rel_dest = f"assets/{side}{ext}"
                copied_assets.append((src, rel_dest))
                img_tag = f'<img src="{_esc(rel_dest)}" alt="{_esc(side)} screenshot"/>'
                if side == "before":
                    before_visual = img_tag
                else:
                    after_visual = img_tag

    t1a_html = _metric_rows_html(report["tier_1a_deltas"], "实测 DOM·零配置")
    t1b_html = _metric_rows_html(report["tier_1b_deltas"], "实测 DOM·带锚点")
    psi_html = "".join(
        f'<details class="card" open><summary><b>{_esc(a["id"])}. {_esc(a["title"])}</b> '
        f'<span class="pill">概念假设</span></summary>'
        f'<div class="psi"><div class="card"><b>原问题</b><div>{_esc(a["problem"])}</div></div>'
        f'<div class="card"><b>改动</b><div>{_esc(a["change"])}</div></div>'
        f'<div class="card"><b>预期影响（假设）</b><div>{_esc(a["impact"])}</div></div></div></details>'
        for a in report.get("tier_3_annotations") or []
    ) or '<p class="mut">无 TIER_3 概念注释。</p>'
    tasks_html = "".join(
        f'<tr><td><b>{_esc(t["task_id"])}</b> {_esc(t["title"])}</td>'
        f'<td>{_esc(" → ".join(t["before_steps"]))}</td>'
        f'<td>{_esc(" → ".join(t["after_steps"]))}</td></tr>'
        for t in report.get("tasks") or []
    )
    lim_html = "".join(f"<li>{_esc(x)}</li>" for x in report.get("limitations") or [])
    footer_note = (
        '<div class="foot">证据分级：<code>TIER_1A/1B</code> 为 DOM 实测；'
        '<code>TIER_2</code> 为 System-1 预测显著性（非眼动仪）；'
        '<code>TIER_3</code> 为规则推导概念假设（非实测）。</div>'
    )

    if mode == "orca-inline":
        doc = (
            f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"/>'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"/>'
            f'<title>{_esc(human_title)}</title><style>{_shared_css()}</style></head><body>'
            f'<input class="tab-radio" type="radio" name="t" id="t-sbs" checked/>'
            f'<input class="tab-radio" type="radio" name="t" id="t-metrics"/>'
            f'<input class="tab-radio" type="radio" name="t" id="t-psi"/>'
            f'<div class="hdr"><div class="hdr-left"><h1>{_esc(human_title)}</h1>{"".join(hdr_pills)}</div>'
            f'<div class="tab-labels seg"><label class="tab-lbl" for="t-sbs">并排对照</label>'
            f'<label class="tab-lbl" for="t-metrics">实测指标</label>'
            f'<label class="tab-lbl" for="t-psi">原因与取舍</label></div></div>'
            f'<div class="tab-panel" id="p-sbs"><div class="sbs">'
            f'<div class="col"><div class="col-hdr"><b>Before · {_esc(before["label"])}</b></div><div class="card">{before_visual}</div></div>'
            f'<div class="col"><div class="col-hdr"><b>After · {_esc(after["label"])}</b></div><div class="card">{after_visual}</div></div></div></div>'
            f'<div class="tab-panel" id="p-metrics"><table><thead><tr><th>指标</th><th>证据层</th><th>Before</th><th>After</th><th>Delta</th><th>变化</th></tr></thead><tbody>{t1a_html}{t1b_html}</tbody></table></div>'
            f'<div class="tab-panel" id="p-psi">{psi_html}'
            + (f'<h2>任务步骤对比</h2><table><thead><tr><th>任务</th><th>Before</th><th>After</th></tr></thead><tbody>{tasks_html}</tbody></table>' if tasks_html else "")
            + f'<h2>局限声明</h2><ul>{lim_html}</ul></div>{footer_note}</body></html>'
        )
        html_bytes = doc.encode("utf-8")
        if len(html_bytes) > 512 * 1024:
            raise ValueError(f"orca-inline HTML exceeds 512 KB limit ({len(html_bytes)} bytes)")
        _atomic_write_text(out_path, doc)
        return out_path

    payload = _safe_inline_json({
        "report": report,
        "mode": mode,
        "effective_share_safe": effective_share_safe,
        "pins": pin_lookup,
    })
    js = (
        "(function(){"
        "var D=JSON.parse(document.getElementById('ainie-diff-data').textContent);"
        "var btns=document.querySelectorAll('[data-view]');"
        "for(var i=0;i<btns.length;i++){btns[i].addEventListener('click',function(){"
        "var v=this.getAttribute('data-view');"
        "var ps=document.querySelectorAll('[data-panel]');"
        "for(var j=0;j<ps.length;j++){ps[j].style.display=ps[j].getAttribute('data-panel')===v?'block':'none';}"
        "for(var k=0;k<btns.length;k++){btns[k].setAttribute('aria-pressed',btns[k]===this?'true':'false');}"
        "});}"
        "var rng=document.getElementById('onion-range');"
        "var topImg=document.getElementById('onion-top');"
        "if(rng&&topImg){rng.addEventListener('input',function(){topImg.style.opacity=(Number(this.value)/100).toFixed(2);});}"
        "var pins=document.querySelectorAll('.wf-pin');"
        "function resetNote(side){var el=document.getElementById('note-'+side);if(!el)return;el.className='pin-note idle';el.textContent='悬停、聚焦或点击上方数字圆标，在此查看对应区块的改动说明。';}"
        "function clearHl(){var hs=document.querySelectorAll('.wf-hl');for(var i=0;i<hs.length;i++){hs[i].classList.remove('wf-hl');}}"
        "function showPin(node){"
        "var s=node.getAttribute('data-pin-side'),n=node.getAttribute('data-pin-num'),a=node.getAttribute('data-pin-aoi');"
        "var info=D.pins&&D.pins[s+':'+n];var el=document.getElementById('note-'+s);if(!info||!el)return;"
        "clearHl();var gs=document.querySelectorAll('[data-aoi]');for(var gi=0;gi<gs.length;gi++){if(gs[gi].getAttribute('data-aoi')===a){gs[gi].classList.add('wf-hl');}}"
        "el.className='pin-note';el.textContent='';"
        "var h=document.createElement('div');h.style.fontWeight='700';h.textContent=info.n+'. '+info.title;"
        "var p1=document.createElement('div');p1.textContent='问题：'+info.problem;"
        "var p2=document.createElement('div');p2.textContent='改动：'+info.change;"
        "var p3=document.createElement('div');p3.style.fontSize='10.5px';p3.style.opacity='0.8';p3.textContent='预期（概念假设）：'+info.impact+(info.refs?' | 依据：'+info.refs:'');"
        "el.appendChild(h);el.appendChild(p1);el.appendChild(p2);el.appendChild(p3);"
        "}"
        "for(var p=0;p<pins.length;p++){(function(nd){"
        "nd.addEventListener('mouseenter',function(){showPin(nd);});"
        "nd.addEventListener('focus',function(){showPin(nd);});"
        "nd.addEventListener('click',function(){showPin(nd);});"
        "nd.addEventListener('mouseleave',function(){clearHl();resetNote(nd.getAttribute('data-pin-side'));});"
        "})(pins[p]);}"
        "document.addEventListener('keydown',function(e){if(e.key==='Escape'){clearHl();resetNote('before');resetNote('after');}});"
        "var meta=document.getElementById('js-meta');"
        "if(meta){meta.textContent=D.mode+' · share_safe='+String(D.effective_share_safe);}"
        "})();"
    )
    onion_block = ""
    if mode == "bundle" and copied_assets:
        onion_block = (
            '<div data-panel="onion" style="display:none;margin-top:8px">'
            '<label>叠图透明度 <input id="onion-range" type="range" min="0" max="100" value="50"/></label>'
            f'<div class="onion">{before_visual}<div id="onion-top" class="top" style="position:absolute;inset:0;opacity:0.5">{after_visual}</div></div>'
            '</div>'
        )
    before_note = '<div class="pin-note idle" id="note-before">悬停、聚焦或点击上方数字圆标，在此查看对应区块的改动说明。</div>' if before_pin_map and mode != "bundle" else ""
    after_note = '<div class="pin-note idle" id="note-after">悬停、聚焦或点击上方数字圆标，在此查看对应区块的改动说明。</div>' if after_pin_map and mode != "bundle" else ""
    doc = (
        f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"/>'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"/>'
        f'<title>{_esc(human_title)}</title><style>{_shared_css()}</style></head><body>'
        f'<div class="hdr"><div class="hdr-left"><h1>{_esc(human_title)}</h1>{"".join(hdr_pills)}<span class="pill" id="js-meta"></span></div>'
        '<div class="seg" role="group" aria-label="视图切换">'
        '<button class="tab-lbl" type="button" data-view="sbs" aria-pressed="true">并排对照</button>'
        + ('<button class="tab-lbl" type="button" data-view="onion" aria-pressed="false">叠图透视</button>' if onion_block else "")
        + '<button class="tab-lbl" type="button" data-view="metrics" aria-pressed="false">实测指标</button>'
        + '<button class="tab-lbl" type="button" data-view="psi" aria-pressed="false">原因与取舍</button></div></div>'
        + f'<div data-panel="sbs"><div class="sbs">'
        + f'<div class="col"><div class="col-hdr"><b>Before · {_esc(before["label"])}</b></div><div class="card">{before_visual}</div>{before_note}</div>'
        + f'<div class="col"><div class="col-hdr"><b>After · {_esc(after["label"])}</b></div><div class="card">{after_visual}</div>{after_note}</div></div></div>'
        + onion_block
        + f'<div data-panel="metrics" style="display:none"><table><thead><tr><th>指标</th><th>证据层</th><th>Before</th><th>After</th><th>Delta</th><th>变化</th></tr></thead><tbody>{t1a_html}{t1b_html}</tbody></table></div>'
        + f'<div data-panel="psi" style="display:none">{psi_html}'
        + (f'<h2>任务步骤对比</h2><table><thead><tr><th>任务</th><th>Before</th><th>After</th></tr></thead><tbody>{tasks_html}</tbody></table>' if tasks_html else "")
        + f'<h2>局限声明</h2><ul>{lim_html}</ul></div>{footer_note}'
        + f'<script type="application/json" id="ainie-diff-data">{payload}</script>'
        + f'<script>{js}</script></body></html>'
    )

    if mode == "wireframe":
        html_bytes = doc.encode("utf-8")
        if len(html_bytes) > 512 * 1024:
            raise ValueError(f"wireframe HTML exceeds 512 KB limit ({len(html_bytes)} bytes)")
        _atomic_write_text(out_path, doc)
        return out_path

    if out_path.is_symlink():
        raise ValueError(f"--out directory must not be a symlink: {out_path}")
    if out_path.exists() and not out_path.is_dir():
        raise ValueError(f"--out path is a file, expected a directory for bundle mode: {out_path}")
    out_path.mkdir(parents=True, exist_ok=True)
    for src, rel_dest in copied_assets:
        dest = out_path / rel_dest
        _atomic_copy_file(src, dest, out_path)
    _atomic_write_text(out_path / "report.json", json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    _atomic_write_text(out_path / "index.html", doc)
    return out_path / "index.html"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-NIE Layout Architecture & Attention-Shift Diff CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_diff = sub.add_parser("diff", help="Compute LayoutDiffReport JSON from before/after LayoutSnapshot JSON files (stdlib only)")
    p_diff.add_argument("--before", required=True, type=pathlib.Path)
    p_diff.add_argument("--after", required=True, type=pathlib.Path)
    p_diff.add_argument("--annotations", type=pathlib.Path, default=None, help="Optional JSON array of TIER_3 PSI annotations")
    p_diff.add_argument("--tasks", type=pathlib.Path, default=None, help="Optional JSON array of task step lists")
    p_diff.add_argument("--diff-id", default=None)
    p_diff.add_argument("--baseline-kind", choices=("LIVE_SYSTEM", "PRIOR_PROTOTYPE", "UNKNOWN"), default="UNKNOWN")
    p_diff.add_argument("--out", type=pathlib.Path, default=None)

    p_val = sub.add_parser("validate", help="Validate LayoutSnapshot or LayoutDiffReport JSON (requires jsonschema)")
    p_val.add_argument("--kind", choices=("snapshot", "diff"), required=True)
    p_val.add_argument("--input", required=True, type=pathlib.Path)

    p_ren = sub.add_parser("render-html", help="Render LayoutDiffReport as wireframe | orca-inline | bundle (stdlib only)")
    p_ren.add_argument("--before", required=True, type=pathlib.Path)
    p_ren.add_argument("--after", required=True, type=pathlib.Path)
    p_ren.add_argument("--annotations", type=pathlib.Path, default=None)
    p_ren.add_argument("--tasks", type=pathlib.Path, default=None)
    p_ren.add_argument("--mode", choices=("wireframe", "orca-inline", "bundle"), default="wireframe")
    p_ren.add_argument("--baseline-kind", choices=("LIVE_SYSTEM", "PRIOR_PROTOTYPE", "UNKNOWN"), default="UNKNOWN")
    p_ren.add_argument("--assets-root", type=pathlib.Path, default=None)
    p_ren.add_argument("--allow-unredacted-internal", action="store_true")
    p_ren.add_argument("--out", required=True, type=pathlib.Path)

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
                baseline_kind=args.baseline_kind,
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

        if args.cmd == "render-html":
            before = _load_json(args.before)
            after = _load_json(args.after)
            annotations = _load_json(args.annotations) if args.annotations else None
            tasks = _load_json(args.tasks) if args.tasks else None
            report = compute_diff(
                before,
                after,
                before_ref=args.before.name,
                after_ref=args.after.name,
                annotations=annotations,
                tasks=tasks,
                baseline_kind=args.baseline_kind,
            )
            written = render_html(
                report,
                before,
                after,
                mode=args.mode,
                out_path=args.out,
                assets_root=args.assets_root,
                allow_unredacted_internal=args.allow_unredacted_internal,
            )
            print(json.dumps({"verdict": "PASS", "mode": args.mode, "output": str(written)}, ensure_ascii=False))
            return 0
    except (ValueError, OSError, json.JSONDecodeError, RuntimeError) as exc:
        print(json.dumps({"verdict": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
