"""Shared code for the catalogue's tools: reading the files, folding names
the way the Scullery app does, and working out contents and allergens the
way the app does (docs/ROADMAP.md, "The data" and "The checks").

Python 3 standard library only.
"""

import json
import os
import unicodedata

INGREDIENTS = "catalogue/ingredients"
INDEX = INGREDIENTS + "/index.json"
ALLERGENS = "catalogue/allergens.json"
SUBSTITUTIONS = "catalogue/substitutions.json"
TRADE_NAMES = "catalogue/trade-names.json"
VERSION = "catalogue/version.json"
EVIDENCE = "evidence"
BASELINE = "seed/ingredient-taxonomy.json"

AISLES = [
    "Produce", "Meat", "Seafood", "Dairy & Eggs", "Bakery", "Dry goods",
    "Canned & Jarred", "Spices & Baking", "Beverages", "Frozen",
]
CLASSES = [
    "milk", "egg", "fish", "crustacean-shellfish", "tree-nuts", "peanuts",
    "wheat", "soy", "sesame",
]


# --- Writing JSON -----------------------------------------------------------

WIDTH = 100


def dumps(value, level=0, used=0):
    """The one layout every catalogue file uses: two-space indents, with a
    list of plain values kept on one line, or packed into lines of at most
    100 columns when it is longer. The same data always gives the same
    text. `used` is how many columns the line already holds."""
    pad = "  " * (level + 1)
    close = "  " * level
    if isinstance(value, dict):
        if not value:
            return "{}"
        rows = []
        for key, item in value.items():
            start = pad + json.dumps(key, ensure_ascii=False) + ": "
            rows.append(start + dumps(item, level + 1, len(start)))
        return "{\n" + ",\n".join(rows) + "\n" + close + "}"
    if isinstance(value, list):
        if any(isinstance(item, (dict, list)) for item in value):
            rows = [pad + dumps(item, level + 1, len(pad)) for item in value]
            return "[\n" + ",\n".join(rows) + "\n" + close + "]"
        items = [json.dumps(item, ensure_ascii=False) for item in value]
        line = "[" + ", ".join(items) + "]"
        if used + len(line) + 1 <= WIDTH:  # the 1 is for a comma after it
            return line
        rows = [pad + items[0]]
        for item in items[1:]:
            if len(rows[-1]) + len(", " + item) + 1 <= WIDTH:
                rows[-1] += ", " + item
            else:
                rows.append(pad + item)
        return "[\n" + ",\n".join(rows) + "\n" + close + "]"
    return json.dumps(value, ensure_ascii=False)


def write_json(path, value):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(dumps(value) + "\n")


def outside(root, path):
    """True when a path under the root has `..` in it or passes through a
    symbolic link."""
    parts = path.split("/")
    if ".." in parts or os.path.isabs(path):
        return True
    step = root
    for part in parts:
        step = os.path.join(step, part)
        if os.path.islink(step):
            return True
    return False


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


# --- Folding ----------------------------------------------------------------

def singular(word):
    """The app's simple singular. It only has to be the same on both sides
    of a comparison, not right."""
    word = word.strip("'")
    if len(word) <= 3:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("oes"):
        return word[:-2]
    if word.endswith("ves"):
        return word[:-3] + "f"
    for suffix in ("ches", "shes", "sses", "xes"):
        if word.endswith(suffix):
            return word[:-2]
    if word.endswith("ss") or word.endswith("us"):
        return word
    if word.endswith("s"):
        return word[:-1]
    return word


def fold(text):
    """Lowercase, without accents."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn").lower()


# The marks at which the app's reader ends a name: it reads no name across
# one. It reads every other mark as a space. Seen by running the reader on
# two words with each mark between them; tests/test_catalogue.py lists them.
# An ampersand is neither: the app reads it as the word "and".
ENDS_A_NAME = ",;/()[]+"

# A hyphen before one of these, at the end of a word, is a space to the app:
# "almond-stuffed" is almond and "stuffed". Every other hyphen stays in its
# word, as in "dairy-free".
COATINGS = {"covered", "coated", "dipped", "filled", "stuffed", "crusted", "glazed", "topped"}


def is_word_character(character):
    return character.isalpha() or character.isnumeric() or character in "-'"


def split_words(text):
    """The text's words and the marks that end a name: a list of
    ("word", w) and ("mark", character) pairs. An ampersand is the word
    "and", and any other mark is a space. A hyphen that stands alone ends a
    name too, and an apostrophe that stands alone is nothing."""
    parts = []
    current = ""

    def close():
        nonlocal current
        if current.strip("-'"):
            food, _, ending = current.rpartition("-")
            if food and ending in COATINGS:
                parts.extend((("word", singular(food)), ("word", ending)))
            else:
                parts.append(("word", singular(current)))
        elif "-" in current:
            parts.append(("mark", "-"))
        current = ""

    for character in fold(text):
        if is_word_character(character):
            current += character
            continue
        close()
        if character == "&":
            parts.append(("word", "and"))
        elif character in ENDS_A_NAME:
            parts.append(("mark", character))
    close()
    return parts


def words(text):
    """The folded words of a name: lowercase, no accents, simple plurals
    removed. A straight apostrophe is part of a word, and so is a hyphen,
    but for the one before a coating word. Any other mark ends it."""
    return [word for kind, word in split_words(text) if kind == "word"]


def plural_guesses(word):
    """The plurals a cook might write for a word."""
    if len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou":
        return [word[:-1] + "ies"]
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return [word + "es"]
    if word.endswith("o"):
        return [word + "s", word + "es"]
    return [word + "s"]


# --- The catalogue ----------------------------------------------------------

class Catalogue:
    """Everything under one root, read without judging it. `problems` holds
    what couldn't be read at all."""

    def __init__(self, root):
        self.root = root
        self.problems = []
        self.files = []  # (path relative to the root, the file's data)
        self.entries = []
        self.file_of = {}
        index = self.read(INDEX, None) or {"files": []}
        listed = index.get("files", []) if isinstance(index, dict) else []
        self.index = [n for n in listed if isinstance(n, str)] if isinstance(listed, list) else []
        for name in self.index:
            path = INGREDIENTS + "/" + name
            data = self.read(path, None)
            if data is None:
                continue
            self.files.append((path, data))
            listed = data.get("entries", []) if isinstance(data, dict) else []
            for entry in listed if isinstance(listed, list) else []:
                if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                    self.entries.append(entry)
                    self.file_of.setdefault(entry["id"], path)
        self.by_id = {}
        for entry in self.entries:
            self.by_id.setdefault(entry["id"], entry)
        self.allergens = self.read(ALLERGENS, None) or {"classes": []}
        self.substitutions = self.read(SUBSTITUTIONS, {"substitutions": []})
        self.trade_names = self.read(TRADE_NAMES, {"tradeNames": []})
        version = self.read(VERSION, {"version": 1})
        self.version = version.get("version", 1) if isinstance(version, dict) else 1
        self.evidence = {}
        folder = os.path.join(root, EVIDENCE)
        if os.path.isdir(folder):
            for name in sorted(os.listdir(folder)):
                if name.endswith(".json"):
                    record = self.read(EVIDENCE + "/" + name, None)
                    if isinstance(record, dict):
                        self.evidence[name[:-5]] = record

    def read(self, path, default):
        """A file's data. With a default of None the file must be there."""
        full = os.path.join(self.root, path)
        if outside(self.root, path):
            # A link could point one copy of the catalogue at another's file.
            self.problems.append((path, "is a link, or leaves the catalogue's folder"))
            return default
        if not os.path.exists(full):
            if default is None:
                self.problems.append((path, "the file is missing"))
            return default
        try:
            return read_json(full)
        except (ValueError, OSError, RecursionError) as error:
            self.problems.append((path, f"can't be read as JSON: {type(error).__name__}"))
            return default

    def classes(self):
        listed = self.allergens.get("classes", []) if isinstance(self.allergens, dict) else []
        return [c for c in listed if isinstance(c, dict) and isinstance(c.get("id"), str)]

    def trade_name_lines(self):
        lines = self.trade_names.get("tradeNames", []) if isinstance(self.trade_names, dict) else []
        return [line for line in lines if isinstance(line, dict)]

    def swaps(self):
        swaps = (
            self.substitutions.get("substitutions", [])
            if isinstance(self.substitutions, dict) else []
        )
        return [swap for swap in swaps if isinstance(swap, dict)]


def strings(entry, key):
    value = entry.get(key, [])
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def parents(entry):
    first = entry.get("parentId")
    return ([first] if isinstance(first, str) else []) + strings(entry, "alsoUnder")


def names(entry):
    name = entry.get("name")
    return ([name] if isinstance(name, str) else []) + strings(entry, "aliases")


# --- Contents and allergens, as the app works them out ----------------------

class Tree:
    """The entries as a tree: who sits under whom, and what each ingredient
    certainly holds and may hold."""

    def __init__(self, entries):
        self.by_id = {}
        for entry in entries:
            self.by_id.setdefault(entry["id"], entry)
        self._ancestors = {}
        self._contents = {}

    def ancestors(self, identifier, _open=()):
        """Through first and further parents, nearest first."""
        if identifier in self._ancestors:
            return self._ancestors[identifier]
        result = []
        entry = self.by_id.get(identifier)
        if entry is not None and identifier not in _open:
            for parent in parents(entry):
                for item in [parent] + self.ancestors(parent, _open + (identifier,)):
                    if item not in result and item != identifier:
                        result.append(item)
        if not _open:
            self._ancestors[identifier] = result
        return result

    def lineage(self, identifier):
        return [identifier] + self.ancestors(identifier)

    def is_a(self, identifier, ancestor):
        return ancestor in self.lineage(identifier)

    def _listed(self, identifier, key):
        entry = self.by_id.get(identifier)
        return strings(entry, key) if entry is not None else []

    def contained(self, identifier):
        """What an entry certainly contains: its own list and its
        ancestors', and what each of those contains in turn."""
        result = set()
        pending = [c for item in self.lineage(identifier) for c in self._listed(item, "contains")]
        while pending:
            item = pending.pop()
            if item in result:
                continue
            result.add(item)
            pending += [c for up in self.lineage(item) for c in self._listed(up, "contains")]
        return result

    def contents(self, identifier):
        """(certain, roots, possible) for one entry.

        certain: what an item of this entry certainly is or holds.
        roots: entries under which anything may be in the item: itself,
        what it contains, and what it may contain.
        possible: what it may be or hold outright.
        """
        if identifier in self._contents:
            return self._contents[identifier]
        holds = self.contained(identifier)
        certain = set(self.lineage(identifier))
        for item in holds:
            certain.update(self.lineage(item))
        mays = set()
        pending = [m for item in [identifier, *holds] for m in self._listed(item, "mayContain")]
        while pending:
            item = pending.pop()
            if item in mays:
                continue
            mays.add(item)
            theirs = self.contained(item)
            pending += list(theirs - mays)
            pending += [m for each in [item, *theirs] for m in self._listed(each, "mayContain")]
        possible = set()
        for item in mays:
            possible.update(self.lineage(item))
        result = (certain, mays | holds | {identifier}, possible - certain)
        self._contents[identifier] = result
        return result

    def allergens(self, classes, identifiers):
        """What a line that names exactly these entries holds: a dict from
        each class it holds or may hold to "contains" or "may"."""
        certain, roots, possible = set(), set(), set()
        for identifier in identifiers:
            one = self.contents(identifier)
            certain |= one[0]
            roots |= one[1]
            possible |= one[2]
        found = {}
        for allergen in classes:
            sure = set(strings(allergen, "nodes"))
            likely = sure | set(strings(allergen, "mayNodes"))
            exact = set(strings(allergen, "exactMayNodes"))
            if sure & certain:
                found[allergen["id"]] = "contains"
            elif likely & certain or likely & possible or exact & set(identifiers):
                found[allergen["id"]] = "may"
            elif any(set(self.lineage(node)) & roots for node in sure):
                found[allergen["id"]] = "may"
        return found


# --- Finding names in text --------------------------------------------------

class Names:
    """Every ingredient's names, folded, for finding entries in a line."""

    def __init__(self, entries, tree):
        self.by_first = {}
        for entry in entries:
            if entry.get("kind") != "ingredient":
                continue
            depth = len(tree.ancestors(entry["id"]))
            seen = set()
            for name in names(entry):
                key = tuple(words(name))
                if not key or key in seen:
                    continue
                seen.add(key)
                self.by_first.setdefault(key[0], []).append((key, entry["id"], depth))
        for phrases in self.by_first.values():
            phrases.sort(key=lambda phrase: (-len(phrase[0]), -phrase[2]))

    def find(self, text):
        """The entries named in the text, left to right, the longest name
        first at each word, never across a mark that ends a name."""
        return [identifier for _, _, identifier in self.spans(text)]

    def spans(self, text):
        """The same, with where each name starts and how many words it
        takes: (start, length, entry)."""
        return self.spans_of(split_words(text))

    def read_words(self, folded):
        """The entries named by words that are folded already. Folding a
        word twice can change it ("farmer's" becomes "farmer'", then
        "farmer"), so a line built from folded words is read as words and
        never as text."""
        return self.spans_of([("word", word) for word in folded])

    def spans_of(self, parts):
        found = []
        index = 0
        while index < len(parts):
            kind, word = parts[index]
            matched = False
            if kind == "word":
                for key, identifier, _ in self.by_first.get(word, []):
                    span = parts[index:index + len(key)]
                    if len(span) == len(key) and all(
                        k == "word" and w == expected
                        for (k, w), expected in zip(span, key)
                    ):
                        found.append((index, len(key), identifier))
                        index += len(key)
                        matched = True
                        break
            if not matched:
                index += 1
        return found
