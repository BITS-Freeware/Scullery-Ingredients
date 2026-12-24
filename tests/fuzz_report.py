#!/usr/bin/env python3
"""Tries random name edits against the change report. Run by hand:

    python3 tests/fuzz_report.py --seed 1 --edits 40

Each round copies this catalogue, adds or removes one alias, and builds
random lines around that name: names that overlap it, names beside it,
and stray words. A line escapes when it loses an allergen that no
loosening in the report accounts for: one whose name is part of that line
and that lost the same allergen. The run ends with the
counts and exits with 1 when a line escaped.

It isn't one of the unit tests: it takes minutes, and a random search
proves nothing by finding nothing. It is for trying a change to
tools/report.py before relying on it.
"""

import argparse
import os
import random
import shutil
import sys
import tempfile

import helpers
import catalogue
import report


def edited_copy(folder, identifier, change):
    """A copy of this catalogue with one entry's aliases changed."""
    root = os.path.join(folder, "copy")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    for name in ("catalogue", "seed"):
        shutil.copytree(os.path.join(helpers.REPOSITORY, name), os.path.join(root, name))
    cat = catalogue.Catalogue(root)
    path = os.path.join(root, cat.file_of[identifier])
    data = catalogue.read_json(path)
    for entry in data["entries"]:
        if entry["id"] == identifier:
            aliases = change(list(entry.get("aliases", [])))
            entry.pop("aliases", None)
            if aliases:
                entry["aliases"] = aliases
    catalogue.write_json(path, data)
    return root


def line_around(seed, keys, by_first, by_last, words, rng):
    line = list(seed)
    for _ in range(rng.randint(1, 3)):
        side = rng.random()
        if side < 0.45:  # a name after it, overlapping where one can
            overlapping = by_first.get(line[-1], [])
            if overlapping and rng.random() < 0.8:
                line += list(rng.choice(overlapping)[1:])
            else:
                line += list(rng.choice(keys))
        elif side < 0.9:  # a name before it
            overlapping = by_last.get(line[0], [])
            if overlapping and rng.random() < 0.8:
                line = list(rng.choice(overlapping)[:-1]) + line
            else:
                line = list(rng.choice(keys)) + line
        else:  # a stray word
            line.insert(rng.randint(0, len(line)), rng.choice(words))
    return tuple(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--edits", type=int, default=40)
    parser.add_argument("--lines", type=int, default=4000, help="lines tried for each edit")
    options = parser.parse_args()
    rng = random.Random(options.seed)
    old = report.Built(helpers.REPOSITORY)
    keys = sorted(set(old.spellings().values()))
    words = sorted({word for key in keys for word in key})
    by_first, by_last = {}, {}
    for key in keys:
        by_first.setdefault(key[0], []).append(key)
        by_last.setdefault(key[-1], []).append(key)
    entries = sorted(old.ingredients.values(), key=lambda entry: entry["id"])
    with_aliases = [entry for entry in entries if entry.get("aliases")]
    children = [entry for entry in entries if entry.get("parentId") in old.ingredients]
    edits = tried = explained = escaped = wrong = 0
    with tempfile.TemporaryDirectory() as folder:
        while edits < options.edits:
            if rng.random() < 0.34:
                entry = rng.choice(with_aliases)
                alias = rng.choice(entry["aliases"])
                seed = tuple(catalogue.words(alias))
                what = f"remove “{alias}” from {entry['id']}"
                root = edited_copy(folder, entry["id"], lambda a: [n for n in a if n != alias])
            elif rng.random() < 0.3:
                # A more exact name: the parent's own name with a word before
                # it, given to one of its children. That narrows a reading,
                # and it loses a warning where the parent had one the child
                # lacks.
                entry = rng.choice(children)
                parent = old.ingredients[entry["parentId"]]
                seed = (rng.choice(words),) + tuple(catalogue.words(parent["name"]))
                if seed in keys:
                    continue
                alias = " ".join(seed)
                what = f"add “{alias}” to {entry['id']}"
                root = edited_copy(folder, entry["id"], lambda a: a + [alias])
            else:
                entry, near = rng.choice(entries), rng.choice(keys)
                if rng.random() < 0.5:
                    # About one new alias in fourteen starts with a possessive,
                    # as folded: this branch is taken half the time.
                    first = rng.choice(["farmer'", "cook'"] if rng.random() < 0.15 else words)
                    seed = (first,) + near[:rng.randint(1, len(near))]
                else:
                    seed = near[-1:] + (rng.choice(words),)
                if seed in keys:
                    continue
                alias = " ".join(word + "s" if word.endswith("'") else word for word in seed)
                what = f"add “{alias}” to {entry['id']}"
                root = edited_copy(folder, entry["id"], lambda a: a + [alias])
            try:
                new = report.Built(root)
            except ValueError:
                continue
            edits += 1
            # A loosening names a line as folded words, and a name as it is
            # written. Take each both ways: folding twice can change a word.
            found = report.compare(old, new)
            # The reviewer's list needs no approval, so nothing on it may
            # have lost an allergen or anything it certainly held.
            for item in found["narrowed"]:
                before = old.holds([i for i in item["was"] if i in old.by_id])
                after = new.holds([i for i in item["now"] if i in new.by_id])
                certain = [key for key, (level, _) in report.lost(before[0], after[0]).items()
                           if level == "contains" and key in new.by_id]
                if report.lost(before[1], after[1]) or certain:
                    wrong += 1
                    if wrong <= 10:
                        print(f"wrongly narrowed: {what}: “{item['name']}” read as "
                              f"{item['was']} and reads as {item['now']}")
            listed = [(key, item.get("allergens", {}))
                      for item in found["loosenings"] if "name" in item
                      for key in {tuple(item["name"].split()), tuple(catalogue.words(item["name"]))}]
            seen = set()
            for _ in range(options.lines):
                line = line_around(seed, keys, by_first, by_last, words, rng)
                if line in seen or len(line) > 14:
                    continue
                seen.add(line)
                tried += 1
                text = " ".join(line)
                # Read as words: folding a folded word again can change it.
                was = [entry for _, _, entry in old.names.read_words(line)]
                now = [entry for _, _, entry in new.names.read_words(line)]
                gone = report.lost(old.holds(was)[1], new.holds(now)[1])
                if was == now or not gone:
                    continue
                # Every allergen the line lost must be in a loosening whose
                # name is part of the line, lost there at least as badly.
                told = {}
                for key, allergens in listed:
                    if any(line[at:at + len(key)] == key
                           for at in range(len(line) - len(key) + 1)):
                        for allergen, (_, after) in allergens.items():
                            if report.RANK[after] <= report.RANK[told.get(allergen, "contains")]:
                                told[allergen] = after
                if all(allergen in told and report.RANK[told[allergen]] <= report.RANK[after]
                       for allergen, (_, after) in gone.items()):
                    explained += 1
                    continue
                escaped += 1
                if escaped <= 10:
                    print(f"escaped: {what}: “{text}” read as {was} and reads as {now}")
    print(f"{edits} edits, {tried} lines, {explained} losses the report lists, "
          f"{escaped} it doesn't, {wrong} readings wrongly left to the reviewer")
    sys.exit(1 if escaped or wrong else 0)


if __name__ == "__main__":
    main()
