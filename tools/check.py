#!/usr/bin/env python3
"""Checks the catalogue (docs/ROADMAP.md, "The checks").

    python3 tools/check.py                      check this repository
    python3 tools/check.py --root DIR           check another copy
    python3 tools/check.py --base DIR           also compare with a copy of
                                                main: refuse a new known fault
                                                or a change to seed/, and say
                                                which warnings are new
    python3 tools/check.py --base-faults FILE   refuse a fault that FILE's
                                                list doesn't have
    python3 tools/check.py --write-faults       write tests/seed-faults.json
                                                (used once, for the seed)

It exits with 1 when a rule is broken. A fault listed in
tests/seed-faults.json is let through: those are the rules the untouched
starting data breaks. A listed fault that no longer fails must be taken
off the list, and nothing may be added to it.

Python 3 standard library only.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogue  # noqa: E402
import lines  # noqa: E402
import rules  # noqa: E402
import schema  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAULTS = "tests/seed-faults.json"
SCHEMAS = {
    catalogue.INDEX: "index",
    catalogue.ALLERGENS: "allergens",
    catalogue.SUBSTITUTIONS: "substitutions",
    catalogue.TRADE_NAMES: "trade-names",
    catalogue.VERSION: "version",
    FAULTS: "seed-faults",
}


class Report:
    def __init__(self):
        self.failures = []  # (rule, entry, about, message)
        self.warnings = []  # (rule, entry, message)

    def fail(self, rule, entry, message, about=""):
        """`about` says which part of the entry breaks the rule, so a known
        fault of the starting data never covers a new one beside it."""
        if (rule, entry, about, message) not in self.failures:
            self.failures.append((rule, entry, about, message))

    def warn(self, rule, entry, message):
        self.warnings.append((rule, entry, message))


def load_schema(name):
    return catalogue.read_json(os.path.join(REPOSITORY, "schemas", name + ".schema.json"))


def order_problems(value, rule, root, path=""):
    """Keys that aren't in the order the schema lists them."""
    if isinstance(rule, dict) and "$ref" in rule:
        rule = root["$defs"][rule["$ref"].rsplit("/", 1)[-1]]
    if not isinstance(rule, dict):
        return []
    problems = []
    if isinstance(value, dict):
        properties = rule.get("properties", {})
        wanted = [key for key in properties if key in value]
        found = [key for key in value if key in properties]
        if wanted != found:
            problems.append((path, "keys must come in this order: " + ", ".join(wanted)))
        for key, item in value.items():
            inner = properties.get(key, rule.get("additionalProperties"))
            problems += order_problems(item, inner, root, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            problems += order_problems(item, rule.get("items"), root, f"{path}/{index}")
    return problems


def check_files(cat, report):
    """Schema, key order, and layout of every file. Returns False when a
    file's shape is too broken for the other rules to read."""
    for path, problem in cat.problems:
        report.fail("unreadable", path, problem)
    files = [(path, "ingredients") for path, _ in cat.files]
    files += [(path, name) for path, name in SCHEMAS.items()]
    folder = os.path.join(cat.root, catalogue.EVIDENCE)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = f"{catalogue.EVIDENCE}/{name}"
        key = name[:-5]
        if not name.endswith(".json") or os.path.isdir(os.path.join(folder, name)) or not (
                rules.is_label_record(key) or re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key)):
            report.fail("evidence-record", path,
                        "evidence/ holds only <entry id>.json and fdc-<number>.json; anything "
                        "else would never be read")
            continue
        kind = "evidence-label" if rules.is_label_record(key) else "evidence-survey"
        files.append((path, kind))
    sound = not cat.problems
    for path, name in files:
        full = os.path.join(cat.root, path)
        if not os.path.exists(full):
            if path != FAULTS:
                report.fail("unreadable", path, "the file is missing")
                sound = False
            continue
        try:
            data = catalogue.read_json(full)
        except (ValueError, OSError, RecursionError):
            sound = False
            report.fail("unreadable", path, "can't be read as JSON")
            continue
        rule = load_schema(name)
        problems = schema.validate(data, rule)
        for where, message in problems:
            report.fail("schema", path, f"{where or '/'} {message}")
        if problems:
            sound = False
            continue
        for where, message in order_problems(data, rule, rule):
            report.fail("order", path, f"{where or '/'}: {message}")
        with open(full, encoding="utf-8") as handle:
            if handle.read() != catalogue.dumps(data) + "\n":
                report.fail(
                    "layout", path,
                    "not in the standard layout; write it with catalogue.write_json")
    folder = os.path.join(cat.root, catalogue.INGREDIENTS)
    for directory, _, names in os.walk(folder):
        for name in sorted(names):
            relative = os.path.relpath(os.path.join(directory, name), folder).replace(os.sep, "/")
            if relative != "index.json" and relative not in cat.index:
                report.fail("index", f"{catalogue.INGREDIENTS}/{relative}",
                            "the file isn't listed in index.json, so it is never built")
    return sound


def check_ids(cat, report):
    """IDs are permanent: none repeated, missing, reused, or changed from
    an ingredient to a group, and every new one carries its version.
    Returns the starting data's nodes by ID."""
    seen = set()
    for entry in cat.entries:
        if entry["id"] in seen:
            report.fail("id-repeated", entry["id"], "two entries have this ID")
        seen.add(entry["id"])
    try:
        baseline = catalogue.read_json(os.path.join(cat.root, catalogue.BASELINE))
        before = {node["id"]: node for node in baseline["nodes"]}
        started = baseline["version"]
        if not isinstance(started, int) or not all(
                isinstance(node.get(key), str) for node in before.values()
                for key in ("id", "kind", "name")):
            raise TypeError
    except (ValueError, OSError, RecursionError, KeyError, TypeError, AttributeError):
        report.fail("unreadable", catalogue.BASELINE,
                    "the starting data can't be read, so no ID can be checked against it")
        return {}
    for identifier, old in before.items():
        entry = cat.by_id.get(identifier)
        if entry is None:
            report.fail("id-missing", identifier,
                        "the ID was in the starting data and is gone; retire it instead")
            continue
        if old["kind"] == "ingredient" and entry.get("kind") != "ingredient":
            report.fail("id-kind", identifier, "an ingredient can't become a group")
        if entry.get("since", 1) != old.get("since", 1):
            report.fail("id-reused", identifier,
                        "the ID was in the starting data with another `since`")
        kept = {tuple(catalogue.words(name)) for name in catalogue.names(entry)}
        if tuple(catalogue.words(old["name"])) not in kept and entry.get("status") != "retired":
            report.fail("id-reused", identifier,
                        f"its name was {old['name']!r} in the starting data; an ID never "
                        "changes what it means, so the old name stays as the name or an alias")
    for entry in cat.entries:
        identifier = entry["id"]
        since = entry.get("since", 1)
        old = before.get(identifier)
        if since > cat.version:
            report.fail("since", identifier, f"`since` {since} is past the version {cat.version}")
        elif old is None and since <= started:
            report.fail(
                "since", identifier,
                f"a new entry's `since` is past the starting data's version ({started}), "
                "which no new entry can carry until the catalogue's own version is past it")
        aliases = catalogue.strings(entry, "aliases")
        added = entry.get("aliasesSince", {})
        for alias, version in added.items():
            if alias not in aliases:
                report.fail("since", identifier, f"`aliasesSince` names {alias!r}, not an alias")
            elif version > cat.version or version <= max(since, started if old else 0):
                report.fail("since", identifier,
                            f"alias {alias!r} can't have been added in version {version}")
        if old is not None:
            for alias in aliases:
                if alias not in old.get("aliases", []) and alias not in added:
                    report.fail("since", identifier,
                                f"new alias {alias!r} must be listed in `aliasesSince`")
    return before


def check_tree(cat, report):
    """Every name of another entry exists, parents come first, and the
    tree doesn't loop."""
    position = {}
    for index, entry in enumerate(cat.entries):
        position.setdefault(entry["id"], index)
    for index, entry in enumerate(cat.entries):
        identifier = entry["id"]
        ups = catalogue.parents(entry)
        if len(set(ups)) != len(ups) or identifier in ups:
            report.fail("reference", identifier, "a parent is listed twice, or is the entry itself")
        for parent in ups:
            if parent not in cat.by_id:
                report.fail("reference", identifier, f"parent {parent!r} doesn't exist")
            elif position[parent] >= index:
                report.fail("entry-order", identifier, f"it comes before its parent {parent!r}")
        for key in ("contains", "mayContain"):
            for item in catalogue.strings(entry, key):
                if item == identifier or item not in cat.by_id:
                    report.fail("reference", identifier,
                                f"`{key}` names {item!r}, which is itself or doesn't exist")
        seen = set()
        pending = list(ups)
        while pending:
            parent = pending.pop()
            if parent == identifier:
                report.fail("loop", identifier, "its parents lead back to itself")
                break
            if parent in seen or parent not in cat.by_id:
                continue
            seen.add(parent)
            pending += catalogue.parents(cat.by_id[parent])
    for allergen in cat.classes():
        for key in ("nodes", "mayNodes", "exactMayNodes"):
            for item in catalogue.strings(allergen, key):
                if item not in cat.by_id:
                    report.fail("reference", item,
                                f"allergen {allergen['id']} names it in `{key}`, and it "
                                "doesn't exist")
                elif key == "exactMayNodes" and cat.by_id[item].get("kind") != "ingredient":
                    report.fail("exact-may-group", item,
                                f"allergen {allergen['id']} lists a group in `exactMayNodes`; "
                                "only an ingredient matches a line", allergen["id"])
    for swap in cat.swaps():
        for item in [swap.get("need"), swap.get("use")] + catalogue.strings(swap, "with"):
            if item not in cat.by_id:
                report.fail("reference", rules.swap_name(swap), f"{item!r} doesn't exist")
    for line in cat.trade_name_lines():
        if line.get("entry") not in cat.by_id:
            report.fail("reference", str(line.get("name")), f"{line.get('entry')!r} doesn't exist")
    for entry in cat.entries:
        if "replacedBy" in entry and entry["replacedBy"] not in cat.by_id:
            report.fail("reference", entry["id"], f"{entry['replacedBy']!r} doesn't exist")


def fault_keys(data):
    return {(f["entry"], f["rule"], f.get("about", "")) for f in data["faults"]}


def seed_files(root):
    """Every file under seed/, by name. A symbolic link counts as a file
    of its own kind, so one can't stand in for the data."""
    found = {}
    top = os.path.join(root, "seed")
    if os.path.islink(top):
        return {"": b"a link"}
    for directory, folders, files in os.walk(top):
        for name in folders + files:
            path = os.path.join(directory, name)
            inside = os.path.relpath(path, top).replace(os.sep, "/")
            if os.path.islink(path):
                found[inside] = b"a link"
            elif name in files:
                with open(path, "rb") as handle:
                    found[inside] = b"file " + handle.read()
    return found


def check_seed(root, base, report):
    """The starting data is never edited: every later check measures
    against it."""
    before, now = seed_files(base), seed_files(root)
    for name in sorted(set(before) | set(now)):
        if before.get(name) != now.get(name):
            report.fail("seed-changed", "seed/" + name,
                        "seed/ is the starting data and is never edited", name)


def check(root, base_faults=None, base=None):
    """Runs every rule. Returns (report, allowed), where `allowed` holds the
    failures the seed-faults list lets through. `base` is a copy of main."""
    base_list = None
    if base_faults is not None:
        base_list = fault_keys(catalogue.read_json(base_faults))
    elif base is not None:
        # A copy of main with no list had no known faults.
        path = os.path.join(base, FAULTS)
        base_list = set()
        if os.path.isfile(path) and not catalogue.outside(base, FAULTS):
            base_list = fault_keys(catalogue.read_json(path))
    report = Report()
    cat = catalogue.Catalogue(root)
    complete = False  # whether every rule could run
    if check_files(cat, report):
        started = check_ids(cat, report)
        check_tree(cat, report)
        blocking = ("unreadable", "reference", "loop", "id-repeated")
        if not any(f[0] in blocking for f in report.failures):
            rules.check_all(cat, report, started)
            lines.check(cat, report)
            complete = True
    rules.check_private(root, report)
    listed = set()
    path = os.path.join(root, FAULTS)
    if catalogue.outside(root, FAULTS):
        report.fail("unreadable", FAULTS, "is a link, or is in a folder that is one")
    elif os.path.exists(path) and not any(f[1] == FAULTS for f in report.failures):
        listed = fault_keys(catalogue.read_json(path))
    found = {(entry, rule, about) for rule, entry, about, _ in report.failures}
    allowed = [f for f in report.failures if (f[1], f[0], f[2]) in listed]
    report.failures = [f for f in report.failures if f not in allowed]
    for entry, rule, about in sorted(listed - found) if complete else []:
        report.fail("fault-stale", entry, f"listed in {FAULTS} for `{rule}`, and it no longer "
                    "breaks that rule; take it off the list", f"{rule} {about}".strip())
    if base_list is not None:
        for entry, rule, about in sorted(listed - base_list):
            report.fail("fault-added", entry, f"`{rule}` was added to {FAULTS}; nothing may be",
                        f"{rule} {about}".strip())
    if base is not None:
        check_seed(root, base, report)
    return report, allowed


def new_warnings(report, base):
    """The warnings the copy of main doesn't give under the same rules, or
    None when that copy can't be checked."""
    try:
        before, _ = check(base)
    except Exception:  # an older layout, or a broken main
        return None
    standing = set(before.warnings)
    return [warning for warning in report.warnings if warning not in standing]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--base")
    parser.add_argument("--base-faults")
    parser.add_argument("--write-faults", action="store_true")
    options = parser.parse_args()
    if options.write_faults:
        path = os.path.join(options.root, FAULTS)
        if os.path.exists(path):
            sys.exit(f"{FAULTS} exists; nothing may be added to it")
        report, _ = check(options.root)
        faults = sorted({(entry, rule, about) for rule, entry, about, _ in report.failures})
        catalogue.write_json(path, {"faults": [
            {"entry": e, "rule": r, **({"about": a} if a else {})} for e, r, a in faults]})
        print(f"wrote {len(faults)} faults to {FAULTS}")
        return
    report, allowed = check(options.root, options.base_faults, options.base)
    fresh = new_warnings(report, options.base) if options.base else None
    for rule, entry, message in report.warnings if fresh is None else fresh:
        print(f"warning {rule} {entry}: {message}")
    for rule, entry, _, message in report.failures:
        print(f"error {rule} {entry}: {message}")
    new = "" if fresh is None else f" ({len(fresh)} new, shown above)"
    print(f"{len(report.failures)} errors, {len(report.warnings)} warnings{new}, "
          f"{len(allowed)} known faults of the starting data")
    sys.exit(1 if report.failures else 0)


if __name__ == "__main__":
    main()
