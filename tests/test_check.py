"""tools/check.py passes a sound catalogue and refuses every broken
example in tests/broken/, each for the rule it names and no other."""

import os
import re
import tempfile
import unittest

import helpers
import check


class CheckTests(unittest.TestCase):
    def test_the_fixture_passes(self):
        report, allowed = check.check(helpers.FIXTURE)
        self.assertEqual(report.failures, [])
        self.assertEqual(report.warnings, [])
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
                report, _ = check.check(root, base)
                failed = {failure[0] for failure in report.failures}
                if example.get("warning"):
                    self.assertEqual(failed, set())
                    self.assertIn(example["rule"], {warning[0] for warning in report.warnings})
                else:
                    self.assertIn(example["rule"], failed)
                    self.assertEqual(failed - set(example.get("also", [])), {example["rule"]})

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
        for name in ("check.py", "rules.py"):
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
