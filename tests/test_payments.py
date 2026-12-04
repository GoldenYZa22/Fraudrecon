import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from fraudrecon import payments as pa
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "payments"


def dt(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def loan(lid, cust, amount=50000, disbursed="2026-06-01 10:00"):
    return pa.Loan(lid, cust, amount, dt(disbursed))


def rec(rid, lid, when, amount=50000, approver="R1", method="manual", ref="", second=""):
    return pa.Reconciliation(rid, lid, dt(when), amount, approver, method, ref, second)


def pay(ref, lid, amount, when):
    return pa.Payment(ref, lid, amount, dt(when))


def rules_for(flags, approver=None):
    return {f.rule_id for f in flags if approver is None or f.approver == approver}


class AuditTests(unittest.TestCase):
    def test_paid_with_no_money(self):
        flags, s = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-01 10:00", second="R2")], [])
        self.assertIn("A1", rules_for(flags))
        self.assertEqual(s["R1"]["unmatched"], 1)

    def test_matched_by_reference(self):
        flags, _ = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-01 10:00", method="auto", ref="P1")],
                              [pay("P1", "", 50000, "2026-06-20 10:00")])
        self.assertEqual(flags, [])

    def test_matched_by_loan_within_window(self):
        flags, _ = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-03 10:00", second="R2")],
                              [pay("B1", "L1", 50000, "2026-07-01 09:00")])
        self.assertEqual(flags, [])

    def test_payment_outside_window_does_not_match(self):
        flags, _ = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-20 10:00", second="R2")],
                              [pay("B1", "L1", 50000, "2026-07-01 09:00")])
        self.assertIn("A1", rules_for(flags))

    def test_one_payment_cannot_cover_two_reconciliations(self):
        loans = {"L1": loan("L1", "C1"), "L2": loan("L2", "C1")}
        recs = [rec("1", "L1", "2026-07-01 10:00", method="auto", ref="P1"), rec("2", "L2", "2026-07-01 11:00", method="auto", ref="P1")]
        flags, _ = pa.analyse(loans, recs, [pay("P1", "", 50000, "2026-07-01 09:00")])
        self.assertEqual([f.loan_ids for f in flags if f.rule_id == "A1"], [["L2"]])

    def test_amount_short(self):
        flags, _ = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-01 10:00", amount=80000, ref="P1", second="R2")],
                              [pay("P1", "L1", 50000, "2026-07-01 09:00")])
        self.assertEqual(rules_for(flags), {"A2"})

    def test_single_approver_and_out_of_hours(self):
        flags, _ = pa.analyse({"L1": loan("L1", "C1")}, [rec("1", "L1", "2026-07-01 22:30", ref="P1")],
                              [pay("P1", "L1", 50000, "2026-07-01 21:00")])
        self.assertEqual(rules_for(flags), {"A3", "A6"})

    def test_pattern_pairing_reborrow_and_link(self):
        loans = {"L1": loan("L1", "C1"), "L2": loan("L2", "C1", disbursed="2026-07-15 10:00")}
        recs = [rec("1", "L1", "2026-07-01 10:00", second="R2"), rec("2", "L2", "2026-08-01 10:00", second="R2")]
        flags, _ = pa.analyse(loans, recs, [], links={("R1", "C1")})
        self.assertTrue({"A1", "A4", "A5", "A7", "A8"} <= rules_for(flags, "R1"))

    def test_auto_reconciliations_are_not_paired(self):
        loans = {"L1": loan("L1", "C1"), "L2": loan("L2", "C1")}
        recs = [rec("1", "L1", "2026-07-01 10:00", method="auto", ref="P1"), rec("2", "L2", "2026-07-02 10:00", method="auto", ref="P2")]
        pays = [pay("P1", "", 50000, "2026-07-01 09:00"), pay("P2", "", 50000, "2026-07-02 09:00")]
        flags, _ = pa.analyse(loans, recs, pays)
        self.assertNotIn("A5", rules_for(flags))


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.flags, self.summary = pa.analyse(
            pa.load_loans(EX / "loans.csv"), pa.load_reconciliations(EX / "reconciliations.csv"),
            pa.load_payments(EX / "payments.csv"), pa.load_links(EX / "links.csv"))

    def test_colluding_approver_is_top(self):
        scores = pa.approver_scores(self.flags)
        self.assertEqual(next(iter(scores)), "REC-03")
        self.assertEqual(rules_for(self.flags, "REC-03"), {"A1", "A3", "A4", "A5", "A6", "A7", "A8"})

    def test_honest_approver_is_clean(self):
        self.assertEqual(rules_for(self.flags, "REC-02"), set())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "p.md", Path(tmp) / "p.json"
            code = main(["payments", str(EX / "loans.csv"), str(EX / "reconciliations.csv"), str(EX / "payments.csv"),
                         "-l", str(EX / "links.csv"), "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("Control recommendations", md.read_text())
            self.assertIn("REC-03", json.loads(js.read_text())["scores"])

    def test_cli_bad_file(self):
        self.assertEqual(main(["payments", "a.csv", "b.csv", "c.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
