"""The catalogue's rules about what entries say: basis, sources, surveys,
names, aisles, swaps, trade names, and what must never appear
(docs/ROADMAP.md, "The checks"). tools/check.py runs them.

Python 3 standard library only.
"""

import os
import re
from urllib.parse import urlsplit

import catalogue

# Hosts a source may come from (rule 6): federal standards and agency pages,
# FoodData Central, and Codex Alimentarius.
SOURCE_HOSTS = ("ecfr.gov", "govinfo.gov", "federalregister.gov", "fda.gov", "usda.gov", "fao.org")
STANDARD_HOSTS = ("ecfr.gov", "govinfo.gov", "federalregister.gov", "fao.org")
# Trade names that must never be an entry's name or alias (rule 7). The
# names in catalogue/trade-names.json count as well.
BRANDS = ["cool whip", "crisco", "hondashi", "maldon", "nutella", "soyrizo"]
CUP_ML = 236.5882365
VOLUME = {"cup": 1, "tbsp": 16, "tsp": 48}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
LINK = re.compile(r"https?://(\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9.-]+)[^\s\"'<>)\]]*")
PRIVATE_ENDINGS = (".local", ".internal", ".lan", ".corp", ".home", ".intranet", ".localdomain")
PUBLIC_REPOSITORIES = "github.com/bits-freeware/"
SCANNED = ("catalogue", "evidence", "schemas", "docs", "tools", "tests/lines")


def is_label_record(key):
    return re.fullmatch(r"fdc-[1-9][0-9]*", key) is not None


def swap_name(swap):
    return f"{swap.get('need')}>{swap.get('use')}"


def host_of(url):
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def host_in(url, hosts):
    host = host_of(url)
    return any(host == allowed or host.endswith("." + allowed) for allowed in hosts)


def contains_run(haystack, needle):
    size = len(needle)
    return size > 0 and any(
        haystack[index:index + size] == needle for index in range(len(haystack) - size + 1))


def survey_levels(record):
    """What a survey shows, by the roadmap's thresholds: (kind, levels),
    where kind is "full", "thin", or None, and levels maps a class to
    "contains" or "may"."""
    labels, makers = record["labels"], record["makers"]
    if labels >= 10 and makers >= 5:
        kind = "full"
    elif 3 <= labels <= 9 and makers >= 3:
        kind = "thin"
    else:
        return None, {}
    levels = {}
    for allergen, count in record["classes"].items():
        if kind == "full":
            if count["labels"] * 100 >= 95 * labels:
                levels[allergen] = "contains"
            elif count["labels"] * 100 >= 5 * labels and count["makers"] >= 2:
                levels[allergen] = "may"
        elif labels >= 5 and count["labels"] == labels:
            levels[allergen] = "contains"
        else:
            levels[allergen] = "may"
    return kind, levels


class Context:
    def __init__(self, cat, report):
        self.cat = cat
        self.report = report
        self.tree = catalogue.Tree(cat.entries)
        self.names = catalogue.Names(cat.entries, self.tree)
        self.classes = cat.classes()
        self.live = [e for e in cat.entries if e.get("status") != "retired"]
        self.ingredients = [e for e in self.live if e.get("kind") == "ingredient"]

    def allergens(self, identifier):
        return self.tree.allergens(self.classes, [identifier])

    def named_in(self, entry, phrases):
        """True when one of the phrases appears as whole words in the
        entry's own name."""
        own = catalogue.words(entry.get("name", ""))
        return any(contains_run(own, catalogue.words(phrase)) for phrase in phrases)

    def survey(self, entry):
        record = self.cat.evidence.get(entry["id"])
        if record is None or is_label_record(entry["id"]):
            return None, {}
        return survey_levels(record)


def check_basis(ctx):
    for entry in ctx.cat.entries:
        identifier, basis = entry["id"], entry.get("basis")
        if entry.get("kind") != "ingredient":
            if basis is not None:
                ctx.report.fail("basis-group", identifier, "a group has no `basis`")
            continue
        if basis is None:
            ctx.report.fail("basis-missing", identifier, "an ingredient states its `basis`")
            continue
        if basis == "unknown":
            continue
        for key in ("parentId", "alsoUnder", "contains", "mayContain"):
            listed = [entry[key]] if key == "parentId" and key in entry else \
                catalogue.strings(entry, key)
            for item in listed:
                if ctx.cat.by_id.get(item, {}).get("basis") == "unknown":
                    ctx.report.fail("unknown-used", identifier,
                                    f"`{key}` names {item!r}, whose basis is unknown and which "
                                    "the build leaves out", item)
        if basis == "defined":
            contents = catalogue.strings(entry, "contains")
            by_name = contents and all(
                ctx.named_in(entry, catalogue.names(ctx.cat.by_id[item])) for item in contents)
            cited = any(host_in(s["url"], STANDARD_HOSTS) for s in entry.get("sources", []))
            if not cited and not by_name:
                ctx.report.fail("defined-unsourced", identifier,
                                "a `defined` entry cites the standard that defines it, unless "
                                "its own name names everything it contains")
        if basis == "surveyed":
            record = ctx.cat.evidence.get(identifier)
            if record is None:
                ctx.report.fail("survey-missing", identifier, f"no evidence/{identifier}.json")
                continue
            kind, levels = survey_levels(record)
            found = ctx.allergens(identifier)
            if record["id"] != identifier:
                ctx.report.fail("survey-disagrees", identifier, "the record is for another entry")
            if kind is None:
                ctx.report.fail("survey-disagrees", identifier,
                                "too few labels or makers for even a thin survey")
            for allergen, level in sorted(levels.items()):
                if found.get(allergen) is None or (level == "contains"
                                                   and found[allergen] != "contains"):
                    ctx.report.fail(
                        "survey-disagrees", identifier,
                        f"the survey shows {allergen} at the `{level}` level, and the entry "
                        "doesn't say so", allergen)
            if kind == "thin" and not found:
                ctx.report.fail("survey-disagrees", identifier,
                                "a thin survey can't clear a food; with no warning it stays "
                                "`unknown`")


def check_sources(ctx):
    for entry in ctx.cat.entries:
        identifier = entry["id"]
        sources = entry.get("sources", [])
        claims = {source["claim"] for source in sources}
        kind, levels = ctx.survey(entry) if entry.get("basis") == "surveyed" else (None, {})
        shown = {allergen for allergen, level in levels.items() if level == "contains"}
        for source in sources:
            if not host_in(source["url"], SOURCE_HOSTS):
                ctx.report.fail("source-unlisted", identifier,
                                f"{source['url']} isn't a source the roadmap allows (rule 6)",
                                source["url"])
            claim, _, what = source["claim"].partition(":")
            stated = True
            if claim in ("contains", "mayContain"):
                stated = what in catalogue.strings(entry, claim)
            elif claim in ("allergen", "allergen-may"):
                key = "nodes" if claim == "allergen" else "mayNodes"
                stated = any(a["id"] == what and identifier in catalogue.strings(a, key)
                             for a in ctx.classes)
            if not stated:
                ctx.report.fail("source-claim", identifier,
                                f"a source backs `{source['claim']}`, which the catalogue "
                                "doesn't say of this entry", source["claim"])
        for item in catalogue.strings(entry, "contains"):
            held = ctx.cat.by_id[item]
            by_survey = bool(shown & set(ctx.allergens(item)))
            if (f"contains:{item}" not in claims and not by_survey
                    and not ctx.named_in(entry, catalogue.names(held))):
                ctx.report.fail("source-missing", identifier,
                                f"`contains` {item!r} needs a source: it isn't named in the "
                                "entry's own name", f"contains:{item}")
        seen = set()
        for weight in entry.get("weights", []):
            key = (weight["unit"], weight.get("size"), weight.get("form"))
            if key in seen:
                ctx.report.fail("weight", identifier,
                                "two weights have the same unit, size, and form", weight["unit"])
            seen.add(key)
            if weight["unit"] in VOLUME:
                density = float(weight["grams"]) * VOLUME[weight["unit"]] / CUP_ML
                if not 0.05 <= density <= 2.0:
                    ctx.report.warn("density", identifier,
                                    f"{weight['grams']} g a {weight['unit']} is {density:.3f} g/ml")
    for allergen in ctx.classes:
        if not host_in(ctx.cat.allergens["source"]["url"], SOURCE_HOSTS):
            ctx.report.fail("source-unlisted", catalogue.ALLERGENS, "the table's source isn't a "
                            "source the roadmap allows", "source")
        for item in catalogue.strings(allergen, "nodes"):
            entry = ctx.cat.by_id[item]
            if entry.get("kind") != "ingredient" or entry.get("basis") == "whole":
                continue
            _, levels = ctx.survey(entry) if entry.get("basis") == "surveyed" else (None, {})
            claims = {source["claim"] for source in entry.get("sources", [])}
            if (f"allergen:{allergen['id']}" not in claims
                    and levels.get(allergen["id"]) != "contains"
                    and not ctx.named_in(entry, [allergen["id"], allergen["name"]])):
                ctx.report.fail("source-missing", item,
                                f"it is listed as holding {allergen['id']}, and that needs a "
                                "source: a made food's allergen isn't taken on trust",
                                f"allergen:{allergen['id']}")


def check_names(ctx):
    owners = {}
    for entry in ctx.ingredients:
        for name in catalogue.names(entry):
            key = tuple(catalogue.words(name))
            if key and entry["id"] not in owners.setdefault(key, []):
                owners[key].append(entry["id"])
        if entry["id"] in catalogue.strings(entry, "aliases"):
            ctx.report.fail("alias-is-id", entry["id"], "an alias is the entry's own ID")
    brands = [(brand, catalogue.words(brand)) for brand in BRANDS]
    for line in ctx.cat.trade_name_lines():
        key = tuple(catalogue.words(line["name"]))
        brands.append((line["name"], list(key)))
        if line["entry"] not in owners.setdefault(key, []):
            owners[key].append(line["entry"])
    for key, identifiers in sorted(owners.items()):
        if len(identifiers) > 1:
            for identifier in identifiers:
                ctx.report.fail("name-clash", identifier,
                                f"{' '.join(key)!r} is also a name of "
                                f"{', '.join(i for i in identifiers if i != identifier)}",
                                " ".join(key))
    for entry in ctx.cat.entries:
        for name in catalogue.names(entry):
            folded = catalogue.words(name)
            for brand, key in brands:
                if contains_run(folded, key):
                    ctx.report.fail("brand-name", entry["id"],
                                    f"{name!r} holds the trade name {brand!r}; trade names go "
                                    "in catalogue/trade-names.json", name)
    for entry in ctx.ingredients:
        own = {tuple(catalogue.words(name)) for name in catalogue.names(entry)}
        for name in catalogue.names(entry):
            raw = [w for w in re.split(r"[^\w'-]+", catalogue.fold(name)) if w]
            if not raw or catalogue.singular(raw[-1]) != raw[-1]:
                continue
            head = [catalogue.singular(word) for word in raw[:-1]]
            for plural in catalogue.plural_guesses(raw[-1]):
                folded = catalogue.singular(plural)
                if folded != raw[-1] and tuple(head + [folded]) not in own:
                    ctx.report.warn("plural", entry["id"],
                                    f"{' '.join(raw[:-1] + [plural])!r} folds to "
                                    f"{folded!r}, not {raw[-1]!r}; list it as an alias")


def check_rest(ctx):
    for entry in ctx.cat.entries:
        identifier = entry["id"]
        retired = entry.get("status") == "retired"
        if retired != ("replacedBy" in entry):
            ctx.report.fail("retired", identifier, "a retired entry, and only one, names its "
                            "replacement in `replacedBy`")
        elif retired:
            replacement = ctx.cat.by_id.get(entry["replacedBy"], {})
            if "aliases" in entry or replacement.get("status") == "retired" or not replacement:
                ctx.report.fail("retired", identifier, "a retired entry keeps no aliases and is "
                                "replaced by an entry that exists and isn't retired")
        if entry.get("kind") == "ingredient" and not retired:
            current, steps = entry, 0
            while current is not None and "aisle" not in current and steps < 50:
                current = ctx.cat.by_id.get(current.get("parentId"))
                steps += 1
            if current is None or "aisle" not in current:
                ctx.report.fail("aisle-missing", identifier, "neither it nor a first parent "
                                "above it has an aisle")
    for swap in ctx.cat.swaps():
        allowed = set()
        for item in [swap["need"], swap["use"]] + catalogue.strings(swap, "with"):
            allowed.add(item)
            allowed.update(ctx.tree.ancestors(item))
            allowed.update(e["id"] for e in ctx.cat.entries if ctx.tree.is_a(e["id"], item))
        for item in ctx.names.find(swap["note"]):
            if item not in allowed:
                ctx.report.fail("swap-note", swap_name(swap),
                                f"the note names {item!r}, which is in neither `use` nor `with`",
                                item)
    for line in ctx.cat.trade_name_lines():
        key = "fdc-" + line["record"].split(":")[1]
        record = ctx.cat.evidence.get(key)
        if record is None:
            ctx.report.fail("trade-name-record", line["name"],
                            f"no evidence/{key}.json for the record that was checked")
            continue
        found = ctx.allergens(line["entry"])
        for allergen in record["declares"]:
            if allergen not in found:
                ctx.report.fail("trade-name-cover", line["name"],
                                f"its record declares {allergen}, and {line['entry']!r} neither "
                                "holds nor may hold it", allergen)
        if line["since"] > ctx.cat.version:
            ctx.report.fail("since", line["name"], "`since` is past the catalogue's version")
    names = [catalogue.words(line["name"]) for line in ctx.cat.trade_name_lines()]
    if names != sorted(names):
        ctx.report.fail("order", catalogue.TRADE_NAMES, "trade names are kept in order of name")
    if [a["id"] for a in ctx.classes] != catalogue.CLASSES:
        ctx.report.fail("order", catalogue.ALLERGENS, "the classes are out of their order")


def check_all(cat, report):
    ctx = Context(cat, report)
    check_basis(ctx)
    check_sources(ctx)
    check_names(ctx)
    check_rest(ctx)


def check_private(root, report):
    """No email address and no link to a private place, in any file the
    catalogue publishes."""
    top = [(root, [], [n for n in sorted(os.listdir(root)) if n.endswith(".md")])]
    walks = [os.walk(os.path.join(root, folder)) for folder in SCANNED]
    for directory, _, files in top + [step for walk in walks for step in walk]:
        for name in sorted(files):
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            try:
                with open(path, encoding="utf-8") as handle:
                    text = handle.read()
            except (UnicodeDecodeError, OSError):
                continue
            for match in EMAIL.finditer(text):
                report.fail("email", relative, "an email address appears", match.group(0))
            for match in LINK.finditer(text):
                link = match.group(0)
                host = host_of(link)
                private = (
                    "." not in host or host.endswith(PRIVATE_ENDINGS)
                    or re.fullmatch(r"[0-9.]+|\[.*\]", host) is not None
                    or (host == "github.com"
                        and not link.lower().split("://", 1)[1].startswith(PUBLIC_REPOSITORIES)))
                if private:
                    report.fail("private-link", relative,
                                f"{link} is not a public place this catalogue may link to",
                                link)
