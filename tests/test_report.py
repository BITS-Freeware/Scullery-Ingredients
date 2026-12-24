"""tools/report.py: the change report lists every loosening, and the
`shrank` check holds until the maintainer approves that very list."""

import json
import subprocess
import sys
import tempfile
import unittest

import helpers
import report

STAPLES = "catalogue/ingredients/pantry/staples.json"
ALLERGENS = "catalogue/allergens.json"


def changed(*edits):
    """The report for the fixture with these edits made to it."""
    with tempfile.TemporaryDirectory() as folder:
        root = helpers.copy_fixture(folder)
        for edit in edits:
            helpers.apply(root, edit)
        return report.compare(report.Built(helpers.FIXTURE), report.Built(root))


def staple(identifier, key, **edit):
    return {"file": STAPLES, "at": ["entries", {"id": identifier}, key], **edit}


NEW = {"id": "egg-flour", "kind": "ingredient", "name": "egg flour", "parentId": "flour",
       "basis": "whole", "since": 3}


class ReportTests(unittest.TestCase):
    def test_no_change_is_no_loosening(self):
        found = changed()
        self.assertEqual({key for key, items in found.items() if items}, set())
        self.assertIsNone(report.fingerprint(found["loosenings"]))
        self.assertIn("No loosening", report.markdown(found))

    def test_this_repository_against_itself(self):
        built = report.Built(helpers.REPOSITORY)
        self.assertEqual(report.compare(built, built)["loosenings"], [])

    def test_a_dropped_content_is_a_loosening(self):
        found = changed(staple("mayonnaise", "contains", delete=True))
        self.assertEqual(found["loosenings"], [{
            "what": "entry", "entry": "mayonnaise",
            "allergens": {"egg": ["contains", None]},
            "contents": {"eggs": ["contains", None]}}])

    def test_contains_made_into_may_is_a_loosening(self):
        found = changed(staple("mayonnaise", "contains", delete=True),
                        staple("mayonnaise", "mayContain", set=["soy-sauce", "egg"]))
        self.assertEqual(found["loosenings"][0]["allergens"], {"egg": ["contains", "may"]})

    def test_an_entry_left_out_is_a_loosening(self):
        found = changed(staple("mayonnaise", "basis", set="unknown"))
        self.assertEqual(found["leftOut"], ["mayonnaise"])
        self.assertEqual(found["noLongerRead"], [{"name": "mayonnaise", "was": ["mayonnaise"]}])
        self.assertEqual(found["loosenings"], [{
            "what": "left out", "entry": "mayonnaise",
            "allergens": {"egg": ["contains", None], "soy": ["may", None],
                          "wheat": ["may", None]}}])

    def test_a_new_name_is_read_as_the_last_build_read_it(self):
        """"egg flour" read as egg and flour. The new entry holds no egg, and
        it isn't plain flour, which may be wheat."""
        found = changed({"file": STAPLES, "at": ["entries"], "append": NEW})
        self.assertEqual(found["added"], ["egg-flour"])
        self.assertEqual(found["readsDifferently"],
                         [{"name": "egg flour", "was": ["egg", "flour"], "now": ["egg-flour"]}])
        names = [item for item in found["loosenings"] if item["what"] == "name"]
        self.assertEqual(len(names), 1)
        self.assertEqual(names[0]["allergens"],
                         {"egg": ["contains", None], "wheat": ["may", None]})

    def test_a_new_name_that_read_as_nothing_is_no_loosening(self):
        new = dict(NEW, id="rye", name="rye", parentId="pantry")
        found = changed({"file": STAPLES, "at": ["entries"], "append": new})
        self.assertEqual(found["added"], ["rye"])
        self.assertEqual(found["loosenings"], [])

    def test_a_new_alias_is_read_the_same_way(self):
        found = changed(staple("oat", "aliases", set=["milk oat"]))
        self.assertEqual(found["aliasesAdded"], [{"entry": "oat", "names": ["milk oat"]}])
        self.assertEqual(found["loosenings"][0]["allergens"], {"milk": ["contains", None]})

    def test_a_removed_alias_that_reads_as_less_is_a_loosening(self):
        """Without the alias, "wholemeal flour" reads as plain flour, which
        only may hold wheat."""
        found = changed(staple("wheat-flour", "aliases",
                               set=["all-purpose flour", "all purpose flour"]),
                        staple("wheat-flour", "aliasesSince", delete=True))
        self.assertEqual(found["aliasesRemoved"],
                         [{"entry": "wheat-flour", "names": ["wholemeal flour"]}])
        self.assertEqual(found["loosenings"], [{
            "what": "name", "name": "wholemeal flour", "was": ["wheat-flour"], "now": ["flour"],
            "allergens": {"wheat": ["contains", "may"]},
            "contents": {"wheat-flour": ["contains", "may"]}}])

    def test_a_moved_entry_loosens_itself_and_its_old_parent(self):
        found = changed(staple("wheat-flour", "parentId", set="pantry"))
        self.assertEqual(found["moved"],
                         [{"entry": "wheat-flour", "from": ["flour"], "to": ["pantry"]}])
        by_entry = {item["entry"]: item for item in found["loosenings"]}
        self.assertEqual(by_entry["wheat-flour"]["contents"], {"flour": ["contains", None]})
        self.assertEqual(by_entry["flour"]["contents"], {"wheat-flour": ["may", None]})

    def test_a_class_that_loses_an_entry_is_a_loosening(self):
        found = changed({"file": ALLERGENS, "at": ["classes", {"id": "egg"}, "nodes"], "set": []})
        self.assertEqual({item["entry"] for item in found["loosenings"]}, {"egg", "mayonnaise"})

    def test_growth_is_listed_and_is_no_loosening(self):
        found = changed(staple("oat", "contains", set=["milk"]))
        self.assertEqual(found["loosenings"], [])
        self.assertEqual(found["grew"],
                         [{"entry": "oat", "allergens": {"milk": ["contains", None]}}])

    def test_a_retired_entry_is_listed(self):
        found = changed(staple("oat", "status", set="retired"))
        self.assertEqual(found["retired"], ["oat"])

    def test_a_weight_that_moves_by_more_than_a_tenth_is_listed(self):
        flour = ["entries", {"id": "flour"}, "weights", {"unit": "cup", "grams": "125"}, "grams"]
        found = changed({"file": STAPLES, "at": flour, "set": "140"})
        self.assertEqual(found["weights"], [{"entry": "flour", "unit": "cup", "form": None,
                                             "from": "125", "to": "140"}])
        self.assertEqual(changed({"file": STAPLES, "at": flour, "set": "130"})["weights"], [])

    def test_a_catalogue_that_cannot_be_built_is_not_compared(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, staple("soy-sauce", "basis", set="unknown"))
            with self.assertRaises(ValueError):
                report.Built(root)

    def test_the_approval_names_the_list(self):
        one = changed(staple("mayonnaise", "contains", delete=True))["loosenings"]
        two = changed(staple("mayonnaise", "basis", set="unknown"))["loosenings"]
        mark = report.fingerprint(one)
        self.assertRegex(mark, r"^[0-9a-f]{12}$")
        self.assertNotEqual(mark, report.fingerprint(two))
        label = "loosening approved " + mark
        self.assertTrue(report.approved(json.dumps(["bug", label]), mark))
        self.assertTrue(report.approved(json.dumps([" Loosening  Approved " + mark]), mark))
        self.assertFalse(report.approved(json.dumps([label]), report.fingerprint(two)))
        self.assertFalse(report.approved(json.dumps(["loosening approved"]), mark))
        self.assertFalse(report.approved(json.dumps(["not " + label]), mark))
        self.assertFalse(report.approved(json.dumps(label), mark))
        self.assertFalse(report.approved(label, mark))
        self.assertFalse(report.approved("", mark))
        self.assertFalse(report.approved(None, mark))

    def test_the_check_holds_until_the_label_is_there(self):
        """The command the `shrank` workflow runs."""
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            helpers.apply(root, staple("mayonnaise", "contains", delete=True))
            mark = report.fingerprint(
                report.compare(report.Built(helpers.FIXTURE), report.Built(root))["loosenings"])

            def run(labels, copy=root):
                command = [sys.executable, "-I", report.__file__, "--base", helpers.FIXTURE,
                           "--root", copy, "--approval"]
                return subprocess.run(command, capture_output=True, text=True, check=False,
                                      env={"PULL_REQUEST_LABELS": json.dumps(labels)})

            self.assertEqual(run([]).returncode, 1)
            self.assertIn("shrank: 1 loosenings wait", run([]).stderr)
            self.assertEqual(run(["loosening approved 000000000000"]).returncode, 1)
            self.assertEqual(run(["loosening approved " + mark]).returncode, 0)
            self.assertEqual(run([], helpers.FIXTURE).returncode, 0)
            helpers.apply(root, staple("soy-sauce", "basis", set="unknown"))
            self.assertEqual(run(["loosening approved " + mark]).returncode, 1)

    def test_the_report_in_words_asks_for_the_label(self):
        found = changed(staple("mayonnaise", "contains", delete=True))
        text = report.markdown(found)
        self.assertIn("loosening approved " + report.fingerprint(found["loosenings"]), text)
        self.assertIn("`mayonnaise` no longer: contains egg", text)


if __name__ == "__main__":
    unittest.main()
