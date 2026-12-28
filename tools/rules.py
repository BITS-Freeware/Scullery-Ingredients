"""The catalogue's rules about what entries say: basis, sources, surveys,
names, aisles, swaps, trade names, and what must never appear
(docs/ROADMAP.md, "The checks"). tools/check.py runs them.

Python 3 standard library only.
"""

import collections
import datetime
import os
import re
from urllib.parse import urlsplit

import catalogue

# Where a source may come from (rule 6): the federal standards of identity,
# Codex Alimentarius, and a federal agency's own pages, for the fact they
# state. FoodData Central is not here: a weight cites a food's number, and
# a label survey is a record in evidence/.
AGENCY_HOSTS = ("ecfr.gov", "govinfo.gov", "federalregister.gov", "fda.gov", "fsis.usda.gov",
                "ams.usda.gov")
# Where the regulations and notices themselves are published. A page there
# can be a standard of identity under an address the checker doesn't know,
# so none of them can say that a part is its food. An agency's own copy of
# the regulations is the same text: its address says "cfr".
REGULATION_HOSTS = ("ecfr.gov", "govinfo.gov", "federalregister.gov")
REGULATION_COPY = re.compile(r"cfr", re.IGNORECASE)


def is_regulation(url):
    """True for a page of the regulations or the Federal Register, on
    their own sites or copied on an agency's."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return True
    return (host_in(url, REGULATION_HOSTS)
            or REGULATION_COPY.search(parts.netloc + parts.path + "?" + parts.query) is not None)
# A Codex standard: its page in the list of standards, or the standard's
# own file, whose name starts CXS.
CODEX = re.compile(r"/fao-who-codexalimentarius/(codex-texts|sh-proxy)/|/CXS_[0-9]")
# A standard of identity is one section of the federal regulations: in 21
# CFR parts 130 to 169, in 9 CFR part 319, or, for wine and distilled
# spirits, in 27 CFR part 4, subpart C (sections 4.20 to 4.28) and part 5,
# subpart I (sections 5.141 to 5.166). A part or a subpart is no standard:
# it doesn't say which food. Nor are the sections on declaring allergens,
# 4.32a and 5.82, which are in other subparts.
SECTION = re.compile(
    r"^/(current|on/[0-9]{4}-[0-9]{2}-[0-9]{2})/title-(?P<title>[0-9]+)/(?P<above>.*/)?"
    r"section-(?P<part>[0-9]+)\.(?P<number>[0-9]+)(?P<letter>[a-z]?)$")
ABOVE = r"(chapter-[IVX]+/subchapter-[A-Z]/)?part-%s/(subpart-(?P<subpart>[A-Z]+)/)?"
WINE, SPIRIT = "wine", "spirit"
WINE_MAY_HOLD = ("egg", "milk", "fish")
# Trade names that must never be an entry's name or alias (rule 7). The
# names in catalogue/trade-names.json count as well.
BRANDS = ["cool whip", "crisco", "hondashi", "maldon", "nutella", "soyrizo"]
# Words nobody writes in the plural, so the plural warning would only be
# noise. A reviewer adds a word here with the pull request that meets it.
NO_PLURAL = {"agave", "asparagus", "brie", "couscous", "fraiche", "leche", "merguez", "ponzu",
             "roe", "schmaltz", "shoyu", "tofu"}
ESTABLISHED = ("whole", "defined", "surveyed")
# Survey terms known to read as less than their survey shows, with reasons.
TERMS = "tests/survey-terms.json"
# Parents that stay without a warning their kinds may hold, with reasons.
PARENTS = "tests/parent-reasons.json"
CUP_ML = 236.5882365
VOLUME = {"cup": 1, "tbsp": 16, "tsp": 48}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
NOT_EMAIL = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")  # icon@2x.png
LINK = re.compile(r"https?://(\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9.-]+)[^\s\"'<>)\]]*", re.IGNORECASE)
PRIVATE_ENDINGS = (".local", ".internal", ".lan", ".corp", ".home", ".intranet", ".localdomain")
# Places that are private unless shown otherwise: shared documents, chat,
# and trackers.
PRIVATE_HOSTS = ("docs.google.com", "drive.google.com", "slack.com", "notion.so", "atlassian.net",
                 "linear.app", "sharepoint.com", "zoom.us", "trello.com", "airtable.com",
                 "discord.com", "asana.com")
# The same places written with no https:// in front.
BARE_PRIVATE = re.compile(
    r"(?<![\w./-])([a-z0-9-]+\.)*(" + "|".join(re.escape(h) for h in PRIVATE_HOSTS) + r")/\S*",
    re.IGNORECASE)
PUBLIC_REPOSITORIES = ("github.com/bits-freeware/", "github.com/actions/")
NOT_SCANNED = (".git", "dist", "tests/broken")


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


def path_of(url):
    try:
        return urlsplit(url).path
    except ValueError:
        return ""


def is_codex(url):
    return host_in(url, ("fao.org",)) and CODEX.search(path_of(url)) is not None


def standard_of(url):
    """Which kind of standard of identity this page is: "codex", "food",
    "wine", or "spirit", or None when it is no one standard."""
    if is_codex(url):
        # The standard's own file, or the Codex site's link to that file.
        named = re.search(r"/CXS_[0-9]", path_of(url)) or (
            "/sh-proxy/" in path_of(url) and re.search(r"CXS_[0-9]", urlsplit(url).query))
        return "codex" if named else None
    found = SECTION.match(path_of(url)) if host_in(url, ("ecfr.gov",)) else None
    if not found:
        return None
    title, part, number = (int(found[key]) for key in ("title", "part", "number"))
    above = re.fullmatch(ABOVE % part, found["above"]) if found["above"] else None
    if found["above"] and not above:
        return None
    subpart = above["subpart"] if above else None
    if title == 27 and found["letter"]:
        return None
    if title == 21 and 130 <= part <= 169:
        # Subpart A of these parts holds definitions and general rules, in
        # sections numbered below 100. The standards start at 100.
        return None if subpart == "A" or number < 100 else "food"
    if (title, part) == (9, 319):
        return "food"
    if (title, part) == (27, 4) and 20 <= number <= 28 and subpart in (None, "C"):
        return WINE
    if (title, part) == (27, 5) and 141 <= number <= 166 and subpart in (None, "I"):
        return SPIRIT
    return None


def is_drink_standard(url, kind):
    """The federal standard for wine (WINE) or distilled spirits (SPIRIT)."""
    return standard_of(url) == kind


def is_standard(url):
    """One federal standard of identity, by its section, or one Codex
    standard."""
    return standard_of(url) is not None


def is_allowed_source(url):
    return is_codex(url) or host_in(url, AGENCY_HOSTS)


def is_date(text):
    try:
        datetime.date.fromisoformat(text)
        return True
    except ValueError:
        return False


def contains_run(haystack, needle):
    size = len(needle)
    return size > 0 and any(
        haystack[index:index + size] == needle for index in range(len(haystack) - size + 1))


SMALL = 20  # a full survey of fewer labels keeps every class a label declares


def survey_levels(record):
    """What a survey shows, by the roadmap's thresholds: (kind, levels),
    where kind is "full", "thin", or None, and levels maps a class to
    "contains" or "may". A record too small to be even a thin survey
    supports no basis, and still adds every warning its labels show: only
    a full survey can ever say less."""
    labels, makers = record["labels"], record["makers"]
    kind = None
    if labels >= 10 and makers >= 5:
        kind = "full"
    elif labels >= 3 and makers >= 3:
        # Too few labels, or many labels from only 3 or 4 makers.
        kind = "thin"
    levels = {}
    for allergen, count in record["classes"].items():
        if kind == "full":
            if count["labels"] * 100 >= 95 * labels:
                levels[allergen] = "contains"
            elif count["labels"] and (labels < SMALL or (
                    count["labels"] * 100 >= 5 * labels and count["makers"] >= 2)):
                # Under 20 labels one label is already over 5%, and the
                # survey is too small for one maker's label to be set aside.
                levels[allergen] = "may"
        elif labels >= 5 and makers >= 3 and count["labels"] == labels:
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
        self.live = [e for e in cat.entries if e.get("status") != "retired"]
        self.ingredients = [e for e in self.live if e.get("kind") == "ingredient"]
        # An entry whose basis is unknown is built like any other, with its
        # names and its warnings, and the app reports its line as one it
        # couldn't check. Its warnings count. What it holds beyond them isn't
        # known, so no entry with an established basis may lean on it.
        self.unknown = {e["id"] for e in cat.entries if e.get("basis") == "unknown"}

    def allergens(self, identifier):
        """What the built entry holds, as the app works it out."""
        return self.tree.allergens(self.cat.classes(), [identifier])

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

    def references(self, entry):
        """Every other entry this one names, with the field that names it."""
        found = [("parentId", entry["parentId"])] if "parentId" in entry else []
        found += [("replacedBy", entry["replacedBy"])] if "replacedBy" in entry else []
        for key in ("alsoUnder", "contains", "mayContain"):
            found += [(key, item) for item in catalogue.strings(entry, key)]
        return found


def check_drink(ctx, entry):
    """A standard for wine or spirits says what the drink is, and not all
    it was made with, and the maker needn't declare an allergen. So it
    never shows that a drink holds none: a wine warns of what wine is
    fined with, and a spirit with no warning at all is shown to the
    reviewer."""
    cited = [source["url"] for source in entry.get("sources", [])
             if source["claim"].split(":")[0] in ("made-of", "contains")]
    found = ctx.allergens(entry["id"])
    if any(is_drink_standard(url, WINE) for url in cited):
        for allergen in WINE_MAY_HOLD:
            if allergen not in found:
                ctx.report.fail("wine-fining", entry["id"],
                                f"a wine may be fined with {allergen}, and its standard doesn't "
                                "show otherwise; say `mayContain`", allergen)
    elif any(is_drink_standard(url, SPIRIT) for url in cited) and not found:
        ctx.report.warn("spirit-clear", entry["id"],
                        "a distilled spirit with no warning at all: its standard says what it "
                        "is, and not everything added to it, as in a cream liqueur; confirm "
                        "that it holds none of the nine")


def check_basis(ctx):
    for entry in ctx.cat.entries:
        identifier, basis = entry["id"], entry.get("basis")
        if basis in ESTABLISHED:
            # Whatever it contains or may contain, at any remove: through
            # another entry or a group as much as in its own lists.
            for item in sorted((ctx.tree.contents(identifier)[1] - {identifier}) & ctx.unknown):
                ctx.report.fail("unknown-used", identifier,
                                f"it contains or may contain {item!r}, whose basis is unknown: "
                                f"what that holds isn't established, so a `{basis}` entry "
                                "can't lean on it", item)
        if entry.get("kind") != "ingredient":
            if basis is not None:
                ctx.report.fail("basis-group", identifier, "a group has no `basis`")
            continue
        if basis is None:
            ctx.report.fail("basis-missing", identifier, "an ingredient states its `basis`")
        if basis == "whole" and "contains" in entry:
            # One exception: a plain part of one food, such as egg yolk,
            # names that food. Its own name says so, or a federal agency's
            # page does, cited for that `contains` (chipotle is a smoked
            # jalapeño). The checker can't see whether the part was only cut,
            # separated, or dried, or whether the page says what the entry
            # claims, so it warns and a reviewer reads. A standard of identity
            # is no such page: it is the recipe of a made food. The checker
            # knows a standard only by one form of its address, so no page of
            # the regulations or the Federal Register counts here at all.
            contents = catalogue.strings(entry, "contains")
            of = ctx.cat.by_id.get(contents[0]) if len(contents) == 1 else None
            by_page = of is not None and any(
                source["claim"] == f"contains:{contents[0]}"
                and host_in(source["url"], AGENCY_HOSTS)
                and not is_regulation(source["url"])
                and not is_standard(source["url"])
                for source in entry.get("sources", []))
            if (of is None or of.get("basis") != "whole"
                    or not (by_page or ctx.named_in(entry, catalogue.names(of)))):
                ctx.report.fail("whole-contains", identifier,
                                "a `whole` entry is one food. It may name the one `whole` "
                                "food it is a part of, when its own name names that food "
                                "too or a federal agency's page, cited for that `contains`, "
                                "says so (the regulations and their standards are no such page); an "
                                "entry that contains anything else is a made food")
            else:
                how = ("the cited page says it is that food, and that it "
                       if by_page and not ctx.named_in(entry, catalogue.names(of)) else "it ")
                ctx.report.warn("whole-part", identifier,
                                f"`whole`, and it contains {contents[0]!r}: confirm that {how}"
                                "is only cut, separated, or dried from that one food, or "
                                "smoked with nothing added if it is a plant. A food "
                                "that is ground, pressed, rendered, or mixed is a made food")
        if basis == "whole" and "mayContain" in entry:
            ctx.report.fail("whole-may", identifier,
                            "a `whole` entry is one food, so nothing else may be in it; an "
                            "entry that may contain something is a made food or a general one")
        if basis == "defined":
            # A name can back a `contains`. It never shows that a made food
            # holds nothing else, so a name alone defines nothing.
            cited = any(
                is_standard(source["url"])
                and source["claim"].split(":")[0] in ("made-of", "contains")
                for source in entry.get("sources", []))
            if not cited:
                ctx.report.fail("defined-unsourced", identifier,
                                "a `defined` entry cites the standard that defines it, by its "
                                "section or by the Codex standard's own file, with a `made-of` "
                                "or `contains` claim; a whole part is no standard, nor is its "
                                "own name, "
                                "and a made food with neither a standard nor a survey stays "
                                "`unknown`")
            check_drink(ctx, entry)
        if basis == "surveyed" and identifier not in ctx.cat.evidence:
            ctx.report.fail("survey-missing", identifier, f"no evidence/{identifier}.json")
    for swap in ctx.cat.swaps():
        for item in [swap["need"], swap["use"]] + catalogue.strings(swap, "with"):
            if item in ctx.unknown:
                ctx.report.fail("unknown-used", swap_name(swap),
                                f"it names {item!r}, whose basis is unknown: no swap offers "
                                "a food whose contents aren't established", item)


def check_evidence(ctx):
    """Every record in evidence/ makes sense, and every entry with a survey
    says at least what the survey shows, whatever its basis."""
    for key, record in sorted(ctx.cat.evidence.items()):
        path = f"{catalogue.EVIDENCE}/{key}.json"
        if not is_date(record["dataDate"]):
            ctx.report.fail("date", path, f"{record['dataDate']!r} is not a date")
        if is_label_record(key):
            if record["record"] != "fdc:" + key[4:]:
                ctx.report.fail("evidence-record", path, "the record's number isn't the file's")
            continue
        labels, makers = record["labels"], record["makers"]
        counts = record["classes"].values()
        if (record["id"] != key or makers > labels or len(record["records"]) != labels
                or any(c["labels"] > labels or c["makers"] > makers for c in counts)
                or any(c["makers"] > c["labels"] for c in counts)):
            ctx.report.fail("evidence-record", path,
                            "the record doesn't add up: its ID is the file's name, it lists one "
                            "record per label, and no count is larger than its total")
            continue
        entry = ctx.cat.by_id.get(key)
        if entry is None or entry.get("kind") != "ingredient":
            ctx.report.fail("evidence-record", path, "the survey is for no ingredient here")
            continue
        basis = entry.get("basis")
        if basis == "whole":
            ctx.report.fail("survey-disagrees", key,
                            "a food with a label survey is a made food, and never `whole`")
        kind, levels = survey_levels(record)
        found = ctx.allergens(key)
        if basis == "surveyed" and kind is None:
            ctx.report.fail("survey-disagrees", key,
                            "too few labels or makers for even a thin survey, which takes "
                            "3 labels from 3 makers")
        for allergen, level in sorted(levels.items()):
            if found.get(allergen) is None or (level == "contains"
                                               and found[allergen] != "contains"):
                ctx.report.fail("survey-disagrees", key,
                                f"the survey shows {allergen} at the `{level}` level, and the "
                                "entry doesn't say so", allergen)
        if basis == "surveyed" and kind == "thin" and not found:
            ctx.report.fail("survey-disagrees", key,
                            "a thin survey can't clear a food; with no warning it stays "
                            "`unknown`")


def listed_terms(ctx):
    """The survey terms that are known to read as less than their survey
    shows, each with its written reason: {(entry, term): reason}. A file
    that can't be read as such a list is a failure, and counts as empty."""
    path = os.path.join(ctx.cat.root, TERMS)
    if not os.path.isfile(path):
        return {}
    try:
        rows = catalogue.read_json(path)["terms"]
        found = {(row["entry"], row["term"]): row["reason"] for row in rows}
        good = (len(found) == len(rows) and all(set(row) == {"entry", "term", "reason"}
                                               for row in rows)
                and all(isinstance(part, str) for key in found for part in key))
    except (OSError, ValueError, KeyError, TypeError):
        good = False
    if not good:
        ctx.report.fail("survey-term-listed", TERMS,
                        "the list is {\"terms\": [{entry, term, reason}]}, with each term "
                        "of an entry listed once")
        return {}
    return found


def check_survey_terms(ctx):
    """Each term of a survey on file, read as a recipe line, warns of at
    least what the survey shows. A cook writes the same words the labels
    carry, so a term that reads as another entry can hide what the survey
    found: "extra hot horseradish" read as the plain root while the jar's
    survey showed egg. One that falls short is a warning, cleared by a
    written reason in tests/survey-terms.json, and a listing that clears
    nothing is a failure, so the list can't outlive its reasons."""
    listed = listed_terms(ctx)
    short = set()
    for key, record in sorted(ctx.cat.evidence.items()):
        entry = ctx.cat.by_id.get(key)
        if is_label_record(key) or entry is None or entry.get("kind") != "ingredient":
            continue
        _, levels = survey_levels(record)
        for term in record.get("terms", []):
            if not isinstance(term, str):
                continue
            read = [identifier for _, _, identifier
                    in ctx.names.read_words(catalogue.words(term))]
            held = ctx.tree.allergens(ctx.cat.classes(), read)
            lacking = sorted(allergen for allergen, level in levels.items()
                             if held.get(allergen) is None
                             or (level == "contains" and held[allergen] != "contains"))
            if not lacking:
                continue
            short.add((key, term))
            reason = listed.get((key, term))
            if reason is None:
                ctx.report.warn("survey-term", key,
                                f"the survey's term “{term}”, read as a recipe line, is "
                                f"{', '.join(read) or 'nothing'} and warns of less than the "
                                f"survey shows ({', '.join(lacking)}): give the entry that "
                                f"name, or list the term in {TERMS} with the reason")
            elif not isinstance(reason, str) or not reason.strip():
                ctx.report.fail("survey-term-listed", key,
                                f"the term “{term}” is listed in {TERMS} with no reason", term)
    for key, term in sorted(set(listed) - short):
        ctx.report.fail("survey-term-listed", key,
                        f"the term “{term}” is listed in {TERMS}, and it isn't a term of "
                        "that entry's survey that reads as less than the survey shows; take "
                        "the listing out", term)


def check_survey_names(ctx):
    """Each name of a surveyed entry is a term of its survey. A survey
    shows what the labels under its terms hold and nothing of a name it
    never looked for: "bacon bits" was a name of bacon and no term of its
    survey, and the jars declare soy. One warning for each entry lists the
    names, for the writer to add as terms and run the survey again."""
    def key(text):
        return tuple(catalogue.words(text.replace("-", " ")))

    def forms(name):
        """The name as folded, and its plurals as folded: "olives" folds to
        a word that "olive" doesn't, and a label says "olives"."""
        words = name.replace("-", " ").split()
        return {key(name)} | {key(" ".join(words[:-1] + [plural]))
                              for plural in catalogue.plural_guesses(words[-1])}
    for identifier, record in sorted(ctx.cat.evidence.items()):
        entry = ctx.cat.by_id.get(identifier)
        if (is_label_record(identifier) or entry is None
                or entry.get("basis") != "surveyed"):
            continue
        terms = {key(term) for term in record.get("terms", []) if isinstance(term, str)}
        missing = [name for name in catalogue.names(entry)
                   if name.strip() and not forms(name) & terms]
        if missing:
            # Every name is in the message, since a warning is new on a
            # pull request only when its words differ from those on main.
            ctx.report.warn("survey-name", identifier,
                            f"{len(missing)} of its names "
                            + ("isn't a term" if len(missing) == 1 else "aren't terms")
                            + " of its survey "
                            f"({', '.join(repr(name) for name in missing)}): "
                            "the survey never looked for labels sold under a name that "
                            "isn't a term, so it can't show what such a name holds; add "
                            "each to the terms and run the survey again")


def check_whole_kinds(ctx):
    """A `whole` entry under a `whole` parent says no `contains`, so the
    rule for plain parts never sees it: an egg noodle under egg would pass.
    One warning for each such parent lists its `whole` children, for the
    reviewer to read."""
    kinds = collections.defaultdict(list)
    for entry in ctx.cat.entries:
        if entry.get("kind") != "ingredient" or entry.get("basis") != "whole":
            continue
        for parent in catalogue.parents(entry):
            above = ctx.cat.by_id.get(parent)
            if (above is not None and above.get("kind") == "ingredient"
                    and above.get("basis") == "whole"):
                kinds[parent].append(entry["id"])
    for parent, children in sorted(kinds.items()):
        ctx.report.warn("whole-kind", parent,
                        f"`whole`, with {len(children)} `whole` "
                        f"{'entry' if len(children) == 1 else 'entries'} under it "
                        f"({', '.join(children)}): confirm that each is a kind or a cut "
                        "of it with nothing added. A food made from it is a made food, "
                        "however it is filed")


def check_sources(ctx):
    for entry in ctx.cat.entries:
        identifier = entry["id"]
        sources = entry.get("sources", [])
        claims = {source["claim"] for source in sources}
        _, levels = ctx.survey(entry) if entry.get("basis") == "surveyed" else (None, {})
        shown = {allergen for allergen, level in levels.items() if level == "contains"}
        for source in sources:
            if not is_allowed_source(source["url"]):
                ctx.report.fail("source-unlisted", identifier,
                                f"{source['url']} isn't a source the roadmap allows (rule 6)",
                                source["url"])
            if not is_date(source["read"]):
                ctx.report.fail("date", identifier, f"{source['read']!r} is not a date")
            claim, _, what = source["claim"].partition(":")
            stated = True
            if claim in ("contains", "mayContain"):
                stated = what in catalogue.strings(entry, claim)
            elif claim in ("allergen", "allergen-may"):
                key = "nodes" if claim == "allergen" else "mayNodes"
                stated = any(a["id"] == what and identifier in catalogue.strings(a, key)
                             for a in ctx.cat.classes())
            if not stated:
                ctx.report.fail("source-claim", identifier,
                                f"a source backs `{source['claim']}`, which the catalogue "
                                "doesn't say of this entry", source["claim"])
        for item in catalogue.strings(entry, "contains"):
            # A survey backs a `contains` only when the item holds a class
            # the labels all but always declare, and brings no other class.
            brings = ctx.allergens(item)
            by_survey = bool(brings) and all(
                level == "contains" and allergen in shown for allergen, level in brings.items())
            if (f"contains:{item}" not in claims and not by_survey
                    and not ctx.named_in(entry, catalogue.names(ctx.cat.by_id[item]))):
                ctx.report.fail("source-missing", identifier,
                                f"`contains` {item!r} needs a source: it isn't named in the "
                                "entry's own name", f"contains:{item}")
        seen, volumes = set(), set()
        for weight in entry.get("weights", []):
            key = (weight["unit"], weight.get("size"), weight.get("form"))
            volume = weight["unit"] in VOLUME
            if key in seen or (volume and key[1:] in volumes):
                ctx.report.fail("weight", identifier,
                                "two weights have the same unit, size, and form, or two volume "
                                "units give a weight for one form", weight["unit"])
            seen.add(key)
            if float(weight["grams"]) <= 0:
                ctx.report.fail("weight", identifier, "a weight is more than nothing",
                                weight["unit"])
            elif volume:
                volumes.add(key[1:])
                density = float(weight["grams"]) * VOLUME[weight["unit"]] / CUP_ML
                if not 0.05 <= density <= 2.0:
                    ctx.report.warn("density", identifier,
                                    f"{weight['grams']} g a {weight['unit']} is {density:.3f} g/ml")
    table = ctx.cat.allergens["source"]
    if not is_allowed_source(table["url"]):
        ctx.report.fail("source-unlisted", catalogue.ALLERGENS,
                        "the table's source isn't a source the roadmap allows", "source")
    if not is_date(table["checked"]):
        ctx.report.fail("date", catalogue.ALLERGENS, f"{table['checked']!r} is not a date")
    for allergen in ctx.cat.classes():
        for item in catalogue.strings(allergen, "nodes"):
            entry = ctx.cat.by_id[item]
            # An `unknown` entry keeps the warnings it has on belief.
            if (entry.get("kind") != "ingredient" or entry.get("basis") == "whole"
                    or item in ctx.unknown):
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


def check_may_restated(ctx, started):
    """A new entry under a parent that says `mayContain` says of each item
    whether it holds it: children don't inherit `mayContain`, so silence
    would drop the warning. Naming a narrower food isn't enough, since it
    may lack what the broader one brings. A full survey on file answers
    for the entry instead. A new entry under an `exactMayNodes` parent
    gets a warning when it holds none of that class."""
    exact = {}
    for allergen in ctx.cat.classes():
        for item in catalogue.strings(allergen, "exactMayNodes"):
            exact.setdefault(item, []).append(allergen["id"])
    for entry in ctx.cat.entries:
        identifier = entry["id"]
        if identifier in started:
            continue
        certain, roots, _ = ctx.tree.contents(identifier)
        surveyed = ctx.survey(entry)[0] == "full"
        found = ctx.allergens(identifier)
        for ancestor in ctx.tree.ancestors(identifier):
            for item in catalogue.strings(ctx.cat.by_id.get(ancestor, {}), "mayContain"):
                if item not in certain and item not in roots and not surveyed:
                    ctx.report.fail("may-dropped", identifier,
                                    f"{ancestor!r} may contain {item!r}; say `contains` or "
                                    "`mayContain` of it here too, or the warning is lost", item)
            for allergen in exact.get(ancestor, []):
                if allergen not in found and not surveyed:
                    ctx.report.warn("exact-may-child", identifier,
                                    f"plain {ancestor!r} may hold {allergen}, and this entry "
                                    "under it says nothing of it; confirm that it holds none")


def check_names(ctx):
    owners = {}
    for entry in ctx.ingredients:
        own = {tuple(catalogue.words(name)) for name in catalogue.names(entry)}
        for name in catalogue.names(entry):
            key = tuple(catalogue.words(name))
            if not key or "" in key:
                ctx.report.fail("name-empty", entry["id"], f"{name!r} has no words to match",
                                name)
                continue
            if any(kind == "mark" for kind, _ in catalogue.split_words(name)):
                ctx.report.fail("name-mark", entry["id"],
                                f"{name!r} holds a mark at which the app ends a name, so no "
                                "line would ever read as it", name)
            if entry["id"] not in owners.setdefault(key, []):
                owners[key].append(entry["id"])
            spaced = re.sub(r"(?<=\w)[-'\u2019](?=\w)", " ", name)
            if spaced != name and tuple(catalogue.words(spaced)) not in own:
                ctx.report.warn("spelling", entry["id"],
                                f"{name!r} has a hyphen or an apostrophe; list {spaced!r} as "
                                "an alias too")
        if entry["id"] in catalogue.strings(entry, "aliases"):
            ctx.report.fail("alias-is-id", entry["id"], "an alias is the entry's own ID")
    brands = [(brand, catalogue.words(brand)) for brand in BRANDS]
    for line in ctx.cat.trade_name_lines():
        key = tuple(catalogue.words(line["name"]))
        brands.append((line["name"], catalogue.words(line["name"].replace("-", " "))))
        if not key or "" in key:
            ctx.report.fail("name-empty", line["name"], "the trade name has no words to match",
                            line["name"])
            continue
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
        for name in catalogue.names(entry) + [entry["id"]]:
            folded = catalogue.words(name.replace("-", " "))
            for brand, key in brands:
                if contains_run(folded, key):
                    ctx.report.fail("brand-name", entry["id"],
                                    f"{name!r} holds the trade name {brand!r}; trade names go "
                                    "in catalogue/trade-names.json", name)
    for entry in ctx.ingredients:
        own = {tuple(catalogue.words(name)) for name in catalogue.names(entry)}
        warned = set()  # one warning for each word, however many names end in it
        for name in catalogue.names(entry):
            raw = [w for w in re.split(r"[^\w'-]+", catalogue.fold(name)) if w]
            if (not raw or catalogue.singular(raw[-1]) != raw[-1] or raw[-1] in NO_PLURAL
                    or raw[-1] in warned):
                continue
            head = [catalogue.singular(word) for word in raw[:-1]]
            for plural in catalogue.plural_guesses(raw[-1]):
                folded = catalogue.singular(plural)
                if folded != raw[-1] and tuple(head + [folded]) not in own:
                    warned.add(raw[-1])
                    ctx.report.warn("plural", entry["id"],
                                    f"{' '.join(raw[:-1] + [plural])!r} folds to "
                                    f"{folded!r}, not {raw[-1]!r}; list it as an alias")


def listed_parents(ctx):
    """The parents that stay without a warning their kinds may hold, each
    with the kinds the reason was written for and the reason itself:
    {(parent, allergen): (kinds, reason)}. A file that can't be read as
    such a list is a failure, and counts as empty."""
    path = os.path.join(ctx.cat.root, PARENTS)
    if not os.path.isfile(path):
        return {}
    try:
        whole = catalogue.read_json(path)
        rows = whole["parents"]
        found = {(row["parent"], row["allergen"]): (list(row["children"]), row["reason"])
                 for row in rows}
        good = (set(whole) == {"parents"} and len(found) == len(rows)
                and all(set(row) == {"parent", "allergen", "children", "reason"} for row in rows)
                and all(isinstance(part, str) for key, (children, _) in found.items()
                        for part in list(key) + children))
    except (OSError, ValueError, KeyError, TypeError):
        good = False
    if not good:
        ctx.report.fail("parent-reason-listed", PARENTS,
                        "the list is {\"parents\": [{parent, allergen, children, reason}]}, "
                        "with each parent and allergen listed once")
        return {}
    return found


def check_parents(ctx):
    """A plain parent may hold a class only when one of the class's own
    entries sits under it. When a child holds a class any other way, a
    line that names only the parent gives no warning of it, so the parent
    should say so in its own `mayContain`. Where the maintainer has
    decided that a parent stays as it is, the reason is written in
    tests/parent-reasons.json and shown beside the warning, which stays.
    The reason is written for the children it names: when the warning
    names others, or no longer stands, the listing is a failure, so a
    reason can't outlive its warning. A reason whose facts have changed,
    such as a survey's counts, is for the writer who changes them."""
    lacking = {}
    for entry in ctx.ingredients:
        identifier = entry["id"]
        held = ctx.allergens(identifier)
        for ancestor in ctx.tree.ancestors(identifier):
            parent = ctx.cat.by_id.get(ancestor, {})
            if parent.get("kind") != "ingredient" or parent.get("status") == "retired":
                continue
            above = ctx.allergens(ancestor)
            for allergen in held:
                if allergen not in above:
                    lacking.setdefault((ancestor, allergen), []).append(identifier)
    listed = listed_parents(ctx)
    for (parent, allergen), children in sorted(lacking.items()):
        message = (f"{', '.join(children)} under it may hold {allergen}, and a line that "
                   f"names only {parent!r} gives no warning; say `mayContain`, or move "
                   f"a child that isn't a kind of {parent!r}")
        if (parent, allergen) in listed:
            named, reason = listed[parent, allergen]
            if sorted(named) != sorted(children):
                ctx.report.fail("parent-reason-listed", parent,
                                f"the reason in {PARENTS} for {allergen} is written for "
                                f"{', '.join(sorted(named)) or 'no child'}, and the warning "
                                f"now names {', '.join(sorted(children))}; read the reason "
                                "again and correct the listing", allergen)
            elif not isinstance(reason, str) or not reason.strip():
                ctx.report.fail("parent-reason-listed", parent,
                                f"{allergen} is listed in {PARENTS} with no reason", allergen)
            else:
                message += f". The reason it stays so: {reason.strip()}"
        ctx.report.warn("parent-lacks", parent, message)
    for parent, allergen in sorted(set(listed) - set(lacking)):
        ctx.report.fail("parent-reason-listed", parent,
                        f"{allergen} is listed in {PARENTS}, and no child under {parent!r} "
                        "holds it beyond what the parent warns of; take the listing out",
                        allergen)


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
                ctx.report.fail("retired", identifier, "a retired entry keeps no aliases, and "
                                "is replaced by an entry that exists and isn't retired")
            else:
                covered = ctx.allergens(entry["replacedBy"])
                for allergen in sorted(set(ctx.allergens(identifier)) - set(covered)):
                    ctx.report.fail("retired", identifier,
                                    f"its replacement {entry['replacedBy']!r} has no {allergen} "
                                    "warning, and it had one", allergen)
        for key, item in ctx.references(entry):
            if key != "replacedBy" and ctx.cat.by_id[item].get("status") == "retired":
                ctx.report.fail("retired-used", identifier,
                                f"`{key}` names {item!r}, which is retired", item)
        if entry.get("kind") == "ingredient" and not retired:
            current, steps = entry, 0
            while current is not None and "aisle" not in current and steps < 50:
                current = ctx.cat.by_id.get(current.get("parentId"))
                steps += 1
            if current is None or "aisle" not in current:
                ctx.report.fail("aisle-missing", identifier, "neither it nor a first parent "
                                "above it has an aisle")
    pairs = set()
    for swap in ctx.cat.swaps():
        if (swap["need"], swap["use"]) in pairs:
            ctx.report.fail("swap-repeated", swap_name(swap), "this swap is listed twice, and "
                            "the app would show either one")
        pairs.add((swap["need"], swap["use"]))
        for item in [swap["need"], swap["use"]] + catalogue.strings(swap, "with"):
            if ctx.cat.by_id[item].get("status") == "retired":
                ctx.report.fail("retired-used", swap_name(swap), f"{item!r} is retired", item)
        # The note may name what the swap lists, a broader word for it, and
        # the ingredient it replaces. Anything else would add contents the
        # build can't see.
        allowed = {swap["need"]}
        for item in [swap["use"]] + catalogue.strings(swap, "with"):
            allowed.update(ctx.tree.lineage(item))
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
        target = ctx.cat.by_id[line["entry"]]
        if (target.get("kind") != "ingredient" or target.get("status") == "retired"
                or line["entry"] in ctx.unknown):
            ctx.report.fail("trade-name-entry", line["name"],
                            f"{line['entry']!r} must be an ingredient that isn't retired and "
                            "whose basis isn't `unknown`")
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
    if [a["id"] for a in ctx.cat.classes()] != catalogue.CLASSES:
        ctx.report.fail("order", catalogue.ALLERGENS, "the classes are out of their order")


def check_all(cat, report, started=None):
    """`started` maps each ID of the starting data to its node there."""
    started = started or {}
    ctx = Context(cat, report)
    check_basis(ctx)
    check_evidence(ctx)
    check_survey_terms(ctx)
    check_survey_names(ctx)
    check_whole_kinds(ctx)
    check_sources(ctx)
    check_may_restated(ctx, set(started))
    check_names(ctx)
    check_parents(ctx)
    check_rest(ctx)


def check_private(root, report):
    """No email address and no link to a private place, in any file of the
    repository. The broken examples are left out: they hold some on
    purpose."""
    for directory, folders, files in os.walk(root):
        inside = os.path.relpath(directory, root).replace(os.sep, "/")
        inside = "" if inside == "." else inside + "/"
        folders[:] = sorted(name for name in folders
                            if inside + name not in NOT_SCANNED and name != "__pycache__")
        for name in sorted(files):
            path = os.path.join(directory, name)
            relative = inside + name
            try:
                with open(path, encoding="utf-8") as handle:
                    text = handle.read()
            except (UnicodeDecodeError, OSError):
                continue
            for match in EMAIL.finditer(text):
                if not match.group(0).lower().endswith(NOT_EMAIL):
                    report.fail("email", relative, "an email address appears", match.group(0))
            links = [match.group(0) for match in LINK.finditer(text)]
            links += ["https://" + match.group(0) for match in BARE_PRIVATE.finditer(text)]
            for link in links:
                host = host_of(link)
                place = (host[4:] if host.startswith("www.") else host) + path_of(link).lower()
                private = (
                    "." not in host or host.endswith(PRIVATE_ENDINGS)
                    or re.fullmatch(r"[0-9.]+|\[.*\]", host) is not None
                    or host_in(link, PRIVATE_HOSTS)
                    or (host in ("github.com", "www.github.com")
                        and not (place + "/").startswith(PUBLIC_REPOSITORIES)))
                if private:
                    report.fail("private-link", relative,
                                f"{link} is not a public place this catalogue may link to", link)
