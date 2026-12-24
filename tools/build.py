#!/usr/bin/env python3
"""Builds the files the Scullery app ships (docs/ROADMAP.md, "Releases").

    python3 tools/build.py                 write dist/
    python3 tools/build.py --out DIR       write somewhere else
    python3 tools/build.py --root DIR      build another copy of the catalogue

It writes ingredient-taxonomy.json, allergen-table.json, and
substitutions.json, each with a .sha256 beside it. The same source always
gives the same bytes. Run tools/check.py first: the build trusts its input.

Python 3 standard library only.
"""

import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogue  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_KEYS = [
    "id", "kind", "name", "parentId", "aliases", "alsoUnder", "basis", "contains", "mayContain",
    "aisle", "weights", "sources", "since", "aliasesSince", "status", "replacedBy",
]


def built_entries(cat):
    """Every entry the app gets, in the index's order, so each comes after
    its parents, with each trade name added to its entry as an alias, and
    the IDs of the entries whose basis is `unknown`. Such an entry is
    built like any other, with its names and its warnings. Its `basis` is
    the mark the app reads to report its line as one it couldn't check."""
    unknown = {entry["id"] for entry in cat.entries if entry.get("basis") == "unknown"}
    trade = {}
    for line in cat.trade_name_lines():
        trade.setdefault(line["entry"], []).append(line)
    built = []
    for entry in cat.entries:
        entry = dict(entry)
        for line in trade.get(entry["id"], []):
            aliases = list(entry.get("aliases", []))
            if line["name"] not in aliases:
                entry["aliases"] = aliases + [line["name"]]
                if line["since"] > entry.get("since", 1):
                    entry["aliasesSince"] = {**entry.get("aliasesSince", {}),
                                             line["name"]: line["since"]}
        built.append({key: entry[key] for key in ENTRY_KEYS if key in entry})
    return built, unknown


def taxonomy_text(version, entries):
    """The tree in the layout of the app's own file: one entry to a line."""
    rows = [
        "    " + json.dumps(entry, ensure_ascii=False, separators=(", ", " : "))
        for entry in entries
    ]
    return '{\n  "version" : %d,\n  "nodes" : [\n%s\n  ]\n}\n' % (version, ",\n".join(rows))


def build(root):
    """The built files, as a dict from file name to text."""
    cat = catalogue.Catalogue(root)
    if cat.problems:
        raise ValueError("; ".join(f"{path}: {problem}" for path, problem in cat.problems))
    entries, unknown = built_entries(cat)
    kept = {entry["id"] for entry in entries}
    for entry in entries:
        named = [entry.get("parentId"), entry.get("replacedBy")]
        for key in ("alsoUnder", "contains", "mayContain"):
            named += entry.get(key, [])
        missing = [item for item in named if item is not None and item not in kept]
        if missing:
            raise ValueError(f"{entry['id']} names {missing}, which the catalogue doesn't "
                             "hold; run tools/check.py")
    table = dict(cat.allergens)
    table["classes"] = [
        {key: [item for item in value if item in kept] if isinstance(value, list) else value
         for key, value in allergen.items()}
        for allergen in cat.allergens["classes"]
    ]
    swaps = dict(cat.substitutions)
    swaps["substitutions"] = [
        swap for swap in cat.swaps()
        # No swap offers a food whose contents aren't established. The
        # checker refuses one, and the build wouldn't ship it either.
        if all(item in kept and item not in unknown
               for item in [swap["need"], swap["use"]] + swap.get("with", []))
    ]
    return {
        "ingredient-taxonomy.json": taxonomy_text(cat.version, entries),
        "allergen-table.json": catalogue.dumps(table) + "\n",
        "substitutions.json": catalogue.dumps(swaps) + "\n",
    }, unknown


def release_refused(unknown, release, app_reads_unknown):
    """Why these entries can't go into a release, or None. An app that
    doesn't know the mark reads an `unknown` entry as checked."""
    if release and unknown and not app_reads_unknown:
        return (f"{len(unknown)} entries have the basis `unknown`, such as "
                f"{sorted(unknown)[0]!r}, and no release ships one until the app's released "
                "version reads that mark")
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--out")
    parser.add_argument("--release", action="store_true",
                        help="build a release: refused while any entry's basis is `unknown`")
    parser.add_argument("--app-reads-unknown", action="store_true",
                        help="with --release: the app's released version reads the mark on "
                             "an `unknown` entry, so a release may hold one")
    options = parser.parse_args()
    out = options.out or os.path.join(options.root, "dist")
    try:
        files, unknown = build(options.root)
    except ValueError as error:
        sys.exit(f"not built: {error}")
    refused = release_refused(unknown, options.release, options.app_reads_unknown)
    if refused:
        sys.exit(f"not built: {refused}")
    os.makedirs(out, exist_ok=True)
    for name, text in files.items():
        data = text.encode("utf-8")
        with open(os.path.join(out, name), "wb") as handle:
            handle.write(data)
        digest = hashlib.sha256(data).hexdigest()
        with open(os.path.join(out, name + ".sha256"), "w", encoding="utf-8") as handle:
            handle.write(f"{digest}  {name}\n")
        print(f"{digest}  {name}")
    print(f"{len(unknown)} entries built with the basis `unknown`. No release ships one until "
          "the app reads that mark")


if __name__ == "__main__":
    main()
