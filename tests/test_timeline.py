import json
import tempfile
import unittest
from datetime import datetime, time
from pathlib import Path

from fraudrecon import timeline as tl
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "timeline"


def ev(ts, agent, account, action, source="logs", counterparty=""):
    return tl.Event(datetime.strptime(ts, "%Y-%m-%d %H:%M"), source, agent, account, action, counterparty)


ASSIGN = {"A1": {"agent": "AG-1", "phone": "08030000001"}, "A2": {"agent": "AG-2", "phone": "08030000002"}}


def rules(flags, agent=None):
    return {f.rule_id for f in flags if agent is None or f.agent == agent}


class RuleTests(unittest.TestCase):
    def test_action_after_unfamiliar_call(self):
        events = [ev("2026-11-02 10:00", "AG-1", "", "call_in", "calls", "07099999999"),
                  ev("2026-11-02 10:08", "AG-1", "A1", "change_bank")]
        flags = tl.analyse(events, ASSIGN)
        t1 = [f for f in flags if f.rule_id == "T1"]
        self.assertEqual(len(t1), 1)
        self.assertIn("not the one registered", t1[0].explain())

    def test_call_with_account_holder_is_not_flagged(self):
        events = [ev("2026-11-02 10:00", "AG-1", "A1", "call_in", "calls", "+234 803 000 0001"),
                  ev("2026-11-02 10:05", "AG-1", "A1", "change_address")]
        self.assertEqual(rules(tl.analyse(events, ASSIGN)), set())

    def test_call_outside_window_is_not_linked(self):
        events = [ev("2026-11-02 10:00", "AG-1", "", "call_in", "calls", "07099999999"),
                  ev("2026-11-02 10:30", "AG-1", "A1", "edit")]
        self.assertNotIn("T1", rules(tl.analyse(events, ASSIGN)))

    def test_outside_portfolio(self):
        flags = tl.analyse([ev("2026-11-02 11:00", "AG-2", "A1", "edit")], ASSIGN)
        self.assertIn("T2", rules(flags))

    def test_out_of_hours_and_weekend(self):
        late = tl.analyse([ev("2026-11-02 21:00", "AG-1", "A1", "edit")], ASSIGN)
        saturday = tl.analyse([ev("2026-11-07 11:00", "AG-1", "A1", "edit")], ASSIGN)
        self.assertIn("T3", rules(late))
        self.assertIn("T3", rules(saturday))
        cfg = tl.TimelineConfig(weekends_off=False)
        self.assertNotIn("T3", rules(tl.analyse([ev("2026-11-07 11:00", "AG-1", "A1", "edit")], ASSIGN, config=cfg)))

    def test_views_are_not_sensitive(self):
        self.assertEqual(rules(tl.analyse([ev("2026-11-02 23:00", "AG-2", "A1", "view")], ASSIGN)), set())

    def test_unexplained_change_needs_contact_data(self):
        alone = tl.analyse([ev("2026-11-02 11:00", "AG-1", "A1", "edit")], ASSIGN)
        self.assertNotIn("T4", rules(alone))  # no call data at all: cannot judge
        with_calls = tl.analyse([ev("2026-11-02 09:00", "AG-1", "A2", "call_in", "calls", "08030000002"),
                                 ev("2026-11-02 11:00", "AG-1", "A1", "edit")], ASSIGN)
        self.assertIn("T4", rules(with_calls))

    def test_request_explains_change(self):
        events = [ev("2026-11-02 09:00", "", "A1", "ticket", "tickets"),
                  ev("2026-11-02 11:00", "AG-1", "A1", "edit")]
        self.assertNotIn("T4", rules(tl.analyse(events, ASSIGN)))

    def test_cluster(self):
        events = [ev("2026-11-02 11:00", "AG-1", "A1", "view"), ev("2026-11-02 11:05", "AG-1", "A2", "view")]
        flags = tl.analyse(events, ASSIGN, incidents={"A1", "A2"})
        self.assertIn("T5", rules(flags, "AG-1"))

    def test_clock_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "calls.csv"
            p.write_text("timestamp,agent,account,action\n2026-11-02 10:00:00,AG-1,A1,call_in\n")
            event = tl.load_events(p, {"calls": 120})[0]
            self.assertEqual(event.when, datetime(2026, 11, 2, 10, 2))
            self.assertEqual(event.source, "calls")

    def test_parsers(self):
        self.assertEqual(tl.parse_hours("07:30-19:00"), (time(7, 30), time(19, 0)))
        self.assertEqual(tl.parse_offset("calls=-90"), ("calls", -90))
        with self.assertRaises(ValueError):
            tl.parse_time("yesterday")


class ExampleTests(unittest.TestCase):
    def test_example_points_to_planted_agent(self):
        events = [e for f in ("logs.csv", "calls.csv", "transactions.csv")
                  for e in tl.load_events(EX / f, {"calls": 120})]
        flags = tl.analyse(events, tl.load_assignments(EX / "assignments.csv"), tl.load_incidents(EX / "incidents.csv"))
        scores = tl.agent_scores(flags)
        self.assertEqual(next(iter(scores)), "AG-07")
        self.assertEqual(rules(flags, "AG-07"), {"T1", "T2", "T3", "T4", "T5"})
        self.assertNotIn("AG-03", scores)  # legitimate change after the customer's own call

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "t.md", Path(tmp) / "t.json"
            code = main(["timeline", str(EX / "logs.csv"), str(EX / "calls.csv"), str(EX / "transactions.csv"),
                         "-a", str(EX / "assignments.csv"), "-i", str(EX / "incidents.csv"),
                         "--offset", "calls=+120", "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            text = md.read_text()
            self.assertIn("Timeline: account A102", text)
            self.assertNotIn("07069998877", text)  # masked by default
            self.assertEqual(next(iter(json.loads(js.read_text())["agents"])), "AG-07")

    def test_cli_bad_input(self):
        self.assertEqual(main(["timeline", "missing.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
