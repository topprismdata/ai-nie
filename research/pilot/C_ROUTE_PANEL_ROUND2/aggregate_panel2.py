#!/usr/bin/env python3
"""Round-2 mini-panel aggregation: C2/B/D — ranking stability, agreement, stop-loss checks."""
import json, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path("/Users/ghb/ai-nie/research/pilot/C_ROUTE_PANEL_ROUND2")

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
    judges = {jf.stem: json.loads(jf.read_text()) for jf in sorted((ROOT/"judges").glob("J*.json"))}
    if not judges: raise SystemExit("no judge outputs")
    ARMS = ["C2", "B", "D"]
    out = {"judges": sorted(judges), "panel_nature": "LLM_PANEL_PROXY_SAME_FAMILY round2 (C_v2 mapdash vs B vs D_owner); NOT expert gold",
           "rank_matrix": {}, "arm_rank_stats": {}, "order_bias": {}, "stop_loss": {}, "defects_union": {}, "acceptance": {}}
    arm_ranks = {a: [] for a in ARMS}
    for jid, jd in judges.items():
        order_map = key[jid]["order"]
        ranking_x = jd.get("ranking_acceptance", [])
        out["rank_matrix"][jid] = ranking_x
        for pos, x in enumerate(ranking_x, 1):
            arm = order_map.get(x, "?")
            arm_ranks.setdefault(arm, []).append({"judge": jid, "rank": pos,
                "presentation_pos": [order_map[f"X{i}"] for i in range(1, 4)].index(arm) + 1})
    for arm, rs in arm_ranks.items():
        if not rs: continue
        ranks = [r["rank"] for r in rs]
        out["arm_rank_stats"][arm] = {"ranks": ranks, "mean": round(sum(ranks)/len(ranks), 2),
            "variance": round(sum((r-sum(ranks)/len(ranks))**2 for r in ranks)/len(ranks), 2),
            "top1_count": sum(1 for r in ranks if r == 1), "detail": rs}
    tops = [v[0] for v in out["rank_matrix"].values() if v]
    out["top1"] = {"tops_by_judge": tops, "unanimous": len(set(tops)) == 1,
                   "top1_arm": key[list(judges)[0]]["order"].get(tops[0]) if tops else None}
    for jid, jd in judges.items():
        order_map = key[jid]["order"]
        pres, awarded = [], []
        for pos, x in enumerate(jd.get("ranking_acceptance", []), 1):
            pres.append(pos); awarded.append([order_map[f"X{i}"] for i in range(1, 4)].index(order_map[x]) + 1)
        out["order_bias"][jid] = {"spearman_presentation_vs_rank": spearman(pres, awarded)}
    sl = {"reversal": [], "repeated_rationale": [], "fabricated_user_effects": []}
    for arm in ARMS:
        ranks = out["arm_rank_stats"].get(arm, {}).get("ranks", [])
        if ranks and min(ranks) == 1 and max(ranks) == len(judges):
            sl["reversal"].append({"arm": arm, "ranks": ranks})
    for arm in ARMS:
        rats = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            rr = jd.get("ranking_rationale")
            if isinstance(rr, dict):
                r = rr.get(inv.get(arm), "")
            elif isinstance(rr, str):
                r = rr
            else:
                r = ""
            if r: rats.append((jid, set(re.findall(r"[\u4e00-\u9fffA-Za-z]{2,}", r))))
        for i in range(len(rats)):
            for j in range(i+1, len(rats)):
                jac = len(rats[i][1] & rats[j][1]) / max(1, len(rats[i][1] | rats[j][1]))
                if jac > 0.6: sl["repeated_rationale"].append({"arm": arm, "judges": [rats[i][0], rats[j][0]], "jaccard": round(jac, 2)})
    pat = re.compile(r"真实用户(会|将|容易)|用户实测|观察到的用户|users? (will|would) (prefer|struggle)")
    for jid, jd in judges.items():
        hits = pat.findall(json.dumps(jd, ensure_ascii=False))
        if hits: sl["fabricated_user_effects"].append({"judge": jid, "hits": len(hits)})
    out["stop_loss"] = sl
    out["stop_loss_verdict"] = "CLEAN" if not any(sl.values()) else "TRIGGERED:" + ",".join(k for k, v in sl.items() if v)
    for arm in ARMS:
        rows = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            pa = (jd.get("per_artifact") or {}).get(inv.get(arm), {})
            for d in pa.get("defects", []):
                rows.append({"judge": jid, "severity": d.get("severity"), "evidence": (d.get("evidence") or "")[:160]})
        out["defects_union"][arm] = {"count": len(rows), "by_severity": dict(Counter(r["severity"] for r in rows)), "rows": rows[:30]}
        accs = []
        for jid, jd in judges.items():
            inv = {v: k for k, v in key[jid]["order"].items()}
            a = ((jd.get("per_artifact") or {}).get(inv.get(arm), {}).get("acceptance") or {})
            if a: accs.append(a.get("willing_for_real_business_use"))
        out["acceptance"][arm] = accs
    (ROOT/"PANEL2_AGGREGATE.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print("top1:", out["top1"], "| stop_loss:", out["stop_loss_verdict"])
    for arm in ARMS:
        st = out["arm_rank_stats"].get(arm, {})
        print(f"{arm}: ranks={st.get('ranks')} mean={st.get('mean')} acceptance={out['acceptance'].get(arm)} defects={out['defects_union'].get(arm,{}).get('count')}")

if __name__ == "__main__":
    main()
