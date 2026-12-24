#!/usr/bin/env python3
"""The change report (docs/ROADMAP.md, "The checks").

    python3 tools/report.py --base DIR                 compare this catalogue with DIR's
    python3 tools/report.py --base DIR --root DIR      compare another copy
    python3 tools/report.py --base DIR --approval      the `shrank` check

It builds both catalogues and says what a cook's line would lose or gain.
Each loosening needs the maintainer's approval. With --approval it reads
the pull request's labels from the PULL_REQUEST_LABELS variable, a JSON
list of names, and fails while a loosening is listed and no label is the
one the report asks for. Only someone who may write to the repository can
label a pull request. The label names a fingerprint of the list, so an
approval stops counting when the list changes.

Python 3 standard library only.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import catalogue  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANK = {None: 0, "may": 1, "contains": 2}
APPROVAL = "loosening approved "


class Built:
    """One build of the catalogue: what the app would be given."""

    def __init__(self, root):
        build.build(root)  # raises ValueError when it can't be built
        cat = catalogue.Catalogue(root)
        self.entries, self.left_out = build.built_entries(cat)
        self.by_id = {entry["id"]: entry for entry in self.entries}
        self.tree = catalogue.Tree(self.entries)
        self.classes = [
            {key: [i for i in value if i in self.by_id] if isinstance(value, list) else value
             for key, value in allergen.items()}
            for allergen in cat.classes()
        ]
        self.names = catalogue.Names(self.entries, self.tree)
        self.ingredients = {e["id"]: e for e in self.entries if e.get("kind") == "ingredient"}
        self.under = {}
        for entry in self.entries:
            for item in self.tree.lineage(entry["id"]):
                self.under.setdefault(item, set()).add(entry["id"])

    def holds(self, identifiers):
        """What a line that names these entries holds: a dict from each
        entry it is, contains, or may be to "contains" or "may", and the
        same for the allergen classes."""
        contents = {}
        for identifier in identifiers:
            certain, roots, possible = self.tree.contents(identifier)
            may = set(possible)
            for root in roots:
                may |= self.under.get(root, set())
            for item in may:
                contents.setdefault(item, "may")
            for item in certain:
                contents[item] = "contains"
        return contents, self.tree.allergens(self.classes, identifiers)


def lost(before, after):
    """What dropped a level or went away: {key: [level before, level now]}."""
    return {key: [level, after.get(key)] for key, level in sorted(before.items())
            if RANK[after.get(key)] < RANK[level]}


def top_only(dropped, tree):
    """Leave out an item when one of its ancestors is listed too."""
    return {key: value for key, value in dropped.items()
            if not any(up in dropped for up in tree.ancestors(key))}


def loosened(old, new, was, now):
    """What a reading held in the old build that it doesn't in the new.
    Contents are compared only for entries a filter can still name."""
    old_contents, old_allergens = old.holds(was)
    new_contents, new_allergens = new.holds(now)
    still = {key: level for key, level in old_contents.items() if key in new.by_id}
    found = {}
    allergens = lost(old_allergens, new_allergens)
    contents = top_only(lost(still, new_contents), old.tree)
    if allergens:
        found["allergens"] = allergens
    if contents:
        found["contents"] = contents
    return found


def weights(entry):
    found = {}
    for weight in entry.get("weights", []):
        try:
            found[(weight.get("unit"), weight.get("form"))] = Decimal(weight.get("grams"))
        except (InvalidOperation, TypeError, ValueError):
            continue
    return found


def compare(old, new):
    """The report as a dict of lists. `loosenings` is the list that needs
    the maintainer's approval."""
    report = {key: [] for key in (
        "loosenings", "added", "aliasesAdded", "aliasesRemoved", "moved", "retired",
        "leftOut", "grew", "readsDifferently", "noLongerRead", "weights")}
    for identifier, entry in new.by_id.items():
        before = old.by_id.get(identifier)
        if before is None:
            report["added"].append(identifier)
            continue
        gained = [n for n in catalogue.names(entry) if n not in catalogue.names(before)]
        dropped = [n for n in catalogue.names(before) if n not in catalogue.names(entry)]
        if gained:
            report["aliasesAdded"].append({"entry": identifier, "names": gained})
        if dropped:
            report["aliasesRemoved"].append({"entry": identifier, "names": dropped})
        if catalogue.parents(before) != catalogue.parents(entry):
            report["moved"].append({"entry": identifier, "from": catalogue.parents(before),
                                    "to": catalogue.parents(entry)})
        if entry.get("status") == "retired" and before.get("status") != "retired":
            report["retired"].append(identifier)
        then, now = weights(before), weights(entry)
        for key in sorted(set(then) & set(now), key=str):
            if then[key] and abs(now[key] - then[key]) / then[key] > Decimal("0.1"):
                report["weights"].append({"entry": identifier, "unit": key[0], "form": key[1],
                                          "from": str(then[key]), "to": str(now[key])})
        if identifier not in new.ingredients or identifier not in old.ingredients:
            continue
        less = loosened(old, new, [identifier], [identifier])
        if less:
            report["loosenings"].append({"what": "entry", "entry": identifier, **less})
        more = lost(new.holds([identifier])[1], old.holds([identifier])[1])
        if more:
            report["grew"].append({"entry": identifier, "allergens": {
                key: [now_level, then_level] for key, (now_level, then_level) in more.items()}})
    for identifier in old.by_id:
        if identifier not in new.by_id:
            report["leftOut"].append(identifier)
            if identifier in old.ingredients:
                # Its lines no longer read as it. A line that names it with
                # another word reads as that word alone.
                report["loosenings"].append({
                    "what": "left out", "entry": identifier,
                    "allergens": {key: [level, None] for key, level
                                  in sorted(old.holds([identifier])[1].items())}})
    spellings = {}
    for side in (old, new):
        for entry in side.ingredients.values():
            for name in catalogue.names(entry):
                spellings.setdefault(name, None)
    for name in spellings:
        was, now = old.names.find(name), new.names.find(name)
        if was == now or not was:
            continue  # a name the last build left unread held nothing there
        if not now:
            report["noLongerRead"].append({"name": name, "was": was})
            continue
        report["readsDifferently"].append({"name": name, "was": was, "now": now})
        less = loosened(old, new, was, now)
        if less:
            report["loosenings"].append({"what": "name", "name": name, "was": was, "now": now,
                                         **less})
    return report


def fingerprint(loosenings):
    if not loosenings:
        return None
    text = json.dumps(loosenings, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def approved(labels, mark):
    """True when one of the pull request's labels is the approval for this
    list. `labels` is the JSON text of a list of label names."""
    try:
        names = json.loads(labels or "[]")
    except ValueError:
        return False
    if not isinstance(names, list):
        return False
    wanted = APPROVAL + mark
    return any(isinstance(name, str) and " ".join(name.lower().split()) == wanted
               for name in names)


def levels(dropped, most=6):
    """The list in words. A long one is cut for reading; the fingerprint
    still covers every item."""
    parts = []
    for key, (before, after) in dropped.items():
        verb = "contains" if before == "contains" else "may contain"
        parts.append(f"{verb} {key}" + (", now only may" if after else ""))
    if len(parts) > most:
        parts = parts[:most] + [f"and {len(parts) - most} more (see the JSON report)"]
    return "; ".join(parts)


def markdown(report):
    mark = fingerprint(report["loosenings"])
    lines = ["# Change report", ""]
    if mark:
        lines += [f"**{len(report['loosenings'])} loosenings need the maintainer's approval.** "
                  "To approve them, the maintainer adds this label to the pull request:",
                  "", f"    {APPROVAL}{mark}", ""]
        for item in report["loosenings"]:
            if item["what"] == "left out":
                held = levels(item["allergens"]) or "no allergen"
                lines.append(f"- `{item['entry']}` leaves the build, so its lines no longer "
                             f"read as it. It held: {held}.")
                continue
            if item["what"] == "entry":
                head = f"`{item['entry']}` no longer"
            else:
                head = (f"“{item['name']}” read as {', '.join(item['was'])} and now reads as "
                        f"{', '.join(item['now'])}, which no longer")
            parts = [levels(item[key]) for key in ("allergens", "contents") if key in item]
            lines.append(f"- {head}: {'; '.join(parts)}.")
    else:
        lines.append("No loosening: no ingredient and no name holds less than it did.")
    sections = [
        ("Entries added", report["added"], lambda i: f"`{i}`"),
        ("Names added", report["aliasesAdded"],
         lambda i: f"`{i['entry']}`: {', '.join(i['names'])}"),
        ("Names removed", report["aliasesRemoved"],
         lambda i: f"`{i['entry']}`: {', '.join(i['names'])}"),
        ("Entries moved", report["moved"],
         lambda i: f"`{i['entry']}`: from {', '.join(i['from']) or 'the top'} to "
                   f"{', '.join(i['to']) or 'the top'}"),
        ("Entries retired", report["retired"], lambda i: f"`{i}`"),
        ("Entries left out of the build", report["leftOut"], lambda i: f"`{i}`"),
        ("Allergens that grew", report["grew"],
         lambda i: f"`{i['entry']}`: " + "; ".join(
             f"{key} is now {now}" + (f", was {then}" if then else "")
             for key, (now, then) in i["allergens"].items())),
        ("Names that read differently", report["readsDifferently"],
         lambda i: f"“{i['name']}”: was {', '.join(i['was'])}, now {', '.join(i['now'])}"),
        ("Names no longer read", report["noLongerRead"],
         lambda i: f"“{i['name']}”: was {', '.join(i['was'])}"),
        ("Weights changed by more than 10%", report["weights"],
         lambda i: f"`{i['entry']}`, 1 {i['unit']}" + (f", {i['form']}" if i["form"] else "")
                   + f": {i['from']} g to {i['to']} g"),
    ]
    for title, items, show in sections:
        if items:
            lines += ["", f"## {title} ({len(items)})", ""]
            lines += [f"- {show(item)}" for item in items]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--base", required=True, help="a copy of the last catalogue on main")
    parser.add_argument("--json", help="also write the report here as JSON")
    parser.add_argument("--approval", action="store_true",
                        help="fail while a loosening lacks the maintainer's approval")
    options = parser.parse_args()
    try:
        old, new = Built(options.base), Built(options.root)
    except ValueError as error:
        sys.exit(f"not compared: {error}")
    report = compare(old, new)
    print(markdown(report), end="")
    if options.json:
        catalogue.write_json(options.json, report)
    mark = fingerprint(report["loosenings"])
    if options.approval and mark:
        if approved(os.environ.get("PULL_REQUEST_LABELS", ""), mark):
            print(f"\nThe pull request carries the label that approves {mark}.")
        else:
            sys.exit(f"\nshrank: {len(report['loosenings'])} loosenings wait for the "
                     f"maintainer's approval (the label `{APPROVAL}{mark}`)")


if __name__ == "__main__":
    main()
