#!/usr/bin/env python3
"""C-route panel dry-run: blind-copy arms into per-judge anonymized directories.

Latin-square presentation orders (GPT C-route: order-swap ranking stability check):
  J1: X1=A X2=B X3=C X4=D
  J2: X1=D X2=C X3=B X4=A   (full reversal)
  J3: X1=B X2=D X3=A X4=C   (rotation)
Key file (NOT shown to judges): blind_key.json
"""
import json, shutil, hashlib, pathlib

ROOT = pathlib.Path("/Users/ghb/ai-nie/research/pilot/C_ROUTE_PANEL_DRYRUN_R1")
ARMS = {"A": ROOT / "arms/A_generic.html", "B": ROOT / "arms/B_designsystem.html",
        "C": ROOT / "arms/C_full_ainie.html", "D": ROOT / "arms/D_owner.html"}
ORDERS = {"J1": ["A", "B", "C", "D"], "J2": ["D", "C", "B", "A"], "J3": ["B", "D", "A", "C"]}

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
