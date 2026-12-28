"""tools/words.py: which labels count for a word, and what the counts
hold. The data is a download, so these tests write a small one."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import survey
import words
from test_survey import label, write_data

GROUPS = {"breaded or battered": {"breaded", "battered"}, "patty": {"patty", "patties"}}


def data(folder, labels):
    write_data(folder, labels)
    return os.path.join(folder, "FoodData_Central_branded_food_csv_2026-10-29")


class Words(unittest.TestCase):
    def test_a_word_counts_as_a_whole_word_of_the_name(self):
        with tempfile.TemporaryDirectory() as folder:
            found = words.count(data(folder, [
                label(1, "Breaded Okra", "OKRA, WHEAT FLOUR, SALT", "Acme"),
                label(2, "Beer Battered Onion Rings", "ONIONS, WHEAT FLOUR, EGG WHITES", "Bolt"),
                label(3, "Unbreaded Okra", "OKRA, WHEAT FLOUR", "Crest"),
                label(4, "Bread Crumbs", "WHEAT FLOUR, SOYBEAN OIL", "Dune"),
            ]), GROUPS)["breaded or battered"]
            self.assertEqual((found["labels"], found["makers"]), (2, 2))
            self.assertEqual(found["classes"]["wheat"],
                             {"labels": 2, "makers": 2, "named": 0, "records": [1, 2]})
            self.assertEqual(found["classes"]["egg"]["records"], [2])
            self.assertNotIn("soy", found["classes"])

    def test_a_class_the_name_says_is_shown_apart(self):
        """A cook's line would say "cheese" too, so milk isn't news there."""
        with tempfile.TemporaryDirectory() as folder:
            found = words.count(data(folder, [
                label(1, "Breaded Cheese Sticks", "MOZZARELLA CHEESE (MILK), WHEAT FLOUR", "Acme"),
                label(2, "Breaded Okra", "OKRA, WHEAT FLOUR, WHEY", "Bolt"),
            ]), GROUPS)["breaded or battered"]
            self.assertEqual(found["classes"]["milk"],
                             {"labels": 1, "makers": 1, "named": 1, "records": [2]})
            self.assertEqual(found["classes"]["wheat"]["labels"], 2)

    def test_only_a_current_label_counts_and_a_barcode_counts_once(self):
        with tempfile.TemporaryDirectory() as folder:
            found = words.count(data(folder, [
                label(1, "Breaded Okra", "OKRA, WHEAT FLOUR", "Acme", barcode="0001234",
                      date="2023-01-01"),
                label(2, "Breaded Okra", "OKRA, WHEAT FLOUR, SOY FLOUR", "Acme", barcode="1234",
                      date="2024-01-01"),
                label(3, "Breaded Okra", "OKRA, WHEAT FLOUR, EGG", "Bolt", date="2021-06-01"),
                label(4, "Breaded Okra", "OKRA, WHEAT FLOUR, EGG", "Crest", country="Canada"),
                label(5, "Breaded Okra", "OKRA, WHEAT FLOUR, EGG", "Dune", discontinued="2024-02-02"),
                label(6, "Breaded Okra", " ", "Elm"),
            ]), GROUPS)["breaded or battered"]
            self.assertEqual((found["labels"], found["makers"]), (1, 1))
            self.assertEqual(found["classes"]["soy"]["records"], [2])
            self.assertNotIn("egg", found["classes"])

    def test_the_groups_of_one_run_are_counted_together(self):
        """A barcode counts by the newest of its labels that hold a word
        of any group given. With renamed, it counts by its newest label
        whatever the name says."""
        renamed = [
            label(1, "Breaded Chicken Patties", "CHICKEN, WHEAT FLOUR", "Acme", barcode="77",
                  date="2023-01-01"),
            label(2, "Chicken Patties", "CHICKEN, WHEAT FLOUR, SOY PROTEIN", "Acme", barcode="77",
                  date="2024-01-01"),
            label(3, "Breaded Okra", "OKRA, WHEAT FLOUR", "Bolt", barcode="88", date="2023-01-01"),
            label(4, "Crispy Okra", "OKRA, WHEAT FLOUR", "Bolt", barcode="88", date="2024-01-01"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            folder = data(folder, renamed)
            both = words.count(folder, GROUPS)
            self.assertEqual(both["breaded or battered"]["classes"]["wheat"]["records"], [3])
            self.assertEqual(both["patty"]["classes"]["soy"]["records"], [2])
            alone = words.count(folder, {"breaded or battered": {"breaded", "battered"}})
            self.assertEqual(alone["breaded or battered"]["classes"]["wheat"]["records"], [1, 3])
            strict = words.count(folder, GROUPS, renamed=True)
            self.assertEqual(strict["breaded or battered"]["labels"], 0)
            self.assertEqual(strict["patty"]["classes"]["soy"]["records"], [2])

    def test_the_summary_marks_one_label_in_twenty_from_two_makers(self):
        result = {"words": ["breaded"], "labels": 40, "makers": 9, "classes": {
            "wheat": {"labels": 30, "makers": 8, "named": 2, "records": []},
            "egg": {"labels": 2, "makers": 2, "named": 0, "records": []},
            "soy": {"labels": 1, "makers": 1, "named": 0, "records": []},
            "milk": {"labels": 5, "makers": 1, "named": 0, "records": []}}}
        lines = words.summary("breaded", result)
        self.assertEqual(lines[0], "breaded (breaded): 40 labels from 9 makers")
        self.assertEqual([line.split(":")[0].strip() for line in lines[1:]],
                         ["wheat", "milk", "egg", "soy"])
        marked = [line.split(":")[0].strip() for line in lines if "one label in twenty" in line]
        self.assertEqual(marked, ["wheat", "egg"])
        self.assertIn("2 more say it in their own name", lines[1])

    def test_a_group_needs_a_name_and_a_word(self):
        self.assertEqual(words.groups_of(["breaded or battered=Breaded, battered", "patty=patty"]),
                         {"breaded or battered": {"breaded", "battered"}, "patty": {"patty"}})
        for bad in (["breaded"], ["=breaded"], ["breaded="], ["a=b", "a=c"], [],
                    ["hot dog=hot dog"], ["fried=deep-fried,fried"]):
            with self.subTest(bad), self.assertRaises(survey.Refused):
                words.groups_of(bad)

    def test_the_command_prints_the_counts_and_writes_no_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            before = sorted(os.listdir(os.path.join(root, "evidence")))
            source = data(folder, [label(1, "Breaded Okra", "OKRA, WHEAT FLOUR", "Acme")])
            out = os.path.join(folder, "counts.json")
            tool = os.path.join(helpers.REPOSITORY, "tools", "words.py")
            done = subprocess.run([sys.executable, tool, "--data", source, "--json", out,
                                   "breaded=breaded"], capture_output=True, text=True, cwd=root)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("breaded (breaded): 1 label from 1 maker", done.stdout)
            self.assertIn("These counts are not a survey", done.stdout)
            with open(out, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["breaded"]["classes"]["wheat"]["records"], [1])
            self.assertEqual(sorted(os.listdir(os.path.join(root, "evidence"))), before)
            refused = subprocess.run([sys.executable, tool, "--data", source, "breaded"],
                                     capture_output=True, text=True, cwd=root)
            self.assertEqual(refused.returncode, 2)
            self.assertIn("refused", refused.stderr)


if __name__ == "__main__":
    unittest.main()
