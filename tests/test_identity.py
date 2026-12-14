import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from fraudrecon import identity as idn
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "identity"


def cust(cid="C1", name="Ada Obi", dob="1990-01-01", bvn="99000000001", device="D1", selfie="S1", phone="0803"):
    return idn.Customer(cid, name, dob, phone, bvn, "", device, selfie, datetime(2026, 3, 1, 10, 0))


def rec(bvn="99000000001", name="Ada Obi", dob="1990-01-01", enrolled=date(2015, 1, 1), phone="0803"):
    return {bvn: idn.BvnRecord(bvn, name, dob, phone, enrolled)}


def ev(t, kind, device="D1", amount=0, cp="", result="", cid="C1"):
    return idn.Event(cid, datetime.fromisoformat(t), kind, device, amount, cp, result)


def rules(flags):
    return sorted(f.rule_id for f in flags)


class IdentityRuleTests(unittest.TestCase):
    def test_clean_customer(self):
        self.assertEqual(idn.analyse([cust()], rec(), []), [])

    def test_name_variant_is_not_a_mismatch(self):
        self.assertEqual(idn.analyse([cust(name="Oluwaseun Ade")], rec(name="Oluseun Ade"), []), [])

    def test_partial_match_is_combined_identity(self):
        flags = idn.analyse([cust(dob="1995-05-05")], rec(), [])
        self.assertEqual(rules(flags), ["S1"])
        self.assertIn("combined", flags[0].conclusion)

    def test_unknown_bvn(self):
        self.assertEqual(rules(idn.analyse([cust(bvn="1")], rec(), [])), ["S1"])

    def test_new_identity(self):
        self.assertEqual(rules(idn.analyse([cust()], rec(enrolled=date(2026, 2, 1)), [])), ["S3"])

    def test_shared_device_needs_different_names(self):
        same = idn.analyse([cust("C1"), cust("C2")], rec(), [])
        self.assertEqual(same, [])
        diff = idn.analyse([cust("C1"), cust("C2", name="Bola Ade", bvn="2")], {**rec(), **rec(bvn="2", name="Bola Ade")}, [])
        self.assertEqual(rules(diff), ["S2", "S2", "S2"])  # phone, device and selfie

    def test_masking(self):
        flags = idn.analyse([cust(bvn="12345678901")], rec(), [])
        self.assertNotIn("12345678901", flags[0].explain())
        flags = idn.analyse([cust(bvn="12345678901")], rec(), [], idn.IdentityConfig(masked=False))
        self.assertIn("12345678901", flags[0].explain())


class HistoryRuleTests(unittest.TestCase):
    def run_events(self, events):
        return [f for f in idn.analyse([cust()], rec(), events) if f.rule_id[0] in "SK" and f.rule_id not in {"S1", "S2", "S3"}]

    def test_takeover_chain(self):
        evs = [ev(f"2026-01-0{i} 12:00", "transfer_out", amount=10000) for i in range(1, 5)]
        evs += [ev("2026-05-02 02:10", "sim_swap", "NEW"),
                ev("2026-05-02 02:14", "selfie_check", "NEW", result="fail"),
                ev("2026-05-02 02:16", "selfie_check", "NEW", result="fail"),
                ev("2026-05-02 02:19", "selfie_check", "NEW", result="pass"),
                ev("2026-05-02 02:31", "transfer_out", "NEW", 300000, "X")]
        self.assertEqual(rules(self.run_events(evs)), ["K1", "K2", "K3"])

    def test_reset_on_known_device_is_fine(self):
        evs = [ev("2026-05-01 10:00", "password_reset"), ev("2026-05-01 10:30", "transfer_out", amount=5000)]
        self.assertEqual(self.run_events(evs), [])

    def test_bust_out(self):
        evs = [ev("2026-01-01 09:00", "loan_disbursed", amount=10000), ev("2026-02-01 09:00", "repayment", amount=11000, result="on_time"),
               ev("2026-02-02 09:00", "loan_disbursed", amount=12000), ev("2026-03-01 09:00", "repayment", amount=13000, result="on_time"),
               ev("2026-03-05 09:00", "loan_disbursed", amount=100000), ev("2026-03-05 10:00", "transfer_out", amount=95000)]
        self.assertEqual(rules(self.run_events(evs)), ["S4"])

    def test_bust_out_cleared_by_later_repayment(self):
        evs = [ev("2026-01-01 09:00", "loan_disbursed", amount=10000), ev("2026-02-01 09:00", "repayment", amount=11000),
               ev("2026-02-02 09:00", "loan_disbursed", amount=12000), ev("2026-03-01 09:00", "repayment", amount=13000),
               ev("2026-03-05 09:00", "loan_disbursed", amount=100000), ev("2026-03-05 10:00", "transfer_out", amount=95000),
               ev("2026-04-05 10:00", "repayment", amount=110000)]
        self.assertEqual(self.run_events(evs), [])

    def test_pass_through(self):
        evs = [ev(f"2026-04-14 0{h}:00", "transfer_in", amount=30000, cp=f"A{h}") for h in (1, 2, 3)]
        evs.append(ev("2026-04-14 09:00", "transfer_out", amount=85000))
        self.assertEqual(rules(self.run_events(evs)), ["S5"])


class ExampleTests(unittest.TestCase):
    def test_example_flags(self):
        flags = idn.analyse(idn.load_customers(EX / "customers.csv"), idn.load_bvn(EX / "bvn_records.csv"),
                            idn.load_events(EX / "events.csv"))
        scores = idn.customer_scores(flags)
        self.assertEqual(set(scores), {"C-102", "C-103", "C-104", "C-105", "C-106"})
        self.assertEqual({f.rule_id for f in flags}, set(idn.WEIGHTS))
        self.assertEqual(scores["C-106"], 100)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "r.md", Path(tmp) / "r.json"
            code = main(["identity", str(EX / "customers.csv"), str(EX / "bvn_records.csv"), str(EX / "events.csv"),
                         "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("Customers to review", md.read_text())
            self.assertIn("C-106", json.loads(js.read_text())["customers"])

    def test_cli_bad_file(self):
        self.assertEqual(main(["identity", "a.csv", "b.csv", "c.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
