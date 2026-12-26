#!/usr/bin/env python3
"""The test lines in tests/lines/: reads them, checks them, and scores how
the app reads them.

A test line is an ingredient as a cook writes it, with what a careful
reading of it holds. Each set is a folder of tab-separated files with one
line to a row:

    line      the ingredient, as written
    holds     the allergen classes it certainly holds
    may hold  the classes that common versions of it hold
    also      entries it is, is a kind of, or contains, that a filter
              would leave out: pork, meat, gelatin
    reads     entries it is or is a kind of
    not       classes and entries it must not read as

A value is a list of IDs with spaces between them. `also`, `reads`, and
`not` name only entries that exist, and look at what a reading certainly
is or holds. tools/reader.py runs the lines through the app's reader and
keeps the score in tests/lines/score.json and each line's reading in
tests/lines/readings.tsv. tests/lines/differ.tsv lists each line that the
app and tools/catalogue.py read differently, with the reason.

    python3 tools/lines.py --library DIR

writes the second set, tests/lines/library/lines.tsv, from a copy of the
public recipe library in DIR: every ingredient of every recipe, each once,
with nothing expected of it.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogue  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FOLDER = "tests/lines"
SETS = ("cooks", "library")
COLUMNS = ("line", "holds", "may hold", "also", "reads", "not")
WORDS = FOLDER + "/preparation-words.txt"
SCORE = FOLDER + "/score.json"
READINGS = FOLDER + "/readings.tsv"
DIFFER = FOLDER + "/differ.tsv"
DIFFER_COLUMNS = ("set", "line", "why")
KNOWN = set(SETS) | {os.path.basename(path) for path in (WORDS, SCORE, READINGS, DIFFER)}
# Why the app and tools/catalogue.py may read one test line differently.
# The first three are the app's own ways of reading a line, which the tools
# don't copy. The last is a fault of the tools, which no gate allows.
WAYS = {
    "stand-in": "a word such as “vegan” stands with a food, so the app doesn't read the food",
    "carried": "the app carries the last word of a food over to another part of the line",
    "or": "the app takes foods joined by “or” or a slash as a choice",
    "tools": "the tools read the line wrongly, which is a fault to fix",
}
MEASURES = ("lines", "readInFull", "readButForPreparation", "nothingRead", "lacking", "misread",
            "correct", "warnsOfMore", "unchecked", "readersDiffer")
# Words that change what a food is or holds. None is a preparation word.
CHANGES_THE_FOOD = {
    "vegan", "vegetarian", "imitation", "mock", "substitute", "replacer", "alternative",
    "eggless", "meatless", "dairy", "nondairy", "non-dairy", "breaded", "battered", "stuffed",
    "filled", "creamed", "buttered", "fried", "crusted", "coated", "marinated", "seasoned",
    "flavored", "sauce", "paste", "powder", "seasoning", "mix", "blend", "ring",
    "gluten", "casein", "whey", "albumen", "lecithin", "spelt", "marzipan", "praline", "malt",
    "malted", "milky", "tempura", "satay", "alfredo", "teriyaki", "floured", "crumbed",
    "buttery", "cheesy", "creamy", "mashed", "free", "no", "non", "without", "less", "like",
    "style", "dairyfree",
}
CHANGING_ENDINGS = ("-free", "-style", "-flavored", "-based", "-crusted", "-fried", "-battered",
                    "-stuffed", "-filled", "-packed", "-topped", "-washed", "-coated", "-dipped",
                    "-glazed", "-wrapped", "-like")


class Line:
    def __init__(self, where, text, holds=(), may=(), also=(), reads=(), nots=()):
        self.where = where
        self.text = text
        self.holds = list(holds)
        self.may = list(may)
        self.also = list(also)
        self.reads = list(reads)
        self.nots = list(nots)


def files(root, name):
    """The files of one set, in order, as paths inside the repository."""
    folder = os.path.join(root, FOLDER, name)
    if not os.path.isdir(folder):
        return []
    return [f"{FOLDER}/{name}/{file}" for file in sorted(os.listdir(folder))]


def read(root):
    """Returns ({set: [Line]}, problems). A problem is (rule, where,
    message, about). A file with a problem in its layout gives no lines."""
    found = {name: [] for name in SETS}
    problems = []
    for name in SETS:
        for relative in files(root, name):
            def bad(message, about=""):
                problems.append(("lines-layout", relative, message, about))
            if catalogue.outside(root, relative):
                bad("is a link, or is in a folder that is one")
                continue
            if not relative.endswith(".tsv"):
                bad("only .tsv files belong in a set of test lines")
                continue
            try:
                with open(os.path.join(root, relative), encoding="utf-8", newline="") as handle:
                    text = handle.read()
            except (UnicodeDecodeError, OSError) as error:
                bad(f"can't be read: {error}")
                continue
            rows = text.split("\n")
            if rows[-1] != "" or "\r" in text:
                bad("ends without a line break, or has a carriage return")
                continue
            rows.pop()
            if not rows or tuple(rows[0].split("\t")) != COLUMNS:
                bad("the first row names the columns: " + ", ".join(COLUMNS))
                continue
            lines = []
            for number, row in enumerate(rows[1:], start=2):
                cells = row.split("\t")
                where = f"{relative}:{number}"
                if len(cells) != len(COLUMNS):
                    bad(f"row {number} has {len(cells)} columns, not {len(COLUMNS)}", str(number))
                elif not cells[0] or cells[0] != " ".join(cells[0].split()):
                    bad(f"row {number} has no line, or one with stray spaces", str(number))
                elif any(cell != " ".join(cell.split()) for cell in cells[1:]):
                    bad(f"row {number} has stray spaces in a list", str(number))
                else:
                    lines.append(Line(where, cells[0], *(cell.split() for cell in cells[1:])))
            if not any(problem[1] == relative for problem in problems):
                found[name] += lines
    return found, problems


def texts(root):
    """Every test line's text, for the change report. A file that can't be
    read gives none: tools/check.py is what refuses it."""
    return [line.text for lines in read(root)[0].values() for line in lines]


def preparation_words(root):
    """(words, problems). The words say how a food is cut, cooked, or kept,
    and name no food. The app leaves some of them over, and a line with
    nothing else left over is read but for its preparation."""
    path = os.path.join(root, WORDS)
    if not os.path.exists(path):
        return set(), []
    if catalogue.outside(root, WORDS):
        return set(), [("lines-layout", WORDS, "is a link, or is in a folder that is one", "")]
    with open(path, encoding="utf-8") as handle:
        rows = handle.read().split("\n")
    words = rows[:-1] if rows and rows[-1] == "" else rows
    problems = []
    if words != sorted(set(words)) or any(catalogue.words(word) != [word] for word in words):
        problems.append(("lines-layout", WORDS, "holds one folded word to a row, in order, "
                         "each once, and ends with a line break", ""))
    return set(words), problems


def differences(root, found=None):
    """({(set, line): why}, problems): the test lines that the app and
    tools/catalogue.py read differently, each with one of WAYS. A file with
    a problem gives no lines, so tools/reader.py then finds each difference
    unlisted."""
    path = os.path.join(root, DIFFER)
    if not os.path.lexists(path):
        return {}, []
    problems = []

    def bad(rule, message, about=""):
        problems.append((rule, DIFFER, message, about))
    if catalogue.outside(root, DIFFER):
        bad("lines-layout", "is a link, or is in a folder that is one")
        return {}, problems
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            rows = handle.read().split("\n")
    except (UnicodeDecodeError, OSError) as error:
        bad("lines-layout", f"can't be read: {error}")
        return {}, problems
    if rows.pop() != "" or not rows or tuple(rows[0].split("\t")) != DIFFER_COLUMNS \
            or any("\r" in row or len(row.split("\t")) != len(DIFFER_COLUMNS) for row in rows):
        bad("lines-layout", "the first row names the columns: " + ", ".join(DIFFER_COLUMNS)
            + "; every row has those three, and the file ends with a line break")
        return {}, problems
    found = read(root)[0] if found is None else found
    listed = {}
    for number, row in enumerate(rows[1:], start=2):
        name, text, why = row.split("\t")
        if name not in SETS or text not in {line.text for line in found[name]}:
            bad("lines-differ", f"row {number} names no test line: the set and the line are "
                "written as the set's own file has them", str(number))
        elif why not in WAYS:
            bad("lines-differ", f"row {number} gives {why!r} as the reason; the reasons are "
                + ", ".join(WAYS), str(number))
        elif (name, text) in listed:
            bad("lines-differ", f"row {number} lists “{text}” a second time", str(number))
        listed[name, text] = why
    return ({}, problems) if problems else (listed, [])


def check(cat, report):
    """The rules for the test lines themselves."""
    found, problems = read(cat.root)
    words, more = preparation_words(cat.root)
    for _, where, message, about in problems + more:
        report.fail("lines-layout", where, message, about)
    for rule, where, message, about in differences(cat.root, found)[1]:
        if rule == "lines-differ":
            report.fail("lines-differ", where, message, about)
        else:
            report.fail("lines-layout", where, message, about)
    folder = os.path.join(cat.root, FOLDER)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name not in KNOWN:
            report.fail("lines-layout", f"{FOLDER}/{name}", "isn't a set of test lines or a "
                        "file that belongs with them, so nothing would read it", name)
    classes = {allergen["id"] for allergen in cat.classes()}
    named = {tuple(catalogue.words(name)) for entry in cat.entries
             if entry.get("kind") == "ingredient" for name in catalogue.names(entry)}
    telling = set()
    for allergen in cat.classes():
        telling |= set(catalogue.words(allergen["id"].replace("-", " ")))
        telling |= set(catalogue.words(allergen.get("name", "")))
    for entry in cat.entries:
        if entry.get("kind") != "ingredient":
            telling |= set(catalogue.words(entry.get("name", "")))
    for word in sorted(words):
        if (word,) in named or word in telling:
            report.fail("lines-word", WORDS, f"{word!r} names an ingredient, a group, or an "
                        "allergen class, so it can't be a preparation word", word)
        elif word in CHANGES_THE_FOOD or word.endswith(CHANGING_ENDINGS):
            report.fail("lines-word", WORDS, f"{word!r} changes what a food is or holds, so "
                        "it can't be a preparation word", word)
    for name, lines in found.items():
        seen = {}
        for line in lines:
            # "half & half" tests that the app reads "&" as "and", so it isn't
            # a repeat of "half and half".
            key = (tuple(catalogue.words(line.text)), "&" in line.text)
            if key in seen:
                report.fail("lines-repeated", line.where,
                            f"“{line.text}” is the same line as {seen[key]}", line.text)
            seen.setdefault(key, line.where)
            for item in line.holds + line.may:
                if item not in classes:
                    report.fail("lines-class", line.where,
                                f"{item!r} is not an allergen class", item)
            for item in line.also + line.reads:
                if item not in cat.by_id:
                    report.fail("lines-entry", line.where, f"{item!r} is not an entry; a line "
                                "names only entries that exist", item)
            for item in line.nots:
                if item not in classes and item not in cat.by_id:
                    report.fail("lines-entry", line.where,
                                f"{item!r} is neither an allergen class nor an entry", item)
            every = [line.holds, line.may, line.also, line.reads, line.nots]
            if any(len(set(part)) != len(part) for part in every) or set(line.holds) & set(line.may):
                report.fail("lines-contradiction", line.where,
                            f"“{line.text}” names something twice", line.text)
            wanted = set(line.holds + line.may + line.also + line.reads)
            for item in sorted(wanted & set(line.nots)):
                report.fail("lines-contradiction", line.where,
                            f"“{line.text}” must both hold and not read as {item!r}", item)


def judge(line, identifiers, left, allergens, tree, skipped):
    """What is wrong with one reading: a dict that may hold `unread` (the
    words left over that aren't preparation words), `lacking`, `misread`,
    `more` (classes found that the line doesn't name), and `unchecked`
    (entries read whose basis is `unknown`, which the app reports as a
    line it couldn't check). `tree` is the
    built tree, and `allergens` maps each class found to "contains" or
    "may"."""
    certain = set()
    for identifier in identifiers:
        certain |= tree.contents(identifier)[0]
    faults = {}
    unread = [word for word in catalogue.words(left) if word not in skipped]
    if not identifiers and not unread:
        faults["nothing"] = ["nothing read"]
    lacking = [item for item in line.holds if allergens.get(item) != "contains"]
    lacking += [item for item in line.may if item not in allergens]
    lacking += [item for item in line.also + line.reads if item not in certain]
    misread = [item for item in line.nots if item in allergens or item in certain]
    more = sorted(set(allergens) - set(line.holds) - set(line.may))
    unchecked = [item for item in identifiers
                 if tree.by_id.get(item, {}).get("basis") == "unknown"]
    for key, value in (("unread", unread), ("lacking", lacking), ("misread", misread),
                       ("more", more), ("unchecked", unchecked)):
        if value:
            faults[key] = value
    return faults


def score(lines, readings, tree, skipped):
    """The measures for one set, and each line's faults.

    `readings` holds, for each line in order, (IDs the app read, what it
    left over, the allergens it found, whether tools/catalogue.py reads
    the same IDs and allergens)."""
    measures = dict.fromkeys(MEASURES, 0)
    measures["lines"] = len(lines)
    details = []
    for line, (identifiers, left, allergens, same) in zip(lines, readings):
        faults = judge(line, identifiers, left, allergens, tree, skipped)
        # A line read as nothing isn't read, though it leaves no word over.
        # Nor is one that names an entry whose contents aren't established:
        # the app can't check it, whatever warnings the entry carries.
        measures["readInFull"] += (not left.strip()
                                   and not any(key in faults for key in ("nothing", "unchecked")))
        measures["readButForPreparation"] += not any(key in faults for key in
                                                     ("unread", "nothing", "unchecked"))
        measures["nothingRead"] += "nothing" in faults
        measures["lacking"] += "lacking" in faults
        measures["misread"] += "misread" in faults
        measures["correct"] += not any(key in faults for key in
                                       ("unread", "nothing", "lacking", "misread", "unchecked"))
        measures["warnsOfMore"] += "more" in faults
        measures["unchecked"] += "unchecked" in faults
        measures["readersDiffer"] += not same
        details.append((line, identifiers, left, allergens, faults))
    return measures, details


def sentence(name, measures):
    return (f"{name}: {measures['lines']} lines; {measures['readInFull']} read in full; "
            f"{measures['readButForPreparation']} read but for preparation words; "
            f"{measures['nothingRead']} read as nothing; "
            f"{measures['lacking']} lack something; {measures['misread']} misread; "
            f"{measures['correct']} correct; {measures['warnsOfMore']} warn of more; "
            f"{measures['unchecked']} couldn't be checked; "
            f"the two readers differ on {measures['readersDiffer']}")


def weakened(old_root, new_root):
    """Test lines of the old side that the new side lacks or expects less
    of: [{"name": text, "gone": True} or {"name": text, "expects": {column:
    [what it no longer expects]}}]. A line is the same line only when its
    text is the same, letter for letter and mark for mark, whichever file
    of its set holds it: the app reads "coconut, cream" otherwise than
    "coconut cream". The old side's lines must be readable, or a loss
    could hide behind a file nothing can read."""
    found = []
    (before, unreadable), after = read(old_root), read(new_root)[0]
    if unreadable:
        raise ValueError(f"the test lines to compare with can't be read: {unreadable[0][1]} "
                         f"{unreadable[0][2]}")
    for name in SETS:
        now = {line.text: line for line in after[name]}
        for line in before[name]:
            other = now.get(line.text)
            if other is None:
                found.append({"name": line.text, "gone": True})
                continue
            entries = other.also + other.reads
            lost = {
                "holds": [item for item in line.holds if item not in other.holds],
                "may hold": [item for item in line.may if item not in other.holds + other.may],
                "also": [item for item in line.also if item not in entries],
                "reads": [item for item in line.reads if item not in entries],
                "not": [item for item in line.nots if item not in other.nots],
            }
            lost = {column: items for column, items in lost.items() if items}
            if lost:
                found.append({"name": line.text, "expects": lost})
    return found


def recorded(root):
    """How the app read each test line, as tests/lines/readings.tsv
    records it: {(set, line): (entry IDs, {class: "contains" or "may"})}.
    None when the file is missing, is behind a link, or can't be read as
    tools/reader.py writes it."""
    path = os.path.join(root, READINGS)
    if catalogue.outside(root, READINGS) or not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            rows = [row.split("\t") for row in handle.read().split("\n")]
    except (UnicodeDecodeError, OSError):
        return None
    if rows.pop() != [""] or not rows or rows[0][:5] != ["set", "line", "reads as", "left over",
                                                         "allergens"]:
        return None
    found = {}
    for row in rows[1:]:
        if len(row) != len(rows[0]) or (row[0], row[1]) in found:
            return None
        allergens = {}
        for part in row[4].split(", ") if row[4] != "none" else []:
            name, _, level = part.partition(" (")
            if level not in ("contains)", "may)") or not name or name in allergens:
                return None
            allergens[name] = level[:-1]
        found[row[0], row[1]] = (row[2].split(), allergens)
    return found


def library_lines(folder):
    """Every ingredient of every recipe under the folder, each once, in
    order. A recipe is a JSON file that holds `ingredientSections`. The
    library's own tests and schemas aren't recipes."""
    found = {}
    for directory, folders, names in os.walk(folder):
        folders[:] = sorted(name for name in folders
                            if not name.startswith(".") and name not in ("tests", "schemas"))
        for name in sorted(names):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(directory, name), encoding="utf-8") as handle:
                    recipe = json.load(handle)
            except (ValueError, OSError):
                continue
            sections = recipe.get("ingredientSections") if isinstance(recipe, dict) else None
            for section in sections if isinstance(sections, list) else []:
                for line in section.get("lines", []) if isinstance(section, dict) else []:
                    item = line.get("item") if isinstance(line, dict) else None
                    if isinstance(item, str) and catalogue.words(item):
                        text = " ".join(item.split())
                        found.setdefault(tuple(catalogue.words(text)), text)
    return sorted(found.values())


def write_set(root, name, texts_):
    path = os.path.join(root, FOLDER, name, "lines.tsv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write("\t".join(COLUMNS) + "\n")
        for text in texts_:
            handle.write(text + "\t" * (len(COLUMNS) - 1) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--library", metavar="DIR", required=True,
                        help="a copy of the public recipe library")
    options = parser.parse_args()
    found = library_lines(options.library)
    write_set(options.root, "library", found)
    print(f"{len(found)} lines written to {FOLDER}/library/lines.tsv")


if __name__ == "__main__":
    main()
