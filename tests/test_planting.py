import json
import shutil
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from fraudrecon import planting as pl
from fraudrecon.cli import main

EX = Path(__file__).resolve().parent.parent / "examples" / "planting"

try:
    import PIL  # noqa: F401
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def claim(cid, tree, coords="52.200000, 0.120000", site="S", recorder="v1", planted="2026-10-01",
          recorded="2026-10-01 10:00", inspected=None, edited=None, photo=""):
    lat, lon = (float(x) for x in coords.split(","))
    return pl.Claim(cid, tree, site, lat, lon, coords, recorder,
                    datetime.strptime(planted, "%Y-%m-%d").date(),
                    datetime.strptime(recorded, "%Y-%m-%d %H:%M"),
                    datetime.strptime(inspected, "%Y-%m-%d %H:%M") if inspected else None,
                    datetime.strptime(edited, "%Y-%m-%d %H:%M") if edited else None, photo)


def rules(flags):
    return {f.rule_id for f in flags}


CFG = pl.PlantingConfig(today=date(2026, 12, 1))


class RuleTests(unittest.TestCase):
    def run_rules(self, claims, sites=None):
        flags, _ = pl.analyse(claims, sites, None, CFG)
        return flags

    def test_duplicate_location(self):
        flags = self.run_rules([claim("A", "T1", "52.200000, 0.120000"), claim("B", "T2", "52.200005, 0.120005")])
        self.assertIn("P1", rules(flags))

    def test_far_apart_trees_are_fine(self):
        flags = self.run_rules([claim("A", "T1", "52.200000, 0.120000"), claim("B", "T2", "52.200200, 0.120000")])
        self.assertNotIn("P1", rules(flags))

    def test_same_tree_revisited_is_not_a_duplicate(self):
        flags = self.run_rules([claim("A", "T1"), claim("B", "T1")])
        self.assertNotIn("P1", rules(flags))

    def test_outside_site(self):
        sites = {"S": (52.2, 0.12, 0.3)}
        flags = self.run_rules([claim("A", "T1", "52.230000, 0.180000")], sites)
        self.assertIn("P2", rules(flags))

    def test_typed_coordinates(self):
        flags = self.run_rules([claim("A", "T1", "52.21, 0.14")])
        self.assertIn("P5", rules(flags))

    def test_edited_after_inspection(self):
        flags = self.run_rules([claim("A", "T1", inspected="2026-10-20 14:00", edited="2026-10-22 18:00")])
        self.assertIn("P6", rules(flags))

    def test_edit_before_inspection_is_fine(self):
        flags = self.run_rules([claim("A", "T1", inspected="2026-10-20 14:00", edited="2026-10-19 18:00")])
        self.assertNotIn("P6", rules(flags))

    def test_impossible_dates(self):
        self.assertIn("P7", rules(self.run_rules([claim("A", "T1", planted="2026-10-05", recorded="2026-10-01 10:00")])))
        self.assertIn("P7", rules(self.run_rules([claim("A", "T1", planted="2027-01-01", recorded="2027-01-02 10:00")])))

    def test_implausible_pace(self):
        many = [claim(f"C{i}", f"T{i}", f"52.{200000 + i * 100:06d}, 0.120000", recorded=f"2026-10-01 10:{i:02d}")
                for i in range(45)]
        flags = self.run_rules(many)
        pace = [f for f in flags if f.rule_id == "P8"]
        self.assertEqual(len(pace), 1)
        self.assertGreater(len(pace[0].claims), 40)

    def test_normal_pace_is_fine(self):
        few = [claim(f"C{i}", f"T{i}", f"52.{200000 + i * 100:06d}, 0.120000", recorded=f"2026-10-01 1{i // 6}:{(i % 6) * 10:02d}")
               for i in range(30)]
        self.assertNotIn("P8", rules(self.run_rules(few)))


class PhotoTests(unittest.TestCase):
    def test_exact_reuse_needs_no_pillow(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(EX / "photos" / "c002.png", Path(tmp) / "a.png")
            shutil.copy(EX / "photos" / "c002.png", Path(tmp) / "b.png")
            flags, _ = pl.analyse([claim("A", "T1", photo="a.png"), claim("B", "T2", "52.300000, 0.120000", photo="b.png")],
                                  photo_dir=tmp, config=CFG)
            self.assertIn("P3", rules(flags))

    @unittest.skipUnless(HAS_PIL, "Pillow not installed")
    def test_mirrored_photo(self):
        flags, _ = pl.analyse([claim("A", "T1", photo="c003.png"), claim("B", "T2", "52.300000, 0.120000", photo="c007.png")],
                              photo_dir=EX / "photos", config=CFG)
        p4 = [f for f in flags if f.rule_id == "P4"]
        self.assertEqual(len(p4), 1)
        self.assertIn("mirror image", p4[0].explain())

    @unittest.skipUnless(HAS_PIL, "Pillow not installed")
    def test_different_photos_are_fine(self):
        flags, _ = pl.analyse([claim("A", "T1", photo="c001.png"), claim("B", "T2", "52.300000, 0.120000", photo="c004.png")],
                              photo_dir=EX / "photos", config=CFG)
        self.assertFalse({"P3", "P4"} & rules(flags))

    def test_missing_photo_folder_is_noted(self):
        _, notes = pl.analyse([claim("A", "T1")], config=CFG)
        self.assertTrue(any("not checked" in n for n in notes))


class ExampleTests(unittest.TestCase):
    def test_example_end_to_end(self):
        claims = pl.load_claims(EX / "claims.csv")
        flags, _ = pl.analyse(claims, pl.load_sites(EX / "sites.csv"), EX / "photos", CFG)
        scores = pl.claim_scores(claims, flags)
        self.assertEqual(scores["C001"], 0)
        expected = {"P1", "P2", "P3", "P5", "P6", "P7", "P8"} | ({"P4"} if HAS_PIL else set())
        self.assertEqual(rules(flags), expected)

    def test_cli_masks_coordinates(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, js = Path(tmp) / "r.md", Path(tmp) / "r.json"
            code = main(["planting", str(EX / "claims.csv"), "-s", str(EX / "sites.csv"), "-p", str(EX / "photos"),
                         "-o", str(md), "--json", str(js)])
            self.assertEqual(code, 0)
            text = md.read_text()
            self.assertIn("Reused photo", text)
            self.assertNotIn("52.230410", text)
            self.assertIn("scores", json.loads(js.read_text()))

    def test_cli_bad_file(self):
        self.assertEqual(main(["planting", "missing.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
