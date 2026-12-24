"""tools/lines.py: how a test line is judged and scored, how the reader
tool records the score, and how the change report reads the lines."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import catalogue
import lines
import reader
import report
from test_reader import stand_in

HEADER = "\t".join(lines.COLUMNS) + "\n"
DIFFER_HEADER = "\t".join(lines.DIFFER_COLUMNS) + "\n"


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
    def copy(self, folder, rows, words="", differ=None):
        """The fixture with these test lines. The fourth of ROWS is one
        that the two readers read differently, so it is listed as one."""
        root = helpers.copy_fixture(folder)
        write(root, "tests/lines/cooks/a.tsv", HEADER + rows)
        if words:
            write(root, lines.WORDS, words)
        if differ is None and "plain flour or shoyu sauce" in rows:
            differ = "cooks\tplain flour or shoyu sauce\tor\n"
        if differ is not None:
            write(root, lines.DIFFER, DIFFER_HEADER + differ)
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
                "lines": 4, "readInFull": 2, "readButForPreparation": 3, "nothingRead": 0,
                "lacking": 0, "misread": 0, "correct": 3, "warnsOfMore": 3, "readersDiffer": 1})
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
            self.assertEqual(len(problems), 2)
            self.assertIn("isn't the one recorded", problems[1])
            self.assertIn("“almond butter toast” differently", problems[0])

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

    def test_each_reading_is_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            self.run_check(root, folder, self.good(), record=True)
            with open(os.path.join(root, lines.READINGS), encoding="utf-8") as handle:
                rows = handle.read().split("\n")
            self.assertEqual(rows[3], "cooks\talmond butter toast\talmond-butter\ttoast\t"
                                      "milk (may), tree-nuts (contains)\ttoast\t\t\tmilk\t\t")
            self.assertEqual(rows[4].split("\t")[-1], "reads flour soy-sauce; soy (contains), wheat (contains)")

    def test_a_reading_other_than_the_recorded_one_is_a_problem_at_the_same_score(self):
        """A second entry read in a line leaves every count as it was."""
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            self.run_check(root, folder, self.good(), record=True)
            other = self.good()
            other["plain flour or shoyu sauce"] = answer(["flour", "soy-sauce", "oat"],
                                                         may=["wheat", "soy"])
            again = os.path.join(folder, "again")
            os.makedirs(again)
            _, problems, scores = self.run_check(root, again, other)
            self.assertEqual(scores, catalogue.read_json(os.path.join(root, lines.SCORE)))
            self.assertEqual(len(problems), 2)
            self.assertIn("doesn't show it", problems[0])  # its listed reason is “or”
            self.assertIn(lines.READINGS, problems[1])

    def test_a_line_read_as_nothing_with_nothing_left_over_is_not_correct(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, "half & half\t\t\t\t\t\n")
            entries = {"half & half": answer([])}
            _, _, scores = self.run_check(root, folder, entries, record=True)
            self.assertEqual(scores["cooks"]["nothingRead"], 1)
            self.assertEqual(scores["cooks"]["correct"], 0)
            self.assertEqual(scores["cooks"]["readInFull"], 0)
            self.assertEqual(scores["cooks"]["readButForPreparation"], 0)


class DifferTests(unittest.TestCase):
    """The list of lines that the app and the tools read differently."""
    ROWS = ScoreTests.ROWS
    copy, answers, run_check, good = (ScoreTests.copy, ScoreTests.answers,
                                      ScoreTests.run_check, ScoreTests.good)

    def problems(self, differ, entries=None, rows=None):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, rows or self.ROWS, "sifted\n", differ)
            answers = entries or self.good()
            return self.run_check(root, folder, answers, record=True)[1]

    def test_a_difference_listed_with_a_reason_it_shows_passes(self):
        self.assertEqual(self.problems("cooks\tplain flour or shoyu sauce\tor\n"), [])

    def test_a_difference_that_is_not_listed_is_a_problem(self):
        problems = self.problems("")
        self.assertEqual(len(problems), 1)
        self.assertIn("doesn't list it", problems[0])
        self.assertIn("plain flour or shoyu sauce", problems[0])

    def test_a_listed_line_that_the_two_read_the_same_is_a_problem(self):
        problems = self.problems("cooks\tplain flour or shoyu sauce\tor\n"
                                 "cooks\tmayonnaise\ttools\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("take it off the list", problems[0])
        self.assertIn("mayonnaise", problems[0])

    def test_a_fault_of_the_tools_can_be_listed_and_is_counted_apart(self):
        self.assertEqual(self.problems("cooks\tplain flour or shoyu sauce\ttools\n"), [])

    BOTH = {"contains": ["egg"], "may": ["soy", "wheat"]}

    def shows(self, why, text, reading):
        """Whether the reader takes `why` as the reason for a line that the
        app reads as `reading`."""
        rows = text + "\t\t\t\t\t\n"
        problems = self.problems(f"cooks\t{text}\t{why}\n", {text: reading}, rows)
        if problems:
            self.assertEqual(len(problems), 1)
            self.assertIn("doesn't show it", problems[0])
        return not problems

    def test_or_needs_the_word_or_a_slash(self):
        """The app is made to find the egg in mayonnaise only as possible."""
        lower = answer(["mayonnaise", "oat"], may=["egg", "soy", "wheat"])
        self.assertTrue(self.shows("or", "mayonnaise or oats", lower))
        self.assertTrue(self.shows("or", "mayonnaise / oats", lower))
        self.assertFalse(self.shows("or", "mayonnaise, oats", lower))
        self.assertFalse(self.shows("or", "sorted mayonnaise for oats", lower))
        self.assertTrue(self.shows("tools", "mayonnaise, oats", lower))

    def test_or_needs_the_same_entries_and_no_class_held_more_firmly(self):
        self.assertFalse(self.shows("or", "mayonnaise or oats",
                                    answer(["mayonnaise"], left="oats", may=["egg"])))
        self.assertFalse(self.shows("or", "mayonnaise or oats", answer(
            ["mayonnaise", "oat"], contains=["egg", "soy"], may=["wheat"])))
        self.assertFalse(self.shows("or", "mayonnaise or oats", answer(
            ["mayonnaise", "oat"], may=["egg", "soy", "wheat", "milk"])))

    def test_a_stand_in_needs_a_known_word_left_over_and_fewer_entries(self):
        self.assertTrue(self.shows("stand-in", "vegan mayonnaise", answer([], left="vegan")))
        self.assertTrue(self.shows("stand-in", "veggie mayonnaise", answer([], left="veggie")))
        self.assertTrue(self.shows("stand-in", "Egg-Free mayonnaise and oats",
                                   answer(["oat"], left="Egg-Free")))
        self.assertFalse(self.shows("stand-in", "vegan mayonnaise", answer([], left="")))
        self.assertFalse(self.shows("stand-in", "tasty mayonnaise", answer([], left="tasty")))
        self.assertFalse(self.shows("stand-in", "egg free mayonnaise",
                                    answer([], left="egg free")))
        self.assertFalse(self.shows("stand-in", "vegan mayonnaise",
                                    answer(["oat"], left="vegan")))
        self.assertFalse(self.shows("stand-in", "vegan mayonnaise", answer(
            ["mayonnaise"], left="vegan", may=["soy", "wheat"])))

    def test_a_carried_word_needs_a_mark_or_a_word_that_splits_the_line(self):
        more = answer(["mayonnaise", "oat", "almond-butter"], contains=["egg", "tree-nuts"],
                      may=["soy", "wheat", "milk"])
        for text in ("mayonnaise, oats", "mayonnaise; oats", "mayonnaise/oats",
                     "mayonnaise (oats)", "mayonnaise [oats]", "mayonnaise & oats",
                     "mayonnaise + oats", "mayonnaise and oats", "mayonnaise plus oats",
                     "mayonnaise with oats", "mayonnaise or oats"):
            with self.subTest(text):
                self.assertTrue(self.shows("carried", text, more))
        for text in ("mayonnaise oats", "mayonnaise - oats", "mayonnaise: oats",
                     "sandy mayonnaise oats", "surplus mayonnaise for oats"):
            with self.subTest(text):
                self.assertFalse(self.shows("carried", text, more))

    def test_a_carried_word_needs_every_entry_the_tools_read_and_one_more(self):
        self.assertFalse(self.shows("carried", "mayonnaise, oats", answer(
            ["mayonnaise"], left="oats", **self.BOTH)))
        self.assertFalse(self.shows("carried", "mayonnaise, oats", answer(
            ["mayonnaise", "almond-butter"], contains=["egg", "tree-nuts"],
            may=["soy", "wheat", "milk"])))
        self.assertFalse(self.shows("carried", "mayonnaise, oats", answer(
            ["mayonnaise", "oat"], may=["egg", "soy", "wheat"])))

    def test_a_list_that_cannot_be_read_stops_the_reader(self):
        for differ in ("cooks\tplain flour or shoyu sauce\n",
                       "cooks\tplain flour or shoyu sauce\tbecause\n",
                       "cooks\tplain flour or shoyu\tor\n",
                       "cook\tplain flour or shoyu sauce\tor\n",
                       "cooks\tplain flour or shoyu sauce\tor\n" * 2):
            with self.subTest(differ), tempfile.TemporaryDirectory() as folder:
                root = self.copy(folder, self.ROWS, "sifted\n", differ)
                with self.assertRaisesRegex(reader.Refused, "tools/check.py"):
                    self.run_check(root, folder, self.good())

    def test_a_list_that_is_no_readable_file_gives_no_lines(self):
        def bad(make):
            with tempfile.TemporaryDirectory() as folder:
                root = self.copy(folder, self.ROWS)
                os.remove(os.path.join(root, lines.DIFFER))
                make(os.path.join(root, lines.DIFFER))
                listed, problems = lines.differences(root)
                self.assertEqual(listed, {})
                self.assertEqual([problem[0] for problem in problems], ["lines-layout"])
        bad(os.mkdir)
        bad(lambda path: os.symlink("nowhere.tsv", path))

        def bytes_that_are_not_text(path):
            with open(path, "wb") as handle:
                handle.write(b"set\tline\twhy\ncooks\t\xff\tor\n")
        bad(bytes_that_are_not_text)

    def test_no_list_at_all_lists_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS)
            os.remove(os.path.join(root, lines.DIFFER))
            self.assertEqual(lines.differences(root), ({}, []))

    def test_the_command_counts_the_listed_lines_by_reason(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy(folder, self.ROWS, "sifted\n")
            program = stand_in(os.path.join(folder, "program"), self.answers(self.good()))
            done = subprocess.run(
                [sys.executable, "-I", reader.__file__, "--root", root, "--program", program,
                 "--record"], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("the lines read differently, by the reason listed: or 1\n", done.stdout)


class FileTests(unittest.TestCase):
    def test_the_list_of_lines_read_differently_is_the_recorded_one(self):
        """Every line that tests/lines/readings.tsv marks is listed with a
        reason, and no other line is."""
        listed, problems = lines.differences(lines.REPOSITORY)
        self.assertEqual(problems, [])
        with open(os.path.join(lines.REPOSITORY, lines.READINGS), encoding="utf-8") as handle:
            rows = [row.split("\t") for row in handle.read().split("\n")[1:-1]]
        self.assertEqual(set(listed), {(row[0], row[1]) for row in rows if row[-1]})
        self.assertTrue(all(row[-1].startswith("reads ") for row in rows if row[-1]))

    def test_this_repository_holds_at_least_twelve_hundred_lines(self):
        found, problems = lines.read(helpers.REPOSITORY)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(found["cooks"]), 1200)

    def test_every_recorded_reading_is_of_a_line_and_every_line_has_one(self):
        found, _ = lines.read(helpers.REPOSITORY)
        with open(os.path.join(helpers.REPOSITORY, lines.READINGS), encoding="utf-8") as handle:
            rows = [row.split("\t") for row in handle.read().split("\n")[1:-1]]
        self.assertEqual([(row[0], row[1]) for row in rows],
                         [(name, line.text) for name in lines.SETS for line in found[name]])

    def test_no_preparation_word_of_this_repository_goes_unused(self):
        """A word no line leaves over is one nobody has looked at."""
        with open(os.path.join(helpers.REPOSITORY, lines.READINGS), encoding="utf-8") as handle:
            left = {word for row in handle.read().split("\n")[1:-1]
                    for word in catalogue.words(row.split("\t")[3])}
        self.assertEqual(lines.preparation_words(helpers.REPOSITORY)[0] - left, set())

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


class WeakenedTests(unittest.TestCase):
    ROW = "Mayonnaise\tegg\tsoy\tegg\tmayonnaise\tmilk\n"

    def weakened(self, row):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("old", self.ROW), ("new", row)):
                write(os.path.join(folder, name), "tests/lines/cooks/a.tsv", HEADER + text)
            return lines.weakened(os.path.join(folder, "old"), os.path.join(folder, "new"))

    def test_a_line_that_expects_more_is_not_weakened(self):
        self.assertEqual(self.weakened("Mayonnaise\tegg soy\t\tegg\tmayonnaise\tmilk butter\n"), [])

    def test_a_line_whose_text_changed_at_all_is_gone(self):
        """The app reads through some marks and stops at others, so the
        same words with a comma added are another line."""
        for text in ("mayonnaise", "Mayonnaises", "Mayonnaise,", "(Mayonnaise)"):
            with self.subTest(text):
                self.assertEqual(self.weakened(text + self.ROW[len("Mayonnaise"):]),
                                 [{"name": "Mayonnaise", "gone": True}])

    def test_lines_to_compare_with_that_cannot_be_read_stop_the_comparison(self):
        with tempfile.TemporaryDirectory() as folder:
            write(os.path.join(folder, "old"), "tests/lines/cooks/a.tsv", "mayonnaise\tegg\n")
            write(os.path.join(folder, "new"), "tests/lines/cooks/a.tsv", HEADER)
            with self.assertRaisesRegex(ValueError, "can't be read"):
                lines.weakened(os.path.join(folder, "old"), os.path.join(folder, "new"))

    def test_a_line_that_is_gone_is_listed(self):
        self.assertEqual(self.weakened(""), [{"name": "Mayonnaise", "gone": True}])

    def test_each_column_that_expects_less_is_listed(self):
        found = self.weakened("Mayonnaise\t\tegg\t\t\t\n")
        self.assertEqual(found, [{"name": "Mayonnaise", "expects": {
            "holds": ["egg"], "may hold": ["soy"], "also": ["egg"], "reads": ["mayonnaise"],
            "not": ["milk"]}}])

    def test_an_entry_moved_between_also_and_reads_is_still_expected(self):
        self.assertEqual(self.weakened("Mayonnaise\tegg\tsoy\tmayonnaise\tegg\tmilk\n"), [])


class ReportTests(unittest.TestCase):
    def test_a_weaker_test_line_and_a_new_preparation_word_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            base = helpers.copy_fixture(os.path.join(folder, "base"))
            head = helpers.copy_fixture(os.path.join(folder, "head"))
            write(base, "tests/lines/cooks/a.tsv",
                  HEADER + "mayonnaise\tegg\t\t\t\t\nplain flour\t\twheat\t\t\t\n")
            write(head, "tests/lines/cooks/b.tsv", HEADER + "mayonnaise\t\tegg\t\t\t\n")
            write(head, lines.WORDS, "sifted\n")
            found = report.compare(report.Built(base), report.Built(head))
            tests = [item for item in found["loosenings"] if item["what"] == "test line"]
            self.assertEqual(tests, [
                {"what": "test line", "name": "mayonnaise", "expects": {"holds": ["egg"]}},
                {"what": "test line", "name": "plain flour", "gone": True}])
            self.assertEqual(found["preparationWords"], ["sifted"])
            text = report.markdown(found)
            self.assertIn("## Test lines removed, or expecting less (2)", text)
            self.assertIn("the test line “mayonnaise” no longer expects holds: egg.", text)
            self.assertIn("the test line “plain flour” is gone.", text)
            self.assertIn("## Preparation words added (1)", text)
            self.assertNotEqual(report.fingerprint(found["loosenings"]),
                                report.fingerprint(found["loosenings"][:-1]))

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
                     if item.get("name") == "low-sodium shoyu sauce" and item["what"] != "test line"]
            self.assertEqual(len(named), 1)
            self.assertIn("soy", named[0]["allergens"])


if __name__ == "__main__":
    unittest.main()
