#!/usr/bin/env python3
"""The change report (docs/ROADMAP.md, "The checks").

    python3 tools/report.py --base DIR                 compare this catalogue with DIR's
    python3 tools/report.py --base DIR --root DIR      compare another copy
    python3 tools/report.py --base DIR --approval      the `shrank` check

It builds both catalogues and says what a cook's line would lose or gain.
Each loosening needs the maintainer's approval. With --approval it reads
the pull request's labels from the PULL_REQUEST_LABELS variable, a JSON
list of names, and fails while a loosening is listed and no label is the
one the report asks for. Labelling a pull request takes triage access to
the repository or more. The label names a fingerprint of the list, so an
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
import lines  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANK = {None: 0, "may": 1, "contains": 2}
APPROVAL = "loosening approved "
ROUNDS = 6    # how many names deep a chain of overlapping names is followed
LONGEST = 16  # words in the longest line that is tried


class Built:
    """One build of the catalogue: what the app would be given."""

    def __init__(self, root):
        build.build(root)  # raises ValueError when it can't be built
        self.root = root
        cat = catalogue.Catalogue(root)
        self.entries, self.left_out = build.built_entries(cat)
        self.by_id = {entry["id"]: entry for entry in self.entries}
        self.tree = catalogue.Tree(self.entries)
        self.classes = [
            {key: [i for i in value if i in self.by_id] if isinstance(value, list) else value
             for key, value in allergen.items()}
            for allergen in cat.classes()
        ]
        self.class_names = {c["id"]: c.get("name") for c in self.classes}
        self.names = catalogue.Names(self.entries, self.tree)
        self.ingredients = {e["id"]: e for e in self.entries if e.get("kind") == "ingredient"}
        self.under = descendants(self.entries, self.tree)
        self.swaps = {}
        for swap in cat.swaps():
            key, extra = (swap.get("need"), swap.get("use")), catalogue.strings(swap, "with")
            if all(item in self.by_id for item in [*key, *extra]):
                if key in self.swaps:
                    raise ValueError(f"the swap of {key[1]} for {key[0]} is listed twice")
                self.swaps[key] = extra
        # The source, with the entries the build leaves out: what an entry
        # said before it came back into the build.
        self.source = {entry["id"]: entry for entry in cat.entries}
        self.source_tree = catalogue.Tree(cat.entries)
        self.source_classes = cat.classes()
        self.source_under = descendants(cat.entries, self.source_tree)

    def holds(self, identifiers):
        """What a line that names these entries holds: a dict from each
        entry it is, contains, or may be to "contains" or "may", and the
        same for the allergen classes."""
        return held(self.tree, self.classes, self.under, identifiers)

    def source_holds(self, identifiers):
        return held(self.source_tree, self.source_classes, self.source_under, identifiers)

    def spellings(self):
        """Every name of every ingredient, with its folded words."""
        found = {}
        for entry in self.ingredients.values():
            for name in catalogue.names(entry):
                key = tuple(catalogue.words(name))
                if key:
                    found.setdefault(name, key)
        return found


def descendants(entries, tree):
    under = {}
    for entry in entries:
        for item in tree.lineage(entry["id"]):
            under.setdefault(item, set()).add(entry["id"])
    return under


def held(tree, classes, under, identifiers):
    contents = {}
    for identifier in identifiers:
        certain, roots, possible = tree.contents(identifier)
        may = set(possible)
        for root in roots:
            may |= under.get(root, set())
        for item in may:
            contents.setdefault(item, "may")
        for item in certain:
            contents[item] = "contains"
    return contents, tree.allergens(classes, identifiers)


def lost(before, after):
    """What dropped a level or went away: {key: [level before, level now]}."""
    return {key: [level, after.get(key)] for key, level in sorted(before.items())
            if RANK[after.get(key)] < RANK[level]}


def worth_showing(dropped, tree):
    """The items to print. One is left out when an ancestor's loss says as
    much: the ancestor was held at least as firmly and is held no more
    firmly now. The fingerprint covers every item all the same."""
    def told(key, up):
        return (up in dropped and RANK[dropped[up][0]] >= RANK[dropped[key][0]]
                and RANK[dropped[up][1]] <= RANK[dropped[key][1]])
    return [key for key in dropped if not any(told(key, up) for up in tree.ancestors(key))]


def loosened(before, after, tree, exists):
    """What a reading held before that it doesn't now, given (contents,
    allergens) for each. `tree` is the tree of the reading before. Contents
    are compared only for the entries in `exists`: the ones a filter can
    still name."""
    still = {key: level for key, level in before[0].items() if key in exists}
    found = {}
    allergens = lost(before[1], after[1])
    contents = lost(still, after[0])
    if allergens:
        found["allergens"] = allergens
    if contents:
        found["contents"] = contents
        found["shown"] = worth_showing(contents, tree)
    return found


def narrowed(less, was, now, old, new):
    """True when a reading only became more exact, which the reviewer reads
    and the maintainer needn't approve (docs/ROADMAP.md, rule 3). It lost
    no allergen and nothing it certainly was or held. Every entry it reads
    as now sits under one it read as before. And each thing it lost is
    another entry under those, which the broader reading might have been:
    "egg bread" as brioche no longer may be a bagel. What an entry lists
    in `mayContain` is never such a thing, wherever it sits."""
    if "allergens" in less or not now:
        return False
    under = set().union(*(old.under.get(identifier, set()) for identifier in was))
    under -= set().union(*(old.tree.contents(identifier)[2] for identifier in was))
    return (all(any(identifier in new.tree.lineage(item) for identifier in was) for item in now)
            and all(before == "may" and key in under  # lost from "may" is lost outright
                    for key, (before, _) in less.get("contents", {}).items()))


def weights(entry):
    found = {}
    for weight in entry.get("weights", []):
        try:
            found[(weight.get("unit"), weight.get("form"))] = Decimal(weight.get("grams"))
        except (InvalidOperation, TypeError, ValueError):
            continue
    return found


def joined_lines(lines, names):
    """Each line joined with each name that overlaps it at either end:
    ("sweet", "soy") and ("soy", "sauce") meet in ("sweet", "soy",
    "sauce"). All of them are tuples of folded words."""
    by_first, by_last = {}, {}
    for key in names:
        by_first.setdefault(key[0], set()).add(key)
        by_last.setdefault(key[-1], set()).add(key)
    joined = set()
    for line in lines:
        for size in range(1, len(line)):
            for other in by_first.get(line[-size], ()):  # the line, then the name
                if size < len(other) and other[:size] == line[-size:]:
                    joined.add(line + other[size:])
            for other in by_last.get(line[size - 1], ()):  # the name, then the line
                if size < len(other) and other[-size:] == line[:size]:
                    joined.add(other + line[size:])
    return joined


def changed_lines(old, new):
    """Lines, longer than any one name, that the two builds read
    differently: [(text, IDs before, IDs now)].

    A name is never alone in a recipe. When a name is added or removed, a
    line that holds it beside another name can be cut up differently:
    with "sweet soy" added, "sweet soy sauce" stops reading as soy sauce.
    The word that is left can then meet the next name, so every line that
    changed is joined again with the names that overlap it, until nothing
    new changes."""
    names = set(old.spellings().values()) | set(new.spellings().values())

    def differs(line):
        before, after = old.names.read_words(line), new.names.read_words(line)
        if before == after:
            return None
        return " ".join(line), [i for _, _, i in before], [i for _, _, i in after]

    frontier = {key for key in names if differs(key)}
    seen, found = set(names), []
    for _ in range(ROUNDS):
        lines = {line for line in joined_lines(frontier, names) - seen if len(line) <= LONGEST}
        seen |= lines
        frontier = set()
        for line in sorted(lines):
            change = differs(line)
            if change:
                frontier.add(line)
                found.append(change)
        if not frontier:
            break
    return found


def app_readings(old, new):
    """Test lines that the app itself reads as less than it did, by the
    readings each side records (tests/lines/readings.tsv). The app reads
    some lines in ways the tools don't copy, so the tools' own reading of
    a line can stay as it was while the app's loses an allergen. Each is a
    loosening. Nothing is compared while the old side has no such file.
    One that is there and can't be read, or that lacks a test line of its
    own side, stops the report: there is nothing sound to compare with."""
    before, after = lines.recorded(old.root), lines.recorded(new.root)
    if before is None:
        if os.path.lexists(os.path.join(old.root, lines.READINGS)):
            raise ValueError(f"{lines.READINGS} on main can't be read as tools/reader.py "
                             "writes it")
        return []
    for name, found in lines.read(old.root)[0].items():
        for line in found:
            if (name, line.text) not in before:
                raise ValueError(f"{lines.READINGS} on main records no reading of the test "
                                 f"line “{line.text}”")
    if after is None:
        return [{"what": "app readings", "gone": True}]
    still = {(name, line.text) for name, found in lines.read(new.root)[0].items()
             for line in found}
    found = []
    for key, (was, had) in before.items():
        if key not in after:
            if key in still:  # a line that is gone is listed as a weaker test
                found.append({"what": "app readings", "name": key[1]})
            continue
        now, has = after[key]
        then = old.holds([i for i in was if i in old.by_id])[0]
        today = new.holds([i for i in now if i in new.by_id])[0]
        less = loosened((then, had), (today, has), old.tree, new.by_id)
        if less:
            found.append({"what": "app line", "name": key[1], "was": was, "now": now, **less})
    return found


def compare(old, new):
    """The report as a dict of lists. `loosenings` is the list that needs
    the maintainer's approval."""
    report = {key: [] for key in (
        "loosenings", "added", "aliasesAdded", "aliasesRemoved", "moved", "retired",
        "leftOut", "grew", "readsDifferently", "noLongerRead", "weights", "swaps", "swapsRemoved",
        "preparationWords", "narrowed")}
    loose = report["loosenings"]
    for identifier, entry in new.by_id.items():
        before = old.by_id.get(identifier)
        if before is None:
            report["added"].append(identifier)
            if identifier in old.source and identifier in new.ingredients:
                # Back in the build: compare with what it said when it left.
                less = loosened(old.source_holds([identifier]), new.holds([identifier]),
                                old.source_tree, new.by_id)
                if less:
                    loose.append({"what": "returned", "entry": identifier, **less})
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
        then, now = weights(before), weights(entry)
        for key in sorted(set(then) & set(now), key=str):
            if then[key] and abs(now[key] - then[key]) / then[key] > Decimal("0.1"):
                report["weights"].append({"entry": identifier, "unit": key[0], "form": key[1],
                                          "from": str(then[key]), "to": str(now[key])})
        if identifier not in new.ingredients or identifier not in old.ingredients:
            continue
        less = loosened(old.holds([identifier]), new.holds([identifier]), old.tree, new.by_id)
        if less:
            loose.append({"what": "entry", "entry": identifier, **less})
        more = lost(new.holds([identifier])[1], old.holds([identifier])[1])
        if more:
            report["grew"].append({"entry": identifier, "allergens": {
                key: [now_level, then_level] for key, (now_level, then_level) in more.items()}})
        if before.get("status") == "retired" and entry.get("status") != "retired":
            # Its lines read as what replaced it, and read as it again.
            then = old.holds([before["replacedBy"]] if before.get("replacedBy") in old.by_id
                             else [])
            less = loosened(then, new.holds([identifier]), old.tree, new.by_id)
            if less:
                loose.append({"what": "back in use", "entry": identifier, **less})
        if entry.get("status") == "retired":
            # Its lines are to read as what replaces it.
            fresh = before.get("status") != "retired"
            instead = [entry["replacedBy"]] if entry.get("replacedBy") in new.by_id else []
            if fresh:
                report["retired"].append(identifier)
                then = old.holds([identifier])
            elif before.get("replacedBy") != entry.get("replacedBy"):
                then = old.holds([before["replacedBy"]] if before.get("replacedBy") in old.by_id
                                 else [])
            else:
                continue
            less = loosened(then, new.holds(instead), old.tree, new.by_id)
            if less:
                loose.append({"what": "retired", "entry": identifier, "now": instead, **less})
    for identifier in old.by_id:
        if identifier not in new.by_id:
            report["leftOut"].append(identifier)
            if identifier in old.ingredients:
                # Its lines no longer read as it. A line that names it with
                # another word reads as that word alone.
                less = loosened(old.holds([identifier]), ({}, {}), old.tree, old.by_id)
                loose.append({"what": "left out", "entry": identifier, **less})
    for identifier in old.source:
        if identifier in new.source and not (identifier in old.by_id or identifier in new.by_id):
            # Out of the build on both sides: what it says now is what it
            # will hold when it comes back.
            less = loosened(old.source_holds([identifier]), new.source_holds([identifier]),
                            old.source_tree, new.source)
            if less:
                loose.append({"what": "out of the build", "entry": identifier, **less})
    readings = []
    for name, key in {**old.spellings(), **new.spellings()}.items():
        # As written, and as its words alone, without its marks.
        as_written = (name, old.names.find(name), new.names.find(name))
        as_words = (" ".join(key), [i for _, _, i in old.names.read_words(key)],
                    [i for _, _, i in new.names.read_words(key)])
        both = [as_written] if as_words[1:] == as_written[1:] else [as_written, as_words]
        for text, was, now in both:
            if was != now and was:  # a name the last build left unread held nothing there
                readings.append(("name", text, was, now))
    readings += [("line", *change) for change in changed_lines(old, new) if change[1]]
    # The test lines of both sides, so that taking one out hides nothing.
    told = {text for _, text, _, _ in readings}
    for text in dict.fromkeys(lines.texts(old.root) + lines.texts(new.root)):
        was, now = old.names.find(text), new.names.find(text)
        if was != now and was and text not in told:
            readings.append(("line", text, was, now))
    for what, text, was, now in readings:
        if not now:
            # A line that holds it beside another word reads as that word alone.
            report["noLongerRead"].append({"name": text, "was": was})
            if all(identifier not in new.by_id for identifier in was):
                continue  # listed above, with the entry that left the build
            less = loosened(old.holds(was), ({}, {}), old.tree, old.by_id)
            loose.append({"what": "name gone", "name": text, "was": was, **less})
            continue
        if what == "name":
            report["readsDifferently"].append({"name": text, "was": was, "now": now})
        less = loosened(old.holds(was), new.holds(now), old.tree, new.by_id)
        if less:
            item = {"what": what, "name": text, "was": was, "now": now, **less}
            (report["narrowed"] if narrowed(less, was, now, old, new) else loose).append(item)
    # The tests are the net under all of this, so a weaker test is a
    # loosening too.
    loose += [{"what": "test line", **change} for change in lines.weakened(old.root, new.root)]
    for item in app_readings(old, new):
        exact = item["what"] == "app line" and narrowed(item, item["was"], item["now"], old, new)
        (report["narrowed"] if exact else loose).append(item)
    report["preparationWords"] = sorted(lines.preparation_words(new.root)[0]
                                        - lines.preparation_words(old.root)[0])
    for key, extra in old.swaps.items():
        if key not in new.swaps:
            report["swapsRemoved"].append({"need": key[0], "use": key[1]})
        elif new.swaps[key] != extra:
            less = lost(old.holds([key[1], *extra])[1], new.holds([key[1], *new.swaps[key]])[1])
            report["swaps"].append({"need": key[0], "use": key[1], "with": new.swaps[key]})
            if less:
                loose.append({"what": "swap", "need": key[0], "use": key[1], "allergens": less})
    for identifier, name in old.class_names.items():
        if new.class_names.get(identifier) != name:
            # The app shows this name with the warning.
            loose.append({"what": "class", "class": identifier, "from": name,
                          "to": new.class_names.get(identifier)})
    return report


def fingerprint(loosenings):
    if not loosenings:
        return None
    text = json.dumps(loosenings, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:30]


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


def levels(dropped, shown=None, most=6):
    """The list in words. A long one is cut for reading; the fingerprint
    still covers every item."""
    parts = []
    for key in dropped if shown is None else shown:
        before, after = dropped[key]
        if after:
            parts.append(f"{key} for certain (it still may)")
        else:
            parts.append(key if before == "contains" else f"maybe {key}")
    if len(parts) > most:
        parts = parts[:most] + [f"and {len(parts) - most} more"]
    return "; ".join(parts)


def sentence(item, whole=False):
    """One loosening in words. `whole` prints every lost item: the
    reviewer's list has no fingerprint behind it, so nothing is cut."""
    what = item["what"]
    if what == "class":
        return (f"the class `{item['class']}` was shown as “{item['from']}” and is now "
                + (f"“{item['to']}”" if item["to"] else "gone"))
    if what == "test line":
        if item.get("gone"):
            return f"the test line “{item['name']}” is gone"
        return (f"the test line “{item['name']}” no longer expects "
                + "; ".join(f"{column}: {', '.join(items)}"
                            for column, items in item["expects"].items()))
    if what == "app readings":
        if item.get("gone"):
            return ("the app's recorded readings of the test lines, tests/lines/readings.tsv, "
                    "are gone or can't be read")
        return f"the test line “{item['name']}” has no recorded reading by the app any more"
    parts = []
    if "allergens" in item:
        parts.append("allergens: " + levels(item["allergens"]))
    if "contents" in item:
        parts.append("contents: " + (levels(item["contents"], most=len(item["contents"]))
                                     if whole else levels(item["contents"], item["shown"])))
    loss = "; ".join(parts) or "nothing but itself"
    if what == "swap":
        return (f"the swap of `{item['use']}` for `{item['need']}` lists less to use with "
                f"it, and no longer adds {loss}")
    if what == "left out":
        return (f"`{item['entry']}` leaves the build, so its lines no longer read as it. "
                f"It held {loss}")
    if what == "name gone":
        return (f"“{item['name']}” read as {', '.join(item['was'])} and now reads as nothing, "
                f"so a line with another word in it reads as that word alone. It held {loss}")
    if what == "back in use":
        return (f"`{item['entry']}` is no longer retired, and doesn't hold what its "
                f"replacement held: {loss}")
    if what == "out of the build":
        return (f"`{item['entry']}` is out of the build, and its entry no longer says it "
                f"holds {loss}")
    if what == "returned":
        return f"`{item['entry']}` is back in the build and no longer holds {loss}"
    if what == "retired":
        return (f"`{item['entry']}` is retired in favor of "
                f"{', '.join(item['now']) or 'nothing'}, which doesn't hold {loss}")
    if what == "entry":
        return f"`{item['entry']}` no longer holds {loss}"
    if what == "app line":
        return (f"the app read the test line “{item['name']}” as "
                f"{', '.join(item['was']) or 'nothing'} and now reads it as "
                f"{', '.join(item['now']) or 'nothing'}, which doesn't hold {loss}")
    kind = "the line " if what == "line" else ""
    return (f"{kind}“{item['name']}” read as {', '.join(item['was'])} and now reads as "
            f"{', '.join(item['now'])}, which doesn't hold {loss}")


def plain(value):
    """The report's own data with nothing in it that Markdown or HTML would
    act on: a name is text someone else wrote."""
    if isinstance(value, dict):
        return {plain(key): plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [plain(item) for item in value]
    if isinstance(value, str):
        value = "".join(char if char.isprintable() else " " for char in value)
        for char, safe in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("`", "'"),
                           ("[", "&#91;"), ("]", "&#93;"), ("*", "&#42;"), ("_", "&#95;"),
                           ("|", "&#124;"), ("\\", "&#92;")):
            value = value.replace(char, safe)
    return value


def markdown(report):
    mark = fingerprint(report["loosenings"])
    report = plain(report)
    lines = ["# Change report", ""]
    if mark:
        lines += [f"**{len(report['loosenings'])} loosenings need the maintainer's approval.** "
                  "To approve them, the maintainer adds this label to the pull request:",
                  "", f"    {APPROVAL}{mark}", ""]
        warnings = [i for i in report["loosenings"] if "allergens" in i or i["what"] == "class"]
        tests = [i for i in report["loosenings"] if i["what"] == "test line"]
        records = [i for i in report["loosenings"] if i["what"] == "app readings"]
        others = [i for i in report["loosenings"]
                  if i not in warnings and i not in tests and i not in records]
        for title, items in (("Allergen warnings lost", warnings),
                             ("Other contents lost, or a reading narrowed", others),
                             ("Test lines removed, or expecting less", tests),
                             ("Test lines with no recorded reading by the app", records)):
            if items:
                lines += [f"## {title} ({len(items)})", ""]
                lines += [f"- {sentence(item)}." for item in items] + [""]
        del lines[-1]
    elif report["narrowed"]:
        count = len(report["narrowed"])
        lines.append("No loosening needs the maintainer's approval. "
                     + ("**1 reading became more exact**, and it is"
                        if count == 1 else f"**{count} readings became more exact**, and they are")
                     + " listed below for the reviewer to read.")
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
        ("Readings narrowed inside one parent, for the reviewer", report["narrowed"],
         lambda i: sentence(i, whole=True) + "."),
        ("Preparation words added", report["preparationWords"], lambda i: f"“{i}”"),
        ("Substitutions whose `with` changed", report["swaps"],
         lambda i: f"`{i['use']}` for `{i['need']}`: with {', '.join(i['with']) or 'nothing'}"),
        ("Substitutions removed", report["swapsRemoved"],
         lambda i: f"`{i['use']}` for `{i['need']}`"),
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
        report = compare(old, new)
    except ValueError as error:
        sys.exit(f"not compared: {error}")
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
