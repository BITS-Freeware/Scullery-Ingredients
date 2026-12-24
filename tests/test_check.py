"""tools/check.py passes a sound catalogue and refuses every broken
example in tests/broken/, each for the rule it names and no other."""

import os
import re
import subprocess
import sys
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
                report, _ = check.check(root, base, helpers.FIXTURE if example.get("base") else None)
                failed = {failure[0] for failure in report.failures}
                if example.get("warning"):
                    self.assertEqual(failed, set())
                    self.assertIn(example["rule"], {warning[0] for warning in report.warnings})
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
            self.assertIn("0 warnings (0 new, shown above)", same.stdout)
            helpers.apply(root, {"file": "seed/ingredient-taxonomy.json", "after": "\n"})
            edited = run()
            self.assertEqual(edited.returncode, 1)
            self.assertIn("error seed-changed seed/ingredient-taxonomy.json", edited.stdout)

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
