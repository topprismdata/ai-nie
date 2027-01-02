#!/usr/bin/env python3
"""Validate the AI-NIE Heatmap Ontology & Knowledge Graph, compute CIEDE2000 (ΔE00)
diagnostics (Sharma, Wu & Dalal 2005), and optionally export a self-contained
interactive HTML knowledge graph visualization.
"""
from __future__ import annotations
import argparse, importlib.util, json, math, pathlib, re
from typing import Iterable

REPO = pathlib.Path(__file__).resolve().parents[2]
ONT_PATH = REPO / "kb/ontology/heatmap_ontology.json"
KG_PATH = REPO / "kb/ontology/heatmap_knowledge_graph.json"
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s<>\"']+$")


SESSION_CAUGHT_BAD_DOIS = {
    "10.1287/mksc.1080.0436",
    "10.1287/mksc.19.3.274.11797",
}


def _known_bad_dois() -> set[str]:
    bad = set(SESSION_CAUGHT_BAD_DOIS)
    tri_path = REPO / "tests/test_reference_integrity.py"
    if tri_path.exists():
        spec = importlib.util.spec_from_file_location("tri_hm_bad", tri_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            bad.update(getattr(mod, "KNOWN_BAD_DOIS", ()))
    return bad


# ---------------------------------------------------------------- CIEDE2000 (ΔE00)
def _srgb_to_lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    r, g, b = (_srgb_to_lin(v) for v in rgb)
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b) / 1.00000
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)
    return (116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z)))


def ciede2000(lab1: tuple[float, float, float], lab2: tuple[float, float, float]) -> float:
    """Exact CIEDE2000 implementation per Sharma, Wu & Dalal (2005), doi:10.1002/col.20070."""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    C_bar = 0.5 * (C1 + C2)
    C_bar7 = C_bar ** 7
    G = 0.5 * (1.0 - math.sqrt(C_bar7 / (C_bar7 + 25.0 ** 7)))
    a1p = (1.0 + G) * a1
    a2p = (1.0 + G) * a2
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)

    def _hp(b: float, ap: float) -> float:
        if b == 0.0 and ap == 0.0:
            return 0.0
        deg = math.degrees(math.atan2(b, ap))
        return deg + 360.0 if deg < 0.0 else deg

    h1p = _hp(b1, a1p)
    h2p = _hp(b2, a2p)
    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0.0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180.0:
        dhp = h2p - h1p
    elif h2p - h1p > 180.0:
        dhp = (h2p - h1p) - 360.0
    else:
        dhp = (h2p - h1p) + 360.0
    dHp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(0.5 * dhp))

    Lp_bar = 0.5 * (L1 + L2)
    Cp_bar = 0.5 * (C1p + C2p)
    if C1p * C2p == 0.0:
        hp_bar = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        hp_bar = 0.5 * (h1p + h2p)
    elif (h1p + h2p) < 360.0:
        hp_bar = 0.5 * (h1p + h2p + 360.0)
    else:
        hp_bar = 0.5 * (h1p + h2p - 360.0)

    T = (1.0
         - 0.17 * math.cos(math.radians(hp_bar - 30.0))
         + 0.24 * math.cos(math.radians(2.0 * hp_bar))
         + 0.32 * math.cos(math.radians(3.0 * hp_bar + 6.0))
         - 0.20 * math.cos(math.radians(4.0 * hp_bar - 63.0)))
    dTheta = 30.0 * math.exp(-(((hp_bar - 275.0) / 25.0) ** 2))
    Cp_bar7 = Cp_bar ** 7
    RC = 2.0 * math.sqrt(Cp_bar7 / (Cp_bar7 + 25.0 ** 7))
    SL = 1.0 + (0.015 * ((Lp_bar - 50.0) ** 2)) / math.sqrt(20.0 + ((Lp_bar - 50.0) ** 2))
    SC = 1.0 + 0.045 * Cp_bar
    SH = 1.0 + 0.015 * Cp_bar * T
    RT = -math.sin(math.radians(2.0 * dTheta)) * RC
    return math.sqrt(
        (dLp / SL) ** 2
        + (dCp / SC) ** 2
        + (dHp / SH) ** 2
        + RT * (dCp / SC) * (dHp / SH)
    )


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    if not isinstance(h, str) or not HEX_COLOR_RE.fullmatch(h):
        raise ValueError(f"invalid 6-digit hex color: {h!r}")
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def audit_ramp(hex_stops: Iterable[str], basemap_hex: str | None = None) -> dict:
    """Compute CIEDE2000 perceptual steps, L* monotonicity, step uniformity ratio,
    and optional basemap figure-ground ΔE00 separation."""
    stops = list(hex_stops)
    labs = [rgb_to_lab(hex_to_rgb(h)) for h in stops]
    Ls = [l[0] for l in labs]
    dLs = [round(Ls[i] - Ls[i - 1], 2) for i in range(1, len(Ls))]
    dEs = [round(ciede2000(labs[i - 1], labs[i]), 2) for i in range(1, len(labs))]
    monotone_down = bool(dLs) and all(x < 0 for x in dLs)
    monotone_up = bool(dLs) and all(x > 0 for x in dLs)
    if dLs:
        min_abs = min(abs(x) for x in dLs)
        max_abs = max(abs(x) for x in dLs)
        uniformity_ratio = round(max_abs / min_abs, 2) if min_abs > 0 else float("inf")
    else:
        uniformity_ratio = 0.0
    out = {
        "stops": stops,
        "L_star": [round(x, 1) for x in Ls],
        "delta_L": dLs,
        "delta_E00": dEs,
        "monotone_L": monotone_down or monotone_up,
        "L_step_ratio": uniformity_ratio,
        "min_delta_E00": min(dEs) if dEs else 0.0,
    }
    if basemap_hex:
        b_lab = rgb_to_lab(hex_to_rgb(basemap_hex))
        sep = [round(ciede2000(b_lab, l), 2) for l in labs]
        out["basemap_hex"] = basemap_hex
        out["basemap_delta_E00"] = sep
        out["min_basemap_delta_E00"] = min(sep)
    return out


# ---------------------------------------------------------------- KG validation
def validate_kg(ont: dict | None = None, kg: dict | None = None) -> dict:
    ont = json.loads(ONT_PATH.read_text(encoding="utf-8")) if ont is None else ont
    kg = json.loads(KG_PATH.read_text(encoding="utf-8")) if kg is None else kg
    if not isinstance(ont, dict) or not isinstance(kg, dict):
        return {"verdict": "FAIL", "node_count": 0, "edge_count": 0, "problems": ["MALFORMED_ROOT"]}
    node_types = set(ont.get("node_types", []))
    preds = set(ont.get("edge_predicates", []))
    bad_dois = _known_bad_dois()
    ids: dict[str, dict] = {}
    problems = []
    for n in kg.get("nodes", []):
        if not isinstance(n, dict) or not isinstance(n.get("id"), str) or not isinstance(n.get("type"), str):
            problems.append(f"MALFORMED_NODE:{n!r}")
            continue
        nid = n["id"]
        if nid in ids:
            problems.append(f"DUPLICATE_NODE:{nid}")
        if n["type"] not in node_types:
            problems.append(f"BAD_NODE_TYPE:{nid}:{n['type']}")
        doi = n.get("doi")
        if doi is not None:
            if not isinstance(doi, str) or not DOI_RE.fullmatch(doi):
                problems.append(f"MALFORMED_DOI:{nid}:{doi}")
            elif doi in bad_dois:
                problems.append(f"BANNED_DOI:{nid}:{doi}")
        ids[nid] = n
    deg = {nid: 0 for nid in ids}
    seen_edges: set[tuple[str, str, str]] = set()
    for e in kg.get("edges", []):
        if (
            not isinstance(e, dict)
            or not isinstance(e.get("src"), str)
            or not isinstance(e.get("pred"), str)
            or not isinstance(e.get("dst"), str)
        ):
            problems.append(f"MALFORMED_EDGE:{e!r}")
            continue
        src, pred, dst = e["src"], e["pred"], e["dst"]
        if src == dst:
            problems.append(f"SELF_LOOP:{src}:{pred}")
        ekey = (src, pred, dst)
        if ekey in seen_edges:
            problems.append(f"DUPLICATE_EDGE:{src}:{pred}:{dst}")
        seen_edges.add(ekey)
        if src not in ids:
            problems.append(f"MISSING_SRC:{src}")
        if dst not in ids:
            problems.append(f"MISSING_DST:{dst}")
        if pred not in preds:
            problems.append(f"BAD_PRED:{pred}")
        if src in deg:
            deg[src] += 1
        if dst in deg:
            deg[dst] += 1
    orphans = [nid for nid, d in deg.items() if d == 0]
    if orphans:
        problems.append(f"ORPHAN_NODES:{orphans}")
    return {
        "verdict": "PASS" if not problems else "FAIL",
        "node_count": len(ids),
        "edge_count": len(kg.get("edges", [])),
        "problems": problems,
    }


def export_html(out_path: pathlib.Path) -> None:
    kg = json.loads(KG_PATH.read_text())
    colors = {
        "HeatmapFamily": "#1D64B5",
        "DataSemantics": "#0F766E",
        "ColorScale": "#B45309",
        "ClassificationMethod": "#6D28D9",
        "PerceptualRule": "#15803D",
        "AntiPattern": "#B91C1C",
        "EvidenceSource": "#334155",
        "DiagnosticMetric": "#0369A1",
        "CaseFinding": "#C2410C",
    }
    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<title>AI-NIE Heatmap Ontology & Knowledge Graph</title>
<style>
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:#0F172A; color:#E2E8F0; display:flex; height:100vh; overflow:hidden; }}
  #left {{ flex:1; position:relative; }}
  #panel {{ width:340px; background:#1E293B; border-left:1px solid #334155; padding:18px; overflow:auto; }}
  h1 {{ font-size:15px; margin:0 0 8px; }}
  .legend {{ position:absolute; top:12px; left:12px; background:rgba(15,23,42,.88); border:1px solid #334155; border-radius:8px; padding:10px 12px; font-size:12px; display:flex; flex-wrap:wrap; gap:8px; max-width:680px; }}
  .dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:4px; vertical-align:middle; }}
  svg {{ width:100%; height:100%; cursor:grab; }}
  .edge {{ stroke:#475569; stroke-opacity:.55; stroke-width:1.2; }}
  .node text {{ font-size:10px; fill:#E2E8F0; pointer-events:none; text-anchor:middle; }}
  .node circle {{ stroke:#0F172A; stroke-width:1.5; cursor:pointer; }}
  .node.sel circle {{ stroke:#FDE047; stroke-width:3; }}
  .badge {{ display:inline-block; font-size:11px; padding:2px 7px; border-radius:4px; background:#334155; margin-bottom:8px; }}
  .kv {{ font-size:12px; line-height:1.55; color:#CBD5E1; }}
  a {{ color:#7DD3FC; }}
  ul {{ padding-left:16px; margin:6px 0; }}
</style></head><body>
<div id="left"><div class="legend" id="legend"></div><svg id="g"></svg></div>
<div id="panel"><h1>AI-NIE 热力图本体与知识图谱</h1><div class="kv" id="info">点击任意节点查看定义、关系、验证 DOI 与劲牌实测映射。</div></div>
<script>
const KG = {json.dumps(kg, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")};
const COLORS = {json.dumps(colors).replace("<", "\\u003c")};
const legend = document.getElementById("legend");
Object.entries(COLORS).forEach(([t,c]) => {{
  const s = document.createElement("span");
  const dot = document.createElement("i");
  dot.className = "dot";
  dot.style.background = c;
  s.appendChild(dot);
  s.appendChild(document.createTextNode(t));
  legend.appendChild(s);
}});
const svg = document.getElementById("g");
const W = Math.max(900, window.innerWidth - 340), H = Math.max(680, window.innerHeight);
const types = Object.keys(COLORS);
const nodes = KG.nodes.map((n, i) => {{
  const ti = types.indexOf(n.type);
  const angle = (i / KG.nodes.length) * Math.PI * 2;
  const r = 130 + (ti % 3) * 115;
  return Object.assign({{ x: W/2 + Math.cos(angle)*r, y: H/2 + Math.sin(angle)*r, vx:0, vy:0 }}, n);
}});
const byId = Object.fromEntries(nodes.map(n => [n.id, n]));
// Simple deterministic force layout
for (let step = 0; step < 260; step++) {{
  for (let i = 0; i < nodes.length; i++) {{
    for (let j = i + 1; j < nodes.length; j++) {{
      const a = nodes[i], b = nodes[j];
      let dx = b.x - a.x, dy = b.y - a.y;
      const d2 = dx*dx + dy*dy + 1;
      const f = 3200 / d2;
      const d = Math.sqrt(d2);
      dx /= d; dy /= d;
      a.vx -= dx*f; a.vy -= dy*f; b.vx += dx*f; b.vy += dy*f;
    }}
  }}
  KG.edges.forEach(e => {{
    const a = byId[e.src], b = byId[e.dst];
    if (!a || !b) return;
    let dx = b.x - a.x, dy = b.y - a.y;
    const d = Math.sqrt(dx*dx + dy*dy) + 0.01;
    const f = (d - 115) * 0.04;
    dx /= d; dy /= d;
    a.vx += dx*f; a.vy += dy*f; b.vx -= dx*f; b.vy -= dy*f;
  }});
  nodes.forEach(n => {{
    n.vx += (W/2 - n.x)*0.004; n.vy += (H/2 - n.y)*0.004;
    n.x = Math.max(55, Math.min(W-55, n.x + n.vx*0.5));
    n.y = Math.max(60, Math.min(H-40, n.y + n.vy*0.5));
    n.vx *= 0.6; n.vy *= 0.6;
  }});
}}
const NS = "http://www.w3.org/2000/svg";
KG.edges.forEach(e => {{
  const a = byId[e.src], b = byId[e.dst];
  const line = document.createElementNS(NS, "line");
  line.setAttribute("class","edge");
  line.setAttribute("x1",a.x); line.setAttribute("y1",a.y);
  line.setAttribute("x2",b.x); line.setAttribute("y2",b.y);
  svg.appendChild(line);
}});
nodes.forEach(n => {{
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class","node");
  g.setAttribute("transform",`translate(${{n.x}},${{n.y}})`);
  const c = document.createElementNS(NS, "circle");
  c.setAttribute("r", n.type === "HeatmapFamily" || n.type === "PerceptualRule" ? 13 : 9);
  c.setAttribute("fill", COLORS[n.type] || "#64748B");
  const t = document.createElementNS(NS, "text");
  t.setAttribute("y", 22);
  t.textContent = n.id;
  g.appendChild(c); g.appendChild(t);
  g.onclick = () => {{
    document.querySelectorAll(".node.sel").forEach(x => x.classList.remove("sel"));
    g.classList.add("sel");
    const info = document.getElementById("info");
    info.textContent = "";
    const badge = document.createElement("div");
    badge.className = "badge";
    badge.style.background = COLORS[n.type] || "#334155";
    badge.textContent = n.type || "";
    info.appendChild(badge);
    const h2 = document.createElement("h2");
    h2.textContent = n.label || "";
    info.appendChild(h2);
    const idDiv = document.createElement("div");
    const idCode = document.createElement("code");
    idCode.textContent = n.id || "";
    idDiv.appendChild(idCode);
    info.appendChild(idDiv);
    const p = document.createElement("p");
    p.textContent = n.summary || "";
    info.appendChild(p);
    if (n.doi && /^10\\.\\d{{4,9}}\\/[^\\s<>"']+$/.test(String(n.doi))) {{
      const dd = document.createElement("div");
      dd.appendChild(document.createTextNode("DOI: "));
      const a = document.createElement("a");
      a.href = "https://doi.org/" + String(n.doi).split("/").map(encodeURIComponent).join("/");
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = String(n.doi);
      dd.appendChild(a);
      info.appendChild(dd);
    }}
    if (n.evidence_class) {{
      const ev = document.createElement("div");
      ev.appendChild(document.createTextNode("证据等级: "));
      const b = document.createElement("b");
      b.textContent = String(n.evidence_class);
      ev.appendChild(b);
      info.appendChild(ev);
    }}
    const h4 = document.createElement("h4");
    h4.textContent = "关联关系";
    info.appendChild(h4);
    const ul = document.createElement("ul");
    KG.edges.filter(e => e.src === n.id || e.dst === n.id).forEach(e => {{
      const li = document.createElement("li");
      const c1 = document.createElement("code"); c1.textContent = e.src || "";
      const bp = document.createElement("b"); bp.textContent = e.pred || "";
      const c2 = document.createElement("code"); c2.textContent = e.dst || "";
      li.appendChild(c1);
      li.appendChild(document.createTextNode(" —"));
      li.appendChild(bp);
      li.appendChild(document.createTextNode("→ "));
      li.appendChild(c2);
      ul.appendChild(li);
    }});
    info.appendChild(ul);
  }};
  svg.appendChild(g);
}});
</script></body></html>"""
    out_path.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--export-html", type=pathlib.Path)
    ap.add_argument("--audit-jingpai", action="store_true")
    args = ap.parse_args()
    if args.validate:
        vres = validate_kg()
        print(json.dumps(vres, ensure_ascii=False, indent=2))
        if vres["verdict"] != "PASS":
            raise SystemExit(1)
    if args.audit_jingpai:
        print("JINGPAI CURRENT:", json.dumps(audit_ramp(["#D4E4F8", "#B0CCF4", "#68A4E4", "#5C8CD0", "#4470BC"], "#ACCCFB"), ensure_ascii=False))
        print("OPTION A (Warm):", json.dumps(audit_ramp(["#FEF3C7", "#FCD34D", "#F59E0B", "#C2410C", "#7F1D1D"], "#ACCCFB"), ensure_ascii=False))
        print("OPTION B (Blue/Gray):", json.dumps(audit_ramp(["#EBF4FF", "#A8CAEE", "#5B95D0", "#2464AB", "#0D3A6E"], "#E8ECEF"), ensure_ascii=False))
    if args.export_html:
        export_html(args.export_html)
        print("Exported:", args.export_html)
