import unittest
from pathlib import Path

from fraudrecon import names
from fraudrecon import normalize as n
from fraudrecon.compare import MATCH, MINOR, MISMATCH, compare_field, compare_name
from fraudrecon.engine import load_config, load_records, reconcile
from fraudrecon.report import mask

EX = Path(__file__).resolve().parent.parent / "examples" / "names_and_locations"


class NameVariantTests(unittest.TestCase):
    def status(self, a, b):
        return compare_name(a, b)[0]

    def test_known_spelling_variants_match(self):
        for a, b in [("Muhammad Bello", "Mohammed Bello"), ("Aishat Yusuff", "Aisha Yusuf"),
                     ("Fatimah Ibrahim", "Fatima Ibraheem"), ("Usman Ali", "Uthman Ali")]:
            self.assertEqual(self.status(a, b), MATCH, (a, b))

    def test_oluwa_and_olu_are_the_same_prefix(self):
        self.assertEqual(self.status("Oluwaseun Adeyemi", "Oluseun Adeyemi"), MATCH)

    def test_short_forms_are_minor_and_explained(self):
        for a, b in [("Seun Adeyemi", "Oluwaseun Adeyemi"), ("Emeka Obi", "Chukwuemeka Obi"),
                     ("Tunde Bakare", "Babatunde Bakare"), ("Rahman Bello", "Abdulrahman Bello")]:
            status, _, reason = compare_name(a, b)
            self.assertEqual(status, MINOR, (a, b))
            self.assertIn("short form", reason)

    def test_different_prefixes_are_different_names(self):
        self.assertEqual(self.status("Adeola Ojo", "Oluola Ojo"), MISMATCH)

    def test_different_people_still_mismatch(self):
        self.assertEqual(self.status("Tunde Bakare", "Kayode Olatunji"), MISMATCH)

    def test_extra_middle_name_with_variant(self):
        status, _, reason = compare_name("Fatimah Musa Ibrahim", "Fatima Ibrahim")
        self.assertEqual(status, MINOR)
        self.assertIn("musa", reason)

    def test_phonetic_key(self):
        self.assertEqual(names.phonetic_key("philip"), names.phonetic_key("filip"))
        self.assertEqual(names.phonetic_key("adeyemmi"), names.phonetic_key("adeyemi"))


class LocationTests(unittest.TestCase):
    def test_parse_coordinates(self):
        self.assertEqual(n.coordinates("6.6018, 3.3515"), (6.6018, 3.3515))
        self.assertIsNone(n.coordinates("Ikeja"))
        self.assertIsNone(n.coordinates("95, 200"))

    def test_distance(self):
        # Ikeja to Lekki is roughly 22 km
        self.assertAlmostEqual(n.distance_km((6.6059, 3.3491), (6.4474, 3.4720)), 22.2, delta=0.5)

    def test_location_grades(self):
        near = compare_field("gps", "location", "location", "6.6018, 3.3515", "6.6019, 3.3517", tolerance=0.5)
        close = compare_field("gps", "location", "location", "6.4550, 3.3941", "6.4612, 3.3980", tolerance=0.5)
        far = compare_field("gps", "location", "location", "6.6059, 3.3491", "6.4474, 3.4720", tolerance=0.5)
        self.assertEqual((near.status, close.status, far.status), (MATCH, MINOR, MISMATCH))

    def test_unreadable_coordinates(self):
        f = compare_field("gps", "location", "location", "somewhere", "6.6, 3.3")
        self.assertEqual(f.status, MISMATCH)

    def test_locations_are_fully_masked(self):
        self.assertEqual(mask("6.6018, 3.3515", "location"), "(hidden)")


class ExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = load_config(EX / "fields.json")
        results = reconcile(load_records(EX / "declared.csv", "case_id"),
                            load_records(EX / "reference.csv", "case_id"), config)
        cls.r = {x.case_id: x for x in results}

    def test_variants_do_not_flag_honest_applicants(self):
        for case in ("N001", "N002", "N003"):
            self.assertEqual(self.r[case].score, 0, case)

    def test_location_rule(self):
        self.assertEqual({i.rule_id for i in self.r["N004"].inferences}, {"R7"})
        self.assertEqual(self.r["N004"].band, "medium")

    def test_lookalike_name_with_matching_id_is_flagged(self):
        self.assertIn("R1", {i.rule_id for i in self.r["N005"].inferences})


if __name__ == "__main__":
    unittest.main()
