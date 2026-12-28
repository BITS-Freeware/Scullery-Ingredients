"""Reads one label's ingredient list for the allergen classes it declares
(docs/ROADMAP.md, "The basis of an entry's contents"). tools/survey.py
counts what this finds.

A list is read word by word, because few records carry a "Contains"
statement, and a statement is read with the rest: it can add a class and
it never replaces the list. Reading too much adds a warning. Reading too
little hides one, so every pattern here that drops words drops as few as
it can, and tests/test_survey.py holds a label for each.

Python 3 standard library only.
"""

import re
import unicodedata

# The words that show a class.
CLASSES = {
    "milk": "MILK(?!FISH|WEED)[A-Z]*|WHOLEMILK|SKIMMILK|CREAM|CREME FRAICHE|BUTTER|BUTTERFAT|BUTTERMILK|BUTTEROIL|WHEY|CASEIN|"
            "CASEINATES?|CASIENATES?|LACTALBUMIN|LACTOGLOBULIN|LACTOSE|GHEE|CURDS?|CHEESES?|YOGURT|YOGHURT|"
            "KEFIR|DAIRY|MOZZARELLA|PARMESAN|PARMIGIANO|CHEDDAR|RICOTTA|FETA|PROVOLONE|ROMANO|"
            "GOUDA|MASCARPONE|PANEER|GORGONZOLA|ASIAGO|BRIE|CAMEMBERT|GRUYERE|HAVARTI|MUENSTER|"
            "COTIJA|HALLOUMI|QUESO|HALF ?(?:&|AND) ?HALF",
    "egg": "EGGS?|EGGES|EGGYOLKS?|EGGWHITES?|EGGALBUMEN|YOLKS?|ALBUMEN|ALBUMIN|OVALBUMIN|MAYONNAISE|MERINGUE",
    "fish": "FISH|ANCHOVY|ANCHOVIES|ANCHOVES|ANCHOVIS|ANCHOIVES|SHARK|COBIA|SCAD|SAURY|MULLET|BONITO|TUNA|COD|POLLOCK|POLLACK|SALMON|SARDINES?|MACKEREL|"
            "WHITING|TILAPIA|HAKE|HERRING|TROUT|HADDOCK|FLOUNDER|MAHI|SWAI|BASA|HALIBUT|PERCH|"
            "SNAPPER|SPRATS?|WALLEYE|SMELT|BREAM|BARRAMUNDI|EEL|CARP|BASS|ALBACORE|SKIPJACK|"
            "YELLOWFIN|YELLOWTAIL|SURIMI|GROUPER|PANGASIUS|TURBOT|PILCHARDS?|KIPPERS?|ROUGHY|WAHOO|"
            "STURGEON|SOLE|CROAKER|CAPELIN|BLUEGILL|HOKI|PORGY|SOCKEYE|MENHADEN|ARCTIC CHAR|ROE|"
            "(?!SHELLFISH|CRAWFISH|CRAYFISH|JELLYFISH|CUTTLEFISH|STARFISH|GOLDFISH)[A-Z]+FISH",
    "crustacean-shellfish": "SHRIMPS?|CRABS?|CRABMEAT|LOBSTERS?|PRAWNS?|KRILL|CRAWFISH|CRAYFISH|"
                            "CRAWDADS?|LANGOUSTINES?|LANGOSTINOS?|SHELLFISH",
    "tree-nuts": "ALMONDS?|CASHEWS?|CASHEWNUTS?|BRAZILS|WALNUTS?|PECANS?|HAZELNUTS?|HAZEL NUTS?|FILBERTS?|PISTACHIOS?|"
                 "MACADAMIAS?|BRAZIL NUTS?|PINE ?NUTS?|PIGNOLIA?S?|PINOLI|PILI NUTS?|CHESTNUTS?|"
                 "TREE ?NUTS?|MARZIPAN|GIANDUJA",
    "peanuts": "PEANUT[A-Z]*|GROUNDNUTS?|ARACHIS",
    "wheat": "WHEAT[A-Z]*|WHOLEWHEAT|SEMOLINA|DURUM|SPELT|FARINA|KAMUT|FARRO|BULGUR|BULGHUR|COUSCOUS|SEITAN|"
             "EINKORN|EMMER|TRITICALE|FREEKEH|MATZOH?|MATZAH|GRAHAM|PANKO",
    "soy": "SOY[A-Z]*|S[OY] LECITHIN|TOFU|EDAMAME|MISO|TEMPEH|TAMARI|SHOYU|NATTO|YUBA|OKARA",
    "sesame": "SESAME|SEASAME|TAHINI|TAHINA|TEHINA|BENNE|GINGELLY|GOMASIO",
}


def whole(words):
    """A pattern for any of the words, as whole words."""
    return re.compile(rf"(?<![A-Z])(?:{words})(?![A-Z])")


PATTERNS = {key: whole(words) for key, words in CLASSES.items()}

# Flour with no grain named is wheat flour (21 CFR 137.105). It counts
# where it opens an item of the list, with nothing before it but words
# that say how wheat flour was milled or treated, and anywhere after
# "enriched" or "bleached": "rice flour" names its grain, and "bread
# (made from enriched flour)" doesn't.
MILLED = (r"(?:(?:ENRICHED|UNENRICHED|BLEACHED|UNBLEACHED|UNBROMATED|BROMATED|NON BROMATED|NON GMO|"
          r"HEAT TREATED|NATURAL|ALL PURPOSE|CAKE|PASTRY|BREAD|WHITE|ORGANIC|SELF RISING|PLAIN|"
          r"FORTIFIED|PRE ?SIFTED|HIGH GLUTEN)\s+)")
FLOUR = re.compile(
    rf"(?:(?:^|[,;:(\[{{.*]|(?<![A-Z])AND|&|(?<![A-Z])MADE FROM)\s*{MILLED}*"
    rf"|(?<![A-Z])(?:ENRICHED|UNENRICHED|BLEACHED|UNBLEACHED)\s+{MILLED}*)"
    r"FLOUR(?![A-Z]| BLEND| MIX)")

# A name made of a class word and another: "almond milk" is a tree nut and
# not milk, so the first word is kept and the second dropped. Bean curd is
# tofu.
KEEP_FIRST = re.compile(
    r"(?<![A-Z])(ALMOND|SOY|SOYA|CASHEW|HAZELNUT|MACADAMIA|PEANUT|SESAME|WALNUT|PECAN|PISTACHIO)"
    r"( ?(?:MILK|BUTTER|CREAM|YOGURT|YOGHURT))(?![A-Z])")
# "Coconut (tree nut)": the label's own word for coconut, which isn't one here.
COCONUT_AS_NUT = re.compile(
    r"((?<![A-Z])COCONUTS?(?: (?:MILK|OIL|CREAM|WATER|FLOUR))? ?[(\[] ?)TREE ?NUTS?( ?[)\]])")
BEAN_CURD = whole("(?:SOY ?)?BEAN ?CURDS?")
# Imitation crab is made of fish, and is no crab: it is read as surimi
# before the stand-ins drop the word for the food it imitates.
IMITATION_CRAB = whole("IMITATION (?:(?:KING|SNOW) )?CRABS? ?(?:MEAT)?")
# Panko said to be free of gluten or wheat is no wheat. Only the word
# "panko" is dropped, and only beside that wording.
LACKS_WHEAT = "(?:(?:GLUTEN|WHEAT) ?FREE|GF)"
NO_WHEAT_PANKO = whole(
    rf"{LACKS_WHEAT} (?:(?:JAPANESE|ORGANIC|PLAIN) )?PANKO|"
    rf"PANKO(?: (?:STYLE|BREAD ?CRUMBS?|BREADING|COATING)){{0,2}} ?[(\[] ?{LACKS_WHEAT} ?[)\]]")

OIL_FROM = "CANOLA|COTTONSEED|CORN|PALM KERNEL|PALM|SUNFLOWER|SAFFLOWER|OLIVE|RAPESEED|PEANUT|" \
           "COCONUT|VEGETABLE|SESAME"
# Words that look like a class and aren't one. Each is blanked before the
# list is read.
NOT_A_CLASS = whole(
    # not milk
    r"(?:COCONUT|OAT|RICE|HEMP|PEA|FLAX|QUINOA|BANANA) ?(?:MILK|YOGURT|YOGHURT)|"
    r"COCONUT CREAM|CREAMED COCONUT|CREAM OF (?:TARTAR|COCONUT)|CREAM STYLE CORN|CREAMED CORN|"
    r"CREAM SODA|(?:WATER|COCONUT) KEFIR|KEFIR (?:CULTURES?|GRAINS?|WATER)|"
    r"(?:COCOA|CACAO|SHEA|NUT|SEED|SUNFLOWER(?: SEED)?|PUMPKIN(?: SEED)?|APPLE|MANGO|COCONUT|"
    r"KOKUM|ILLIPE|PEAR|PLUM|PRUNE|PEACH|CHERRY) BUTTER|"
    r"BUTTER ?(?:BEANS?|NUTS?|NUT SQUASH|HEAD LETTUCE|LETTUCE)|MILK ?THISTLE|ROMANO BEANS?|"
    # not soy: highly refined oil is outside the labeling law, alone or
    # first in a list of oils. "Soy bean oil" in two words is the same oil.
    # "Soy bean" first in a list of oils is still read as soy: fermented
    # bean curd lists "soy bean, sesame oil, salt".
    r"SOY(?: ?BEAN|A)? OILS?|"
    rf"SOY(?:BEAN|A)?(?=(?:\s*(?:,|AND/OR|AND|OR|/|&)\s*(?:(?:AND/OR|AND|OR) )?(?:{OIL_FROM}))+"
    r"\s+OILS?(?![A-Z]))|"
    # not egg
    r"EGG ?PLANTS?|EGG REPLACER|"
    # not wheat: panko that names another grain, before it or first in its
    # own list. A list that also holds wheat is still read for it.
    r"BUCK WHEAT|(?:RICE|CORN|CASSAVA|CAULIFLOWER)\s+PANKO|"
    r"PANKO(?=(?: [A-Z]+){0,3} ?[(\[] ?(?:(?:BROWN|WHITE) )?(?:RICE|CORN|CASSAVA|TAPIOCA|CHICKPEA) (?:FLOUR|STARCH))|"
    # not a tree nut: coconut, which many labels still declare as one
    r"WATER ?CHESTNUTS?|TREE ?NUTS? ?[(\[:] ?COCONUTS?(?: (?:MILK|OIL|CREAM|WATER|FLOUR))? ?[)\]]?|"
    # not a crustacean
    r"MOLLUS[CK]AN SHELLFISH|"
    # not a crustacean: an artificial flavor named for one. "Natural and
    # artificial crab flavor" may hold crab, and is read.
    r"(?<!NATURAL AND )(?<!NATURAL & )ARTIFICIAL (?:CRAB|LOBSTER|SHRIMP)(?:MEAT)?"
    r"(?: FLAVOU?R(?:ING)?)?|CRAB ?APPLES?")
# The oils a blend is made from, in parentheses after it: "vegetable oil
# (soybean, palm)". Only a soy word that stands alone in that list is
# dropped: "shortening (palm oil, soy lecithin)" holds soy. A comma may
# stand before the parentheses: "vegetable oil, (peanut, soybean)".
OILS_OF = re.compile(r"((?:OILS?|SHORTENING)\s*,?\s*\()([^()]*)(\))")
SOY_WORD = re.compile(r"(?<![A-Z])SOY(?:BEAN|A)?S?"
                      r"(?=\s*(?:,|$|AND(?! LECITHIN)(?![A-Z])|OR(?![A-Z])|/|&|OILS?(?![A-Z])))")

# A stand-in is named for the food it replaces: "vegan cheese (cashews)"
# holds no milk, and "egg free mayonnaise" no egg. The one or two words
# after the qualifier are blanked when they name a class it rules out,
# and nothing else is: what the stand-in is made of is still read.
STAND_INS = [
    (r"VEGAN|PLANT BASED|IMITATION|MOCK", ("milk", "egg", "fish", "crustacean-shellfish")),
    (r"VEGETARIAN|MEATLESS", ("fish", "crustacean-shellfish")),
    (r"DAIRY FREE|NON ?DAIRY|MILK FREE", ("milk",)),
    (r"EGG FREE|EGGLESS", ("egg",)),
]
STAND_INS = [(re.compile(rf"(?<![A-Z])(?:{qualifier})((?: [A-Z]+){{1,2}})"), keys)
             for qualifier, keys in STAND_INS]
# "Wheat free" names a class the food lacks. So do "lactic acid starter
# culture (not from milk)", "calcium lactate (not derived from dairy)", and
# "non soy lecithin": each says what an ingredient isn't made from. Only
# those words are dropped, so milk named elsewhere in the list is read.
# "Non milk" and "non egg" with no "from" are read: one label lists "non
# milk" where others like it list nonfat milk powder.
LACKED = (r"(?:MILK|DAIRY|EGG|EGGS|FISH|SHELLFISH|NUT|NUTS|TREE NUT|TREE NUTS|PEANUT|PEANUTS|"
          r"WHEAT|GLUTEN|SOY|SOYBEAN|SOYBEANS|SESAME)")
FREE_FROM = whole(
    rf"{LACKED} FREE(?! RANGE)|NON ?DAIRY|NOT DAIRY|"
    rf"(?:NOT|NON) (?:(?:DERIVED|MADE|SOURCED|OBTAINED) )?FROM {LACKED}|"
    rf"NON (?:WHEAT|GLUTEN|SOY|PEANUT|PEANUTS)")

# A line about the facility is dropped from where it starts to the end of
# its sentence or its brackets, and never backward: most lists hold no
# period, so "to the period before" would take the list with it.
FACILITY = re.compile(
    r"(?:(?<![A-Z])(?:MANUFACTURED|PROCESSED|PRODUCED|PACKED|PACKAGED|MADE|PREPARED)\s+"
    r"(?:IN|ON|WITH|USING|BY)\s+[^.()\[\]{}]{0,40}?)?"
    r"(?<![A-Z])(?:FACILITY|FACILITIES|EQUIPMENT|MACHINERY|MACHINES?|PRODUCTION LINES?|"
    r"LINES? THAT|PLANT THAT)(?![A-Z])")
STATEMENT = re.compile(r"[,;]\s*CONTAINS?(?![A-Z])")
# "May contain" opens a precaution only when nothing follows it but
# allergens: "may contain milk and tree nuts". "Vegetable oil (may contain
# soybean, palm)" and "may also contain smoke flavoring" list ingredients,
# and are read. The same test finds "contains no milk or eggs".
MAY_CONTAIN = whole(
    r"MAY (?:ALSO )?CONTAINS?|DOES NOT CONTAIN|CONTAINS? NO|FREE (?:FROM|OF)|WITHOUT|NO")
ONLY_ALLERGENS = set("""and or of a an the no not any other also traces trace small amounts amount
tree nut nuts brazil pine hazel pili products product ingredients ingredient allergens allergen
protein proteins derivatives gluten mustard celery sulfites sulphites molluscs mollusks lupin
coconut seed seeds crustacean crustaceans including such as from added""".upper().split())


def end_of(text, start):
    """Where the sentence or the brackets that hold text[start] end."""
    depth = 0
    for at in range(start, len(text)):
        mark = text[at]
        if mark in "([{":
            depth += 1
        elif mark in ")]}":
            if not depth:
                return at
            depth -= 1
        elif mark == "." and not (text[at + 1:at + 2].isdigit() and text[at - 1:at].isdigit()):
            return at
    return len(text)


def is_a_class_word(word):
    # Panko is an ingredient, and no precaution names it: "may contain
    # milk, panko" lists ingredients.
    return word != "PANKO" and any(pattern.fullmatch(word) for pattern in PATTERNS.values())


def without_precautions(text):
    """The list with its precautionary lines blanked."""
    spans = []
    for found in FACILITY.finditer(text):
        end = end_of(text, found.end())
        # "... facility that uses tree nuts, contains wheat and soy": the
        # statement that follows in the same sentence is read.
        statement = STATEMENT.search(text, found.end(), end)
        spans.append((found.start(), statement.start() if statement else end))
    for found in MAY_CONTAIN.finditer(text):
        end = end_of(text, found.end())
        said = re.findall(r"[A-Z]+", text[found.end():end])
        if said and all(word in ONLY_ALLERGENS or is_a_class_word(word) for word in said):
            spans.append((found.start(), end))
    for start, end in spans:
        text = text[:start] + " " * (end - start) + text[end:]
    return text


def prepared(ingredients):
    """The list in capitals, without accents or hyphens, with everything
    blanked that isn't a declaration."""
    text = unicodedata.normalize("NFKD", ingredients.upper())
    text = "".join(mark for mark in text if not unicodedata.combining(mark))
    text = " ".join(text.replace("-", " ").split())
    text = without_precautions(text)
    text = IMITATION_CRAB.sub("SURIMI", text)
    text = NO_WHEAT_PANKO.sub(lambda found: found.group(0).replace("PANKO", " "), text)
    for pattern, keys in STAND_INS:
        text = pattern.sub(lambda found: " ".join(
            "" if any(PATTERNS[key].fullmatch(word) for key in keys) else word
            for word in found.group(0).split(" ")), text)
    text = FREE_FROM.sub(" FREEOF ", text)  # a word, so that what follows opens no item
    text = BEAN_CURD.sub("TOFU", text)
    text = KEEP_FIRST.sub(lambda found: found.group(1) + " ", text)
    text = COCONUT_AS_NUT.sub(lambda found: found.group(1) + found.group(2), text)
    text = OILS_OF.sub(lambda found: found.group(1) + SOY_WORD.sub(" ", found.group(2))
                       + found.group(3), text)
    return NOT_A_CLASS.sub(" ", text)


def declared(ingredients):
    """The classes a label declares."""
    text = prepared(ingredients)
    found = {key for key, pattern in PATTERNS.items() if pattern.search(text)}
    if FLOUR.search(text):
        found.add("wheat")
    return found
