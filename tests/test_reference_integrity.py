#!/usr/bin/env python3
"""Reference integrity tests.

Locks the disciplines that each already failed once in practice:
  * DOI extraction must survive CJK punctuation (a naive class produced false ERRs)
  * every law's source_url DOI must be well-formed and unique to its claim
  * known-bad DOIs (previously resolved to unrelated papers) must never reappear
  * the fetcher must refuse paywall hosts and never write outside the gitignored cache
  * bibliography must cover every audited law

Network verification is NOT run here (slow, rate-limited). Use:
    python3 references/fetch_references.py --verify-all
"""
from __future__ import annotations
import importlib.util, json, pathlib, re, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fetchref", REPO / "references/fetch_references.py")
fr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fr)

LAWS_PATH = REPO / "kb/evidence/AI-NIE_empirical_ux_laws.jsonl"

# DOIs that Crossref resolved to a DIFFERENT paper. Regression guard: these must never
# be used as a law's source_url again. Each was a real defect found in this project.
KNOWN_BAD_DOIS = {
    "10.1145/3359221": "Mulligan et al., This Thing Called Fairness (not Green & Chen)",
    "10.1145/3449212": "Murthy et al., Individually Vulnerable (not Lai et al.)",
    "10.1145/3290605.3300559": "Laput & Harrison, SurfaceSight (not Lai & Tan)",
    "10.1109/TVCG.2011.187": "Bae & Watson, Quilts (not Lam et al.)",
    "10.1145/1753326.1753409": "Li/Dey/Forlizzi, Personal Informatics (not Heer & Bostock)",
    "10.1145/1753326.1753545": "Lackaff, Propitious aggregation (not Bateman)",
    "10.1109/2.546611": "Adve & Gharachorloo, Shared memory (not Shneiderman)",
    "10.1515/9783110816938": "Hippel, Kreuz- und Querzüge (not Bertin)",
    "10.1145/3173574.3173698": "Ghosh et al., Safety vs Surveillance (not AIM)",
    "10.1111/1467-9280.1994.tb00384.x": "does not resolve (not Palmer 1992 common region)",
}


def laws() -> dict:
    return {json.loads(l)["law_id"]: json.loads(l) for l in LAWS_PATH.read_text().splitlines()}


class TestDoiExtraction(unittest.TestCase):
    def test_cjk_full_stop_trimmed(self):
        self.assertEqual(fr.extract_dois("DOI 10.1145/1753326.1753357。发表载体是"),
                         ["10.1145/1753326.1753357"])

    def test_trailing_ascii_period_trimmed(self):
        self.assertEqual(fr.extract_dois("doi:10.1145/3359152. [引用无误]"),
                         ["10.1145/3359152"])

    def test_cjk_bracket_trimmed(self):
        self.assertEqual(fr.extract_dois("10.1109/TVCG.2018.2829750. （作者页）"),
                         ["10.1109/TVCG.2018.2829750"])

    def test_multiple_dois_deduped(self):
        s = "见 10.1145/3359152。另见 10.1145/3359152, 以及 10.1037/h0043158"
        self.assertEqual(fr.extract_dois(s), ["10.1145/3359152", "10.1037/h0043158"])

    def test_no_doi_returns_empty(self):
        self.assertEqual(fr.extract_dois("no identifier here"), [])


class TestKnownBadDois(unittest.TestCase):
    def test_no_law_uses_known_bad_doi(self):
        offenders = []
        for lid, r in laws().items():
            for bad, why in KNOWN_BAD_DOIS.items():
                if bad in (r.get("source_url") or ""):
                    offenders.append({"law_id": lid, "doi": bad, "resolves_to": why})
        self.assertEqual(offenders, [], "a law cites a DOI known to resolve elsewhere")

    def test_corrected_dois_are_in_place(self):
        L = laws()
        expect = {
            "EMP-GREEN-CHEN-2019-LOOP": "10.1145/3359152",
            "EMP-HEER-BOSTOCK-2010-PERCEPTION": "10.1145/1753326.1753357",
            "EMP-BATEMAN-2010-EMBELLISHMENT": "10.1145/1753326.1753716",
            "LAW-SHNEIDERMAN-1996-MANTRA": "10.1109/VL.1996.545307",
            "EMP-LAI-TAN-2019-XAI-LIMITS": "10.1145/3287560.3287590",
            "EMP-LAM-2012-EMPIRICAL-EVAL": "10.1109/TVCG.2011.279",
            "LAW-GESTALT-COMMON-REGION": "10.1016/0010-0285(92)90014-S",
            "LAW-BERTIN-1967-VISUAL-VARIABLES": "10.1080/00690805.1987.10438353",
        }
        for lid, doi in expect.items():
            self.assertIn(doi, L[lid]["source_url"], lid)

    def test_recitations_are_traceable(self):
        for lid, r in laws().items():
            if str(r.get("status", "")).startswith("RECITED"):
                self.assertTrue(r.get("recitation_note"), lid)

    def test_no_law_left_retracted(self):
        left = [lid for lid, r in laws().items()
                if r.get("status") == "RETRACTED_PENDING_RECITATION"]
        self.assertEqual(left, [])


class TestFetcherSafety(unittest.TestCase):
    def test_paywall_hosts_not_treated_as_oa(self):
        for url in ("https://dl.acm.org/doi/10.1145/123",
                    "https://ieeexplore.ieee.org/document/123",
                    "https://link.springer.com/article/10.1007/x"):
            self.assertFalse(fr.is_oa(url, "publisher"), url)

    def test_author_archive_is_oa_but_not_redistributed(self):
        self.assertTrue(fr.is_oa("https://web.mit.edu/x/paper.pdf", "author_pdf"))
        # policy: cache path must be gitignored
        gi = (REPO / ".gitignore").read_text()
        self.assertIn("references/papers/*", gi)
        self.assertIn("references/specs/*", gi)

    def test_cache_dirs_exist_with_keepers(self):
        for d in ("papers", "specs"):
            self.assertTrue((REPO / "references" / d / ".gitkeep").exists(), d)


class TestBibliographyCoverage(unittest.TestCase):
    def test_every_audited_law_is_listed(self):
        bib = (REPO / "references/BIBLIOGRAPHY.md").read_text()
        inv = json.loads((REPO / "references/_source_inventory.json").read_text())
        missing = [r["law_id"] for r in inv if f"`{r['law_id']}`" not in bib]
        self.assertEqual(missing, [])

    def test_bibliography_states_no_redistribution(self):
        readme = (REPO / "references/README.md").read_text()
        self.assertIn("不转发", readme)
        self.assertIn("付费墙", readme)

    def test_inventory_dois_are_wellformed(self):
        inv = json.loads((REPO / "references/_source_inventory.json").read_text())
        for r in inv:
            for doi in fr.extract_dois(r.get("citation", "")):
                self.assertRegex(doi, r"^10\.\d{4,9}/\S+$")
                self.assertNotIn("。", doi)
                self.assertNotIn("（", doi)


if __name__ == "__main__":
    unittest.main(verbosity=2)
