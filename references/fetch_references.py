#!/usr/bin/env python3
"""Reference fetcher and DOI verifier for AI-NIE.

Copyright discipline (references/README.md):
  * This repository does NOT redistribute third-party PDFs, even author-archived ones.
    Self-archiving licences generally do not grant third-party redistribution rights.
  * --fetch writes to a LOCAL PRIVATE cache that is gitignored. Nothing is committed.
  * Only public URLs are accessed. No paywall circumvention, no institutional credentials.

Usage:
  python3 references/fetch_references.py --list
  python3 references/fetch_references.py --list --family 注意
  python3 references/fetch_references.py --verify-doi 10.1145/1753326.1753357
  python3 references/fetch_references.py --verify-all
  python3 references/fetch_references.py --fetch --family 注意 --limit 3
"""
from __future__ import annotations
import argparse, json, pathlib, re, subprocess, sys, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
INVENTORY = HERE / "_source_inventory.json"
CACHE = HERE / "papers"          # gitignored
SPECS = HERE / "specs"           # gitignored

OA_KINDS = {"author_pdf", "pmc", "standard", "vendor_doc"}
PAYWALL_HOSTS = ("dl.acm.org", "ieeexplore.ieee.org", "sciencedirect.com",
                 "link.springer.com", "tandfonline.com", "psycnet.apa.org")


def load() -> list[dict]:
    if not INVENTORY.exists():
        raise SystemExit(f"missing inventory: {INVENTORY}")
    return json.loads(INVENTORY.read_text())


def is_oa(url: str, kind: str) -> bool:
    if any(h in url for h in PAYWALL_HOSTS):
        # a doi.org link is a resolver, not a paywall判定; treat separately
        return False
    return kind in OA_KINDS or any(
        h in url for h in ("arxiv.org", "pmc.ncbi.nlm.nih.gov", "w3.org", "archive.org"))


def curl(url: str, timeout: int = 40) -> tuple[int, bytes]:
    """Public GET via curl (system trust store). Returns (http_code, body)."""
    r = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", str(timeout), "-w", "\n%{http_code}", url],
        capture_output=True)
    if r.returncode != 0:
        return 0, r.stderr[:200]
    body, _, code = r.stdout.rpartition(b"\n")
    try:
        return int(code), body
    except ValueError:
        return 0, body


def verify_doi(doi: str) -> dict:
    """Resolve a DOI through Crossref and report the actual title/authors."""
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
    code, body = curl(url)
    if code != 200:
        return {"doi": doi, "resolved": False, "http": code}
    try:
        m = json.loads(body)["message"]
    except Exception:
        return {"doi": doi, "resolved": False, "http": code, "note": "unparsable response"}
    return {"doi": doi, "resolved": True,
            "title": (m.get("title") or ["?"])[0],
            "authors": [a.get("family", "?") for a in m.get("author", [])],
            "container": (m.get("container-title") or ["?"])[0],
            "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0]}


def extract_dois(citation: str) -> list[str]:
    """Extract DOIs, trimming trailing punctuation incl. CJK full stops and brackets.
    A naive character class left '。' / '（' attached, producing false ERR results."""
    raw = re.findall(r"10\.\d{4,9}/\S+", citation or "")
    out = []
    for d in raw:
        d = re.split(r"[，。；、（）【】「」《》,;\s]", d)[0]
        d = d.rstrip(".")
        if d and d not in out:
            out.append(d)
    return out


def cmd_list(rows, family):
    n = 0
    for r in rows:
        if family and family not in r["law_id"] and family not in r.get("citation", ""):
            # family filter matches law_id or citation text; Chinese family names live in
            # BIBLIOGRAPHY.md, so also allow matching by keyword in citation
            continue
        oa = [s for s in r.get("all_sources", []) if is_oa(s["url"], s.get("kind", ""))]
        pay = [s for s in r.get("all_sources", []) if not is_oa(s["url"], s.get("kind", ""))]
        print(f"\n{r['law_id']}  [{r.get('gate','')}]  {r.get('verdict','')}")
        print(f"  {r.get('citation','')[:150]}")
        print(f"  OA sources: {len(oa)} | other: {len(pay)}")
        for s in oa[:3]:
            print(f"    [{s.get('kind','')}] {s['url']}")
        n += 1
    print(f"\nlisted {n} entries")


def cmd_fetch(rows, family, limit):
    CACHE.mkdir(parents=True, exist_ok=True)
    SPECS.mkdir(parents=True, exist_ok=True)
    got = skipped = failed = 0
    for r in rows:
        if limit and got >= limit:
            break
        if family and family not in r["law_id"] and family not in r.get("citation", ""):
            continue
        for s in r.get("all_sources", []):
            url, kind = s["url"], s.get("kind", "")
            if not is_oa(url, kind):
                skipped += 1
                continue
            if not url.lower().endswith(".pdf"):
                skipped += 1
                continue
            dest = (SPECS if kind == "standard" else CACHE) / f"{r['law_id']}__{url.rsplit('/',1)[-1][:60]}"
            if dest.exists():
                print(f"cached  {dest.name}")
                got += 1
                break
            code, body = curl(url, timeout=60)
            if code == 200 and body[:4] == b"%PDF":
                dest.write_bytes(body)
                print(f"fetched {dest.name}  ({len(body)//1024} KB)")
                got += 1
                break
            failed += 1
            print(f"skip    {r['law_id']} http={code} not-pdf-or-blocked")
    print(f"\nfetched={got} skipped={skipped} failed={failed}")
    print("cache is gitignored — do NOT commit these files (see references/README.md)")


def main():
    ap = argparse.ArgumentParser(description="AI-NIE reference fetcher / DOI verifier")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--verify-doi")
    ap.add_argument("--verify-all", action="store_true")
    ap.add_argument("--family", default="")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    rows = load()
    if a.list:
        cmd_list(rows, a.family)
    elif a.fetch:
        cmd_fetch(rows, a.family, a.limit)
    elif a.verify_doi:
        print(json.dumps(verify_doi(a.verify_doi), ensure_ascii=False, indent=2))
    elif a.verify_all:
        results = []
        for r in rows:
            for doi in extract_dois(r.get("citation", "")):
                v = verify_doi(doi)
                v["law_id"] = r["law_id"]
                results.append(v)
                fam = " ".join(v.get("authors", []))
                print(f"{r['law_id']:42s} {doi:34s} {'OK ' if v['resolved'] else 'ERR'} {v.get('title','')[:60]}")
        out = HERE / "_doi_verification.json"
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2))
        print(f"\nverified {len(results)} DOIs → {out}")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
