#!/usr/bin/env python3
"""Tests for the C_accepted pilot ledger discipline.

These lock the protocol rules that are easy to violate under pressure to show value:
  * no savings claim without a registered human baseline arm
  * small/single-actor runs are CASE_STUDY, never an experiment
  * column contract is verified before and after every write
  * severe omissions must carry the stage where they were found
"""
from __future__ import annotations
import csv, importlib.util, json, pathlib, shutil, sys, tempfile, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ledger", REPO / "shared/cli/ainie_pilot_ledger.py")
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


def entry(eid, task="T-1", arm="C_full_ainie", stage="生成/实现", actor="agent",
          minutes=10, accepted="PENDING", omission="NONE", rework="NO"):
    return {"entry_id": eid, "date": "2026-11-12", "task_id": task, "arm": arm, "stage": stage,
            "actor": actor, "minutes": str(minutes), "tool_calls": "3", "rework_flag": rework,
            "severe_omission": omission, "accepted": accepted, "notes": "test"}


class LedgerTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.original = ledger.LEDGER
        ledger.LEDGER = self.tmp / "ledger.csv"
        self.addCleanup(setattr, ledger, "LEDGER", self.original)

    def write(self, rows):
        with ledger.LEDGER.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ledger.COLUMNS)
            w.writeheader(); w.writerows(rows)


class TestSavingsClaimGate(LedgerTestBase):
    def test_no_baseline_refuses_savings(self):
        self.write([entry("E1"), entry("E2", stage="验收/测试")])
        s = ledger.summarize()["tasks"]["T-1"]
        self.assertFalse(s["baseline_present"])
        self.assertFalse(s["savings_claim_permitted"])

    def test_owner_baseline_permits_savings(self):
        self.write([entry("E1"), entry("E2", arm="D_owner", actor="owner", minutes=90)])
        s = ledger.summarize()["tasks"]["T-1"]
        self.assertTrue(s["baseline_present"])
        self.assertTrue(s["savings_claim_permitted"])

    def test_human_baseline_permits_savings(self):
        self.write([entry("E1"), entry("E2", arm="D_human_baseline", actor="dev", minutes=120)])
        self.assertTrue(ledger.summarize()["tasks"]["T-1"]["savings_claim_permitted"])

    def test_baseline_must_be_same_task(self):
        """A baseline for a different task cannot authorize a savings claim here."""
        self.write([entry("E1", task="T-1"), entry("E2", task="T-2", arm="D_owner", actor="owner")])
        tasks = ledger.summarize()["tasks"]
        self.assertFalse(tasks["T-1"]["savings_claim_permitted"])
        self.assertTrue(tasks["T-2"]["savings_claim_permitted"])

    def test_check_reports_refusal(self):
        self.write([entry("E1")])
        c = ledger.check()
        self.assertEqual(c["savings_claim_status"], "REFUSED_FOR_ALL_TASKS")
        self.assertIn("T-1", c["tasks_without_baseline"])


class TestEvidenceClass(LedgerTestBase):
    def test_small_n_is_case_study(self):
        self.write([entry(f"E{i}") for i in range(3)])
        self.assertEqual(ledger.summarize()["tasks"]["T-1"]["evidence_class"], "CASE_STUDY")

    def test_single_actor_is_case_study_even_with_many_entries(self):
        self.write([entry(f"E{i}") for i in range(8)])
        self.assertEqual(ledger.summarize()["tasks"]["T-1"]["evidence_class"], "CASE_STUDY")

    def test_multi_actor_enough_entries_is_candidate(self):
        rows = [entry(f"E{i}", actor=f"user{i%3}") for i in range(6)]
        self.write(rows)
        self.assertEqual(ledger.summarize()["tasks"]["T-1"]["evidence_class"], "CANDIDATE_FOR_REVIEW")


class TestWriteDiscipline(LedgerTestBase):
    def test_append_reads_back(self):
        self.write([entry("E1")])
        ledger.append(entry("E2"))
        rows = ledger.load()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[-1]["entry_id"], "E2")

    def test_duplicate_id_rejected(self):
        self.write([entry("E1")])
        with self.assertRaises(SystemExit):
            ledger.append(entry("E1"))

    def test_column_contract_violation_rejected(self):
        with ledger.LEDGER.open("w", newline="") as f:
            w = csv.writer(f); w.writerow(["wrong", "columns"]); w.writerow(["a", "b"])
        with self.assertRaises(SystemExit):
            ledger.load()

    def test_unknown_arm_rejected(self):
        self.write([entry("E1", arm="E_made_up")])
        with self.assertRaises(SystemExit):
            ledger.load()

    def test_unknown_stage_rejected(self):
        self.write([entry("E1", stage="随便写的阶段")])
        with self.assertRaises(SystemExit):
            ledger.load()


class TestCostAccounting(LedgerTestBase):
    def test_governance_share_computed(self):
        self.write([entry("E1", stage="规范/spec", minutes=30),
                    entry("E2", stage="评审会议", minutes=20),
                    entry("E3", stage="生成/实现", minutes=50)])
        t = ledger.summarize()["tasks"]["T-1"]
        self.assertEqual(t["governance_minutes"], 50)
        self.assertEqual(t["governance_share_pct"], 50.0)

    def test_rework_minutes_tracked_separately(self):
        self.write([entry("E1", stage="返工", minutes=25, rework="YES"),
                    entry("E2", stage="生成/实现", minutes=40)])
        t = ledger.summarize()["tasks"]["T-1"]
        self.assertEqual(t["rework_minutes"], 25)
        self.assertEqual(t["rework_entries"], 1)

    def test_severe_omission_carries_stage(self):
        self.write([entry("E1", stage="验收/测试", omission="权限遗漏")])
        o = ledger.summarize()["tasks"]["T-1"]["severe_omissions"]
        self.assertEqual(o[0]["stage"], "验收/测试")
        self.assertEqual(o[0]["omission"], "权限遗漏")

    def test_accepted_entries_listed(self):
        self.write([entry("E1", accepted="YES"), entry("E2", accepted="NO"),
                    entry("E3", accepted="YES_WITH_REWORK")])
        self.assertEqual(ledger.summarize()["tasks"]["T-1"]["accepted_entries"], ["E1", "E3"])


class TestRealLedgerIntegrity(unittest.TestCase):
    """The actual project ledger must satisfy the same discipline."""

    def test_real_ledger_passes_check(self):
        c = ledger.check()
        self.assertEqual(c["verdict"], "CLEAN", c["problems"])

    def test_real_ledger_refuses_savings_without_baseline(self):
        s = ledger.summarize()
        for tid, t in s["tasks"].items():
            if not t["baseline_present"]:
                self.assertFalse(t["savings_claim_permitted"], tid)

    def test_real_ledger_is_case_study(self):
        for tid, t in ledger.summarize()["tasks"].items():
            self.assertEqual(t["evidence_class"], "CASE_STUDY", tid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
