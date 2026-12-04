import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from fraudrecon import insider as ins
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "insider"
TODAY = date(2026, 12, 4)


def acct(name, owners, perms="", privileged=False, vaulted=False, active=True, last_login=None):
    return ins.Account(name, owners, set(perms.split(";")) - {""}, privileged, vaulted, active, last_login)


def gap_rules(gaps):
    return {g.rule_id for g in gaps}


class GapTests(unittest.TestCase):
    def test_shared_account(self):
        gaps, _ = ins.analyse([acct("x", ["A", "B"])], {}, today=TODAY)
        self.assertEqual(gap_rules(gaps), {"G1"})

    def test_leaver_with_access(self):
        staff = {"A": ins.Staff("A", "", "leaver", date(2026, 9, 1))}
        gaps, _ = ins.analyse([acct("x", ["A"])], staff, today=TODAY)
        self.assertEqual(gap_rules(gaps), {"G2"})

    def test_disabled_accounts_are_ignored(self):
        staff = {"A": ins.Staff("A", "", "leaver", date(2026, 9, 1))}
        gaps, _ = ins.analyse([acct("x", ["A", "B"], privileged=True, active=False)], staff, today=TODAY)
        self.assertEqual(gaps, [])

    def test_privileged_outside_vault_and_dormant(self):
        gaps, _ = ins.analyse([acct("a", ["A"], privileged=True, vaulted=False, last_login=date(2026, 11, 30)),
                               acct("b", ["B"], privileged=True, vaulted=True, last_login=date(2026, 5, 1))], {}, today=TODAY)
        self.assertEqual(gap_rules(gaps), {"G3", "G4"})

    def test_toxic_combination_across_accounts(self):
        gaps, _ = ins.analyse([acct("a", ["A"], "collect"), acct("b", ["A"], "reconcile")], {}, today=TODAY)
        self.assertEqual(gap_rules(gaps), {"G5"})

    def test_separated_duties_are_fine(self):
        gaps, _ = ins.analyse([acct("a", ["A"], "collect"), acct("b", ["B"], "reconcile")], {}, today=TODAY)
        self.assertEqual(gaps, [])

    def test_behaviour_evidences_gaps(self):
        beh = {"A": [("T2 Access outside portfolio", 30)], "B": [("A3 No second approver", 10)]}
        gaps, people = ins.analyse([], {}, beh, today=TODAY)
        self.assertEqual(gap_rules(gaps), {"G6", "G7"})
        self.assertEqual(people["A"].behaviour_score, 30)


class ExampleTests(unittest.TestCase):
    def setUp(self):
        beh = {}
        for p, k in ((EX / "timeline_flags.json", "timeline"), (EX / "payments_flags.json", "payments")):
            for who, items in ins.load_behaviour(p, k).items():
                beh.setdefault(who, []).extend(items)
        self.gaps, self.people = ins.analyse(ins.load_accounts(EX / "accounts.csv"), ins.load_staff(EX / "staff.csv"), beh, today=TODAY)

    def test_all_gap_types_found(self):
        self.assertEqual(gap_rules(self.gaps), {"G1", "G2", "G3", "G4", "G5", "G6", "G7"})

    def test_colluding_approver_links_to_gaps(self):
        self.assertIn("G5 Toxic combination", self.people["REC-03"].gaps)
        self.assertEqual(self.people["REC-03"].behaviour_score, 100)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "i.md", Path(tmp) / "i.json"
            code = main(["insider", str(EX / "accounts.csv"), str(EX / "staff.csv"), "--timeline", str(EX / "timeline_flags.json"),
                         "--payments", str(EX / "payments_flags.json"), "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("Controls to fix", md.read_text())
            self.assertIn("gaps", json.loads(js.read_text()))

    def test_cli_bad_file(self):
        self.assertEqual(main(["insider", "a.csv", "b.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
