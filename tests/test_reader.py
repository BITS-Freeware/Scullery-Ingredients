"""tools/reader.py: what it gives the app's reader and how it compares the
answer. The real program is a download, so these tests use a stand-in
that answers from a file the test writes."""

import hashlib
import json
import os
import pathlib
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest

import helpers
import catalogue
import reader

STAND_IN = r'''#!/usr/bin/env python3
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
answers = json.load(open(os.path.join(here, "answers.json"), encoding="utf-8"))
if answers.get("crash"):
    sys.stderr.write("Fatal error: the tree is invalid\n")
    sys.exit(134)
bundle = os.path.join(here, "SculleryKit_RecipeCore.bundle")
version = json.load(open(os.path.join(bundle, "ingredient-taxonomy.json"), encoding="utf-8"))["version"]
json.load(open(os.path.join(bundle, "allergen-table.json"), encoding="utf-8"))
arguments = sys.argv[1:]
recipes = arguments[1]
readings = arguments[arguments.index("--readings") + 1]
report = arguments[arguments.index("--report") + 1]
rows, found = ["recipe\tline\treads as\tleft over"], []
for name in sorted(os.listdir(recipes)):
    one = json.load(open(os.path.join(recipes, name), encoding="utf-8"))
    line = one["ingredientSections"][0]["lines"][0]
    answer = answers["lines"].get(line["item"])
    if answer is None:
        continue
    rows.append("\t".join([one["id"], line["text"], " ".join(answer["ids"]), answer["left"]]))
    found.append({"id": one["id"], "allergens": answer["contains"],
                  "possibleAllergens": answer["may"]})
if answers.get("silent"):
    sys.exit(1)
rows += rows[1:2] * answers.get("twice", 0)
open(readings, "w", encoding="utf-8").write("\n".join(rows) + "\n")
json.dump({"findings": [], "modules": [{"recipes": found}],
           "taxonomyVersion": answers.get("version", version)},
          open(report, "w", encoding="utf-8"))
sys.exit(answers.get("exit", 1))
'''


def stand_in(folder, change=None, **answers):
    """A program that answers as tools/catalogue.py expects, but for the
    change made to one line's answer."""
    program = os.path.join(folder, "stand-in")
    os.makedirs(os.path.join(program, reader.BUNDLE))
    for name in reader.REPLACED:
        with open(os.path.join(program, reader.BUNDLE, name), "w", encoding="utf-8") as handle:
            handle.write("{}")
    lines = {}
    for text, identifiers, allergens in reader.lines_of(catalogue.Catalogue(helpers.FIXTURE)):
        lines[text] = {
            "ids": identifiers, "left": "",
            "contains": sorted(k for k, level in allergens.items() if level == "contains"),
            "may": sorted(k for k, level in allergens.items() if level == "may")}
    if change:
        change(lines)
    with open(os.path.join(program, "answers.json"), "w", encoding="utf-8") as handle:
        json.dump({"lines": lines, **answers}, handle)
    path = os.path.join(program, reader.PROGRAM)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(STAND_IN)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return program


class ReaderTests(unittest.TestCase):
    def problems(self, change=None, **answers):
        with tempfile.TemporaryDirectory() as folder:
            return reader.check(helpers.FIXTURE, stand_in(folder, change, **answers))[:2]

    def test_every_name_the_build_keeps_is_a_line(self):
        lines = reader.lines_of(catalogue.Catalogue(helpers.FIXTURE))
        texts = [text for text, _, _ in lines]
        self.assertIn("plain flour", texts)       # an alias
        self.assertIn("mystery paste", texts)     # unknown, and built with its names
        self.assertNotIn("almond meal", texts)    # retired
        self.assertNotIn("Pantry", texts)         # a group
        self.assertIn(("mayonnaise", ["mayonnaise"],
                       {"egg": "contains", "soy": "may", "wheat": "may"}), lines)

    def test_a_line_is_written_as_cooks_write_it(self):
        line = reader.recipe(7, "soy sauce")["ingredientSections"][0]["lines"][0]
        self.assertEqual(line, {"text": "1 cup soy sauce", "amount": "1", "unit": "cup",
                                "item": "soy sauce"})

    def test_agreement_passes(self):
        count, problems = self.problems()
        self.assertEqual(problems, [])
        self.assertEqual(count, len(reader.lines_of(catalogue.Catalogue(helpers.FIXTURE))))

    def test_a_refused_tree_fails(self):
        with self.assertRaisesRegex(reader.Refused, "refused the tree .exit 134.*invalid"):
            self.problems(crash=True)

    def test_a_missing_allergen_fails(self):
        _, problems = self.problems(lambda lines: lines["mayonnaise"].update(contains=[]))
        self.assertEqual(len(problems), 1)
        self.assertIn("egg (contains)", problems[0])

    def test_a_weaker_allergen_fails(self):
        def weaker(lines):
            lines["mayonnaise"].update(contains=[], may=["egg", "soy", "wheat"])
        self.assertEqual(len(self.problems(weaker)[1]), 1)

    def test_an_extra_allergen_fails(self):
        _, problems = self.problems(lambda lines: lines["oat"].update(may=["wheat"]))
        self.assertEqual(len(problems), 1)

    def test_a_name_read_as_another_entry_fails(self):
        _, problems = self.problems(lambda lines: lines["wheat flour"].update(ids=["flour"]))
        self.assertTrue(any("expected wheat-flour" in problem for problem in problems))

    def test_a_word_left_over_fails(self):
        _, problems = self.problems(lambda lines: lines["plain flour"].update(left="plain"))
        self.assertEqual(len(problems), 1)
        self.assertIn("leaving “plain”", problems[0])

    def test_a_line_with_no_reading_fails(self):
        _, problems = self.problems(lambda lines: lines.pop("oat"))
        self.assertEqual(problems, ["“oat”: the program gave no reading"])

    def test_a_line_with_no_allergens_reported_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            program = stand_in(folder)
            lines = reader.lines_of(catalogue.Catalogue(helpers.FIXTURE))
            files, _ = reader.build.build(helpers.FIXTURE)
            read, found, _ = reader.run(program, files, lines, folder)
        found.pop("line-00000")
        self.assertEqual(reader.differences(lines, read, found),
                         [f"“{lines[0][0]}”: the program gave no reading"])

    def test_a_program_that_writes_nothing_is_refused(self):
        with self.assertRaisesRegex(reader.Refused, "refused the tree .exit 1."):
            self.problems(silent=True)

    def test_a_program_that_ends_badly_is_refused_even_with_its_files(self):
        with self.assertRaisesRegex(reader.Refused, "exit 2"):
            self.problems(exit=2)
        self.assertEqual(self.problems(exit=0)[1], [])

    def test_a_line_read_twice_is_refused(self):
        with self.assertRaisesRegex(reader.Refused, "twice"):
            self.problems(twice=1)

    def test_a_catalogue_with_nothing_to_read_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = helpers.copy_fixture(folder)
            for name in ("dairy/dairy.json", "pantry/staples.json"):
                path = os.path.join(root, "catalogue/ingredients", name)
                data = catalogue.read_json(path)
                data["entries"] = [e for e in data["entries"] if e["kind"] == "category"]
                catalogue.write_json(path, data)
            for name, empty in (("allergens.json", {"classes": []}),
                                ("substitutions.json", {"substitutions": []}),
                                ("trade-names.json", {"tradeNames": []})):
                catalogue.write_json(os.path.join(root, "catalogue", name), empty)
            with self.assertRaisesRegex(reader.Refused, "no ingredient"):
                reader.check(root, stand_in(os.path.join(folder, "program")))

    def test_a_download_with_another_sha_256_is_not_unpacked(self):
        with tempfile.TemporaryDirectory() as folder:
            program = stand_in(folder)
            archive = os.path.join(folder, "program.tar.gz")
            with tarfile.open(archive, "w:gz") as packed:
                packed.add(program, arcname="tool")
            with open(archive, "rb") as handle:
                digest = hashlib.sha256(handle.read()).hexdigest()
            address = pathlib.Path(archive).as_uri()
            first = os.path.join(folder, "first")
            os.makedirs(first)
            with self.assertRaisesRegex(reader.Refused, "SHA-256"):
                reader.fetch(first, address, "0" * 64)
            self.assertFalse(os.path.exists(os.path.join(first, "program")))
            second = os.path.join(folder, "second")
            os.makedirs(second)
            found = reader.fetch(second, address, digest)
            self.assertTrue(os.path.exists(os.path.join(found, reader.PROGRAM)))

    def test_the_command_fails_when_the_program_disagrees(self):
        with tempfile.TemporaryDirectory() as folder:
            def run(program):
                return subprocess.run(
                    [sys.executable, "-I", reader.__file__, "--root", helpers.FIXTURE,
                     "--program", program], capture_output=True, text=True, check=False)
            good = run(stand_in(os.path.join(folder, "good")))
            self.assertEqual(good.returncode, 0, good.stderr)
            bad = run(stand_in(os.path.join(folder, "bad"),
                               lambda lines: lines["oat"].update(may=["wheat"])))
            self.assertEqual(bad.returncode, 1)
            self.assertIn("reader; problems: 1", bad.stdout)
            empty = os.path.join(folder, "empty")
            os.makedirs(empty)
            self.assertEqual(run(empty).returncode, 1)

    def test_another_version_fails(self):
        _, problems = self.problems(version=1)
        self.assertIn("version 1", problems[0])

    def test_a_folder_without_the_program_is_refused(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(reader.Refused):
            reader.find_program(folder)

    def test_the_download_is_pinned(self):
        self.assertRegex(reader.SHA256, r"^[0-9a-f]{64}$")
        self.assertTrue(reader.ARCHIVE.startswith(
            "https://github.com/BITS-Freeware/Scullery-Recipes/releases/download/"))


if __name__ == "__main__":
    unittest.main()
