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

REPOSITORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURRENT_SINCE = "2022-01-01"  # a label is current when changed or made available since then
USUAL_SHARE = 0.15            # a store category is usual when it holds this share of the labels
COUNTRY = "United States"

# The words that show a class in an ingredient list. Few records carry a
# "Contains" statement, so the list is read word by word.
CLASSES = {
    "milk": "MILK|MILKFAT|CREAM|BUTTER|BUTTERFAT|BUTTERMILK|WHEY|CASEIN|CASEINATE|CASEINATES|"
            "CHEESE|YOGURT|YOGHURT|LACTOSE|GHEE|CURDS?",
    "egg": "EGG|EGGS|ALBUMEN",
    "fish": "FISH|ANCHOVY|ANCHOVIES|BONITO|TUNA|COD|POLLOCK|SALMON|SARDINE|SARDINES|MACKEREL|"
            "WHITING|TILAPIA|HAKE|HERRING|TROUT|HADDOCK|"
            "(?:COD|WHITE|CAT|SWORD|ROCK|MONK|BUTTER|SABLE|MILK)FISH",
    "crustacean-shellfish": "SHRIMP|SHRIMPS|CRAB|CRABS|CRABMEAT|LOBSTER|LOBSTERS|PRAWN|PRAWNS|KRILL|"
                            "CRAWFISH|CRAYFISH|LANGOUSTINE|LANGOUSTINES|SHELLFISH",
    "tree-nuts": "ALMOND|ALMONDS|CASHEW|CASHEWS|WALNUT|WALNUTS|PECAN|PECANS|HAZELNUT|HAZELNUTS|"
                 "FILBERT|FILBERTS|PISTACHIO|PISTACHIOS|MACADAMIA|MACADAMIAS|BRAZIL NUT|BRAZIL NUTS|"
                 "PINE NUT|PINE NUTS|PIGNOLI|PIGNOLIAS?|CHESTNUT|CHESTNUTS|TREE NUT|TREE NUTS",
    "peanuts": "PEANUT|PEANUTS|GROUNDNUT|GROUNDNUTS",
    "wheat": "WHEAT|SEMOLINA|DURUM|SPELT|FARINA|KAMUT|FARRO|BULGUR|COUSCOUS|SEITAN|EINKORN|EMMER",
    "soy": "SOY|SOYA|SOYBEAN|SOYBEANS|TOFU|EDAMAME|MISO|TEMPEH|TAMARI|SHOYU",
    "sesame": "SESAME|TAHINI|BENNE",
}
PATTERNS = {key: re.compile(rf"(?<![A-Z])(?:{words})(?![A-Z])") for key, words in CLASSES.items()}

# Words that look like a class and aren't one. Each is blanked before the
# list is read.
NOT_A_CLASS = re.compile(
    # not milk
    r"(?:COCONUT|ALMOND|SOY|SOYA|OAT|RICE|CASHEW|HEMP|PEA|HAZELNUT|MACADAMIA) ?MILK|"
    r"COCONUT CREAM|CREAMED COCONUT|CREAM OF (?:TARTAR|COCONUT)|"
    r"(?:PEANUT|COCOA|SHEA|ALMOND|CASHEW|NUT|SUNFLOWER(?: SEED)?|SESAME|APPLE|SEED|MANGO|"
    r"PUMPKIN(?: SEED)?) BUTTER|BUTTER ?(?:BEAN|BEANS|NUT|NUTS|NUT SQUASH|HEAD LETTUCE|LETTUCE)|"
    r"MILK ?THISTLE|"
    # not soy: highly refined oil is outside the labeling law
    r"SOY(?:BEAN|A)? OIL|"
    # not a tree nut
    r"WATER ?CHESTNUTS?|"
    # not a crustacean: a flavor named for one
    r"ARTIFICIAL (?:CRAB|LOBSTER|SHRIMP)(?:MEAT)?(?: FLAVOU?R(?:ING)?)?|CRAB ?APPLES?")
# A stand-in is named for the food it replaces: "vegan cheese (cashews)"
# holds no milk, and "egg-free mayonnaise" no egg. The one or two words
# after the qualifier are blanked when they name a class it rules out,
# and nothing else is: what the stand-in is made of is still read.
STAND_INS = [
    (r"VEGAN|PLANT[- ]BASED|IMITATION|MOCK", ("milk", "egg", "fish", "crustacean-shellfish")),
    (r"VEGETARIAN|MEATLESS", ("fish", "crustacean-shellfish")),
    (r"DAIRY[- ]FREE|NON-?DAIRY|MILK[- ]FREE", ("milk",)),
    (r"EGG[- ]FREE|EGGLESS", ("egg",)),
]
STAND_INS = [(re.compile(rf"(?<![A-Z])(?:{qualifier})((?: [A-Z]+){{1,2}})"), keys)
             for qualifier, keys in STAND_INS]
# The same names as they would follow a class word the pattern above keeps:
# "ALMOND MILK" is not milk and is a tree nut, so only the second word goes.
KEEP_FIRST = re.compile(r"\b(ALMOND|SOY|SOYA|CASHEW|HAZELNUT|MACADAMIA|PEANUT|SESAME)( ?(?:MILK|BUTTER))")
PRECAUTION = re.compile(
    r"[^.]*(?:MAY CONTAIN|MAY ALSO CONTAIN|TRACES? OF|FACILITY|SHARED EQUIPMENT|SAME EQUIPMENT|"
    r"MANUFACTURED (?:IN|ON)|PROCESSED (?:IN|ON)|PRODUCED (?:IN|ON)|PACKED (?:IN|ON)|"
    r"PACKAGED (?:IN|ON)|MADE (?:IN|ON) (?:A|EQUIPMENT|SHARED))[^.]*\.?")
# "Egg-free" names a class the food lacks. Nothing wider is blanked: a
# pattern for "no ..." or "free of ..." would swallow the list after it.
FREE_FROM = re.compile(
    r"(?:MILK|DAIRY|EGG|EGGS|FISH|SHELLFISH|NUT|NUTS|TREE NUT|TREE NUTS|PEANUT|PEANUTS|WHEAT|"
    r"GLUTEN|SOY|SESAME)[ -]FREE(?! RANGE)|NON-?DAIRY")
CONTAINS = re.compile(r"CONTAINS?:?\s+([^.]*)")
NOT_A_STATEMENT = re.compile(
    r"^(?:LESS|2|ONE OR|NO |NOT|ANY|OR LESS|\d|UP TO|ADDED|NATURAL|A |AN |ACTIVE|LIVE|BIO|REAL)")

# Words in a label's description that say nothing about what the food is.
PLAIN = set("""organic original classic traditional authentic premium natural all real style homestyle
old fashioned non gmo kosher low reduced less sodium fat no sugar added light lite mild medium hot
spicy extra sauce paste seasoning blend spice spices mix the and with of in a an oz fl lb g kg ml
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
mock broth stock gravy alfredo""".split())
# "Sugar free" says nothing of what the food is made of in the nine classes.
FREE_OF_NOTHING = {"sugar", "fat", "sodium", "salt", "gmo", "cholesterol", "msg", "preservative"}
NOT_A_MAKER = {"inc", "llc", "co", "company", "corp", "corporation", "ltd", "the", "usa", "us"}


class Refused(Exception):
    """The data can't be read, or the request makes no sense."""


def words(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", catalogue.fold(text).replace("\u2019", "'"))


def maker(name):
    return " ".join([word for word in words(name) if word not in NOT_A_MAKER][:3])


def declared(ingredients):
    """The classes a label declares, in its ingredient list or in a
    "Contains" statement. A statement adds to what the list shows and
    never replaces it: "natural flavor (contains mustard)" says nothing
    about the eggs listed before it."""
    text = PRECAUTION.sub(" ", ingredients.upper().replace("\u2019", "'"))
    statement = ""
    for found in CONTAINS.finditer(text):
        part = found.group(1).strip()
        if part and not NOT_A_STATEMENT.match(part):
            statement += " " + part
    listed = text
    for pattern, keys in STAND_INS:
        listed = pattern.sub(lambda found: " ".join(
            "" if any(PATTERNS[key].fullmatch(word) for key in keys) else word
            for word in found.group(0).split(" ")), listed)
    listed = FREE_FROM.sub(" ", listed)
    listed = KEEP_FIRST.sub(lambda m: m.group(1) + " ", listed)
    listed = NOT_A_CLASS.sub(" ", listed)
    return {key for key, pattern in PATTERNS.items()
            if pattern.search(listed) or pattern.search(statement)}


def is_the_food(description, brand_words, terms):
    """Whether a label is for the food itself: its description holds one
    of the terms and at most one other word that isn't a size, a brand, a
    plain descriptor, or a word of some term, and no word for another food
    or a stand-in unless a term holds that word. So the term "dark soy
    sauce" lets "dark" stand anywhere in a soy sauce's description."""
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
                return True
    return False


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


def labels_for(folder, foods):
    """{food id: [label]} for each food in {id: [term]}: one current US
    label per barcode, the newest."""
    needles = {identifier: [" ".join(words(term)) for term in terms]
               for identifier, terms in foods.items()}
    candidates = collections.defaultdict(list)
    descriptions = {}
    for row in read_rows(folder, "food.csv"):
        flat = " ".join(words(row["description"]))
        for identifier, terms in needles.items():
            if any(term and term in flat for term in terms):
                candidates[row["fdc_id"]].append(identifier)
                descriptions[row["fdc_id"]] = row["description"]
    found = {identifier: {} for identifier in foods}
    for row in read_rows(folder, "branded_food.csv"):
        if row["fdc_id"] not in candidates:
            continue
        if (row.get("market_country") != COUNTRY or row.get("discontinued_date")
                or not row.get("ingredients", "").strip()):
            continue
        date = max(row.get("modified_date", ""), row.get("available_date", ""))
        if date < CURRENT_SINCE:
            continue
        brand_words = set(words(row.get("brand_owner", "")) + words(row.get("brand_name", ""))
                          + words(row.get("subbrand_name", "")))
        for identifier in candidates[row["fdc_id"]]:
            if not is_the_food(descriptions[row["fdc_id"]], brand_words, foods[identifier]):
                continue
            key = row.get("gtin_upc") or row["fdc_id"]
            old = found[identifier].get(key)
            if old is None or (date, int(row["fdc_id"])) > (old["date"], old["record"]):
                found[identifier][key] = {
                    "record": int(row["fdc_id"]), "date": date,
                    "maker": maker(row.get("brand_owner", "")),
                    "category": row.get("branded_food_category", ""),
                    "declares": declared(row["ingredients"]),
                    "description": descriptions[row["fdc_id"]]}
    return {identifier: list(labels.values()) for identifier, labels in found.items()}


def record_of(identifier, terms, labels, date):
    """The evidence record for one food, and the labels it counted. A
    flavored snack is not the food, so only the usual store categories
    count: those that hold at least 15% of the labels."""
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


def survey(folder, foods, date=None):
    """{food id: (record, counted labels)}."""
    date = data_date(folder, date)
    for identifier, terms in foods.items():
        if not terms or any(not words(term) for term in terms):
            raise Refused(f"{identifier} needs at least one term, and every term needs a word")
    found = labels_for(folder, foods)
    return {identifier: record_of(identifier, terms, found[identifier], date)
            for identifier, terms in foods.items()}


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
        found = survey(options.data, foods, options.date)
    except (Refused, ValueError, OSError) as error:
        sys.exit(f"survey: {error}")
    for identifier, (record, counted) in found.items():
        print(summary(record))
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
