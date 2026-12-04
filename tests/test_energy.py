import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from fraudrecon import energy as en
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "energy"


def meter(mid, site="S1", kind="import", serial="", installed=None, cap=None):
    return en.Meter(mid, site, kind, serial, installed, cap)


def reads(mid, values, source="smart", replaced_at=None, start_month=1):
    out = []
    for i, v in enumerate(values):
        out.append(en.Reading(mid, date(2026, start_month + i, 1), float(v), str(v), source, replaced_at == i))
    return out


def rules(meters, readings, equipment=None):
    flags, _ = en.analyse(meters, readings, equipment)
    return {f.rule_id for f in flags}


class ImportMeterTests(unittest.TestCase):
    def test_backwards_reading(self):
        m = {"A": meter("A")}
        self.assertIn("E1", rules(m, reads("A", [100, 400, 300, 600])))

    def test_meter_exchange_is_not_backwards(self):
        m = {"A": meter("A")}
        self.assertNotIn("E1", rules(m, reads("A", [100, 400, 10, 300], replaced_at=2)))

    def test_stopped_meter(self):
        m = {"A": meter("A")}
        found = rules(m, reads("A", [100, 400, 700, 700, 700, 700]))
        self.assertIn("E2", found)
        self.assertNotIn("E3", found)  # not double counted

    def test_short_pause_is_fine(self):
        m = {"A": meter("A")}
        self.assertNotIn("E2", rules(m, reads("A", [100, 400, 400, 700])))

    def test_consumption_collapse(self):
        m = {"A": meter("A")}
        self.assertIn("E3", rules(m, reads("A", [0, 300, 600, 900, 1200, 1230, 1260])))

    def test_steady_use_is_fine(self):
        m = {"A": meter("A")}
        self.assertEqual(rules(m, reads("A", [0, 300, 590, 900, 1210, 1500])), set())

    def test_made_up_readings(self):
        m = {"A": meter("A")}
        self.assertIn("E4", rules(m, reads("A", [1000, 1250, 1500, 1755, 2000], source="customer")))

    def test_natural_customer_readings_are_fine(self):
        m = {"A": meter("A")}
        self.assertNotIn("E4", rules(m, reads("A", [1003, 1251, 1498, 1756, 2007], source="customer")))


class GenerationTests(unittest.TestCase):
    def test_above_capacity(self):
        m = {"G": meter("G", kind="generation", cap=4.0, installed=date(2025, 1, 1))}
        flags, _ = en.analyse(m, reads("G", [0, 500, 1800]))
        e5 = [f for f in flags if f.rule_id == "E5"]
        self.assertEqual(len(e5), 1)  # one flag per meter
        self.assertIn("1 of 2 periods", e5[0].explain())

    def test_realistic_generation_is_fine(self):
        m = {"G": meter("G", kind="generation", cap=4.0, installed=date(2025, 1, 1))}
        self.assertEqual(rules(m, reads("G", [0, 100, 280, 600])), set())

    def test_missing_capacity_is_noted(self):
        m = {"G": meter("G", kind="generation")}
        _, notes = en.analyse(m, reads("G", [0, 100]))
        self.assertTrue(any("capacity_kw" in n for n in notes))

    def test_export_exceeds_generation(self):
        m = {"G": meter("G", kind="generation", cap=4.0), "X": meter("X", kind="export")}
        r = reads("G", [0, 100, 250]) + reads("X", [0, 80, 400])
        self.assertIn("E6", rules(m, r))

    def test_generation_before_installation(self):
        m = {"G": meter("G", kind="generation", cap=4.0, installed=date(2026, 3, 15))}
        self.assertIn("E7", rules(m, reads("G", [10, 60, 120, 300])))


class EquipmentTests(unittest.TestCase):
    def test_same_serial_at_two_sites(self):
        m = {"A": meter("A", site="S1"), "B": meter("B", site="S2")}
        found, _ = en.analyse(m, [], [("INV-1", "inverter", "S1"), ("INV-1", "inverter", "S2")])
        self.assertEqual({f.site_id for f in found if f.rule_id == "E8"}, {"S1", "S2"})


class ExampleTests(unittest.TestCase):
    def test_example_end_to_end(self):
        meters = en.load_meters(EX / "meters.csv")
        flags, _ = en.analyse(meters, en.load_readings(EX / "readings.csv"), en.load_equipment(EX / "equipment.csv"))
        scores = en.site_scores(meters, flags)
        self.assertEqual(scores["SITE01"], 0)   # genuine household with solar
        self.assertEqual(scores["SITE10"], 0)   # legitimate meter exchange
        expected = {"SITE02": "E1", "SITE03": "E2", "SITE04": "E3", "SITE05": "E4",
                    "SITE06": "E5", "SITE07": "E7", "SITE08": "E8", "SITE09": "E8"}
        for site, rule in expected.items():
            self.assertIn(rule, {f.rule_id for f in flags if f.site_id == site}, site)
        self.assertIn("E6", {f.rule_id for f in flags if f.site_id == "SITE06"})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "e.md", Path(tmp) / "e.json"
            code = main(["energy", str(EX / "meters.csv"), str(EX / "readings.csv"), "-e", str(EX / "equipment.csv"),
                         "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            self.assertIn("Generation above capacity", md.read_text())
            self.assertEqual(json.loads(js.read_text())["scores"]["SITE01"], 0)

    def test_cli_bad_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "m.csv"
            bad.write_text("meter_id,site_id,kind\nA,S1,gas\n")
            self.assertEqual(main(["energy", str(bad), str(EX / "readings.csv")]), 1)


if __name__ == "__main__":
    unittest.main()
