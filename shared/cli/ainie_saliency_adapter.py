#!/usr/bin/env python3
"""
ainie_saliency_adapter.py — Optional TIER_2 System-1 saliency adapter contract (PR-5).

Zero ML dependencies bundled (Python stdlib only; no torch / numpy / network calls).
External plugins (e.g., DVSal, UMSI, or vendor saliency APIs) implement the
`SaliencyPlugin` protocol and emit a strictly labeled `TIER_2_MODEL_SALIENCY`
reference compatible with `shared/schemas/LayoutSnapshot.schema.json`.

Honesty boundaries:
  - System-1 predictive saliency != real eye tracking and != System-2 task intent.
  - Default `none` backend returns `status="NOT_RUN"` and `saliency_ref=None`.
  - Artifact paths must be relative POSIX paths under `assets_root` (no data URIs,
    absolute paths, parent traversals, backslashes, or symlinks).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from typing import Any, Callable, Mapping, Protocol

TIER_2_LABEL = "TIER_2_MODEL_SALIENCY"
ALLOWED_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif"})
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def _reject_json_constant(val: str) -> Any:
    raise ValueError(f"Non-standard JSON constant rejected: {val!r}")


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


class SaliencyPlugin(Protocol):
    """Protocol for optional external System-1 saliency backends."""

    backend_id: str
    model_id: str
    dataset_domain: str

    def predict(
        self,
        screenshot_path: pathlib.Path,
        out_dir: pathlib.Path,
        *,
        assets_root: pathlib.Path,
    ) -> dict[str, Any]:
        ...


def _is_non_empty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _is_valid_auc(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    f = float(val)
    return math.isfinite(f) and 0.0 <= f <= 1.0


def validate_safe_artifact_path(rel_path: Any, *, assets_root: pathlib.Path | None = None) -> list[str]:
    errs: list[str] = []
    if not isinstance(rel_path, str) or not rel_path or rel_path.strip() != rel_path:
        return ["artifact_path must be a non-empty trimmed relative POSIX string"]
    if any(ord(ch) < 32 or ord(ch) == 127 or ch.isspace() for ch in rel_path):
        errs.append(f"artifact_path contains control or whitespace character: {rel_path!r}")
    if "\\" in rel_path or "?" in rel_path or "#" in rel_path or ":" in rel_path:
        errs.append(f"artifact_path contains disallowed character: {rel_path!r}")
    if rel_path.startswith("/") or rel_path.endswith("/") or "//" in rel_path or _DRIVE_RE.match(rel_path):
        errs.append(f"artifact_path must be a normalized relative POSIX file path: {rel_path!r}")
    if _SCHEME_RE.match(rel_path):
        errs.append(f"artifact_path must not use a URI/data scheme: {rel_path!r}")
    raw_parts = rel_path.split("/")
    if any(p in ("", ".", "..") for p in raw_parts):
        errs.append(f"artifact_path must not contain empty, '.', or '..' segments: {rel_path!r}")
    parts = pathlib.PurePosixPath(rel_path).parts
    if pathlib.PurePosixPath(rel_path).suffix.lower() not in ALLOWED_IMAGE_EXTS:
        errs.append(
            f"artifact_path extension must be one of {sorted(ALLOWED_IMAGE_EXTS)}: {rel_path!r}"
        )
    if errs:
        return errs

    if assets_root is not None:
        if assets_root.is_symlink():
            return [f"assets_root must not be a symlink: {assets_root}"]
        if not assets_root.is_dir():
            return [f"assets_root must be an existing directory: {assets_root}"]
        cur = assets_root
        for part in parts:
            cur = cur / part
            if cur.is_symlink():
                return [f"artifact_path contains symlink component: {rel_path!r}"]
        root_res = assets_root.resolve()
        resolved = cur.resolve()
        if not resolved.is_relative_to(root_res):
            return [f"artifact_path escapes assets_root: {rel_path!r}"]
        if not resolved.is_file():
            return [f"artifact_path file not found under assets_root: {rel_path!r}"]
        if not _has_valid_image_magic(resolved):
            return [f"artifact_path header does not match image extension {resolved.suffix!r}: {rel_path!r}"]
    return []


def build_saliency_ref(
    *,
    model_id: str,
    dataset_domain: str,
    artifact_path: str,
    benchmark_auc: float | None = None,
    assets_root: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Build and strictly validate a LayoutSnapshot `saliency_ref` dict."""
    ref: dict[str, Any] = {
        "tier": TIER_2_LABEL,
        "model_id": model_id,
        "dataset_domain": dataset_domain,
        "benchmark_auc": benchmark_auc,
        "artifact_path": artifact_path,
    }
    errs = validate_saliency_ref(ref, assets_root=assets_root)
    if errs:
        raise ValueError("; ".join(errs))
    return ref


def validate_saliency_ref(ref: Any, *, assets_root: pathlib.Path | None = None) -> list[str]:
    """Validate a non-null `saliency_ref` object against TIER_2 honesty invariants.

    LayoutSnapshot.schema.json permits `saliency_ref: null` when skipped; pass only
    non-null reference objects to this validator.
    """
    if not isinstance(ref, dict):
        return ["saliency_ref must be a JSON object"]
    allowed = {"tier", "model_id", "dataset_domain", "benchmark_auc", "artifact_path"}
    errs: list[str] = []
    extra = sorted(set(ref.keys()) - allowed)
    if extra:
        errs.append(f"saliency_ref contains unexpected keys: {extra}")
    if ref.get("tier") != TIER_2_LABEL:
        errs.append(f"saliency_ref.tier must be {TIER_2_LABEL!r}, got {ref.get('tier')!r}")
    if not _is_non_empty_str(ref.get("model_id")):
        errs.append("saliency_ref.model_id must be a non-empty string")
    if not _is_non_empty_str(ref.get("dataset_domain")):
        errs.append("saliency_ref.dataset_domain must be a non-empty string")
    if not _is_valid_auc(ref.get("benchmark_auc")):
        errs.append(f"saliency_ref.benchmark_auc must be null or finite float in [0, 1], got {ref.get('benchmark_auc')!r}")
    errs.extend(validate_safe_artifact_path(ref.get("artifact_path"), assets_root=assets_root))
    return errs


def run_saliency_adapter(
    backend_id: str,
    *,
    screenshot_path: pathlib.Path | None = None,
    out_dir: pathlib.Path | None = None,
    assets_root: pathlib.Path | None = None,
    registry: Mapping[str, Callable[[], SaliencyPlugin]] | None = None,
) -> dict[str, Any]:
    """Run an optional saliency backend, defaulting cleanly to NOT_RUN when backend=='none'."""
    if backend_id == "none":
        return {
            "status": "NOT_RUN",
            "tier": TIER_2_LABEL,
            "saliency_ref": None,
            "note": "No saliency ML backend configured (zero PyTorch bundled). System-1 saliency skipped honestly.",
        }
    reg = registry or {}
    if backend_id not in reg:
        raise ValueError(
            f"Unknown saliency backend {backend_id!r}. Built-in backends: ['none']. "
            "Register external plugins (e.g. DVSal/UMSI) via the adapter registry."
        )
    if screenshot_path is None or out_dir is None or assets_root is None:
        raise ValueError("screenshot_path, out_dir, and assets_root are required for non-'none' backends")
    plugin = reg[backend_id]()
    ref = plugin.predict(screenshot_path, out_dir, assets_root=assets_root)
    errs = validate_saliency_ref(ref, assets_root=assets_root)
    if errs:
        raise ValueError(f"Plugin {backend_id!r} returned invalid saliency_ref: {'; '.join(errs)}")
    return {
        "status": "OK",
        "tier": TIER_2_LABEL,
        "saliency_ref": ref,
        "note": "System-1 predictive saliency proxy only — NOT real eye tracking or System-2 task intent.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-NIE optional TIER_2 System-1 saliency adapter (stdlib only)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-backends", help="List built-in saliency backends")

    p_val = sub.add_parser("validate-ref", help="Validate a saliency_ref JSON file")
    p_val.add_argument("--input", required=True, type=pathlib.Path)
    p_val.add_argument("--assets-root", type=pathlib.Path, default=None)

    p_run = sub.add_parser("run", help="Run saliency adapter (default backend='none' -> NOT_RUN)")
    p_run.add_argument("--backend", default="none")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "list-backends":
            print(json.dumps({"backends": ["none"], "note": "Zero ML dependencies bundled."}, ensure_ascii=False))
            return 0
        if args.cmd == "validate-ref":
            obj = json.loads(args.input.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
            errs = validate_saliency_ref(obj, assets_root=args.assets_root)
            print(json.dumps({"verdict": "PASS" if not errs else "FAIL", "errors": errs}, ensure_ascii=False, indent=2, allow_nan=False))
            return 0 if not errs else 1
        if args.cmd == "run":
            res = run_saliency_adapter(args.backend)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"verdict": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
