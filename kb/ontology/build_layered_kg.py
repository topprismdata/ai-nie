#!/usr/bin/env python3
"""Compile, strictly validate, and interactively visualize AI-NIE's 4-layer
modular ontology stack:
  L0 Universal B2B UI & Decision  (b2b_ui_ontology.json)  --mounts--> AINIE-ONT-HEATMAP-V1
  L1 FMCG Industry                (fmcg_ontology.json)
  L2 Baijiu/Lujiu/Health-Spirit   (baijiu_extension.json)
  L3 Thin Company Adapter         (company_adapter.schema.json + adapters/*.json)

Grounded in Gruber (1993), Guarino (1998), and ISO/IEC 21838-2:2021 (BFO).
"""
from __future__ import annotations
import argparse
import html
import importlib.util
import json
import pathlib
import re
from typing import Any

from jsonschema import Draft202012Validator

REPO = pathlib.Path(__file__).resolve().parents[2]
ONT_DIR = REPO / "kb/ontology"
L0_PATH = ONT_DIR / "b2b_ui_ontology.json"
L1_PATH = ONT_DIR / "fmcg_ontology.json"
L2_PATH = ONT_DIR / "baijiu_extension.json"
ADAPTER_SCHEMA_PATH = ONT_DIR / "company_adapter.schema.json"
ADAPTERS_DIR = ONT_DIR / "adapters"
OUT_KG_PATH = ONT_DIR / "layered_knowledge_graph.json"

LAYER_RANK = {
    "L0_UNIVERSAL_B2B": 0,
    "L1_INDUSTRY_FMCG": 1,
    "L2_SUBINDUSTRY_BAIJIU": 2,
}
DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s<>\"']+$")
SESSION_CAUGHT_BAD_DOIS = {
    "10.1287/mksc.1080.0436",
    "10.1287/mksc.19.3.274.11797",
}
VALID_SHELL_MODES = {"FULL_COLLAPSIBLE", "FULL_FIXED", "EMBEDDED_IN_PORTAL", "STANDALONE_WALL"}


def _load(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _known_bad_dois() -> set[str]:
    bad = set(SESSION_CAUGHT_BAD_DOIS)
    tri_path = REPO / "tests/test_reference_integrity.py"
    if tri_path.exists():
        spec = importlib.util.spec_from_file_location("tri_bad", tri_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            bad.update(getattr(mod, "KNOWN_BAD_DOIS", ()))
    return bad


def build_layered_kg() -> dict[str, Any]:
    l0 = _load(L0_PATH)
    l1 = _load(L1_PATH)
    l2 = _load(L2_PATH)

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

    mounted: dict[str, Any] = {}
    for m in l0.get("mounted_sub_ontologies", []):
        mid = m["ontology_id"]
        mpath = REPO / m["path"]
        sub = _load(mpath) if mpath.exists() else {}
        mounted[mid] = {
            "path": m["path"],
            "node_types": sub.get("node_types", []),
            "note": m.get("note", ""),
        }

    return {
        "schema_version": "1.1.0",
        "kg_id": "AINIE-KG-LAYERED-V1",
        "layers": [
            {"id": l0["ontology_id"], "layer": l0["layer"], "extends": l0.get("extends")},
            {"id": l1["ontology_id"], "layer": l1["layer"], "extends": l1.get("extends")},
            {"id": l2["ontology_id"], "layer": l2["layer"], "extends": l2.get("extends")},
        ],
        "canonical_lifecycle_tiers": l1.get("canonical_lifecycle_tiers", []),
        "mounted_sub_ontologies": mounted,
        "evidence_classes": l0.get("evidence_classes", []),
        "necessity_enum": l0.get("necessity_enum", ["MUST", "SHOULD"]),
        "support_tier_enum": l0.get("support_tier_enum", []),
        "allowed_node_types": l0["node_types"],
        "allowed_predicates": l0["edge_predicates"],
        "nodes": nodes,
        "edges": edges,
    }


def validate_adapter(adapter: Any, schema: dict[str, Any], canonical_tiers: set[str]) -> list[str]:
    problems: list[str] = []
    if not isinstance(adapter, dict):
        return ["adapter root must be a JSON object"]
    validator = Draft202012Validator(schema)
    for err in sorted(validator.iter_errors(adapter), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        problems.append(f"adapter schema error at {loc}: {err.message}")
    if problems:
        return problems

    # Enforce uniqueness across territory codes, local names, and provinces
    seen_codes: set[int] = set()
    seen_names: set[str] = set()
    seen_provs: set[str] = set()
    for t in adapter.get("territory_mappings", []):
        if isinstance(t, dict):
            c, nm = t.get("code"), t.get("local_name")
            if c in seen_codes:
                problems.append(f"duplicate territory code: {c}")
            seen_codes.add(c)
            if nm in seen_names:
                problems.append(f"duplicate territory local_name: {nm}")
            seen_names.add(nm)
            for prov in t.get("provinces", []):
                if prov in seen_provs:
                    problems.append(f"duplicate province assignment: {prov}")
                seen_provs.add(prov)

    # Cross-check lifecycle aliases against L1 canonical tiers
    for k, v in (adapter.get("lifecycle_aliases") or {}).items():
        if canonical_tiers and v not in canonical_tiers:
            problems.append(f"lifecycle alias {k}->{v} not in L1 canonical_lifecycle_tiers")
    return problems


def _count_components(node_ids: set[str], edges: list[dict[str, Any]]) -> int:
    adj: dict[str, set[str]] = {nid: set() for nid in node_ids}
    for e in edges:
        f, t = e["from"], e["to"]
        if f in adj and t in adj:
            adj[f].add(t)
            adj[t].add(f)
    seen: set[str] = set()
    comps = 0
    for nid in node_ids:
        if nid in seen:
            continue
        comps += 1
        stack = [nid]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(adj[cur] - seen)
    return comps


def validate_layered_kg(check_disk_parity: bool = False, validate_adapters: bool = True) -> dict[str, Any]:
    kg = build_layered_kg()
    problems: list[str] = []

    allowed_types = set(kg["allowed_node_types"])
    allowed_preds = set(kg["allowed_predicates"])
    allowed_ev = set(kg["evidence_classes"])
    allowed_nec = set(kg["necessity_enum"])
    allowed_sup = set(kg["support_tier_enum"])
    bad_dois = _known_bad_dois()

    by_id: dict[str, dict[str, Any]] = {}
    dups: list[str] = []
    for n in kg["nodes"]:
        nid = n["id"]
        if nid in by_id:
            dups.append(nid)
        by_id[nid] = n
        if n["type"] not in allowed_types:
            problems.append(f"invalid node type: {nid} -> {n['type']}")

        if n["type"] == "EvidenceSource":
            ec = n.get("evidence_class")
            doi = n.get("doi")
            if ec not in allowed_ev:
                problems.append(f"invalid evidence_class: {nid} -> {ec}")
            if doi is not None:
                if not DOI_RE.match(str(doi)):
                    problems.append(f"malformed DOI: {nid} -> {doi}")
                if doi in bad_dois:
                    problems.append(f"banned/bad DOI: {nid} -> {doi}")
            if ec == "LITERATURE_VERIFIED_DOI" and not doi:
                problems.append(f"LITERATURE_VERIFIED_DOI missing DOI: {nid}")
            if ec in {"INDUSTRY_PRACTICE", "FOUNDATIONAL_TEXT_NO_DOI", "CASE_MEASURED_EVIDENCE"} and doi is not None:
                problems.append(f"{ec} must not carry DOI: {nid} -> {doi}")

        if n["type"] == "DesignRule":
            if n.get("necessity") not in allowed_nec:
                problems.append(f"invalid DesignRule necessity: {nid} -> {n.get('necessity')}")
            if n.get("support_tier") not in allowed_sup:
                problems.append(f"invalid DesignRule support_tier: {nid} -> {n.get('support_tier')}")

        rp = n.get("ref_path")
        if rp and not (REPO / rp).exists():
            problems.append(f"missing ref_path: {nid} -> {rp}")

    if dups:
        problems.append(f"duplicate node ids: {dups}")

    # Verify acyclic exact layer chain L0 <- L1 <- L2
    layer_map = {l["id"]: l["extends"] for l in kg["layers"]}
    for lid, ext in layer_map.items():
        if ext is not None and ext not in layer_map:
            problems.append(f"broken extends: {lid} -> {ext}")
        # cycle check
        visited: set[str] = set()
        cur: str | None = lid
        while cur is not None:
            if cur in visited:
                problems.append(f"inheritance cycle detected at {cur}")
                break
            visited.add(cur)
            cur = layer_map.get(cur)

    # Verify mounted sub-ontologies exist
    for sub_id, meta in kg["mounted_sub_ontologies"].items():
        if not (REPO / meta["path"]).exists():
            problems.append(f"missing mounted sub-ontology: {sub_id} ({meta['path']})")

    dangling: list[dict[str, Any]] = []
    invalid_preds: list[dict[str, Any]] = []
    reverse_edges: list[dict[str, Any]] = []
    anachronistic: list[dict[str, Any]] = []
    degree: dict[str, int] = {nid: 0 for nid in by_id}
    rules_with_ev: set[str] = set()
    used_preds: set[str] = set()

    for e in kg["edges"]:
        f, t, p = e["from"], e["to"], e["predicate"]
        used_preds.add(p)
        if p not in allowed_preds:
            invalid_preds.append(e)
            problems.append(f"invalid predicate: {p}")
        if f not in by_id or t not in by_id:
            dangling.append(e)
            problems.append(f"dangling edge: {f} -[{p}]-> {t}")
            continue
        degree[f] += 1
        degree[t] += 1
        fn, tn = by_id[f], by_id[t]
        # Prevent lower-layer dependency leaks (L0 -> L1/L2, L1 -> L2)
        if LAYER_RANK.get(fn["layer"], 9) < LAYER_RANK.get(tn["layer"], 9):
            reverse_edges.append(e)
            problems.append(f"reverse cross-layer edge: {f}({fn['layer']}) -[{p}]-> {t}({tn['layer']})")
        # Temporal sanity: older EvidenceSource cannot be SUPPORTED_BY newer EvidenceSource
        if fn["type"] == "EvidenceSource" and tn["type"] == "EvidenceSource" and p == "SUPPORTED_BY":
            fy, ty = fn.get("year"), tn.get("year")
            if isinstance(fy, int) and isinstance(ty, int) and fy < ty:
                anachronistic.append(e)
                problems.append(f"anachronistic SUPPORTED_BY: {f}({fy}) -> {t}({ty})")
        if fn["type"] == "DesignRule" and p == "SUPPORTED_BY":
            rules_with_ev.add(f)

    orphans = sorted([nid for nid, deg in degree.items() if deg == 0])
    if orphans:
        problems.append(f"orphan nodes: {orphans}")

    rules_missing_ev = sorted(
        nid for nid, n in by_id.items() if n["type"] == "DesignRule" and nid not in rules_with_ev
    )
    if rules_missing_ev:
        problems.append(f"DesignRule missing SUPPORTED_BY: {rules_missing_ev}")

    # Validate L3 adapters
    adapter_problems: list[str] = []
    if validate_adapters and ADAPTER_SCHEMA_PATH.exists() and ADAPTERS_DIR.exists():
        schema = _load(ADAPTER_SCHEMA_PATH)
        canonical_tiers = set(kg["canonical_lifecycle_tiers"])
        for apath in sorted(ADAPTERS_DIR.glob("*.json")):
            for msg in validate_adapter(_load(apath), schema, canonical_tiers):
                adapter_problems.append(f"{apath.name}: {msg}")
        problems.extend(adapter_problems)

    disk_stale = False
    if check_disk_parity:
        if not OUT_KG_PATH.exists() or _load(OUT_KG_PATH) != kg:
            disk_stale = True
            problems.append("layered_knowledge_graph.json is stale or missing; run --build")

    used_types = {n["type"] for n in by_id.values()}
    unused_types = sorted(allowed_types - used_types)
    unused_preds = sorted(allowed_preds - used_preds)
    components = _count_components(set(by_id), kg["edges"])

    return {
        "verdict": "PASS" if not problems else "FAIL",
        "node_count": len(by_id),
        "edge_count": len(kg["edges"]),
        "connected_components": components,
        "duplicate_ids": dups,
        "dangling_edges": dangling,
        "invalid_predicates": invalid_preds,
        "reverse_cross_layer_edges": reverse_edges,
        "anachronistic_edges": anachronistic,
        "orphan_nodes": orphans,
        "rules_missing_evidence": rules_missing_ev,
        "adapter_problems": adapter_problems,
        "disk_stale": disk_stale,
        "unused_node_types": unused_types,
        "unused_predicates": unused_preds,
        "problems": problems,
    }


def check_shell_viewport_conflict(
    shell_mode: str,
    viewport_width: int,
    left_sidebar_px: int,
    persistent_right_drawer_px: int,
    host_sidebar_px: int = 0,
) -> dict[str, Any]:
    """Check L0 horizontal width budget constraint with strict shell_mode & bounds checks."""
    if shell_mode not in VALID_SHELL_MODES:
        raise ValueError(f"invalid shell_mode: {shell_mode}")
    if viewport_width <= 0 or left_sidebar_px < 0 or persistent_right_drawer_px < 0 or host_sidebar_px < 0:
        raise ValueError("pixel dimensions must be non-negative (viewport_width > 0)")

    l0 = _load(L0_PATH)
    budget = l0["shell_width_budget"]
    min_canvas = int(budget["min_canvas_px"])
    fixed_min = int(budget["default_sidebar_fixed_px"])
    collapsed_min = int(budget["default_sidebar_collapsed_px"])
    violations: list[str] = []

    if shell_mode == "FULL_FIXED" and left_sidebar_px < fixed_min:
        violations.append(f"FULL_FIXED requires left_sidebar_px >= {fixed_min} (got {left_sidebar_px})")
    if shell_mode == "FULL_COLLAPSIBLE" and left_sidebar_px < collapsed_min:
        violations.append(f"FULL_COLLAPSIBLE requires left_sidebar_px >= {collapsed_min} (got {left_sidebar_px})")
    if shell_mode == "STANDALONE_WALL" and left_sidebar_px != 0:
        violations.append(f"STANDALONE_WALL requires left_sidebar_px == 0 (got {left_sidebar_px})")
    if shell_mode == "EMBEDDED_IN_PORTAL":
        if left_sidebar_px != 0:
            violations.append("EMBEDDED_IN_PORTAL must declare host width via host_sidebar_px, not left_sidebar_px")
        if host_sidebar_px <= 0:
            violations.append("EMBEDDED_IN_PORTAL requires host_sidebar_px > 0")
    elif host_sidebar_px != 0:
        violations.append(f"{shell_mode} must have host_sidebar_px == 0 (got {host_sidebar_px})")

    effective_sidebar = left_sidebar_px + host_sidebar_px
    remaining = viewport_width - effective_sidebar - persistent_right_drawer_px
    if remaining < min_canvas:
        violations.append(f"remaining canvas {remaining}px < {min_canvas}px minimum")

    return {
        "status": "CONFLICT" if violations else "PASS",
        "shell_mode": shell_mode,
        "viewport_width": viewport_width,
        "left_sidebar_px": left_sidebar_px,
        "host_sidebar_px": host_sidebar_px,
        "persistent_right_drawer_px": persistent_right_drawer_px,
        "remaining_canvas_px": remaining,
        "min_canvas_px": min_canvas,
        "violations": violations,
    }


def export_html(out_path: pathlib.Path, allow_fail: bool = False) -> None:
    kg = build_layered_kg()
    res = validate_layered_kg(validate_adapters=True)
    if res["verdict"] != "PASS" and not allow_fail:
        raise ValueError(f"Refusing to export invalid KG: {res['problems']}")

    layer_order = ["L0_UNIVERSAL_B2B", "L1_INDUSTRY_FMCG", "L2_SUBINDUSTRY_BAIJIU"]
    layer_colors = {
        "L0_UNIVERSAL_B2B": "#1D4ED8",
        "L1_INDUSTRY_FMCG": "#047857",
        "L2_SUBINDUSTRY_BAIJIU": "#C8282B",
    }
    cols_x = {"L0_UNIVERSAL_B2B": 150, "L1_INDUSTRY_FMCG": 550, "L2_SUBINDUSTRY_BAIJIU": 950}
    grouped: dict[str, list[dict[str, Any]]] = {k: [] for k in layer_order}
    for n in kg["nodes"]:
        grouped.setdefault(n["layer"], []).append(n)

    pos: dict[str, tuple[float, float]] = {}
    max_rows = max(len(v) for v in grouped.values())
    row_h = 28
    svg_h = max(620, 80 + max_rows * row_h)
    for lk, items in grouped.items():
        x = cols_x.get(lk, 550)
        for idx, n in enumerate(items):
            pos[n["id"]] = (x, 60 + idx * row_h)

    edge_lines = []
    for e in kg["edges"]:
        if e["from"] not in pos or e["to"] not in pos:
            continue
        x1, y1 = pos[e["from"]]
        x2, y2 = pos[e["to"]]
        mx = (x1 + x2) / 2
        cls = "cross" if kg["nodes"] and abs(x1 - x2) > 50 else "intra"
        d = f"M{x1:.0f},{y1:.0f} Q{mx:.0f},{(y1+y2)/2 - (18 if cls=='cross' else 0):.0f} {x2:.0f},{y2:.0f}"
        edge_lines.append(
            f'<path class="edge {cls}" data-from="{html.escape(e["from"])}" '
            f'data-to="{html.escape(e["to"])}" data-pred="{html.escape(e["predicate"])}" d="{d}"/>'
        )

    node_payload = json.dumps(
        {
            n["id"]: {
                "id": n["id"],
                "layer": n["layer"],
                "type": n["type"],
                "label": str(n.get("name_zh") or n.get("title") or n["id"]),
                "doi": n.get("doi"),
                "evidence_class": n.get("evidence_class"),
                "necessity": n.get("necessity"),
                "support_tier": n.get("support_tier"),
            }
            for n in kg["nodes"]
        },
        ensure_ascii=False,
    ).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")

    node_els = []
    for n in kg["nodes"]:
        x, y = pos[n["id"]]
        col = layer_colors.get(n["layer"], "#475569")
        lbl = str(n.get("name_zh") or n.get("title") or n["id"])
        short = lbl[:22] + ("…" if len(lbl) > 22 else "")
        node_els.append(
            f'<g class="node" data-id="{html.escape(n["id"])}" transform="translate({x:.0f},{y:.0f})">'
            f'<rect x="-125" y="-10" width="250" height="20" rx="10" fill="#fff" stroke="{col}" stroke-width="1.3"/>'
            f'<circle cx="-112" cy="0" r="4" fill="{col}"/>'
            f'<text x="-102" y="4" font-size="10.5" fill="#0F172A">{html.escape(short)}</text></g>'
        )

    layers_summary = " → ".join(html.escape(str(l["id"])) for l in kg["layers"])
    mounted_summary = ", ".join(html.escape(str(k)) for k in kg["mounted_sub_ontologies"].keys()) or "无"
    doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{html.escape(str(kg['kg_id']))}</title>
<style>
  body{{font-family:-apple-system,PingFang SC,sans-serif;margin:0;background:#F1F5F9;color:#0F172A;display:grid;grid-template-columns:1fr 310px;height:100vh;overflow:hidden}}
  .stage{{overflow:auto;padding:16px 20px}}
  h1{{margin:0 0 4px;font-size:19px}} .meta{{color:#475569;font-size:12px;margin-bottom:10px}}
  svg{{background:#fff;border-radius:14px;box-shadow:0 4px 20px rgba(15,23,42,.06);width:1120px;height:{svg_h}px;display:block}}
  .edge{{fill:none;stroke:#CBD5E1;stroke-width:1.05;opacity:.55;transition:all .12s}}
  .edge.cross{{stroke:#94A3B8;stroke-dasharray:3,2}}
  .edge.hi{{stroke:#C8282B;stroke-width:2.1;opacity:1}}
  .node{{cursor:pointer}} .node:hover rect{{fill:#FFF1F2}} .node.sel rect{{stroke-width:2.5;fill:#FFF1F2}}
  aside{{background:#fff;border-left:1px solid #E2E8F0;padding:18px;overflow:auto;font-size:12.5px;line-height:1.55}}
  code{{background:#F1F5F9;padding:1px 5px;border-radius:4px;font-size:11.5px}}
  .tag{{display:inline-block;padding:2px 8px;border-radius:99px;font-size:11px;font-weight:600;background:#EFF6FF;color:#1D4ED8;margin:2px 4px 2px 0}}
  a{{color:#1D4ED8}}
</style></head><body>
<div class="stage">
  <h1>{html.escape(str(kg['kg_id']))} — 四层模块化本体交互图谱</h1>
  <div class="meta">继承链：{layers_summary} · 挂载子本体：{mounted_summary} ·
  节点 {res['node_count']} · 边 {res['edge_count']} · 连通分量 {res['connected_components']} · 校验：<b>{html.escape(str(res['verdict']))}</b></div>
  <svg viewBox="0 0 1120 {svg_h}" role="img" aria-label="AI-NIE 四层本体知识图谱">
    <text x="150" y="28" text-anchor="middle" font-size="13" font-weight="700" fill="#1D4ED8">L0 · 通用 2B 层</text>
    <text x="550" y="28" text-anchor="middle" font-size="13" font-weight="700" fill="#047857">L1 · 快消通用层</text>
    <text x="950" y="28" text-anchor="middle" font-size="13" font-weight="700" fill="#C8282B">L2 · 白酒/露酒/保健酒</text>
    <g id="edges">{''.join(edge_lines)}</g>
    <g id="nodes">{''.join(node_els)}</g>
  </svg>
</div>
<aside id="insp"><b>节点检视器</b><p style="color:#64748B">点击左侧任意节点查看层级、类型、证据来源、DOI 与上下游边。</p></aside>
<script>
const NODES = {node_payload};
const insp = document.getElementById('insp');
document.querySelectorAll('.node').forEach(g => g.addEventListener('click', () => {{
  const id = g.dataset.id, n = NODES[id];
  document.querySelectorAll('.node').forEach(x => x.classList.toggle('sel', x === g));
  const out = [], inc = [];
  document.querySelectorAll('.edge').forEach(e => {{
    const m = e.dataset.from === id || e.dataset.to === id;
    e.classList.toggle('hi', m);
    if (e.dataset.from === id) out.push(e.dataset.pred + ' → ' + e.dataset.to);
    if (e.dataset.to === id) inc.push(e.dataset.from + ' → ' + e.dataset.pred);
  }});
  insp.textContent = '';
  const h3 = document.createElement('h3');
  h3.style.margin = '0 0 6px';
  h3.textContent = n.id || '';
  insp.appendChild(h3);
  const tagBox = document.createElement('div');
  [n.layer, n.type, n.evidence_class, n.necessity, n.support_tier].filter(Boolean).forEach(t => {{
    const sp = document.createElement('span');
    sp.className = 'tag';
    sp.textContent = String(t);
    tagBox.appendChild(sp);
  }});
  insp.appendChild(tagBox);
  const lp = document.createElement('p');
  lp.textContent = n.label || '';
  insp.appendChild(lp);
  if (n.doi && /^10\\.\\d{{4,9}}\\/[^\\s<>"']+$/.test(String(n.doi))) {{
    const dp = document.createElement('p');
    dp.appendChild(document.createTextNode('DOI：'));
    const a = document.createElement('a');
    a.href = 'https://doi.org/' + String(n.doi).split('/').map(encodeURIComponent).join('/');
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.textContent = String(n.doi);
    dp.appendChild(a);
    insp.appendChild(dp);
  }}
  const mkList = (title, items) => {{
    const b = document.createElement('b');
    b.textContent = title + ' (' + items.length + ')';
    insp.appendChild(b);
    const ul = document.createElement('ul');
    items.forEach(x => {{
      const li = document.createElement('li');
      const code = document.createElement('code');
      code.textContent = x;
      li.appendChild(code);
      ul.appendChild(li);
    }});
    insp.appendChild(ul);
  }};
  mkList('出边', out);
  mkList('入边', inc);
}}));
</script></body></html>"""
    out_path.write_text(doc, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="Write layered_knowledge_graph.json")
    ap.add_argument("--check", action="store_true", help="Verify layered_knowledge_graph.json matches source")
    ap.add_argument("--export-html", type=pathlib.Path, default=None)
    args = ap.parse_args()

    res = validate_layered_kg(check_disk_parity=args.check)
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
