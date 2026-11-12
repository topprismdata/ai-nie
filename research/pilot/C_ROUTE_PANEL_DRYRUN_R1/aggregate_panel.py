#!/usr/bin/env python3
"""Aggregate blind panel judge outputs: ranking stability, agreement, divergence map, GPT stop-loss checks."""
import json, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path("/Users/ghb/ai-nie/research/pilot/C_ROUTE_PANEL_DRYRUN_R1")

def spearman(xs, ys):
    n = len(xs)
    if n < 2: return None
    def rank(v):
        s = sorted(range(n), key=lambda i: v[i]); r = [0]*n
        for i, idx in enumerate(s): r[idx] = i+1
        return r
    rx, ry = rank(xs), rank(ys)
    d2 = sum((a-b)**2 for a, b in zip(rx, ry))
    return 1 - 6*d2/(n*(n*n-1))

def main():
    key = json.loads((ROOT/"blind_key.json").read_text())
    judges = {}
    for jf in sorted((ROOT/"judges").glob("J*.json")):
        judges[jf.stem] = json.loads(jf.read_text())
    if not judges:
        raise SystemExit("no judge outputs found")

    out = {"judges": sorted(judges), "n_judges": len(judges),
           "panel_nature": "LLM_PANEL_PROXY_SAME_FAMILY (isolated fresh contexts, order-swapped); NOT expert gold; NOT a verdict that C beats B",
           "rank_matrix": {}, "arm_rank_stats": {}, "order_bias": {}, "stop_loss": {}, "defects_union": {}, "divergence_map": {}, "acceptance": {}}

    # rank matrix: arm -> [rank per judge]
    arm_ranks = {a: [] for a in "ABCD"}
    for jid, jd in judges.items():
        order_map = key[jid]["order"]  # X? -> arm
        ranking_x = jd.get("ranking_acceptance", [])
        out["rank_matrix"][jid] = ranking_x
        for pos, x in enumerate(ranking_x, 1):
            arm = order_map.get(x, "?")
            arm_ranks.setdefault(arm, []).append({"judge": jid, "rank": pos, "presented_as": x, "presentation_pos": [order_map[f"X{i}"] for i in range(1, 5)].index(arm) + 1})
    for arm, rs in arm_ranks.items():
        if not rs: continue
        ranks = [r["rank"] for r in rs]
        out["arm_rank_stats"][arm] = {"ranks": ranks, "mean": round(sum(ranks)/len(ranks), 2),
                                      "variance": round(sum((r-sum(ranks)/len(ranks))**2 for r in ranks)/len(ranks), 2),
                                      "top1_count": sum(1 for r in ranks if r == 1), "detail": rs}

    # top-1 agreement
    tops = [v[0] for v in out["rank_matrix"].values() if v]
    out["top1_agreement"] = {"tops_by_judge": tops, "unanimous": len(set(tops)) == 1,
                             "top1_arm": (key[list(judges)[0]]["order"].get(tops[0]) if tops else None)}

    # order bias: correlation between presentation position and awarded rank per judge (rank 1 = best; presentation pos 1..4)
    for jid, jd in judges.items():
        order_map = key[jid]["order"]
        pres, awarded = [], []
        for pos, x in enumerate(jd.get("ranking_acceptance", []), 1):
            pres.append(pos); awarded.append([order_map[f"X{i}"] for i in range(1, 5)].index(order_map[x]) + 1)
        rho = spearman(pres, awarded)
        out["order_bias"][jid] = {"spearman_presentation_vs_rank": rho, "interpretation": "rho near +1 = strong presentation-order bias (first shown wins)"}

    # GPT stop-loss checks
    sl = {"order_swap_reversal": [], "repeated_rationale": [], "fabricated_user_effects": []}
    # 1. reversal: same arm ranked 1 by one judge and last by another
    for arm, st in out["arm_rank_stats"].items():
        ranks = st["ranks"]
        if ranks and min(ranks) == 1 and max(ranks) == len(judges):
            sl["order_swap_reversal"].append({"arm": arm, "ranks": ranks})
    # 2. repeated rationale: token overlap across judges for same arm
    for arm in "ABCD":
        rats = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            x = inv.get(arm)
            r = (jd.get("ranking_rationale") or {}).get(x, "")
            if r: rats.append((jid, set(re.findall(r"[\u4e00-\u9fffA-Za-z]{2,}", r))))
        for i in range(len(rats)):
            for j in range(i+1, len(rats)):
                a, b = rats[i][1], rats[j][1]
                jac = len(a & b)/max(1, len(a | b))
                if jac > 0.6:
                    sl["repeated_rationale"].append({"arm": arm, "judges": [rats[i][0], rats[j][0]], "jaccard": round(jac, 2)})
    # 3. fabricated user effects: claims about real users in rationales/defects
    pat = re.compile(r"真实用户(会|将|容易)|用户实测|观察到的用户|users? (will|would) (prefer|struggle)")
    for jid, jd in judges.items():
        blob = json.dumps(jd, ensure_ascii=False)
        hits = pat.findall(blob)
        if hits: sl["fabricated_user_effects"].append({"judge": jid, "hits": len(hits)})
    out["stop_loss"] = sl
    out["stop_loss_verdict"] = "CLEAN" if not any(sl.values()) else "TRIGGERED:" + ",".join(k for k, v in sl.items() if v)

    # defects union per arm
    for arm in "ABCD":
        rows = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            x = inv.get(arm)
            pa = (jd.get("per_artifact") or {}).get(x, {})
            for d in pa.get("defects", []):
                rows.append({"judge": jid, "severity": d.get("severity"), "evidence": (d.get("evidence") or "")[:160],
                             "stability_confirmed": d.get("render_stability_confirmed")})
        sev = Counter(r["severity"] for r in rows)
        out["defects_union"][arm] = {"count": len(rows), "by_severity": dict(sev),
                                     "reported_by_n_judges": len({r["judge"] for r in rows}), "rows": rows[:40]}

    # divergence map: mechanism presence disagreement per arm
    MECHS = ["filter_sync", "legend_sync", "summary_accuracy", "scheme_comparison", "quality_coloring", "keyboard_access", "error_states", "freshness_label", "dual_map_compare"]
    for arm in "ABCD":
        per_mech = {}
        for mech in MECHS:
            vals = []
            for jid, jd in judges.items():
                inv = {v: k for k, v in key[jid]["order"].items()}
                x = inv.get(arm)
                v = ((jd.get("per_artifact") or {}).get(x, {}).get("mechanisms") or {}).get(mech)
                if v: vals.append(v)
            if len(set(vals)) > 1 and len(vals) > 1:
                per_mech[mech] = vals
        if per_mech: out["divergence_map"][arm] = per_mech

    # acceptance summary
    for arm in "ABCD":
        accs = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            x = inv.get(arm)
            a = ((jd.get("per_artifact") or {}).get(x, {}).get("acceptance") or {})
            if a: accs.append(a.get("willing_for_real_business_use"))
        out["acceptance"][arm] = accs

    (ROOT/"PANEL_AGGREGATE_R1.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print("judges:", out["judges"], "| top1:", out["top1_agreement"], "| stop_loss:", out["stop_loss_verdict"])
    for arm in "ABCD":
        st = out["arm_rank_stats"].get(arm, {})
        print(f"arm {arm}: ranks={st.get('ranks')} mean={st.get('mean')} acceptance={out['acceptance'].get(arm)} defects={out['defects_union'].get(arm,{}).get('count')}")

if __name__ == "__main__":
    main()
