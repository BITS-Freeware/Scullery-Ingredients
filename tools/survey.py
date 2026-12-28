#!/usr/bin/env python3
"""Label surveys over FoodData Central's Branded Foods download
(docs/ROADMAP.md, "The basis of an entry's contents").

    python3 tools/survey.py --data DIR ID TERM [TERM ...]   survey one food
    python3 tools/survey.py --data DIR --foods FILE         survey many: {"id": ["term", ...]}
    python3 tools/survey.py --data DIR --again              run every survey in evidence/ again
    python3 tools/survey.py --data DIR --label NUMBER       what one record declares

DIR holds food.csv and branded_food.csv from one Branded Foods CSV download.
Its date is read from the folder's name, or given with --date. A term is a
name a label for the food itself may carry, such as "soy sauce" or "dark
soy sauce". Nothing is written unless --write is given, and then only
evidence/<id>.json or evidence/fdc-<number>.json: counts and record
numbers, never a brand name. --json FILE writes the results elsewhere, and
--samples FILE writes the labels' descriptions for the reviewer.

Under each result stand its counts, with a note where one or two labels
would change it, and the commonest descriptions that hold a term and were
left out. The writer gives a reason for each kind left out, and reads the
labels behind a result that is close (docs/ROADMAP.md, "How to work").

Python 3 standard library only.
"""

import argparse
import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogue  # noqa: E402
import rules  # noqa: E402
from labels import CLASSES, declared  # noqa: E402

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURRENT_SINCE = "2022-01-01"  # a label is current when changed or made available since then
USUAL_SHARE = 0.15            # a store category is usual when it holds this share of the labels
COUNTRY = "United States"
LISTED = 8                    # how many descriptions that were left out are printed
WITHIN = 2                    # a result is close when this many labels would change it

# Words in a label's description that say nothing about what the food is.
PLAIN = set("""organic original classic traditional authentic premium natural all real style homestyle
old fashioned non gmo kosher low reduced less sodium fat no sugar added light lite mild medium hot
spicy extra sauce paste seasoning blend spice spices the and with of in a an oz fl lb g kg ml
ct count pack pk size family squeeze bottle jar can cup cups pouch tub fresh refrigerated thick
rich smooth chunky whole roasted toasted ground pure new brand value great select signature best
choice kitchen kitchens foods food company co""".split())
# Words that make a label one for another food, or for a stand-in.
ANOTHER_FOOD = set("""flavored flavor flavour chips chip snack snacks jerky popcorn nuts crackers cracker
noodle noodles ramen soup stew rice bowl meal kit salad burger burgers pizza wings wrap sandwich
dumpling dumplings potsticker pancake fried stir fry marinade marinated glaze glazed dip dressing
mayo mayonnaise aioli butter cheese chicken beef pork turkey tofu salmon tuna shrimp bites bar bars
cookie cookies cake pie crust bread bun buns tortilla pasta almonds cashews peanuts pistachios
almond cashew peanut pistachio hummus pesto ketchup mustard vinaigrette ranch vegan vegetarian
plant based eggless gluten dairy keto creamy bbq barbecue imitation alternative substitute free
mock broth stock gravy alfredo mix tahini salsa yogurt spaghetti penne rigatoni
fusilli rotini macaroni linguine fettuccine farfalle orecchiette lasagna ziti orzo chiocciole
capellini tagliatelle pappardelle bucatini ditalini gemelli cavatappi conchiglie conchiglioni
farfallini cavatelli casarecce radiatori campanelle paccheri tubetti rotelle pastina lasagne
linguini vermicelli elbow""".split())


def plural(word):
    if word.endswith(("ch", "sh", "x", "ss")):
        return word + "es"
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return word[:-1] + "ies"
    return word if word.endswith("s") else word + "s"


# A label names another food in the plural as often as not: "tortillas"
# as well as "tortilla".
ANOTHER_FOOD |= {plural(word) for word in ANOTHER_FOOD}
# "Sugar free" says nothing of what the food is made of in the nine classes.
FREE_OF_NOTHING = {"sugar", "fat", "sodium", "salt", "gmo", "cholesterol", "msg", "preservative"}
NOT_A_MAKER = {"inc", "llc", "co", "company", "corp", "corporation", "ltd", "the", "usa", "us"}
# Plain words that make another food of the term they follow, unless a term
# holds them: a "buffalo wing sauce" is no buffalo wing, and a "steak
# seasoning" is no steak. Any words may stand between, as in "buffalo wing
# dipping sauce". A word that joins two foods, a comma, or "&" ends the
# reach, so "meatballs in tomato sauce", "meatballs & sauce", and "kimchi
# with fish sauce" are still the food. One such place anywhere rules the
# label out, since a description often says the name twice: "buffalo wing
# sauce, buffalo wing". A description that names a sauce and no term before
# its first comma is ruled out too: "hot sauce, garlic" is no garlic.
MADE_OF_IT = {"sauce", "paste", "seasoning"}
# A food made with the term and named after it: "buttermilk waffles" are no
# buttermilk, and "corned beef hash" is no corned beef. These words read as
# "sauce" does, only after a term, so "horseradish sauce & spread" is still
# the sauce, and "cherry pie filling & topping" is still the filling. A
# food that is itself sold as a candy or a spread needs that word in a term.
MADE_OF_IT |= set("""waffle biscuit muffin spread nougat lollipop candy replacer cone hash bruschetta
tapenade terrine casserole frosting mochi topping""".split())
MADE_OF_IT |= {plural(word) for word in MADE_OF_IT}
JOINS = {"with", "w", "in", "on", "over", "for", "and", "or", "plus", "of", "a", "an", "the"}


class Refused(Exception):
    """The data can't be read, or the request makes no sense."""


def words(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", catalogue.fold(text).replace("\u2019", "'"))


def maker(name):
    return " ".join([word for word in words(name) if word not in NOT_A_MAKER][:3])


def made_of_it(description, terms):
    """Whether a label is a sauce, a paste, or a seasoning named after the
    food: one of those words follows a term, or the part before the first
    comma names such a thing and no term, as in "sauce, buffalo wing" or
    "hot sauce, garlic". A term that holds the word keeps its labels."""
    named = {word for term in terms for word in words(term)}
    first = words(description.split(",")[0])
    while first and first[-1] not in MADE_OF_IT and (first[-1] in PLAIN or first[-1][0].isdigit()):
        first.pop()
    if (first and first[-1] in MADE_OF_IT and first[-1] not in named
            and catalogue.singular(first[-1]) not in named
            and not any(first[at:at + len(wanted)] == wanted for term in terms
                        for wanted in [words(term)] for at in range(len(first)))):
        return True
    found = description
    for mark in (",", "&", "+", "/"):
        found = found.replace(mark, " and ")
    found = words(found)
    if found and found[0] in MADE_OF_IT and found[0] not in named:
        return True
    for term in terms:
        wanted = words(term)
        for start in range(len(found) - len(wanted) + 1):
            if found[start:start + len(wanted)] != wanted:
                continue
            for word in found[start + len(wanted):]:
                if word in MADE_OF_IT:
                    if word not in named:
                        return True
                    break
                if word in JOINS:
                    break
    return False


def is_the_food(description, brand_words, terms):
    """Whether a label is for the food itself: its description holds one
    of the terms and at most one other word that isn't a size, a brand, a
    plain descriptor, or a word of some term, and no word for another food
    or a stand-in unless a term holds that word. So the term "dark soy
    sauce" lets "dark" stand anywhere in a soy sauce's description.
    "Sauce", "paste", and "seasoning" are plain words that rule a label
    out when one follows a term, as made_of_it() says."""
    return extra_words(description, brand_words, terms) is not None


def extra_words(description, brand_words, terms):
    """None when a label isn't for the food itself, as is_the_food() says.
    Otherwise the words it was let through with: the one word, if any,
    that isn't a term, a size, a brand, or a plain descriptor, and the
    word "style" when the description holds it."""
    if made_of_it(description, terms):
        return None
    found = words(description)
    found = [word for at, word in enumerate(found)
             if not (word == "free" and at and found[at - 1] in FREE_OF_NOTHING)]
    named = {word for term in terms for word in words(term)}
    for term in terms:
        wanted = words(term)
        for start in range(len(found) - len(wanted) + 1):
            if found[start:start + len(wanted)] != wanted:
                continue
            others = [word for word in found[:start] + found[start + len(wanted):]
                      if word not in named]
            rest = [word for word in others
                    if word not in PLAIN and word not in brand_words and not word[0].isdigit()]
            # A brand's words don't count toward the one word allowed, and
            # they still rule a label out: a soup from a maker named for
            # its soups is a soup.
            if len(rest) <= 1 and not set(others) & ANOTHER_FOOD:
                # "Style" is a plain descriptor, and it is shown all the
                # same: a food "in the style of" another may be another.
                return rest + (["style"] if "style" in others else [])
    return None


def data_date(folder, given=None):
    if given:
        found = given
    else:
        match = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(os.path.abspath(folder)))
        found = match.group(1) if match else ""
    if not rules.is_date(found):
        raise Refused("the data's date isn't in the folder's name; give it with --date")
    return found


def read_rows(folder, name):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        raise Refused(f"{path} is missing; the folder must hold one Branded Foods CSV download")
    with open(path, encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def holds_a_term(description, terms):
    """Whether a description holds a term as whole words, the last of them
    in the singular or the plural, as this tool forms a plural or as the
    app folds one. So "ham" isn't held by a hamburger bun or a graham
    cracker, "hot link" is held by "hot links", and "mashed potato" by
    "mashed potatoes"."""
    found = words(description)
    for term in terms:
        wanted = words(term)
        if not wanted:
            continue
        for start in range(len(found) - len(wanted) + 1):
            last = found[start + len(wanted) - 1]
            if (found[start:start + len(wanted) - 1] == wanted[:-1]
                    and (last == wanted[-1] or plural(last) == wanted[-1]
                         or last == plural(wanted[-1])
                         or catalogue.singular(last) == catalogue.singular(wanted[-1]))):
                return True
    return False


def current(row):
    """The date of a row of branded_food.csv when its label is current: a
    US label that isn't discontinued, lists its ingredients, and was
    changed or made available since CURRENT_SINCE. Otherwise None."""
    if (row.get("market_country") != COUNTRY or row.get("discontinued_date")
            or not row.get("ingredients", "").strip()):
        return None
    date = max(row.get("modified_date", ""), row.get("available_date", ""))
    return date if date >= CURRENT_SINCE else None


def labels_for(folder, foods, left=None):
    """{food id: [label]} for each food in {id: [term]}: one current US
    label per barcode, the newest. When left is a dict, it gets the labels
    whose description holds a term as whole words and that aren't for the
    food itself."""
    needles = {identifier: [" ".join(words(term)) for term in terms]
               for identifier, terms in foods.items()}
    # For the list of labels left out, a term also finds a description that
    # holds it in the other number: "blackberry" finds "Blackberries".
    folded = {identifier: [" " + " ".join(map(catalogue.singular, words(term))) + " "
                           for term in terms if words(term)]
              for identifier, terms in foods.items()} if left is not None else {}
    candidates = collections.defaultdict(list)
    descriptions = {}
    for row in read_rows(folder, "food.csv"):
        found = words(row["description"])
        flat = " ".join(found)
        singular = " " + " ".join(map(catalogue.singular, found)) + " " if folded else ""
        for identifier, terms in needles.items():
            if (any(term and term in flat for term in terms)
                    or any(term in singular for term in folded.get(identifier, []))):
                candidates[row["fdc_id"]].append(identifier)
                descriptions[row["fdc_id"]] = row["description"]
    found = {identifier: {} for identifier in foods}
    others = {identifier: {} for identifier in foods}
    for row in read_rows(folder, "branded_food.csv"):
        if row["fdc_id"] not in candidates:
            continue
        date = current(row)
        if date is None:
            continue
        brand_words = set(words(row.get("brand_owner", "")) + words(row.get("brand_name", ""))
                          + words(row.get("subbrand_name", "")))
        for identifier in candidates[row["fdc_id"]]:
            extra = extra_words(descriptions[row["fdc_id"]], brand_words, foods[identifier])
            into = found[identifier] if extra is not None else others[identifier]
            # One barcode is written with and without leading zeros.
            key = row.get("gtin_upc", "").lstrip("0") or row["fdc_id"]
            old = into.get(key)
            if old is None or (date, int(row["fdc_id"])) > (old["date"], old["record"]):
                into[key] = {
                    "record": int(row["fdc_id"]), "date": date,
                    "maker": maker(row.get("brand_owner", "")) or maker(row.get("brand_name", "")),
                    "category": row.get("branded_food_category", ""),
                    "declares": declared(row["ingredients"]),
                    "description": descriptions[row["fdc_id"]], "extra": extra or []}
    if left is not None:
        for identifier, labels in others.items():
            left[identifier] = [dict(label, why="another food") for key, label in labels.items()
                                if key not in found[identifier]
                                and holds_a_term(label["description"], foods[identifier])]
    return {identifier: list(labels.values()) for identifier, labels in found.items()}


def record_of(identifier, terms, labels, date):
    """The evidence record for one food, and the labels it counted. A
    flavored snack is not the food, so only the usual store categories
    count: those that hold at least 15% of the labels. A label that names
    neither an owner nor a brand shares one nameless maker with the others
    like it, which can only make a survey thinner."""
    shares = collections.Counter(label["category"] for label in labels)
    usual = {category for category, count in shares.items() if count >= USUAL_SHARE * len(labels)}
    counted = sorted((label for label in labels if label["category"] in usual),
                     key=lambda label: label["record"])
    makers = collections.defaultdict(list)
    for label in counted:
        makers[label["maker"]].append(label)
    classes = {}
    for key in CLASSES:
        holding = sum(key in label["declares"] for label in counted)
        if holding:
            classes[key] = {"labels": holding,
                            "makers": sum(any(key in label["declares"] for label in theirs)
                                          for theirs in makers.values())}
    record = {"id": identifier, "dataDate": date, "terms": list(terms), "labels": len(counted),
              "makers": len(makers), "classes": classes,
              "records": [label["record"] for label in counted]}
    return record, counted


def survey(folder, foods, date=None, left=None):
    """{food id: (record, counted labels)}. When left is a dict, it gets
    {food id: [label left out]}: those for another food, and those for the
    food in an aisle that holds too few of its labels to count."""
    date = data_date(folder, date)
    for identifier, terms in foods.items():
        if not terms or any(not words(term) for term in terms):
            raise Refused(f"{identifier} needs at least one term, and every term needs a word")
    found = labels_for(folder, foods, left)
    results = {}
    for identifier, terms in foods.items():
        record, counted = record_of(identifier, terms, found[identifier], date)
        results[identifier] = record, counted
        if left is not None:
            kept = set(record["records"])
            left[identifier] += [dict(label, why="another aisle") for label in found[identifier]
                                 if label["record"] not in kept]
    return results


def label(folder, number, date=None):
    """The evidence record for one Branded Foods record."""
    date = data_date(folder, date)
    for row in read_rows(folder, "branded_food.csv"):
        if row["fdc_id"] == str(number):
            return {"record": f"fdc:{number}", "dataDate": date,
                    "declares": [key for key in CLASSES
                                 if key in declared(row.get("ingredients", ""))]}
    raise Refused(f"the data holds no record {number}")


def summary(record):
    kind, levels = rules.survey_levels(record)
    contains = sorted(key for key, level in levels.items() if level == "contains")
    may = sorted(key for key, level in levels.items() if level == "may")
    parts = []
    if contains:
        parts.append("contains " + ", ".join(contains))
    if may:
        parts.append("may contain " + ", ".join(may))
    if not parts:
        parts.append("nothing to declare" if kind == "full" else "stays unknown")
    return (f"{record['id']}: {record['labels']} labels from {record['makers']} makers, "
            f"{kind or 'no'} survey: " + "; ".join(parts))


def tally(labels):
    counts = collections.Counter(key for label in labels for key in label["declares"])
    return ", ".join(f"{key} {counts[key]}" for key in CLASSES if counts[key]) or "nothing"


def left_out(labels, terms=(), listed=LISTED):
    """What a survey leaves out, as lines to print: the commonest
    descriptions that hold a term and weren't counted, each with the
    classes its labels declare, and the commonest words those descriptions
    add. A class that shows here and not in the result is the sign of a
    wording the terms miss."""
    if not labels:
        return ["  left out: no label that holds a term"]
    kinds = collections.defaultdict(list)
    for label in labels:
        kinds[" ".join(words(label["description"]))].append(label)
    lines = [f"  left out: {len(labels)} labels that hold a term, in {len(kinds)} descriptions; "
             f"they declare {tally(labels)}"]
    aisle = [label for label in labels if label["why"] == "another aisle"]
    if aisle:
        lines.append(f"    of them, {len(aisle)} are the food in another aisle; "
                     f"they declare {tally(aisle)}")
    commonest = sorted(kinds.items(), key=lambda kind: (-len(kind[1]), kind[0]))
    for description, group in commonest[:listed]:
        aisle = all(label["why"] == "another aisle" for label in group)
        aisle = " (another aisle)" if aisle else ""
        lines.append(f"    {len(group)} {description}{aisle}: {tally(group)}")
    named = {word for term in terms for word in words(term)}
    added = collections.Counter(
        word for label in labels for word in set(words(label["description"]))
        if word not in named and word not in PLAIN and not word[0].isdigit())
    if added:
        commonest = sorted(added.items(), key=lambda one: (-one[1], one[0]))
        lines.append("    their other words: " + ", ".join(
            f"{word} {count}" for word, count in commonest[:listed]))
    return lines


def aisle_adds(record, labels):
    """Each label left out for its aisle that declares a class the survey
    doesn't warn of, as lines to print, each with its record number. The
    aisle rule drops the food itself when its aisle holds few of its
    labels, and a class on such a label never reaches the record: two cans
    of nacho cheese sauce in another aisle declared soy, and the survey of
    cheese sauce showed none. The rule to read the labels left out was
    written down and missed three times, so the tool names each one."""
    warned = rules.survey_levels(record)[1]
    lines = []
    for label in sorted(labels, key=lambda one: one["record"]):
        more = [key for key in CLASSES if key in label["declares"] and key not in warned]
        if label["why"] == "another aisle" and more:
            lines.append(f"  read: record {label['record']}, {label['description']}, is left out "
                         f"for its aisle and declares {', '.join(more)}, which the survey "
                         "doesn't show")
    return lines


def fewer(record, old, left):
    """Lines to print when this run no longer counts labels that the
    record on file for the same data counts, with the aisle each is in.
    More terms can shrink a survey: they draw in labels from other aisles,
    and an aisle that held 15% of the food's labels then holds less and
    stops counting. The labels it held are the food itself, so the terms
    need another look. The run may still count more labels than before. A
    wider term can also find a newer label of a package that was counted
    under its older one; the food still counts then, under another record."""
    if not old or old.get("dataDate") != record["dataDate"]:
        return []
    gone = set(old.get("records", [])) - set(record["records"])
    if not gone:
        return []
    lines = [f"  fewer: {len(gone)} of the {old['labels']} labels that the record on file "
             f"counts {'is' if len(gone) == 1 else 'are'} no longer counted; "
             f"this run counts {record['labels']}"]
    aisles = collections.Counter(label["category"] for label in left
                                 if label["why"] == "another aisle" and label["record"] in gone)
    for category, count in sorted(aisles.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"    {count} of them {'is' if count == 1 else 'are'} in the aisle "
                     f"\u201c{category or 'no aisle named'}\u201d, "
                     f"which no longer holds {USUAL_SHARE:.0%} of the food's labels")
    other = len(gone) - sum(aisles.values())
    if other:
        lines.append(f"    {other} of them no longer count{'s' if other == 1 else ''} for another "
                     "reason, such as a term taken away or a newer label of the same package")
    return lines


def on_file(evidence, identifier):
    """The record in evidence/ for this food, or None."""
    try:
        with open(os.path.join(evidence, identifier + ".json"), encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def across_a_comma(description, terms):
    """True when a description holds a term only with the words on both
    sides of a comma run together: "Butter Cookie, Butter" holds "cookie
    butter" that way, and it is a cookie. Most such labels are the food
    itself, as "Chipotle Peppers, In Adobo Sauce" is, so they still count,
    and a reader decides."""
    needles = [" ".join(words(term)) for term in terms]
    whole = " ".join(words(description))
    parts = [" ".join(words(part)) for part in description.split(",")]
    return (any(needle and needle in whole for needle in needles)
            and not any(needle and needle in part for needle in needles for part in parts))


def comma_matches(record, counted):
    """Each counted label that holds a term only across a comma, as lines
    to print, each with its record number."""
    return [f"  read: record {label['record']}, {label['description']}, holds a term only "
            "across a comma"
            for label in sorted(counted, key=lambda one: one["record"])
            if across_a_comma(label["description"], record["terms"])]


def let_through(record, counted):
    """The words beyond the terms that counted labels were let through
    with, as lines to print: each word with its number of labels, the
    commonest first, and all of them, since a list of words for another
    food always misses one. "Hash" after "corned beef" is another food,
    and nothing but a reader can tell. A word is marked when the survey
    shows something else without its labels, so its labels are read first.
    The mark only takes those labels away: it doesn't choose the aisles
    again, and it may mean no more than a full survey that becomes a thin
    one."""
    groups = collections.defaultdict(list)
    for label in counted:
        for word in label.get("extra", []):
            groups[catalogue.singular(word)].append(label["record"])
    if not groups:
        return ["  let through: no counted label holds a word beyond the terms"]
    shown = rules.survey_levels(record)
    parts, decide = [], 0
    for word, records in sorted(groups.items(), key=lambda group: (-len(group[1]), group[0])):
        rest = [label for label in counted if label["record"] not in set(records)]
        makers = {label["maker"] for label in rest}
        classes = {key: {"labels": sum(key in label["declares"] for label in rest),
                         "makers": len({label["maker"] for label in rest
                                        if key in label["declares"]})} for key in CLASSES}
        without = {"labels": len(rest), "makers": len(makers),
                   "classes": {key: count for key, count in classes.items() if count["labels"]}}
        decides = rules.survey_levels(without) != shown
        decide += decides
        parts.append(f"{word} {len(records)}{' (decides)' if decides else ''}")
    labels = len({number for records in groups.values() for number in records})
    lines = [f"  let through: {labels} of {record['labels']} labels hold a word beyond the terms, "
             f"{len(groups)} word{'s' if len(groups) != 1 else ''} in all; "
             f"read them for another food"]
    if decide:
        lines.append(f"    without the labels of a word marked \"decides\", the survey shows "
                     f"something else: {decide} such word{'s' if decide != 1 else ''}")
    lines.append("    " + ", ".join(parts))
    return lines


SHOWS = {"contains": "contains", "may": "may contain", None: "not shown"}


def level_of(labels, makers, count, held):
    """What a survey of this size shows for a class that count labels from
    held makers declare."""
    classes = {"it": {"labels": count, "makers": held}} if count else {}
    record = {"labels": labels, "makers": makers, "classes": classes}
    return rules.survey_levels(record)[1].get("it")


def close_calls(record, counted, within=WITHIN):
    """A line for each class a counted label declares: its count, what the
    survey shows for it, and, when one or two labels would change that,
    which labels. A result that one label decides is read label by label
    before it is relied on."""
    lines = []
    labels, makers = record["labels"], record["makers"]
    for key in CLASSES:
        if key not in record["classes"]:
            continue
        count, held = record["classes"][key]["labels"], record["classes"][key]["makers"]
        now = level_of(labels, makers, count, held)
        each = sorted(collections.Counter(
            label["maker"] for label in counted if key in label["declares"]).values())
        notes = []
        for step in range(1, within + 1):
            # Fewer labels with the class: the makers with the fewest go first.
            sizes, gone = list(each), step
            while gone and sizes:
                take = min(gone, sizes[0])
                sizes[0] -= take
                gone -= take
                if not sizes[0]:
                    sizes.pop(0)
            many = f"{step} more label{'s' if step > 1 else ''}"
            few = f"{step} fewer label{'s' if step > 1 else ''}"
            more = level_of(labels, makers, min(count + step, labels), min(held + step, makers))
            fewer = level_of(labels, makers, sum(sizes), len(sizes))
            smaller = level_of(labels - step, makers, count, held) if labels - count >= step else now
            larger = level_of(labels + step, makers, count, held)
            tries = [(f"with {many} declaring it", more), (f"with {few} declaring it", fewer),
                     (f"with {few} not declaring it", smaller),
                     (f"with {many} not declaring it", larger)]
            notes = [f"{what}, {SHOWS[then]}" for what, then in tries if then != now]
            if notes:
                break
        of = (f"{count} of {labels} labels, all from 1 maker" if held == 1 and count > 1
              else f"{count} of {labels} labels from {held} maker{'s' if held != 1 else ''}")
        close = "; close: " + "; ".join(notes) if notes else ""
        lines.append(f"  {key}: {of}, {SHOWS[now]}{close}")
    return lines


def exceptions(record, counted):
    """The labels that lack a class nearly all the others declare. The
    reviewer reads them: they are usually stand-ins."""
    _, levels = rules.survey_levels(record)
    return [(key, item["record"], item["description"]) for key, level in sorted(levels.items())
            if level == "contains" for item in counted if key not in item["declares"]]


def again(folder, root, date=None):
    """Runs every survey in evidence/ again from its own terms. Returns
    (number of surveys, [what differs])."""
    cat = catalogue.Catalogue(root)
    kept = {key: record for key, record in cat.evidence.items() if not rules.is_label_record(key)}
    found = survey(folder, {key: record["terms"] for key, record in kept.items()}, date)
    differences = []
    for key, old in sorted(kept.items()):
        new = found[key][0]
        if new["dataDate"] == old["dataDate"]:
            if new != old:
                differences.append(f"{key}: the same data gives another record")
            continue
        before, after = rules.survey_levels(old)[1], rules.survey_levels(new)[1]
        for allergen in sorted(set(before) | set(after)):
            if before.get(allergen) != after.get(allergen):
                differences.append(f"{key}: {allergen} was {before.get(allergen, 'not declared')} "
                                   f"and is now {after.get(allergen, 'not declared')}")
    return len(kept), differences


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPOSITORY)
    parser.add_argument("--data", required=True, help="a folder with one Branded Foods download")
    parser.add_argument("--date", help="the download's date, when the folder's name lacks it")
    parser.add_argument("--foods", metavar="FILE", help='many foods: {"id": ["term", ...]}')
    parser.add_argument("--again", action="store_true", help="run every survey on file again")
    parser.add_argument("--label", metavar="NUMBER", type=int, help="one record's classes")
    parser.add_argument("--write", action="store_true", help="write the record into evidence/")
    parser.add_argument("--json", metavar="FILE", help="write the records here")
    parser.add_argument("--samples", metavar="FILE", help="write the labels' descriptions here")
    parser.add_argument("food", nargs="*", help="an entry's ID, then its terms")
    options = parser.parse_args()
    evidence = os.path.join(options.root, catalogue.EVIDENCE)
    try:
        if options.again:
            count, differences = again(options.data, options.root, options.date)
            for difference in differences:
                print(difference)
            print(f"surveys run again: {count}; differences: {len(differences)}")
            sys.exit(1 if differences else 0)
        if options.label:
            record = label(options.data, options.label, options.date)
            print(f"{record['record']} declares {', '.join(record['declares']) or 'nothing'}")
            if options.write:
                catalogue.write_json(os.path.join(evidence, f"fdc-{options.label}.json"), record)
            return
        if options.foods:
            with open(options.foods, encoding="utf-8") as handle:
                foods = json.load(handle)
        elif len(options.food) >= 2:
            foods = {options.food[0]: options.food[1:]}
        else:
            parser.error("give an entry's ID and its terms, or --foods, --again, or --label")
        left = {}
        found = survey(options.data, foods, options.date, left)
    except (Refused, ValueError, OSError) as error:
        sys.exit(f"survey: {error}")
    for identifier, (record, counted) in found.items():
        print(summary(record))
        for line in (close_calls(record, counted) + let_through(record, counted)
                     + comma_matches(record, counted)
                     + left_out(left[identifier], record["terms"])
                     + aisle_adds(record, left[identifier])
                     + fewer(record, on_file(evidence, identifier), left[identifier])):
            print(line)
        for key, number, description in exceptions(record, counted):
            print(f"  no {key}: record {number}, {description}")
        if options.write:
            catalogue.write_json(os.path.join(evidence, identifier + ".json"), record)
    if options.json:
        catalogue.write_json(options.json, {key: record for key, (record, _) in found.items()})
    if options.samples:
        catalogue.write_json(options.samples, {
            key: sorted({item["description"] for item in counted})
            for key, (_, counted) in found.items()})


if __name__ == "__main__":
    main()
