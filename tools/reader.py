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
- the program finds other allergens in a line than tools/catalogue.py does.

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


def lines_of(cat):
    """One line for every name of every ingredient the build keeps, with
    what tools/catalogue.py expects of it: (text, entry IDs, allergens)."""
    entries, _ = build.built_entries(cat)
    kept = {entry["id"] for entry in entries}
    tree = catalogue.Tree(entries)
    classes = [
        {key: [i for i in value if i in kept] if isinstance(value, list) else value
         for key, value in allergen.items()}
        for allergen in cat.classes()
    ]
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


def check(root, program=None):
    """Returns (number of lines, problems)."""
    files, _ = build.build(root)
    cat = catalogue.Catalogue(root)
    lines = lines_of(cat)
    if not lines:
        raise Refused("the build holds no ingredient for the program to read")
    with tempfile.TemporaryDirectory() as folder:
        program = find_program(program) if program else fetch(folder)
        read, found, version = run(program, files, lines, folder)
    problems = differences(lines, read, found)
    if version != cat.version:
        problems.insert(0, f"the program read version {version} of the tree, and this "
                           f"catalogue is version {cat.version}")
    return len(lines), problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--program", help="a folder that holds an unpacked copy of the program")
    options = parser.parse_args()
    try:
        count, problems = check(options.root, options.program)
    except (Refused, ValueError) as error:
        sys.exit(f"reader: {error}")
    for problem in problems:
        print(problem)
    print(f"{count} lines read by the app's reader, {len(problems)} of them otherwise than expected")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
