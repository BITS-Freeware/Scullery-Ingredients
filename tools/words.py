#!/usr/bin/env python3
"""Counts what the labels whose name holds a word declare, over
FoodData Central's Branded Foods download.

    python3 tools/words.py --data DIR NAME=WORD[,WORD ...] [NAME=WORD[,WORD ...] ...]
    python3 tools/words.py --data DIR "breaded or battered=breaded,battered" patty=patty,patties

A word such as "breaded" or "patty" names no food: it says that a food is
coated or formed, and the food under it can be anything. tools/survey.py
counts the labels for a food, so it has nothing to say about such a word.
This script counts every current label whose name holds one of a group's
words as a whole word, and what those labels declare.

Its counts are not a survey. Nothing is written into evidence/, and an
entry for such a word stays `unknown`, so the app says that it couldn't
check a line that rests on the word alone (the maintainer's sixth answer
to checkpoint 11). The counts are what the maintainer weighed when
deciding which warnings such an entry carries, and they decide nothing by
themselves: the notes give them beside the entry, with this command.

A label is current by the survey tool's own test, and one barcode counts
once, by the newest of its labels whose name holds a word of any group
given. So the groups of one run are counted together, and the same groups
give the same counts. With --renamed, a barcode counts by its newest label
whatever the name says, and it isn't counted when that name no longer
holds a word: the food was renamed, and its old label is out of date. That
count is the smaller one. Every store category counts, where a survey
keeps only the usual ones for its food, since a word has no usual aisle. A
class isn't counted for a label whose own name already says it, as
"breaded cheese sticks" says milk, since a cook's line would say it too.
Those labels are shown apart. --json FILE writes the counts and the record
numbers, never a brand name.

Python 3 standard library only.
"""

import argparse
import json
import sys

import labels
import survey

SHARE = 0.05   # the roadmap's measure for a possible content: one label in twenty
MAKERS = 2     # from at least this many makers


def groups_of(given):
    """{name: {word}} from "name=word,word" arguments. A word is folded
    as a label's name is, and each group needs a name and a word."""
    found = {}
    for one in given:
        name, mark, listed = one.partition("=")
        name = name.strip()
        parts = [survey.words(part) for part in listed.split(",") if part.strip()]
        if not mark or not name or not parts:
            raise survey.Refused(f"“{one}” isn't NAME=WORD[,WORD ...]")
        if any(len(part) != 1 for part in parts):
            # "hot dog" would count every label with "hot" or with "dog".
            raise survey.Refused(f"“{one}” holds something that isn't one word; a label's "
                                 "name is searched for single words")
        held = {part[0] for part in parts}
        if name in found:
            raise survey.Refused(f"“{name}” is given twice")
        found[name] = held
    if not found:
        raise survey.Refused("give at least one NAME=WORD[,WORD ...]")
    return found


def count(folder, groups, renamed=False):
    """{name: result} for each group of words. A result holds the count of
    labels and makers, and for each class the labels that declare it, how
    many makers they come from, their record numbers, and how many more
    labels say the class in their own name. With renamed, a barcode whose
    newest label holds no word of any group is left out."""
    survey.data_date(folder)
    wanted = {}
    for row in survey.read_rows(folder, "food.csv"):
        held = set(survey.words(row["description"]))
        hit = [name for name, group in groups.items() if held & group]
        if hit:
            wanted[row["fdc_id"]] = hit, row["description"]
    def current(row):
        date = survey.current(row)
        # One barcode is written with and without leading zeros.
        return None if date is None else (
            date, row.get("gtin_upc", "").lstrip("0") or row["fdc_id"])

    # The barcodes of the labels that hold a word, then the newest current
    # label of each of those barcodes: among the labels that hold a word,
    # or, with renamed, whatever its name says.
    barcodes = set()
    for row in survey.read_rows(folder, "branded_food.csv"):
        if row["fdc_id"] in wanted and current(row):
            barcodes.add(current(row)[1])
    newest = {}
    for row in survey.read_rows(folder, "branded_food.csv"):
        found = current(row)
        if (not found or found[1] not in barcodes
                or not (renamed or row["fdc_id"] in wanted)):
            continue
        date, key = found
        old = newest.get(key)
        if old is None or (date, int(row["fdc_id"])) > (old["date"], old["record"]):
            hit, description = wanted.get(row["fdc_id"], ([], ""))
            newest[key] = {"record": int(row["fdc_id"]), "date": date, "groups": hit,
                           "maker": (survey.maker(row.get("brand_owner", ""))
                                     or survey.maker(row.get("brand_name", ""))),
                           "declares": labels.declared(row["ingredients"]),
                           "named": labels.declared(description)}
    results = {}
    for name in groups:
        counted = sorted((one for one in newest.values() if name in one["groups"]),
                         key=lambda one: one["record"])
        classes = {}
        for key in survey.CLASSES:
            holding = [one for one in counted
                       if key in one["declares"] and key not in one["named"]]
            named = sum(key in one["declares"] and key in one["named"] for one in counted)
            if holding or named:
                classes[key] = {"labels": len(holding),
                                "makers": len({one["maker"] for one in holding}),
                                "named": named,
                                "records": [one["record"] for one in holding]}
        results[name] = {"words": sorted(groups[name]), "labels": len(counted),
                         "makers": len({one["maker"] for one in counted}), "classes": classes}
    return results


def summary(name, result):
    """The lines printed for one group: the commonest class first."""
    def some(count, noun):
        return f"{count} {noun}" + ("" if count == 1 else "s")

    lines = [f"{name} ({', '.join(result['words'])}): {some(result['labels'], 'label')} from "
             f"{some(result['makers'], 'maker')}"]
    for key, found in sorted(result["classes"].items(),
                             key=lambda item: (-item[1]["labels"], item[0])):
        share = found["labels"] / result["labels"] if result["labels"] else 0
        often = (share >= SHARE and found["makers"] >= MAKERS)
        line = (f"  {key}: {found['labels']} of {some(result['labels'], 'label')} from "
                f"{some(found['makers'], 'maker')}, {100 * share:.1f} in 100"
                + (", which is one label in twenty or more" if often else ""))
        if found["named"]:
            line += (f"; {found['named']} more say{'s' if found['named'] == 1 else ''} it "
                     "in their own name")
        lines.append(line)
    if not result["labels"]:
        lines.append("  no current label's name holds a word of the group")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", required=True, help="a folder with one Branded Foods download")
    parser.add_argument("--json", metavar="FILE", help="write the counts and record numbers here")
    parser.add_argument("--renamed", action="store_true",
                        help="leave out a barcode whose newest label holds no word")
    parser.add_argument("group", nargs="+", help="NAME=WORD[,WORD ...]")
    args = parser.parse_args()
    try:
        results = count(args.data, groups_of(args.group), args.renamed)
    except survey.Refused as problem:
        print(f"refused: {problem}", file=sys.stderr)
        return 2
    for name, result in results.items():
        print("\n".join(summary(name, result)))
    print("These counts are not a survey: nothing is written into evidence/, and an entry "
          "for such a word stays `unknown`.")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(results, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
