#!/usr/bin/env python3
"""Round-2 mini-panel blind dirs: C_v2 (mapdash) vs B_designsystem vs D_owner, 3 judges, fresh Latin orders."""
import json, shutil, hashlib, pathlib

ROOT = pathlib.Path("/Users/ghb/ai-nie/research/pilot/C_ROUTE_PANEL_ROUND2")
ARMS = {"C2": ROOT / "arms/C2_mapdash.html", "B": ROOT / "arms/B_designsystem.html", "D": ROOT / "arms/D_owner.html"}
ORDERS = {"J1": ["C2", "B", "D"], "J2": ["D", "C2", "B"], "J3": ["B", "D", "C2"]}

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def main():
    missing = [k for k, p in ARMS.items() if not p.exists()]
    if missing:
        raise SystemExit(f"arms missing: {missing}")
    key = {}
    for judge, order in ORDERS.items():
        d = ROOT / "blind" / judge
        d.mkdir(parents=True, exist_ok=True)
        mapping = {}
        for i, arm in enumerate(order, 1):
            dst = d / f"X{i}.html"
            shutil.copyfile(ARMS[arm], dst)
            mapping[f"X{i}"] = arm
        key[judge] = {"order": mapping, "hashes": {f"X{i}": sha(ARMS[a]) for i, a in enumerate(order, 1)}}
    (ROOT / "blind_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({j: key[j]["order"] for j in key}, ensure_ascii=False))

if __name__ == "__main__":
    main()
