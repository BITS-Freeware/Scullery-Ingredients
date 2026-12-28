"""tools/check.py passes a sound catalogue and refuses every broken
example in tests/broken/, each for the rule it names and no other."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import helpers
import check
import rules


class StandardTests(unittest.TestCase):
    """Which pages count as a standard of identity (docs/ROADMAP.md, rule
    6)."""
    ECFR = "https://www.ecfr.gov/current/"

    def test_a_section_of_the_parts_the_roadmap_names_is_a_standard(self):
        for path in ("title-21/section-131.110",
                     "title-21/chapter-I/subchapter-B/part-169/subpart-B/section-169.140",
                     "title-21/part-164/section-164.150",
                     "title-9/chapter-III/subchapter-A/part-319/subpart-C/section-319.15",
                     "title-27/part-4/section-4.21",
                     "title-27/chapter-I/subchapter-A/part-4/subpart-C/section-4.28",
                     "title-27/section-5.143",
                     "title-27/part-5/section-5.166"):
            self.assertTrue(rules.is_standard(self.ECFR + path), path)
        self.assertTrue(rules.is_standard(
            "https://www.ecfr.gov/on/2026-12-01/title-27/section-4.21"))

    def test_a_part_or_a_subpart_is_no_standard(self):
        """It doesn't say which food. Nor does a section of general rules,
        or a section named under another part."""
        for path in ("title-21/chapter-I/subchapter-B/part-169",
                     "title-21/chapter-I/subchapter-B/part-169/subpart-B",
                     "title-21/chapter-I/subchapter-B/part-169/subpart-A/section-169.3",
                     "title-21/chapter-I/subchapter-B/part-164/subpart-B/section-169.140",
                     "title-21/section-169",
                     "title-21/section-131.3",
                     "title-21/section-130.10",
                     "title-21",
                     "title-9/chapter-III/subchapter-A/part-319",
                     "title-27/chapter-I/subchapter-A/part-4",
                     "title-27/chapter-I/subchapter-A/part-4/subpart-C",
                     "title-27/chapter-I/subchapter-A/part-5/subpart-I",
                     "title-27/section-4.21a"):
            self.assertFalse(rules.is_standard(self.ECFR + path), path)
        self.assertFalse(rules.is_standard("https://www.ecfr.gov/search/title-21/section-169.140"))

    def test_a_codex_standard_is_its_own_file(self):
        fao = "https://www.fao.org/"
        self.assertTrue(rules.is_standard(fao + "input/download/standards/363/CXS_117e.pdf"))
        self.assertTrue(rules.is_standard(
            fao + "fao-who-codexalimentarius/sh-proxy/en/?lnk=1&url=CXS%2B117-1981%252FCXS_117e.pdf"))
        for page in ("fao-who-codexalimentarius/codex-texts/list-standards/en/",
                     "fao-who-codexalimentarius/codex-texts/list-standards/en/?q=CXS_117",
                     "fao-who-codexalimentarius/sh-proxy/en/?x=CXS",
                     "fao-who-codexalimentarius/sh-proxy/en/?lnk=1&url=guidelines",
                     "fao-who-codexalimentarius/about-codex/en/"):
            self.assertFalse(rules.is_standard(fao + page), page)

    def test_wine_and_spirits_have_their_own_standards(self):
        wine, spirit = self.ECFR + "title-27/section-4.21", self.ECFR + "title-27/section-5.143"
        self.assertEqual(rules.standard_of(wine), rules.WINE)
        self.assertEqual(rules.standard_of(spirit), rules.SPIRIT)
        self.assertEqual(rules.standard_of(self.ECFR + "title-21/section-131.110"), "food")

    def test_other_pages_of_those_parts_are_no_standard(self):
        """The sections on declaring allergens, a search page, and paths
        that only hold the right words."""
        for path in ("title-27/chapter-I/subchapter-A/part-4/subpart-D/section-4.32a",
                     "title-27/section-4.32a",
                     "title-27/section-4.29",
                     "title-27/section-4.2",
                     "title-27/chapter-I/subchapter-A/part-5/subpart-E/section-5.82",
                     "title-27/section-5.82",
                     "title-27/section-5.140",
                     "title-27/section-5.167",
                     "title-27/section-5.1431",
                     "title-27/chapter-I/subchapter-A/part-7/section-4.21",
                     "title-27/chapter-I/subchapter-A/part-24/part-4",
                     "title-27/part-4/subpart-D",
                     "title-27/part-5/subpart-C/section-5.143",
                     "title-27/part-4/extra"):
            self.assertFalse(rules.is_standard(self.ECFR + path), path)
        self.assertFalse(rules.is_standard("https://www.ecfr.gov/search/title-27/part-4"))
        self.assertFalse(rules.is_standard("https://www.ecfr.gov/title-27/part-4"))

    def test_other_parts_are_not(self):
        """Part 7 of title 27 is beer's labeling, and has no standard of
        identity. Parts 40 and 41 only start with a 4."""
        for path in ("title-27/chapter-I/subchapter-A/part-7",
                     "title-27/chapter-I/subchapter-A/part-24/section-24.4",
                     "title-27/chapter-I/subchapter-A/part-40",
                     "title-27/chapter-I/subchapter-A/part-41/section-41.5",
                     "title-21/chapter-I/subchapter-A/part-4",
                     "title-21/chapter-I/subchapter-B/part-101",
                     "title-9/chapter-III/subchapter-A/part-317"):
            self.assertFalse(rules.is_standard(self.ECFR + path), path)

    def test_only_the_regulations_own_site_counts(self):
        self.assertFalse(rules.is_standard(
            "https://example.com/current/title-27/chapter-I/subchapter-A/part-4"))


class CheckTests(unittest.TestCase):
    def test_the_fixture_passes(self):
        report, allowed = check.check(helpers.FIXTURE)
        self.assertEqual(report.failures, [])
        self.assertEqual([warning[:2] for warning in report.warnings],
                         [("whole-kind", "flour")])
        self.assertEqual(allowed, [])

    def test_every_broken_example_is_refused(self):
        for name, example in helpers.examples():
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                root = helpers.copy_fixture(folder)
                for edit in example["edits"]:
                    helpers.apply(root, edit)
                base = None
                if "baseFaults" in example:
                    base = os.path.join(folder, "base-faults.json")
                    helpers.catalogue.write_json(base, example["baseFaults"])
                report, _ = check.check(root, base, helpers.FIXTURE if example.get("base") else None)
                failed = {failure[0] for failure in report.failures}
                if example.get("warning"):
                    self.assertEqual(failed, set())
                    warned = {w[1] for w in report.warnings if w[0] == example["rule"]}
                    self.assertTrue(warned)
                    if "entries" in example:
                        self.assertEqual(warned, set(example["entries"]))
                else:
                    self.assertIn(example["rule"], failed)
                    self.assertEqual(failed - set(example.get("also", [])), {example["rule"]})

    def test_only_the_warnings_main_lacks_are_new(self):
        """Compared with a copy of main, the checker shows the warnings the
        change brought and not the ones that stood before."""
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            for name in ("warning-plural", "warning-density"):
                for edit in helpers.catalogue.read_json(
                        os.path.join(helpers.BROKEN, name + ".json"))["edits"]:
                    helpers.apply(root, edit)
            both, _ = check.check(root, base=helpers.FIXTURE)
            self.assertEqual(both.failures, [])
            self.assertEqual({w[0] for w in check.new_warnings(both, helpers.FIXTURE)},
                             {"plural", "density"})
            self.assertEqual(check.new_warnings(both, root), [])

    def test_the_command_compares_with_a_copy_of_main(self):
        """What the `validate` workflow runs."""
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)

            def run():
                return subprocess.run(
                    [sys.executable, "-I", check.__file__, "--root", root, "--base",
                     helpers.FIXTURE], capture_output=True, text=True, check=False)
            same = run()
            self.assertEqual(same.returncode, 0, same.stdout)
            self.assertIn("1 warnings (0 new, shown above)", same.stdout)
            helpers.apply(root, {"file": "seed/ingredient-taxonomy.json", "after": "\n"})
            edited = run()
            self.assertEqual(edited.returncode, 1)
            self.assertIn("error seed-changed seed/ingredient-taxonomy.json", edited.stdout)

    def test_a_link_under_seed_is_a_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            before = check.seed_files(root)
            self.assertEqual(set(before), {"ingredient-taxonomy.json"})
            seed = os.path.join(root, "seed")
            os.symlink("ingredient-taxonomy.json", os.path.join(seed, "copy.json"))
            os.symlink(os.path.join(helpers.FIXTURE, "catalogue"), os.path.join(seed, "more"))
            found = check.seed_files(root)
            self.assertEqual(found["copy.json"], b"a link")
            self.assertEqual(found["more"], b"a link")
            self.assertEqual(set(found), {"ingredient-taxonomy.json", "copy.json", "more"})

    def test_the_fault_list_is_not_read_through_a_link(self):
        faults = {"faults": [{"entry": "oat", "rule": "basis-missing"}]}
        edit = {"file": "catalogue/ingredients/pantry/staples.json",
                "at": ["entries", {"id": "oat"}, "basis"], "delete": True}
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, edit)
            elsewhere = os.path.join(folder, "elsewhere")
            os.makedirs(elsewhere)
            helpers.catalogue.write_json(os.path.join(elsewhere, "seed-faults.json"), faults)
            shutil.rmtree(os.path.join(root, "tests"), ignore_errors=True)
            os.symlink(elsewhere, os.path.join(root, "tests"))
            report, allowed = check.check(root)
            self.assertEqual(allowed, [])
            self.assertEqual({f[0] for f in report.failures}, {"basis-missing", "unreadable"})

    def test_a_listed_survey_term_gives_no_warning(self):
        """With its reason written down, the term is neither a warning nor
        a failure. Without the listing, it is the warning."""
        example = helpers.catalogue.read_json(
            os.path.join(helpers.ALLOWED, "survey-term-listed-with-a-reason.json"))
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, example["edits"][0])
            report, _ = check.check(root)
            self.assertEqual([w[:2] for w in report.warnings if w[0] == "survey-term"],
                             [("survey-term", "soy-sauce")])
            helpers.apply(root, example["edits"][1])
            report, _ = check.check(root)
            self.assertEqual(report.failures, [])
            self.assertEqual([w for w in report.warnings if w[0] == "survey-term"], [])

    def test_a_listed_parent_keeps_its_warning_with_the_reason_beside_it(self):
        """A reason for leaving a parent as it is clears nothing: the
        warning stands, and the reason is printed with it."""
        example = helpers.catalogue.read_json(
            os.path.join(helpers.ALLOWED, "parent-reason-listed-beside-its-warning.json"))
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, example["edits"][0])
            report, _ = check.check(root)
            plain = [w for w in report.warnings if w[:2] == ("parent-lacks", "oat")]
            self.assertEqual(len(plain), 1)
            self.assertNotIn("The reason it stays so", plain[0][2])
            helpers.apply(root, example["edits"][1])
            report, _ = check.check(root)
            self.assertEqual(report.failures, [])
            listed = [w for w in report.warnings if w[:2] == ("parent-lacks", "oat")]
            self.assertEqual(len(listed), 1)
            self.assertTrue(listed[0][2].startswith(plain[0][2]))
            self.assertIn("The reason it stays so: Oat cakes are a made food", listed[0][2])

    def test_a_name_is_a_term_in_the_plural_or_with_a_hyphen(self):
        """A term is what a label says, so it is often the plural of the
        name, and a hyphen in either is a space."""
        terms = {"file": "evidence/soy-sauce.json", "at": ["terms"],
                 "set": ["soy sauces", "shoyu-sauce"]}
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, terms)
            report, _ = check.check(root)
            self.assertEqual([w for w in report.warnings if w[0] == "survey-name"], [])
            helpers.apply(root, dict(terms, set=["soy sauces"]))
            report, _ = check.check(root)
            self.assertEqual([w[:2] for w in report.warnings if w[0] == "survey-name"],
                             [("survey-name", "soy-sauce")])
            self.assertIn("1 of its names isn't a term of its survey ('shoyu sauce')",
                          report.warnings[-1][2] + report.warnings[0][2])

    def test_a_plural_that_folds_to_another_word_is_still_the_name(self):
        """ "Olives" folds to "olif", and the name is "olive". A label
        says "olives", so that term covers the name."""
        staples = "catalogue/ingredients/pantry/staples.json"
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, {"file": staples, "at": ["entries", {"id": "soy-sauce"}, "aliases"],
                                 "set": ["shoyu sauce", "soy olive", "soy potato"]})
            helpers.apply(root, {"file": staples,
                                 "at": ["entries", {"id": "soy-sauce"}, "aliasesSince"],
                                 "set": {"soy olive": 3, "soy potato": 3}})
            helpers.apply(root, {"file": "evidence/soy-sauce.json", "at": ["terms"],
                                 "set": ["soy sauce", "shoyu sauce", "soy olives", "soy potatoes"]})
            report, _ = check.check(root)
            self.assertEqual([w for w in report.warnings if w[0] == "survey-name"], [])
            helpers.apply(root, {"file": "evidence/soy-sauce.json", "at": ["terms"],
                                 "set": ["soy sauce", "shoyu sauce"]})
            report, _ = check.check(root)
            self.assertEqual([w[2].split(":")[0] for w in report.warnings if w[0] == "survey-name"],
                             ["2 of its names aren't terms of its survey "
                              "('soy olive', 'soy potato')"])

    def test_every_allowed_example_passes(self):
        """Ordinary edits a rule might wrongly refuse. A check that cries
        wolf gets switched off."""
        for name, example in helpers.examples(helpers.ALLOWED):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                root = helpers.copy_fixture(folder)
                for edit in example["edits"]:
                    helpers.apply(root, edit)
                report, _ = check.check(root)
                self.assertEqual(report.failures, [])

    def test_the_plural_warning_is_given_once_and_not_for_mass_nouns(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, {
                "file": "catalogue/ingredients/pantry/staples.json",
                "at": ["entries", {"id": "almond-butter"}, "aliases"],
                "set": ["almond cookie", "nut cookie", "almond tofu"]})
            report, _ = check.check(root)
        plural = [warning for warning in report.warnings if warning[0] == "plural"]
        self.assertEqual(len(plural), 1)
        self.assertIn("cookies", plural[0][2])

    def test_every_rule_has_a_broken_example(self):
        rules = set()
        for name in ("check.py", "rules.py", "lines.py"):
            with open(os.path.join(helpers.REPOSITORY, "tools", name), encoding="utf-8") as handle:
                rules |= set(re.findall(r"\.(?:fail|warn)\(\s*\"([a-z-]+)\"", handle.read()))
        shown = {example["rule"] for _, example in helpers.examples()}
        self.assertEqual(rules - shown, set())
        self.assertEqual(shown - rules, set())

    def test_this_repository_passes(self):
        report, _ = check.check(helpers.REPOSITORY)
        self.assertEqual(report.failures, [])

    def test_a_known_fault_is_let_through_and_counted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            staples = "catalogue/ingredients/pantry/staples.json"
            helpers.apply(root, {"file": staples, "at": ["entries", {"id": "oat"}, "basis"],
                                 "delete": True})
            helpers.apply(root, {"file": "tests/seed-faults.json", "write": {
                "faults": [{"entry": "oat", "rule": "basis-missing"}]}})
            report, allowed = check.check(root)
            self.assertEqual(report.failures, [])
            self.assertEqual([failure[:2] for failure in allowed], [("basis-missing", "oat")])


if __name__ == "__main__":
    unittest.main()
