#!/usr/bin/env python3
"""Scans the label data for foods sold under an entry's name: by itself,
with one more word after it, or with the one word before it. It lists each
one that the app reads as an entry, in full or with a word left over, and
that warns of less than the labels show.

    python3 tools/scan.py --data FOLDER --program DIR
                          [--file meat/meat.json ...] [--entry ID ...]
                          [--least 3] [--json FILE]

A cook writes what a label says. The app skips words for a shape or a cut,
such as "strips", "skins", and "bits", so "chicken strips" reads in full as
chicken and warns of nothing, though most packs sold under that name are
breaded. A line read in full looks checked. No check on a pull request can
see this, since the label data isn't in the repository, so the writer runs
the scan before a batch and gives each line it lists an entry, a name, or a
reason. A word the app doesn't know hides as much: "turkey gravy" reads as
turkey with "gravy" left over and warns of nothing, though most gravies
declare wheat. Those lines are printed in a group of their own.

For each name of each entry asked for, the scan takes the labels whose
description, up to its first comma, ends with the name or with the name
and one more word, once a size, a number, or a plain word at the end is
passed over. The word before a name at the end makes a phrase too, under
that name: "pimento cheese" is no cheese and "cookie butter" is no butter,
and among all the labels that end in "cheese" or "butter" theirs are too
few to show. "Sauce", "seasoning", and "paste" are plain words to a survey
and are kept here, since each makes another food of the name before it:
"steak seasoning" is no steak. A label whose words join the name to another food isn't
counted: "cheese food with bacon bits", or "chicken & rice". A flavor may
stand before a name with a word after it, as in "hot & spicy fried pork
skins". Before a name alone, more than one word that says something often
makes another food of it, as in "thin crust pizza pepperoni", so those
labels are judged apart, and what they add is printed in a group of its
own: a line the others don't bring up, or a class the others don't show.
Where two names end at the same word, a label counts under the longer. A phrase with
at least `--least` labels is read by the app's reader. The scan lists it when the app reads
it as at least one entry and gives no warning of a class that at least one
label in twenty declares, from at least two makers. A line the app reads
as nothing isn't listed: the app tells the cook that it couldn't read it.

It is a search for leads, not a survey: it uses no store category, it
lets flavored packs in, and a phrase can be a dish as well as an
ingredient. A listed line that needs no
entry gets a reason in tests/scan-lines.json, {"lines": [{"line": ...,
"reason": ...}]}, and is printed apart from the rest. Run with no --file
and no --entry, the scan also names each listed line it no longer finds.
"""

import argparse
import collections
import json
import os
import re
import sys
import tempfile

import build
import catalogue
import reader
import survey
from labels import declared

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REASONS = "tests/scan-lines.json"
LEAST = 3                     # labels a phrase needs before it is read
SHARE = 0.05                  # of a phrase's labels that declare a class
MAKERS = 2                    # makers among them
SHOWN = 12                    # labels --behind prints for one class of one line
# The words of a description as tools/survey.py splits them, and the marks
# that join two foods.
TOKEN = re.compile(r"[a-z0-9]+(?:'[a-z]+)?|[&+/]")
MARKS = {"&", "+", "/"}
JOINS = MARKS | {"and", "or", "n", "plus"}
BESIDE = {"with", "w", "in", "on", "over", "for"}
BEFORE = 1                    # words that say something, before a name alone
# Plain words to a survey that make another food of the name before them.
KEPT = {"sauce", "seasoning", "paste"}
# Words that join a food to its sauce: "shrimp with sauce" is no shrimp sauce.
BETWEEN = JOINS | BESIDE | {"of", "the", "a", "an"}


class Refused(Exception):
    """The data or the list of reasons can't be read."""


def fold(text):
    """The words of a name or a description as the app compares them:
    lowercase, no accents, a hyphen as a space, simple plurals removed."""
    return tuple(catalogue.singular(word) for word in survey.words(text))


def names_of(entries):
    """{folded name: [entry ID]} for every name of every ingredient."""
    found = collections.defaultdict(list)
    for entry in entries:
        if entry.get("kind") != "ingredient" or entry.get("status") == "retired":
            continue
        for name in catalogue.names(entry):
            if fold(name) and entry["id"] not in found[fold(name)]:
                found[fold(name)].append(entry["id"])
    return dict(found)


def joined(tokens, start):
    """Whether the words from `start` on are another food's addition or two
    foods. A joining word stands right before them or among them, or a word
    that sets one food beside another stands anywhere before them: "cheese
    food with bacon bits" isn't sold as bacon bits, and "chicken & rice"
    isn't chicken rice. "Hot & spicy fried pork skins" is pork skins."""
    return (any(token in JOINS for token in tokens[max(start - 1, 0):])
            or any(token in BESIDE for token in tokens[:start]))


def crowded(tokens, start):
    """Whether more than `BEFORE` words that say something stand before
    `start`. Before a name alone they often make another food of it, as in
    "thin crust pizza pepperoni", and sometimes only say how it is sold, as
    in "uncooked breaded chicken tenderloins"."""
    others = [token for token in tokens[:start] if token not in MARKS | JOINS
              and token not in survey.PLAIN and not token[0].isdigit()]
    return len(others) > BEFORE


def says_something(word):
    """Whether a word before a name may make another food of it: not a
    joining word, a word that sets one food beside another, a size, a
    number, or a plain descriptor."""
    return (word not in MARKS | JOINS | BETWEEN and word not in survey.PLAIN
            and catalogue.singular(word) not in survey.PLAIN and not word[0].isdigit())


def kept(word):
    return word in KEPT or catalogue.singular(word) in KEPT


def plain(word, keep=False):
    """Whether a word at the end of a label's name says nothing. With
    `keep`, "sauce", "seasoning", and "paste" say something."""
    if keep and kept(word):
        return False
    return (word in survey.PLAIN or catalogue.singular(word) in survey.PLAIN
            or word[0].isdigit())


def phrases_in(description, wanted, every):
    """The phrases a label is sold under: [(folded phrase, the words as
    written, whether it is crowded)]. A phrase is a wanted name at the end
    of the part before the first comma, or a wanted name and one more word
    there when the two together aren't a name of any entry, or a wanted
    name at the end and the one word before it, on the same terms. Where two names
    end at the same word, the longer one is the label's. A name of two or
    more words gives way to a name with a word after it that takes in more
    words; a one-word name always counts. A size, a
    number, or a plain descriptor at the end is passed over first, so
    "chicken strips original 12 oz" ends with "chicken strips". What may
    stand before a phrase is in joined() and crowded().

    "Sauce", "seasoning", and "paste" at the end are kept as the word after
    a name, with any plain words between passed over, so "steak spice
    seasoning" is "steak seasoning". When that gives no phrase for any
    name, the word is passed over as any plain word is, so "shrimp with
    sauce" is still shrimp and no label goes uncounted for the word."""
    held = {}
    for phrase, written, crowd, _ in named_phrases(description, wanted, every):
        held.setdefault(phrase, (phrase, written, crowd))
    return list(held.values())


def named_phrases(description, wanted, every):
    """The phrases of phrases_in(), each with the wanted name it was found
    under. A phrase that starts with one name and ends with another comes
    once for each that is wanted: "pork bacon" is pork's and bacon's."""
    tokens = TOKEN.findall(catalogue.fold(description.split(",")[0]).replace("\u2019", "'"))
    # Whether the word gives a phrase is decided over every name, so that
    # a run for one entry counts a label as a run for all of them does:
    # "tomato sauce" isn't tomato, whether or not tomato sauce was asked for.
    found = _phrases(tokens, every, True) or _phrases(tokens, every, False)
    return [one for one in found if one[3] in wanted]


def _phrases(tokens, every, keep):
    """The phrases of phrases_in() for every name, each with its name."""
    at = [number for number, token in enumerate(tokens) if token not in MARKS]
    while at and plain(tokens[at[-1]], keep):
        at.pop()
    if not at:
        return []
    if keep and kept(tokens[at[-1]]):
        last = at.pop()
        while at and plain(tokens[at[-1]]) and tokens[at[-1]] not in BETWEEN:
            at.pop()
        at.append(last)
    tokens = tokens[:at[-1] + 1]
    written = [tokens[number] for number in at]
    folded = [catalogue.singular(word) for word in written]
    found = []
    longest = max((len(name) for name in every), default=0)

    def longest_name(after):
        """The longest name of any entry that ends the words, `after`
        words from the end, and isn't joined to another food. A label that
        ends in "chicken sausage" is sold as that, not as sausage, and
        "boneless & skinless chicken thighs" is still chicken thighs."""
        words = folded[:len(folded) - after]
        for length in range(min(longest, len(words)), 0, -1):
            if (tuple(words[-length:]) in every
                    and not joined(tokens, at[-length - after])):
                return tuple(words[-length:])
        return None
    name, before = longest_name(0), longest_name(1)
    if before and tuple(folded[-len(before) - 1:]) not in every:
        if name and len(name) > 1 and len(before) + 1 > len(name):
            name = None         # "turkey bacon bits" is turkey bacon, not bacon bits
        found.append((tuple(folded[-len(before) - 1:]),
                      " ".join(written[-len(before) - 1:]), False, before))
    if name:
        found.append((name, " ".join(written[-len(name):]), crowded(tokens, at[-len(name)]),
                      name))
        if (len(written) > len(name) and says_something(written[-len(name) - 1])
                and not joined(tokens, at[-len(name) - 1])):
            # The word before a name makes a phrase of its own, under the
            # name: "pimento cheese" is no cheese, and "cookie butter" is no
            # butter. Where the word is a name itself, the phrase is already
            # the word's, and it is the name's as well, so that a run for
            # butter alone still reads "cookie butter".
            phrase = tuple(folded[-len(name) - 1:])
            if phrase not in every:
                same = [crowd for other, _, crowd, _ in found if other == phrase]
                crowd = same[0] if same else crowded(tokens, at[-len(name) - 1])
                found.append((phrase, " ".join(written[-len(name) - 1:]), crowd, name))
    return found


def labels_of(folder, wanted, every):
    """{folded phrase: [label]}: one current US label per barcode, the
    newest, as tools/survey.py takes them, for each phrase the label is
    sold under, and {folded phrase: [name]}: the wanted names the phrase
    was found under. Each label carries the words it was found under.

    A phrase is kept when any of its labels gives it a wanted name, and
    then every label of the phrase counts, so that a run for one entry
    counts as a run for all of them does: "goat milk cheese" is cheese's
    label for "milk cheese", and a run for milk alone still counts it."""
    candidates, maybe = {}, set()
    for row in survey.read_rows(folder, "food.csv"):
        held = named_phrases(row["description"], every, every)
        if held:
            candidates[row["fdc_id"]] = (row["description"], held)
            maybe |= {phrase for phrase, _, _, name in held if name in wanted}
    for number in list(candidates):
        description, held = candidates[number]
        held = [one for one in held if one[0] in maybe]
        if held:
            candidates[number] = (description, held)
        else:
            del candidates[number]
    found = collections.defaultdict(dict)
    under = collections.defaultdict(set)
    for row in survey.read_rows(folder, "branded_food.csv"):
        if row["fdc_id"] not in candidates:
            continue
        # The same test of a label as survey.labels_for makes.
        date = survey.current(row)
        if date is None:
            continue
        description, held = candidates[row["fdc_id"]]
        seen = set()
        for phrase, written, crowd, name in held:
            under[phrase].add(name)
            if phrase in seen:
                continue        # the same phrase under a second name
            seen.add(phrase)
            key = row.get("gtin_upc", "").lstrip("0") or row["fdc_id"]
            old = found[phrase].get(key)
            if old is None or (date, int(row["fdc_id"])) > (old["date"], old["record"]):
                found[phrase][key] = {
                    "record": int(row["fdc_id"]), "date": date, "written": written,
                    "crowded": crowd,
                    "maker": (survey.maker(row.get("brand_owner", ""))
                              or survey.maker(row.get("brand_name", ""))),
                    "declares": declared(row["ingredients"]), "description": description}
    under = {phrase: sorted(name for name in names if name in wanted)
             for phrase, names in under.items()}
    return ({phrase: list(labels.values()) for phrase, labels in found.items() if under[phrase]},
            {phrase: names for phrase, names in under.items() if names})


def shown(labels, share=SHARE, makers=MAKERS):
    """{class: (labels, makers)} for each class that enough of the labels
    declare, from enough makers."""
    counts, by = collections.Counter(), collections.defaultdict(set)
    for label in labels:
        for key in label["declares"]:
            counts[key] += 1
            by[key].add(label["maker"])
    return {key: (counts[key], len(by[key])) for key in survey.CLASSES
            if counts[key] and counts[key] >= share * len(labels) and len(by[key]) >= makers}


def behind(labels, held):
    """{class: [[record, description, crowded]]} for every label that
    declares a class the line doesn't warn of, lowest record first. It
    takes every label of the phrase, whichever set it was judged in: a
    list that showed the crowded labels only for classes the others lacked
    made four reasons name fewer kinds of food than the labels show."""
    found = {}
    for key in survey.CLASSES:
        if key in held:
            continue
        declaring = sorted((label["record"], label["description"], bool(label["crowded"]))
                           for label in labels if key in label["declares"])
        if declaring:
            found[key] = [list(one) for one in declaring]
    return found


def declare(labels, held):
    """{class: labels} for each class these labels declare and the line
    doesn't warn of, however few declare it."""
    counts = collections.Counter(key for label in labels for key in label["declares"])
    return {key: counts[key] for key in survey.CLASSES if counts[key] and key not in held}


SETS = {"": "without more words before the name", "apart": "with more words before the name",
        "together": "counted together"}


def told(opening, declare):
    """ "Of 3 labels, 3 declare milk and 2 egg." for {class: labels}."""
    parts = [f"{count} {key.replace('-', ' ')}" for key, count in declare.items()]
    if not parts:
        return f"{opening}, none declares a class the line doesn't warn of."
    first = next(iter(declare.values()))
    parts[0] = parts[0].replace(" ", " declares " if first == 1 else " declare ", 1)
    if len(parts) > 2:
        return f"{opening}, {', '.join(parts[:-1])}, and {parts[-1]}."
    return f"{opening}, {' and '.join(parts)}."


def counts(item):
    """The sentence a reason opens its numbers with, written from the
    labels and never typed: "Of 3 labels, 3 declare milk and 2 egg." It
    counts the labels the line was listed for. When those are only some of
    the phrase's labels, it says which, so that nobody takes its numbers
    for the whole phrase's."""
    if item.get("of", item["labels"]) == item["labels"]:
        return told(f"Of {item['labels']} labels", item["declare"])
    return told(f"Of the {item['labels']} labels {SETS[item['crowded']]}", item["declare"])


def whole(item):
    """The same sentence for every label of the phrase, or None when the
    line was listed for all of them."""
    if item.get("of", item["labels"]) == item["labels"]:
        return None
    return told(f"Of all {item['of']} labels of the phrase",
                {key: len(labels) for key, labels in item["behind"].items()})


def reasons(root):
    """{folded line: reason} from tests/scan-lines.json. No file is no
    reasons."""
    path = os.path.join(root, REASONS)
    if not os.path.exists(path):
        return {}
    try:
        listed = catalogue.read_json(path)["lines"]
        found = {}
        for item in listed:
            line, reason = item["line"], item["reason"]
            if (set(item) != {"line", "reason"} or not isinstance(line, str) or not fold(line)
                    or not isinstance(reason, str) or not reason.strip()
                    or fold(line) in found):
                raise ValueError(f"{item!r} isn't one line, once, with its reason")
            found[fold(line)] = reason
        return found
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise Refused(f"{REASONS} can't be read: {error}") from error


def scan(folder, entries, wanted_ids, read, least=LEAST):
    """The lines that are read as an entry and warn of less than their
    labels show, most labels first: [{line, entries, reads, left, labels,
    makers, lacks: {class: (labels, makers)}, crowded}], and how many
    phrases were read. `left` is the words the app left over, or "" for a
    line read in full. A phrase's labels are judged three times: those with no
    crowd of words before the name (`crowded` is ""), those with one
    ("apart"), and, for a class neither set shows, all of them ("together").
    So a line can be listed up to three times, each time for the classes
    the earlier sets didn't show, with that set's own counts. `wanted_ids`
    is the entries to look at, or None for all. `read` takes a list of
    lines and gives, for each, (IDs read, words left over, {class:
    level})."""
    every = names_of(entries)
    wanted = {name: ids for name, ids in every.items()
              if wanted_ids is None or set(ids) & set(wanted_ids)}
    found, under = labels_of(folder, wanted, every)
    found = {phrase: labels for phrase, labels in found.items() if len(labels) >= least}
    phrases = sorted(found)
    lines = []
    for phrase in phrases:
        ways = collections.Counter(label["written"] for label in found[phrase])
        lines.append(sorted(ways, key=lambda way: (-ways[way], way))[0])
    listed = []
    for phrase, line, (identifiers, left, held) in zip(phrases, lines, read(lines)):
        if not identifiers:
            continue
        entries = []
        for name in under[phrase]:
            entries += [identifier for identifier in wanted[name] if identifier not in entries]

        def judge(labels, known, how):
            """Lists the line for the classes these labels show, the app
            doesn't warn of, and no earlier set has shown."""
            lacks = {key: count for key, count in shown(labels).items()
                     if key not in held and key not in known} if len(labels) >= least else {}
            if lacks:
                listed.append({
                    "line": line, "phrase": " ".join(phrase), "entries": entries,
                    "reads": identifiers, "left": left, "labels": len(labels),
                    "makers": len({label["maker"] for label in labels}), "lacks": lacks,
                    "crowded": how, "of": len(found[phrase]),
                    "declare": declare(labels, held),
                    "behind": behind(found[phrase], held)})
            return set(known) | set(lacks)
        close = [label for label in found[phrase] if not label["crowded"]]
        crowd = [label for label in found[phrase] if label["crowded"]]
        known = judge(close, set(), "")
        known = judge(crowd, known, "apart")
        if close and crowd:
            judge(found[phrase], known, "together")
    listed.sort(key=lambda item: (-item["labels"], item["line"]))
    return listed, len(phrases)


def app_reader(root, program):
    """A `read` for scan() that asks the app's reader program."""
    files, _ = build.build(root)

    def read(lines):
        if not lines:
            return []
        with tempfile.TemporaryDirectory() as folder:
            got, found, _ = reader.run(program, files, [(line, [], {}) for line in lines], folder)
        answers = []
        for number in range(len(lines)):
            key = reader.recipe(number, "")["id"]
            identifiers, left = got.get(key, ([], ""))
            answers.append((identifiers, left, found.get(key, {})))
        return answers
    return read


def sentence(item):
    lacks = ", ".join(f"{key} on {count} from {makers} makers"
                      for key, (count, makers) in item["lacks"].items())
    left = f", with “{item['left']}” left over" if item["left"] else ""
    return (f"{item['line']}: read as {' and '.join(item['reads'])}{left}; {item['labels']} labels "
            f"from {item['makers']} makers; no warning of {lacks}")


def labels_behind(item, most=SHOWN):
    """The lines --behind prints under a listed line: the counts, and for
    each class the labels that declare it, with their record numbers."""
    lines = [counts(item)] + ([whole(item)] if whole(item) else [])
    for key, labels in item["behind"].items():
        told = "; ".join(f"{record} {description}" + (" (more words before the name)" if crowd else "")
                         for record, description, crowd in labels[:most])
        rest = f"; and {len(labels) - most} more" if len(labels) > most else ""
        lines.append(f"{key.replace('-', ' ')}, on {len(labels)} of the phrase's labels: "
                     f"{told}{rest}")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--data", required=True, help="a folder with one Branded Foods download")
    parser.add_argument("--program", required=True,
                        help="the folder that holds the app's reader program")
    parser.add_argument("--file", action="append", default=[], metavar="FILE",
                        help="look at the entries of this file under catalogue/ingredients/")
    parser.add_argument("--entry", action="append", default=[], metavar="ID",
                        help="look at this entry")
    parser.add_argument("--least", type=int, default=LEAST,
                        help="the labels a phrase needs before it is read")
    parser.add_argument("--json", metavar="FILE", help="write the lines here")
    parser.add_argument("--behind", action="store_true",
                        help="print the counts and the labels behind each line")
    options = parser.parse_args()
    try:
        cat = catalogue.Catalogue(options.root)
        wanted = set(options.entry)
        for name in options.file:
            path = os.path.join(options.root, catalogue.INGREDIENTS, name)
            wanted |= {entry["id"] for entry in catalogue.read_json(path)["entries"]}
        unknown = sorted(wanted - set(cat.by_id))
        if unknown:
            raise Refused(f"no such entry: {', '.join(unknown)}")
        excused = reasons(options.root)
        read = app_reader(options.root, reader.find_program(options.program))
        listed, looked = scan(options.data, cat.entries, wanted or None, read, options.least)
    except (Refused, survey.Refused, reader.Refused, KeyError, ValueError, OSError) as error:
        sys.exit(f"scan: {error}")
    open_lines = [item for item in listed if fold(item["line"]) not in excused]

    def tell(item, indent="", more=""):
        print(f"{indent}{sentence(item)}{more}")
        if options.behind:
            for line in labels_behind(item):
                print(f"{indent}    {line}")
    for item in open_lines:
        if not item["crowded"] and not item["left"]:
            tell(item)
    over = [item for item in open_lines if not item["crowded"] and item["left"]]
    if over:
        print("read with a word left over:")
        for item in over:
            tell(item, "  ")
    crowd = [item for item in open_lines if item["crowded"]]
    if crowd:
        print("more that labels with more words before the name show:")
        for item in crowd:
            tell(item, "  ",
                 "; counted with the other labels" if item["crowded"] == "together" else "")
    with_reason = [item for item in listed if fold(item["line"]) in excused]
    if with_reason:
        print("with a reason on file:")
        for item in with_reason:
            how = {"": "", "apart": "; from labels with more words before the name",
                   "together": "; counted with the other labels"}[item["crowded"]]
            tell(item, "  ", f"{how}. Reason: {excused[fold(item['line'])]}")
    if not wanted:
        for line in sorted(set(excused) - {fold(item["line"]) for item in listed}):
            print(f"listed in {REASONS} and no longer found: {' '.join(line)}; take it out")
    print(f"phrases read: {looked}; read in full and warning of less than their labels: "
          f"{len(open_lines) - len(crowd) - len(over)}, {len(over)} more read with a word "
          f"left over, {len(crowd)} more from labels with more words "
          f"before the name, and {len(with_reason)} with a reason on file")
    if options.json:
        catalogue.write_json(options.json, {"lines": listed})


if __name__ == "__main__":
    main()
