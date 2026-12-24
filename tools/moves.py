"""The approved table of Phase 1's moves, docs/phase-1/moves.tsv.

The maintainer approves the table once, and a pull request that carries a
row out needs no further approval for what that move loses (docs/ROADMAP.md,
"Phase 1"). tools/report.py reads the table from the copy of `main` it
compares with, never from the pull request, so no pull request can approve
itself. This module reads the table and works out what its moves alone
would do to the last catalogue.
"""
import copy
import csv
import hashlib
import os
import re

import catalogue

TABLE = "docs/phase-1/moves.tsv"
COLUMNS = ("entry", "parent now", "new parent", "each warning the old parent loses",
           "the new contains", "allergen classes that list it")
WARNING = re.compile(r"([a-z0-9-]+): ([a-z-]+) \((may|contains)\) becomes (no warning|may)")


def items(text):
    """The IDs in a cell: "pork (needs a source), egg" gives pork and egg."""
    if text.strip() in ("", "none", "nothing"):
        return []
    return [part.strip().split(" (")[0] for part in text.split(",")]


def digest(root):
    """The SHA-256 of the table in this copy, or None when it has none.
    The table is what the maintainer approved, so any change to it is one
    for the maintainer."""
    path = os.path.join(root, TABLE)
    if not os.path.lexists(path):
        return None
    if os.path.islink(path) or not os.path.isfile(path):
        raise ValueError(f"{TABLE} isn't a plain file")
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def read(root):
    """The rows of the table in this copy, or [] when it has none. A table
    that can't be read stops the comparison: nothing may be excused by it."""
    path = os.path.join(root, TABLE)
    if not os.path.lexists(path):
        return []
    if os.path.islink(path) or not os.path.isfile(path):
        raise ValueError(f"{TABLE} on main isn't a plain file")
    with open(path, encoding="utf-8", newline="") as handle:
        found = list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))
    rows, seen = [], set()
    for number, row in enumerate(found, 2):
        if any(not isinstance(row.get(column), str) for column in COLUMNS):
            raise ValueError(f"{TABLE} on main, line {number}: a column is missing")
        warnings = {}
        for part in row["each warning the old parent loses"].split(";"):
            stated = WARNING.fullmatch(part.strip())
            if stated:
                # (entry, class): the level before, and the level after.
                warnings[stated[1], stated[2]] = (stated[3],
                                                  None if stated[4] == "no warning" else "may")
            elif part.strip() not in ("", "none"):
                raise ValueError(f"{TABLE} on main, line {number}: {part.strip()!r} isn't a "
                                 "warning lost as the table states one")
        if row["entry"] in seen or not row["entry"]:
            raise ValueError(f"{TABLE} on main, line {number}: an entry has two rows, or none")
        seen.add(row["entry"])
        rows.append({"entry": row["entry"], "from": row["parent now"], "to": row["new parent"],
                     "contains": items(row["the new contains"]),
                     "classes": items(row["allergen classes that list it"]),
                     "warnings": warnings})
    return rows


def carried_out(rows, old, new):
    """The rows this change carries out in full: the entry had the old
    parent, has the new one, contains at least what the row says, and is
    listed in each class the row names. A move made any other way is no
    move of the table's."""
    done = []
    for row in rows:
        for item in row["contains"]:
            if item not in old.by_id:
                # Otherwise the pull request could say what that entry is.
                raise ValueError(f"{TABLE} on main gives {row['entry']} a `contains` of "
                                 f"{item}, which main's catalogue lacks")
        before, after = old.by_id.get(row["entry"]), new.by_id.get(row["entry"])
        if not before or not after:
            continue
        listed = all(any(c["id"] == allergen and row["entry"] in c.get("nodes", [])
                         for c in new.classes) for allergen in row["classes"])
        if (before.get("parentId") == row["from"] and after.get("parentId") == row["to"]
                and before.get("parentId") != after.get("parentId")
                and set(row["contains"]) <= set(after.get("contains", [])) and listed):
            done.append(row)
    return done


def expected(rows, old, new):
    """(entries, classes) of the last catalogue with these rows carried out
    and nothing else changed. A new parent that the last catalogue lacks is
    taken from the new one, with the groups above it."""
    entries = copy.deepcopy(old.entries)
    by_id = {entry["id"]: entry for entry in entries}
    classes = copy.deepcopy(old.classes)
    for row in rows:
        parent = row["to"]
        while parent and parent not in by_id and parent in new.by_id:
            group = {key: new.by_id[parent][key] for key in ("id", "kind", "name", "parentId")
                     if key in new.by_id[parent]}
            entries.append(group)
            by_id[parent] = group
            parent = group.get("parentId")
        entry = by_id[row["entry"]]
        entry["parentId"] = row["to"]
        contains = row["contains"] + [item for item in catalogue.strings(entry, "contains")
                                      if item not in row["contains"]]
        if contains:
            entry["contains"] = contains
        for allergen in classes:
            if allergen["id"] in row["classes"] and row["entry"] not in allergen.get("nodes", []):
                allergen["nodes"] = allergen.get("nodes", []) + [row["entry"]]
    return entries, classes
