"""tools/lines.py: how a test line is judged and scored, how the reader
tool records the score, and how the change report reads the lines."""

import json
import os
import tempfile
import unittest

import helpers
import catalogue
import lines
import reader
import report
from test_reader import stand_in

HEADER = "\t".join(lines.COLUMNS) + "\n"


def write(root, relative, text):
    path = os.path.join(root, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def answer(ids, left="", contains=(), may=()):
    return {"ids": list(ids), "left": left, "contains": list(contains), "may": list(may)}


class JudgeTests(unittest.TestCase):
    def setUp(self):
        cat = catalogue.Catalogue(helpers.FIXTURE)
        _, self.tree, _ = reader.built(cat)

    def judge(self, line, ids, left="", allergens=None, skipped=()):
        return lines.judge(line, ids, left, allergens or {}, self.tree, set(skipped))

    def test_a_line_read_as_expected_has_no_fault(self):
        line = lines.Line("a", "mayonnaise", holds=["egg"], may=["soy"], reads=["mayonnaise"])
        self.assertEqual(self.judge(line, ["mayonnaise"], "", {"egg": "contains", "soy": "may"}), {})

    def test_a_certain_allergen_found_only_as_possible_is_lacking(self):
        line = lines.Line("a", "mayonnaise", holds=["egg"])
        self.assertEqual(self.judge(line, ["mayonnaise"], "", {"egg": "may"}), {"lacking": ["egg"]})

    def test_a_possible_allergen_found_as_certain_is_enough(self):
        line = lines.Line("a", "mayonnaise", may=["egg"])
        self.assertEqual(self.judge(line, ["mayonnaise"], "", {"egg": "contains"}), {})

    def test_a_class_the_line_does_not_name_is_more_and_no_fault_of_the_reading(self):
        line = lines.Line("a", "mayonnaise", holds=["egg"])
        found = self.judge(line, ["mayonnaise"], "", {"egg": "contains", "wheat": "may"})
        self.assertEqual(found, {"more": ["wheat"]})

    def test_an_entry_is_found_in_what_the_reading_is_or_contains(self):
        line = lines.Line("a", "almond butter", also=["nut"], reads=["almond-butter"])
        self.assertEqual(self.judge(line, ["almond-butter"]), {})
        self.assertEqual(self.judge(line, ["butter"]), {"lacking": ["nut", "almond-butter"]})

    def test_a_reading_as_a_barred_entry_or_class_is_misread(self):
        line = lines.Line("a", "almond butter", nots=["butter", "milk"])
        self.assertEqual(self.judge(line, ["almond-butter"]), {})
        found = self.judge(line, ["almond", "butter"], "", {"milk": "may"})
        self.assertEqual(found["misread"], ["butter", "milk"])

    def test_a_preparation_word_left_over_is_not_unread(self):
        line = lines.Line("a", "oats, torn and sifted")
        self.assertEqual(self.judge(line, ["oat"], "torn sifted", skipped=["torn", "sifted"]), {})
        self.assertEqual(self.judge(line, ["oat"], "torn sifted", skipped=["torn"]),
                         {"unread": ["sifted"]})


class ScoreTests(unittest.TestCase):
    def copy(self, folder, rows, words=""):
        root = helpers.copy_fixture(folder)
        write(root, "tests/lines/cooks/a.tsv", HEADER + rows)
        if words:
            write(root, lines.WORDS, words)
        return root

    ROWS = ("mayonnaise\tegg\tsoy\t\tmayonnaise\t\n"
            "oats, sifted\t\t\t\toat\twheat\n"
            "almond butter toast\ttree-nuts\t\t\talmond-butter\t\n"
            "plain flour or shoyu sauce\t\twheat\t\t\t\n")

    def answers(self, entries):
        def change(answers):
            answers.update(entries)
        return change

    def run_check(self, root, folder, entries, **more):
        program = stand_in(os.path.join(folder, "program"), self.answers(entries))
        return reader.check(root, program, **more)

    def good(self):
        return {
            "mayonnaise": answer(["mayonnaise"], contains=["egg"], may=["soy", "wheat"]),
            "oats, sifted": answer(["oat"], left="sifted"),
            "almond butter toast": answer(["almond-butter"], left="toast",
                                          contains=["tree-nuts"], may=["milk"]),
            "plain flour or shoyu sauce": answer(["flour", "soy-sauce"], may=["wheat", "soy"]),
        }

    def test_the_score_counts_each_measure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            _, problems, scores = self.run_check(root, folder, self.good(), record=True)
            self.assertEqual(problems, [])
            self.assertEqual(scores["cooks"], {
                "lines": 4, "readInFull": 2, "readButForPreparation": 3, "lacking": 0,
                "misread": 0, "correct": 3, "warnsOfMore": 3, "readersDiffer": 1})
            self.assertEqual(scores["library"]["lines"], 0)
            self.assertEqual(catalogue.read_json(os.path.join(root, lines.SCORE)), scores)

    def test_a_score_other_than_the_recorded_one_is_a_problem(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            self.run_check(root, folder, self.good(), record=True)
            worse = self.good()
            worse["almond butter toast"] = answer(["almond-butter"], left="toast", may=["milk"])
            other = os.path.join(folder, "other")
            os.makedirs(other)
            _, problems, scores = self.run_check(root, other, worse)
            self.assertEqual(scores["cooks"]["lacking"], 1)
            self.assertEqual(len(problems), 1)
            self.assertIn("isn't the one recorded", problems[0])

    def test_lines_with_no_recorded_score_are_a_problem(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS)
            _, problems, _ = self.run_check(root, folder, self.good())
            self.assertEqual(len(problems), 1)

    def test_a_test_line_with_no_reading_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS)
            entries = self.good()
            del entries["oats, sifted"]
            with self.assertRaisesRegex(reader.Refused, "no reading of the test line"):
                self.run_check(root, folder, entries)

    def test_a_reading_as_an_entry_the_build_lacks_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS)
            entries = self.good()
            entries["oats, sifted"] = answer(["mystery-paste"])
            with self.assertRaisesRegex(reader.Refused, "doesn't hold"):
                self.run_check(root, folder, entries)

    def test_lines_that_cannot_be_read_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, "mayonnaise\tegg\n")
            with self.assertRaisesRegex(reader.Refused, "tools/check.py"):
                self.run_check(root, folder, {})

    def test_the_details_say_how_each_line_was_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            details = os.path.join(folder, "details.tsv")
            self.run_check(root, folder, self.good(), record=True, details=details)
            with open(details, encoding="utf-8") as handle:
                rows = handle.read().split("\n")
            self.assertEqual(rows[3], "cooks\talmond butter toast\talmond-butter\ttoast\t"
                                      "milk (may), tree-nuts (contains)\ttoast\t\t\tmilk")


class FileTests(unittest.TestCase):
    def test_the_lines_of_this_repository_are_twelve_hundred(self):
        found, problems = lines.read(helpers.REPOSITORY)
        self.assertEqual(problems, [])
        self.assertEqual(len(found["cooks"]), 1200)

    def test_the_recorded_score_covers_every_line(self):
        found, _ = lines.read(helpers.REPOSITORY)
        recorded = catalogue.read_json(os.path.join(helpers.REPOSITORY, lines.SCORE))
        self.assertEqual({name: recorded[name]["lines"] for name in lines.SETS},
                         {name: len(found[name]) for name in lines.SETS})

    def test_the_library_set_holds_each_ingredient_of_each_recipe_once(self):
        with tempfile.TemporaryDirectory() as folder:
            recipe = {"ingredientSections": [{"lines": [
                {"text": "2 cups flour", "item": "flour"}, {"item": "Flour"},
                {"item": "large eggs,  beaten"}, {"item": ""}, {"text": "no item"}]}]}
            for name in ("soups/a.json", "tests/b.json", "schemas/c.json"):
                write(folder, name, json.dumps(recipe))
            write(folder, "soups/broken.json", "{")
            write(folder, "soups/list.json", "[1]")
            self.assertEqual(lines.library_lines(folder), ["flour", "large eggs, beaten"])
            root = os.path.join(folder, "root")
            lines.write_set(root, "library", ["flour", "large eggs, beaten"])
            found, problems = lines.read(root)
            self.assertEqual(problems, [])
            self.assertEqual([line.text for line in found["library"]],
                             ["flour", "large eggs, beaten"])


class ReportTests(unittest.TestCase):
    def test_a_test_line_that_reads_as_less_is_a_loosening(self):
        """With its alias renamed, the test line stops reading as soy
        sauce. Only the base holds the line: taking it out hides nothing."""
        with tempfile.TemporaryDirectory() as folder:
            base = helpers.copy_fixture(os.path.join(folder, "base"))
            write(base, "tests/lines/cooks/a.tsv", HEADER + "low-sodium shoyu sauce\tsoy\t\t\t\t\n")
            head = helpers.copy_fixture(os.path.join(folder, "head"))
            helpers.apply(head, {"file": "catalogue/ingredients/pantry/staples.json",
                                 "at": ["entries", {"id": "soy-sauce"}, "aliases"],
                                 "set": ["soya sauce"]})
            found = report.compare(report.Built(base), report.Built(head))
            named = [item for item in found["loosenings"]
                     if item.get("name") == "low-sodium shoyu sauce"]
            self.assertEqual(len(named), 1)
            self.assertIn("soy", named[0]["allergens"])


if __name__ == "__main__":
    unittest.main()
