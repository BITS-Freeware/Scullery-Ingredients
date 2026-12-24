#!/usr/bin/env python3
"""Runs the built catalogue through the app's own reader (docs/ROADMAP.md,
"The app's own reader").

    python3 tools/reader.py                  download the program and run it
    python3 tools/reader.py --program DIR    use an unpacked copy in DIR
    python3 tools/reader.py --root DIR       read another copy of the catalogue

The program is `scullery-library-check`, from the public Scullery-Recipes
repository, pinned here by SHA-256. It reads lines with the app's code.
This tool gives it the built tree and allergen table and one recipe for
each line, and fails when:

- the program refuses the tree;
- a name of an entry doesn't read as that entry, or leaves a word over;
- the program finds other allergens in a name than tools/catalogue.py does;
- the score on the test lines (tools/lines.py) isn't the one recorded in
  tests/lines/score.json, or a line isn't read as tests/lines/readings.tsv
  records. `--record` writes both;
- tools/catalogue.py reads a test line otherwise than the program does, and
  tests/lines/differ.tsv doesn't list the line with a reason that it shows,
  or that file lists a line that the two now read the same.

Python 3 standard library only. The program runs on Linux, x86-64.
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import catalogue  # noqa: E402
import lines as test_lines  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = "scullery-library-check"
ARCHIVE = ("https://github.com/BITS-Freeware/Scullery-Recipes/releases/download/tools-v1/"
           "scullery-library-check-linux-x86_64.tar.gz")
SHA256 = "703ced548f60796c04cd11e02e8fe2c4d7ef7fd717f476ed4c9374d50b807721"
BUNDLE = "SculleryKit_RecipeCore.bundle"
REPLACED = ("ingredient-taxonomy.json", "allergen-table.json")


class Refused(Exception):
    """The program couldn't be had or didn't run to the end."""


def fetch(folder, archive=ARCHIVE, sha256=SHA256):
    """Downloads the pinned program into the folder and returns the
    directory that holds it. Nothing is unpacked unless the SHA-256 is the
    pinned one."""
    path = os.path.join(folder, "program.tar.gz")
    try:
        with urllib.request.urlopen(archive, timeout=120) as response, open(path, "wb") as out:
            shutil.copyfileobj(response, out)
    except OSError as error:
        raise Refused(f"the program couldn't be downloaded: {error}") from error
    with open(path, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    if digest != sha256:
        raise Refused(f"the download's SHA-256 is {digest}, not the pinned {sha256}")
    target = os.path.join(folder, "program")
    with tarfile.open(path) as archive:
        archive.extractall(target, filter="data")
    return find_program(target)


def find_program(folder):
    for directory, _, files in os.walk(folder):
        if PROGRAM in files and os.path.isdir(os.path.join(directory, BUNDLE)):
            return directory
    raise Refused(f"no {PROGRAM} with its {BUNDLE} under {folder}")


def built(cat):
    """(entries, tree, classes) as the build gives them to the app."""
    entries, _ = build.built_entries(cat)
    kept = {entry["id"] for entry in entries}
    classes = [
        {key: [i for i in value if i in kept] if isinstance(value, list) else value
         for key, value in allergen.items()}
        for allergen in cat.classes()
    ]
    return entries, catalogue.Tree(entries), classes


def lines_of(cat):
    """One line for every name of every ingredient the build keeps, with
    what tools/catalogue.py expects of it: (text, entry IDs, allergens)."""
    entries, tree, classes = built(cat)
    found = []
    for entry in entries:
        if entry.get("kind") != "ingredient" or entry.get("status") == "retired":
            continue  # the program doesn't know `status` yet
        for name in catalogue.names(entry):
            found.append((name, [entry["id"]], tree.allergens(classes, [entry["id"]])))
    return found


def recipe(number, text):
    """A recipe that holds one line. The amount keeps the line in the form
    cooks write."""
    return {
        "id": f"line-{number:05d}",
        "title": f"Line {number}",
        "yield": {"amount": "1", "unit": "serving"},
        "ingredientSections": [{"name": "Main", "lines": [
            {"text": f"1 cup {text}", "amount": "1", "unit": "cup", "item": text}]}],
        "stepSections": [{"name": "Method", "steps": [{"text": "Combine everything."}]}],
    }


def run(program, files, lines, folder):
    """Runs the program on the lines. Returns ({recipe ID: (IDs read, words
    left over)}, {recipe ID: allergens}, the tree's version as it read it)."""
    work = os.path.join(folder, "run")
    shutil.copytree(program, os.path.join(work, "program"))
    for name in REPLACED:
        with open(os.path.join(work, "program", BUNDLE, name), "w", encoding="utf-8") as handle:
            handle.write(files[name])
    recipes = os.path.join(work, "recipes")
    os.makedirs(recipes)
    for number, (text, _, _) in enumerate(lines):
        one = recipe(number, text)
        with open(os.path.join(recipes, one["id"] + ".json"), "w", encoding="utf-8") as handle:
            json.dump(one, handle, ensure_ascii=False)
    readings, report = os.path.join(work, "readings.tsv"), os.path.join(work, "report.json")
    try:
        done = subprocess.run(
            [os.path.join(work, "program", PROGRAM), "check", recipes,
             "--readings", readings, "--report", report],
            capture_output=True, text=True, timeout=900, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused(f"the program didn't run: {error}") from error
    # It exits with 1 for its own findings about the recipes, which don't
    # matter here. Anything else, or no output, is a tree it couldn't load.
    if done.returncode not in (0, 1) or not (os.path.exists(readings) and os.path.exists(report)):
        tail = (done.stderr or done.stdout).strip().splitlines()[-5:]
        raise Refused(f"the program refused the tree (exit {done.returncode}): " + " | ".join(tail))
    read = {}
    with open(readings, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row.get("recipe") in read:
                raise Refused(f"the program read {row['recipe']} twice")
            read[row.get("recipe")] = ((row.get("reads as") or "").split(),
                                       (row.get("left over") or "").strip())
    with open(report, encoding="utf-8") as handle:
        result = json.load(handle)
    found = {}
    for module in result.get("modules", []):
        for one in module.get("recipes", []):
            held = {allergen: "may" for allergen in one.get("possibleAllergens", [])}
            held.update({allergen: "contains" for allergen in one.get("allergens", [])})
            found[one["id"]] = held
    return read, found, result.get("taxonomyVersion")


def differences(lines, read, found):
    """Each line the program reads otherwise than expected."""
    problems = []
    for number, (text, expected, allergens) in enumerate(lines):
        identifier = f"line-{number:05d}"
        if identifier not in read or identifier not in found:
            problems.append(f"“{text}”: the program gave no reading")
            continue
        got, left = read[identifier]
        if got != expected or left:
            problems.append(
                f"“{text}”: expected {', '.join(expected)}, and the program read "
                f"{', '.join(got) or 'nothing'}" + (f", leaving “{left}”" if left else ""))
        if found[identifier] != allergens:
            problems.append(
                f"“{text}”: tools/catalogue.py finds {show(allergens)}, and the program "
                f"finds {show(found[identifier])}")
    return problems


def show(allergens):
    return ", ".join(f"{key} ({level})" for key, level in sorted(allergens.items())) or "none"


# How the app reads a line beyond the longest name at each word, as
# STATUS.md records it from the app's code and as the reader program shows.
# A word here in the same part of a line as a food stops the app from
# reading the food, and the hyphen matters: it reads the yogurt in “dairy
# free yogurt”.
STAND_INS = {"vegan", "vegetarian", "veggie", "dairy-free", "non-dairy", "nondairy",
             "plant-based", "meatless", "meat-free", "egg-free", "eggless", "nut-free",
             "imitation", "faux", "mock"}
# What splits a line into parts. The app tries the last word of the last
# food it found after the words of each other part.
PART_MARKS, PART_WORDS = ",;()[]+&/", {"and", "plus", "with", "or"}
# What starts another choice between foods.
CHOICE_MARK, CHOICE_WORD = "/", "or"
RANK = {None: 0, "may": 1, "contains": 2}


def fits(why, text, got, expected, left, found, tools):
    """Whether a line that the two readers read differently shows the mark
    of the reason given for it. `got` and `found` are the entries and the
    allergens that the app read, `expected` and `tools` the ones that
    tools/catalogue.py reads, and `left` is what the app left over. Each
    reason says which reader reads more, so a fault of the tools that goes
    the other way can't take it."""
    words = catalogue.words(text)
    if why == "stand-in":
        # The app reads less: the food after the word is missing.
        return set(got) < set(expected) and bool(STAND_INS & set(left.lower().split()))
    if why == "carried":
        # The app reads more: everything the tools read, and a part that
        # took a word from another food.
        return set(expected) < set(got) and (any(mark in text for mark in PART_MARKS)
                                             or bool(PART_WORDS & set(words)))
    if why == "or":
        # The same entries, and no class held more firmly than the tools hold it.
        return ((CHOICE_WORD in words or CHOICE_MARK in text) and set(got) == set(expected)
                and all(RANK[level] <= RANK[tools.get(key)] for key, level in found.items()))
    return True


def unexplained(apart, listed):
    """What is wrong between the lines that the two readers read
    differently, {(set, line): (got, expected, left, found, tools)} as
    `fits` takes them, and the list of them with reasons, {(set, line):
    why}."""
    problems = []
    for key, reading in apart.items():
        why = listed.get(key)
        if why is None:
            problems.append(f"the app and tools/catalogue.py read the test line “{key[1]}” "
                            f"differently, and {test_lines.DIFFER} doesn't list it with a reason")
        elif not fits(why, key[1], *reading):
            problems.append(f"{test_lines.DIFFER} gives “{why}” as the reason for “{key[1]}”, "
                            f"and the line doesn't show it: {test_lines.WAYS[why]}")
    for key in listed:
        if key not in apart:
            problems.append(f"{test_lines.DIFFER} lists “{key[1]}”, which the app and "
                            "tools/catalogue.py now read the same; take it off the list")
    return problems


def score_tests(cat, tests, first, read, found):
    """The score of each set of test lines, how each line was read, and
    the lines that tools/catalogue.py reads otherwise than the app.
    `first` is the number of the first test line among the recipes."""
    entries, tree, classes = built(cat)
    names = catalogue.Names(entries, tree)
    skipped = test_lines.preparation_words(cat.root)[0]
    scores, details, apart = {}, {}, {}
    for name in test_lines.SETS:
        readings, differ = [], []
        for line in tests[name]:
            identifier = f"line-{first:05d}"
            first += 1
            if identifier not in read or identifier not in found:
                raise Refused(f"the program gave no reading of the test line “{line.text}”")
            got, left = read[identifier]
            unknown = [item for item in got if item not in tree.by_id]
            if unknown:
                raise Refused(f"the program read “{line.text}” as {unknown[0]}, which the "
                              "build doesn't hold")
            expected = names.find(line.text)
            theirs = tree.allergens(classes, expected)
            same = set(got) == set(expected) and found[identifier] == theirs
            readings.append((got, left, found[identifier], same))
            # What the tools read is recorded too, so that a change in it shows.
            differ.append("" if same else
                          f"reads {' '.join(expected) or 'nothing'}; {show(theirs)}")
            if not same:
                apart[name, line.text] = (got, expected, left, found[identifier], theirs)
        scores[name], rows = test_lines.score(tests[name], readings, tree, skipped)
        details[name] = [(*row, other) for row, other in zip(rows, differ)]
    return scores, details, apart


def readings_text(details):
    """One row for each test line: how the app read it and what is wrong."""
    rows = [["set", "line", "reads as", "left over", "allergens", "unread", "lacking",
             "misread", "more", "nothing read", "the tools"]]
    for name, lines in details.items():
        for line, identifiers, left, allergens, faults, differs in lines:
            rows.append([name, line.text, " ".join(identifiers), " ".join(left.split()),
                         show(allergens)]
                        + [" ".join(faults.get(key, []))
                           for key in ("unread", "lacking", "misread", "more")]
                        + ["nothing read" if "nothing" in faults else "", differs])
    return "".join("\t".join(row) + "\n" for row in rows)


def check(root, program=None, record=False):
    """Returns (number of names, problems, the score of each set of test
    lines)."""
    files, _ = build.build(root)
    cat = catalogue.Catalogue(root)
    lines = lines_of(cat)
    if not lines:
        raise Refused("the build holds no ingredient for the program to read")
    tests, unreadable = test_lines.read(root)
    listed, unlistable = test_lines.differences(root, tests)
    if unreadable or unlistable:
        problem = (unreadable + unlistable)[0]
        raise Refused(f"{problem[1]} {problem[2]}; run tools/check.py")
    extra = [(line.text, [], {}) for name in test_lines.SETS for line in tests[name]]
    with tempfile.TemporaryDirectory() as folder:
        program = find_program(program) if program else fetch(folder)
        read, found, version = run(program, files, lines + extra, folder)
    problems = differences(lines, read, found)
    if version != cat.version:
        problems.insert(0, f"the program read version {version} of the tree, and this "
                           f"catalogue is version {cat.version}")
    scores, how, apart = score_tests(cat, tests, len(lines), read, found)
    problems += unexplained(apart, listed)
    text = readings_text(how)
    kept = {}
    for relative in (test_lines.SCORE, test_lines.READINGS):
        if catalogue.outside(root, relative):
            raise Refused(f"{relative} is a link, or is in a folder that is one")
        kept[relative] = os.path.join(root, relative)
    if record:
        catalogue.write_json(kept[test_lines.SCORE], scores)
        with open(kept[test_lines.READINGS], "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    elif extra or any(os.path.exists(path) for path in kept.values()):
        def recorded(path, read_it):
            return read_it(path) if os.path.exists(path) else None
        def as_text(path):
            with open(path, encoding="utf-8", newline="") as handle:
                return handle.read()
        if recorded(kept[test_lines.SCORE], catalogue.read_json) != scores:
            problems.append(f"the score on the test lines isn't the one recorded in "
                            f"{test_lines.SCORE}; run tools/reader.py --record, and say in the "
                            "pull request why it changed")
        elif recorded(kept[test_lines.READINGS], as_text) != text:
            problems.append(f"a test line isn't read as {test_lines.READINGS} records; run "
                            "tools/reader.py --record, and say in the pull request what changed")
    return len(lines), problems, scores


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--program", help="a folder that holds an unpacked copy of the program")
    parser.add_argument("--record", action="store_true",
                        help=f"write the score on the test lines to {test_lines.SCORE}, and "
                             f"how each was read to {test_lines.READINGS}")
    options = parser.parse_args()
    try:
        count, problems, scores = check(options.root, options.program, options.record)
    except (Refused, ValueError) as error:
        sys.exit(f"reader: {error}")
    for problem in problems:
        print(problem)
    print(f"{count} names read by the app's reader; problems: {len(problems)}")
    for name, measures in scores.items():
        print(test_lines.sentence(name, measures))
    reasons = list(test_lines.differences(options.root)[0].values())
    if reasons:
        print("the lines read differently, by the reason listed: " + "; ".join(
            f"{why} {reasons.count(why)}" for why in test_lines.WAYS if why in reasons))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
