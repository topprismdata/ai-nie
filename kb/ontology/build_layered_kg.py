#!/usr/bin/env python3
"""Compile, validate, and visualize AI-NIE's 4-layer modular ontology stack:
  L0 Universal B2B UI & Decision (b2b_ui_ontology.json)  --mounts--> AINIE-ONT-HEATMAP-V1
  L1 FMCG Industry               (fmcg_ontology.json)
  L2 Baijiu / Health-Spirit      (baijiu_extension.json)
  L3 Thin Company Adapter        (company_adapter.schema.json + adapters/*.json)

Grounded in Gruber (1993), Guarino (1998), and ISO/IEC 21838-2:2021 (BFO).
"""
from __future__ import annotations
import argparse
import html
import json
import pathlib
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[2]
ONT_DIR = REPO / "kb/ontology"
L0_PATH = ONT_DIR / "b2b_ui_ontology.json"
L1_PATH = ONT_DIR / "fmcg_ontology.json"
L2_PATH = ONT_DIR / "baijiu_extension.json"
HEATMAP_ONT_PATH = ONT_DIR / "heatmap_ontology.json"
OUT_KG_PATH = ONT_DIR / "layered_knowledge_graph.json"


def _load(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_layered_kg() -> dict[str, Any]:
    l0 = _load(L0_PATH)
    l1 = _load(L1_PATH)
    l2 = _load(L2_PATH)
    hm = _load(HEATMAP_ONT_PATH)

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    for doc in (l0, l1, l2):
        layer_tag = doc["layer"]
        ont_id = doc["ontology_id"]
        for n in doc.get("nodes", []):
            entry = dict(n)
            entry["layer"] = layer_tag
            entry["source_ontology"] = ont_id
            nodes.append(entry)
        for e in doc.get("edges", []):
            ee = dict(e)
            ee["source_ontology"] = ont_id
            edges.append(ee)

    return {
        "schema_version": "1.0.0",
        "kg_id": "AINIE-KG-LAYERED-V1",
        "layers": [
            {"id": l0["ontology_id"], "layer": l0["layer"], "extends": None},
            {"id": l1["ontology_id"], "layer": l1["layer"], "extends": l1.get("extends")},
            {"id": l2["ontology_id"], "layer": l2["layer"], "extends": l2.get("extends")},
        ],
        "mounted_sub_ontologies": {
            hm["ontology_id"]: {
                "path": "kb/ontology/heatmap_ontology.json",
                "node_types": hm.get("node_types", []),
            }
        },
        "allowed_node_types": l0["node_types"],
        "allowed_predicates": l0["edge_predicates"],
        "nodes": nodes,
        "edges": edges,
    }


def validate_layered_kg() -> dict[str, Any]:
    kg = build_layered_kg()
    problems: list[str] = []

    allowed_types = set(kg["allowed_node_types"])
    allowed_preds = set(kg["allowed_predicates"])

    seen: set[str] = set()
    dups: list[str] = []
    for n in kg["nodes"]:
        nid = n["id"]
        if nid in seen:
            dups.append(nid)
        seen.add(nid)
        if n["type"] not in allowed_types:
            problems.append(f"invalid node type: {nid} -> {n['type']}")

    if dups:
        problems.append(f"duplicate node ids: {dups}")

    # Verify inheritance chain
    layer_ids = {l["id"] for l in kg["layers"]}
    for l in kg["layers"]:
        ext = l["extends"]
        if ext is not None and ext not in layer_ids:
            problems.append(f"broken extends: {l['id']} -> {ext}")

    # Verify mounted sub-ontology files exist
    for sub_id, meta in kg["mounted_sub_ontologies"].items():
        if not (REPO / meta["path"]).exists():
            problems.append(f"missing mounted sub-ontology: {sub_id} ({meta['path']})")

    dangling: list[dict[str, Any]] = []
    invalid_preds: list[dict[str, Any]] = []
    degree: dict[str, int] = {nid: 0 for nid in seen}

    for e in kg["edges"]:
        f, t, p = e["from"], e["to"], e["predicate"]
        if p not in allowed_preds:
            invalid_preds.append(e)
            problems.append(f"invalid predicate: {p}")
        if f not in seen or t not in seen:
            dangling.append(e)
            problems.append(f"dangling edge: {f} -[{p}]-> {t}")
        else:
            degree[f] += 1
            degree[t] += 1

    orphans = sorted([nid for nid, deg in degree.items() if deg == 0])
    if orphans:
        problems.append(f"orphan nodes: {orphans}")

    return {
        "verdict": "PASS" if not problems else "FAIL",
        "node_count": len(seen),
        "edge_count": len(kg["edges"]),
        "duplicate_ids": dups,
        "dangling_edges": dangling,
        "invalid_predicates": invalid_preds,
        "orphan_nodes": orphans,
        "problems": problems,
    }


def check_shell_viewport_conflict(
    shell_mode: str,
    viewport_width: int,
    left_sidebar_px: int,
    persistent_right_drawer_px: int,
) -> dict[str, Any]:
    """Check L0 horizontal width budget constraint for AppShell + Drawer combinations."""
    l0 = _load(L0_PATH)
    min_canvas = int(l0["shell_width_budget"]["min_canvas_px"])
    remaining = viewport_width - left_sidebar_px - persistent_right_drawer_px
    status = "CONFLICT" if remaining < min_canvas else "PASS"
    return {
        "status": status,
        "shell_mode": shell_mode,
        "viewport_width": viewport_width,
        "left_sidebar_px": left_sidebar_px,
        "persistent_right_drawer_px": persistent_right_drawer_px,
        "remaining_canvas_px": remaining,
        "min_canvas_px": min_canvas,
    }


def export_html(out_path: pathlib.Path) -> None:
    kg = build_layered_kg()
    res = validate_layered_kg()
    layer_colors = {
        "L0_UNIVERSAL_B2B": "#1D4ED8",
        "L1_INDUSTRY_FMCG": "#047857",
        "L2_SUBINDUSTRY_BAIJIU": "#C8282B",
    }
    rows = "\n".join(
        f"<tr><td><span class='badge' style='background:{layer_colors.get(n['layer'], '#475569')}'>"
        f"{html.escape(n['layer'])}</span></td>"
        f"<td><code>{html.escape(n['id'])}</code></td>"
        f"<td>{html.escape(n['type'])}</td>"
        f"<td>{html.escape(n.get('name_zh') or n.get('title', ''))}</td></tr>"
        for n in kg["nodes"]
    )
    layers_summary = " → ".join(html.escape(l["id"]) for l in kg["layers"])
    doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{kg['kg_id']}</title>
<style>
  body{{font-family:-apple-system,PingFang SC,sans-serif;margin:28px;color:#0F172A;background:#F8FAFC}}
  h1{{margin:0 0 6px;font-size:22px}} .meta{{color:#475569;margin-bottom:18px;font-size:13px}}
  .badge{{color:#fff;padding:2px 8px;border-radius:99px;font-size:11px;font-weight:600;white-space:nowrap}}
  table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 16px rgba(15,23,42,.06)}}
  th,td{{padding:9px 12px;border-bottom:1px solid #E2E8F0;text-align:left;font-size:12.5px}}
  th{{background:#F1F5F9;font-weight:700}} code{{font-size:12px;color:#0F172A}}
</style></head><body>
<h1>{kg['kg_id']} — AI-NIE 四层模块化本体图谱</h1>
<div class="meta">继承链：{layers_summary} · 挂载子本体：AINIE-ONT-HEATMAP-V1 ·
节点 {res['node_count']} · 边 {res['edge_count']} · 校验状态：<b>{res['verdict']}</b></div>
<table><thead><tr><th>层级</th><th>ID</th><th>类型</th><th>中文名称 / 文献标题</th></tr></thead>
<tbody>{rows}</tbody></table></body></html>"""
    out_path.write_text(doc, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="Write layered_knowledge_graph.json")
    ap.add_argument("--export-html", type=pathlib.Path, default=None)
    args = ap.parse_args()

    res = validate_layered_kg()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if res["verdict"] != "PASS":
        return 1
    if args.build:
        OUT_KG_PATH.write_text(json.dumps(build_layered_kg(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {OUT_KG_PATH}")
    if args.export_html:
        export_html(args.export_html)
        print(f"Exported {args.export_html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
