import json
import tempfile
import unittest
from pathlib import Path

from fraudrecon import normalize as n
from fraudrecon.cli import main
from fraudrecon.compare import MATCH, MINOR, MISMATCH, MISSING_DECLARED, compare_field
from fraudrecon.engine import load_config, load_records, reconcile
from fraudrecon.report import mask

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class NormaliseTests(unittest.TestCase):
    def test_phone_ignores_country_code(self):
        self.assertEqual(n.phone("+234 803 111 2233"), n.phone("08031112233"))

    def test_name_ignores_titles_and_order(self):
        self.assertEqual(n.name("Mrs Adaeze OKAFOR"), n.name("okafor, adaeze"))

    def test_dates_are_day_first(self):
        self.assertEqual(str(n.parse_date("05/03/1991")), "1991-03-05")

    def test_address_expands_abbreviations(self):
        self.assertEqual(n.address("12 Allen Ave."), n.address("12 Allen Avenue"))


class CompareTests(unittest.TestCase):
    def check(self, ftype, a, b, expected, role=None):
        finding = compare_field("f", ftype, role or ftype, a, b)
        self.assertEqual(finding.status, expected, finding.reason)
        return finding

    def test_name_typo_is_minor(self):
        self.check("name", "Chinedu Okwu", "Chinedu Okwuosa", MINOR)

    def test_middle_name_omitted_is_minor(self):
        self.check("name", "Ada Okafor", "Ada Chioma Okafor", MINOR)

    def test_different_names_mismatch(self):
        self.check("name", "Tunde Bakare", "Kayode Olatunji", MISMATCH)

    def test_transposed_date_is_minor(self):
        f = self.check("date", "1991-03-05", "1991-05-03", MINOR)
        self.assertIn("transposed", f.reason)

    def test_unreadable_date_mismatch(self):
        self.check("date", "not a date", "1991-05-03", MISMATCH)

    def test_identifier_one_char_is_minor(self):
        self.check("id", "NIN7654321O", "NIN76543210", MINOR)

    def test_amount_within_tolerance(self):
        f = compare_field("income", "amount", "amount", "220,000", "225000", tolerance=0.05)
        self.assertEqual(f.status, MATCH)

    def test_amount_inflated(self):
        f = self.check("amount", "450000", "150000", MISMATCH)
        self.assertIn("higher", f.reason)

    def test_missing_declared(self):
        self.check("phone", "", "0803", MISSING_DECLARED)

    def test_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            compare_field("f", "colour", "colour", "a", "b")


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = load_config(EXAMPLES / "fields.json")
        declared = load_records(EXAMPLES / "declared.csv", config["key"])
        reference = load_records(EXAMPLES / "reference.csv", config["key"])
        cls.results = {r.case_id: r for r in reconcile(declared, reference, config)}

    def rules(self, case_id):
        return {i.rule_id for i in self.results[case_id].inferences}

    def test_clean_case_scores_zero(self):
        self.assertEqual(self.results["C001"].score, 0)

    def test_identity_substitution(self):
        self.assertIn("R1", self.rules("C002"))

    def test_synthetic_identity(self):
        self.assertIn("R2", self.rules("C003"))

    def test_contact_change(self):
        self.assertIn("R3", self.rules("C004"))

    def test_inflated_income(self):
        self.assertIn("R4", self.rules("C005"))

    def test_many_minor(self):
        self.assertEqual(self.rules("C006"), {"R5"})

    def test_shared_phone_links_cases(self):
        linked = {l.field for l in self.results["C007"].links}
        self.assertEqual(linked, {"phone"})
        self.assertIn("C008", self.results["C007"].links[0].cases)

    def test_missing_reference(self):
        self.assertFalse(self.results["C009"].reference_found)

    def test_explanations_read_as_arguments(self):
        text = self.results["C002"].inferences[0].explain()
        self.assertTrue(text.startswith("Because "))


class ReportTests(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(mask("08031112233", "phone"), "*********33")
        self.assertEqual(mask("Adaeze Okafor", "name"), "A. O.")
        self.assertEqual(mask("250000", "amount"), "250000")

    def test_cli_writes_masked_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "r.md", Path(tmp) / "r.json"
            code = main([
                str(EXAMPLES / "declared.csv"), str(EXAMPLES / "reference.csv"),
                "-c", str(EXAMPLES / "fields.json"), "-o", str(md), "--json", str(js),
                "--fail-on", "medium",
            ])
            self.assertEqual(code, 2)
            report = md.read_text()
            self.assertIn("Possible identity substitution", report)
            self.assertNotIn("Tunde Bakare", report)
            data = json.loads(js.read_text())
            self.assertTrue(data["masked"])
            self.assertEqual(data["unmatched_reference"], ["C010"])

    def test_cli_bad_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{}")
            self.assertEqual(main(["a.csv", "b.csv", "-c", str(bad)]), 1)


if __name__ == "__main__":
    unittest.main()
