import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from fraudrecon import engagement as eng
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "engagement"
T0 = datetime(2026, 11, 1, 19, 0)


def c(post, acct, minutes, text="nice", page="pg"):
    return eng.Comment(post, page, acct, T0 + timedelta(minutes=minutes), text)


def rules(flags):
    return sorted({f.rule_id for f in flags})


class RingTests(unittest.TestCase):
    def ring_comments(self, gap=2, text=lambda i, j: "I got paid thank you so much"):
        out = []
        for i in range(4):
            for j, a in enumerate(["a1", "a2", "a3"]):
                out.append(c(f"p{i}", a, i * 2000 + j * gap, text(i, j)))
        return out

    def test_lockstep_template_ring(self):
        rings, flags = eng.analyse(self.ring_comments())
        self.assertEqual(len(rings), 1)
        self.assertEqual(rings[0].members, ["a1", "a2", "a3"])
        self.assertEqual(rules(flags), ["C1", "C2", "C3", "C5"])

    def test_co_presence_alone_is_not_a_ring(self):
        # same posts, but hours apart and different words: fans, not a ring
        words = ["lovely bread", "what time do you open", "best in town", "gluten free options?"]
        rings, flags = eng.analyse(self.ring_comments(gap=600, text=lambda i, j: words[(i + j) % 4]))
        self.assertEqual(rings, [])
        self.assertEqual(flags, [])

    def test_too_few_shared_posts(self):
        rings, _ = eng.analyse(self.ring_comments(), config=eng.EngagementConfig(min_shared_posts=5))
        self.assertEqual(rings, [])

    def test_new_account_ring(self):
        accts = {a: eng.Account(a, date(2026, 10, 20), 1, 5) for a in ["a1", "a2", "a3"]}
        _, flags = eng.analyse(self.ring_comments(), accts, today=date(2026, 12, 1))
        self.assertIn("C4", rules(flags))

    def test_established_accounts_not_flagged_new(self):
        accts = {a: eng.Account(a, date(2018, 1, 1), 300, 900) for a in ["a1", "a2", "a3"]}
        _, flags = eng.analyse(self.ring_comments(), accts, today=date(2026, 12, 1))
        self.assertNotIn("C4", rules(flags))


class ExampleTests(unittest.TestCase):
    def test_example(self):
        rings, flags = eng.analyse(eng.load_comments(EX / "comments.csv"), eng.load_accounts(EX / "accounts.csv"), date(2026, 12, 5))
        self.assertEqual(len(rings), 1)
        members = set(rings[0].members)
        self.assertEqual(members, {"glow.wealth22", "amara_blessed01", "richmindset.uk", "cashqueen_ldn", "payday.vibes"})
        self.assertTrue(members.isdisjoint({"dan_1987", "grace.h", "peter_ldn"}))  # victims are not ring members
        self.assertEqual(rules(flags), ["C1", "C2", "C3", "C4", "C5"])
        self.assertFalse(any(f.subject == "bakery_leeds" for f in flags))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "e.md", Path(tmp) / "e.json"
            code = main(["engagement", str(EX / "comments.csv"), "--accounts", str(EX / "accounts.csv"),
                         "--today", "2026-12-05", "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("Staged page", md.read_text())
            self.assertEqual(len(json.loads(js.read_text())["rings"]), 1)

    def test_cli_bad_file(self):
        self.assertEqual(main(["engagement", "missing.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
